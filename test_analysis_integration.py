
from database import init_db
from services.project_service import create_project, delete_project
from services.analysis_integration_service import run_requirement_analysis
from services.source_tracking_service import (
    get_project_requirement_traceability,
    list_source_records,
)
from services.analysis_finding_service import list_findings
from services.finding_clarification_service import (
    get_finding_clarifications,
    get_clarification_findings,
)


init_db()

project = create_project(
    name="Analysis Integration Test",
    category="Healthcare",
    original_request=(
        "Build a website with appointment booking. "
        "Users should be able to book appointments online."
    ),
)

print("\n1. PROJECT CREATED")

result = run_requirement_analysis(
    project_id=project["id"],
    original_request=project["original_request"],
)

print("\n2. ANALYSIS COMPLETED")
print("Execution mode:", result["execution_mode"])
print("Analysis label:", result["analysis_label"])

print("\n3. SOURCE RECORD")
print(result["source_record"])

print("\n4. SAVED REQUIREMENTS")
print("Total:", len(result["requirements"]))
for requirement in result["requirements"]:
    print(
        requirement["requirement_code"],
        "-",
        requirement["title"],
    )

print("\n5. REQUIREMENT SOURCE TRACEABILITY")
traceability = get_project_requirement_traceability(
    project["id"]
)
for item in traceability:
    print(item)

print("\n6. ANALYSIS FINDINGS")
findings = list_findings(project["id"])
for finding in findings:
    print(
        finding["finding_type"],
        "-",
        finding["title"],
    )

print("\n7. CLARIFICATION QUESTIONS")
print("Total:", len(result["clarification_questions"]))

for question in result["clarification_questions"]:
    print("-", question["question"])

print("\n8. FINDING-TO-QUESTION CONNECTIONS")

print(
    "Links created:",
    result.get("linked_questions_count", "Not returned"),
)

total_links = 0

for finding in findings:
    linked_questions = get_finding_clarifications(
        finding["id"]
    )

    print("\nFinding:", finding["title"])

    if linked_questions:
        for question in linked_questions:
            print(
                "  Related question:",
                question["question"],
            )
            total_links += 1
    else:
        print("  No related clarification question found.")

print("\nTotal retrieved finding-question links:", total_links)

print("\n9. REVERSE CONNECTION CHECK")

for question in result["clarification_questions"]:
    linked_findings = get_clarification_findings(
        question["id"]
    )

    if linked_findings:
        print("\nQuestion:", question["question"])

        for finding in linked_findings:
            print(
                "  Addresses finding:",
                finding["title"],
            )

print("\n10. ACCEPTANCE CRITERIA")
print("Total:", len(result["acceptance_criteria"]))

print("\n11. EVIDENCE GUIDANCE")
print("Total:", len(result["evidence_guidance"]))

print("\n12. ORIGINAL SOURCE RECORDS")
sources = list_source_records(project["id"])
for source in sources:
    print(source["source_type"], "-", source["content"])

delete_project(project["id"])

print("\n13. TEST PROJECT CLEANED UP")
print("True")
