
import json
import uuid
from datetime import datetime, timezone

from database import get_connection
from services.project_service import get_project


def current_timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def safe_json(value, default=None):
    if default is None:
        default = []

    try:
        return json.loads(value) if value else default
    except (json.JSONDecodeError, TypeError):
        return default


def evidence_filename(file_path):
    """Return a safe display filename from the stored relative upload path."""
    if not file_path:
        return None
    from pathlib import Path
    stored_name = Path(str(file_path)).name
    # Evidence uploads are stored as <random-uuid>_<original-filename>.
    return stored_name.split("_", 1)[1] if "_" in stored_name else stored_name


def requirement_delivery_status(requirement_assessments):
    """
    Derive a cautious delivery status from saved evidence assessments.
    This is not a declaration that the software is functionally correct.
    """
    if not requirement_assessments:
        return "Not verified — no evidence assessment"

    statuses = {item.get("assessment_status") for item in requirement_assessments}
    reviews = {
        str(item.get("human_review_status") or "Pending").strip().lower()
        for item in requirement_assessments
    }

    if "Needs Revision" in {
        item.get("human_review_status") for item in requirement_assessments
    } or "Unsupported" in statuses:
        return "Needs attention"

    if statuses == {"Supported"} and reviews == {"accepted"}:
        return "Evidence supported and human review accepted"

    if "Partially Supported" in statuses:
        return "Partially supported — review required"

    if "pending" in reviews:
        return "Awaiting human review"

    return "Review required"


def build_final_report(project_id):
    """
    Build a final verification report from saved project records.
    The report describes available evidence and limitations.
    It does not automatically declare a project successful.
    """

    project = get_project(project_id)

    if not project:
        raise ValueError("Project was not found.")

    with get_connection() as connection:

        requirements = connection.execute(
            """
            SELECT *
            FROM requirements
            WHERE project_id = ?
            ORDER BY requirement_code
            """,
            (project_id,)
        ).fetchall()

        clarifications = connection.execute(
            """
            SELECT *
            FROM clarifications
            WHERE project_id = ?
            ORDER BY created_at
            """,
            (project_id,)
        ).fetchall()

        brief_versions = connection.execute(
            """
            SELECT *
            FROM brief_versions
            WHERE project_id = ?
            ORDER BY version_number DESC
            """,
            (project_id,)
        ).fetchall()

        scope_changes = connection.execute(
            """
            SELECT *
            FROM scope_changes
            WHERE project_id = ?
            ORDER BY created_at
            """,
            (project_id,)
        ).fetchall()

        evidence = connection.execute(
            """
            SELECT
                e.*,
                GROUP_CONCAT(r.requirement_code, ', ') AS linked_requirements
            FROM evidence e
            LEFT JOIN evidence_requirement_links erl
                ON e.id = erl.evidence_id
            LEFT JOIN requirements r
                ON erl.requirement_id = r.id
            WHERE e.project_id = ?
            GROUP BY e.id
            ORDER BY e.submitted_at
            """,
            (project_id,)
        ).fetchall()

        assessments = connection.execute(
            """
            SELECT
                a.*,
                r.requirement_code,
                r.title AS requirement_title,
                e.title AS evidence_title
            FROM assessments a
            LEFT JOIN requirements r
                ON a.requirement_id = r.id
            LEFT JOIN evidence e
                ON a.evidence_id = e.id
            WHERE a.project_id = ?
            ORDER BY a.created_at
            """,
            (project_id,)
        ).fetchall()

    requirements = [dict(row) for row in requirements]
    clarifications = [dict(row) for row in clarifications]
    brief_versions = [dict(row) for row in brief_versions]
    scope_changes = [dict(row) for row in scope_changes]
    evidence = [dict(row) for row in evidence]
    assessments = [dict(row) for row in assessments]

    assessments_by_requirement = {}
    for assessment in assessments:
        assessments_by_requirement.setdefault(
            assessment.get("requirement_id"), []
        ).append(assessment)

    evidence_by_requirement = {}
    for evidence_item in evidence:
        for requirement_code in str(
            evidence_item.get("linked_requirements") or ""
        ).split(","):
            requirement_code = requirement_code.strip()
            if requirement_code:
                evidence_by_requirement.setdefault(
                    requirement_code, []
                ).append(evidence_item)

    requirements_by_id = {
        item.get("id"): item for item in requirements
    }

    for requirement in requirements:
        related_assessments = assessments_by_requirement.get(
            requirement.get("id"), []
        )
        requirement["delivery_verification_status"] = (
            requirement_delivery_status(related_assessments)
        )
        requirement["linked_evidence_count"] = len(
            evidence_by_requirement.get(
                requirement.get("requirement_code"), []
            )
        )

    approved_briefs = [
        brief for brief in brief_versions
        if str(brief.get("status", "")).lower() == "approved"
    ]

    latest_approved_brief = approved_briefs[0] if approved_briefs else None

    unanswered = [
        item for item in clarifications
        if str(item.get("status", "")).lower() == "unanswered"
    ]

    supported = [
        item for item in assessments
        if item.get("assessment_status") == "Supported"
    ]

    partially_supported = [
        item for item in assessments
        if item.get("assessment_status") == "Partially Supported"
    ]

    unsupported = [
        item for item in assessments
        if item.get("assessment_status") == "Unsupported"
    ]

    pending_review = [
        item for item in assessments
        if str(item.get("human_review_status", "Pending")).lower()
        == "pending"
    ]

    needs_revision = [
        item for item in assessments
        if str(item.get("human_review_status", "")).lower()
        == "needs revision"
    ]

    verified_requirements = [
        item for item in requirements
        if item.get("delivery_verification_status")
        == "Evidence supported and human review accepted"
    ]

    requirements_needing_attention = [
        item for item in requirements
        if item.get("delivery_verification_status") == "Needs attention"
    ]

    unverified_requirements = [
        item for item in requirements
        if item.get("delivery_verification_status")
        != "Evidence supported and human review accepted"
    ]

    accepted_changes = [
        item for item in scope_changes
        if str(item.get("status", "")).lower() == "accepted"
    ]

    pending_changes = [
        item for item in scope_changes
        if str(item.get("status", "")).lower() == "pending review"
    ]

    lines = [
        "# BriefReady — Delivery Verification Report",
        "",
        f"**Project:** {project.get('name', 'Untitled Project')}",
        f"**Category:** {project.get('category', 'Not specified')}",
        f"**Project Status:** {project.get('status', 'Not specified')}",
        f"**Report Generated:** {current_timestamp()}",
        "",
        "## 1. Project Overview",
        "",
        str(project.get("original_request") or "No original request recorded."),
        "",
        "## 2. Requirements Summary",
        "",
        f"Total saved requirements: {len(requirements)}",
        f"Evidence-supported and human-reviewed requirements: {len(verified_requirements)}",
        f"Requirements needing attention: {len(requirements_needing_attention)}",
        f"Requirements not yet fully verified: {len(unverified_requirements)}",
        ""
    ]

    if requirements:
        for item in requirements:
            lines.extend([
                f"### {item.get('requirement_code', 'Requirement')} — "
                f"{item.get('title', 'Untitled')}",
                f"- Type: {item.get('requirement_type', 'Not specified')}",
                f"- Priority: {item.get('priority', 'Not specified')}",
                f"- Status: {item.get('status', 'Not specified')}",
                f"- Delivery verification: {item.get('delivery_verification_status')}",
                f"- Linked evidence records: {item.get('linked_evidence_count', 0)}",
                f"- Description: {item.get('description', '')}",
                ""
            ])
    else:
        lines.extend(["No requirements have been saved.", ""])

    lines.extend([
        "## 3. Approved Requirements Baseline",
        ""
    ])

    if latest_approved_brief:
        lines.extend([
            f"Approved brief version: {latest_approved_brief.get('version_number')}",
            "",
            str(latest_approved_brief.get("brief_content") or ""),
            "",
            "### Approved Acceptance Criteria",
            ""
        ])

        criteria = safe_json(
            latest_approved_brief.get("acceptance_criteria")
        )

        if criteria:
            for criterion in criteria:
                if isinstance(criterion, dict):
                    description = (
                        criterion.get("description")
                        or criterion.get("criterion")
                        or str(criterion)
                    )
                else:
                    description = str(criterion)

                lines.append(f"- {description}")
        else:
            lines.append("No acceptance criteria recorded.")

        lines.append("")
    else:
        lines.extend([
            "No approved brief baseline was found.",
            "Verification against an approved baseline may therefore be limited.",
            ""
        ])

    lines.extend([
        "## 4. Clarification Status",
        "",
        f"Total clarification questions: {len(clarifications)}",
        f"Unanswered questions: {len(unanswered)}",
        ""
    ])

    if unanswered:
        for item in unanswered:
            lines.append(f"- {item.get('question', '')}")
    else:
        lines.append("No unanswered clarification questions recorded.")

    lines.extend(["", "## 5. Submitted Delivery Evidence", ""])

    if evidence:
        for item in evidence:
            lines.extend([
                f"### {item.get('title', 'Untitled Evidence')}",
                f"- Type: {item.get('evidence_type', 'Not specified')}",
                f"- Description: {item.get('description') or 'Not provided'}",
                f"- Original file: {evidence_filename(item.get('file_path')) or 'No uploaded file'}",
                f"- Submitted at: {item.get('submitted_at') or 'Not recorded'}",
                f"- URL: {item.get('external_url') or 'Not provided'}",
                f"- Linked requirements: "
                f"{item.get('linked_requirements') or 'Not linked'}",
                ""
            ])
    else:
        lines.extend(["No delivery evidence has been submitted.", ""])

    lines.extend([
        "## 6. Evidence Assessment",
        "",
        f"- Supported: {len(supported)}",
        f"- Partially supported: {len(partially_supported)}",
        f"- Unsupported: {len(unsupported)}",
        f"- Awaiting human review: {len(pending_review)}",
        f"- Human review accepted: {sum(str(item.get('human_review_status', '')).lower() == 'accepted' for item in assessments)}",
        f"- Needs revision: {len(needs_revision)}",
        ""
    ])

    if assessments:
        for item in assessments:
            lines.extend([
                f"### {item.get('requirement_code') or 'Requirement'} — "
                f"{item.get('requirement_title') or 'Untitled'}",
                f"- Evidence: {item.get('evidence_title') or 'Not specified'}",
                f"- Assessment: {item.get('assessment_status', 'Not specified')}",
                f"- Explanation: {item.get('explanation') or 'Not provided'}",
                f"- Limitations: {item.get('limitations') or 'Not recorded'}",
                f"- Human review: "
                f"{item.get('human_review_status', 'Pending')}",
                ""
            ])
    else:
        lines.extend([
            "No evidence assessments have been recorded.",
            ""
        ])

    lines.extend([
        "## 7. Scope Changes",
        "",
        f"- Total recorded changes: {len(scope_changes)}",
        f"- Accepted changes: {len(accepted_changes)}",
        f"- Pending review: {len(pending_changes)}",
        ""
    ])

    if scope_changes:
        for change in scope_changes:
            lines.extend([
                f"### {change.get('title', 'Untitled Change')}",
                f"- Description: {change.get('description', '')}",
                f"- Type: {change.get('change_type', 'Not specified')}",
                f"- Impact: {change.get('impact_description') or 'Not recorded'}",
                f"- Status: {change.get('status', 'Not specified')}",
                f"- Linked requirement: {requirements_by_id.get(change.get('requirement_id'), {}).get('requirement_code', 'Not created or not linked')}",
                ""
            ])
    else:
        lines.extend(["No scope changes recorded.", ""])

    lines.extend([
        "## 8. Outstanding Items",
        "",
        f"- Unanswered clarification questions: {len(unanswered)}",
        f"- Assessments awaiting human review: {len(pending_review)}",
        f"- Scope changes awaiting review: {len(pending_changes)}",
        f"- Requirements not yet fully verified: {len(unverified_requirements)}",
        f"- Assessments marked Needs Revision: {len(needs_revision)}",
        "",
        "## 9. Important Limitations",
        "",
        "- An assessment indicates whether submitted evidence supports a criterion; it does not guarantee that the delivered work is fully correct.",
        "- A screenshot may demonstrate appearance but cannot necessarily prove functionality.",
        "- Missing evidence does not prove that work was not completed.",
        "- Automated assessments should be reviewed by a human before a final decision.",
        "- This report reflects records available in BriefReady at the time of generation.",
        "",
        "---",
        "Generated by BriefReady."
    ])

    return "\n".join(lines)


def generate_final_report(project_id):
    report_content = build_final_report(project_id)

    report_id = str(uuid.uuid4())
    timestamp = current_timestamp()

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO reports (
                id,
                project_id,
                report_type,
                report_content,
                file_path,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                report_id,
                project_id,
                "Delivery Verification Report",
                report_content,
                None,
                timestamp
            )
        )

    return get_report(report_id)


def get_report(report_id):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM reports
            WHERE id = ?
            """,
            (report_id,)
        ).fetchone()

    return dict(row) if row else None


def list_reports(project_id):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM reports
            WHERE project_id = ?
            ORDER BY created_at DESC
            """,
            (project_id,)
        ).fetchall()

    return [dict(row) for row in rows]
