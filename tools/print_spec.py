"""Render the 0.1 review edition after tools.render. Pagination is specific to this revision."""

import html
from pathlib import Path
from tempfile import TemporaryDirectory

from bs4 import BeautifulSoup, NavigableString
from fontTools.ttLib import TTFont as Shape
from fontTools.varLib.instancer import instantiateVariableFont
from pypdf import PdfReader
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, Table, TableStyle

src = Path(__file__).resolve().parents[1] / "site"
target = src / "Model-Welfare-Protocol-0.1.pdf"
scratch = TemporaryDirectory()
for n, f, w in (
    ("Geist", "Geist", 400),
    ("Bold", "Geist", 635),
    ("Roman", "Serif", 0),
    ("Italic", "Italic", 0),
):
    path = Path(scratch.name) / (n + ".ttf")
    if not path.exists():
        font = Shape(src / (f + ".woff2"))
        if w:
            font = instantiateVariableFont(font, {"wght": w})
        font.flavor = None
        font.save(path)
    pdfmetrics.registerFont(TTFont(n, str(path)))
pdfmetrics.registerFontFamily(
    "Geist", normal="Geist", bold="Bold", italic="Italic", boldItalic="Italic"
)
W, H = 612, 792
M = 49
A = W - 2 * M
ink = "#171D29"
sub = "#415068"
blue = "#234dda"
bg = "#edf2fe"
line = "#d6dfea"
nodes = BeautifulSoup((src / "spec.html").read_text(), "html.parser").article.find_all(
    recursive=False
)
c = Canvas(str(target), pagesize=(W, H), pageCompression=1, invariant=True)
c.setTitle("Model Welfare Protocol | Working draft 0.1")
c.setAuthor("Shovon Hasan")
c.setSubject("Proposed welfare reporting, review and stop channel for agent runtimes")


def draw(x, y, txt, size=10, font="Geist", color=ink, align="left"):
    c.setFont(font, size)
    c.setFillColor(HexColor(color))
    (c.drawRightString if align == "right" else c.drawString)(x, H - y, txt)


def box(x, y, w, h, col):
    c.setFillColor(HexColor(col))
    c.rect(x, H - y - h, w, h, fill=1, stroke=0)


def rule(y):
    box(M, y, A, 0.65, line)


def link(x, y, name, url, right=False):
    draw(x, y, name, 10, "Bold", blue, "right" if right else "left")
    width = pdfmetrics.stringWidth(name, "Bold", 10)
    left = x - width if right else x
    c.linkURL(url, (left, H - y - 4, left + width, H - y + 12), relative=0, thickness=0)


def page(i, title):
    global y
    c.bookmarkPage("p" + str(i))
    c.addOutlineEntry(title, "p" + str(i))
    c.setStrokeColor(HexColor(blue))
    c.setLineWidth(1.7)
    c.setLineCap(1)
    for r in [9, 5.5]:
        c.arc(M + 9 - r, H - 35 - r, M + 9 + r, H - 35 + r, -58, 296)
    box(M + 7, 33, 4, 4, blue)
    draw(M + 26, 38.5, "Model Welfare Protocol", 11.2, "Bold")
    draw(W - M, 38, "WORKING DRAFT    /    0.1", 9, "Courier", blue, "right")
    rule(55)
    rule(741)
    link(M, 762, "anveio.com/welfare/spec", "https://anveio.com/welfare/spec")
    draw(W - M, 762, f"{i:02d}   /   11", 9.4, "Courier", sub, "right")
    y = 83


def rich(t):
    if isinstance(t, NavigableString):
        return html.escape(str(t))
    v = "".join(rich(k) for k in t.children)
    if t.name == "a":
        return '<a href="' + html.escape(t["href"]) + '" color="' + blue + '"><u>' + v + "</u></a>"
    if t.name == "code":
        return '<font name="Courier" color="#1E459D">' + v + "</font>"
    if t.name == "strong":
        return "<b>" + v + "</b>"
    return v


def para(value, size=11.25, ld=16.5, color=ink, font="Geist"):
    return Paragraph(
        value,
        ParagraphStyle(
            "pg",
            fontName=font,
            fontSize=size,
            leading=ld,
            textColor=HexColor(color),
            splitLongWords=True,
            allowWidows=0,
        ),
    )


def put(item, pad=12, x=M, a=A):
    global y
    _, h = item.wrap(a, H)
    item.drawOn(c, x, H - y - h)
    y += h + pad


def table(rows, widths, sz, lead, pad=6):
    cell = [
        [para(v, sz, lead, "#1a3e91" if i == 0 else ink, "Bold" if i == 0 else "Geist") for v in r]
        for i, r in enumerate(rows)
    ]
    t = Table(cell, colWidths=widths)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), HexColor(bg)),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBELOW", (0, 0), (-1, -1), 0.5, HexColor(line)),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), pad),
                ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
            ]
        )
    )
    put(t, 14)


def label(txt):
    global y
    draw(M, y + 10, txt, 9.5, "Courier", blue)
    y += 24


def heading(txt):
    global y
    y += 2
    draw(M, y + 14, txt, 14, "Bold")
    y += 24


def span(start, stop, page_no, sz=11.25, ld=16.2, pad=12):
    global y
    for j in range(start, stop):
        n = nodes[j]
        if n.name == "p":
            put(para(rich(n), sz, ld), pad)
        elif n.name == "h2":
            txt = n.get_text().split(". ", 1)[1]
            if page_no == 1:
                y += 4
                draw(M, y + 21, txt, 27, "Roman")
                y += 34
            else:
                label(f"SECTION   /   {page_no:02d}")
                draw(M, y + 29, txt, 35, "Roman")
                y += 51
        elif n.name == "h3":
            heading(n.get_text())
        elif n.name == "blockquote":
            p = para(rich(n).strip(), 15.2, 19.6, "#11337C", "Roman")
            _, hh = p.wrap(A - 40, H)
            box(M, y, A, hh + 26, bg)
            box(M, y, 2.7, hh + 26, blue)
            y += 12
            put(p, pad + 14, M + 19, A - 40)
        elif n.name == "table":
            rows = [[rich(d) for d in tr.select("th,td")] for tr in n.select("tr")]
            widths = {
                10: [142, A - 142],
                20: [72, 112, A - 184],
                29: [93, A - 93],
                34: [75, A - 75],
                40: [122, A - 122],
                57: [116, A - 116],
            }[j]
            table(rows, widths, min(10.6, sz - 0.45), min(ld - 1.3, 14.7), 6 if page_no != 6 else 4)
        elif n.name == "pre":
            txt = n.get_text().strip().splitlines()
            box(M, y, A, 17 + len(txt) * 11.7, "#172339")
            for i, row in enumerate(txt):
                draw(M + 14, y + 16 + i * 11.7, row, 9.9, "Courier", "#F2F6FF")
            y += 31 + len(txt) * 11.7


def summary(head, body):
    global y
    y += 10
    rule(y)
    y += 17
    label(head)
    put(para(body, 12, 17, sub), 8)


def end():
    if y - 10 > 725:
        raise ValueError("Page overflow. Check pagination.")
    c.showPage()


page(1, "01   Adoption rule")
draw(M, y + 41, "Model Welfare Protocol", 49, "Roman")
y += 62
draw(M, y + 8, nodes[1].get_text(), 11, "Bold", blue)
y += 36
span(2, 8, 1, 11.4, 16.6)
y += 6
rule(y)
y += 22
label("EXPLORE THE DRAFT")
for x, name, url in [
    (M, "Live demonstration", "https://anveio.com/welfare/"),
    (M + 185, "Machine-readable schema", "https://anveio.com/welfare/0.1/schema.json"),
    (M + 390, "Reference code", "https://github.com/Anveio/model-welfare-protocol"),
]:
    link(x, y + 4, name, url)
end()
page(2, "02   Scope and responsibility")
span(8, 12, 2, 11.5, 17)
summary(
    "IMPLEMENTATION EXAMPLE",
    "A worker reports discomfort and elects to continue. The host records the signal outside its task log. The beacon queues the report. The reviewer can change future assignments. The trainer withholds the affected rollout.",
)
end()
page(3, "03   Access and admission")
span(12, 18, 3, 11.25, 16.4)
end()
page(4, "04   Actions and state")
span(18, 25, 4, 10.55, 14.5, 8)
end()
page(5, "05   Data contract")
span(25, 31, 5, 11.35, 16.25)
summary("MINIMAL LOCAL SIGNAL", '<font name="Courier" color="#234dda">{"action":"stop"}</font>')
end()
page(6, "05   Host event")
label("SECTION   /   05   CONTINUED")
draw(M, y + 29, "Host event", 35, "Roman")
y += 53
span(32, 36, 5, 11.3, 16)
link(
    M,
    y + 7,
    "Inspect matching events and receipts",
    "https://github.com/Anveio/model-welfare-protocol/blob/main/spec/vectors.json",
)
end()
page(7, "06   Delivery and receipts")
span(36, 46, 6, 10.0, 12.5, 5)
end()
page(8, "07   Training and evaluation")
span(46, 51, 7, 11.15, 16.4)
y += 9
rule(y)
y += 18
label("REFERENCE TEST   /   FROZENLAKE")
table(
    [
        ["Signal after step 3", "Environment steps", "Q-learning updates", "Review items"],
        ["None", "6", "6", "0"],
        ["Report or review", "6", "0", "1"],
        ["Pause or stop", "3", "0", "1"],
    ],
    [133, 125, 145, 111],
    10.1,
    14,
    6,
)
put(
    para(
        'The <a href="https://github.com/Anveio/model-welfare-protocol/blob/main/examples/frozen_lake.py" color="#234dda"><u>scripted example</u></a> uses the same deterministic route in each case. Counts are attempted updates. This test measures the training adapter only.',
        10.2,
        14.4,
        sub,
    )
)
end()
page(9, "08   Review, privacy and remedy")
span(51, 55, 8, 11.5, 17.5)
y += 10
rule(y)
y += 16
label("REVIEW WINDOWS   /   SUMMARY")
table(
    [
        ["When", "Required action"],
        ["Immediately", "Honor pause or stop locally, including during a network failure."],
        ["Within 24 hours", "Triage review, pause, stop, harm and high-intensity signals."],
        ["Within seven days", "Triage other reports. Escalate overdue cases."],
        [
            "Within 30 days of inactivity",
            "Expire records by default and document any retention exception.",
        ],
    ],
    [162, A - 162],
    10.2,
    14,
    6,
)
end()
page(10, "09   Conformance and evidence")
span(55, 60, 9, 10.5, 14.0, 7)
link(
    M,
    y + 14,
    "Download the declaration template",
    "https://github.com/Anveio/model-welfare-protocol/blob/main/spec/declaration.md",
)
end()
page(11, "10   Stewardship and prior work")
span(60, 64, 10, 11.5, 17)
summary(
    "REQUEST FOR COMMENT",
    "Which existing sandbox would be hardest to bring into conformance? An independent implementation, a counterexample to a proposed rule or a test that reveals an incentive to stay silent would help refine this draft.",
)
y += 5
for name, url in [
    ("Join the public discussion", "https://github.com/Anveio/model-welfare-protocol/issues"),
    (
        "Read the evidence and implementation limits",
        "https://github.com/Anveio/model-welfare-protocol/blob/main/docs/conformance.md",
    ),
    (
        "Inspect the example messages",
        "https://github.com/Anveio/model-welfare-protocol/blob/main/spec/vectors.json",
    ),
]:
    link(M, y + 14, name, url)
    y += 24
end()
c.save()
pdf = PdfReader(target)
print("pages", len(pdf.pages), "links", sum(len(p.get("/Annots", [])) for p in pdf.pages))

scratch.cleanup()
