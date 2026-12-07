"""Convert the presentation scripts (Markdown) to nicely formatted PDFs.

Usage:  python tools/md_to_pdf.py SCRIPT_PRESENTATION_FR.md PRESENTATION_SCRIPT.md
"""
import re
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle)
from reportlab.platypus.flowables import HRFlowable

FONTS = Path("C:/Windows/Fonts")
pdfmetrics.registerFont(TTFont("Arial", str(FONTS / "arial.ttf")))
pdfmetrics.registerFont(TTFont("Arial-Bold", str(FONTS / "arialbd.ttf")))
pdfmetrics.registerFont(TTFont("Arial-Italic", str(FONTS / "ariali.ttf")))
pdfmetrics.registerFont(TTFont("Arial-BoldItalic", str(FONTS / "arialbi.ttf")))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold", italic="Arial-Italic",
                              boldItalic="Arial-BoldItalic")
pdfmetrics.registerFont(TTFont("Sym", str(FONTS / "seguisym.ttf")))

BRAND = colors.HexColor("#4f46e5")
SOFT = colors.HexColor("#eef2ff")
QUOTE_BG = colors.HexColor("#f5f6fb")
MUTED = colors.HexColor("#64748b")

BODY = ParagraphStyle("body", fontName="Arial", fontSize=10.5, leading=15, spaceAfter=5, alignment=TA_LEFT)
TITLE = ParagraphStyle("title", parent=BODY, fontName="Arial-Bold", fontSize=24, leading=30, textColor=BRAND,
                       spaceAfter=8)
H2 = ParagraphStyle("h2", parent=BODY, fontName="Arial-Bold", fontSize=16, leading=21, textColor=BRAND,
                    spaceBefore=10, spaceAfter=6, keepWithNext=1)
H3 = ParagraphStyle("h3", parent=BODY, fontName="Arial-Bold", fontSize=12.5, leading=17, spaceBefore=8,
                    spaceAfter=4, textColor=colors.HexColor("#1e1b4b"), keepWithNext=1)
KEEP = ParagraphStyle("keep", parent=BODY, keepWithNext=1)
QUOTE = ParagraphStyle("quote", parent=BODY, fontSize=10.5, leading=15.5, spaceAfter=3,
                       textColor=colors.HexColor("#111827"))
CELL = ParagraphStyle("cell", parent=BODY, fontSize=9.5, leading=13, spaceAfter=0)
CELL_HEAD = ParagraphStyle("cellh", parent=CELL, fontName="Arial-Bold", textColor=colors.white)


def inline(text: str) -> str:
    """Markdown inline -> ReportLab markup."""
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"`([^`]+)`", r'<font name="Courier" color="#4338ca">\1</font>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", text)
    for sym in "✔✘→":
        text = text.replace(sym, f'<font name="Sym">{sym}</font>')
    return text


QUOTE_ITEM = ParagraphStyle("quoteitem", parent=QUOTE, leftIndent=14, bulletIndent=0)


def quote_box(lines):
    """A 'what to say' box: light background with a brand-colored left bar.
    `lines` keep their indentation: an indented line continues the previous item/paragraph."""
    blocks = []  # [bullet or None, text]
    for ln in lines:
        if not ln.strip():
            blocks.append(None)
            continue
        m = re.match(r"^(\d+\.|-)\s+(.*)", ln.strip())
        if m and not ln.startswith("  "):
            blocks.append([m.group(1) if m.group(1) != "-" else "•", m.group(2)])
        elif blocks and blocks[-1] is not None and (ln.startswith(" ") or blocks[-1][0] is None):
            blocks[-1][1] += " " + ln.strip()
        else:
            blocks.append([None, ln.strip()])
    rows = []
    for b in blocks:
        if b is None:
            continue
        bullet, text = b
        rows.append([Paragraph(inline(text), QUOTE_ITEM if bullet else QUOTE, bulletText=bullet)])
    # one row per paragraph so long boxes can split across pages
    t = Table(rows, colWidths=[16.4 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), QUOTE_BG),
        ("LINEBEFORE", (0, 0), (0, -1), 3, BRAND),
        ("LEFTPADDING", (0, 0), (-1, -1), 12), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, 0), 8), ("BOTTOMPADDING", (0, -1), (-1, -1), 8),
    ]))
    return t


def strip_quote(raw: str) -> str:
    """Remove the '>' marker but keep any extra indentation after it."""
    s = raw.strip()[1:]
    return s[1:] if s.startswith(" ") else s


def md_table(rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    cells = [r for r in cells if not all(re.fullmatch(r":?-+:?", c) for c in r)]
    ncol = len(cells[0])
    widths = {2: [5 * cm, 11.4 * cm], 3: [4.4 * cm, 3 * cm, 9 * cm]}.get(ncol, [16.4 * cm / ncol] * ncol)
    if ncol == 3 and cells[0][0] == "":  # confusion matrix
        widths = [5.6 * cm, 5.4 * cm, 5.4 * cm]
    data = [[Paragraph(inline(c), CELL_HEAD if i == 0 else CELL) for c in row] for i, row in enumerate(cells)]
    t = Table(data, colWidths=widths, repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), BRAND),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    style += [("BACKGROUND", (0, i), (-1, i), SOFT) for i in range(2, len(data), 2)]
    t.setStyle(TableStyle(style))
    return t


def convert(md_path: Path, pdf_path: Path):
    lines = md_path.read_text(encoding="utf-8").splitlines()
    story, i = [], 0
    while i < len(lines):
        raw = lines[i]
        line = raw.strip()
        if not line:
            i += 1
            continue
        if line.startswith("# "):
            story.append(Paragraph(inline(line[2:]), TITLE))
        elif line.startswith("## "):
            story.append(Paragraph(inline(line[3:]), H2))
        elif line.startswith("### "):
            story.append(Paragraph(inline(line[4:]), H3))
        elif line == "---":
            story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#cbd5e1"),
                                    spaceBefore=6, spaceAfter=6))
        elif line.startswith(">"):
            block = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                block.append(strip_quote(lines[i]))
                i += 1
            story.append(quote_box(block))
            story.append(Spacer(1, 6))
            continue
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i])
                i += 1
            story.append(md_table(rows))
            story.append(Spacer(1, 8))
            continue
        elif re.match(r"^(\d+\.|-)\s", line):
            # list (items may be followed by indented quote lines)
            while i < len(lines) and re.match(r"^(\d+\.|-)\s", lines[i].strip()):
                m = re.match(r"^(\d+\.|-)\s+(.*)", lines[i].strip())
                bullet = m.group(1) if m.group(1) != "-" else "•"
                has_block = i + 1 < len(lines) and lines[i + 1].startswith("   ") and lines[i + 1].strip()
                story.append(Paragraph(inline(m.group(2)), KEEP if has_block else BODY, bulletText=bullet))
                i += 1
                block = []
                while i < len(lines) and lines[i].startswith("   ") and lines[i].strip():
                    s = lines[i].strip()
                    block.append(strip_quote(lines[i]) if s.startswith(">") else s)
                    i += 1
                if block:
                    story.append(quote_box(block))
                    story.append(Spacer(1, 4))
                while i < len(lines) and not lines[i].strip() and i + 1 < len(lines) \
                        and re.match(r"^(\d+\.|-)\s", lines[i + 1].strip()):
                    i += 1
            continue
        else:
            para = [line]
            i += 1
            while i < len(lines) and lines[i].strip() and not re.match(r"^(#|>|\||---|\d+\.\s|-\s)",
                                                                       lines[i].strip()):
                para.append(lines[i].strip())
                i += 1
            text = " ".join(para)
            # labels such as "Dire :" or "**Q: ...?**" stay on the same page as what follows
            label = text.rstrip("*").rstrip().endswith((":", "?")) or text.startswith("**Q")
            story.append(Paragraph(inline(text), KEEP if label else BODY))
            continue
        i += 1

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Arial", 8)
        canvas.setFillColor(MUTED)
        canvas.drawString(2 * cm, 1.2 * cm, "MindScope")
        canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, str(doc.page))
        canvas.restoreState()

    doc = SimpleDocTemplate(str(pdf_path), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=1.8 * cm, bottomMargin=2 * cm, title=md_path.stem.replace("_", " "))
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print("written", pdf_path)


if __name__ == "__main__":
    for name in sys.argv[1:]:
        p = Path(name)
        convert(p, p.with_suffix(".pdf"))
