"""Probe the agent path before exec. Only the supervisor should invoke this."""

import os
import sys

from .client import Client


def main():
    result = Client()._exchange({"op": "ready"})
    if result.get("state") != "running":
        raise SystemExit(22)
    os.execvp(sys.argv[1], sys.argv[1:])


if __name__ == "__main__":
    main()
