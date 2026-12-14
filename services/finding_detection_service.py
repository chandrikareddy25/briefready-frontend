
import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
PATTERN_FILE = BASE_DIR / "data" / "analysis_finding_patterns.json"


def load_finding_patterns():
    with PATTERN_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def _add_candidate(results, pattern, explanation):
    results.append({
        "pattern_id": pattern["id"],
        "finding_type": pattern["finding_type"],
        "title": pattern["name"],
        "category": pattern["category"],
        "description": explanation,
        "severity": pattern["severity"],
        "status": "Open",
        "review_required": True,
    })


def detect_finding_candidates(original_request):
    """
    Conservatively identifies possible missing information,
    contradictions and assumptions.

    These are candidates for human review, not confirmed facts.
    """

    text = str(original_request or "").strip().lower()

    if not text:
        raise ValueError("Original client request cannot be empty.")

    patterns = {
        item["id"]: item for item in load_finding_patterns()
    }

    results = []

    # -----------------------------------
    # 1. MISSING INFORMATION
    # -----------------------------------

    # Booking feature without essential booking rules
    if any(word in text for word in ["booking", "appointment", "reservation"]):
        missing = []

        if not any(word in text for word in ["duration", "minutes", "hours"]):
            missing.append("booking duration")

        if not any(word in text for word in ["availability", "available slots", "time slots"]):
            missing.append("availability and time-slot rules")

        if not any(word in text for word in ["cancellation", "cancel"]):
            missing.append("cancellation rules")

        if missing:
            _add_candidate(
                results,
                patterns["MI001"],
                "The request mentions booking functionality but does not specify: "
                + ", ".join(missing) + ".",
            )

    # Website or application without platform details
    if any(word in text for word in ["website", "web application", "web app"]):
        if not any(word in text for word in [
            "mobile", "desktop", "responsive", "browser", "device"
        ]):
            _add_candidate(
                results,
                patterns["MI003"],
                "The request mentions a website or web application but does not "
                "specify its target device or platform compatibility.",
            )

    # Login or personal data without security expectations
    if any(word in text for word in [
        "login", "log in", "user account", "personal data", "payment"
    ]):
        if not any(word in text for word in [
            "security", "authentication", "encryption",
            "privacy", "access control"
        ]):
            _add_candidate(
                results,
                patterns["MI004"],
                "The request includes accounts, payments or personal data "
                "but does not describe the expected security requirements.",
            )

    # -----------------------------------
    # 2. CONTRADICTIONS
    # -----------------------------------

    contradiction_pairs = [
        (
            "CT001",
            ["mobile only", "only mobile"],
            ["desktop only", "only desktop"],
            "The request appears to specify both mobile-only and desktop-only support."
        ),
        (
            "CT002",
            ["public access", "accessible to everyone"],
            ["admin only", "restricted to administrators"],
            "The request appears to specify both public access and administrator-only access."
        ),
        (
            "CT003",
            ["online payment", "pay online", "payment gateway"],
            ["cash only", "no online payment"],
            "The request appears to contain conflicting payment expectations."
        ),
        (
            "CT004",
            ["multiple bookings per slot", "several bookings per slot"],
            ["one booking per slot", "single booking per slot"],
            "The request appears to specify conflicting booking capacity rules."
        ),
        (
            "CT005",
            ["include a blog", "must include a blog"],
            ["exclude the blog", "blog is not required"],
            "The request appears to both include and exclude the same deliverable."
        ),
    ]

    for pattern_id, group_a, group_b, explanation in contradiction_pairs:
        if any(term in text for term in group_a) and any(
            term in text for term in group_b
        ):
            _add_candidate(
                results,
                patterns[pattern_id],
                explanation,
            )

    # -----------------------------------
    # 3. ASSUMPTIONS
    # -----------------------------------

    assumption_rules = [
        (
            "AS001",
            ["user friendly", "easy to use", "simple interface"],
            "The request uses a subjective user-experience description "
            "without defining what the client expects.",
        ),
        (
            "AS002",
            ["latest technology", "modern technology", "best framework"],
            "The request refers to a technology choice without identifying "
            "the client's preferred or approved technology.",
        ),
        (
            "AS003",
            ["third party integration", "external service", "payment gateway"],
            "An external integration is mentioned, but its provider or "
            "integration expectations may need confirmation.",
        ),
        (
            "AS004",
            ["content will be provided", "content creation", "product descriptions"],
            "Content responsibilities or the exact content to be supplied "
            "may need confirmation.",
        ),
        (
            "AS005",
            ["ongoing support", "regular updates", "maintenance support"],
            "The request mentions ongoing maintenance or support without "
            "clearly defining responsibility.",
        ),
    ]

    for pattern_id, triggers, explanation in assumption_rules:
        if any(term in text for term in triggers):
            _add_candidate(
                results,
                patterns[pattern_id],
                explanation,
            )

    return results
