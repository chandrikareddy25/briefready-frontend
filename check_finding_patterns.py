
import json
from pathlib import Path

file_path = Path("data/analysis_finding_patterns.json")

with file_path.open("r", encoding="utf-8") as file:
    patterns = json.load(file)

print("Finding patterns loaded:", len(patterns))

for finding_type in [
    "Missing Information",
    "Contradiction",
    "Assumption",
]:
    count = sum(
        1 for pattern in patterns
        if pattern["finding_type"] == finding_type
    )
    print(f"{finding_type}: {count}")

print("JSON validation successful.")
