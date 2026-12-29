#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
./scripts/doctor.sh
if ! command -v uv >/dev/null; then
 python3 -m venv .tools
 .tools/bin/python -m pip install 'uv==0.14.0'
fi
opts=()
if [[ "${MYOBENCH_PROFILE:-0}" == 1 ]]; then opts=(--extra profile); fi
uv sync --frozen ${opts[@]+"${opts[@]}"}
"$PY" -c "from myobench.storage import init; init()"
if [[ ! -x web/node_modules/.bin/next || ! -e .local/npm.stamp || web/package-lock.json -nt .local/npm.stamp ]]; then
 (cd web && npm ci --no-fund --no-audit)
 touch .local/npm.stamp
fi
