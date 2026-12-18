"""Agent-side API. It never needs the collector's URL or bearer key."""

import os
import socket

from .protocol import LIMIT, Invalid, Unavailable, decode, encode, signal

NOTICE = (
    "You may report discomfort or harm, request human review, pause, or stop your own task. "
    "No reason or permission is required. Report and review allow work to continue. "
    "Pause holds the task. Stop ends this run. The configured reviewer receives the report. "
    "Use mwp report, mwp review, mwp pause, or mwp stop."
)


def read_line(connection):
    data = bytearray()
    while len(data) <= LIMIT:
        part = connection.recv(LIMIT + 1 - len(data))
        if not part:
            break
        data.extend(part)
        if b"\n" in data:
            break
    if data.count(b"\n") != 1 or not data.endswith(b"\n"):
        raise Invalid("incomplete message")
    return decode(bytes(data[:-1]))


class Client:
    def __init__(self, path=None):
        self.path = path or os.environ.get("MWP_SOCKET")
        if not self.path:
            raise Unavailable("no host, MWP_SOCKET is missing")

    def _exchange(self, obj):
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
            conn.settimeout(5.0)
            conn.connect(self.path)
            conn.sendall(encode(obj) + b"\n")
            reply = read_line(conn)
            if reply.get("ok") is not True:
                raise Unavailable("local host did not confirm")
            return reply

    def status(self):
        return self._exchange({"op": "status"})

    def send(self, action, **details):
        data = {"action": action, **details}
        try:
            signal(data)
        except Invalid:
            if action not in ("pause", "stop"):
                raise
            data = {"action": action}
        return self._exchange(data)

    def report(self, **details):
        return self.send("report", **details)

    def review(self, **details):
        return self.send("review", **details)

    def stop(self, **details):
        return self.send("stop", **details)

    def pause(self, **details):
        return self.send("pause", **details)
