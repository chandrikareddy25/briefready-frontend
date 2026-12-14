
from utils.validators import (
    validate_project_name,
    validate_category,
    validate_request_text,
    validate_text_field,
    validate_optional_text,
    validate_url,
    validate_choice
)


print("\n1. VALID PROJECT DETAILS")

print(
    "Project name:",
    validate_project_name("Business Website")
)

print(
    "Category:",
    validate_category("Business Website")
)

print(
    "Request:",
    validate_request_text("Create a website with a contact form.")
)


print("\n2. INVALID INPUT CHECKS")

invalid_checks = [
    ("Empty project name", lambda: validate_project_name("")),
    ("Empty category", lambda: validate_category("")),
    ("Empty request", lambda: validate_request_text("")),
    ("Empty text field", lambda: validate_text_field("", "Description")),
    ("Invalid URL", lambda: validate_url("not-a-url")),
    ("Invalid choice", lambda: validate_choice("Unknown", ["Draft", "Approved"]))
]

for label, check in invalid_checks:
    try:
        check()
        print(label, ": FAILED")
    except ValueError:
        print(label, ": Correctly rejected")


print("\n3. VALID URL CHECK")

url = validate_url("https://example.com/project")

print("URL accepted:", url)


print("\n4. OPTIONAL TEXT CHECK")

print(
    "Empty optional text:",
    validate_optional_text("")
)


print("\n5. CHOICE VALIDATION")

print(
    "Valid status:",
    validate_choice("Draft", ["Draft", "Approved"], "Project status")
)


print("\n6. VALIDATION TEST COMPLETED")
print("True")
