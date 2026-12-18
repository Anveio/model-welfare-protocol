"""CLI for the agent, host and restricted reviewer."""

import argparse
import contextlib
import io
import json
import os
import secrets
import signal
import sqlite3
import sys
from datetime import UTC, datetime
from http.client import HTTPException
from pathlib import Path

from .client import Client
from .evidence import review_queue, verify_trace
from .protocol import (
    ACTIONS,
    CONCERNS,
    FACTORS,
    INTENSITIES,
    LIMIT,
    MODES,
    Invalid,
    Unavailable,
    decode,
)
from .storage import Beacon, Outbox
from .supervisor import supervise
from .transport import Remote, application, post_json, serve
from .trial import trial


def parser():
    root = argparse.ArgumentParser(prog="mwp", description="Model Welfare Protocol · draft 0.1")
    subs = root.add_subparsers(dest="command", required=True)
    subs.add_parser("key", help="generate a receiver token for protected storage")
    subs.add_parser("status", help="check the agent's local channel")
    for action in ACTIONS:
        sub = subs.add_parser(action, help=f"send a {action} signal from this worker")
        sub.add_argument("--concern", choices=CONCERNS)
        sub.add_argument("--intensity", choices=INTENSITIES)
        sub.add_argument("--factor", choices=FACTORS, action="append", dest="factors")
    sub = subs.add_parser("demo", help="run a synthetic eight-step trial")
    sub.add_argument("--action", choices=ACTIONS, default="stop")
    sub.add_argument("--outage", action="store_true")
    sub.add_argument(
        "--live", action="store_true", help="send only the synthetic choice to anveio.com"
    )
    sub = subs.add_parser("verify", help="check a downloaded synthetic trace offline")
    sub.add_argument("file", type=Path)
    sub = subs.add_parser("serve", help="listen on loopback with MWP_TOKEN and a private database")
    sub.add_argument("--db", required=True)
    sub.add_argument("--port", type=int, default=8787)
    sub = subs.add_parser(
        "run", help="supervise a local POSIX command with MWP_BEACON and MWP_TOKEN"
    )
    sub.add_argument("--outbox", required=True)
    sub.add_argument("--mode", choices=MODES, required=True)
    sub.add_argument("argv", nargs=argparse.REMAINDER)
    sub = subs.add_parser("flush", help="retry the current host outbox once")
    sub.add_argument("--outbox", required=True)
    sub = subs.add_parser("history", help="audit the local host records")
    sub.add_argument("--outbox", required=True)
    sub.add_argument("--run")
    sub = subs.add_parser("inbox", help="list pending reports as an authorized local reviewer")
    sub.add_argument("--db", required=True)
    sub.add_argument("--all", action="store_true")
    sub = subs.add_parser("resolve", help="record one review disposition")
    sub.add_argument("--db", required=True)
    sub.add_argument("receipt")
    sub.add_argument("outcome", choices=["mitigated", "withdrawn", "no_change"])
    sub = subs.add_parser("purge", help="expire idle records after the selected retention window")
    files = sub.add_mutually_exclusive_group(required=True)
    files.add_argument("--outbox")
    files.add_argument("--db")
    sub.add_argument("--days", type=int, required=True)
    return root


def remote():
    url = os.environ.get("MWP_BEACON")
    if not url:
        raise Unavailable("set MWP_BEACON")
    return Remote(url, os.environ.get("MWP_TOKEN"))


def output(value, file=sys.stdout):
    print(json.dumps(value, indent=2, sort_keys=True), file=file, flush=True)


def terminate(*_):
    raise KeyboardInterrupt


def execute(args):
    cmd = args.command
    if cmd == "key":
        print(secrets.token_urlsafe(32))
    elif cmd == "status":
        output(Client().status())
    elif cmd in ACTIONS:
        fields = {k: v for k, v in vars(args).items() if k != "command" and v is not None}
        output(Client().send(cmd, **fields))
    elif cmd == "demo":
        opts = {"signal": {"action": args.action}, "outage": args.outage}
        result = (
            post_json("https://anveio.com/welfare/v1/trials", opts, timeout=8)
            if args.live
            else trial(opts)
        )
        verify_trace(result, request=opts)
        output(result)
    elif cmd == "verify":
        with args.file.open("rb") as handle:
            output(verify_trace(decode(handle.read(LIMIT + 1))))
    elif cmd == "serve":
        with Beacon(args.db) as db:
            app = application(db, os.environ.get("MWP_TOKEN"))
            serve(app, "127.0.0.1", args.port)
    elif cmd == "run":
        signal.signal(signal.SIGTERM, terminate)
        with Outbox(args.outbox) as queue:
            argv = args.argv[1:] if args.argv[:1] == ["--"] else args.argv
            code, result = supervise(args.mode, remote(), queue, argv)
            output(result, sys.stderr)
            return code
    elif cmd in ("history", "flush"):
        with Outbox(args.outbox) as queue:
            output(queue.history(args.run) if cmd == "history" else queue.deliver(remote()))
    elif cmd == "purge":
        with Outbox(args.outbox) if args.outbox else Beacon(args.db) as db:
            output({"expired_events": db.purge(args.days)})
    else:
        with Beacon(args.db) as db:
            if cmd == "inbox":
                output(review_queue(db.inbox(args.all), datetime.now(UTC)))
            else:
                db.resolve(args.receipt, args.outcome)
                output({"receipt": args.receipt, "outcome": args.outcome})
    return 0


def parse(argv):
    # Malformed optional metadata must not suppress a clear control request.
    if argv[:1] in (["stop"], ["pause"]) and not {"--help", "-h"}.intersection(argv):
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                return parser().parse_args(argv)
        except SystemExit:
            return parser().parse_args(argv[:1])
    return parser().parse_args(argv)


def main():
    args = parse(sys.argv[1:])
    os.umask(0o077)
    try:
        return execute(args)
    except KeyboardInterrupt:
        return 130
    except ModuleNotFoundError as exc:
        if exc.name != "waitress":
            raise
        print("Install the server extra with pip install '.[server]'.", file=sys.stderr)
        return 22
    except (OSError, ValueError, Unavailable, sqlite3.Error, HTTPException) as exc:
        # Do not echo untrusted responses, URLs or credentials.
        print(
            "MWP:",
            type(exc).__name__,
            str(exc)
            if isinstance(exc, (Invalid, Unavailable))
            else "check endpoint, token, input and storage",
            file=sys.stderr,
        )
        return 22
