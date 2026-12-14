
from services.project_service import create_project, delete_project
from services.source_tracking_service import add_source_record
from services.analysis_finding_service import (
    create_finding,
    get_finding,
    list_findings,
    update_finding,
    get_finding_summary,
)

project = create_project(
    name="Analysis Finding Test",
    category="Website",
    original_request="Build a website with appointment booking."
)

source = add_source_record(
    project_id=project["id"],
    source_type="Original Client Statement",
    content="Build a website with appointment booking."
)

print("\n1. PROJECT AND SOURCE CREATED")

finding = create_finding(
    project_id=project["id"],
    finding_type="Ambiguity",
    title="Appointment booking details are unclear",
    description=(
        "The client has not specified whether users can "
        "choose their appointment time."
    ),
    source_record_ids=[source["id"]],
    severity="Medium",
)

print("\n2. FINDING CREATED")
print(finding)

print("\n3. FINDING RETRIEVED")
print(get_finding(finding["id"]))

updated = update_finding(
    finding["id"],
    status="Under Review",
    resolution_note="Waiting for client clarification."
)

print("\n4. FINDING UPDATED")
print(updated)

print("\n5. PROJECT FINDINGS")
print(list_findings(project["id"]))

print("\n6. FINDING SUMMARY")
print(get_finding_summary(project["id"]))

delete_project(project["id"])

print("\n7. TEST PROJECT CLEANED UP")
print("True")
