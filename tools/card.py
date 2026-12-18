"""Render a 1200 x 630 social card from the landing page typography."""

from pathlib import Path

from playwright.sync_api import sync_playwright

site = Path(__file__).resolve().parents[1] / "site"
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1200, "height": 630})
    page.goto((site / "index.html").as_uri())
    page.set_content(
        """<!doctype html><html><head><link rel="stylesheet" href="style.css">
    <style>
    body{width:1200px;height:630px;padding:0 70px;overflow:hidden}
    header{height:117px}.brand{font-size:30px}.brand img{width:49px;height:49px}
    h1{font-size:113px;margin:66px 0 0}.eyebrow{font-size:19px}
    .track{position:absolute;right:70px;bottom:80px;display:flex;gap:13px;align-items:center}
    i{width:24px;height:24px;display:block;border-radius:50%;border:2px solid #aab8d7}
    i:nth-child(-n+3){background:#234dda;border-color:#234dda}
    strong{width:4px;background:#234dda;height:44px;margin:0 3px}
    </style></head><body><header><div class="brand"><img src="mark.svg" alt="">Model Welfare Protocol</div>
    <div class="eyebrow">Open standard &nbsp; / &nbsp; Draft 0.1</div></header>
    <h1>What happens<br>when an agent<br><em>asks to stop?</em></h1>
    <div class="track"><i></i><i></i><i></i><strong></strong><i></i><i></i><i></i><i></i><i></i></div>
    </body></html>""",
        wait_until="networkidle",
    )
    page.evaluate("document.fonts.ready")
    page.screenshot(path=str(site / "card.png"))
    browser.close()
