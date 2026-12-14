import re
import uuid
from datetime import datetime, timezone

from database import get_connection
from services.approval_service import get_approved_baseline
from services.evidence_service import (
    list_evidence,
    get_evidence_requirements,
)


def current_timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def normalize_words(value):
    words = re.findall(r"[a-z0-9]+", str(value or "").lower())
    ignored = {
        "the", "and", "for", "with", "from", "that", "this",
        "must", "should", "will", "can", "are", "has", "have",
        "into", "their", "they", "them", "show", "shows",
        "showing", "work", "works", "requirement", "delivered",
        "delivery", "expected", "result", "satisfy",
    }
    return {word for word in words if len(word) > 2 and word not in ignored}


def normalize_code(value):
    return re.sub(r"[^A-Z0-9]", "", str(value or "").upper())


def criterion_text(criterion):
    if isinstance(criterion, dict):
        return str(
            criterion.get("criterion")
            or criterion.get("description")
            or criterion.get("text")
            or ""
        ).strip()
    return str(criterion or "").strip()


def compare_text(criterion, evidence_text):
    """
    Preliminary Sample Mode comparison of criterion text with evidence metadata.
    This does not inspect file contents or prove functionality.
    """
    criterion_words = normalize_words(criterion)
    evidence_words = normalize_words(evidence_text)

    if not criterion_words or not evidence_words:
        return {"status": "Unsupported", "overlap": [], "coverage": 0.0}

    overlap = criterion_words.intersection(evidence_words)
    coverage = len(overlap) / len(criterion_words)

    if coverage >= 0.60:
        status = "Supported"
    elif coverage >= 0.25:
        status = "Partially Supported"
    else:
        status = "Unsupported"

    return {
        "status": status,
        "overlap": sorted(overlap),
        "coverage": round(coverage, 2),
    }


def criterion_requirement_match(criterion, requirement):
    """Match by requirement code first; use conservative text matching otherwise."""
    if isinstance(criterion, dict):
        reference = criterion.get("requirement_code")
        if reference:
            return normalize_code(reference) == normalize_code(
                requirement.get("requirement_code")
            )

    criterion_words = normalize_words(criterion_text(criterion))
    requirement_words = normalize_words(
        f"{requirement.get('title', '')} {requirement.get('description', '')}"
    )
    if not criterion_words or not requirement_words:
        return False

    overlap = criterion_words.intersection(requirement_words)
    return len(overlap) >= 2 or (
        len(requirement_words) == 1 and len(overlap) == 1
    )


def build_evidence_text(evidence):
    parts = [
        evidence.get("title", ""),
        evidence.get("description", ""),
        evidence.get("external_url", ""),
        evidence.get("evidence_type", ""),
    ]
    return " ".join(str(part) for part in parts if part)


def save_assessment(
    project_id,
    evidence_id,
    requirement_id,
    assessment_status,
    explanation,
    limitations,
):
    """
    Persist one aggregate assessment per evidence/requirement pair.

    The assessments table has no criterion_id column. Therefore, multiple
    criteria for the same requirement are combined into one transparent
    assessment instead of repeatedly deleting one another.
    """
    assessment_id = str(uuid.uuid4())
    timestamp = current_timestamp()

    with get_connection() as connection:
        connection.execute(
            """
            DELETE FROM assessments
            WHERE evidence_id = ? AND requirement_id = ?
            """,
            (evidence_id, requirement_id),
        )
        connection.execute(
            """
            INSERT INTO assessments (
                id, project_id, evidence_id, requirement_id,
                assessment_status, explanation, limitations,
                human_review_status, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                assessment_id,
                project_id,
                evidence_id,
                requirement_id,
                assessment_status,
                explanation,
                limitations,
                "Pending",
                timestamp,
            ),
        )

    return get_assessment(assessment_id)


def get_assessment(assessment_id):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM assessments WHERE id = ?",
            (assessment_id,),
        ).fetchone()
    return dict(row) if row else None


def list_assessments(project_id):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                a.*,
                e.title AS evidence_title,
                r.requirement_code,
                r.title AS requirement_title
            FROM assessments a
            LEFT JOIN evidence e ON e.id = a.evidence_id
            LEFT JOIN requirements r ON r.id = a.requirement_id
            WHERE a.project_id = ?
            ORDER BY a.created_at DESC
            """,
            (project_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def update_human_review(assessment_id, review_status):
    allowed_statuses = {"Pending", "Accepted", "Needs Revision"}
    if review_status not in allowed_statuses:
        raise ValueError("Invalid human review status.")

    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE assessments
            SET human_review_status = ?
            WHERE id = ?
            """,
            (review_status, assessment_id),
        )

    if cursor.rowcount == 0:
        return None
    return get_assessment(assessment_id)


def _aggregate_status(statuses):
    if not statuses:
        return "Unsupported"
    if all(status == "Supported" for status in statuses):
        return "Supported"
    if all(status == "Unsupported" for status in statuses):
        return "Unsupported"
    return "Partially Supported"


def verify_project_evidence(project_id):
    """
    Compare submitted evidence metadata with the approved baseline criteria.

    Evidence must be explicitly linked to a requirement. Every criterion is
    mapped to its requirement; criteria with no linked evidence are returned
    as uncovered. Multiple criteria for one evidence/requirement pair are
    aggregated into one persisted assessment because the current schema stores
    one assessment per pair.
    """
    baseline = get_approved_baseline(project_id)
    if not baseline:
        raise ValueError(
            "No approved project brief exists. Approve a brief before verification."
        )

    criteria = baseline.get("acceptance_criteria", [])
    if not isinstance(criteria, list):
        criteria = []

    evidence_items = list_evidence(project_id)
    if not criteria:
        return {
            "project_id": project_id,
            "baseline_version": baseline["version_number"],
            "assessments": [],
            "uncovered_criteria": [],
            "summary": {
                "supported": 0,
                "partially_supported": 0,
                "unsupported": 0,
                "uncovered": 0,
            },
            "note": "The approved brief contains no acceptance criteria.",
        }

    # Prepare criteria by matching each one to the project's requirement.
    with get_connection() as connection:
        requirement_rows = connection.execute(
            """
            SELECT * FROM requirements
            WHERE project_id = ?
            ORDER BY requirement_code
            """,
            (project_id,),
        ).fetchall()
    requirements = [dict(row) for row in requirement_rows]

    criteria_by_requirement = {}
    unmatched_criteria = []

    for index, criterion in enumerate(criteria):
        if not criterion_text(criterion):
            unmatched_criteria.append((index, criterion))
            continue

        matched = next(
            (
                requirement for requirement in requirements
                if criterion_requirement_match(criterion, requirement)
            ),
            None,
        )
        if matched:
            criteria_by_requirement.setdefault(matched["id"], []).append(
                (index, criterion)
            )
        else:
            unmatched_criteria.append((index, criterion))

    evidence_by_requirement = {}
    for evidence in evidence_items:
        for requirement in get_evidence_requirements(evidence["id"]):
            evidence_by_requirement.setdefault(requirement["id"], []).append(
                (evidence, build_evidence_text(evidence))
            )

    saved_assessments = []
    covered_criteria = set()

    for requirement_id, linked_evidence in evidence_by_requirement.items():
        requirement = next(
            (item for item in requirements if item["id"] == requirement_id),
            None,
        )
        if requirement is None:
            continue

        matching_criteria = criteria_by_requirement.get(requirement_id, [])
        if not matching_criteria:
            # Preserve a useful preliminary comparison when an evidence-linked
            # requirement has no explicit criterion in the approved baseline.
            matching_criteria = [
                (None, {
                    "criterion": (
                        "The delivered work must satisfy the requirement: "
                        f"{requirement.get('title', '')}."
                    ),
                    "requirement_code": requirement.get("requirement_code"),
                })
            ]

        for evidence, evidence_text in linked_evidence:
            criterion_results = []
            for criterion_index, criterion in matching_criteria:
                description = criterion_text(criterion)
                comparison = compare_text(description, evidence_text)

                if criterion_index is not None:
                    covered_criteria.add(criterion_index)

                criterion_results.append({
                    "criterion": description,
                    "status": comparison["status"],
                    "coverage": comparison["coverage"],
                    "matching_terms": comparison["overlap"],
                })

            aggregate = _aggregate_status(
                [item["status"] for item in criterion_results]
            )
            details = "\n".join(
                (
                    f"- {item['status']} ({item['coverage']:.0%} text coverage): "
                    f"{item['criterion']} "
                    f"[matching terms: {', '.join(item['matching_terms']) or 'None'}]"
                )
                for item in criterion_results
            )
            explanation = (
                f"Evidence was compared with {len(criterion_results)} "
                f"acceptance criterion/criteria for "
                f"{requirement.get('requirement_code', 'the linked requirement')}.\n"
                f"{details}"
            )
            limitations = (
                "This is a preliminary text-based assessment using the evidence "
                "title, description, external URL and evidence type. It does not "
                "inspect uploaded file contents, interpret screenshots, execute "
                "websites, test functionality or independently verify URLs. "
                "Human review is required before delivery acceptance."
            )

            saved = save_assessment(
                project_id=project_id,
                evidence_id=evidence["id"],
                requirement_id=requirement_id,
                assessment_status=aggregate,
                explanation=explanation,
                limitations=limitations,
            )
            if saved:
                saved["evidence_title"] = evidence.get("title")
                saved["requirement_code"] = requirement.get("requirement_code")
                saved["requirement_title"] = requirement.get("title")
                saved_assessments.append(saved)

    uncovered = []
    for index, criterion in enumerate(criteria):
        if index in covered_criteria:
            continue

        description = criterion_text(criterion)
        code = (
            criterion.get("requirement_code")
            if isinstance(criterion, dict) else None
        )
        uncovered.append({
            "requirement_code": code,
            "criterion": description,
            "status": "No Evidence",
            "explanation": (
                "No submitted evidence linked to the corresponding requirement "
                "was found. This does not establish that the work is incomplete."
            ),
        })

    summary = {
        "supported": sum(
            item["assessment_status"] == "Supported"
            for item in saved_assessments
        ),
        "partially_supported": sum(
            item["assessment_status"] == "Partially Supported"
            for item in saved_assessments
        ),
        "unsupported": sum(
            item["assessment_status"] == "Unsupported"
            for item in saved_assessments
        ),
        "uncovered": len(uncovered),
    }

    return {
        "project_id": project_id,
        "baseline_version": baseline["version_number"],
        "assessments": saved_assessments,
        "uncovered_criteria": uncovered,
        "summary": summary,
        "note": (
            "Sample-based assessment of evidence metadata only. It does not "
            "inspect the contents of uploaded files. Human review is required "
            "before making a final delivery or acceptance decision."
        ),
    }
