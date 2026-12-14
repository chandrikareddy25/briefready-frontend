
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from database import get_connection
from services.project_service import get_project
from utils.document_parser import validate_document_type


BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def create_upload_directory():
    """Create the uploads directory if it does not exist."""
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def sanitize_filename(filename):
    """Remove unsafe characters from a filename."""

    name = Path(str(filename)).name
    name = re.sub(r"[^a-zA-Z0-9._-]", "_", name)
    name = name.strip("._")

    return name or "uploaded_document"


def validate_uploaded_file(filename, file_size):
    """Validate document format and file size."""

    validate_document_type(filename)

    if file_size <= 0:
        raise ValueError("The uploaded file is empty.")

    if file_size > MAX_FILE_SIZE:
        raise ValueError("File size exceeds the 10 MB limit.")

    return True


def save_uploaded_file(project_id, uploaded_file):
    """
    Save a PDF or DOCX upload and register it in SQLite.

    Supports Streamlit UploadedFile objects and compatible
    file-like objects with a name and getvalue() method.
    """

    project = get_project(project_id)

    if not project:
        raise ValueError("Project was not found.")

    if not uploaded_file or not getattr(uploaded_file, "name", None):
        raise ValueError("No file was provided.")

    original_filename = Path(uploaded_file.name).name

    file_bytes = uploaded_file.getvalue()

    if not isinstance(file_bytes, bytes):
        raise ValueError("Invalid uploaded file content.")

    validate_uploaded_file(
        original_filename,
        len(file_bytes)
    )

    create_upload_directory()

    file_id = str(uuid.uuid4())
    safe_name = sanitize_filename(original_filename)

    stored_filename = f"{file_id}_{safe_name}"
    stored_path = UPLOAD_DIR / stored_filename

    file_type = (
        Path(original_filename)
        .suffix
        .lower()
        .replace(".", "")
    )

    relative_path = str(stored_path.relative_to(BASE_DIR))

    timestamp = datetime.now(timezone.utc).isoformat(
        timespec="seconds"
    )

    try:
        # Save the uploaded file to disk.
        stored_path.write_bytes(file_bytes)

        # Register the uploaded file in SQLite.
        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO source_files
                (
                    id,
                    project_id,
                    original_filename,
                    stored_path,
                    file_type,
                    uploaded_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    file_id,
                    project_id,
                    original_filename,
                    relative_path,
                    file_type.upper(),
                    timestamp
                )
            )

    except Exception:
        # Remove the physical file if database insertion fails.
        if stored_path.exists():
            stored_path.unlink()

        raise

    return {
        "id": file_id,
        "project_id": project_id,
        "original_filename": original_filename,
        "stored_path": str(stored_path),
        "file_type": file_type.upper(),
        "file_size": len(file_bytes)
    }


def list_project_files(project_id):
    """Return all uploaded files belonging to a project."""

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM source_files
            WHERE project_id = ?
            ORDER BY uploaded_at DESC
            """,
            (project_id,)
        ).fetchall()

    return [dict(row) for row in rows]


def get_source_file(file_id):
    """Retrieve one uploaded file's database record."""

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM source_files
            WHERE id = ?
            """,
            (file_id,)
        ).fetchone()

    return dict(row) if row else None


def delete_uploaded_file(file_id):
    """Delete a registered upload and its physical file."""

    file_record = get_source_file(file_id)

    if not file_record:
        return False

    stored_path = (BASE_DIR / file_record["stored_path"]).resolve()
    resolved_upload_dir = UPLOAD_DIR.resolve()

    # Prevent deletion outside the uploads directory.
    if resolved_upload_dir not in stored_path.parents:
        raise ValueError("Invalid upload file path.")

    # Delete the physical file first.
    if stored_path.exists():
        stored_path.unlink()

    # Delete the database record.
    with get_connection() as connection:
        connection.execute(
            """
            DELETE FROM source_files
            WHERE id = ?
            """,
            (file_id,)
        )

    return True
