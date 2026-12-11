#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../frontend"
export NEXT_TELEMETRY_DISABLED=1
exec npm run dev -- --hostname 127.0.0.1
