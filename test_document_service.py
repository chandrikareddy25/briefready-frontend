
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from docx import Document

from database import init_db
from services.project_service import create_project, get_project, delete_project
from services.document_service import process_request_document
from utils.file_handler import delete_uploaded_file


init_db()

project = create_project(
    name="Document Integration Test",
    category="Business Website",
    original_request="Existing client request."
)

print("\n1. TEST PROJECT CREATED")

with TemporaryDirectory() as temp_dir:

    # Create a real DOCX document.
    document_path = Path(temp_dir) / "client_request.docx"

    document = Document()
    document.add_heading("Client Website Requirements", level=1)
    document.add_paragraph(
        "Create a business website with a homepage, "
        "services section and contact form."
    )
    document.save(document_path)

    # Read the document into a file-like upload object.
    with open(document_path, "rb") as file:
        document_bytes = file.read()

    uploaded_file = BytesIO(document_bytes)
    uploaded_file.name = "client_request.docx"

    print("\n2. PROCESS DOCUMENT")

    result = process_request_document(
        project_id=project["id"],
        uploaded_file=uploaded_file,
        request_action="replace"
    )

    print("Success:", result["success"])
    print("Filename:", result["filename"])
    print("File type:", result["file_type"])
    print("Extracted text:", result["character_count"], "characters")

    print("\n3. CHECK EXTRACTED CONTENT")

    print(
        "Homepage found:",
        "homepage" in result["extracted_text"].lower()
    )

    print(
        "Contact form found:",
        "contact form" in result["extracted_text"].lower()
    )

    print("\n4. CHECK PROJECT UPDATE")

    updated_project = get_project(project["id"])

    print(
        "Request updated:",
        "homepage" in updated_project["original_request"].lower()
    )

    print(
        "Existing request replaced:",
        updated_project["original_request"] != "Existing client request."
    )

    print("\n5. CHECK UPLOADED FILE RECORD")

    from utils.file_handler import list_project_files

    files = list_project_files(project["id"])

    print("Uploaded files:", len(files))

    # Remove the physical upload and its source_files record.
    if result["file_id"]:
        delete_uploaded_file(result["file_id"])

    print("\n6. CLEANUP")

    delete_project(project["id"])

    print("Test project cleaned up.")
    print("True")
