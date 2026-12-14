
from database import init_db
from services.project_service import create_project, delete_project
from services.sample_engine import analyze_request
from services.requirement_service import save_analysis_requirements
from services.brief_service import generate_project_brief
from services.approval_service import record_approval
from services.scope_service import (
    record_scope_change,
    get_scope_change,
    list_scope_changes,
    update_scope_change_status,
    compare_with_approved_baseline
)

init_db()

project = create_project(
    name="Scope Service Test",
    category="E-commerce",
    original_request=(
        "Create an online store with product listings, "
        "shopping cart and customer checkout."
    )
)

print("\n1. PROJECT CREATED")

analysis = analyze_request(project["original_request"])
save_analysis_requirements(project["id"], analysis)

brief = generate_project_brief(project["id"], analysis)

record_approval(
    project_id=project["id"],
    brief_version_id=brief["id"],
    decision="approved",
    reviewer_notes="Initial requirements approved."
)

print("\n2. APPROVED BASELINE CREATED")

change = record_scope_change(
    project_id=project["id"],
    title="Add customer loyalty points",
    description=(
        "Add a loyalty points system so customers earn "
        "points on purchases and redeem them later."
    ),
    change_type="Additional Requirement",
    impact_description="May require additional development and testing."
)

print("\n3. SCOPE CHANGE RECORDED")
print("Title:", change["title"])
print("Status:", change["status"])

comparison = compare_with_approved_baseline(
    project["id"],
    change["description"]
)

print("\n4. BASELINE COMPARISON")
print("Baseline available:", comparison["baseline_available"])
print("Assessment:", comparison["assessment"])
print("Related criteria:", len(comparison["related_criteria"]))

updated = update_scope_change_status(
    change["id"],
    "Accepted"
)

print("\n5. SCOPE CHANGE STATUS UPDATED")
print("Status:", updated["status"])

retrieved = get_scope_change(change["id"])
history = list_scope_changes(project["id"])

print("\n6. SCOPE CHANGE HISTORY")
print("Retrieved:", retrieved["title"])
print("Total changes:", len(history))

delete_project(project["id"])

print("\n7. TEST PROJECT CLEANED UP")
print("True")

