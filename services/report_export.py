"""
PDF reports for analyses (skill gap now; ATS review in Milestone 6).

A readable, shareable alternative to raw JSON downloads.
"""

import io
from datetime import date
from html import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.platypus.flowables import HRFlowable

from services.pdf_export import _register_family, make_safe


ACCENT = colors.HexColor("#4f46e5")
INK = colors.HexColor("#1f2937")
MUTED = colors.HexColor("#5d6b82")
PRIORITY_COLOURS = {"High": "#b91c1c", "Medium": "#b45309", "Low": "#0f766e"}


def _styles(names):
    return {
        "title": ParagraphStyle("t", fontName=names["bold"], fontSize=19, leading=23, textColor=INK),
        "meta": ParagraphStyle("m", fontName=names["regular"], fontSize=9.5, leading=13, textColor=MUTED),
        "h2": ParagraphStyle("h2", fontName=names["bold"], fontSize=12, leading=15, textColor=ACCENT, spaceBefore=12, spaceAfter=5),
        "body": ParagraphStyle("b", fontName=names["regular"], fontSize=10, leading=14, textColor=INK),
        "small": ParagraphStyle("s", fontName=names["regular"], fontSize=9, leading=12, textColor=MUTED),
        "cell": ParagraphStyle("c", fontName=names["regular"], fontSize=9.2, leading=12, textColor=INK),
        "cell_bold": ParagraphStyle("cb", fontName=names["bold"], fontSize=9.2, leading=12, textColor=INK),
    }


def _text(value, supported):
    return escape(make_safe(str(value or ""), supported), quote=False)


def _skill_list(items, supported, style):
    if not items:
        return Paragraph("None identified.", style)
    return Paragraph(" · ".join(_text(i, supported) for i in items), style)


def build_skill_report_pdf(analysis, candidate_name="", target_role=""):
    """Render a skill-gap analysis (the service's dict) as a PDF report."""

    names, supported = _register_family("sans")
    st = _styles(names)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
        title=make_safe(f"Skill Gap Analysis - {candidate_name}".strip(" -"), supported),
        author="ResumeAI", creator="ResumeAI",
    )

    role = target_role or analysis.get("target_role") or "Target role"
    match = analysis.get("match_percentage", 0)

    story = [
        Paragraph("Skill Gap Analysis", st["title"]),
        Paragraph(
            _text(f"{candidate_name} · {role} · {date.today().strftime('%d %B %Y')}", supported),
            st["meta"],
        ),
        HRFlowable(width="100%", thickness=1.2, color=ACCENT, spaceBefore=6, spaceAfter=8),
    ]

    summary = Table(
        [[
            Paragraph(f"<b>{match}%</b><br/><font size=8.5 color='#5d6b82'>Skill match</font>", st["body"]),
            Paragraph(f"<b>{len(analysis.get('matched_skills', []))}</b><br/><font size=8.5 color='#5d6b82'>Matched skills</font>", st["body"]),
            Paragraph(f"<b>{len(analysis.get('missing_skills', []))}</b><br/><font size=8.5 color='#5d6b82'>Skills to develop</font>", st["body"]),
        ]],
        colWidths=[58 * mm] * 3,
    )
    summary.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#e3e7ef")),
        ("INNERGRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#e3e7ef")),
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8f9fc")),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(summary)

    if analysis.get("analysis_summary"):
        story += [Paragraph("Summary", st["h2"]), Paragraph(_text(analysis["analysis_summary"], supported), st["body"])]

    story += [
        Paragraph("Matched skills", st["h2"]),
        _skill_list(analysis.get("matched_skills"), supported, st["body"]),
        Paragraph("Skills to develop", st["h2"]),
        _skill_list(analysis.get("missing_skills"), supported, st["body"]),
    ]

    if analysis.get("recommended_skills"):
        story += [
            Paragraph("Additional recommended skills", st["h2"]),
            _skill_list(analysis["recommended_skills"], supported, st["body"]),
        ]

    roadmap = analysis.get("learning_roadmap") or []

    if roadmap:
        story.append(Paragraph("Learning roadmap", st["h2"]))

        rows = [[
            Paragraph("<b>Skill</b>", st["cell"]),
            Paragraph("<b>Priority</b>", st["cell"]),
            Paragraph("<b>Time</b>", st["cell"]),
            Paragraph("<b>Why and how</b>", st["cell"]),
        ]]

        for item in sort_roadmap(roadmap):
            priority = str(item.get("priority") or "")
            colour = PRIORITY_COLOURS.get(priority, "#374151")
            rows.append([
                Paragraph(f"{_text(item.get('skill'), supported)}<br/><font size=8 color='#5d6b82'>{_text(item.get('type'), supported)}</font>", st["cell_bold"]),
                Paragraph(f"<font color='{colour}'><b>{_text(priority, supported)}</b></font>", st["cell"]),
                Paragraph(_text(item.get("estimated_time"), supported), st["cell"]),
                Paragraph(
                    f"{_text(item.get('reason'), supported)}<br/><font color='#4f46e5'>Next step:</font> {_text(item.get('learning_action'), supported)}",
                    st["cell"],
                ),
            ])

        table = Table(rows, colWidths=[36 * mm, 20 * mm, 22 * mm, 96 * mm], repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef0ff")),
            ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor("#e3e7ef")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(table)

    story += [
        Spacer(1, 14),
        Paragraph(
            "The skill match is an indicative estimate based on the skills listed in your "
            "profile and the job description. Generated by ResumeAI with Google Gemini.",
            st["small"],
        ),
    ]

    doc.build(story)

    return buffer.getvalue()


def sort_roadmap(roadmap):
    """High priority first, then Medium, then Low, keeping AI order within each."""

    order = {"High": 0, "Medium": 1, "Low": 2}

    return sorted(
        [item for item in roadmap if isinstance(item, dict)],
        key=lambda item: order.get(str(item.get("priority", "")).title(), 3),
    )


STATUS_MARKS = {"pass": ("PASS", "#0f766e"), "warn": ("CHECK", "#b45309"), "fail": ("FIX", "#b91c1c")}


def build_ats_report_pdf(analysis, candidate_name="", source_name=""):
    """Render the ATS and HR panel review as a PDF report."""

    names, supported = _register_family("sans")
    st = _styles(names)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
        title=make_safe(f"Resume Review - {candidate_name}".strip(" -"), supported),
        author="ResumeAI", creator="ResumeAI",
    )

    t = lambda value: _text(value, supported)

    story = [
        Paragraph("Resume Review: ATS &amp; Hiring Panel", st["title"]),
        Paragraph(t(" · ".join(x for x in [candidate_name, source_name, date.today().strftime("%d %B %Y")] if x)), st["meta"]),
        HRFlowable(width="100%", thickness=1.2, color=ACCENT, spaceBefore=6, spaceAfter=8),
    ]

    scores = analysis.get("category_scores", {})
    cells = [Paragraph(f"<b>{analysis.get('overall_score', 0)}</b><br/><font size=8.5 color='#5d6b82'>Overall estimate</font>", st["body"])]
    cells += [
        Paragraph(f"<b>{value}</b><br/><font size=8.5 color='#5d6b82'>{t(name)}</font>", st["body"])
        for name, value in scores.items()
    ]

    table = Table([cells], colWidths=[174 * mm / len(cells)] * len(cells))
    table.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#e3e7ef")),
        ("INNERGRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#e3e7ef")),
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8f9fc")),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(table)

    if analysis.get("summary"):
        story += [Paragraph("Overall assessment", st["h2"]), Paragraph(t(analysis["summary"]), st["body"])]

    def bullets(title, items):
        if items:
            story.append(Paragraph(title, st["h2"]))
            for item in items:
                story.append(Paragraph(f"• {t(item)}", st["body"]))

    bullets("Red flags", analysis.get("red_flags"))
    bullets("Top recommendations", analysis.get("recommendations"))

    panel = analysis.get("panel", {})
    reviewers = [
        ("ATS parser", panel.get("ats_parser", {}), "verdict", ["findings"]),
        ("Recruiter", panel.get("recruiter", {}), "first_impression", ["strengths", "concerns"]),
        ("Hiring manager", panel.get("hiring_manager", {}), "technical_fit", ["strengths", "gaps", "interview_questions"]),
    ]

    story.append(Paragraph("Hiring panel (AI reviewer opinions)", st["h2"]))

    for title, data, main_field, lists in reviewers:
        score = data.get("score")
        header = f"<b>{t(title)}</b>" + (f" · {score}/100" if score is not None else "")
        if title == "Recruiter" and data.get("shortlist"):
            header += f" · Shortlist: {t(data['shortlist'])}"
        story.append(Paragraph(header, st["body"]))
        if data.get(main_field):
            story.append(Paragraph(t(data[main_field]), st["small"]))
        for field in lists:
            for item in data.get(field, []):
                label = field.replace("_", " ").capitalize()
                story.append(Paragraph(f"• <font color='#5d6b82'>{t(label)}:</font> {t(item)}", st["cell"]))
        story.append(Spacer(1, 6))

    keyword_rows = [
        ["Matched keywords", ", ".join(analysis.get("matched_keywords", [])) or "None"],
        ["Missing keywords", ", ".join(analysis.get("missing_keywords", [])) or "None"],
    ]
    story.append(Paragraph(f"Keywords ({round(analysis.get('match_percentage', 0))}% coverage)", st["h2"]))
    for label, value in keyword_rows:
        story.append(Paragraph(f"<b>{t(label)}:</b> {t(value)}", st["body"]))

    checks = analysis.get("checks") or []
    if checks:
        story.append(Paragraph("Rule-based checks", st["h2"]))
        rows = [[Paragraph("<b>Result</b>", st["cell"]), Paragraph("<b>Check</b>", st["cell"]), Paragraph("<b>Finding and fix</b>", st["cell"])]]
        for check in checks:
            mark, colour = STATUS_MARKS.get(check["status"], ("", "#374151"))
            fix = f"<br/><font color='#4f46e5'>Fix:</font> {t(check['fix'])}" if check["status"] != "pass" and check.get("fix") else ""
            rows.append([
                Paragraph(f"<font color='{colour}'><b>{mark}</b></font>", st["cell"]),
                Paragraph(f"<b>{t(check['label'])}</b><br/><font size=8 color='#5d6b82'>{t(check['category'])}</font>", st["cell"]),
                Paragraph(t(check["detail"]) + fix, st["cell"]),
            ])
        table = Table(rows, colWidths=[16 * mm, 50 * mm, 108 * mm], repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef0ff")),
            ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor("#e3e7ef")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(table)

    rewrites = analysis.get("bullet_rewrites") or []
    if rewrites:
        story.append(Paragraph("Suggested rewrites", st["h2"]))
        for item in rewrites:
            story.append(Paragraph(f"<font color='#b91c1c'>Before:</font> {t(item['original'])}", st["body"]))
            story.append(Paragraph(f"<font color='#0f766e'>After:</font> {t(item['improved'])}", st["body"]))
            if item.get("reason"):
                story.append(Paragraph(t(item["reason"]), st["small"]))
            story.append(Spacer(1, 6))

    story += [
        Spacer(1, 12),
        Paragraph(
            "Scores are application-level estimates by ResumeAI. They are not official scores from any "
            "commercial Applicant Tracking System, and employers' systems differ.",
            st["small"],
        ),
    ]

    doc.build(story)

    return buffer.getvalue()
