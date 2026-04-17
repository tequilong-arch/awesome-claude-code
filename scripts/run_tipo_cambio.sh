#!/bin/bash
# Wrapper for cron: loads .env and runs tipo_cambio_diario.py
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
LOG_FILE="$PROJECT_DIR/logs/tipo_cambio.log"

mkdir -p "$PROJECT_DIR/logs"

{
  echo "=== $(date '+%Y-%m-%d %H:%M:%S') ==="
  # Load .env
  if [ -f "$PROJECT_DIR/.env" ]; then
    set -a
    # shellcheck disable=SC1091
    source "$PROJECT_DIR/.env"
    set +a
  fi
  python3 "$SCRIPT_DIR/tipo_cambio_diario.py"
} >> "$LOG_FILE" 2>&1
