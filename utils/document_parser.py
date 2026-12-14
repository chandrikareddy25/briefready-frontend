
from pathlib import Path

import fitz
from docx import Document


SUPPORTED_EXTENSIONS = {".pdf", ".docx"}


def get_file_extension(filename):
    return Path(filename).suffix.lower()


def validate_document_type(filename):
    extension = get_file_extension(filename)

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            "Unsupported document format. Please upload a PDF or DOCX file."
        )

    return extension


def extract_text_from_pdf(file_path):
    """
    Extract selectable text from a PDF document.

    Scanned PDFs containing only images may require OCR,
    which will be considered separately.
    """
    extracted_pages = []

    try:
        with fitz.open(file_path) as pdf:
            if pdf.page_count == 0:
                raise ValueError("The PDF document is empty.")

            for page_number, page in enumerate(pdf, start=1):
                page_text = page.get_text("text").strip()

                if page_text:
                    extracted_pages.append(
                        f"Page {page_number}\n{page_text}"
                    )

    except (fitz.FileDataError, RuntimeError) as error:
        raise ValueError(
            "The PDF could not be opened or read."
        ) from error

    return "\n\n".join(extracted_pages).strip()


def extract_text_from_docx(file_path):
    """Extract paragraphs and table content from a DOCX document."""

    try:
        document = Document(file_path)

        extracted_parts = []

        for paragraph in document.paragraphs:
            text = paragraph.text.strip()

            if text:
                extracted_parts.append(text)

        for table in document.tables:
            for row in table.rows:
                cells = [
                    cell.text.strip()
                    for cell in row.cells
                ]

                if any(cells):
                    extracted_parts.append(
                        " | ".join(cells)
                    )

    except Exception as error:
        raise ValueError(
            "The DOCX document could not be opened or read."
        ) from error

    return "\n\n".join(extracted_parts).strip()


def extract_document_text(file_path):
    """
    Main extraction function.
    Automatically selects the PDF or DOCX parser.
    """

    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("The uploaded document was not found.")

    extension = validate_document_type(path.name)

    if extension == ".pdf":
        extracted_text = extract_text_from_pdf(path)

    elif extension == ".docx":
        extracted_text = extract_text_from_docx(path)

    else:
        raise ValueError("Unsupported document format.")

    if not extracted_text:
        raise ValueError(
            "No readable text was found. "
            "The document may be empty or contain scanned images only."
        )

    return {
        "filename": path.name,
        "file_type": extension.replace(".", "").upper(),
        "extracted_text": extracted_text,
        "character_count": len(extracted_text)
    }
