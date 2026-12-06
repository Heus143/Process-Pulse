
"""ProcessPulse report generation and PDF export."""

from io import BytesIO
from xml.sax.saxutils import escape

import pandas as pd

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


def _safe_value(value, default="N/A"):
    """Convert values safely for report display."""

    if value is None:
        return default

    try:
        if pd.isna(value):
            return default
    except (TypeError, ValueError):
        pass

    return str(value)


def _normalize_ai_report(ai_report):
    """
    Normalize GenAI output into a plain text string.

    Supports:
    - Normal string
    - (report_text, generation_mode) tuple
    - Dictionary containing report text
    """

    if ai_report is None:
        return ""

    # generate_advanced_report() returns (text, mode).
    if isinstance(ai_report, tuple):
        if len(ai_report) > 0:
            ai_report = ai_report[0]
        else:
            return ""

    if isinstance(ai_report, dict):
        ai_report = (
            ai_report.get("report")
            or ai_report.get("text")
            or ai_report.get("content")
            or ""
        )

    if isinstance(ai_report, str):
        return ai_report.strip()

    return str(ai_report).strip()


def _append_dataframe_section(lines, heading, dataframe, limit=20):
    """Append a DataFrame section to a text report."""

    lines.extend([
        "",
        heading,
        "-" * 35,
    ])

    if dataframe is not None and not dataframe.empty:
        lines.append(
            dataframe.head(limit).to_string(index=False)
        )
    else:
        lines.append("No data available.")


def build_report(
    summary: dict,
    scored: pd.DataFrame,
    activities: pd.DataFrame,
    transitions: pd.DataFrame,
) -> str:
    """Build the standard text report."""

    lines = [
        "PROCESSPULSE - PROCESS INTELLIGENCE REPORT",
        "=" * 55,
        "",
        "1. EXECUTIVE SUMMARY",
        "-" * 30,
    ]

    for key, value in (summary or {}).items():
        lines.append(
            f"{key.replace('_', ' ').title()}: {_safe_value(value)}"
        )

    _append_dataframe_section(
        lines,
        "2. ACTIVITY ANALYSIS",
        activities,
        limit=10,
    )

    _append_dataframe_section(
        lines,
        "3. WORKFLOW TRANSITIONS",
        transitions,
        limit=10,
    )

    _append_dataframe_section(
        lines,
        "4. ANOMALY REVIEW",
        scored,
        limit=20,
    )

    lines.extend([
        "",
        "5. ANALYTICAL LIMITATIONS",
        "-" * 30,
        "- Results depend on the quality and completeness of event logs.",
        "- Anomaly detection identifies statistical patterns, not confirmed errors.",
        "- Waiting times represent gaps between consecutive recorded activities.",
        "- Historical trends describe the available observation period only.",
        "- Findings should be validated with operational business context.",
        "",
        "END OF REPORT",
    ])

    return "\n".join(lines)


def build_advanced_report(
    summary: dict,
    scored: pd.DataFrame = None,
    activities: pd.DataFrame = None,
    transitions: pd.DataFrame = None,
    bottlenecks: pd.DataFrame = None,
    trends: pd.DataFrame = None,
    ai_report: str = "",
) -> str:
    """Build a consolidated report containing all analytics sections."""

    ai_text = _normalize_ai_report(ai_report)

    sections = [
        "PROCESSPULSE - ADVANCED PROCESS INTELLIGENCE REPORT",
        "=" * 65,
        "",
        "1. EXECUTIVE SUMMARY",
        "-" * 35,
    ]

    for key, value in (summary or {}).items():
        sections.append(
            f"{key.replace('_', ' ').title()}: {_safe_value(value)}"
        )

    report_sections = [
        ("2. ACTIVITY ANALYSIS", activities),
        ("3. PROCESS TRANSITIONS", transitions),
        ("4. BOTTLENECK ANALYSIS", bottlenecks),
        ("5. HISTORICAL TREND ANALYSIS", trends),
        ("6. ANOMALY ANALYSIS", scored),
    ]

    for heading, dataframe in report_sections:
        _append_dataframe_section(
            sections,
            heading,
            dataframe,
            limit=20,
        )

    sections.extend([
        "",
        "7. GENAI REPORT",
        "-" * 35,
        ai_text or "No GenAI report generated.",
        "",
        "8. ANALYTICAL LIMITATIONS",
        "-" * 35,
        "- Results depend on the quality and completeness of event logs.",
        "- Anomaly detection identifies statistical patterns, not confirmed errors.",
        "- Waiting times represent gaps between consecutive recorded activities.",
        "- Historical trends describe the available observation period only.",
        "- AI-generated observations must be validated before operational decisions.",
        "",
        "END OF REPORT",
    ])

    return "\n".join(sections)


def _make_table(dataframe, available_width, small_style):
    """Create a PDF table from a DataFrame."""

    display_df = dataframe.copy().head(20).fillna("N/A")

    headers = [
        Paragraph(
            escape(str(column)),
            small_style,
        )
        for column in display_df.columns
    ]

    table_data = [headers]

    for row in display_df.itertuples(index=False, name=None):
        table_data.append([
            Paragraph(
                escape(_safe_value(value)),
                small_style,
            )
            for value in row
        ])

    column_count = max(len(display_df.columns), 1)
    column_width = available_width / column_count

    data_table = Table(
        table_data,
        colWidths=[column_width] * column_count,
        repeatRows=1,
        hAlign="LEFT",
    )

    data_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#245A9C")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#D5DFEA")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))

    return data_table


def build_pdf_report(
    summary: dict,
    scored: pd.DataFrame = None,
    activities: pd.DataFrame = None,
    transitions: pd.DataFrame = None,
    bottlenecks: pd.DataFrame = None,
    trends: pd.DataFrame = None,
    ai_report: str = "",
) -> bytes:
    """Generate a downloadable PDF report and return its bytes."""

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="ProcessPulse Process Intelligence Report",
        author="ProcessPulse",
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ProcessPulseTitle",
        parent=styles["Title"],
        fontSize=20,
        leading=25,
        textColor=colors.HexColor("#17365D"),
        alignment=TA_CENTER,
        spaceAfter=8 * mm,
    )

    heading_style = ParagraphStyle(
        "ProcessPulseHeading",
        parent=styles["Heading2"],
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#245A9C"),
        spaceBefore=5 * mm,
        spaceAfter=3 * mm,
        keepWithNext=True,
    )

    body_style = ParagraphStyle(
        "ProcessPulseBody",
        parent=styles["BodyText"],
        fontSize=8.5,
        leading=12,
        spaceAfter=2 * mm,
        wordWrap="CJK",
    )

    ai_body_style = ParagraphStyle(
        "ProcessPulseAI",
        parent=body_style,
        fontSize=9,
        leading=13,
        spaceAfter=2.5 * mm,
        splitLongWords=True,
    )

    small_style = ParagraphStyle(
        "ProcessPulseSmall",
        parent=styles["BodyText"],
        fontSize=7,
        leading=9,
        wordWrap="CJK",
        splitLongWords=True,
    )

    story = [
        Paragraph("PROCESSPULSE", title_style),
        Paragraph(
            "Process Intelligence & Analytics Report",
            body_style,
        ),
        Spacer(1, 4 * mm),
        Paragraph("1. Executive Summary", heading_style),
    ]

    # Executive summary table.
    summary_rows = [
        [
            Paragraph("<b>Metric</b>", body_style),
            Paragraph("<b>Value</b>", body_style),
        ]
    ]

    for key, value in (summary or {}).items():
        summary_rows.append([
            Paragraph(
                escape(key.replace("_", " ").title()),
                small_style,
            ),
            Paragraph(
                escape(_safe_value(value)),
                small_style,
            ),
        ])

    summary_table = Table(
        summary_rows,
        colWidths=[75 * mm, 95 * mm],
        repeatRows=1,
    )

    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17365D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D5DFEA")),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F5F8FC")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))

    story.append(summary_table)

    # Analytics sections.
    report_sections = [
        ("2. Activity Analysis", activities),
        ("3. Process Transitions", transitions),
        ("4. Bottleneck Analysis", bottlenecks),
        ("5. Historical Trend Analysis", trends),
        ("6. Anomaly Analysis", scored),
    ]

    available_width = A4[0] - 32 * mm

    for heading, dataframe in report_sections:
        story.append(
            Paragraph(escape(heading), heading_style)
        )

        if dataframe is None or dataframe.empty:
            story.append(
                Paragraph("No data available.", body_style)
            )
            continue

        story.append(
            _make_table(
                dataframe,
                available_width,
                small_style,
            )
        )

    # GenAI report section.
    story.append(
        Paragraph("7. GenAI Report", heading_style)
    )

    ai_text = _normalize_ai_report(ai_report)

    if ai_text:
        for line in ai_text.splitlines():
            cleaned_line = line.strip()

            if not cleaned_line:
                story.append(Spacer(1, 2 * mm))
                continue

            # Format common AI report headings.
            if (
                len(cleaned_line) < 100
                and (
                    cleaned_line.startswith("#")
                    or (
                        cleaned_line[:1].isdigit()
                        and "." in cleaned_line[:4]
                    )
                )
            ):
                heading_text = cleaned_line.lstrip("#").strip()
                story.append(
                    Paragraph(
                        f"<b>{escape(heading_text)}</b>",
                        body_style,
                    )
                )
            else:
                story.append(
                    Paragraph(
                        escape(cleaned_line),
                        ai_body_style,
                    )
                )
    else:
        story.append(
            Paragraph("No GenAI report generated.", body_style)
        )

    # Analytical limitations.
    story.append(
        Paragraph("8. Analytical Limitations", heading_style)
    )

    limitations = [
        "Results depend on the quality and completeness of event logs.",
        "Anomaly detection identifies statistical patterns, not confirmed errors.",
        "Waiting times represent gaps between consecutive recorded activities.",
        "Historical trends describe the available observation period only.",
        "AI-generated observations must be validated before operational decisions.",
    ]

    for limitation in limitations:
        story.append(
            Paragraph(
                f"- {escape(limitation)}",
                body_style,
            )
        )

    # Footer with page numbers.
    def add_page_number(canvas, doc):
        canvas.saveState()

        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#667085"))

        canvas.drawString(
            16 * mm,
            10 * mm,
            "ProcessPulse | Process Intelligence",
        )

        canvas.drawRightString(
            A4[0] - 16 * mm,
            10 * mm,
            f"Page {doc.page}",
        )

        canvas.restoreState()

    document.build(
        story,
        onFirstPage=add_page_number,
        onLaterPages=add_page_number,
    )

    return buffer.getvalue()
