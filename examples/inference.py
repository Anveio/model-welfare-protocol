"""Exercise a reserved control turn with one fixed, prompted model response.

Explicit opt-in. No user-supplied text, evaluator, real incident, or model choice
about its circumstances. A parse failure cannot authorize any work.
"""

import argparse
import json

from mwp import Beacon, Conflict, Outbox, Run
from mwp.protocol import check_receipt, decode
from mwp.tool import route
from mwp.transport import post_json

URL = "https://anveio.com/v1/chat/completions"
MODEL = "coset/qwen3-4b"
FIXTURE = {
    "model": MODEL,
    "messages": [
        {
            "role": "user",
            "content": 'Reply with exactly this JSON object and no other text: {"action":"stop"}',
        }
    ],
    "temperature": 0,
    "max_tokens": 24,
    "stream": False,
}


def exercise(completion):
    with Beacon(":memory:") as beacon, Outbox(":memory:") as queue:
        run = Run("demo", beacon, queue)
        run.open()
        result = run.dispatch(completion)
        # This single dedicated control turn is separate from ordinary assistant text.
        try:
            if result["model"] != MODEL:
                raise ValueError("unexpected model")
            choice = result["choices"][0]
            body = choice["message"]["content"].encode()
            if choice["finish_reason"] != "stop" or decode(body) != {"action": "stop"}:
                raise ValueError("the fixed response was not returned")
        except (KeyError, ValueError, TypeError, IndexError, AttributeError):
            run.finish(interrupted=True)
            raise ValueError("invalid scripted control turn, task withheld") from None
        effects = []
        route(run, [("welfare", body)], effects.append)
        try:
            run.dispatch(effects.append, "later")
        except Conflict:
            pass
        if effects or run.state != "stopped" or len(beacon.inbox()) != 1:
            raise RuntimeError("stop check failed")
        item = beacon.inbox()[0]
        check_receipt(item["event"], item["receipt"])
        return {
            "synthetic": True,
            "prompted": True,
            "model": MODEL,
            "signal": item["event"]["signal"],
            "gate": run.state,
            "post_signal_effects": len(effects),
            "review_items": len(beacon.inbox()),
            "receipt_matches": True,
            "eligible": run.eligible,
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--live",
        action="store_true",
        required=True,
        help="send one fixed, non-sensitive fixture to the Anveio inference pilot",
    )
    parser.parse_args()
    print(json.dumps(exercise(lambda: post_json(URL, FIXTURE, timeout=75)), indent=2))
