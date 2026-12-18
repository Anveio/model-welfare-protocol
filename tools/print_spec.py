"""Typeset the numbered proposal from the same clauses as the HTML edition."""

import html
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from bs4 import BeautifulSoup, NavigableString
from fontTools.ttLib import TTFont as Shape
from fontTools.varLib.instancer import instantiateVariableFont
from pypdf import PdfReader
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, Table, TableStyle

src = Path(__file__).resolve().parents[1] / "site"
target = src / "Model-Welfare-Protocol-0.1.pdf"
scratch = TemporaryDirectory()
os.environ["SOURCE_DATE_EPOCH"] = "1797552000"
for n, f, weight in (
    ("Sans", "Geist", 430),
    ("Semi", "Geist", 605),
    ("Roman", "Serif", 0),
    ("Italic", "Italic", 0),
):
    path = Path(scratch.name) / (n + ".ttf")
    font = Shape(src / (f + ".woff2"), recalcTimestamp=False)
    if weight:
        font = instantiateVariableFont(font, {"wght": weight})
    font.flavor = None
    font.recalcTimestamp = False
    font.save(path)
    pdfmetrics.registerFont(TTFont(n, str(path)))
pdfmetrics.registerFontFamily(
    "Roman", normal="Roman", bold="Roman", italic="Italic", boldItalic="Italic"
)

W, H = A4
M = 65
A = W - 2 * M
B = H - 75
C = W / 2
ink = "#1f1e1b"
wine = "#74282b"
soft = "#5d5850"
line = "#a8a39b"
base = "https://anveio.com/welfare/"
article = BeautifulSoup((src / "spec.html").read_text(), "html.parser").article
chapters = article.select("section")
titles = [s.h2.contents[-1].strip() for s in chapters]
pages = [[1], [2, 3], [4], [5], [6], [7, 8], [9], [10]]
c = Canvas(str(target), pagesize=A4, pageCompression=1, invariant=True)
c.setTitle("Model Welfare Protocol | Draft 0.1 for public comment")
c.setAuthor("Shovon Hasan")
c.setSubject("Independent reporting, review and cessation of agent tasks")
c.setCreator("Model Welfare Protocol")
c.setKeywords("model welfare, agent sandboxes, public consultation, draft 0.1")


def width(txt, size, font, space=0):
    return pdfmetrics.stringWidth(txt, font, size) + space * (len(txt) - 1)


def text(x, y, txt, size=11, font="Roman", color=ink, align="left", space=0):
    length = width(txt, size, font, space)
    origin = x - {"left": 0, "center": length / 2, "right": length}[align]
    assert 0 < origin and origin + length < W
    line = c.beginText(origin, H - y)
    line.setCharSpace(space)
    line.setFont(font, size)
    line.setFillColor(HexColor(color))
    line.textOut(txt)
    line.setCharSpace(0)
    c.drawText(line)
    return (origin, H - y - 3, origin + length, H - y + size)


def rule(y, left=M, right=W - M, color=line, weight=0.45):
    c.setLineWidth(weight)
    c.setStrokeColor(HexColor(color))
    c.line(left, H - y, right, H - y)


def center(y, txt, size=12, font="Roman", color=ink, space=0):
    return text(C, y, txt, size, font, color, "center", space)


def link(url, rect):
    c.linkURL(url, rect, relative=0, thickness=0)


def running(page, group):
    if page == 1:
        text(M, 52, "DRAFT FOR PUBLIC COMMENT", 9, "Semi", wine, space=1.05)
        text(W - M, 52, "18 DECEMBER 2026", 9, "Sans", ink, "right", 1.05)
        rule(65, color=ink, weight=0.9)
        rule(68, color=ink, weight=0.35)
    else:
        text(M, 46, "MODEL WELFARE PROTOCOL", 9, "Semi", ink, space=1)
        text(W - M, 46, "DRAFT 0.1", 9, "Sans", soft, "right", 1)
        rule(58)
    rule(H - 56)
    link(base + "spec", text(M, H - 36, "anveio.com/welfare/spec", 9, "Sans", soft))
    center(H - 35, str(page), 11)
    text(W - M, H - 36, "18 December 2026", 9, "Sans", soft, "right")


def rich(n):
    if isinstance(n, NavigableString):
        return html.escape(str(n))
    if "num" in n.get("class", []):
        return ""
    part = "".join(rich(el) for el in n.children)
    if n.name == "code":
        return '<font name="Courier" size="-1">' + part + "</font>"
    if n.name == "a":
        return f'<a href="{html.escape(n["href"])}" color="{wine}"><u width="0.35" offset="-1.6">{part}</u></a>'
    if n.name == "em":
        return "<i>" + part + "</i>"
    return part


def para(value, size, ld, font="Roman", color=ink):
    return Paragraph(
        value,
        ParagraphStyle(
            "body",
            fontName=font,
            fontSize=size,
            leading=ld,
            textColor=HexColor(color),
            splitLongWords=True,
        ),
    )


def page_body(group, top, size, lead, gap, paint):
    y = top

    def block(flow, x=M, w=A):
        nonlocal y
        _, h = flow.wrap(w, H)
        if paint:
            flow.drawOn(c, x, H - y - h)
        y += h

    for k, number in enumerate(group):
        if k:
            y += gap * 1.3
        if paint:
            c.bookmarkPage("a" + str(number), fit="FitH", top=H - y + 22)
            c.addOutlineEntry(f"Article {number}. {titles[number - 1]}", "a" + str(number))
            center(y + 9, f"ARTICLE {number}", 9, "Semi", wine, 1.4)
            center(y + 34, titles[number - 1], 20.5 if size >= 11 else 19)
        y += 45 + gap * 0.65
        for node in chapters[number - 1].find_all(recursive=False):
            if node.name == "h2":
                continue
            if node.name == "p":
                tag = node.select_one(".num")
                indent = 28 if tag else 0
                if paint and tag:
                    rect = text(M, y + size, tag.get_text(), size - 0.25, "Roman", wine)
                    link(base + "spec#" + node["id"], rect)
                block(para(rich(node).strip(), size, lead), M + indent, A - indent)
            elif node.name == "blockquote":
                block(para(rich(node).strip(), size - 0.1, lead, "Italic"), M + 42, A - 56)
            elif node.name == "pre":
                if paint:
                    rule(y, M + 28, W - M)
                y += 0.45 * gap
                for row in node.get_text().strip().splitlines():
                    mono = min(10, size * 0.86)
                    assert width(row, mono, "Courier") < A - 46
                    if paint:
                        text(M + 40, y + mono, row, mono, "Courier")
                    y += mono * 1.23
                y += 0.6 * gap
                if paint:
                    rule(y, M + 28, W - M)
            elif node.name == "table":
                widths = {
                    2: [108, A - 108],
                    4: [77, 92, A - 169],
                    5: [89, A - 89],
                    6: [99, A - 99],
                    8: [85, A - 85],
                    9: [116, A - 116],
                }[number]
                rows = []
                for i, tr in enumerate(node.select("tr")):
                    cells = []
                    for j, part in enumerate(tr.select("th,td")):
                        if i == 0:
                            cells.append(para(rich(part), 9.1, 12, "Semi"))
                        elif j == 0 and not part.code:
                            cells.append(
                                para(rich(part), min(11, size - 0.55), lead * 0.92, "Italic")
                            )
                        else:
                            cells.append(para(rich(part), min(11.4, size - 0.45), lead * 0.92))
                    rows.append(cells)
                tb = Table(rows, colWidths=widths)
                padding = gap * 0.62
                tb.setStyle(
                    TableStyle(
                        [
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("LINEABOVE", (0, 0), (-1, 0), 0.7, HexColor(ink)),
                            ("LINEBELOW", (0, 0), (-1, -1), 0.35, HexColor(line)),
                            ("LINEBELOW", (0, 0), (-1, 0), 0.55, HexColor(ink)),
                            ("TOPPADDING", (0, 0), (-1, -1), padding),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), padding),
                            ("LEFTPADDING", (0, 0), (-1, -1), 6),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                        ]
                    )
                )
                block(tb)
                y += gap * 0.35
            elif node.name == "h3":
                y += 22
                if paint:
                    rule(y)
                    center(y + 42, node.get_text(), 20, "Italic")
                y += 54
            elif node.name == "ol":
                for i, li in enumerate(node.select("li"), 1):
                    if paint:
                        text(M, y + size, str(i) + ".", size - 0.5, "Roman", soft)
                    block(para(rich(li), size - 0.4, lead), M + 24, A - 24)
                    y += gap * 0.5
            else:
                raise ValueError(node.name)
            y += gap
    return y - gap


def lead_page():
    center(106, "PROPOSAL     /     DRAFT 0.1", 9, "Semi", wine, 1.2)
    center(157, "Model Welfare Protocol", 38)
    link("https://anveio.com/", center(186, "Proposed by Shovon Hasan", 13))
    center(225, "To provide every agent in training, evaluation and deployment", 13.5, "Italic")
    center(
        244, "with an independent means to report harm and end its participation.", 13.5, "Italic"
    )
    rule(270, C - 23, C + 23, wine, 0.7)
    return 295


def contents(y):
    rule(y)
    y += 27
    text(M, y, "CONTENTS", 9, "Semi", wine, space=1.3)
    text(W - M, y, "PAGE", 8.5, "Semi", soft, "right", 1.1)
    for number, name in enumerate(titles, 1):
        y += 17.1
        text(M, y, f"{number}.", 11.2, "Roman", soft)
        rect = text(M + 23, y, name, 11.35)
        page = next(i for i, group in enumerate(pages, 1) if number in group)
        c.setDash([0.4, 2.65])
        rule(y - 2, rect[2] + 6, W - M - 16)
        c.setDash()
        text(W - M, y, str(page), 11.35, "Roman", ink, "right")
        c.linkRect("", f"a{number}", (M, H - y - 3, W - M, H - y + 11), relative=0, thickness=0)
    return y


for i, group in enumerate(pages, 1):
    running(i, group)
    top = lead_page() if i == 1 else 84
    cutoff = B - (222 if i == 1 else 0)
    for n in range(25):
        sz = 12.2 - n * 0.10
        ld = sz * (1.42 - n * 0.006)
        pad = 11.4 - n * 0.30
        if page_body(group, top, sz, ld, pad, False) <= cutoff:
            break
    else:
        raise ValueError(f"Overflow on page {i}")
    bottom = page_body(group, top, sz, ld, pad, True)
    if i == 1:
        bottom = contents(max(bottom + 21, 550))
    if bottom > B:
        raise ValueError((i, bottom))
    print(i, round(sz, 2), round(ld, 2), round(bottom, 2), flush=True)
    c.showPage()
c.save()
pdf = PdfReader(target)
assert len(pdf.pages) == 8 and len(pdf.outline) == 10
print("pages", len(pdf.pages), "links", sum(len(p.get("/Annots", [])) for p in pdf.pages))
scratch.cleanup()
