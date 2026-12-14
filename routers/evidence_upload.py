from pathlib import Path
import mimetypes

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from services.project_service import get_project
from services.evidence_service import (
    add_evidence,
    get_evidence,
    link_evidence_to_requirement,
    get_evidence_requirements,
    delete_evidence,
)
from utils.evidence_uploads import (
    MAX_EVIDENCE_FILE_SIZE,
    save_evidence_file,
    resolve_evidence_file,
    delete_evidence_file,
)

router = APIRouter()


@router.post("/api/projects/{project_id}/evidence/upload", status_code=201)
async def upload_project_evidence(
    project_id: str,
    file: UploadFile = File(...),
    title: str = Form(...),
    description: str = Form(""),
    evidence_type: str = Form("Other"),
    requirement_id: str = Form(""),
):
    """
    Upload a real evidence file, register its metadata and optionally
    link it to a requirement in the same project.
    """
    if get_project(project_id) is None:
        raise HTTPException(status_code=404, detail="Project not found")

    if not file.filename:
        raise HTTPException(status_code=400, detail="Please select a file.")

    title = str(title or "").strip()
    if not title:
        raise HTTPException(status_code=400, detail="Evidence title is required.")

    content = await file.read(MAX_EVIDENCE_FILE_SIZE + 1)

    try:
        relative_path = save_evidence_file(
            project_id=project_id,
            original_filename=file.filename,
            content=content,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    evidence = None
    try:
        evidence = add_evidence(
            project_id=project_id,
            title=title,
            description=description,
            evidence_type=evidence_type,
            file_path=relative_path,
            external_url=None,
        )

        if requirement_id.strip():
            link_evidence_to_requirement(
                evidence_id=evidence["id"],
                requirement_id=requirement_id.strip(),
            )

        result = get_evidence(evidence["id"])
        result["original_filename"] = Path(file.filename).name
        result["download_url"] = f"/api/evidence/{evidence['id']}/download"
        result["linked_requirements"] = get_evidence_requirements(evidence["id"])
        return result

    except ValueError as error:
        if evidence:
            delete_evidence(evidence["id"])
        else:
            delete_evidence_file(relative_path)
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        if evidence:
            delete_evidence(evidence["id"])
        else:
            delete_evidence_file(relative_path)
        raise


@router.get("/api/evidence/{evidence_id}/download")
def download_evidence_file(evidence_id: str):
    evidence = get_evidence(evidence_id)
    if evidence is None:
        raise HTTPException(status_code=404, detail="Evidence not found")

    try:
        file_path = resolve_evidence_file(evidence.get("file_path"))
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Evidence file not found")
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    # Stored filename begins with a random UUID; recover the safe original name.
    stored_name = file_path.name
    original_name = stored_name.split("_", 1)[1] if "_" in stored_name else stored_name
    media_type = mimetypes.guess_type(original_name)[0] or "application/octet-stream"

    return FileResponse(
        path=file_path,
        media_type=media_type,
        filename=original_name,
    )
