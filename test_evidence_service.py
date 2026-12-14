
from database import init_db
from services.project_service import create_project, delete_project
from services.sample_engine import analyze_request
from services.requirement_service import save_analysis_requirements
from services.evidence_service import (
    add_evidence,
    get_evidence,
    list_evidence,
    link_evidence_to_requirement,
    get_evidence_requirements,
    list_project_evidence_with_requirements,
    delete_evidence
)

init_db()

project = create_project(
    name="Evidence Service Test",
    category="Business Website",
    original_request=(
        "Create a business website with a homepage, "
        "services page and contact form."
    )
)

print("\n1. PROJECT CREATED")

analysis = analyze_request(project["original_request"])

requirements = save_analysis_requirements(
    project["id"],
    analysis
)

print("\n2. REQUIREMENTS SAVED")
print("Requirements:", len(requirements))

evidence = add_evidence(
    project_id=project["id"],
    title="Homepage Screenshot",
    description="Screenshot showing the completed homepage.",
    evidence_type="Image",
    file_path="test_uploads/homepage.png"
)

print("\n3. EVIDENCE RECORDED")
print("Evidence title:", evidence["title"])

if requirements:
    link_evidence_to_requirement(
        evidence["id"],
        requirements[0]["id"]
    )

    print("\n4. EVIDENCE LINKED TO REQUIREMENT")

linked = get_evidence_requirements(evidence["id"])

print("Linked requirements:", len(linked))

retrieved = get_evidence(evidence["id"])
print("\n5. EVIDENCE RETRIEVED")
print(retrieved["evidence_type"])

all_evidence = list_evidence(project["id"])
print("\n6. PROJECT EVIDENCE")
print("Total evidence items:", len(all_evidence))

detailed = list_project_evidence_with_requirements(project["id"])
print("Linked requirements in project view:",
      len(detailed[0]["linked_requirements"]))

deleted = delete_evidence(evidence["id"])

print("\n7. EVIDENCE DELETED")
print(deleted)

delete_project(project["id"])

print("\n8. TEST PROJECT CLEANED UP")
print("True")
