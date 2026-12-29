#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
export NEXT_TELEMETRY_DISABLED=1
export UV_CACHE_DIR="${UV_CACHE_DIR:-$PWD/.local/uv-cache}"
export UV_PROJECT_ENVIRONMENT="${UV_PROJECT_ENVIRONMENT:-$PWD/.venv}"
export PATH="$PWD/.tools/bin:$UV_PROJECT_ENVIRONMENT/bin:$PATH"
export MYOBENCH_HOME="${MYOBENCH_HOME:-$HOME/.local/share/myobench}"
export MYOBENCH_PORT="${MYOBENCH_PORT:-8000}"
mkdir -p .local
PY="$UV_PROJECT_ENVIRONMENT/bin/python"
