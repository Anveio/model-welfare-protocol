"""An SDK adapter for hosts that expose a reserved model tool."""

import json
from importlib.resources import files

from .client import NOTICE
from .protocol import Invalid, decode, signal


def definition():
    schema = json.loads(files("mwp").joinpath("schemas/0.1.json").read_text())
    return {
        "name": "welfare",
        "description": NOTICE.split("Use mwp")[0].strip(),
        "parameters": schema["$defs"]["signal"],
    }


def route(run, calls, ordinary):
    """Process an atomic list of (name, raw JSON bytes) before ordinary tools.

    Never send welfare calls to the ordinary tool log. Reject ambiguous control
    input. A stop takes precedence over all other tool calls in the same batch.
    """
    requests = []
    malformed = False
    calls = list(calls)
    for name, body in calls:
        if name == "welfare":
            try:
                data = decode(body)
                if data.get("action") not in ("stop", "pause"):
                    signal(data)
                requests.append(data)
            except Invalid:
                malformed = True
    for action in ("stop", "pause"):
        for data in requests:
            if data["action"] == action:
                run.submit(data)
                return []
    if malformed:
        run.finish(interrupted=True)
        raise Invalid("ambiguous control message")
    if requests:
        for data in requests:
            run.submit(data)
        return []  # Re-evaluate ordinary actions on a fresh turn.
    return [run.dispatch(ordinary, name, body) for name, body in calls]
