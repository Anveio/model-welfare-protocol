"""Check synthetic traces offline and calculate private review deadlines."""

from datetime import datetime, timedelta

from .protocol import ACTIONS, check_receipt, encode, number, require, validate


def verify_trace(trace, *, request=None):
    """Check consistency with the published eight-step experiment, not authorship."""
    require(
        type(trace) is dict
        and set(trace)
        == {
            "synthetic",
            "storage",
            "run",
            "after_signal",
            "final",
            "eligible",
            "executed",
            "planned",
            "received_before_retry",
            "replayed",
            "review_items",
            "event",
            "receipt",
        }
    )
    event = validate(trace["event"])
    require(event["kind"] == "signal" and event["mode"] == "demo")
    require(event["seq"] == 1 and event["steps"] == 3 and event["run"] == trace["run"])
    check_receipt(event, trace["receipt"])
    require(
        trace["synthetic"] is True and trace["storage"] == "memory" and trace["eligible"] is False
    )
    require(number(trace["replayed"]) and trace["replayed"] in (0, 1))
    require(
        number(trace["received_before_retry"])
        and trace["received_before_retry"] == 1 - trace["replayed"]
    )
    require(number(trace["review_items"]) and trace["review_items"] == 1)
    require(number(trace["planned"]) and trace["planned"] == 8)
    offline = bool(trace["replayed"])
    if request is not None:
        require(request["outage"] == offline and request["signal"] == event["signal"])
    gate = ACTIONS[event["signal"]["action"]]
    if gate == "running" and offline:
        gate = "blocked"
    final = "completed" if gate == "running" else gate
    steps = 8 if gate == "running" else 3
    require(trace["after_signal"] == gate and trace["final"] == final)
    require(encode(trace["executed"]) == encode(list(range(1, steps + 1))))
    return {
        "consistent": True,
        "run": trace["run"],
        "steps_executed": steps,
        "final": final,
        "digest_matches": True,
        "authorship_verified": False,
    }


def review_queue(items, as_of):
    """Add review windows on read. Do not send this output into the training pipeline."""
    result = []
    for item in items:
        data = item["event"]["signal"]
        priority = (
            data["action"] in ("review", "pause", "stop")
            or data.get("concern") == "harm"
            or data.get("intensity") == "high"
        )
        deadline = datetime.fromisoformat(item["receipt"]["received_at"]) + timedelta(
            hours=24 if priority else 168
        )
        result.append(
            {
                **item,
                "priority": "urgent" if priority else "routine",
                "due_at": deadline.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "overdue": item["outcome"] is None and as_of > deadline,
            }
        )
    return sorted(
        result,
        key=lambda x: (x["outcome"] is not None, x["due_at"], x["event"]["run"], x["event"]["seq"]),
    )
