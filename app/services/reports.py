"""PDF reports generated with ReportLab."""
from datetime import datetime
from io import BytesIO

from reportlab.graphics.charts.barcharts import HorizontalBarChart, VerticalBarChart
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle)

BRAND = colors.HexColor("#4f46e5")
MUTED = colors.HexColor("#64748b")
LIGHT = colors.HexColor("#eef2ff")

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Title"], textColor=BRAND, fontSize=20, spaceAfter=6)
H2 = ParagraphStyle("H2", parent=styles["Heading2"], textColor=BRAND, spaceBefore=12, spaceAfter=6)
BODY = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=10, leading=14)
SMALL = ParagraphStyle("Small", parent=BODY, fontSize=8, textColor=MUTED)


def _table(rows, widths=None, header=True):
    t = Table(rows, colWidths=widths, hAlign="LEFT")
    style = [
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cbd5e1")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), BRAND), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                  ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
        style += [("BACKGROUND", (0, i), (-1, i), LIGHT) for i in range(2, len(rows), 2)]
    t.setStyle(TableStyle(style))
    return t


def _bar(labels, values, title_max=100, horizontal=False, width=16 * cm, height=6 * cm):
    d = Drawing(width, height)
    chart = HorizontalBarChart() if horizontal else VerticalBarChart()
    chart.x, chart.y = (3.5 * cm, 0.6 * cm) if horizontal else (1.2 * cm, 1.2 * cm)
    chart.width = width - chart.x - 0.5 * cm
    chart.height = height - chart.y - 0.4 * cm
    chart.data = [values]
    chart.categoryAxis.categoryNames = labels
    chart.categoryAxis.labels.fontSize = 7
    chart.valueAxis.valueMin = 0
    chart.valueAxis.valueMax = title_max
    chart.valueAxis.labels.fontSize = 7
    chart.bars[0].fillColor = BRAND
    chart.bars[0].strokeColor = None
    if not horizontal:
        chart.categoryAxis.labels.angle = 0
    d.add(chart)
    return d


def _header(story, title, subtitle):
    story.append(Paragraph("MindScope", SMALL))
    story.append(Paragraph(title, H1))
    story.append(Paragraph(f"{subtitle} — generated {datetime.now():%Y-%m-%d %H:%M}", SMALL))
    story.append(Spacer(1, 10))


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(MUTED)
    canvas.drawString(2 * cm, 1.2 * cm, "MindScope — screening tool for research and awareness, not a medical diagnosis.")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()


def _build(story):
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm,
                            bottomMargin=2 * cm, title="MindScope report")
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    buf.seek(0)
    return buf


# --------------------------------------------------------------------------- sections
def _dataset_section(story, stats):
    o = stats["overview"]
    story.append(Paragraph("1. Dataset overview", H2))
    story.append(_table([
        ["Indicator", "Value"],
        ["Students (after cleaning)", f"{o['total']:,}"],
        ["Depression rate", f"{o['rate']}%"],
        ["Average age", o["avg_age"]],
        ["Average CGPA", o["avg_cgpa"]],
        ["Average sleep (hours)", o["avg_sleep"]],
        ["Average study hours / day", o["avg_study_hours"]],
        ["Reported suicidal thoughts", f"{o['pct_suicidal']}%"],
        ["Family history of mental illness", f"{o['pct_family']}%"],
        ["Female students", f"{o['pct_female']}%"],
    ], widths=[9 * cm, 6 * cm]))
    c = stats["cleaning"]
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        f"Cleaning: {c['rows_before']:,} raw rows, {c['removed_others']} removed for 'Others' values, "
        f"{c['removed_missing']} for missing values, {c['removed_duplicates']} duplicates — "
        f"{c['rows_after']:,} rows kept.", SMALL))

    story.append(Paragraph("2. Depression rate by key factor (%)", H2))
    for key, title in [("sleep_duration", "Sleep duration"), ("academic_pressure", "Academic pressure (1-5)"),
                       ("financial_stress", "Financial stress (1-5)"), ("dietary_habits", "Dietary habits")]:
        r = stats["rate_by"][key]
        story.append(Paragraph(title, BODY))
        story.append(_bar(r["labels"], r["rate"], height=4.5 * cm))
    story.append(Paragraph("3. Correlation with depression", H2))
    rows = [["Factor", "Correlation"]] + [[x["label"], f"{x['value']:+.2f}"] for x in stats["correlation"]["target"]]
    story.append(_table(rows, widths=[9 * cm, 4 * cm]))


def _model_section(story, meta, number=4):
    story.append(Paragraph(f"{number}. Model comparison", H2))
    story.append(Paragraph(f"Trained {meta['trained_at']} on {meta['train_rows']:,} rows, "
                           f"tested on {meta['test_rows']:,} rows (80/20 stratified split).", SMALL))
    rows = [["Model", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC"]]
    for key, r in meta["models"].items():
        m = r["metrics"]
        name = r["name"] + (" (active)" if key == meta["active"] else "")
        rows.append([name] + [f"{m[k]:.3f}" for k in ("accuracy", "precision", "recall", "f1", "roc_auc")])
    story.append(_table(rows, widths=[5.2 * cm] + [2.2 * cm] * 5))
    active = meta["models"][meta["active"]]
    cm_ = active["confusion_matrix"]
    story.append(Paragraph(f"Confusion matrix — {active['name']}", BODY))
    story.append(_table([["", "Predicted: no", "Predicted: yes"],
                         ["Actual: no", cm_[0][0], cm_[0][1]],
                         ["Actual: yes", cm_[1][0], cm_[1][1]]], widths=[4 * cm, 4 * cm, 4 * cm]))
    story.append(Paragraph(f"Most important factors — {active['name']} (permutation importance)", BODY))
    imp = active["importance"][:8][::-1]
    mx = max(0.01, max(x["value"] for x in imp)) * 1.15
    story.append(_bar([x["feature"] for x in imp], [max(0, x["value"]) for x in imp], title_max=mx,
                      horizontal=True, height=6.5 * cm))


def _activity_section(story, activity, number=5):
    story.append(Paragraph(f"{number}. Application activity", H2))
    story.append(_table([
        ["Indicator", "Value"],
        ["Registered students", activity["students"]],
        ["Predictions made", activity["predictions"]],
        ["High-risk predictions", activity["high"]],
        ["High-risk cases not yet reviewed", activity["unreviewed"]],
        ["Average predicted risk", f"{activity['avg_prob']}%"],
    ], widths=[9 * cm, 6 * cm]))


# --------------------------------------------------------------------------- public API
def dataset_report(stats):
    story = []
    _header(story, "Dataset analysis report", "Student depression dataset")
    _dataset_section(story, stats)
    return _build(story)


def model_report(meta):
    story = []
    _header(story, "Model performance report", "Machine-learning models")
    _model_section(story, meta, number=1)
    return _build(story)


def activity_report(activity):
    story = []
    _header(story, "Activity report", "Users and predictions")
    _activity_section(story, activity, number=1)
    return _build(story)


def full_report(stats, meta, activity):
    story = []
    _header(story, "Complete analysis report", "Dataset, models and activity")
    _dataset_section(story, stats)
    story.append(PageBreak())
    _model_section(story, meta)
    _activity_section(story, activity)
    return _build(story)


def prediction_report(pred, user, tips, helpline):
    story = []
    _header(story, "My assessment result", f"Assessment #{pred.id}")
    who = user.name if user else "Guest"
    level_color = {"low": "#16a34a", "moderate": "#d97706", "high": "#dc2626"}[pred.level]
    story.append(Paragraph(
        f"<b>{who}</b> — {pred.created_at:%Y-%m-%d %H:%M} — model: {pred.model_name}", BODY))
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        f"<font size=14 color='{level_color}'><b>{pred.level.capitalize()} risk — "
        f"{pred.probability * 100:.0f}% estimated probability</b></font>", BODY))
    story.append(Spacer(1, 10))
    inp = pred.inputs
    story.append(Paragraph("Your answers", H2))
    labels = [("Gender", "gender"), ("Age", "age"), ("Degree", "degree"), ("CGPA", "cgpa"),
              ("Academic pressure (1-5)", "academic_pressure"), ("Study satisfaction (1-5)", "study_satisfaction"),
              ("Study hours / day", "study_hours"), ("Sleep", "sleep_duration"), ("Diet", "dietary_habits"),
              ("Financial stress (1-5)", "financial_stress"), ("Family history", "family_history"),
              ("Suicidal thoughts", "suicidal_thoughts")]
    story.append(_table([["Question", "Answer"]] + [[l, str(inp.get(k, ""))] for l, k in labels],
                        widths=[8 * cm, 7 * cm]))
    contrib = pred.contributions[:6]
    if contrib:
        story.append(Paragraph("What influenced the result", H2))
        story.append(_table([["Factor", "Share of influence (+ raises risk, - lowers it)"]] +
                            [[c["label"], f"{c.get('share', c['impact']) * 100:+.0f}%"] for c in contrib],
                            widths=[7 * cm, 8 * cm]))
    story.append(Paragraph("Advice", H2))
    for tip in tips:
        story.append(Paragraph(f"<b>{tip['title']}.</b> {tip['text']}", BODY))
    story.append(Spacer(1, 10))
    story.append(Paragraph(f"<b>Need help?</b> {helpline}", BODY))
    return _build(story)
