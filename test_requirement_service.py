
from database import init_db
from services.project_service import create_project, delete_project
from services.sample_engine import analyze_request
from services.requirement_service import (
    save_analysis_requirements,
    list_requirements,
    update_requirement,
    delete_requirement,
    get_requirement_history,
)
from services.source_tracking_service import (
    add_source_record,
    get_requirement_sources,
)

init_db()

project = create_project(
    name="Requirement Service Test",
    category="E-commerce",
    original_request=(
        "Create an online store where customers can browse "
        "products, add items to a cart and make payments."
    )
)

print("\n1. PROJECT CREATED")

source = add_source_record(
    project_id=project["id"],
    source_type="Original Client Statement",
    content=project["original_request"],
)

print("\n2. ORIGINAL SOURCE RECORD CREATED")
print(source)

analysis = analyze_request(project["original_request"])

print("\n3. SAMPLE ANALYSIS COMPLETED")
print("Generated requirements:", len(analysis["requirements"]))

saved = save_analysis_requirements(project["id"], analysis)

print("\n4. REQUIREMENTS SAVED")
print("Saved requirements:", len(saved))

requirements = list_requirements(project["id"])

print("\n5. REQUIREMENTS RETRIEVED")
for requirement in requirements[:5]:
    print(
        requirement["requirement_code"],
        "-",
        requirement["title"]
    )

if requirements:
    first = requirements[0]

    updated = update_requirement(
        first["id"],
        priority="High",
        change_reason="Testing requirement editing."
    )

    print("\n6. REQUIREMENT UPDATED")
    print("Updated priority:", updated["priority"])

    # Link the first requirement to its original client source.
    from services.source_tracking_service import link_requirement_to_source

    link_requirement_to_source(
        requirement_id=first["id"],
        source_record_id=source["id"],
        relationship="Supports",
    )

    print("\n7. REQUIREMENT SOURCE LINKED")
    print(get_requirement_sources(first["id"]))

    print("\n8. REQUIREMENT HISTORY")
    print(get_requirement_history(first["id"]))

    deleted = delete_requirement(first["id"])

    print("\n9. REQUIREMENT DEACTIVATED")
    print(deleted)

delete_project(project["id"])

print("\n10. TEST PROJECT CLEANED UP")
print("True")
