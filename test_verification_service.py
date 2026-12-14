
from database import init_db
from services.project_service import create_project, delete_project
from services.sample_engine import analyze_request
from services.requirement_service import save_analysis_requirements
from services.brief_service import generate_project_brief
from services.approval_service import record_approval
from services.evidence_service import (
    add_evidence,
    link_evidence_to_requirement
)
from services.verification_service import (
    verify_project_evidence,
    list_assessments,
    update_human_review
)

init_db()

project = create_project(
    name="Verification Service Test",
    category="Business Website",
    original_request=(
        "Create a business website with a homepage, services page "
        "and contact form."
    )
)

print("\n1. PROJECT CREATED")

analysis = analyze_request(project["original_request"])

requirements = save_analysis_requirements(
    project["id"],
    analysis
)

brief = generate_project_brief(
    project["id"],
    analysis
)

print("\n2. PROJECT BRIEF CREATED")

record_approval(
    project_id=project["id"],
    brief_version_id=brief["id"],
    decision="approved",
    reviewer_notes="Baseline approved for verification."
)

print("\n3. BASELINE APPROVED")

if requirements:
    evidence = add_evidence(
        project_id=project["id"],
        title=requirements[0]["title"],
        description=(
            "Screenshot and demonstration notes for "
            + requirements[0]["title"]
        ),
        evidence_type="Image",
        file_path="test_uploads/sample_evidence.png"
    )

    link_evidence_to_requirement(
        evidence["id"],
        requirements[0]["id"]
    )

    print("\n4. EVIDENCE SUBMITTED AND LINKED")

    result = verify_project_evidence(project["id"])

    print("\n5. VERIFICATION COMPLETED")
    print("Baseline version:", result["baseline_version"])
    print("Summary:", result["summary"])

    for assessment in result["assessments"]:
        print(
            assessment["assessment_status"],
            "-",
            assessment["explanation"]
        )

    print("\n6. CRITERIA WITHOUT EVIDENCE")
    print("Count:", len(result["uncovered_criteria"]))

    saved = list_assessments(project["id"])

    print("\n7. SAVED ASSESSMENTS")
    print("Total:", len(saved))

    if saved:
        reviewed = update_human_review(
            saved[0]["id"],
            "Accepted"
        )

        print("\n8. HUMAN REVIEW")
        print("Review status:", reviewed["human_review_status"])

delete_project(project["id"])

print("\n9. TEST PROJECT CLEANED UP")
print("True")
