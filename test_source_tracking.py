
from services.source_tracking_service import (
    add_source_record,
    list_source_records,
)

from services.project_service import list_projects


projects = list_projects()

if not projects:
    print("No project found. Create a project before testing.")
else:
    project_id = projects[0]["id"]

    record = add_source_record(
        project_id=project_id,
        source_type="Original Client Statement",
        content="The client wants a website with an appointment booking feature.",
    )

    print("Source record created successfully:")
    print(record)

    print("\nAll project source records:")
    print(list_source_records(project_id))
