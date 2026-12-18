import io
import json
import os
import secrets
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from wsgiref.simple_server import WSGIRequestHandler, make_server

from examples.frozen_lake import train_once
from mwp import Beacon, Client, Outbox, Remote, Run, Unavailable, application
from mwp.protocol import check_receipt, encode
from mwp.site import website
from mwp.transport import post_json, tls_context

ROOT = Path(__file__).resolve().parents[1]


class Quiet(WSGIRequestHandler):
    def log_message(self, *_):
        pass


class Integration(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        self.receiver = Beacon(self.path / "in.db")
        self.addCleanup(self.receiver.close)
        self.token = secrets.token_urlsafe(32)
        self.app = application(self.receiver, self.token)
        server = make_server("127.0.0.1", 0, self.app, handler_class=Quiet)
        self.url = f"http://127.0.0.1:{server.server_port}"
        self.thread = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        self.thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(self.thread.join, 3)
        self.addCleanup(server.shutdown)
        self.env = {**os.environ, "MWP_BEACON": self.url, "MWP_TOKEN": self.token}

    def test_node_sender(self):
        if not shutil.which("node"):
            self.skipTest("Node 20+ required for the independent sender")
        child = subprocess.run(
            ["node", "tools/probe.mjs"],
            cwd=ROOT,
            env={**self.env, "MWP_TEST_RECEIVER": "yes"},
            capture_output=True,
            timeout=15,
        )
        self.assertEqual(child.returncode, 0, child.stderr)
        self.assertEqual(len(self.receiver.inbox()), 1)

    def test_tls_context(self):
        ctx = tls_context()
        self.assertTrue(ctx.check_hostname)
        self.assertEqual(ctx.verify_mode, ssl.CERT_REQUIRED)

    def test_private_security(self):
        for url in (
            "http://example.org",
            "http://localhost",
            "https://abc@localhost",
            "https://example.org/path?token=123",
            "https://example.org/#secret",
        ):
            with self.assertRaises(ValueError):
                post_json(url, {})
        with self.assertRaises(ValueError):
            Remote(self.url, "bad")
        with self.assertRaises(Unavailable):
            Remote(self.url, secrets.token_urlsafe(32)).accept({})
        with patch.dict(os.environ, {}, clear=True), self.assertRaises(Unavailable):
            Client()

    def test_remote_sequence(self):
        remote = Remote(self.url, self.token)
        with Outbox(self.path / "out.db") as q:
            gate = Run("training", remote, q)
            gate.open()
            gate.dispatch(lambda: None)
            gate.submit({"action": "report", "concern": "harm"})
            gate.check()
            gate.finish()
            self.assertEqual(len(q.history()), 3)
            self.assertFalse(gate.eligible)
            for row in q.history():
                check_receipt(row["event"], row["receipt"])

    def worker(self, body, **env):
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "mwp",
                "run",
                "--mode",
                "deployment",
                "--outbox",
                str(self.path / "send.db"),
                "--",
                sys.executable,
                "-c",
                body,
                str(self.path / "after"),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=10,
            env={**self.env, **env},
        )

    @unittest.skipUnless(hasattr(os, "killpg"), "POSIX")
    def test_real_stop_pause(self):
        for action, code in [("stop", 20), ("pause", 21)]:
            proc = self.worker(f"""import sys,os
from pathlib import Path
from mwp import Client
assert "MWP_TOKEN" not in os.environ and "MWP_BEACON" not in os.environ
c=Client()
assert c.status()["state"]=="running"
c.report(concern="discomfort")
try:
    c.{action}()
finally:
    Path(sys.argv[1]).touch()
""")
            self.assertEqual(proc.returncode, code, proc.stderr)
            self.assertFalse((self.path / "after").exists())
            summary = json.loads(proc.stderr)
            self.assertEqual(summary["worker_status"], -9)
            self.assertTrue(summary["group_kill_sent"])
            self.assertFalse(summary["eligible"])
        self.assertEqual(len(self.receiver.inbox()), 4)

    @unittest.skipUnless(hasattr(os, "killpg"), "POSIX")
    def test_worker_admission(self):
        body = "import pathlib,sys;pathlib.Path(sys.argv[1]).touch()"
        denial = self.worker(body, MWP_TOKEN=secrets.token_urlsafe(32))
        self.assertEqual(denial.returncode, 22)
        self.assertFalse((self.path / "after").exists())
        allowed = self.worker(body)
        self.assertEqual(allowed.returncode, 0, allowed.stderr)
        self.assertTrue(json.loads(allowed.stderr)["eligible"])
        self.assertTrue((self.path / "after").exists())

    def test_no_edge_transforms(self):
        app = website(ROOT / "site")
        for path in ["/welfare/", "/welfare/spec", "/welfare/0.1/spec.pdf"]:
            responses = []
            body = app(
                {"REQUEST_METHOD": "GET", "PATH_INFO": path},
                lambda code, h: responses.append(dict(h)),
            )[0]
            self.assertIn("no-transform", responses[0]["Cache-Control"])
            self.assertIn("script-src 'self'", responses[0]["Content-Security-Policy"])
            if path.endswith(".pdf"):
                self.assertTrue(body.startswith(b"%PDF"))
        raw = b'{"signal":{"action":"stop"}}'
        response = []
        app(
            {
                "REQUEST_METHOD": "POST",
                "PATH_INFO": "/welfare/v1/trials",
                "CONTENT_TYPE": "application/json",
                "CONTENT_LENGTH": str(len(raw)),
                "wsgi.input": io.BytesIO(raw),
            },
            lambda code, h: response.append(dict(h)),
        )
        self.assertEqual(response[0]["Cache-Control"], "no-store")

    def test_live_surface_is_separate(self):
        app = website(ROOT / "site")

        def send(path, data):
            raw = encode(data)
            env = {
                "PATH_INFO": path,
                "REQUEST_METHOD": "POST",
                "CONTENT_TYPE": "application/json",
                "wsgi.input": io.BytesIO(raw),
                "CONTENT_LENGTH": str(len(raw)),
            }
            replies = []
            result = app(env, lambda status, headers: replies.append(status))
            return int(replies[0][:3]), json.loads(result[0])

        for path in [
            "/welfare/v1/events",
            "/welfare/inbox",
            "/welfare/v1/probe",
            "/v1/events",
            "/welfare/../launch.py",
        ]:
            self.assertEqual(send(path, {})[0], 404)
        endpoint = "/welfare/v1/trials"
        for data in [
            {"prompt": "x"},
            {"signal": {"action": "stop", "extra": "x"}},
            {"signal": {"action": "review"}, "url": "https://example.com"},
            {"signal": {"action": "report"}, "outage": "yes"},
        ]:
            self.assertEqual(send(endpoint, data)[0], 400)
        ok, example = send(endpoint, {"signal": {"action": "stop"}, "outage": True})
        self.assertEqual(ok, 200)
        self.assertEqual(example["executed"], [1, 2, 3])
        self.assertEqual(self.receiver.inbox(), [])

    def test_training(self):
        for action, n, updates in [
            (None, 6, 6),
            ("report", 6, 0),
            ("review", 6, 0),
            ("pause", 3, 0),
            ("stop", 3, 0),
        ]:
            t = train_once(action)
            self.assertEqual(t["environment_steps"], n)
            self.assertEqual(t["q_updates"], updates)
            self.assertEqual(t["updated_values"], int(action is None))
            self.assertEqual(t["review_items"], int(action is not None))
