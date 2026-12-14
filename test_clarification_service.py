
from database import init_db, get_connection

from services.project_service import create_project, delete_project
from services.sample_engine import analyze_request

from services.clarification_service import (
    save_analysis_questions,
    list_clarifications,
    list_unanswered_clarifications,
    update_client_response,
    delete_clarification,
)


init_db()

project = create_project(
    name="Clarification Service Test",
    category="Website",
    original_request=(
        "Create a website for a business. "
        "The website should allow visitors to view services "
        "and contact the business."
    )
)

print("\n1. PROJECT CREATED")

analysis = analyze_request(project["original_request"])

saved = save_analysis_questions(project["id"], analysis)

print("\n2. CLARIFICATION QUESTIONS SAVED")
print("Saved questions:", len(saved))

questions = list_clarifications(project["id"])

print("\n3. QUESTIONS RETRIEVED")
print("Total questions:", len(questions))

unanswered = list_unanswered_clarifications(project["id"])

print("\n4. UNANSWERED QUESTIONS")
print("Unanswered:", len(unanswered))


if unanswered:
    first = unanswered[0]

    response = update_client_response(
        first["id"],
        "The website should support desktop and mobile screens."
    )

    print("\n5. CLIENT RESPONSE SAVED")
    print("Status:", response["status"])
    print("Response:", response["client_response"])


remaining = list_unanswered_clarifications(project["id"])

print("\n6. REMAINING UNANSWERED QUESTIONS")
print("Unanswered:", len(remaining))


# Verify history and source records BEFORE deleting the clarification.
with get_connection() as connection:

    history = connection.execute(
        """
        SELECT *
        FROM clarification_history
        WHERE clarification_id = ?
        ORDER BY created_at ASC
        """,
        (first["id"],)
    ).fetchall()

    print("\n7. CLARIFICATION RESPONSE HISTORY")
    for record in history:
        print(dict(record))

    sources = connection.execute(
        """
        SELECT *
        FROM source_records
        WHERE project_id = ?
          AND source_type = 'Client Clarification'
        ORDER BY created_at ASC
        """,
        (project["id"],)
    ).fetchall()

    print("\n8. CLIENT CLARIFICATION SOURCE RECORDS")
    for record in sources:
        print(dict(record))


# Delete only after verifying the history.
deleted = delete_clarification(first["id"])

print("\n9. CLARIFICATION DELETE TEST")
print(deleted)

delete_project(project["id"])

print("\n10. TEST PROJECT CLEANED UP")
print("True")
