#!/usr/bin/env python3
# ruff: noqa: E501
"""Produce a paginated Word report and its fixed-layout PDF from the same blocks."""

from __future__ import annotations

import argparse
import re
from html import escape
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
from PIL import Image
from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, Table, TableStyle

BASE = Path(__file__).resolve().parent
STEM = "Mastermind_Game_System_SBA_Report"
ICON = BASE.parents[2] / "apps/web/public/icon-512.png"
W, H = A4
M = 53
WIDTH = W - 2 * M
HEIGHT = H - 102
TITLE = "Mastermind Game System"
CANDIDATE = "CHAN, YU SHING"
DETAILS = [
    ["Candidate name", CANDIDATE],
    ["Class and number", "6B / 4"],
    ["Student ID", "s202101127"],
    ["School", "CCC Ming Kei College"],
    ["Report revision", "30 December 2026   /   v1.2.0"],
]
SUMMARY = """# Executive summary

Mastermind asks a player to recover a hidden sequence of colours from limited feedback. Each peg can earn credit only once, even when a colour occurs several times. The game must also reject invalid guesses without charging a turn and preserve a reliable record of the result.

The v1.2.0 submission runs locally from an extracted Python archive. Local presets use a computer Code Maker. Custom also supports a human. History displays the latest 20 readable matches and calculates the win rate over the entire readable history. Only wins earn a rank. A separate local daily challenge rewards speed without changing the ordinary score.

## Principal findings

**Table 1. Main findings and supporting checks**

| Question | Evidence |
| --- | --- |
| Are the feedback counts correct? | Both counts agreed with an independent calculation for all 390,625 pairs of four-position codes drawn from five colours. |
| Can the extracted game run locally? | The extracted archive passed 54 tests per interpreter on three Python versions. A direct launch also succeeded with site packages disabled. |
| What did the repository tests cover? | All 177 tests passed in the service-backed run. Its core measurement covered 300 executable statements and 74 branches. |
| What remains uncertain? | The local score file is editable. Human privacy depends on the terminal. New-player usability has not been measured in a participant study. |

## How to use this report

Chapters 1 to 3 define the problem, the data and the acceptance criteria. Chapters 4 and 5 show the algorithms and source excerpts. Chapters 6 to 8 connect the observed results to the original evaluation. Chapter 9 gives the sources and the commands for reproducing key checks.

The school program is the local command-line game. The separate online service provides account and multiplayer functions. Their scores and data stores have different purposes throughout this report.
"""


def fonts():
    for folder, names in [
        ("C:/Windows/Fonts", ["arial.ttf", "arialbd.ttf", "ariali.ttf", "consola.ttf"]),
        (
            "/System/Library/Fonts/Supplemental",
            ["Arial.ttf", "Arial Bold.ttf", "Arial Italic.ttf", "Courier New.ttf"],
        ),
        (
            "/usr/share/fonts/truetype/liberation2",
            [
                "LiberationSans-Regular.ttf",
                "LiberationSans-Bold.ttf",
                "LiberationSans-Italic.ttf",
                "LiberationMono-Regular.ttf",
            ],
        ),
        (
            "/usr/share/fonts/truetype/dejavu",
            [
                "DejaVuSans.ttf",
                "DejaVuSans-Bold.ttf",
                "DejaVuSans-Oblique.ttf",
                "DejaVuSansMono.ttf",
            ],
        ),
    ]:
        if all((Path(folder) / f).exists() for f in names):
            for label, filename in zip(("Body", "Strong", "Slant", "Fixed"), names, strict=True):
                pdfmetrics.registerFont(TTFont(label, str(Path(folder) / filename)))
            pdfmetrics.registerFontFamily(
                "Body", normal="Body", bold="Strong", italic="Slant", boldItalic="Strong"
            )
            return
    raise RuntimeError("Supply Arial or Liberation Sans and a monospace typeface.")


def blocks(section):
    lines = section.strip().splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        i += 1
        if not line:
            continue
        if line.startswith("~~~") or line.startswith("\x60\x60\x60"):
            start = i
            while not lines[i].startswith(line[:3]):
                i += 1
            yield "code", lines[start:i]
            i += 1
        elif line.startswith("|"):
            rows = [line]
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i])
                i += 1
            yield (
                "table",
                [
                    [x.strip() for x in row.strip(" |").split("|")]
                    for row in rows
                    if not re.fullmatch(r"[\s|:\-]+", row)
                ],
            )
        elif line.startswith("[[FIGURE:"):
            filename, caption = line[9:-2].split("|", 1)
            yield "fig", (BASE / "assets" / filename, caption)
        elif line.startswith("# "):
            yield "title", line[2:]
        elif line.startswith("**Table "):
            yield "label", line.strip("*")
        elif line.startswith("## "):
            yield "sub", line[3:]
        elif line.startswith("> "):
            yield "quote", line[2:]
        elif line.startswith("- "):
            yield "list", "•  " + line[2:]
        elif re.match(r"^\d+\.\s+", line):
            yield "list", line
        else:
            yield "body", line


def text(s):
    return (
        re.sub(r"(\*\*|\x60)|(?<!\w)\*([^*]+)\*(?!\w)", lambda m: m[2] or "", s)
        .replace("●", "black")
        .replace("○", "white")
    )


def widths(rows):
    n = len(rows[0])
    parts = {
        2: [0.31, 0.69],
        3: [0.26, 0.37, 0.37],
        4: [0.20, 0.27, 0.29, 0.24],
        5: [0.18, 0.19, 0.24, 0.20, 0.19],
        6: [0.16, 0.15, 0.17, 0.16, 0.20, 0.16],
    }[n]
    if rows[0][0] == "ID":
        parts = [0.08, 0.31, 0.36, 0.25]
    if rows[0][0] == "Case":
        parts = [0.12, 0.37, 0.38, 0.13]
    if rows[0][0] == "Step" and n == 3:
        parts = [0.11, 0.44, 0.45]
    if rows[0][0] == "CSV column in file order":
        parts = [0.31, 0.28, 0.41]
    if rows[0][0] == "Error":
        parts = [0.09, 0.27, 0.30, 0.34]
    if rows[0][0] == "Input row":
        parts = [0.14, 0.15, 0.32, 0.21, 0.18]
    assert all(len(row) == n for row in rows), rows
    return [p * WIDTH for p in parts]


def style(kind, z):
    # Face, size, leading, space before and after.
    return {
        "title": ("Strong", 20, 25, 0, 16),
        "sub": ("Strong", 13.7, 17, 7, 7),
        "body": ("Body", z, 1.35 * z, 0, 9),
        "quote": ("Slant", z - 0.4, 1.33 * z, 4, 10),
        "list": ("Body", z - 0.35, 1.25 * z, 0, 5),
        "label": ("Strong", 9.5, 12, 4, 3),
        "caption": ("Slant", 9.3, 12, 4, 11),
        "code": ("Fixed", min(9.7, z - 0.6), 12, 0, 0),
        "table": ("Body", min(z - 0.95, 10.2), 1.16 * z, 0, 0),
    }[kind]


def figure_size(path, z):
    with Image.open(path) as im:
        w, h = im.size
    scale = min(WIDTH / w, (24.8 * z) / h)
    return scale * w, scale * h


def paragraph(s, kind, z, head=False):
    face, size, lead, _, _ = style(kind, z)
    if head:
        face = "Strong"
    label = escape(text(s))
    if s.startswith('`"'):
        label = label.replace(" ", "&#160;")
    if s.startswith("**") and "**" in s[2:]:
        strong = text(s.split("**")[1])
        label = label.replace(escape(strong), "<b>" + escape(strong) + "</b>", 1)
    return Paragraph(
        label,
        ParagraphStyle(
            kind,
            fontName=face,
            fontSize=size,
            leading=lead,
            textColor=colors.white
            if head
            else colors.HexColor("#505050" if kind == "caption" else "#161616"),
            alignment=TA_CENTER if kind == "caption" else 0,
            splitLongWords=True,
        ),
    )


def render(canvas, items, z):
    y = H - 51

    def draw(obj, before=0, after=0, indent=0):
        nonlocal y
        _, height = obj.wrap(WIDTH - 2 * indent, HEIGHT)
        y -= before + height
        if canvas:
            obj.drawOn(canvas, M + indent, y)
        y -= after

    for kind, val in items:
        if kind == "fig":
            path, cap = val
            fw, fh = figure_size(path, z)
            y -= fh + 5
            if canvas:
                canvas.drawImage(str(path), (W - fw) / 2, y, width=fw, height=fh, mask="auto")
            draw(paragraph(cap, "caption", z), 4, 11)
        elif kind == "table":
            data = [[paragraph(s, kind, z, j == 0) for s in row] for j, row in enumerate(val)]
            obj = Table(
                data,
                colWidths=widths(val),
                style=TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#292929")),
                        (
                            "ROWBACKGROUNDS",
                            (0, 1),
                            (-1, -1),
                            [colors.white, colors.HexColor("#f1f1f1")],
                        ),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("TOPPADDING", (0, 0), (-1, -1), z * 0.47),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), z * 0.47),
                        ("LINEBELOW", (0, 1), (-1, -1), 0.4, colors.HexColor("#bcbcbc")),
                    ]
                ),
            )
            draw(obj, 4, 12)
        elif kind == "code":
            sz = min(9.8, (WIDTH - 20) / max(pdfmetrics.stringWidth(s, "Fixed", 1) for s in val))
            if canvas:
                canvas.setFillGray(0.956)
                canvas.rect(M, y - 12 * len(val) - 16, WIDTH, len(val) * 12 + 16, stroke=0, fill=1)
                canvas.setFillGray(0.1)
                canvas.setFont("Fixed", sz)
                for j, s in enumerate(val):
                    canvas.drawString(M + 10, y - 17 - 12 * j, s)
            y -= len(val) * 12 + 26
        else:
            _, _, _, before, after = style(kind, z)
            draw(paragraph(val, kind, z), before, after, 10 if kind == "quote" else 0)
    return H - 51 - y


def font_size(items):
    for z in (12, 11.75, 11.5, 11.25, 11, 10.75, 10.5, 10.25, 10, 9.75, 9.5, 9.25, 9):
        if render(None, items, z) < HEIGHT - 8:
            return z
    raise ValueError(items[0])


def pdf_cover(c):
    c.drawImage(str(ICON), (W - 76) / 2, H - 185, width=76, height=76, mask="auto")
    for offset, size, txt in [
        (224, 16, "Hong Kong Diploma of Secondary Education"),
        (246, 16, "Information and Communication Technology"),
        (275, 17, "School-based Assessment"),
        (367, 34, "Mastermind"),
        (410, 34, "Game System"),
    ]:
        c.setFont("Strong", size)
        c.drawCentredString(W / 2, H - offset, txt)
    for i, (title, v) in enumerate(DETAILS):
        y = H - 512 - 31 * i
        c.setFillGray(0.94)
        c.rect(M + 15, y - 10, 155, 31, fill=1, stroke=0)
        c.setFillGray(0.06)
        c.setFont("Strong", 10)
        c.drawString(M + 23, y, title)
        c.setFont("Body", 10)
        c.drawString(M + 182, y, v)
        c.setStrokeGray(0.77)
        c.setLineWidth(0.45)
        c.line(M + 15, y - 10, W - M - 15, y - 10)


def pdf_index(c, title, rows):
    c.setFont("Strong", 20)
    c.drawString(M, H - 70, title)
    y = H - 100
    for label, num in rows:
        c.setFont("Strong" if re.match(r"^\d+   ", label) else "Body", 10.5)
        c.drawString(M, y, label)
        c.drawRightString(W - M, y, str(num))
        c.linkRect("", f"p{num}", (M, y - 3, W - M, y + 11), relative=0, thickness=0)
        y -= 18.6


def pdf_report(dest, pages, indexes, sizes):
    rl_config.useA85 = False
    c = Canvas(str(dest), pagesize=A4, pageCompression=1)
    c.setTitle(TITLE + " | v1.2.0")
    c.setAuthor(CANDIDATE)
    for num in range(1, 76):
        c.bookmarkPage(f"p{num}")
        if num == 1:
            pdf_cover(c)
        elif num in indexes:
            title, rows = indexes[num]
            c.addOutlineEntry(title, f"p{num}")
            pdf_index(c, title, rows)
        else:
            c.addOutlineEntry(pages[num][0][1], f"p{num}")
            height = render(c, pages[num], sizes[num])
            if height > HEIGHT:
                raise ValueError(num)
        c.showPage()
    c.save()


def wp(p, kind="body", z=11):
    _, _, leading, before, after = style(kind, z)
    fmt = p.paragraph_format
    fmt.line_spacing = Pt(leading)
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.widow_control = False
    if kind == "label":
        fmt.keep_with_next = True
    if kind == "quote":
        fmt.left_indent = Pt(10)
        fmt.right_indent = Pt(10)
    return p


def wr(p, s, face, size, color="161616"):
    run = p.add_run(s)
    run.font.name = "Consolas" if face == "Fixed" else "Arial"
    run.font.size = Pt(size)
    run.bold = face == "Strong"
    run.italic = face == "Slant"
    run.font.color.rgb = RGBColor.from_string(color)
    return run


def mark(p, num):
    elem = OxmlElement("w:bookmarkStart")
    elem.set(qn("w:id"), str(num))
    elem.set(qn("w:name"), f"p{num}")
    p._p.insert(1, elem)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), str(num))
    p._p.append(end)


def shade(pr, fill):
    tag = OxmlElement("w:shd")
    tag.set(qn("w:fill"), fill)
    pr.append(tag)


def word_table(d, rows, z, cover=False):
    sizes = widths(rows)
    t = d.add_table(rows=len(rows), cols=len(sizes))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for col, size in zip(t.columns, sizes, strict=True):
        col.width = Pt(size)
    for i, row in enumerate(t.rows):
        if i == 0 and not cover:
            row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
        for j, cell in enumerate(row.cells):
            cell.width = Pt(sizes[j])
            if cover:
                fill = "EEEEEE" if j == 0 else "FFFFFF"
            else:
                fill = "292929" if not i else ("FFFFFF" if i % 2 else "F1F1F1")
            shade(cell._tc.get_or_add_tcPr(), fill)
            p = wp(cell.paragraphs[0], "table", z)
            pad = 9 if cover else z * 0.37
            p.paragraph_format.space_before = Pt(pad)
            p.paragraph_format.space_after = Pt(pad)
            heading = not cover and i == 0
            face = "Strong" if heading or (cover and j == 0) else "Body"
            wr(p, text(rows[i][j]), face, style("table", z)[1], "FFFFFF" if heading else "181818")


def word_cover(d):
    p = d.add_paragraph()
    p.paragraph_format.space_before = Pt(60)
    p.paragraph_format.space_after = Pt(18)
    p.alignment = 1
    p.add_run().add_picture(str(ICON), width=Pt(76))
    for s, size, space in [
        ("Hong Kong Diploma of Secondary Education", 16, 0),
        ("Information and Communication Technology", 16, 0),
        ("School-based Assessment", 17, 40),
        ("Mastermind\nGame System", 34, 61),
    ]:
        p = d.add_paragraph(style="Title" if size == 34 else "Normal")
        p.alignment = 1
        p.paragraph_format.line_spacing = Pt(size * 1.3)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(space)
        wr(p, s, "Strong", size, "000000")
    word_table(d, DETAILS, 11, True)


def word_title(d, num, title):
    p = wp(d.add_paragraph(style="Heading 1"), "title")
    p.paragraph_format.page_break_before = True
    wr(p, title, "Strong", 20, "000000")
    mark(p, num)


def word_index(d, num, title, rows):
    word_title(d, num, title)
    for label, target in rows:
        p = wp(d.add_paragraph())
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = Pt(14)
        p.paragraph_format.tab_stops.add_tab_stop(
            Pt(WIDTH - 4), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS
        )
        link = OxmlElement("w:hyperlink")
        link.set(qn("w:anchor"), f"p{target}")
        run = wr(p, label, "Strong" if re.match(r"^\d+   ", label) else "Body", 10.5)
        link.append(run._r)
        p._p.append(link)
        wr(p, "\t" + str(target), "Body", 10.5)


def word_report(dest, pages, indexes, sizes):
    d = Document()
    sec = d.sections[0]
    sec.page_height = Pt(H)
    sec.page_width = Pt(W)
    sec.left_margin = sec.right_margin = Pt(M)
    sec.top_margin = sec.bottom_margin = Pt(49)
    d.core_properties.title = TITLE + " | v1.2.0"
    d.core_properties.author = CANDIDATE
    d.core_properties.comments = ""
    for name in ("Title", "Heading 1", "Heading 2", "Normal"):
        s = d.styles[name]
        s.font.name = "Arial"
        s.font.color.rgb = RGBColor.from_string("161616")
        pr = s.element.get_or_add_pPr()
        for tag in pr.findall(qn("w:pBdr")):
            pr.remove(tag)
    word_cover(d)
    for num in range(2, 76):
        if num in indexes:
            word_index(d, num, *indexes[num])
            continue
        z = sizes[num] - 0.25
        for kind, val in pages[num]:
            if kind == "title":
                word_title(d, num, val)
            elif kind == "fig":
                path, cap = val
                width, _ = figure_size(path, z)
                p = d.add_paragraph()
                p.alignment = 1
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.0
                pic = p.add_run().add_picture(str(path), width=Pt(width))
                pic._inline.docPr.set("descr", cap)
                p = wp(d.add_paragraph(), "caption")
                p.alignment = 1
                wr(p, cap, "Slant", 9.3, "505050")
            elif kind == "code":
                p = wp(d.add_paragraph(), kind, z)
                p.paragraph_format.space_after = Pt(10)
                shade(p._p.get_or_add_pPr(), "F4F4F4")
                wr(p, "\n".join(val), "Fixed", min(9.5, 810 / max(len(s) for s in val)))
            elif kind == "table":
                word_table(d, val, z)
            else:
                p = wp(d.add_paragraph(style="Heading 2" if kind == "sub" else "Normal"), kind, z)
                face, size, *_ = style(kind, z)
                if val.startswith("**") and "**" in val[2:]:
                    _, strong, end = val.split("**", 2)
                    wr(p, text(strong), "Strong", size)
                    val = end
                wr(p, text(val), face, size)
    d.save(dest)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=BASE)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    fonts()
    parts = re.split(
        r"(?m)(?=^# )", (BASE / "report_source.md").read_text(encoding="utf8").strip()
    )[1:]
    assert len(parts) == 70
    pages = {2: list(blocks(SUMMARY))}
    pages.update({n: list(blocks(section)) for n, section in enumerate(parts, 6)})
    contents = [(items[0][1], n) for n, items in pages.items()]
    figures = [(val[1], n) for n, items in pages.items() for kind, val in items if kind == "fig"]
    indexes = {
        3: ("Contents", contents[:36]),
        4: ("Contents continued", contents[36:]),
        5: ("Figures", figures),
    }
    sizes = {n: font_size(items) for n, items in pages.items()}
    for n, items in pages.items():
        for kind, val in items:
            if kind == "table":
                assert len(val) >= 2
        print(n, sizes[n], int(render(None, items, sizes[n])), items[0][1])
    pdf_report(args.out / (STEM + ".pdf"), pages, indexes, sizes)
    word_report(args.out / (STEM + ".docx"), pages, indexes, sizes)


if __name__ == "__main__":
    main()
