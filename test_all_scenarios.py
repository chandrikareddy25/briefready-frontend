
import json
from pathlib import Path

from services.sample_engine import analyze_request

BASE_DIR = Path(__file__).resolve().parent
SCENARIO_FILE = BASE_DIR / "data" / "sample_scenarios.json"

with open(SCENARIO_FILE, "r", encoding="utf-8") as file:
    data = json.load(file)

if isinstance(data, dict):
    scenarios = data.get("scenarios", [])
else:
    scenarios = data

if not scenarios:
    raise ValueError("No scenarios found in sample_scenarios.json")

print("\nBRIEFREADY - DOMAIN REQUIREMENT TEST")
print("=" * 65)

for index, scenario in enumerate(scenarios, start=1):
    request = (
        scenario.get("original_request")
        or scenario.get("client_request")
        or scenario.get("request")
    )

    name = scenario.get("name") or scenario.get("id") or f"Scenario {index}"

    if not request:
        print(f"\n{index}. {name}")
        print("ERROR: Original request not found.")
        continue

    result = analyze_request(request)

    requirements = result.get("requirements", [])
    related_scenarios = result.get("related_scenarios", [])

    print(f"\n{index}. {name}")
    print("-" * 65)
    print("Request:", request)
    print("Matched scenarios:", [
        item.get("name") for item in related_scenarios
    ])

    print("Requirements generated:", len(requirements))

    for requirement in requirements:
        title = requirement.get("title", "Untitled")
        requirement_type = requirement.get(
            "requirement_type", "Not specified"
        )
        print(f"  - {title} [{requirement_type}]")

print("\n" + "=" * 65)
print("DOMAIN TEST COMPLETED")
