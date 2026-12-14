"""
Secure storage helpers for delivery-evidence uploads.
"""
import re
import uuid
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
EVIDENCE_UPLOAD_DIR = BASE_DIR / "uploads" / "evidence"
MAX_EVIDENCE_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

ALLOWED_EVIDENCE_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".txt", ".csv", ".xlsx",
    ".png", ".jpg", ".jpeg", ".webp", ".gif",
    ".mp4", ".mov"
}


def sanitize_evidence_filename(filename: str) -> str:
    """Keep only a safe basename and conservative filename characters."""
    name = Path(str(filename or "")).name
    name = re.sub(r"[^A-Za-z0-9._-]", "_", name)
    name = name.strip("._")
    return name[:160] or "evidence_upload"


def validate_evidence_upload(filename: str, content: bytes) -> None:
    extension = Path(filename or "").suffix.lower()
    if extension not in ALLOWED_EVIDENCE_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EVIDENCE_EXTENSIONS))
        raise ValueError(f"Unsupported evidence file type. Allowed: {allowed}")

    if not content:
        raise ValueError("The uploaded evidence file is empty.")

    if len(content) > MAX_EVIDENCE_FILE_SIZE:
        raise ValueError("Evidence file exceeds the 10 MB limit.")


def save_evidence_file(project_id: str, original_filename: str, content: bytes) -> str:
    """Persist bytes and return a project-relative path for the evidence row."""
    validate_evidence_upload(original_filename, content)

    safe_name = sanitize_evidence_filename(original_filename)
    project_dir = EVIDENCE_UPLOAD_DIR / str(project_id)
    project_dir.mkdir(parents=True, exist_ok=True)

    stored_name = f"{uuid.uuid4().hex}_{safe_name}"
    destination = project_dir / stored_name
    destination.write_bytes(content)

    return str(destination.relative_to(BASE_DIR))


def resolve_evidence_file(relative_path: str) -> Path:
    """Resolve a stored evidence path while preventing path traversal."""
    if not relative_path:
        raise ValueError("No uploaded file is associated with this evidence.")

    root = EVIDENCE_UPLOAD_DIR.resolve()
    candidate = (BASE_DIR / relative_path).resolve()

    if root not in candidate.parents:
        raise ValueError("Invalid evidence file path.")

    if not candidate.is_file():
        raise FileNotFoundError("The evidence file could not be found.")

    return candidate


def delete_evidence_file(relative_path: str) -> bool:
    """Delete only files located inside the evidence upload directory."""
    if not relative_path:
        return False

    root = EVIDENCE_UPLOAD_DIR.resolve()
    candidate = (BASE_DIR / relative_path).resolve()

    if root not in candidate.parents:
        raise ValueError("Invalid evidence file path.")

    if candidate.exists() and candidate.is_file():
        candidate.unlink()
        return True

    return False
