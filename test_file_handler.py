
from io import BytesIO

from database import init_db
from services.project_service import create_project, delete_project
from utils.file_handler import (
    save_uploaded_file,
    list_project_files,
    get_source_file,
    delete_uploaded_file,
    validate_uploaded_file
)


init_db()

project = create_project(
    name="File Handler Test",
    category="Business Website",
    original_request="Create a website for a small business."
)

print("\n1. TEST PROJECT CREATED")

# Create a small in-memory PDF-like upload for testing
# The file handler validates its extension and size.
# Document parsing is tested separately in Step 2D.1.

uploaded_file = BytesIO(b"Test PDF upload content")
uploaded_file.name = "client_request.pdf"

saved_file = save_uploaded_file(
    project["id"],
    uploaded_file
)

print("\n2. FILE SAVED")
print("Filename:", saved_file["original_filename"])
print("File type:", saved_file["file_type"])
print("File exists:", __import__("pathlib").Path(
    saved_file["stored_path"]
).exists())

print("\n3. DATABASE RECORD")

files = list_project_files(project["id"])
print("Files registered:", len(files))

record = get_source_file(saved_file["id"])
print("Record retrieved:", record is not None)

print("\n4. VALIDATION CHECK")

try:
    validate_uploaded_file("request.txt", 100)
except ValueError:
    print("Unsupported format correctly rejected.")

try:
    validate_uploaded_file("large.pdf", 11 * 1024 * 1024)
except ValueError:
    print("Oversized file correctly rejected.")

print("\n5. DELETE UPLOAD")

deleted = delete_uploaded_file(saved_file["id"])

print("Deleted:", deleted)
print("Record removed:", get_source_file(saved_file["id"]) is None)

delete_project(project["id"])

print("\n6. TEST PROJECT CLEANED UP")
print("True")
