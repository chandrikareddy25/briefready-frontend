
import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
PATTERN_FILE = BASE_DIR / "data" / "finding_question_patterns.json"


def load_matching_topics():
    if not PATTERN_FILE.exists():
        raise FileNotFoundError(
            f"Matching pattern file not found: {PATTERN_FILE}"
        )

    with open(PATTERN_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    return data.get("topics", [])


def identify_topics(text, topics):
    text = str(text or "").lower()
    matched_topics = set()

    for topic in topics:
        for keyword in topic.get("keywords", []):
            if keyword.lower() in text:
                matched_topics.add(topic["id"])
                break

    return matched_topics


def match_finding_questions(findings, questions):
    """
    Match findings and clarification questions through
    reusable subject patterns.

    Only matching topics are linked.
    """

    topics = load_matching_topics()

    finding_topics = {}
    question_topics = {}

    for finding in findings:
        text = (
            str(finding.get("title", "")) + " " +
            str(finding.get("description", ""))
        )

        finding_topics[finding["id"]] = identify_topics(
            text,
            topics,
        )

    for question in questions:
        text = str(question.get("question", ""))

        question_topics[question["id"]] = identify_topics(
            text,
            topics,
        )

    matches = []

    for finding in findings:
        current_finding_topics = finding_topics[finding["id"]]

        if not current_finding_topics:
            continue

        for question in questions:
            current_question_topics = question_topics[question["id"]]

            common_topics = (
                current_finding_topics & current_question_topics
            )

            if common_topics:
                matches.append({
                    "finding_id": finding["id"],
                    "clarification_id": question["id"],
                    "matched_topics": sorted(common_topics),
                })

    return matches
