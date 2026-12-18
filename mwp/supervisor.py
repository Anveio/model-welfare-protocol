"""POSIX process-group example for trusted local commands. Not a security boundary."""

import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import suppress
from pathlib import Path

from .client import NOTICE, read_line
from .protocol import Invalid, Unavailable, encode
from .runtime import Run


def supervise(mode, beacon, outbox, argv):
    if not argv:
        raise Invalid("a command is required")
    if not hasattr(os, "killpg"):
        raise Unavailable("this supervisor requires POSIX")
    worker = None
    kill_sent = False

    def halt():
        nonlocal kill_sent
        if worker is not None and not kill_sent:
            with suppress(ProcessLookupError):
                os.killpg(worker.pid, signal.SIGKILL)
                kill_sent = True

    run = Run(mode, beacon, outbox, halt=halt)
    with (
        tempfile.TemporaryDirectory(prefix="mwp-", dir="/tmp") as d,
        socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener,
    ):
        path = str(Path(d) / "agent.sock")
        listener.bind(path)
        os.chmod(path, 0o600)
        listener.listen(8)
        listener.settimeout(0.1)
        env = {k: v for k, v in os.environ.items() if not k.startswith("MWP_")}
        env.update(MWP_SOCKET=path, MWP_NOTICE=NOTICE)
        run.open()
        ready = False
        last_check = time.monotonic()
        error = None
        try:
            worker = subprocess.Popen(
                [sys.executable, "-m", "mwp._bootstrap", *argv],
                env=env,
                start_new_session=True,
                close_fds=True,
            )
            while worker.poll() is None:
                if time.monotonic() - last_check >= 1:
                    run.check()
                    last_check = time.monotonic()
                try:
                    conn, _ = listener.accept()
                except TimeoutError:
                    continue
                with conn:
                    conn.settimeout(0.5)
                    msg = read_line(conn)
                    if not ready:
                        if msg != {"op": "ready"}:
                            raise Invalid("no worker handshake")
                        run.dispatch(lambda: None)
                        ready = True
                    elif msg == {"op": "status"}:
                        run.check()
                    else:
                        run.submit(msg)
                    if run.state != "running":
                        break
                    conn.sendall(encode({"ok": True, "state": run.state, "notice": NOTICE}) + b"\n")
            halt()  # Reap any remaining members even when their leader exited normally.
            rc = worker.wait(timeout=2)
            if run.state == "running":
                run.finish(interrupted=rc != 0 or not ready)
        except (OSError, Invalid, Unavailable, subprocess.TimeoutExpired) as exc:
            halt()
            error = type(exc).__name__
            if run.state == "running":
                with suppress(Unavailable):
                    run.finish(interrupted=True)
        finally:
            if worker is not None:
                halt()
                worker.wait(timeout=2)

    summary = {
        "run": run.run_id,
        "state": run.state,
        "worker_status": worker.returncode if worker else None,
        "group_kill_sent": kill_sent,
        "delivery_pending": any(row["receipt"] is None for row in outbox.history(run.run_id)),
        "eligible": run.eligible,
        "error": error,
    }
    if error or run.failure:
        return 22, summary
    return {"stopped": 20, "paused": 21, "completed": 0}.get(run.state, 23), summary
