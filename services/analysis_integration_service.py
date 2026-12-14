
from services.ai_service import analyze_project_request

from services.source_tracking_service import (
    add_source_record,
    link_requirement_to_source,
)

from services.requirement_service import (
    save_analysis_requirements,
)

from services.analysis_finding_service import (
    create_finding,
    list_findings,
)

from services.clarification_service import (
    save_analysis_questions,
)

from services.finding_clarification_service import (
    link_finding_to_clarification,
)

from services.finding_detection_service import (
    detect_finding_candidates,
)

from services.finding_question_matcher import (
    match_finding_questions,
)


def run_requirement_analysis(
    project_id,
    original_request,
    execution_mode="live",
):
    """
    Runs live AI analysis and saves requirements, findings,
    clarification questions, source traceability and
    finding-to-question connections.
    """

    original_request = str(original_request or "").strip()

    if not original_request:
        raise ValueError(
            "Original client request cannot be empty."
        )

    # Prevent duplicate requirements on repeated analysis.
    from services.requirement_service import list_requirements
    if list_requirements(project_id, include_inactive=True):
        raise ValueError("This project already has requirements. Create a new project for fresh analysis to preserve review history.")

    # 1. Run automatic AI provider selection
    analysis = analyze_project_request(
    project_id=project_id,
    execution_mode=execution_mode,
)

    if not isinstance(analysis, dict):
        raise ValueError(
            "AI provider returned an invalid result."
        )

    # 2. Save the original client statement
    source = add_source_record(
        project_id=project_id,
        source_type="Original Client Statement",
        content=original_request,
    )

    source_id = source["id"]

    # 3. Save generated requirements
    saved_requirements = save_analysis_requirements(
        project_id,
        analysis,
    )

    # 4. Link requirements to the original client statement
    for requirement in saved_requirements:
        link_requirement_to_source(
            requirement["id"],
            source_id,
            relationship="Supports",
        )

    # 5. Prepare findings from the ambiguity detector
    finding_candidates = []

    for ambiguity in analysis.get("ambiguities", []):
        finding_candidates.append({
            "finding_type": ambiguity.get("category") if ambiguity.get("category") in {"Missing Information", "Contradiction", "Assumption"} else "Ambiguity",
            "title": ambiguity.get(
                "name",
                "Unclear requirement",
            ),
            "description": ambiguity.get(
                "description",
                "",
            ),
            "severity": ambiguity.get(
                "severity",
                "Medium",
            ),
        })

    # 6. Add candidates from the additional finding detector
    # Live AI findings only; no keyword-based additions.

    # 7. Save findings without duplicating existing type/title pairs
    existing_findings = list_findings(project_id)

    existing_keys = {
        (
            str(item["finding_type"]).strip().lower(),
            str(item["title"]).strip().lower(),
        )
        for item in existing_findings
    }

    saved_findings = []

    for candidate in finding_candidates:
        finding_type = candidate["finding_type"]
        title = candidate["title"]

        key = (
            str(finding_type).strip().lower(),
            str(title).strip().lower(),
        )

        if key in existing_keys:
            continue

        finding = create_finding(
            project_id=project_id,
            finding_type=finding_type,
            title=title,
            description=candidate.get(
                "description",
                "",
            ),
            severity=candidate.get(
                "severity",
                "Medium",
            ),
            source_record_ids=[source_id],
        )

        saved_findings.append(finding)
        existing_keys.add(key)

    # 8. Save clarification questions
    saved_questions = save_analysis_questions(
        project_id,
        analysis,
    )

    # 9. Retrieve all project findings, including existing ones
    all_project_findings = list_findings(project_id)

    # 10. Match findings to clarification questions
    matched_pairs = match_finding_questions(
        all_project_findings,
        saved_questions,
    )

    # 11. Save the matched relationships
    links_created = 0

    for match in matched_pairs:
        link_finding_to_clarification(
            finding_id=match["finding_id"],
            clarification_id=match["clarification_id"],
        )

        links_created += 1

    # 12. Return the complete analysis result
    return {
        "execution_mode": analysis.get("execution_mode"),
        "analysis_label": analysis.get("analysis_label"),
        "source_record": source,
        "requirements": saved_requirements,
        "findings": saved_findings,
        "clarification_questions": saved_questions,
        "linked_questions_count": links_created,
        "matched_relationships": matched_pairs,
        "acceptance_criteria": analysis.get(
            "acceptance_criteria",
            [],
        ),
        "evidence_guidance": analysis.get(
            "evidence_guidance",
            [],
        ),
        "related_scenarios": analysis.get(
            "related_scenarios",
            [],
        ),
        "analysis_notes": analysis.get(
            "analysis_notes",
            [],
        ),
    }
