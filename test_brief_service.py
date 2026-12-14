
from database import init_db
from services.project_service import create_project, delete_project
from services.sample_engine import analyze_request
from services.requirement_service import save_analysis_requirements
from services.clarification_service import (
    save_analysis_questions,
    list_unanswered_clarifications,
    update_client_response
)
from services.brief_service import (
    generate_project_brief,
    list_brief_versions,
    update_brief_version
)

init_db()

project = create_project(
    name="Brief Service Test",
    category="E-commerce",
    original_request=(
        "Create an online store where customers can browse products, "
        "add items to a cart and make payments."
    )
)

print("\n1. PROJECT CREATED")

analysis = analyze_request(project["original_request"])

requirements = save_analysis_requirements(
    project["id"],
    analysis
)

questions = save_analysis_questions(
    project["id"],
    analysis
)

print("\n2. REQUIREMENTS AND QUESTIONS SAVED")
print("Requirements:", len(requirements))
print("Questions:", len(questions))

unanswered = list_unanswered_clarifications(project["id"])

if unanswered:
    update_client_response(
        unanswered[0]["id"],
        "Customers should be able to pay using supported online payment methods."
    )

print("\n3. CLIENT RESPONSE ADDED")

brief = generate_project_brief(
    project["id"],
    analysis
)

print("\n4. PROJECT BRIEF GENERATED")
print("Version:", brief["version_number"])
print("Status:", brief["status"])
print("Acceptance criteria:", len(brief["acceptance_criteria"]))

edited_content = (
    brief["brief_content"]
    + "\n\n## Additional Review Note\nConfirm the payment workflow with the client."
)

updated = update_brief_version(
    brief["id"],
    brief_content=edited_content
)

print("\n5. DRAFT BRIEF EDITED")
print("Review note added:", "Additional Review Note" in updated["brief_content"])

versions = list_brief_versions(project["id"])

print("\n6. BRIEF VERSION HISTORY")
print("Total versions:", len(versions))

delete_project(project["id"])

print("\n7. TEST PROJECT CLEANED UP")
print("True")
