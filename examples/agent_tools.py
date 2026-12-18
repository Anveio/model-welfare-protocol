"""Demonstrate priority over a sibling task tool in an agent tool-call batch."""

from mwp import Beacon, Outbox, Run
from mwp.tool import definition, route

with Beacon(":memory:") as receiver, Outbox(":memory:") as outbox:
    run = Run("deployment", receiver, outbox)
    run.open()
    tools = [definition()]
    calls = [("send_email", b"{}"), ("welfare", b'{"action":"stop"}')]
    executed = []
    route(run, calls, lambda name, body: executed.append(name))
    assert not executed and run.state == "stopped"
    print(
        {
            "ordinary_tools_executed": executed,
            "gate": run.state,
            "review_items": len(receiver.inbox()),
        }
    )
