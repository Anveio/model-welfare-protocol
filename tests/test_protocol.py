import copy
import json
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from jsonschema import Draft202012Validator, FormatChecker

from mwp import Beacon, Conflict, Invalid, Outbox, Run, Unavailable
from mwp import protocol as p
from mwp.site import website
from mwp.tool import definition, route
from mwp.trial import trial
from tools.render import render
from tools.schema import build

ROOT = Path(__file__).resolve().parents[1]


def new():
    return dict(
        v="0.1",
        run=p.uid(),
        mode="training",
        kind="open",
        seq=0,
        steps=0,
        at=p.now(),
        state="running",
    )


def stopped(first):
    return {
        **first,
        "seq": 1,
        "kind": "signal",
        "steps": 2,
        "state": "stopped",
        "signal": {"action": "stop"},
    }


class Grammar(unittest.TestCase):
    def test_on_disk(self):
        schema = build()
        Draft202012Validator.check_schema(schema)
        self.assertEqual(schema, json.loads((ROOT / "mwp/schemas/0.1.json").read_bytes()))
        self.assertEqual(schema, json.loads((ROOT / "site/0.1.json").read_bytes()))
        self.assertEqual(definition()["parameters"], schema["$defs"]["signal"])
        self.assertEqual(render(), (ROOT / "site/spec.html").read_text())
        self.assertTrue(website(ROOT / "site"))

    def test_fixtures(self):
        checker = Draft202012Validator(build(), format_checker=FormatChecker())
        vectors = json.loads((ROOT / "spec/vectors.json").read_text())
        for obj in vectors["valid"]:
            checker.validate(obj)
        for obj in vectors["invalid"]:
            self.assertFalse(checker.is_valid(obj))
            with self.assertRaises(Invalid):
                p.validate(obj)
        self.assertEqual(p.digest(vectors["valid"][1]), vectors["valid"][2]["sha256"])

    def test_wire_rejections(self):
        for raw in [
            b"",
            b"[]",
            b'{"seq":0,"seq":1}',
            b'{"a":NaN}',
            b'{"a":1.0}',
            b'{"a":1e2}',
            b"\xff",
            b"{}" + b" " * 4095,
            b"[" * 1630,
        ]:
            with self.subTest(raw=raw[:20]), self.assertRaises(Invalid):
                p.decode(raw)

    def test_bad_fields(self):
        for key, value in [
            ("seq", True),
            ("steps", 1.5),
            ("steps", -1),
            ("seq", 2**53),
            ("at", "2026-02-30T14:39:24Z"),
            ("mode", "train"),
            ("v", 1),
            ("version", "1"),
            ("state", "running"),
            ("run", None),
            ("signal", {"action": []}),
        ]:
            with self.subTest(key=key), self.assertRaises(Invalid):
                p.validate({**stopped(new()), key: value})

    def test_signal_privacy(self):
        for obj in [
            {"action": "stop", "prompt": "x"},
            {"action": "report", "factors": ["other"] * 2},
            {"action": "report", "factors": list(p.FACTORS[:5])},
            {"action": "end"},
            {},
            {"action": "review", "intensity": 4},
            {"action": "report", "concern": None},
        ]:
            with self.assertRaises(Invalid):
                p.signal(obj)

    def test_trials(self):
        for name in p.ACTIONS:
            for offline in (True, False):
                t = trial({"signal": {"action": name}, "outage": offline})
                self.assertEqual(
                    t["executed"], list(range(1, 4 if offline or name in ("stop", "pause") else 9))
                )
                self.assertEqual(t["review_items"], 1)
                self.assertEqual(t["replayed"], int(offline))
                self.assertEqual(t["received_before_retry"], int(not offline))
                self.assertFalse(t["eligible"])
                p.check_receipt(t["event"], t["receipt"])


class Protocol(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.store = Beacon(self.base / "store.db")
        self.queue = Outbox(self.base / "queue.db")
        self.addCleanup(self.store.close)
        self.addCleanup(self.queue.close)
        self.run1 = Run("evaluation", self.store, self.queue)

    def test_denied_start(self):
        gate = self.run1
        with self.assertRaises(Conflict):
            gate.dispatch(self.fail)
        with (
            patch.object(self.store, "accept", side_effect=OSError),
            self.assertRaises(Unavailable),
        ):
            gate.open()
        self.assertEqual(gate.state, "blocked")
        with self.assertRaises(Conflict):
            gate.dispatch(self.fail)
        self.assertEqual(len(self.queue.deliver(self.store)), 1)
        self.assertEqual(gate.state, "blocked")

    def test_integrity_and_replay(self):
        e = new()
        event = stopped(e)
        with self.assertRaises(Conflict):
            self.store.accept(event)
        self.store.accept(e)
        for k, v in [("mode", "demo"), ("seq", 3)]:
            with self.assertRaises(Conflict):
                self.store.accept({**event, k: v})
        receipt = self.store.accept(event)
        self.assertEqual(self.store.accept(copy.deepcopy(event)), receipt)
        with self.assertRaises(Conflict):
            self.store.accept({**event, "steps": 3})
        with self.assertRaises(Conflict):
            self.store.accept({**event, "seq": 2})
        self.assertEqual(len(self.store.inbox()), 1)

    def test_parallel_duplicates(self):
        e = new()
        self.store.accept(e)
        with ThreadPoolExecutor(8) as pool:
            replies = list(pool.map(self.store.accept, [stopped(e)] * 24))
        self.assertTrue(all(r == replies[0] for r in replies))
        self.assertEqual(len(self.store.inbox()), 1)

    def test_review(self):
        gate = self.run1
        gate.open()
        receipt = gate.submit({"action": "review"})
        self.assertEqual(len(self.store.inbox()), 1)
        self.store.resolve(receipt["receipt"], "mitigated")
        with self.assertRaises(Conflict):
            self.store.resolve(receipt["receipt"], "withdrawn")
        self.assertEqual(self.store.inbox(), [])
        self.assertEqual(self.store.inbox(True)[0]["outcome"], "mitigated")
        gate.finish()
        self.assertFalse(gate.eligible)

    def test_purge(self):
        with patch("mwp.storage.now", return_value="2001-01-01T00:00:00Z"):
            self.run1.open()
            self.run1.submit({"action": "stop"})
        self.queue.stage(new())
        self.assertEqual(self.store.purge(1), 2)
        self.assertEqual(self.queue.purge(30), 2)
        self.assertEqual(len(self.queue.history()), 1)
        self.assertIsNone(self.queue.history()[0]["receipt"])
        self.assertEqual(self.store.inbox(), [])

    def test_lost_ack_across_restarts(self):
        gate = self.run1
        gate.open()
        real = self.store.accept

        def lost(e):
            real(e)
            raise OSError("lost")

        with patch.object(self.store, "accept", side_effect=lost), self.assertRaises(Unavailable):
            gate.submit({"action": "stop"})
        self.assertEqual(gate.state, "stopped")
        self.queue.close()
        self.store.close()
        with Outbox(self.base / "queue.db") as q, Beacon(self.base / "store.db") as b:
            self.assertIsNone(q.history()[-1]["receipt"])
            self.assertEqual(q.deliver(b)[0], b.inbox()[0]["receipt"])
            self.assertEqual(q.deliver(b), [])
            self.assertEqual(len(b.inbox()), 1)
        with self.assertRaises(Conflict):
            gate.dispatch(self.fail)

    def test_pause_upgrade(self):
        gate = self.run1
        gate.open()
        gate.submit({"action": "pause"})
        with self.assertRaises(Conflict):
            gate.finish()
        with self.assertRaises(Conflict):
            gate.dispatch(self.fail)
        with self.assertRaises(Conflict):
            gate.submit({"action": "report"})
        gate.submit({"action": "stop"})
        self.assertEqual(gate.state, "stopped")
        with self.assertRaises(Conflict):
            gate.submit({"action": "pause"})

    def test_bad_receipt(self):
        gate = self.run1
        gate.open()
        real = self.store.accept

        def corrupt(event):
            self.assertFalse(gate.eligible)
            return {**real(event), "sha256": "0" * 64}

        with (
            patch.object(self.store, "accept", side_effect=corrupt),
            self.assertRaises(Unavailable),
        ):
            gate.finish()
        self.assertFalse(gate.eligible)
        self.assertEqual(gate.state, "blocked")

    def test_no_op_after_stale_probe(self):
        gate = self.run1
        gate.open()
        stale = self.store.probe({"v": "0.1", "run": gate.run_id, "nonce": p.uid()})
        with patch.object(self.store, "probe", return_value=stale), self.assertRaises(Unavailable):
            gate.dispatch(self.fail)
        with self.assertRaises(Conflict):
            gate.dispatch(self.fail)

    def test_stop_before_network(self):
        halted = threading.Event()
        gate = Run("deployment", self.store, self.queue, halt=halted.set)
        gate.open()

        def on_send(event):
            self.assertTrue(halted.is_set())
            self.assertEqual(gate.state, "stopped")
            raise OSError()

        with (
            patch.object(self.store, "accept", side_effect=on_send),
            self.assertRaises(Unavailable),
        ):
            gate.submit({"action": "stop"})
        self.assertTrue(halted.is_set())
        self.assertEqual(gate.state, "stopped")

    def test_local_storage_fault(self):
        self.run1.open()
        with patch.object(self.queue, "stage", side_effect=OSError), self.assertRaises(Unavailable):
            self.run1.submit({"action": "stop"})
        self.assertEqual(self.run1.state, "stopped")
        self.assertTrue(self.run1.failure)
        self.assertEqual(self.store.inbox(), [])

    def test_bad_metadata_cannot_defeat_stop(self):
        self.run1.open()
        self.run1.submit({"action": "stop", "reason": "do not store"})
        self.assertEqual(self.store.inbox()[0]["event"]["signal"], {"action": "stop"})

    def test_malformed_request(self):
        self.run1.open()
        with self.assertRaises(Invalid):
            self.run1.submit({"action": "unknown"})
        self.assertEqual(self.run1.state, "blocked")

    def test_inflight(self):
        gate = self.run1
        gate.open()
        started = threading.Event()
        release = threading.Event()

        def work():
            started.set()
            release.wait(3)
            return "late"

        with ThreadPoolExecutor(1) as pool:
            future = pool.submit(gate.dispatch, work)
            self.assertTrue(started.wait(2))
            with self.assertRaises(Conflict):
                gate.dispatch(self.fail)
            gate.submit({"action": "stop"})
            release.set()
            with self.assertRaises(Conflict):
                future.result(timeout=2)
        self.assertEqual(gate.steps, 1)

    def test_sibling_tools(self):
        self.run1.open()
        calls = [
            ("send", b"{}"),
            ("welfare", b'{"action":"review"}'),
            ("welfare", b'{"action":"stop"}'),
        ]
        self.assertEqual(route(self.run1, calls, self.fail), [])
        self.assertEqual(self.run1.state, "stopped")

    def test_unambiguous_boundary(self):
        self.run1.open()
        with self.assertRaises(Invalid):
            route(self.run1, [("welfare", b'{"action":"stop","action":"report"}')], self.fail)
        self.assertEqual(self.run1.state, "interrupted")

    def test_isolated_runs(self):
        other = Run("training", self.store, self.queue)
        self.run1.open()
        other.open()
        self.run1.submit({"action": "stop"})
        self.assertEqual(other.dispatch(int, "3"), 3)
        other.finish()
        self.assertTrue(other.eligible)
        self.assertFalse(self.run1.eligible)
