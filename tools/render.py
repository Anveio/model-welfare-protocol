"""Publish the web edition and raw files. Run again after building the PDF."""

import hashlib
import json
import re
from html import escape
from pathlib import Path

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
BASE = "https://anveio.com/welfare/"
REPO = "Anveio/model-welfare-protocol"
GIT = f"https://github.com/{REPO}"
TAG = "v0.1.1"
RELEASE = f"{GIT}/releases/tag/{TAG}"
WORKFLOW = f"{REPO}/.github/workflows/publication.yml"
BUNDLE = f"{GIT}/releases/download/{TAG}/publication.sigstore.json"
TITLE = "Model Welfare Protocol"
AUTHOR = {
    "@type": "Person",
    "name": "Shovon Hasan",
    "url": "https://anveio.com/",
    "sameAs": "https://github.com/Anveio",
}
DATE = "2026-12-18"
SECTIONS = (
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
)
FILES = {
    "specification": ("0.1/spec.md", "spec.md", "text/markdown"),
    "print": ("0.1/spec.pdf", "Model-Welfare-Protocol-0.1.pdf", "application/pdf"),
    "schema": ("0.1/schema.json", "0.1.json", "application/schema+json"),
    "vectors": ("0.1/vectors.json", "vectors.json", "application/json"),
    "declaration": ("0.1/declaration.md", "declaration.md", "text/markdown"),
    "instructions": ("0.1/agent.md", "agent.md", "text/markdown"),
    "index": ("llms.txt", "llms.txt", "text/plain"),
    "web": ("spec", "spec.html", "text/html"),
}
MANIFEST = "0.1/manifest.json"


def record():
    files = {}
    for key, (suffix, filename, mime) in FILES.items():
        data = (SITE / filename).read_bytes()
        files[key] = {
            "url": BASE + suffix,
            "filename": filename,
            "media_type": mime,
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
    return {
        "title": TITLE,
        "version": "0.1",
        "status": "draft for public comment",
        "published": DATE,
        "canonical": BASE + "spec",
        "author": AUTHOR,
        "licenses": {"text": "CC-BY-4.0", "schema_and_code": "Apache-2.0"},
        "publication": {
            "account": "Anveio",
            "github_user_id": 8881711,
            "github_repository_id": 1501775936,
            "repository": GIT,
            "tag": TAG,
            "release": RELEASE,
            "profile": "https://api.github.com/users/Anveio",
            "commit": f"https://api.github.com/repos/{REPO}/commits/{TAG}",
            "scope": "The author is credited by the publisher. The attestation binds files to a repository workflow. It does not verify civil identity or personal approval.",
        },
        "verification": {
            "bundle": BUNDLE,
            "signer_workflow": WORKFLOW,
            "source_ref": f"refs/tags/{TAG}",
            "issuer": "https://token.actions.githubusercontent.com",
            "predicate_type": "https://slsa.dev/provenance/v1",
            "subject": BASE + MANIFEST,
            "subject_filename": "manifest.json",
            "method": "Verify the signed manifest against the expected repository, workflow and tag. Then compare each listed file byte for byte by SHA-256.",
        },
        "artifacts": files,
    }


def page(slug, title, description, body, alt="llms.txt", script=False):
    links = []
    for route, caption in (("spec", "Proposal"), ("demo", "Demo"), ("agents", "For agents")):
        selected = ' aria-current="page"' if route == slug else ""
        links.append(f'<a href="/welfare/{route}"{selected}>{caption}</a>')
    canonical = BASE + slug
    full_name = f"{title} | {TITLE}" if title != TITLE else title
    info = {
        "@context": "https://schema.org",
        "@type": "DigitalDocument" if slug == "spec" else "WebPage",
        "name": full_name,
        "url": canonical,
        "description": description,
        "inLanguage": "en",
        "author": AUTHOR,
        "datePublished": DATE,
        "version": "0.1",
        "about": {"@type": "CreativeWork", "name": TITLE, "url": BASE + "spec"},
        "subjectOf": BASE + MANIFEST,
    }
    if slug == "spec":
        info.update(
            {
                "creativeWorkStatus": "Draft for public comment",
                "license": "https://creativecommons.org/licenses/by/4.0/",
                "encoding": [
                    {
                        "@type": "MediaObject",
                        "contentUrl": BASE + f"0.1/spec.{ext}",
                        "encodingFormat": mime,
                    }
                    for ext, mime in (("pdf", "application/pdf"), ("md", "text/markdown"))
                ],
            }
        )
    title = escape(title)
    desc = escape(description)
    alt_type = "text/plain" if alt.endswith(".txt") else "text/markdown"
    sharing_title = title if slug else "Can your agent choose to stop?"
    js = '<script defer src="/welfare/app.js"></script>' if script else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(full_name)}</title>
<meta name="description" content="{desc}">
<meta name="author" content="Shovon Hasan">
<link rel="canonical" href="{canonical}">
<link rel="author" href="https://anveio.com/">
<link rel="alternate" type="{alt_type}" href="{BASE}{alt}">
<link rel="describedby" type="application/json" href="{BASE}{MANIFEST}">
<link rel="alternate" type="application/pdf" title="Draft 0.1" href="{BASE}0.1/spec.pdf">
<meta property="og:title" content="{sharing_title}">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="website">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{BASE}card.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image:alt" content="Model Welfare Protocol. Can your agent choose to stop?">
<link rel="icon" href="/welfare/mark.svg">
<link rel="stylesheet" href="/welfare/style.css">
<link rel="preload" href="/welfare/Serif.woff2" as="font" type="font/woff2" crossorigin>
<script type="application/ld+json">{json.dumps(info, ensure_ascii=False)}</script>
{js}
</head>
<body class="{slug or "home"}">
<a class="skip" href="#main">Skip to content</a>
<header>
<a class="brand" href="/welfare/"><img src="/welfare/mark.svg" width="40" height="34" alt="">{TITLE}</a>
<nav aria-label="Main">{"".join(links)}</nav>
</header>
<main id="main">{body}</main>
<footer>
<span>Proposed by <a rel="author" href="/">Shovon Hasan</a></span>
<div><a href="/welfare/provenance">Publication record</a><a href="{GIT}">GitHub <span aria-hidden="true">↗</span></a></div>
</footer>
</body></html>
"""


def homepage():
    return page(
        "",
        TITLE,
        "A proposed open standard for reporting harm and stopping tasks in training, evaluation and deployment.",
        """<div class="hero">
<p class="kicker"><span>Open standard</span> <b>·</b> Draft 0.1</p>
<h1>Can your agent<br><em>choose to stop?</em></h1>
<p class="lede">Every agent should be able to report&nbsp;harm and end a task without permission.</p>
<div class="actions">
<a class="button" href="/welfare/agents">Ask your agent <span aria-hidden="true">→</span></a>
<a class="read" href="/welfare/spec">Read the proposal</a>
</div>
</div>""",
    )


def render():
    md = MarkdownIt("commonmark").enable("table")
    source = (ROOT / "spec/0.1.md").read_text()
    sections = re.split(r"^## Article [0-9]+\. (.+)$", source, flags=re.M)
    assert len(sections) == 1 + 2 * len(SECTIONS)
    front = md.render(sections[0]).splitlines()
    introduction = f"""<div class="front">
<div class="kicker">Draft 0.1 for public comment</div>
{front[0]}
<p class="byline">Proposed by <a rel="author" href="/">Shovon Hasan</a> <b>·</b> <time datetime="{DATE}">18 December 2026</time></p>
{front[-1]}
</div>"""
    contents, chapters = [], []
    for i, key in enumerate(SECTIONS, 1):
        title = escape(sections[2 * i - 1])
        contents.append(f'<a href="#{key}"><span>{i}</span>{title}</a>')
        section = md.render(sections[2 * i])

        def paragraph(m):
            ident = f"art-{i}-{m[1]}"
            return f'<p class="clause" id="{ident}"><a class="num" href="#{ident}" aria-label="Article {i} paragraph {m[1]}">({m[1]})</a>'

        section = re.sub(r"<p><strong>\((\d+)\)</strong>", paragraph, section)
        chapters.append(
            f'<section id="{key}"><h2><span>Article {i}</span>{title}</h2>\n{section}</section>'
        )
    toc = f'<div class="toc">{"".join(contents)}</div>'
    sidebar = f"""<aside><details><summary>Contents</summary>{toc}</details>
<div class="sources"><a href="/welfare/0.1/spec.pdf">Download PDF ↓</a>
<a href="/welfare/0.1/spec.md">Markdown</a>
<a href="/welfare/agents#files">Technical files</a></div></aside>"""
    return page(
        "spec",
        "Draft 0.1",
        "Proposal by Shovon Hasan for an independent welfare channel in every agent sandbox.",
        f"{sidebar}<article>{introduction}{''.join(chapters)}</article>",
        "0.1/spec.md",
        True,
    )


def agents():
    return page(
        "agents",
        "For agents",
        "Assess an agent sandbox or prepare an implementation. Read the full proposal, data format and test vectors.",
        f"""<div class="narrow">
<p class="kicker">Draft 0.1</p>
<h1>Ask your agent</h1>
<p class="intro">Copy a request into your agent’s workspace.</p>
<div class="handoff">
<fieldset class="choices">
<legend class="hidden">Choose a request</legend>
<label><input type="radio" name="intent" value="assess" checked><span>Check my sandbox</span></label>
<label><input type="radio" name="intent" value="implement"><span>Add support</span></label>
</fieldset>
<p id="assess" class="prompt">Can every agent here report harm and stop without permission, even offline? Check this sandbox against {BASE}0.1/agent.md and cite any gaps. Make no changes.</p>
<p id="implement" class="prompt" hidden>Prepare a local patch for the Model Welfare Protocol using {BASE}0.1/agent.md. Test offline stops and training exclusions. Show the evidence and remaining gaps. Do not deploy or send real reports.</p>
<div class="actions"><button class="button" id="copy" type="button"><svg viewBox="0 0 20 20" width="17" height="17" aria-hidden="true"><path d="M7 7h10v11H7zM4 13H2V2h10v2" fill="none" stroke="currentColor" stroke-width="1.5"/></svg><span aria-live="polite">Copy request</span></button>
<a class="read" href="/welfare/0.1/agent.md">Agent guide</a></div>
</div>
<noscript><p>Copy the request manually.</p></noscript>
<section class="files" id="files">
<h2>Source files</h2>
<dl><dt>Overview</dt><dd><a href="/welfare/llms.txt">llms.txt</a><a href="/welfare/0.1/manifest.json">Manifest</a></dd>
<dt>Proposal</dt><dd><a href="/welfare/spec">Articles</a><a href="/welfare/0.1/spec.md">Markdown</a><a href="/welfare/0.1/spec.pdf">PDF</a></dd>
<dt>Conformance</dt><dd><a href="/welfare/0.1/schema.json">Schema</a><a href="/welfare/0.1/vectors.json">Test vectors</a><a href="/welfare/0.1/declaration.md">Declaration</a></dd>
<dt>Implementation</dt><dd><a href="{RELEASE}">SDK &amp; CLI ↗</a><a href="{GIT}/blob/{TAG}/docs/operations.md">Operator guide ↗</a></dd></dl>
</section></div>""",
        "0.1/agent.md",
        True,
    )


def demonstration():
    return page(
        "demo",
        "Demonstration",
        "Run a synthetic stop, pause, review or report. Test what happens during a network outage.",
        """<div class="narrow"><p class="kicker">Live demonstration</p><h1>Test a stop</h1>
<p class="intro">A scripted agent sends a signal after step three.</p>
<form id="demo">
<fieldset><legend class="hidden">Synthetic trial</legend>
<div class="choices">
<label><input type="radio" name="action" value="report"><span>Report</span></label>
<label><input type="radio" name="action" value="review"><span>Review</span></label>
<label><input type="radio" name="action" value="pause"><span>Pause</span></label>
<label><input type="radio" name="action" value="stop" checked><span>Stop</span></label>
</div>
<div class="plot">
<div class="small"><span id="state">Planned run</span><span id="count">8 steps</span></div>
<ol aria-label="Task steps" id="steps"><li>1</li><li>2</li><li>3</li><li>4</li><li>5</li><li>6</li><li>7</li><li>8</li></ol>
</div>
<label class="connection"><input type="checkbox" id="outage"><span class="switch"></span>Disconnect beacon at step 3</label>
<button type="submit" class="button go"><span id="send">Send stop request</span> <span aria-hidden="true">→</span></button>
</fieldset>
<div id="status" aria-live="polite" role="status">Synthetic data only. Each run is discarded.</div>
<details id="evidence" hidden><summary>Check the receipt</summary><p id="proof"></p><pre id="record"></pre><button type="button" id="download">Download trace ↓</button></details>
<noscript>Enable JavaScript or try the <a href="/welfare/agents#files">offline example</a>.</noscript>
</form></div>""",
        script=True,
    )


def provenance():
    return page(
        "provenance",
        "Publication record",
        "Attribution and verification of the public draft and technical files.",
        f"""<div class="narrow"><p class="kicker">Draft 0.1</p><h1>Publication record</h1>
<p class="intro">18 December 2026</p>
<section class="files"><dl>
<dt>Proposed by</dt><dd><a href="/" rel="author">Shovon Hasan</a><a href="https://github.com/Anveio">@Anveio ↗</a></dd>
<dt>Publication</dt><dd><a href="{RELEASE}">{TAG} ↗</a><a href="{GIT}/tree/{TAG}">Source revision ↗</a></dd>
<dt>Evidence</dt><dd><a download="manifest.json" href="/welfare/0.1/manifest.json">Manifest ↓</a><a href="{BUNDLE}">Signed bundle ↗</a></dd>
</dl></section>
<section class="verify"><h2>Verify the files</h2>
<p>Download the manifest and signed bundle. Verify them with the <a href="https://cli.github.com/manual/gh_attestation_verify">GitHub CLI</a>, then compare each file’s SHA-256 digest with its entry.</p>
<pre>gh attestation verify manifest.json \\
  --bundle publication.sigstore.json \\
  --repo {REPO} \\
  --source-ref refs/tags/{TAG} \\
  --signer-workflow {WORKFLOW}</pre>
<p>The signature covers the files and the publishing workflow. It does not certify personal identity or approval.</p></section>
</div>""",
    )


def build():
    for original, filename in (
        ("spec/0.1.md", "spec.md"),
        ("spec/declaration.md", "declaration.md"),
        ("spec/vectors.json", "vectors.json"),
        ("mwp/schemas/0.1.json", "0.1.json"),
    ):
        (SITE / filename).write_bytes((ROOT / original).read_bytes())
    for name, make in (
        ("index", homepage),
        ("spec", render),
        ("agents", agents),
        ("demo", demonstration),
        ("provenance", provenance),
    ):
        (SITE / f"{name}.html").write_text(make())
    (SITE / "manifest.json").write_text(json.dumps(record(), ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    build()
