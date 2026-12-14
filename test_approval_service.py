
from database import init_db
from services.project_service import create_project, get_project, delete_project
from services.sample_engine import analyze_request
from services.requirement_service import save_analysis_requirements
from services.brief_service import generate_project_brief, update_brief_version
from services.approval_service import (
    record_approval,
    list_approvals,
    get_latest_approval,
    get_approved_baseline
)

init_db()

project = create_project(
    name="Approval Service Test",
    category="Business Website",
    original_request=(
        "Create a business website with a homepage, services page "
        "and contact form."
    )
)

print("\n1. PROJECT CREATED")

analysis = analyze_request(project["original_request"])
save_analysis_requirements(project["id"], analysis)

brief = generate_project_brief(project["id"], analysis)

print("\n2. DRAFT BRIEF CREATED")
print("Version:", brief["version_number"])
print("Status:", brief["status"])

approval = record_approval(
    project_id=project["id"],
    brief_version_id=brief["id"],
    decision="approved",
    reviewer_notes="Requirements reviewed and approved."
)

print("\n3. APPROVAL RECORDED")
print("Decision:", approval["decision"])

updated_project = get_project(project["id"])
print("\n4. PROJECT STATUS")
print(updated_project["status"])

baseline = get_approved_baseline(project["id"])

print("\n5. APPROVED BASELINE")
print("Baseline version:", baseline["version_number"])
print("Baseline status:", baseline["status"])

history = list_approvals(project["id"])
latest = get_latest_approval(project["id"])

print("\n6. APPROVAL HISTORY")
print("Total approval records:", len(history))
print("Latest decision:", latest["decision"])

try:
    update_brief_version(
        brief["id"],
        brief_content="Attempt to change the approved brief."
    )
except ValueError as error:
    print("\n7. APPROVED BRIEF EDIT PROTECTION")
    print(error)

delete_project(project["id"])

print("\n8. TEST PROJECT CLEANED UP")
print("True")
