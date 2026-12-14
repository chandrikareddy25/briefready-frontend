
import re
from urllib.parse import urlparse


MAX_PROJECT_NAME_LENGTH = 120
MAX_CATEGORY_LENGTH = 80
MAX_REQUEST_LENGTH = 50000
MAX_TEXT_LENGTH = 10000


def validate_project_name(name):
    """Validate a project name."""

    name = str(name or "").strip()

    if not name:
        raise ValueError("Project name is required.")

    if len(name) > MAX_PROJECT_NAME_LENGTH:
        raise ValueError(
            f"Project name cannot exceed {MAX_PROJECT_NAME_LENGTH} characters."
        )

    return name


def validate_category(category):
    """Validate a project category."""

    category = str(category or "").strip()

    if not category:
        raise ValueError("Project category is required.")

    if len(category) > MAX_CATEGORY_LENGTH:
        raise ValueError(
            f"Project category cannot exceed {MAX_CATEGORY_LENGTH} characters."
        )

    return category


def validate_request_text(request_text):
    """Validate the original client request."""

    request_text = str(request_text or "").strip()

    if not request_text:
        raise ValueError("Client request cannot be empty.")

    if len(request_text) > MAX_REQUEST_LENGTH:
        raise ValueError(
            f"Client request cannot exceed {MAX_REQUEST_LENGTH} characters."
        )

    return request_text


def validate_text_field(value, field_name="Text"):
    """Validate general text fields such as descriptions and responses."""

    value = str(value or "").strip()

    if not value:
        raise ValueError(f"{field_name} cannot be empty.")

    if len(value) > MAX_TEXT_LENGTH:
        raise ValueError(
            f"{field_name} cannot exceed {MAX_TEXT_LENGTH} characters."
        )

    return value


def validate_optional_text(value, field_name="Text"):
    """Validate an optional text field."""

    value = str(value or "").strip()

    if len(value) > MAX_TEXT_LENGTH:
        raise ValueError(
            f"{field_name} cannot exceed {MAX_TEXT_LENGTH} characters."
        )

    return value


def validate_url(url):
    """Validate an external HTTP or HTTPS URL."""

    url = str(url or "").strip()

    if not url:
        raise ValueError("URL cannot be empty.")

    if len(url) > 2048:
        raise ValueError("URL is too long.")

    parsed_url = urlparse(url)

    if parsed_url.scheme not in {"http", "https"}:
        raise ValueError("Only HTTP and HTTPS URLs are supported.")

    if not parsed_url.netloc:
        raise ValueError("Please provide a valid URL.")

    if not re.match(r"^[a-zA-Z0-9.-]+$", parsed_url.hostname or ""):
        raise ValueError("The URL contains an invalid hostname.")

    return url


def validate_choice(value, allowed_values, field_name="Selection"):
    """Ensure a value belongs to an allowed list."""

    value = str(value or "").strip()

    if value not in allowed_values:
        raise ValueError(
            f"Invalid {field_name}. Allowed values: "
            + ", ".join(allowed_values)
        )

    return value
