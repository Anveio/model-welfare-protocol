#!/bin/sh
# Run only in a fresh, private temporary directory. Requires the server extra.
set -eu
umask 077
dir=$(mktemp -d)
server_pid=
cleanup() {
    if [ -n "$server_pid" ]; then
        kill "$server_pid" 2>/dev/null || :
        wait "$server_pid" 2>/dev/null || :
    fi
    rm -rf "$dir"
}
trap cleanup EXIT
trap 'exit 130' INT TERM
port=$(python -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')
MWP_TOKEN=$(mwp key)
MWP_BEACON="http://127.0.0.1:$port"
export MWP_TOKEN MWP_BEACON
mwp serve --port "$port" --db "$dir/inbox.db" &
server_pid=$!
python - "$port" <<'PY'
import socket, sys, time
for i in range(100):
    try:
        with socket.create_connection(("127.0.0.1",int(sys.argv[1])),timeout=0.1):
            break
    except OSError:
        time.sleep(0.05)
else:
    sys.exit("Receiver did not start")
PY
code=0
mwp run --mode demo --outbox "$dir/queue.db" -- /bin/sh -ec '
    test -z "$MWP_TOKEN"
    mwp status
    mwp report --concern discomfort --factor repetition
    mwp stop
    touch "$1"
' worker "$dir/after" || code=$?
test "$code" = 20
test ! -e "$dir/after"
mwp inbox --db "$dir/inbox.db" >"$dir/review.json"
python - "$dir/review.json" <<'PY'
import json,sys
with open(sys.argv[1]) as f:
    items = sorted(json.load(f), key=lambda item: item["event"]["seq"])
assert [item["event"]["signal"]["action"] for item in items] == ["report","stop"]
print("Two reports stored. No action after stop.")
PY
