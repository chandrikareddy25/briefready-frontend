
from database import init_db
from services.project_service import create_project, delete_project
from services.report_service import (
    generate_final_report,
    get_report,
    list_reports
)

init_db()

project = create_project(
    name="Report Service Test",
    category="Business Website",
    original_request=(
        "Create a business website with a homepage, "
        "services section and contact form."
    )
)

print("\n1. TEST PROJECT CREATED")

report = generate_final_report(project["id"])

print("\n2. REPORT GENERATED")
print("Report type:", report["report_type"])
print("Report ID:", report["id"])
print("Content length:", len(report["report_content"]))

print("\n3. REPORT CONTENT CHECK")

checks = [
    "Project Overview",
    "Requirements Summary",
    "Approved Requirements Baseline",
    "Submitted Delivery Evidence",
    "Evidence Assessment",
    "Scope Changes",
    "Important Limitations"
]

for section in checks:
    print(section, ":", section in report["report_content"])

print("\n4. RETRIEVE SAVED REPORT")

saved_report = get_report(report["id"])

print("Report retrieved:", saved_report is not None)

history = list_reports(project["id"])

print("\n5. REPORT HISTORY")
print("Total reports:", len(history))

delete_project(project["id"])

print("\n6. TEST PROJECT CLEANED UP")
print("True")
