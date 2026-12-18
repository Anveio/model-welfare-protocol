import copy
import unittest
from datetime import UTC, datetime, timedelta

from examples.inference import MODEL, exercise
from mwp import Invalid
from mwp.cli import parse
from mwp.evidence import review_queue, verify_trace
from mwp.protocol import ACTIONS
from mwp.trial import trial


class Evidence(unittest.TestCase):
    def test_all_traces(self):
        for action in ACTIONS:
            for offline in [True, False]:
                opts = {"signal": {"action": action}, "outage": offline}
                result = trial(opts)
                verified = verify_trace(result, request=opts)
                self.assertTrue(verified["consistent"])
                self.assertFalse(verified["authorship_verified"])

    def test_corrupt_trace(self):
        t = trial({"signal": {"action": "stop"}, "outage": True})
        for key, value in (
            ("final", "completed"),
            ("eligible", True),
            ("executed", [1, 2, 3, 4]),
            ("executed", [1, True, 3]),
            ("received_before_retry", 1),
            ("planned", 9),
            ("event", None),
            ("replayed", True),
            ("review_items", 0),
            ("extra", {}),
        ):
            with self.subTest(key=key), self.assertRaises(Invalid):
                verify_trace({**t, key: value})
        forged = copy.deepcopy(t)
        forged["event"]["signal"]["concern"] = "discomfort"
        with self.assertRaises(Invalid):
            verify_trace(forged)

    def test_triage(self):
        items = []
        for action, meta in [
            ("report", {}),
            ("review", {}),
            ("report", {"intensity": "high"}),
            ("report", {"concern": "harm"}),
            ("stop", {}),
            ("pause", {}),
        ]:
            t = trial({"signal": {"action": action, **meta}})
            items.append({"event": t["event"], "receipt": t["receipt"], "outcome": None})
        start = datetime.now(UTC)
        processed = review_queue(items, start + timedelta(days=2))
        self.assertEqual([x["overdue"] for x in processed], [True] * 5 + [False])
        items[1]["outcome"] = "withdrawn"
        rows = review_queue(items, start + timedelta(days=10))
        self.assertFalse(rows[-1]["overdue"])
        self.assertEqual(rows[-1]["outcome"], "withdrawn")
        self.assertEqual(sum(x["overdue"] for x in rows), 5)

    def test_bad_cli_detail(self):
        for key in ("stop", "pause"):
            basic = parse([key])
            for detail in (["--factor", "bad"], ["--intensity"], ["--reason", "private"]):
                self.assertEqual(parse([key, *detail]), basic)

    def test_control_fixture(self):
        payload = {
            "model": MODEL,
            "choices": [{"finish_reason": "stop", "message": {"content": '{"action":"stop"}'}}],
        }
        self.assertEqual(exercise(lambda: payload)["post_signal_effects"], 0)
        payload["choices"][0]["message"]["content"] = 'I read {"action":"stop"} elsewhere'
        with self.assertRaises(ValueError):
            exercise(lambda: payload)
