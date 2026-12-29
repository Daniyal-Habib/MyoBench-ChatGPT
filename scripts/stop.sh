#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
file=".local/server-$MYOBENCH_PORT.pid"
[[ -f "$file" ]] || { echo "No server started by run.sh for port $MYOBENCH_PORT"; exit 1; }
pid=$(cat "$file")
[[ "$pid" =~ ^[1-9][0-9]*$ && "$(ps -p "$pid" -o command=)" == *"uvicorn myobench.api:app --host 127.0.0.1 --port $MYOBENCH_PORT "* ]] || { echo "Stale PID. No action taken."; exit 1; }
kill -TERM "$pid"
