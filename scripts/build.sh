#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
./scripts/setup.sh
(cd web && npm run build)
