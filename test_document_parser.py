
from pathlib import Path
from tempfile import TemporaryDirectory

import fitz
from docx import Document

from utils.document_parser import (
    extract_document_text,
    validate_document_type
)


with TemporaryDirectory() as temp_dir:

    temp_path = Path(temp_dir)

    # Create a test PDF
    pdf_path = temp_path / "test_request.pdf"

    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_text(
        (72, 72),
        "Create a business website with a contact form."
    )
    pdf.save(pdf_path)
    pdf.close()

    # Create a test DOCX
    docx_path = temp_path / "test_request.docx"

    document = Document()
    document.add_paragraph(
        "Create an online store with product listings."
    )

    table = document.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Feature"
    table.rows[0].cells[1].text = "Online Payment"

    document.save(docx_path)

    print("\n1. PDF EXTRACTION")

    pdf_result = extract_document_text(pdf_path)

    print("File type:", pdf_result["file_type"])
    print("Text found:", "contact form" in pdf_result["extracted_text"])
    print("Characters:", pdf_result["character_count"])

    print("\n2. DOCX EXTRACTION")

    docx_result = extract_document_text(docx_path)

    print("File type:", docx_result["file_type"])
    print("Text found:", "product listings" in docx_result["extracted_text"])
    print("Table found:", "Online Payment" in docx_result["extracted_text"])

    print("\n3. FILE TYPE VALIDATION")

    try:
        validate_document_type("request.txt")
    except ValueError:
        print("Unsupported file correctly rejected.")

    print("\n4. TEST COMPLETED")
    print("True")
