import os
from services.ai_service import (
    AIUnavailableError,
    get_provider_status,
    list_analysis_history,
    get_analysis_run,
)
from database import init_db, migrate_db, migrate_db_v2, migrate_db_v3

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
from fastapi import HTTPException
from pydantic import BaseModel
from fastapi.responses import FileResponse
from routers.evidence_upload import router as evidence_upload_router

from services.project_service import (
    create_project,
    get_project,
    list_projects,
    update_project,
)

from io import BytesIO
from fastapi import UploadFile, File, Form

from services.document_service import process_request_document
from utils.file_handler import (
    MAX_FILE_SIZE,
    list_project_files
)

from services.analysis_integration_service import (
    run_requirement_analysis,
)

from services.requirement_service import (
    list_requirements,
    get_requirement,
    update_requirement,
    delete_requirement,
    get_requirement_history,
    save_requirement,
)

from services.clarification_service import (
    add_clarification,
    get_clarification,
    list_clarifications,
    list_unanswered_clarifications,
    update_client_response,
    update_clarification_question,
    delete_clarification,
)

from services.brief_service import (
    generate_project_brief,
    get_brief_version,
    list_brief_versions,
    update_brief_version,
)

from services.approval_service import (
    record_approval,
    get_approval,
    list_approvals,
    get_latest_approval,
    get_approved_baseline,
)

from services.verification_service import (
    verify_project_evidence,
    get_assessment,
    list_assessments,
    update_human_review,
)

from services.report_service import (
    generate_final_report,
    get_report,
    list_reports,
)

from services.report_export_service import (
    export_report_to_pdf,
    export_report_to_docx,
)

class ProjectCreate(BaseModel):
    name: str
    category: str = "General"
    original_request: str


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    original_request: Optional[str] = None
    status: Optional[str] = None

class ClientResponseUpdate(BaseModel):
    client_response: str

class ClarificationQuestionUpdate(BaseModel):
    question: str

class BriefUpdate(BaseModel):
    brief_content: Optional[str] = None
    acceptance_criteria: Optional[list] = None

class ApprovalCreate(BaseModel):
    brief_version_id: str
    decision: str
    reviewer_notes: str = ""

class HumanReviewUpdate(BaseModel):
    review_status: str

app = FastAPI(
    title="BriefReady API",
    description="AI-assisted requirement analysis and delivery verification",
    version="1.0.0"
)

app.include_router(evidence_upload_router)

class ScopeChangeCreate(BaseModel):
    title: str
    description: str
    change_type: str = "Additional Requirement"
    impact_description: str = ""

class ScopeChangeStatusUpdate(BaseModel):
    status: str

class ScopeChangeCompare(BaseModel):
    change_description: str

class EvidenceCreate(BaseModel):
    title: str
    description: str = ""
    evidence_type: str = "Other"
    file_path: Optional[str] = None
    external_url: Optional[str] = None
# Allow the React frontend to communicate with the backend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if x.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def initialize_database():
    init_db()
    migrate_db()
    migrate_db_v2()
    migrate_db_v3()

@app.get("/api/ai/status")
def ai_status():
    return get_provider_status()

@app.get("/")
def home():
    return {
        "message": "Welcome to BriefReady API",
        "status": "running"
    }


@app.get("/api/health")
def health_check():
    return {
        "application": "BriefReady",
        "status": "healthy"
    }

@app.post("/api/projects", status_code=201)
def create_project_api(project: ProjectCreate):
    try:
        return create_project(
            name=project.name,
            category=project.category,
            original_request=project.original_request,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.get("/api/projects")
def list_projects_api():
    return list_projects()


@app.get("/api/projects/{project_id}")
def get_project_api(project_id: str):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    return project


@app.put("/api/projects/{project_id}")
def update_project_api(project_id: str, project: ProjectUpdate):
    existing_project = get_project(project_id)

    if existing_project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    updates = project.dict(exclude_unset=True)

    try:
        return update_project(project_id, **updates)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

@app.post("/api/projects/{project_id}/request-document")
async def upload_request_document(
    project_id: str,
    file: UploadFile = File(...),
    request_action: str = Form("replace")
):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="No file was provided"
        )

    contents = await file.read(MAX_FILE_SIZE + 1)

    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds the 10 MB limit."
        )

    compatible_file = BytesIO(contents)
    compatible_file.name = file.filename

    try:
        return process_request_document(
            project_id=project_id,
            uploaded_file=compatible_file,
            request_action=request_action
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

@app.get("/api/projects/{project_id}/files")
def get_project_files_api(project_id: str):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return list_project_files(project_id)

@app.post("/api/projects/{project_id}/analyze")
def analyze_project_api(project_id: str):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    original_request = str(
        project.get("original_request") or ""
    ).strip()

    if not original_request:
        raise HTTPException(
            status_code=400,
            detail="Project has no original request to analyze."
        )

    try:
        return run_requirement_analysis(
        project_id=project_id,
        original_request=original_request,
        execution_mode="live"
   )
    except AIUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error))
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )
@app.get("/api/projects/{project_id}/analysis/latest")
def get_latest_analysis_api(project_id: str):

    project = get_project(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    history = list_analysis_history(project_id)

    for entry in history:

        if entry.get("status") != "Success":
            continue

        analysis = get_analysis_run(entry["id"])

        if not analysis:
            continue

        output = analysis.get("output")

        if isinstance(output, dict) and output:
            return {
                **output,
                "analysis_run_id": analysis["id"],
                "analyzed_at": analysis["created_at"],
                "cache_status": "Saved analysis",
                "request_changed": (
                    str(output.get("original_request") or "").strip()
                    != str(project.get("original_request") or "").strip()
                )
            }

    return {}

@app.get("/api/projects/{project_id}/requirements")
def list_project_requirements_api(project_id: str):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return list_requirements(project_id)

@app.get("/api/requirements/{requirement_id}")
def get_requirement_api(requirement_id: str):
    requirement = get_requirement(requirement_id)

    if requirement is None:
        raise HTTPException(
            status_code=404,
            detail="Requirement not found"
        )

    return requirement

@app.put("/api/requirements/{requirement_id}")
def update_requirement_api(
    requirement_id: str,
    payload: dict
):
    requirement = get_requirement(requirement_id)

    if requirement is None:
        raise HTTPException(
            status_code=404,
            detail="Requirement not found"
        )

    try:
        updated_requirement = update_requirement(
            requirement_id,
            **payload
        )
        return updated_requirement

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

@app.delete("/api/requirements/{requirement_id}")
def delete_requirement_api(requirement_id: str):
    requirement = get_requirement(requirement_id)

    if requirement is None:
        raise HTTPException(
            status_code=404,
            detail="Requirement not found"
        )

    try:
        return delete_requirement(requirement_id)
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

@app.get("/api/requirements/{requirement_id}/history")
def get_requirement_history_api(requirement_id: str):
    requirement = get_requirement(requirement_id)

    if requirement is None:
        raise HTTPException(
            status_code=404,
            detail="Requirement not found"
        )

    return get_requirement_history(requirement_id)

@app.post("/api/projects/{project_id}/requirements/test")
def create_test_requirement_api(project_id: str):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return save_requirement(
        project_id=project_id,
        title="Temporary Delete Test",
        description="Temporary requirement used to test soft deletion.",
        requirement_type="Functional",
        priority="Low",
        source="API Test"
    )

@app.get("/api/projects/{project_id}/clarifications")
def list_project_clarifications_api(project_id: str):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return list_clarifications(project_id)

@app.get("/api/projects/{project_id}/clarifications/unanswered")
def list_unanswered_clarifications_api(project_id: str):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return list_unanswered_clarifications(project_id)

@app.get("/api/clarifications/{clarification_id}")
def get_clarification_api(clarification_id: str):
    clarification = get_clarification(clarification_id)

    if clarification is None:
        raise HTTPException(
            status_code=404,
            detail="Clarification not found"
        )

    return clarification

@app.put("/api/clarifications/{clarification_id}/response")
def update_client_response_api(
    clarification_id: str,
    data: ClientResponseUpdate
):
    clarification = get_clarification(clarification_id)

    if clarification is None:
        raise HTTPException(
            status_code=404,
            detail="Clarification not found"
        )

    try:
        return update_client_response(
            clarification_id=clarification_id,
            response=data.client_response
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

@app.put("/api/clarifications/{clarification_id}/question")
def update_clarification_question_api(
    clarification_id: str,
    data: ClarificationQuestionUpdate
):
    clarification = get_clarification(clarification_id)

    if clarification is None:
        raise HTTPException(
            status_code=404,
            detail="Clarification not found"
        )

    try:
        return update_clarification_question(
            clarification_id=clarification_id,
            question=data.question
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

@app.delete("/api/clarifications/{clarification_id}")
def delete_clarification_api(clarification_id: str):
    clarification = get_clarification(clarification_id)

    if clarification is None:
        raise HTTPException(
            status_code=404,
            detail="Clarification not found"
        )

    deleted = delete_clarification(clarification_id)

    return {"success": deleted}

@app.post("/api/projects/{project_id}/briefs/generate")
def generate_project_brief_api(project_id: str):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    try:
        return generate_project_brief(project_id)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

@app.get("/api/projects/{project_id}/briefs")
def list_project_briefs_api(project_id: str):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return list_brief_versions(project_id)

@app.get("/api/briefs/{brief_id}")
def get_brief_api(brief_id: str):
    brief = get_brief_version(brief_id)

    if brief is None:
        raise HTTPException(
            status_code=404,
            detail="Brief not found"
        )

    return brief

@app.put("/api/briefs/{brief_id}")
def update_brief_api(
    brief_id: str,
    data: BriefUpdate
):
    brief = get_brief_version(brief_id)

    if brief is None:
        raise HTTPException(
            status_code=404,
            detail="Brief not found"
        )

    try:
        return update_brief_version(
            brief_id=brief_id,
            brief_content=data.brief_content,
            acceptance_criteria=data.acceptance_criteria
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

@app.post("/api/projects/{project_id}/approvals")
def create_approval_api(
    project_id: str,
    data: ApprovalCreate
):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    try:
        return record_approval(
            project_id=project_id,
            brief_version_id=data.brief_version_id,
            decision=data.decision,
            reviewer_notes=data.reviewer_notes
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

@app.get("/api/projects/{project_id}/approvals")
def list_project_approvals_api(project_id: str):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return list_approvals(project_id)

@app.get("/api/approvals/{approval_id}")
def get_approval_api(approval_id: str):
    approval = get_approval(approval_id)

    if approval is None:
        raise HTTPException(
            status_code=404,
            detail="Approval not found"
        )

    return approval

@app.get("/api/projects/{project_id}/approvals/latest")
def get_latest_project_approval_api(project_id: str):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return get_latest_approval(project_id)

@app.get("/api/projects/{project_id}/approved-baseline")
def get_approved_baseline_api(project_id: str):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return get_approved_baseline(project_id)

from services.scope_service import (
    record_scope_change,
    get_scope_change,
    list_scope_changes,
    update_scope_change_status,
    delete_scope_change,
    compare_with_approved_baseline,
)

@app.post("/api/projects/{project_id}/scope-changes")
def create_scope_change_api(
    project_id: str,
    data: ScopeChangeCreate
):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    try:
        return record_scope_change(
            project_id=project_id,
            title=data.title,
            description=data.description,
            change_type=data.change_type,
            impact_description=data.impact_description
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

@app.get("/api/projects/{project_id}/scope-changes")
def list_project_scope_changes_api(project_id: str):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return list_scope_changes(project_id)

@app.get("/api/scope-changes/{change_id}")
def get_scope_change_api(change_id: str):
    scope_change = get_scope_change(change_id)

    if scope_change is None:
        raise HTTPException(
            status_code=404,
            detail="Scope change not found"
        )

    return scope_change

@app.put("/api/scope-changes/{change_id}/status")
def update_scope_change_status_api(
    change_id: str,
    data: ScopeChangeStatusUpdate
):
    scope_change = get_scope_change(change_id)

    if scope_change is None:
        raise HTTPException(
            status_code=404,
            detail="Scope change not found"
        )

    try:
        return update_scope_change_status(
            change_id=change_id,
            status=data.status
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

@app.delete("/api/scope-changes/{change_id}")
def delete_scope_change_api(change_id: str):
    scope_change = get_scope_change(change_id)

    if scope_change is None:
        raise HTTPException(
            status_code=404,
            detail="Scope change not found"
        )

    deleted = delete_scope_change(change_id)

    return {"success": deleted}

@app.post("/api/projects/{project_id}/scope-changes/compare")
def compare_scope_change_api(
    project_id: str,
    data: ScopeChangeCompare
):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return compare_with_approved_baseline(
        project_id=project_id,
        change_description=data.change_description
    )

from services.evidence_service import (
    add_evidence,
    get_evidence,
    list_evidence,
    link_evidence_to_requirement,
    unlink_evidence_from_requirement,
    get_evidence_requirements,
    list_project_evidence_with_requirements,
    delete_evidence,
)

@app.post("/api/projects/{project_id}/evidence")
def create_evidence_api(
    project_id: str,
    data: EvidenceCreate
):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    try:
        return add_evidence(
            project_id=project_id,
            title=data.title,
            description=data.description,
            evidence_type=data.evidence_type,
            file_path=data.file_path,
            external_url=data.external_url
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

@app.get("/api/projects/{project_id}/evidence")
def get_project_evidence_api(project_id: str):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return list_project_evidence_with_requirements(project_id)

@app.get("/api/evidence/{evidence_id}")
def get_evidence_api(evidence_id: str):
    evidence = get_evidence(evidence_id)

    if evidence is None:
        raise HTTPException(
            status_code=404,
            detail="Evidence not found"
        )

    return evidence

@app.post("/api/evidence/{evidence_id}/requirements/{requirement_id}")
def link_evidence_api(evidence_id: str, requirement_id: str):
    try:
        return link_evidence_to_requirement(
            evidence_id=evidence_id,
            requirement_id=requirement_id
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

@app.delete("/api/evidence/{evidence_id}/requirements/{requirement_id}")
def unlink_evidence_api(evidence_id: str, requirement_id: str):
    try:
        return unlink_evidence_from_requirement(
            evidence_id=evidence_id,
            requirement_id=requirement_id
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

@app.get("/api/evidence/{evidence_id}/requirements")
def get_evidence_requirements_api(evidence_id: str):
    evidence = get_evidence(evidence_id)

    if evidence is None:
        raise HTTPException(
            status_code=404,
            detail="Evidence not found"
        )

    return get_evidence_requirements(evidence_id)

@app.delete("/api/evidence/{evidence_id}")
def delete_evidence_api(evidence_id: str):
    evidence = get_evidence(evidence_id)

    if evidence is None:
        raise HTTPException(
            status_code=404,
            detail="Evidence not found"
        )

    deleted = delete_evidence(evidence_id)

    return {"success": deleted}

@app.post("/api/projects/{project_id}/verify")
def verify_project_evidence_api(project_id: str):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    try:
        return verify_project_evidence(project_id)
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

@app.get("/api/assessments/{assessment_id}")
def get_assessment_api(assessment_id: str):
    assessment = get_assessment(assessment_id)

    if assessment is None:
        raise HTTPException(
            status_code=404,
            detail="Assessment not found"
        )

    return assessment

@app.get("/api/projects/{project_id}/assessments")
def list_assessments_api(project_id: str):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return list_assessments(project_id)

@app.put("/api/assessments/{assessment_id}/review")
def update_human_review_api(
    assessment_id: str,
    data: HumanReviewUpdate
):
    assessment = get_assessment(assessment_id)

    if assessment is None:
        raise HTTPException(
            status_code=404,
            detail="Assessment not found"
        )

    try:
        return update_human_review(
            assessment_id=assessment_id,
            review_status=data.review_status
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

@app.post("/api/projects/{project_id}/reports/generate")
def generate_final_report_api(project_id: str):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    try:
        return generate_final_report(project_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

@app.get("/api/projects/{project_id}/reports")
def list_project_reports_api(project_id: str):
    project = get_project(project_id)

    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    return list_reports(project_id)

@app.get("/api/reports/{report_id}")
def get_report_api(report_id: str):
    report = get_report(report_id)

    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")

    return report

@app.get("/api/reports/{report_id}/download/pdf")
def download_report_pdf_api(report_id: str):
    report = get_report(report_id)

    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")

    try:
        export_result = export_report_to_pdf(report)

        return FileResponse(
            path=export_result["file_path"],
            filename=export_result["file_name"],
            media_type="application/pdf"
        )

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

@app.get("/api/reports/{report_id}/download/docx")
def download_report_docx_api(report_id: str):
    report = get_report(report_id)

    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")

    try:
        export_result = export_report_to_docx(report)

        return FileResponse(
            path=export_result["file_path"],
            filename=export_result["file_name"],
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))