
import uuid
from datetime import datetime, timezone

from database import get_connection


def current_timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def add_clarification(
    project_id,
    question,
    requirement_id=None
):
    question = str(question or "").strip()

    if not question:
        raise ValueError("Clarification question is required.")

    clarification_id = str(uuid.uuid4())
    timestamp = current_timestamp()

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO clarifications (
                id, project_id, requirement_id,
                question, client_response, status,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                clarification_id,
                project_id,
                requirement_id,
                question,
                "",
                "Unanswered",
                timestamp,
                timestamp
            )
        )

    return get_clarification(clarification_id)


def get_clarification(clarification_id):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT * FROM clarifications
            WHERE id = ?
            """,
            (clarification_id,)
        ).fetchone()

    return dict(row) if row else None


def list_clarifications(project_id):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT * FROM clarifications
            WHERE project_id = ?
            ORDER BY created_at ASC
            """,
            (project_id,)
        ).fetchall()

    return [dict(row) for row in rows]


def list_unanswered_clarifications(project_id):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT * FROM clarifications
            WHERE project_id = ?
              AND status = 'Unanswered'
            ORDER BY created_at ASC
            """,
            (project_id,)
        ).fetchall()

    return [dict(row) for row in rows]



def update_client_response(clarification_id, response):
    import uuid

    response = str(response or "").strip()

    if not response:
        raise ValueError("Client response cannot be empty.")

    timestamp = current_timestamp()

    with get_connection() as connection:
        clarification = connection.execute(
            """
            SELECT id, project_id, client_response
            FROM clarifications
            WHERE id = ?
            """,
            (clarification_id,)
        ).fetchone()

        if clarification is None:
            return None

        previous_response = clarification["client_response"]

        # Preserve the response change in clarification history.
        if previous_response != response:
            connection.execute(
                """
                INSERT INTO clarification_history (
                    id,
                    clarification_id,
                    previous_response,
                    new_response,
                    changed_by,
                    change_reason,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(uuid.uuid4()),
                    clarification_id,
                    previous_response,
                    response,
                    "Client",
                    "Client clarification response submitted or updated.",
                    timestamp
                )
            )

            # Preserve this response as a separate source record.
            connection.execute(
                """
                INSERT INTO source_records (
                    id,
                    project_id,
                    source_type,
                    content,
                    clarification_id,
                    analysis_run_id,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(uuid.uuid4()),
                    clarification["project_id"],
                    "Client Clarification",
                    response,
                    clarification_id,
                    None,
                    timestamp
                )
            )

        connection.execute(
            """
            UPDATE clarifications
            SET client_response = ?,
                status = 'Answered',
                updated_at = ?
            WHERE id = ?
            """,
            (response, timestamp, clarification_id)
        )

    return get_clarification(clarification_id)



def update_clarification_question(clarification_id, question):
    question = str(question or "").strip()

    if not question:
        raise ValueError("Clarification question cannot be empty.")

    timestamp = current_timestamp()

    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE clarifications
            SET question = ?, updated_at = ?
            WHERE id = ?
            """,
            (question, timestamp, clarification_id)
        )

        if cursor.rowcount == 0:
            return None

    return get_clarification(clarification_id)


def delete_clarification(clarification_id):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            DELETE FROM clarifications
            WHERE id = ?
            """,
            (clarification_id,)
        )

    return cursor.rowcount > 0


def save_analysis_questions(project_id, analysis):
    """
    Save generated clarification questions.

    Existing unanswered questions are replaced.
    Answered questions are preserved.
    """
    generated = analysis.get("clarification_questions", [])

    if not isinstance(generated, list):
        raise ValueError("Clarification questions must be a list.")

    with get_connection() as connection:
        connection.execute(
            """
            DELETE FROM clarifications
            WHERE project_id = ?
              AND status = 'Unanswered'
            """,
            (project_id,)
        )

    saved = []

    for item in generated:
        if isinstance(item, dict):
            question = (
                item.get("question")
                or item.get("text")
                or item.get("title")
            )
            requirement_id = item.get("requirement_id")
        else:
            question = str(item or "")
            requirement_id = None

        if not question or not str(question).strip():
            continue

        clarification = add_clarification(
            project_id=project_id,
            question=question,
            requirement_id=requirement_id
        )

        saved.append(clarification)

    return saved
