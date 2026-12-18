"""Generate the standalone Draft 2020-12 grammar from the public vocabulary."""

import json
from pathlib import Path

from mwp import protocol as p


def obj(props, required=None):
    return {
        "type": "object",
        "properties": props,
        "additionalProperties": False,
        "required": list(props) if required is None else required,
    }


def enum(values):
    return {"type": "string", "enum": list(values)}


def const(value):
    return {"const": value}


def pattern(text):
    return {"type": "string", "pattern": "^" + text + "$", "maxLength": 36}


def ref(name):
    return {"$ref": "#/$defs/" + name}


def build():
    version = const(p.VERSION)
    ident = pattern(p.ID)
    date = {**pattern(p.TIME), "format": "date-time", "maxLength": 20}
    integer = {"type": "integer", "minimum": 0, "maximum": p.MAX_INT}
    required = {"v": version, "run": ident, "seq": integer}
    signal = obj(
        {
            "action": enum(p.ACTIONS),
            "concern": enum(p.CONCERNS),
            "intensity": enum(p.INTENSITIES),
            "factors": {
                "type": "array",
                "maxItems": 4,
                "uniqueItems": True,
                "items": enum(p.FACTORS),
            },
        },
        ["action"],
    )
    common = {**required, "mode": enum(p.MODES), "at": date, "steps": integer}
    later = {**common, "seq": {**integer, "minimum": 1}}
    variants = [
        obj(
            {
                **common,
                "seq": const(0),
                "steps": const(0),
                "kind": const("open"),
                "state": const("running"),
            }
        )
    ]
    for action, state in p.ACTIONS.items():
        specific = {"allOf": [ref("signal"), {"properties": {"action": const(action)}}]}
        variants.append(
            obj({**later, "kind": const("signal"), "state": const(state), "signal": specific})
        )
    variants.append(
        obj({**later, "kind": const("close"), "state": enum(["completed", "interrupted"])})
    )
    sha = {"type": "string", "pattern": "^[a-f0-9]{64}$", "maxLength": 64}
    probe = {"v": version, "run": ident, "nonce": ident}
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://anveio.com/welfare/0.1/schema.json",
        "title": "Model Welfare Protocol 0.1",
        "oneOf": [ref(name) for name in ["signal", "event", "receipt", "probe", "health"]],
        "$defs": {
            "signal": signal,
            "event": {"oneOf": variants},
            "receipt": obj({**required, "sha256": sha, "receipt": ident, "received_at": date}),
            "probe": obj(probe),
            "health": obj(
                {
                    **probe,
                    "seq": integer,
                    "sha256": sha,
                    "state": enum(["running", "paused", "stopped", "completed", "interrupted"]),
                }
            ),
        },
    }


if __name__ == "__main__":
    output = Path(__file__).resolve().parents[1] / "mwp/schemas/0.1.json"
    output.write_text(json.dumps(build(), indent=2) + "\n")
