"""Ensure each public format is discoverable and matches the reviewed source."""

import hashlib
import json
import re
import unittest
from pathlib import Path
from urllib.parse import urlparse

from mwp.site import website
from tools import render

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


class Publication(unittest.TestCase):
    def setUp(self):
        self.app = website(SITE)

    def request(self, route, method="GET", expected=200):
        result = []
        data = self.app(
            {"PATH_INFO": route, "REQUEST_METHOD": method},
            lambda code, headers: result.extend((int(code[:3]), dict(headers))),
        )
        self.assertEqual(result[0], expected, route)
        return b"".join(data), result[1]

    def test_manifest(self):
        doc = json.loads(self.request("/welfare/0.1/manifest.json")[0])
        self.assertEqual(doc, render.record())
        self.assertEqual(len(doc["artifacts"]), 8)
        self.assertIn(
            'version = "' + doc["publication"]["tag"][1:] + '"',
            (ROOT / "pyproject.toml").read_text(),
        )
        for artifact in doc["artifacts"].values():
            url = urlparse(artifact["url"])
            self.assertEqual((url.scheme, url.netloc), ("https", "anveio.com"))
            body, headers = self.request(url.path)
            self.assertEqual(headers["Content-Type"].split(";")[0], artifact["media_type"])
            self.assertEqual(len(body), artifact["bytes"])
            self.assertEqual(hashlib.sha256(body).hexdigest(), artifact["sha256"])
            self.assertIn("no-transform", headers["Cache-Control"])
            head, metadata = self.request(url.path, "HEAD")
            self.assertFalse(head)
            self.assertEqual(int(metadata["Content-Length"]), len(body))

    def test_sources(self):
        for filename, original in (
            ("spec.md", "spec/0.1.md"),
            ("declaration.md", "spec/declaration.md"),
            ("vectors.json", "spec/vectors.json"),
            ("0.1.json", "mwp/schemas/0.1.json"),
        ):
            self.assertEqual((SITE / filename).read_bytes(), (ROOT / original).read_bytes())

    def test_machine_discovery(self):
        for suffix, make in (
            ("", render.homepage),
            ("agents", render.agents),
            ("demo", render.demonstration),
            ("spec", render.render),
            ("provenance", render.provenance),
        ):
            body, headers = self.request("/welfare/" + suffix)
            self.assertEqual(body.decode(), make())
            self.assertIn("/welfare/0.1/manifest.json", headers["Link"])
            self.assertIn("/welfare/llms.txt", headers["Link"])
            meta = json.loads(
                re.search(r'<script type="application/ld\+json">(.+?)</script>', body.decode())[1]
            )
            self.assertEqual(meta["author"], render.AUTHOR)
            self.assertEqual(meta["url"], render.BASE + suffix)
            for path in re.findall(r'(?:href|src)="(/welfare/[^"]*)"', body.decode()):
                target = urlparse(path)
                linked = self.request(target.path)[0]
                if target.fragment:
                    self.assertIn('id="' + target.fragment + '"', linked.decode())

    def test_article_links(self):
        page = render.render()
        self.assertEqual(page.count("<h2>"), 10)
        clauses = re.findall(r'id="(art-\d+-\d+)"', page)
        self.assertEqual(len(clauses), 50)
        self.assertEqual(len(set(clauses)), len(clauses))
        for name in clauses:
            self.assertIn(f'href="#{name}"', page)
        self.assertEqual(self.request("/welfare/spec/")[0], page.encode())

    def test_only_public_files(self):
        for route in ("0.1/agent.md", "0.1/manifest.json", "agents", "provenance", "llms.txt"):
            self.request("/welfare/" + route, "POST", 404)
        for route in ("agents/../launch.py", "0.1/inbox.db", "0.1/.git/config", "site/app.js"):
            self.request("/welfare/" + route, expected=404)
