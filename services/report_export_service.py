
from pathlib import Path
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    HRFlowable,
)
from docx import Document
from docx.shared import Inches, Pt, RGBColor


BASE_DIR = Path(__file__).resolve().parent.parent
REPORT_EXPORT_DIR = BASE_DIR / "data" / "reports"


def ensure_report_directory():
    REPORT_EXPORT_DIR.mkdir(parents=True, exist_ok=True)


def export_report_to_pdf(report):
    if not report or not report.get("report_content"):
        raise ValueError("Report content is not available.")

    ensure_report_directory()

    report_id = report["id"]
    file_path = REPORT_EXPORT_DIR / f"{report_id}.pdf"

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="ReportTitle",
        parent=styles["Title"],
        fontSize=18,
        leading=22,
        textColor=colors.HexColor("#17365D"),
        spaceAfter=14,
    ))

    story = []

    for line in report["report_content"].splitlines():
        line = line.strip()

        if not line:
            story.append(Spacer(1, 6))
            continue

        if line == "---":
            story.append(HRFlowable(width="100%", color=colors.grey))
            continue

        if line.startswith("# "):
            story.append(Paragraph(line[2:], styles["ReportTitle"]))
        elif line.startswith("## "):
            story.append(Paragraph(line[3:], styles["Heading2"]))
        elif line.startswith("### "):
            story.append(Paragraph(line[4:], styles["Heading3"]))
        elif line.startswith("- "):
            story.append(Paragraph(
                f"&bull; {line[2:]}",
                styles["BodyText"]
            ))
        else:
            safe_line = (
                line.replace("&", "&amp;")
                    .replace("<", "&lt;")
                    .replace(">", "&gt;")
            )
            story.append(Paragraph(safe_line, styles["BodyText"]))

    document.build(story)

    file_path.write_bytes(buffer.getvalue())

    return {
        "report_id": report_id,
        "format": "PDF",
        "file_path": str(file_path),
        "file_name": file_path.name,
    }


def export_report_to_docx(report):
    if not report or not report.get("report_content"):
        raise ValueError("Report content is not available.")

    ensure_report_directory()

    report_id = report["id"]
    file_path = REPORT_EXPORT_DIR / f"{report_id}.docx"

    document = Document()

    section = document.sections[0]
    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(0.8)
    section.right_margin = Inches(0.8)

    normal_style = document.styles["Normal"]
    normal_style.font.name = "Arial"
    normal_style.font.size = Pt(10)

    for line in report["report_content"].splitlines():
        line = line.strip()

        if not line:
            continue

        if line.startswith("# "):
            document.add_heading(line[2:], level=0)
        elif line.startswith("## "):
            document.add_heading(line[3:], level=1)
        elif line.startswith("### "):
            document.add_heading(line[4:], level=2)
        elif line.startswith("- "):
            document.add_paragraph(line[2:], style="List Bullet")
        elif line == "---":
            document.add_paragraph()
        else:
            document.add_paragraph(line)

    document.save(file_path)

    return {
        "report_id": report_id,
        "format": "DOCX",
        "file_path": str(file_path),
        "file_name": file_path.name,
    }
