
import uuid
from datetime import datetime, timezone

from database import get_connection


def current_timestamp():
    return datetime.now(timezone.utc).isoformat()


def _new_id():
    return str(uuid.uuid4())


def _record_history(
    connection,
    requirement_id,
    action,
    previous_value=None,
    new_value=None,
    change_reason=None,
):
    connection.execute(
        """
        INSERT INTO requirement_history (
            id,
            requirement_id,
            action,
            previous_value,
            new_value,
            changed_by,
            change_reason,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            _new_id(),
            requirement_id,
            action,
            str(previous_value) if previous_value is not None else None,
            str(new_value) if new_value is not None else None,
            "User",
            change_reason,
            current_timestamp(),
        ),
    )


def save_requirement(
    project_id,
    title,
    description="",
    requirement_type="Functional",
    priority="Medium",
    source="Sample Engine",
    status="Draft",
    requirement_code=None,
    source_record_ids=None,
):
    """Create a requirement and optionally link its source records."""

    if not title or not title.strip():
        raise ValueError("Requirement title cannot be empty.")

    requirement_id = _new_id()
    created_at = current_timestamp()

    with get_connection() as connection:
        project = connection.execute(
            "SELECT id FROM projects WHERE id = ?",
            (project_id,),
        ).fetchone()

        if project is None:
            raise ValueError("Project not found.")

        if not requirement_code:
            count = connection.execute(
                """
                SELECT COUNT(*) AS total
                FROM requirements
                WHERE project_id = ?
                """,
                (project_id,),
            ).fetchone()["total"]

            requirement_code = f"REQ-{count + 1:03d}"

        connection.execute(
            """
            INSERT INTO requirements (
                id,
                project_id,
                requirement_code,
                title,
                description,
                requirement_type,
                priority,
                source,
                status,
                created_at,
                approval_status,
                updated_at,
                is_active
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                requirement_id,
                project_id,
                requirement_code,
                title.strip(),
                description,
                requirement_type,
                priority,
                source,
                status,
                created_at,
                "Pending",
                created_at,
                1,
            ),
        )

        _record_history(
            connection,
            requirement_id,
            "Created",
            new_value=title.strip(),
            change_reason="Requirement created.",
        )

        for source_record_id in source_record_ids or []:
            source_record = connection.execute(
                """
                SELECT id FROM source_records
                WHERE id = ? AND project_id = ?
                """,
                (source_record_id, project_id),
            ).fetchone()

            if source_record is None:
                raise ValueError(
                    f"Source record {source_record_id} does not belong "
                    "to this project."
                )

            connection.execute(
                """
                INSERT OR IGNORE INTO requirement_source_links (
                    id,
                    requirement_id,
                    source_record_id,
                    relationship,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    _new_id(),
                    requirement_id,
                    source_record_id,
                    "Supports",
                    current_timestamp(),
                ),
            )

    return get_requirement(requirement_id)


def get_requirement(requirement_id):
    with get_connection() as connection:
        requirement = connection.execute(
            """
            SELECT * FROM requirements
            WHERE id = ?
            """,
            (requirement_id,),
        ).fetchone()

    return dict(requirement) if requirement else None


def list_requirements(project_id, include_inactive=False):
    with get_connection() as connection:
        if include_inactive:
            requirements = connection.execute(
                """
                SELECT * FROM requirements
                WHERE project_id = ?
                ORDER BY created_at ASC
                """,
                (project_id,),
            ).fetchall()
        else:
            requirements = connection.execute(
                """
                SELECT * FROM requirements
                WHERE project_id = ?
                  AND COALESCE(is_active, 1) = 1
                ORDER BY created_at ASC
                """,
                (project_id,),
            ).fetchall()

    return [dict(item) for item in requirements]


def update_requirement(
    requirement_id,
    change_reason=None,
    **updates,
):
    """Update editable requirement fields and record every change."""

    allowed_fields = {
        "title",
        "description",
        "requirement_type",
        "priority",
        "source",
        "status",
        "approval_status",
    }

    invalid_fields = set(updates) - allowed_fields

    if invalid_fields:
        raise ValueError(
            f"Unsupported requirement fields: {', '.join(invalid_fields)}"
        )

    if not updates:
        return get_requirement(requirement_id)

    if "title" in updates and (
        not updates["title"] or not updates["title"].strip()
    ):
        raise ValueError("Requirement title cannot be empty.")

    with get_connection() as connection:
        existing = connection.execute(
            """
            SELECT * FROM requirements
            WHERE id = ?
            """,
            (requirement_id,),
        ).fetchone()

        if existing is None:
            raise ValueError("Requirement not found.")

        existing = dict(existing)

        if existing.get("approval_status") == "Approved":
            if updates.get("approval_status") != "Pending":
                raise ValueError(
                    "Approved requirements cannot be edited directly. "
                    "Move the requirement back to Pending first."
                )

        for field, new_value in updates.items():
            old_value = existing.get(field)

            if old_value != new_value:
                _record_history(
                    connection,
                    requirement_id,
                    "Updated",
                    previous_value=old_value,
                    new_value=new_value,
                    change_reason=change_reason,
                )

        assignments = ", ".join(
            f"{field} = ?" for field in updates
        )

        values = list(updates.values())
        values.append(current_timestamp())
        values.append(requirement_id)

        connection.execute(
            f"""
            UPDATE requirements
            SET {assignments}, updated_at = ?
            WHERE id = ?
            """,
            values,
        )

    return get_requirement(requirement_id)


def delete_requirement(requirement_id):
    """Soft-delete a requirement to preserve its history."""

    with get_connection() as connection:
        requirement = connection.execute(
            """
            SELECT id, title, is_active
            FROM requirements
            WHERE id = ?
            """,
            (requirement_id,),
        ).fetchone()

        if requirement is None:
            return False

        if not requirement["is_active"]:
            return True

        connection.execute(
            """
            UPDATE requirements
            SET is_active = 0, updated_at = ?
            WHERE id = ?
            """,
            (current_timestamp(), requirement_id),
        )

        _record_history(
            connection,
            requirement_id,
            "Deactivated",
            previous_value=requirement["title"],
            change_reason="Requirement deactivated.",
        )

    return True


def get_requirement_history(requirement_id):
    with get_connection() as connection:
        records = connection.execute(
            """
            SELECT * FROM requirement_history
            WHERE requirement_id = ?
            ORDER BY created_at ASC
            """,
            (requirement_id,),
        ).fetchall()

    return [dict(record) for record in records]


def approve_requirement(requirement_id, version_id=None):
    """Mark an individual requirement as approved."""

    with get_connection() as connection:
        requirement = connection.execute(
            """
            SELECT * FROM requirements
            WHERE id = ?
            """,
            (requirement_id,),
        ).fetchone()

        if requirement is None:
            raise ValueError("Requirement not found.")

        if not requirement["is_active"]:
            raise ValueError("Inactive requirements cannot be approved.")

        if version_id:
            version = connection.execute(
                """
                SELECT id FROM brief_versions
                WHERE id = ? AND project_id = ?
                """,
                (version_id, requirement["project_id"]),
            ).fetchone()

            if version is None:
                raise ValueError(
                    "Brief version not found for this project."
                )

        previous_status = requirement["approval_status"]

        connection.execute(
            """
            UPDATE requirements
            SET approval_status = 'Approved',
                approved_at = ?,
                approved_version_id = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                current_timestamp(),
                version_id,
                current_timestamp(),
                requirement_id,
            ),
        )

        _record_history(
            connection,
            requirement_id,
            "Approved",
            previous_value=previous_status,
            new_value="Approved",
            change_reason="Requirement approved.",
        )

    return get_requirement(requirement_id)


def save_analysis_requirements(project_id, analysis):
    """Save requirements generated by the analysis engine."""

    saved_requirements = []

    requirements = analysis.get("requirements", [])

    for index, item in enumerate(requirements, start=1):
        title = (
            item.get("title")
            or item.get("requirement")
            or item.get("name")
            or item.get("description")
        )

        if not title:
            continue

        requirement = save_requirement(
            project_id=project_id,
            title=title,
            description=item.get("description", ""),
            requirement_type=item.get(
                "requirement_type",
                item.get("type", "Functional"),
            ),
            priority=item.get("priority", "Medium"),
            source=item.get("source_quote") or analysis.get("provider", "AI Analysis"),
            status="Draft",
            requirement_code=None,
        )

        saved_requirements.append(requirement)

    return saved_requirements

