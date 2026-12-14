
import uuid
from datetime import datetime, timezone

from database import get_connection


VALID_FINDING_TYPES = {
    "Ambiguity",
    "Missing Information",
    "Contradiction",
    "Assumption",
}

VALID_SEVERITIES = {"Low", "Medium", "High", "Critical"}

VALID_STATUSES = {"Open", "Under Review", "Resolved", "Dismissed"}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _new_id():
    return str(uuid.uuid4())


def create_finding(
    project_id,
    finding_type,
    title,
    description="",
    source_record_ids=None,
    severity="Medium",
):
    """Create an analysis finding and link its supporting source records."""

    if finding_type not in VALID_FINDING_TYPES:
        raise ValueError("Invalid finding type.")

    if not title or not title.strip():
        raise ValueError("Finding title cannot be empty.")

    if severity not in VALID_SEVERITIES:
        raise ValueError("Invalid severity.")

    finding_id = _new_id()
    timestamp = _now()

    with get_connection() as connection:
        project = connection.execute(
            "SELECT id FROM projects WHERE id = ?",
            (project_id,),
        ).fetchone()

        if project is None:
            raise ValueError("Project not found.")

        source_ids = source_record_ids or []

        for source_id in source_ids:
            source = connection.execute(
                """
                SELECT id FROM source_records
                WHERE id = ? AND project_id = ?
                """,
                (source_id, project_id),
            ).fetchone()

            if source is None:
                raise ValueError(
                    f"Source record {source_id} does not belong "
                    "to this project."
                )

        connection.execute(
            """
            INSERT INTO analysis_findings (
                id,
                project_id,
                finding_type,
                title,
                description,
                severity,
                status,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                finding_id,
                project_id,
                finding_type,
                title.strip(),
                description,
                severity,
                "Open",
                timestamp,
                timestamp,
            ),
        )

        for source_id in source_ids:
            connection.execute(
                """
                INSERT OR IGNORE INTO analysis_finding_sources (
                    id,
                    finding_id,
                    source_record_id,
                    relationship,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    _new_id(),
                    finding_id,
                    source_id,
                    "Supports",
                    timestamp,
                ),
            )

    return get_finding(finding_id)


def get_finding(finding_id):
    with get_connection() as connection:
        finding = connection.execute(
            """
            SELECT * FROM analysis_findings
            WHERE id = ?
            """,
            (finding_id,),
        ).fetchone()

        if finding is None:
            return None

        finding_data = dict(finding)

        sources = connection.execute(
            """
            SELECT
                s.id AS source_record_id,
                s.source_type,
                s.content,
                l.relationship
            FROM analysis_finding_sources AS l
            JOIN source_records AS s
                ON s.id = l.source_record_id
            WHERE l.finding_id = ?
            ORDER BY l.created_at ASC
            """,
            (finding_id,),
        ).fetchall()

        finding_data["sources"] = [dict(item) for item in sources]

    return finding_data


def list_findings(project_id, finding_type=None, status=None):
    query = """
        SELECT * FROM analysis_findings
        WHERE project_id = ?
    """
    parameters = [project_id]

    if finding_type:
        if finding_type not in VALID_FINDING_TYPES:
            raise ValueError("Invalid finding type.")
        query += " AND finding_type = ?"
        parameters.append(finding_type)

    if status:
        if status not in VALID_STATUSES:
            raise ValueError("Invalid finding status.")
        query += " AND status = ?"
        parameters.append(status)

    query += " ORDER BY created_at ASC"

    with get_connection() as connection:
        findings = connection.execute(
            query,
            parameters,
        ).fetchall()

    return [get_finding(item["id"]) for item in findings]


def update_finding(
    finding_id,
    title=None,
    description=None,
    severity=None,
    status=None,
    resolution_note=None,
):
    """Update finding details or record its resolution."""

    updates = {}

    if title is not None:
        if not title.strip():
            raise ValueError("Finding title cannot be empty.")
        updates["title"] = title.strip()

    if description is not None:
        updates["description"] = description

    if severity is not None:
        if severity not in VALID_SEVERITIES:
            raise ValueError("Invalid severity.")
        updates["severity"] = severity

    if status is not None:
        if status not in VALID_STATUSES:
            raise ValueError("Invalid finding status.")
        updates["status"] = status

    if resolution_note is not None:
        updates["resolution_note"] = resolution_note

    if not updates:
        return get_finding(finding_id)

    updates["updated_at"] = _now()

    assignments = ", ".join(
        f"{field} = ?" for field in updates
    )

    values = list(updates.values())
    values.append(finding_id)

    with get_connection() as connection:
        existing = connection.execute(
            """
            SELECT id FROM analysis_findings
            WHERE id = ?
            """,
            (finding_id,),
        ).fetchone()

        if existing is None:
            raise ValueError("Finding not found.")

        connection.execute(
            f"""
            UPDATE analysis_findings
            SET {assignments}
            WHERE id = ?
            """,
            values,
        )

    return get_finding(finding_id)


def link_finding_to_source(
    finding_id,
    source_record_id,
    relationship="Supports",
):
    """Add another source statement to an existing finding."""

    with get_connection() as connection:
        finding = connection.execute(
            """
            SELECT project_id FROM analysis_findings
            WHERE id = ?
            """,
            (finding_id,),
        ).fetchone()

        if finding is None:
            raise ValueError("Finding not found.")

        source = connection.execute(
            """
            SELECT id FROM source_records
            WHERE id = ? AND project_id = ?
            """,
            (source_record_id, finding["project_id"]),
        ).fetchone()

        if source is None:
            raise ValueError(
                "Source record not found in this project."
            )

        connection.execute(
            """
            INSERT OR IGNORE INTO analysis_finding_sources (
                id,
                finding_id,
                source_record_id,
                relationship,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                _new_id(),
                finding_id,
                source_record_id,
                relationship,
                _now(),
            ),
        )

    return get_finding(finding_id)


def delete_finding(finding_id):
    """Delete a finding and its source links."""

    with get_connection() as connection:
        result = connection.execute(
            """
            DELETE FROM analysis_findings
            WHERE id = ?
            """,
            (finding_id,),
        )

        return result.rowcount > 0


def get_finding_summary(project_id):
    """Return counts grouped by finding type and status."""

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                finding_type,
                status,
                COUNT(*) AS total
            FROM analysis_findings
            WHERE project_id = ?
            GROUP BY finding_type, status
            ORDER BY finding_type, status
            """,
            (project_id,),
        ).fetchall()

    return [dict(row) for row in rows]
