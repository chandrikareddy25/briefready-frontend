
from database import init_db
from services.project_service import create_project, delete_project
from services.source_tracking_service import add_source_record
from services.analysis_finding_service import create_finding
from services.clarification_service import add_clarification
from services.finding_clarification_service import (
    link_finding_to_clarification,
    get_finding_clarifications,
    get_clarification_findings,
    unlink_finding_from_clarification,
)

init_db()

project = create_project(
    name="Finding Clarification Test",
    category="Healthcare",
    original_request="Build a website with appointment booking.",
)

source = add_source_record(
    project_id=project["id"],
    source_type="Original Client Statement",
    content=project["original_request"],
)

finding = create_finding(
    project_id=project["id"],
    finding_type="Missing Information",
    title="Booking duration is missing",
    description="The client has not specified appointment duration.",
    source_record_ids=[source["id"]],
)

question = add_clarification(
    project_id=project["id"],
    question="How long should each appointment last?",
)

print("\n1. PROJECT, FINDING AND QUESTION CREATED")

link_id = link_finding_to_clarification(
    finding["id"],
    question["id"],
)

print("\n2. FINDING LINKED TO CLARIFICATION")
print("Link ID:", link_id)

print("\n3. CLARIFICATIONS FOR FINDING")
print(get_finding_clarifications(finding["id"]))

print("\n4. FINDINGS FOR CLARIFICATION")
print(get_clarification_findings(question["id"]))

print("\n5. RELATIONSHIP REMOVAL")
print(unlink_finding_from_clarification(
    finding["id"],
    question["id"],
))

delete_project(project["id"])

print("\n6. TEST PROJECT CLEANED UP")
print("True")
