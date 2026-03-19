#!/usr/bin/env bash
set -euo pipefail

# Simple helper script to run the SmartFarming backend locally.
# Usage:
#   chmod +x backend/run_local.sh
#   ./backend/run_local.sh

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

export PYTHONPATH="$SCRIPT_DIR/app:${PYTHONPATH:-}"

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

