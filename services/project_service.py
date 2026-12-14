
import uuid
from datetime import datetime, timezone

from database import get_connection


def current_timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def create_project(name, category, original_request):
    """Create and save a new project."""

    name = (name or "").strip()
    original_request = (original_request or "").strip()
    category = (category or "General").strip()

    if not name:
        raise ValueError("Project name is required.")

    if not original_request:
        raise ValueError("Client request is required.")

    project_id = str(uuid.uuid4())
    timestamp = current_timestamp()

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO projects (
                id,
                name,
                category,
                original_request,
                status,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_id,
                name,
                category,
                original_request,
                "Draft",
                timestamp,
                timestamp
            )
        )

    return get_project(project_id)


def get_project(project_id):
    """Retrieve one project using its ID."""

    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM projects WHERE id = ?",
            (project_id,)
        ).fetchone()

    return dict(row) if row else None


def list_projects():
    """Return all projects, newest updated first."""

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM projects
            ORDER BY updated_at DESC
            """
        ).fetchall()

    return [dict(row) for row in rows]


def update_project(project_id, **updates):
    """Update permitted project details."""

    allowed_fields = {
        "name",
        "category",
        "original_request",
        "status"
    }

    clean_updates = {
        key: value
        for key, value in updates.items()
        if key in allowed_fields
    }

    if not clean_updates:
        raise ValueError("No valid project details were provided.")

    for key in ("name", "original_request"):
        if key in clean_updates:
            clean_updates[key] = str(clean_updates[key] or "").strip()

            if not clean_updates[key]:
                raise ValueError(f"{key.replace('_', ' ').title()} cannot be empty.")

    if "category" in clean_updates:
        clean_updates["category"] = (
            str(clean_updates["category"] or "General").strip()
        )

    if "status" in clean_updates:
        allowed_statuses = {
            "Draft",
            "Clarification",
            "Awaiting Approval",
            "Approved",
            "Verification",
            "Completed"
        }

        if clean_updates["status"] not in allowed_statuses:
            raise ValueError("Invalid project status.")

    clean_updates["updated_at"] = current_timestamp()

    assignments = ", ".join(
        f"{field} = ?" for field in clean_updates
    )

    values = list(clean_updates.values())
    values.append(project_id)

    with get_connection() as connection:
        cursor = connection.execute(
            f"""
            UPDATE projects
            SET {assignments}
            WHERE id = ?
            """,
            values
        )

        if cursor.rowcount == 0:
            return None

    return get_project(project_id)


def update_project_status(project_id, status):
    """Update only the project's workflow status."""

    return update_project(project_id, status=status)


def delete_project(project_id):
    """Delete a project and its associated records."""

    with get_connection() as connection:
        existing = connection.execute(
            "SELECT id FROM projects WHERE id = ?",
            (project_id,)
        ).fetchone()

        if not existing:
            return False

        # Remove dependent records before their parent records.
        connection.execute(
            """
            DELETE FROM approvals
            WHERE project_id = ?
            """,
            (project_id,)
        )

        connection.execute(
            """
            DELETE FROM evidence_requirement_links
            WHERE evidence_id IN (
                SELECT id FROM evidence WHERE project_id = ?
            )
            OR requirement_id IN (
                SELECT id FROM requirements WHERE project_id = ?
            )
            """,
            (project_id, project_id)
        )

        connection.execute(
            "DELETE FROM assessments WHERE project_id = ?",
            (project_id,)
        )

        dependent_tables = [
            "source_files",
            "clarifications",
            "brief_versions",
            "scope_changes",
            "evidence",
            "analysis_runs",
            "reports",
            "requirements"
        ]

        for table in dependent_tables:
            connection.execute(
                f"DELETE FROM {table} WHERE project_id = ?",
                (project_id,)
            )

        connection.execute(
            "DELETE FROM projects WHERE id = ?",
            (project_id,)
        )

    return True
