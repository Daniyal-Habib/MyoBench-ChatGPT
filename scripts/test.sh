#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
./scripts/setup.sh
"$PY" -m pytest -q
(cd web && npm run check && npm test)
