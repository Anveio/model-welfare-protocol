"""Build the versioned HTML edition and copy the machine-readable schema."""

import re
from pathlib import Path

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
sections = [
    "adoption",
    "scope",
    "access",
    "actions",
    "data",
    "delivery",
    "training",
    "review",
    "conformance",
    "stewardship",
]


def render():
    source = (ROOT / "spec/0.1.md").read_text()
    content = MarkdownIt("commonmark").enable("table").render(source)
    table = []

    def heading(match):
        idx = int(match[1]) - 1
        key = sections[idx]
        table.append(f'<a href="#{key}">{match[1]}. {match[2]}</a>')
        return f'<h2 id="{key}">{match[1]}. {match[2]}</h2>'

    body = re.sub(r"<h2>(\d+)\. (.*?)</h2>", heading, content)
    assert len(table) == len(sections)
    index = (SITE / "index.html").read_text()
    shell = (
        index.split("<main>")[0]
        .replace("Model Welfare Protocol — Anveio", "Specification 0.1 — Model Welfare Protocol")
        .replace(
            'rel="canonical" href="https://anveio.com/welfare/"',
            'rel="canonical" href="https://anveio.com/welfare/spec"',
        )
        .replace('<script defer src="/welfare/app.js"></script>', "")
        .replace('<a href="/welfare/spec">Specification</a>', '<a href="/welfare/">Live demo</a>')
    )
    return (
        shell + '<main class="doc"><aside aria-label="Contents">'
        '<span class="eyebrow">Draft 0.1</span>'
        + "\n".join(table)
        + '<a href="/welfare/0.1/schema.json">JSON Schema ↗</a><a href="/welfare/0.1/spec.pdf">Download PDF ↓</a></aside>\n'
        + "<article>"
        + body
        + "</article></main>\n<footer>"
        + index.split("<footer>")[1]
    )


if __name__ == "__main__":
    (SITE / "spec.html").write_text(render())
    (SITE / "0.1.json").write_bytes((ROOT / "mwp/schemas/0.1.json").read_bytes())
