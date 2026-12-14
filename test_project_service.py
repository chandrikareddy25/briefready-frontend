
from database import init_db
from services.project_service import (
    create_project,
    get_project,
    list_projects,
    update_project,
    update_project_status,
    delete_project
)


# Ensure the database exists.
init_db()

# 1. Create a project.
project = create_project(
    name="Sample Corporate Website",
    category="Business Website",
    original_request=(
        "Create a professional website with services "
        "and a contact form."
    )
)

print("\n1. PROJECT CREATED")
print(project)

# 2. Retrieve the project.
retrieved = get_project(project["id"])

print("\n2. PROJECT RETRIEVED")
print(retrieved["name"])

# 3. Update project details.
updated = update_project(
    project["id"],
    name="Updated Corporate Website"
)

print("\n3. PROJECT UPDATED")
print(updated["name"])

# 4. Update project status.
status_updated = update_project_status(
    project["id"],
    "Clarification"
)

print("\n4. STATUS UPDATED")
print(status_updated["status"])

# 5. List projects.
projects = list_projects()

print("\n5. PROJECT LIST")
print("Total projects:", len(projects))

# 6. Delete the test project.
deleted = delete_project(project["id"])

print("\n6. TEST PROJECT DELETED")
print(deleted)
