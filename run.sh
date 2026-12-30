#!/usr/bin/env bash
# Unix bootstrap. All app setup and launch logic is shared with run.ps1.
source "$(dirname "$0")/scripts/common.sh"
if command -v python3 >/dev/null; then
    exec python3 scripts/run.py "$@"
elif command -v uv >/dev/null; then
    exec uv run --no-project --python 3.12 scripts/run.py "$@"
fi
echo "Install Python 3.11-3.13 or uv to run MyoBench." >&2
exit 1
