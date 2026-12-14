
import uuid
from datetime import datetime, timezone

from database import get_connection


def current_timestamp():
    return datetime.now(timezone.utc).isoformat()


def link_finding_to_clarification(
    finding_id,
    clarification_id,
    relationship="Addresses",
):
    """Link a finding to a clarification question."""

    with get_connection() as connection:
        finding = connection.execute(
            "SELECT id FROM analysis_findings WHERE id = ?",
            (finding_id,),
        ).fetchone()

        clarification = connection.execute(
            "SELECT id FROM clarifications WHERE id = ?",
            (clarification_id,),
        ).fetchone()

        if finding is None:
            raise ValueError("Analysis finding does not exist.")

        if clarification is None:
            raise ValueError("Clarification question does not exist.")

        existing = connection.execute(
            """
            SELECT id
            FROM finding_clarification_links
            WHERE finding_id = ? AND clarification_id = ?
            """,
            (finding_id, clarification_id),
        ).fetchone()

        if existing:
            return existing["id"]

        link_id = str(uuid.uuid4())

        connection.execute(
            """
            INSERT INTO finding_clarification_links (
                id,
                finding_id,
                clarification_id,
                relationship,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                link_id,
                finding_id,
                clarification_id,
                relationship,
                current_timestamp(),
            ),
        )

    return link_id


def get_finding_clarifications(finding_id):
    """Get all clarification questions linked to a finding."""

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                c.*,
                fcl.relationship,
                fcl.created_at AS link_created_at
            FROM finding_clarification_links fcl
            JOIN clarifications c
                ON c.id = fcl.clarification_id
            WHERE fcl.finding_id = ?
            ORDER BY fcl.created_at ASC
            """,
            (finding_id,),
        ).fetchall()

    return [dict(row) for row in rows]


def get_clarification_findings(clarification_id):
    """Get all findings addressed by a clarification question."""

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                af.*,
                fcl.relationship,
                fcl.created_at AS link_created_at
            FROM finding_clarification_links fcl
            JOIN analysis_findings af
                ON af.id = fcl.finding_id
            WHERE fcl.clarification_id = ?
            ORDER BY fcl.created_at ASC
            """,
            (clarification_id,),
        ).fetchall()

    return [dict(row) for row in rows]


def unlink_finding_from_clarification(finding_id, clarification_id):
    """Remove a finding-to-clarification relationship."""

    with get_connection() as connection:
        cursor = connection.execute(
            """
            DELETE FROM finding_clarification_links
            WHERE finding_id = ? AND clarification_id = ?
            """,
            (finding_id, clarification_id),
        )

    return cursor.rowcount > 0
