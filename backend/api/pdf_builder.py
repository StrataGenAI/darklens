"""PDF report generation using ReportLab."""

import io
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ACCENT = colors.HexColor("#7c5cfc")
DARK_BG = colors.HexColor("#0a0a0b")
TEXT_COLOR = colors.HexColor("#e8e8ea")
TEXT_SECONDARY = colors.HexColor("#888892")


def _build_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        "DLTitle",
        parent=styles["Title"],
        fontSize=20,
        textColor=ACCENT,
        spaceAfter=6 * mm,
    ))
    styles.add(ParagraphStyle(
        "DLSubtitle",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.gray,
        spaceAfter=10 * mm,
    ))
    styles.add(ParagraphStyle(
        "DLHeading",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=ACCENT,
        spaceBefore=6 * mm,
        spaceAfter=3 * mm,
    ))
    styles.add(ParagraphStyle(
        "DLUser",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#3b82f6"),
        spaceBefore=4 * mm,
        spaceAfter=1 * mm,
    ))
    styles.add(ParagraphStyle(
        "DLAssistant",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#333333"),
        spaceBefore=2 * mm,
        spaceAfter=1 * mm,
        leftIndent=10 * mm,
    ))
    styles.add(ParagraphStyle(
        "DLMeta",
        parent=styles["Normal"],
        fontSize=7,
        textColor=colors.gray,
    ))
    return styles


def generate_pdf(data: dict) -> bytes:
    """Generate a PDF report from report data and return bytes."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )
    styles = _build_styles()
    story = []

    # Title
    story.append(Paragraph("DarkLens Report", styles["DLTitle"]))

    report_type = data.get("type", "export")
    exported_at = data.get("exported_at", datetime.now().isoformat())
    exported_by = data.get("exported_by", "unknown")
    story.append(Paragraph(
        f"Type: {report_type} | Exported: {exported_at[:19]} | By: {exported_by}",
        styles["DLSubtitle"],
    ))

    if report_type == "conversation_export":
        _build_conversation_pdf(story, data, styles)
    elif report_type == "search_export":
        _build_search_pdf(story, data, styles)

    doc.build(story)
    return buf.getvalue()


def _build_conversation_pdf(story: list, data: dict, styles):
    """Render conversation messages into the PDF."""
    story.append(Paragraph("Conversation", styles["DLHeading"]))

    conv_id = data.get("conversation_id", "N/A")
    story.append(Paragraph(f"Conversation ID: {conv_id}", styles["DLMeta"]))
    story.append(Spacer(1, 4 * mm))

    for msg in data.get("messages", []):
        role = msg.get("role", "unknown")
        content = msg.get("content", "")
        timestamp = msg.get("timestamp", "")

        # Escape HTML entities
        content = (
            content.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
        # Truncate very long messages
        if len(content) > 3000:
            content = content[:3000] + "... [truncated]"

        if role == "user":
            story.append(Paragraph(f"[User] {content}", styles["DLUser"]))
        else:
            story.append(Paragraph(f"[Assistant] {content}", styles["DLAssistant"]))

        if timestamp:
            story.append(Paragraph(timestamp[:19], styles["DLMeta"]))

        # Sources
        sources = msg.get("sources")
        if sources and isinstance(sources, list):
            for src in sources[:5]:
                url = src.get("url", "") if isinstance(src, dict) else str(src)
                story.append(Paragraph(f"  Source: {url}", styles["DLMeta"]))


def _build_search_pdf(story: list, data: dict, styles):
    """Render search results as a table in the PDF."""
    story.append(Paragraph("Search Results", styles["DLHeading"]))

    query = data.get("query", "N/A")
    total = data.get("total", 0)
    story.append(Paragraph(f"Query: {query} | Total results: {total}", styles["DLMeta"]))
    story.append(Spacer(1, 4 * mm))

    results = data.get("results", [])
    if not results:
        story.append(Paragraph("No results found.", styles["Normal"]))
        return

    # Build table
    table_data = [["URL", "Threat Type", "Severity", "Excerpt"]]
    for r in results[:50]:
        url = str(r.get("url", ""))[:40]
        threat = str(r.get("threat_type", ""))
        severity = str(r.get("severity", ""))
        excerpt = str(r.get("excerpt", r.get("summary", "")))[:80]
        table_data.append([url, threat, severity, excerpt])

    table = Table(table_data, colWidths=[45 * mm, 25 * mm, 18 * mm, 70 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("ALIGN", (2, 0), (2, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8f8f8")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 2 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2 * mm),
    ]))
    story.append(table)
