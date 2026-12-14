
from services.finding_detection_service import (
    detect_finding_candidates,
)

test_requests = [
    (
        "Booking example",
        "Build a website with appointment booking."
    ),
    (
        "Contradiction example",
        "The website must support mobile only and desktop only."
    ),
    (
        "Assumption example",
        "Create a user friendly website using the latest technology."
    ),
    (
        "Combined example",
        "Build a website with appointment booking and login. "
        "The website must be mobile only and desktop only. "
        "It should have a user friendly interface."
    ),
]

for name, request in test_requests:
    print(f"\n{name}")
    print("-" * 40)

    findings = detect_finding_candidates(request)

    if not findings:
        print("No candidates detected.")
    else:
        for finding in findings:
            print(
                finding["finding_type"],
                "-",
                finding["title"],
            )
            print("Reason:", finding["description"])
            print("Human review required:", finding["review_required"])
