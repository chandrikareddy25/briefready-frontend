
import uuid
from datetime import datetime, timezone

from database import get_connection
from services.project_service import get_project
from services.requirement_service import get_requirement
from utils.evidence_uploads import delete_evidence_file


def current_timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def add_evidence(
    project_id,
    title,
    description="",
    evidence_type="Other",
    file_path=None,
    external_url=None
):
    if not get_project(project_id):
        raise ValueError("Project was not found.")

    title = str(title or "").strip()

    if not title:
        raise ValueError("Evidence title is required.")

    if not file_path and not external_url:
        raise ValueError(
            "Provide a file path or an external URL for the evidence."
        )

    evidence_id = str(uuid.uuid4())
    timestamp = current_timestamp()

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO evidence (
                id, project_id, title, description,
                evidence_type, file_path, external_url,
                submitted_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                evidence_id,
                project_id,
                title,
                str(description or "").strip(),
                evidence_type,
                file_path,
                external_url,
                timestamp
            )
        )

    return get_evidence(evidence_id)


def get_evidence(evidence_id):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT * FROM evidence
            WHERE id = ?
            """,
            (evidence_id,)
        ).fetchone()

    return dict(row) if row else None


def list_evidence(project_id):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT * FROM evidence
            WHERE project_id = ?
            ORDER BY submitted_at DESC
            """,
            (project_id,)
        ).fetchall()

    return [dict(row) for row in rows]


def link_evidence_to_requirement(evidence_id, requirement_id):
    evidence = get_evidence(evidence_id)
    requirement = get_requirement(requirement_id)

    if not evidence:
        raise ValueError("Evidence was not found.")

    if not requirement:
        raise ValueError("Requirement was not found.")

    if evidence["project_id"] != requirement["project_id"]:
        raise ValueError(
            "Evidence and requirement must belong to the same project."
        )

    with get_connection() as connection:
        connection.execute(
            """
            INSERT OR IGNORE INTO evidence_requirement_links (
                evidence_id, requirement_id
            )
            VALUES (?, ?)
            """,
            (evidence_id, requirement_id)
        )

    return True


def unlink_evidence_from_requirement(evidence_id, requirement_id):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            DELETE FROM evidence_requirement_links
            WHERE evidence_id = ? AND requirement_id = ?
            """,
            (evidence_id, requirement_id)
        )

    return cursor.rowcount > 0


def get_evidence_requirements(evidence_id):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT r.*
            FROM requirements r
            INNER JOIN evidence_requirement_links l
                ON r.id = l.requirement_id
            WHERE l.evidence_id = ?
            ORDER BY r.requirement_code ASC
            """,
            (evidence_id,)
        ).fetchall()

    return [dict(row) for row in rows]


def list_project_evidence_with_requirements(project_id):
    evidence_items = list_evidence(project_id)

    for item in evidence_items:
        item["linked_requirements"] = get_evidence_requirements(
            item["id"]
        )

    return evidence_items


def delete_evidence(evidence_id):
    """
    Delete an evidence record, its links and assessments, then remove
    its physical upload if it is stored inside the evidence upload directory.
    """
    with get_connection() as connection:
        existing = connection.execute(
            """
            SELECT id, file_path FROM evidence
            WHERE id = ?
            """,
            (evidence_id,)
        ).fetchone()

        if not existing:
            return False

        file_path = existing["file_path"]

        connection.execute(
            """
            DELETE FROM evidence_requirement_links
            WHERE evidence_id = ?
            """,
            (evidence_id,)
        )

        connection.execute(
            """
            DELETE FROM assessments
            WHERE evidence_id = ?
            """,
            (evidence_id,)
        )

        cursor = connection.execute(
            """
            DELETE FROM evidence
            WHERE id = ?
            """,
            (evidence_id,)
        )

    # Delete the file only after the database transaction succeeds.
    if cursor.rowcount > 0 and file_path:
        delete_evidence_file(file_path)

    return cursor.rowcount > 0
