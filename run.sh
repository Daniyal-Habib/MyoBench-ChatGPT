#!/usr/bin/env bash
source "$(dirname "$0")/scripts/common.sh"
./scripts/setup.sh
if [[ ! -f web/out/index.html || .local/npm.stamp -nt web/out/index.html || web/next.config.ts -nt web/out/index.html || -n "$(find web/app -newer web/out/index.html -print -quit 2>/dev/null)" ]]; then
 (cd web && npm run build)
fi
"$PY" - <<'PY'
import os, socket
try:
 port=int(os.environ["MYOBENCH_PORT"])
 assert 1024<=port<=65535
 with socket.socket() as sock:sock.bind(("127.0.0.1",port))
except (OSError,ValueError,AssertionError):
 raise SystemExit("Choose a free port. Try MYOBENCH_PORT=8001 ./run.sh")
PY
url="http://127.0.0.1:$MYOBENCH_PORT"
"$PY" -m uvicorn myobench.api:app --host 127.0.0.1 --port "$MYOBENCH_PORT" --no-access-log &
pid=$!
pidfile=".local/server-$MYOBENCH_PORT.pid"
echo "$pid" > "$pidfile"
cleanup() {
 kill -TERM "$pid" 2>/dev/null || true
 wait "$pid" 2>/dev/null || true
 rm -f "$pidfile"
}
trap cleanup EXIT
trap 'exit 0' INT TERM
for attempt in {1..180}; do
 if curl -fsS --max-time 1 "$url/api/v1/health" >/dev/null 2>&1 && curl -fsS "$url/" >/dev/null; then
  echo "MyoBench ready at $url • API $url/docs"
  if [[ "${MYOBENCH_OPEN:-1}" == 1 ]]; then "$PY" -m webbrowser "$url" || true; fi
  wait "$pid"
  exit
 fi
 kill -0 "$pid" 2>/dev/null || { echo "Local server stopped"; exit 1; }
 sleep .25
done
echo "Health check timed out"; exit 1
