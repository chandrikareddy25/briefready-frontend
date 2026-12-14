
from pathlib import Path

from services.project_service import get_project, update_project
from utils.file_handler import (
    save_uploaded_file,
    delete_uploaded_file
)
from utils.document_parser import extract_document_text


def process_request_document(
    project_id,
    uploaded_file,
    request_action="replace"
):
    """
    Save an uploaded client document, extract its text,
    and update the project's original request.

    request_action:
        replace = replace the existing request
        append  = add extracted text to the existing request
    """

    project = get_project(project_id)

    if not project:
        raise ValueError("Project was not found.")

    if request_action not in {"replace", "append"}:
        raise ValueError(
            "Request action must be 'replace' or 'append'."
        )

    # First save the uploaded file and register it in SQLite.
    saved_file = save_uploaded_file(
        project_id,
        uploaded_file
    )

    try:
        # Extract text from the saved document.
        extraction_result = extract_document_text(
            saved_file["stored_path"]
        )

        extracted_text = extraction_result["extracted_text"]

        # Prepare the updated original request.
        existing_request = str(
            project.get("original_request") or ""
        ).strip()

        if request_action == "append" and existing_request:
            updated_request = (
                existing_request
                + "\n\n"
                + extracted_text
            )
        else:
            updated_request = extracted_text

        # Save the updated request to the project.
        updated_project = update_project(
            project_id,
            original_request=updated_request
        )

        if not updated_project:
            raise RuntimeError(
                "The project request could not be updated."
            )

        return {
            "success": True,
            "project_id": project_id,
            "file_id": saved_file["id"],
            "filename": saved_file["original_filename"],
            "file_type": extraction_result["file_type"],
            "extracted_text": extracted_text,
            "character_count": extraction_result["character_count"],
            "request_action": request_action,
            "updated_request": updated_request
        }

    except Exception:
        # If extraction or project update fails,
        # remove the uploaded file and its database record.
        delete_uploaded_file(saved_file["id"])
        raise
