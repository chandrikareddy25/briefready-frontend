
import json
import re
from pathlib import Path
from difflib import SequenceMatcher


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


def load_json(filename):
    """Load a JSON dataset safely."""
    file_path = DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"Dataset not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def normalize_text(text):
    """Normalize text for matching."""
    text = str(text or "").lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def tokenize(text):
    """Return meaningful words from text."""
    ignored = {
        "the", "and", "for", "with", "that", "this", "from",
        "they", "them", "their", "there", "should", "would",
        "could", "will", "want", "need", "have", "has", "had",
        "into", "about", "also", "our", "you", "your", "are",
        "was", "were", "can", "but", "all", "any",
        "its", "it", "a", "an", "to", "of", "in", "on",
        "at", "by", "be", "is", "as", "or"
    }

    return {
        word for word in normalize_text(text).split()
        if len(word) > 2 and word not in ignored
    }




def calculate_similarity(text, keywords):
    """Calculate relevance using exact phrases and strict partial matches."""
    normalized_text = normalize_text(text)
    text_words = set(normalized_text.split())
    padded_text = f" {normalized_text} "

    score = 0

    for keyword in keywords:
        normalized_keyword = normalize_text(keyword)

        if not normalized_keyword:
            continue

        # Give a higher score to an exact whole-word or phrase match.
        if f" {normalized_keyword} " in padded_text:
            score += 3
            continue

        keyword_words = tokenize(normalized_keyword)

        # Allow partial matching only when multiple words genuinely overlap.
        if len(keyword_words) > 1:
            overlap = len(text_words.intersection(keyword_words))
            overlap_ratio = overlap / len(keyword_words)

            if overlap >= 2 and overlap_ratio >= 0.75:
                score += 2

    return score



def get_scenario_matches(request, scenarios, limit=3):
    """Find only scenarios with meaningful relevance to the request."""
    matches = []

    request_words = tokenize(request)

    if not request_words:
        return matches

    for scenario in scenarios:
        scenario_text = " ".join([
            scenario.get("name", ""),
            scenario.get("category", ""),
            scenario.get("original_request", "")
        ])

        scenario_words = tokenize(scenario_text)

        if not scenario_words:
            continue

        overlap = len(request_words.intersection(scenario_words))

        similarity = SequenceMatcher(
            None,
            normalize_text(request),
            normalize_text(scenario.get("original_request", ""))
        ).ratio()

        overlap_ratio = overlap / len(request_words)

        # Require meaningful keyword overlap or strong text similarity.
        if overlap_ratio < 0.35 and similarity < 0.45:
            continue

        score = (overlap_ratio * 10) + (similarity * 5)

        matches.append({
            "scenario": scenario,
            "score": round(score, 2)
        })

    matches.sort(key=lambda item: item["score"], reverse=True)

    return matches[:limit]



def match_requirement_patterns(request, patterns, limit=12):
    """Find requirement patterns with meaningful keyword relevance."""
    matches = []
    seen = set()

    for pattern in patterns:
        keywords = pattern.get("keywords", [])

        if not keywords:
            continue

        score = calculate_similarity(request, keywords)

        # Ignore weak matches instead of accepting every keyword overlap.
        if score < 2:
            continue

        title = normalize_text(pattern.get("name", ""))

        # Avoid returning duplicate requirement titles.
        if title and title in seen:
            continue

        if title:
            seen.add(title)

        matches.append({
            "pattern": pattern,
            "score": score
        })

    matches.sort(key=lambda item: item["score"], reverse=True)

    return matches[:limit]




def detect_ambiguities(request, patterns, limit=12):
    """Find possible ambiguities with meaningful keyword relevance."""
    matches = []
    seen = set()

    for pattern in patterns:
        keywords = pattern.get("keywords", [])

        if not keywords:
            continue

        score = calculate_similarity(request, keywords)

        if score < 2:
            continue

        name = pattern.get("name", "Possible ambiguity")
        key = normalize_text(name)

        if key and key in seen:
            continue

        if key:
            seen.add(key)

        matches.append({
            "id": pattern.get("id"),
            "name": name,
            "category": pattern.get("category", "general"),
            "description": pattern.get("description", ""),
            "severity": pattern.get("severity", "Medium"),
            "impact": pattern.get("impact", ""),
            "clarification_questions": pattern.get(
                "clarification_questions", []
            ),
            "recommended_action": pattern.get(
                "recommended_action", ""
            ),
            "score": score
        })

    matches.sort(key=lambda item: item["score"], reverse=True)

    return matches[:limit]




def generate_requirements(request, matched_patterns, scenarios):
    """Create structured requirements from matched patterns."""
    requirements = []
    seen = set()

    for item in matched_patterns:
        pattern = item["pattern"]

        title = pattern.get("name", "Identified requirement")
        description = pattern.get("requirement", "")

        key = normalize_text(title)

        if not key or key in seen:
            continue

        seen.add(key)

        requirement_type = str(
            pattern.get("requirement_type", "Functional")
        ).strip().lower()

        if requirement_type not in ["functional", "non-functional"]:
            requirement_type = "functional"

        requirements.append({
            "code": f"REQ{len(requirements) + 1:03d}",
            "title": title,
            "description": description,
            "requirement_type": requirement_type,
            "priority": pattern.get("priority", "Medium"),
            "source": "Matched requirement pattern",
            "status": "Draft"
        })

    return requirements[:20]





def generate_clarification_questions(
    ambiguities,
    templates,
    scenarios,
    limit=15
):
    """Generate relevant, non-duplicate questions from detected ambiguities."""
    questions = []
    seen = set()
    categories_with_questions = set()
    detected_categories = set()

    def add_question(question, topic, source):
        question = str(question or "").strip()
        key = normalize_text(question)

        if not key or key in seen:
            return False

        seen.add(key)

        questions.append({
            "question": question,
            "topic": topic or "General",
            "source": source,
            "status": "Unanswered",
            "client_response": ""
        })

        return True

    # Collect questions directly associated with detected ambiguities.
    for ambiguity in ambiguities:
        category = normalize_text(
            ambiguity.get("category", "")
        )

        if category:
            detected_categories.add(category)

        ambiguity_questions = ambiguity.get(
            "clarification_questions", []
        )

        if not isinstance(ambiguity_questions, list):
            continue

        for question in ambiguity_questions:
            added = add_question(
                question,
                ambiguity.get("category", "General"),
                "Ambiguity pattern"
            )

            if added and category:
                categories_with_questions.add(category)

        if len(questions) >= limit:
            return questions[:limit]

    # Use a template only when its category exactly matches
    # a detected ambiguity category that has no direct questions.
    for template in templates:
        if len(questions) >= limit:
            break

        template_category = normalize_text(
            template.get("category", "")
        )

        if not template_category:
            continue

        if template_category not in detected_categories:
            continue

        if template_category in categories_with_questions:
            continue

        question = template.get("question_template", "")
        question = question.replace("{project_type}", "project")

        added = add_question(
            question,
            template.get("topic", "General"),
            "Clarification template"
        )

        if added:
            categories_with_questions.add(template_category)

    return questions[:limit]


def generate_acceptance_criteria(requirements, scenarios=None):
    """Generate draft acceptance criteria only from identified requirements."""
    criteria = []
    seen = set()

    for requirement in requirements:
        title = str(requirement.get("title", "")).strip()
        description = str(requirement.get("description", "")).strip()

        if not title:
            continue

        # Use the available requirement description when possible.
        if description:
            criterion = (
                f"The system must satisfy the following requirement: "
                f"{description}"
            )
        else:
            criterion = (
                f"The agreed functionality for '{title}' "
                "must be implemented and demonstrated."
            )

        key = normalize_text(criterion)

        if key in seen:
            continue

        seen.add(key)

        criteria.append({
            "criterion": criterion,
            "status": "Pending Review",
            "source": "Generated from requirement"
        })

    return criteria[:20]



def generate_evidence_guidance(requirements, evidence_patterns):
    """Suggest relevant evidence types and limitations for each requirement."""
    guidance = []
    seen = set()

    for requirement in requirements:
        requirement_code = requirement.get("code", "")
        requirement_title = requirement.get("title", "")
        requirement_description = requirement.get("description", "")

        requirement_text = normalize_text(
            f"{requirement_title} {requirement_description}"
        )

        if not requirement_text:
            continue

        key = requirement_code or normalize_text(requirement_title)

        if key in seen:
            continue

        seen.add(key)

        best_pattern = None
        best_score = 0

        for pattern in evidence_patterns:
            keywords = pattern.get("keywords", [])

            if not keywords:
                continue

            score = calculate_similarity(
                requirement_text,
                keywords
            )

            if score > best_score:
                best_score = score
                best_pattern = pattern

        if best_pattern and best_score >= 3:
            guidance.append({
                "requirement_code": requirement_code,
                "requirement_title": requirement_title,
                "evidence_pattern": best_pattern.get("name"),
                "suggested_evidence_types": best_pattern.get(
                    "evidence_types", []
                ),
                "limitations": best_pattern.get(
                    "limitations", []
                )
            })
        else:
            guidance.append({
                "requirement_code": requirement_code,
                "requirement_title": requirement_title,
                "evidence_pattern": None,
                "suggested_evidence_types": [],
                "limitations": [
                    "No sufficiently relevant evidence pattern was found. "
                    "Evidence guidance requires manual review."
                ]
            })

    return guidance

def analyze_request(request):
    """
    Main entry point for Sample Mode.

    Returns a structured result that can later be saved
    in the BriefReady database.
    """
    if not request or not request.strip():
        raise ValueError("Please enter a client request.")

    requirement_data = load_json("requirement_patterns.json")
    ambiguity_data = load_json("ambiguity_patterns.json")
    clarification_data = load_json("clarification_templates.json")
    evidence_data = load_json("evidence_patterns.json")
    scenario_data = load_json("sample_scenarios.json")

    requirement_patterns = requirement_data.get("patterns", [])
    ambiguity_patterns = ambiguity_data.get("patterns", [])
    clarification_templates = clarification_data.get("templates", [])
    evidence_patterns = evidence_data.get("patterns", [])
    scenarios_list = scenario_data.get("scenarios", [])

    scenario_matches = get_scenario_matches(
        request,
        scenarios_list
    )

    requirement_matches = match_requirement_patterns(
        request,
        requirement_patterns
    )

    ambiguities = detect_ambiguities(
        request,
        ambiguity_patterns
    )

    requirements = generate_requirements(
        request,
        requirement_matches,
        scenario_matches
    )

    questions = generate_clarification_questions(
        ambiguities,
        clarification_templates,
        scenario_matches
    )

    acceptance_criteria = generate_acceptance_criteria(requirements)

    evidence_guidance = generate_evidence_guidance(
        requirements,
        evidence_patterns
    )

    related_scenarios = []

    for item in scenario_matches:
        scenario = item["scenario"]

        related_scenarios.append({
            "id": scenario.get("id"),
            "name": scenario.get("name"),
            "category": scenario.get("category"),
            "relevance_score": item["score"]
        })

    return {
        "execution_mode": "Sample Mode",
        "analysis_label": "Sample-based analysis",
        "original_request": request,
        "related_scenarios": related_scenarios,
        "requirements": requirements,
        "ambiguities": ambiguities,
        "clarification_questions": questions,
        "acceptance_criteria": acceptance_criteria,
        "evidence_guidance": evidence_guidance,
        "analysis_notes": [
            "This result was generated using local sample patterns.",
            "Review all extracted requirements before approving them.",
            "Clarification questions require client responses.",
            "Acceptance criteria must be reviewed and agreed.",
            "Evidence suggestions do not establish that work is complete."
        ]
    }


if __name__ == "__main__":
    test_request = (
        "I need an online store where customers can browse products, "
        "make payments and track their orders."
    )

    result = analyze_request(test_request)

    print("\nBRIEFREADY SAMPLE ENGINE TEST")
    print("=" * 40)
    print("Mode:", result["execution_mode"])
    print("Requirements:", len(result["requirements"]))
    print("Ambiguities:", len(result["ambiguities"]))
    print("Clarification questions:", len(
        result["clarification_questions"]
    ))
    print("Acceptance criteria:", len(
        result["acceptance_criteria"]
    ))
    print("Evidence suggestions:", len(
        result["evidence_guidance"]
    ))

    print("\nRelated scenarios:")
    for scenario in result["related_scenarios"]:
        print("-", scenario["name"])
