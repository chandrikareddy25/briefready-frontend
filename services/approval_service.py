
from datetime import datetime, timezone
import uuid

from database import get_connection
from services.brief_service import get_brief_version
from services.project_service import update_project_status


def current_timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def record_approval(
    project_id,
    brief_version_id,
    decision,
    reviewer_notes=""
):
    decision = str(decision or "").strip().lower()

    allowed_decisions = {"approved", "revision_requested"}

    if decision not in allowed_decisions:
        raise ValueError(
            "Decision must be 'approved' or 'revision_requested'."
        )

    brief = get_brief_version(brief_version_id)

    if not brief:
        raise ValueError("Brief version was not found.")

    if brief["project_id"] != project_id:
        raise ValueError("The brief does not belong to this project.")

    if brief["status"] != "Draft":
        raise ValueError(
            "Only a Draft brief version can be submitted for approval."
        )

    approval_id = str(uuid.uuid4())
    timestamp = current_timestamp()

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO approvals (
                id, project_id, brief_version_id,
                decision, reviewer_notes, decided_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                approval_id,
                project_id,
                brief_version_id,
                decision,
                str(reviewer_notes or "").strip(),
                timestamp
            )
        )

        if decision == "approved":
            connection.execute(
                """
                UPDATE brief_versions
                SET status = 'Approved'
                WHERE id = ? AND status = 'Draft'
                """,
                (brief_version_id,)
            )

    if decision == "approved":
        update_project_status(project_id, "Approved")
    else:
        update_project_status(project_id, "Draft")

    return get_approval(approval_id)


def get_approval(approval_id):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT * FROM approvals
            WHERE id = ?
            """,
            (approval_id,)
        ).fetchone()

    return dict(row) if row else None


def list_approvals(project_id):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT * FROM approvals
            WHERE project_id = ?
            ORDER BY decided_at DESC
            """,
            (project_id,)
        ).fetchall()

    return [dict(row) for row in rows]


def get_latest_approval(project_id):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT * FROM approvals
            WHERE project_id = ?
            ORDER BY decided_at DESC
            LIMIT 1
            """,
            (project_id,)
        ).fetchone()

    return dict(row) if row else None


def get_approved_baseline(project_id):
    """
    Return the latest approved brief version.
    This is the requirements baseline used for later verification.
    """
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT * FROM brief_versions
            WHERE project_id = ?
              AND status = 'Approved'
            ORDER BY version_number DESC
            LIMIT 1
            """,
            (project_id,)
        ).fetchone()

    if not row:
        return None

    import json

    result = dict(row)

    try:
        result["acceptance_criteria"] = json.loads(
            result["acceptance_criteria"] or "[]"
        )
    except (json.JSONDecodeError, TypeError):
        result["acceptance_criteria"] = []

    return result
