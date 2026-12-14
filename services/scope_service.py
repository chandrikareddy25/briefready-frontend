import uuid
from datetime import datetime, timezone

from database import get_connection
from services.approval_service import get_approved_baseline


def current_timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _new_id():
    return str(uuid.uuid4())


def _record_requirement_history(
    connection,
    requirement_id,
    action,
    previous_value=None,
    new_value=None,
    change_reason=None,
):
    """Record the creation of a requirement in its audit history."""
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
            "System",
            change_reason,
            current_timestamp(),
        ),
    )


def _create_requirement_from_scope_change(connection, scope_change):
    """
    Create one draft requirement for an accepted scope change.

    This function uses the caller's database connection so requirement
    creation and scope-change acceptance are committed atomically.
    """
    existing_requirement_id = scope_change["requirement_id"]

    if existing_requirement_id:
        existing_requirement = connection.execute(
            """
            SELECT * FROM requirements
            WHERE id = ? AND project_id = ?
            """,
            (existing_requirement_id, scope_change["project_id"]),
        ).fetchone()

        if existing_requirement is not None:
            return dict(existing_requirement)

    project_id = scope_change["project_id"]
    requirement_id = _new_id()
    created_at = current_timestamp()

    count_row = connection.execute(
        """
        SELECT COUNT(*) AS total
        FROM requirements
        WHERE project_id = ?
        """,
        (project_id,),
    ).fetchone()

    requirement_code = f"REQ-{count_row['total'] + 1:03d}"

    title = str(scope_change["title"] or "").strip()
    description = str(scope_change["description"] or "").strip()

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
            title,
            description,
            "Functional",
            "Medium",
            "Accepted Scope Change",
            "Draft",
            created_at,
            "Pending",
            created_at,
            1,
        ),
    )

    _record_requirement_history(
        connection=connection,
        requirement_id=requirement_id,
        action="Created",
        new_value=title,
        change_reason=(
            "Automatically created from accepted scope change "
            f"{scope_change['id']}."
        ),
    )

    connection.execute(
        """
        UPDATE scope_changes
        SET requirement_id = ?
        WHERE id = ?
        """,
        (requirement_id, scope_change["id"]),
    )

    requirement = connection.execute(
        """
        SELECT * FROM requirements
        WHERE id = ?
        """,
        (requirement_id,),
    ).fetchone()

    return dict(requirement)


def record_scope_change(
    project_id,
    title,
    description,
    change_type="Additional Requirement",
    impact_description=""
):
    title = str(title or "").strip()
    description = str(description or "").strip()

    if not title:
        raise ValueError("Change title is required.")

    if not description:
        raise ValueError("Change description is required.")

    change_id = _new_id()
    timestamp = current_timestamp()

    with get_connection() as connection:
        project = connection.execute(
            "SELECT id FROM projects WHERE id = ?",
            (project_id,),
        ).fetchone()

        if project is None:
            raise ValueError("Project not found.")

        connection.execute(
            """
            INSERT INTO scope_changes (
                id, project_id, title, description,
                change_type, impact_description,
                status, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                change_id,
                project_id,
                title,
                description,
                change_type,
                impact_description,
                "Pending Review",
                timestamp
            )
        )

    return get_scope_change(change_id)


def get_scope_change(change_id):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT * FROM scope_changes
            WHERE id = ?
            """,
            (change_id,)
        ).fetchone()

    return dict(row) if row else None


def list_scope_changes(project_id):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT * FROM scope_changes
            WHERE project_id = ?
            ORDER BY created_at DESC
            """,
            (project_id,)
        ).fetchall()

    return [dict(row) for row in rows]


def update_scope_change_status(change_id, status):
    """
    Update a scope-change decision.

    Accepting a change automatically creates a linked draft requirement.
    The operation is idempotent: accepting the same change again returns
    the existing linked requirement instead of creating a duplicate.
    """
    allowed_statuses = {
        "Pending Review",
        "Accepted",
        "Rejected"
    }

    if status not in allowed_statuses:
        raise ValueError("Invalid scope change status.")

    with get_connection() as connection:
        scope_change_row = connection.execute(
            """
            SELECT * FROM scope_changes
            WHERE id = ?
            """,
            (change_id,)
        ).fetchone()

        if scope_change_row is None:
            return None

        scope_change = dict(scope_change_row)
        current_status = scope_change["status"]

        if current_status == "Accepted" and status != "Accepted":
            raise ValueError(
                "An accepted scope change cannot be moved to another "
                "status because its requirement has already been created."
            )

        if current_status != status:
            connection.execute(
                """
                UPDATE scope_changes
                SET status = ?
                WHERE id = ?
                """,
                (status, change_id)
            )

        if status == "Accepted":
            _create_requirement_from_scope_change(
                connection,
                scope_change
            )

    return get_scope_change(change_id)


def delete_scope_change(change_id):
    with get_connection() as connection:
        scope_change = connection.execute(
            """
            SELECT status, requirement_id
            FROM scope_changes
            WHERE id = ?
            """,
            (change_id,),
        ).fetchone()

        if scope_change is None:
            return False

        if (
            scope_change["status"] == "Accepted"
            or scope_change["requirement_id"]
        ):
            raise ValueError(
                "An accepted scope change linked to a requirement "
                "cannot be deleted."
            )

        cursor = connection.execute(
            """
            DELETE FROM scope_changes
            WHERE id = ?
            """,
            (change_id,)
        )

    return cursor.rowcount > 0


def compare_with_approved_baseline(project_id, change_description):
    """
    Compare a requested change with the approved brief.

    This is a basic text-matching comparison for Sample Mode.
    It is not a definitive scope decision.
    """
    baseline = get_approved_baseline(project_id)

    if not baseline:
        return {
            "baseline_available": False,
            "assessment": "No approved baseline is available.",
            "related_criteria": [],
            "note": "Approve a project brief before comparing scope changes."
        }

    change_text = str(change_description or "").strip().lower()

    criteria = baseline.get("acceptance_criteria", [])
    related = []

    words = {
        word for word in change_text.split()
        if len(word) > 3
    }

    for item in criteria:
        if isinstance(item, dict):
            criterion_text = str(
                item.get("criterion")
                or item.get("description")
                or ""
            )
            requirement_code = item.get("requirement_code")
        else:
            criterion_text = str(item)
            requirement_code = None

        criterion_words = {
            word for word in criterion_text.lower().split()
            if len(word) > 3
        }

        overlap = words.intersection(criterion_words)

        if overlap:
            related.append({
                "requirement_code": requirement_code,
                "criterion": criterion_text,
                "matching_terms": sorted(overlap)
            })

    if related:
        assessment = (
            "The change contains terms related to existing acceptance criteria. "
            "Review whether it modifies existing scope or adds new work."
        )
    else:
        assessment = (
            "No clear text match was found in the approved acceptance criteria. "
            "This may represent additional scope, but human review is required."
        )

    return {
        "baseline_available": True,
        "baseline_version": baseline["version_number"],
        "assessment": assessment,
        "related_criteria": related,
        "note": (
            "This is a preliminary text comparison, not an automatic "
            "scope-change decision."
        )
    }
