
from datetime import datetime, timezone
from uuid import uuid4

from database import get_connection


VALID_SOURCE_TYPES = {
    "Original Client Statement",
    "Client Clarification",
    "AI Suggestion",
}


def _now():
    return datetime.now(timezone.utc).isoformat()


def add_source_record(
    project_id,
    source_type,
    content,
    clarification_id=None,
    analysis_run_id=None,
):
    """Save a source statement without changing its original wording."""

    if source_type not in VALID_SOURCE_TYPES:
        raise ValueError("Invalid source type.")

    if not content or not content.strip():
        raise ValueError("Source content cannot be empty.")

    source_id = str(uuid4())
    created_at = _now()

    with get_connection() as connection:
        project = connection.execute(
            "SELECT id FROM projects WHERE id = ?",
            (project_id,),
        ).fetchone()

        if project is None:
            raise ValueError("Project not found.")

        connection.execute(
            """
            INSERT INTO source_records (
                id, project_id, source_type, content,
                clarification_id, analysis_run_id, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                source_id,
                project_id,
                source_type,
                content,
                clarification_id,
                analysis_run_id,
                created_at,
            ),
        )

    return get_source_record(source_id)


def get_source_record(source_record_id):
    with get_connection() as connection:
        record = connection.execute(
            "SELECT * FROM source_records WHERE id = ?",
            (source_record_id,),
        ).fetchone()

    return dict(record) if record else None


def list_source_records(project_id, source_type=None):
    with get_connection() as connection:
        if source_type:
            records = connection.execute(
                """
                SELECT * FROM source_records
                WHERE project_id = ? AND source_type = ?
                ORDER BY created_at ASC
                """,
                (project_id, source_type),
            ).fetchall()
        else:
            records = connection.execute(
                """
                SELECT * FROM source_records
                WHERE project_id = ?
                ORDER BY created_at ASC
                """,
                (project_id,),
            ).fetchall()

    return [dict(record) for record in records]


def link_requirement_to_source(
    requirement_id,
    source_record_id,
    relationship="Supports",
):
    """Connect a requirement to the source that supports it."""

    if not relationship or not relationship.strip():
        raise ValueError("Relationship cannot be empty.")

    link_id = str(uuid4())
    created_at = _now()

    with get_connection() as connection:
        requirement = connection.execute(
            "SELECT id FROM requirements WHERE id = ?",
            (requirement_id,),
        ).fetchone()

        source = connection.execute(
            "SELECT id FROM source_records WHERE id = ?",
            (source_record_id,),
        ).fetchone()

        if requirement is None:
            raise ValueError("Requirement not found.")

        if source is None:
            raise ValueError("Source record not found.")

        connection.execute(
            """
            INSERT OR IGNORE INTO requirement_source_links (
                id, requirement_id, source_record_id,
                relationship, created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                link_id,
                requirement_id,
                source_record_id,
                relationship,
                created_at,
            ),
        )

    return get_requirement_sources(requirement_id)


def get_requirement_sources(requirement_id):
    with get_connection() as connection:
        records = connection.execute(
            """
            SELECT
                s.id AS source_record_id,
                s.project_id,
                s.source_type,
                s.content,
                s.clarification_id,
                s.analysis_run_id,
                s.created_at,
                l.relationship
            FROM requirement_source_links AS l
            JOIN source_records AS s
                ON s.id = l.source_record_id
            WHERE l.requirement_id = ?
            ORDER BY l.created_at ASC
            """,
            (requirement_id,),
        ).fetchall()

    return [dict(record) for record in records]


def get_project_requirement_traceability(project_id):
    """Return project requirements with their linked source records."""

    with get_connection() as connection:
        requirements = connection.execute(
            """
            SELECT * FROM requirements
            WHERE project_id = ?
            ORDER BY created_at ASC
            """,
            (project_id,),
        ).fetchall()

    result = []

    for requirement in requirements:
        requirement_data = dict(requirement)
        requirement_data["sources"] = get_requirement_sources(
            requirement["id"]
        )
        result.append(requirement_data)

    return result
