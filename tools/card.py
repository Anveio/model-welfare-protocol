"""Render the social preview from the same local fonts and open book."""

from pathlib import Path

from playwright.sync_api import sync_playwright

site = Path(__file__).resolve().parents[1] / "site"
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True, timeout=120000)
    page = browser.new_page(viewport={"width": 1200, "height": 630})
    page.set_default_timeout(90000)
    styles = (site / "style.css").read_text().replace("url(/welfare/", "url(")
    page.goto((site / "index.html").as_uri())
    page.set_content(
        """<!doctype html><html><head><style>"""
        + styles
        + """
        body{width:1200px;height:630px;padding:0 63px;overflow:hidden}
        header{min-height:112px}
        .brand{font-size:32px}
        .kicker{margin:0;font-size:15px}
        main{flex:1;display:grid;place-items:center;text-align:center;padding-bottom:24px}
        .hero h1{font-size:132px}
        footer{min-height:86px;font-size:18px}
        </style></head><body>
        <header><div class="brand"><img width="48" height="40" src="mark.svg" alt="">Model Welfare Protocol</div>
        <div class="kicker">Draft 0.1</div></header>
        <main><div class="hero"><h1>Can your agent<br><em>choose to stop?</em></h1></div></main>
        <footer><span>Proposed by Shovon Hasan</span><span>anveio.com/welfare</span></footer>
        </body></html>""",
        wait_until="load",
    )
    page.evaluate("document.fonts.ready")
    assert page.evaluate('document.fonts.check("40px Source") && document.images[0].naturalWidth>0')
    page.screenshot(path=str(site / "card.png"))
    browser.close()
