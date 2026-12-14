
import json
import re
import uuid
from datetime import datetime, timezone

from database import get_connection
from services.project_service import get_project
from services.requirement_service import list_requirements
from services.clarification_service import list_clarifications


def current_timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------
# SCOPE CHANGE RETRIEVAL
# ---------------------------------------------------------

def get_accepted_scope_changes(project_id):
    """Retrieve only accepted scope changes."""

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT id, title, description,
                   change_type, impact_description, created_at
            FROM scope_changes
            WHERE project_id = ?
              AND status = 'Accepted'
            ORDER BY created_at ASC
            """,
            (project_id,)
        ).fetchall()

    return [dict(row) for row in rows]


# ---------------------------------------------------------
# PROJECT BRIEF CONTENT GENERATION
# ---------------------------------------------------------

def build_brief_content(
    project,
    requirements,
    clarifications,
    accepted_scope_changes=None
):
    """Build a structured project brief."""

    accepted_scope_changes = accepted_scope_changes or []

    answered = [
        item for item in clarifications
        if item.get("status") == "Answered"
        and str(item.get("client_response") or "").strip()
    ]

    unanswered = [
        item for item in clarifications
        if item.get("status") != "Answered"
    ]

    constraints = [
        item for item in requirements
        if "constraint" in str(
            item.get("requirement_type", "")
        ).lower()
    ]

    functional = [
        item for item in requirements
        if str(item.get("requirement_type", "")).lower()
        == "functional"
    ]

    non_functional = [
        item for item in requirements
        if str(item.get("requirement_type", "")).lower()
        in ("non-functional", "nonfunctional")
    ]

    exclusion_phrases = (
        "outside the project scope",
        "outside the scope",
        "out of scope",
        "not in scope",
        "not required",
        "not included",
        "excluded",
    )

    exclusions = [
        item for item in answered
        if any(
            phrase in str(
                item.get("client_response", "")
            ).lower()
            for phrase in exclusion_phrases
        )
    ]

    lines = [
        f"# {project['name']}",
        "",
        "## 1. Project Overview",
        project.get("original_request", ""),
        "",
        "## 2. Project Category",
        project.get("category", "General"),
        "",
        "## 3. Project Objectives",
        (
            "Deliver the agreed project requirements while "
            "satisfying recorded client decisions, constraints "
            "and acceptance criteria."
        ),
        "",
        "## 4. Project Requirements",
        ""
    ]

    if requirements:
        for item in requirements:
            lines.extend([
                f"### {item['requirement_code']} — {item['title']}",
                f"Type: {item.get('requirement_type', 'Not specified')}",
                f"Priority: {item.get('priority', 'Not specified')}",
                f"Review status: {item.get('approval_status', 'Pending')}",
                (
                    item.get("description")
                    or "No additional description provided."
                ),
                ""
            ])
    else:
        lines.extend([
            "No requirements recorded.",
            ""
        ])

    # Confirmed client decisions
    lines.extend([
        "## 5. Confirmed Client Decisions",
        ""
    ])

    if answered:
        for item in answered:
            lines.extend([
                f"Question: {item['question']}",
                f"Client response: {item['client_response']}",
                ""
            ])
    else:
        lines.extend([
            "No client decisions recorded.",
            ""
        ])

    # Deliverables
    lines.extend([
        "## 6. Deliverables Checklist",
        ""
    ])

    if functional:
        for item in functional:
            lines.append(
                f"- [ ] {item['requirement_code']} — "
                f"{item['title']}"
            )
    else:
        lines.append(
            "Deliverables require manual confirmation."
        )

    # Non-functional requirements
    lines.extend([
        "",
        "## 7. Quality and Non-Functional Requirements",
        ""
    ])

    if non_functional:
        for item in non_functional:
            lines.append(
                f"- {item['requirement_code']} — "
                f"{item.get('description') or item['title']}"
            )
    else:
        lines.append(
            "No separately classified non-functional "
            "requirements recorded."
        )

    # Constraints
    lines.extend([
        "",
        "## 8. Project Constraints and Deadline",
        ""
    ])

    if constraints:
        for item in constraints:
            lines.append(
                f"- {item['requirement_code']} — "
                f"{item.get('description') or item['title']}"
            )
    else:
        lines.append(
            "No separately classified project constraints recorded."
        )

    # Scope exclusions
    lines.extend([
        "",
        "## 9. Scope Exclusions",
        ""
    ])

    if exclusions:
        for item in exclusions:
            lines.extend([
                f"- {item['client_response']}",
                f"  Source: Client response to '{item['question']}'",
                ""
            ])
    else:
        lines.append(
            "No explicit scope exclusions identified "
            "from recorded clarification responses."
        )

    # Unresolved decisions
    lines.extend([
        "",
        "## 10. Unresolved Decisions",
        ""
    ])

    if unanswered:
        for item in unanswered:
            lines.append(f"- {item['question']}")
    else:
        lines.append("No outstanding clarification questions.")

    # Acceptance and verification
    lines.extend([
        "",
        "## 11. Acceptance and Verification",
        (
            "Delivery must be evaluated against reviewed "
            "acceptance criteria linked to project requirements. "
            "Supporting evidence must be reviewed before "
            "confirming fulfilment."
        ),
        "",
        "## 12. Review and Approval",
        (
            "Review all requirements, deliverables, client "
            "decisions, constraints and scope exclusions "
            "before approving this brief as the project baseline."
        ),
        "",
        "## 13. Accepted Scope Changes",
        ""
    ])

    # Only accepted changes are included in the revised brief.
    if accepted_scope_changes:
        for change in accepted_scope_changes:
            lines.extend([
                f"### {change['title']}",
                f"Change type: {change.get('change_type', 'Additional Requirement')}",
                f"Description: {change['description']}",
                (
                    "Impact and dependencies: "
                    f"{change.get('impact_description') or 'Not specified.'}"
                ),
                "Status: Accepted",
                ""
            ])
    else:
        lines.append("No accepted scope changes.")

    return "\n".join(lines)


# ---------------------------------------------------------
# ACCEPTANCE CRITERIA GENERATION
# ---------------------------------------------------------

def build_acceptance_criteria(requirements, analysis=None):
    """
    Reuse saved AI-generated criteria and link them to
    the corresponding existing requirements.
    """

    def normalize_code(code):
        return re.sub(
            r"[^A-Z0-9]",
            "",
            str(code or "").upper()
        )

    requirement_map = {
        normalize_code(item["requirement_code"]): item
        for item in requirements
    }

    criteria = []
    covered = set()

    if isinstance(analysis, dict):
        generated = analysis.get(
            "acceptance_criteria", []
        )

        for item in generated:
            if not isinstance(item, dict):
                continue

            criterion = str(
                item.get("criterion")
                or item.get("description")
                or item.get("text")
                or ""
            ).strip()

            source = str(item.get("source") or "")

            reference = item.get("requirement_code")

            if not reference:
                match = re.search(
                    r"\bREQ[\s-]*\d+\b",
                    source,
                    re.IGNORECASE
                )

                reference = (
                    match.group(0)
                    if match
                    else ""
                )

            requirement = requirement_map.get(
                normalize_code(reference)
            )

            if not criterion or not requirement:
                continue

            code = requirement["requirement_code"]

            # Avoid duplicate criteria for the same requirement.
            if code in covered:
                continue

            criteria.append({
                "requirement_code": code,
                "criterion": criterion,
                "review_status": "Pending Review",
                "source": "Saved AI analysis"
            })

            covered.add(code)

    # Provide editable fallback criteria for requirements
    # without a valid AI-generated criterion.
    for requirement in requirements:
        code = requirement["requirement_code"]

        if code not in covered:
            criteria.append({
                "requirement_code": code,
                "criterion": (
                    "The delivered work must satisfy the "
                    f"requirement: {requirement['title']}. "
                    "The expected result must be reviewed "
                    "and confirmed before acceptance."
                ),
                "review_status": "Pending Review",
                "source": "Current requirement"
            })

    return criteria


# ---------------------------------------------------------
# CREATE BRIEF VERSION
# ---------------------------------------------------------

def create_brief_version(
    project_id,
    brief_content,
    acceptance_criteria
):
    if not get_project(project_id):
        raise ValueError("Project was not found.")

    if not str(brief_content or "").strip():
        raise ValueError("Brief content cannot be empty.")

    if not isinstance(acceptance_criteria, list):
        raise ValueError("Acceptance criteria must be a list.")

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT COALESCE(MAX(version_number), 0) AS latest_version
            FROM brief_versions
            WHERE project_id = ?
            """,
            (project_id,)
        ).fetchone()

        next_version = row["latest_version"] + 1

        brief_id = str(uuid.uuid4())
        timestamp = current_timestamp()

        connection.execute(
            """
            INSERT INTO brief_versions (
                id, project_id, version_number,
                brief_content, acceptance_criteria,
                status, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                brief_id,
                project_id,
                next_version,
                brief_content,
                json.dumps(
                    acceptance_criteria,
                    ensure_ascii=False
                ),
                "Draft",
                timestamp
            )
        )

    return get_brief_version(brief_id)


# ---------------------------------------------------------
# GENERATE PROJECT BRIEF
# ---------------------------------------------------------

def generate_project_brief(project_id, analysis=None):
    project = get_project(project_id)

    if not project:
        raise ValueError("Project was not found.")

    requirements = list_requirements(project_id)
    clarifications = list_clarifications(project_id)

    # Retrieve accepted scope changes.
    accepted_scope_changes = get_accepted_scope_changes(
        project_id
    )

    # Retrieve existing successful AI analysis if not supplied.
    if analysis is None:
        # Lazy import avoids unnecessary top-level dependencies.
        from services.ai_service import (
            list_analysis_history,
            get_analysis_run
        )

        history = list_analysis_history(project_id)

        for entry in history:
            if entry.get("status") != "Success":
                continue

            saved = get_analysis_run(entry["id"])

            if not saved:
                continue

            output = saved.get("output")

            if isinstance(output, dict) and output:
                analysis = output
                break

    brief_content = build_brief_content(
        project,
        requirements,
        clarifications,
        accepted_scope_changes
    )

    acceptance_criteria = build_acceptance_criteria(
        requirements,
        analysis
    )

    return create_brief_version(
        project_id,
        brief_content,
        acceptance_criteria
    )


# ---------------------------------------------------------
# GET SINGLE BRIEF VERSION
# ---------------------------------------------------------

def get_brief_version(brief_id):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT * FROM brief_versions
            WHERE id = ?
            """,
            (brief_id,)
        ).fetchone()

    if not row:
        return None

    result = dict(row)

    try:
        result["acceptance_criteria"] = json.loads(
            result["acceptance_criteria"] or "[]"
        )
    except (json.JSONDecodeError, TypeError):
        result["acceptance_criteria"] = []

    return result


# ---------------------------------------------------------
# LIST BRIEF VERSIONS
# ---------------------------------------------------------

def list_brief_versions(project_id):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT * FROM brief_versions
            WHERE project_id = ?
            ORDER BY version_number DESC
            """,
            (project_id,)
        ).fetchall()

    results = []

    for row in rows:
        item = dict(row)

        try:
            item["acceptance_criteria"] = json.loads(
                item["acceptance_criteria"] or "[]"
            )
        except (json.JSONDecodeError, TypeError):
            item["acceptance_criteria"] = []

        results.append(item)

    return results


# ---------------------------------------------------------
# UPDATE DRAFT BRIEF
# ---------------------------------------------------------

def update_brief_version(
    brief_id,
    brief_content=None,
    acceptance_criteria=None
):
    existing = get_brief_version(brief_id)

    if not existing:
        return None

    if existing["status"] != "Draft":
        raise ValueError(
            "Only Draft brief versions can be edited. "
            "Create a new version to make further changes."
        )

    new_content = (
        existing["brief_content"]
        if brief_content is None
        else str(brief_content).strip()
    )

    new_criteria = (
        existing["acceptance_criteria"]
        if acceptance_criteria is None
        else acceptance_criteria
    )

    if not new_content:
        raise ValueError("Brief content cannot be empty.")

    if not isinstance(new_criteria, list):
        raise ValueError("Acceptance criteria must be a list.")

    with get_connection() as connection:
        connection.execute(
            """
            UPDATE brief_versions
            SET brief_content = ?,
                acceptance_criteria = ?
            WHERE id = ? AND status = 'Draft'
            """,
            (
                new_content,
                json.dumps(
                    new_criteria,
                    ensure_ascii=False
                ),
                brief_id
            )
        )

    return get_brief_version(brief_id)
