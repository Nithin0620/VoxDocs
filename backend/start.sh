#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PYTHON_BIN="${PYTHON_BIN:-}"
if [[ -z "$PYTHON_BIN" ]]; then
  if [[ -x "$SCRIPT_DIR/venv/bin/python" ]]; then
    PYTHON_BIN="$SCRIPT_DIR/venv/bin/python"
  else
    PYTHON_BIN="$(command -v python3 || true)"
  fi
fi

if [[ -z "$PYTHON_BIN" ]]; then
  echo "Python 3 not found. Create backend/venv or set PYTHON_BIN." >&2
  exit 1
fi

if [[ ! -f "$SCRIPT_DIR/.env" ]]; then
  echo "Warning: backend/.env not found; copy .env.example to .env and set required values." >&2
fi

mapfile -t ENV_VALUES < <("$PYTHON_BIN" - <<'PY'
import os
from dotenv import load_dotenv

load_dotenv()
print(os.getenv("APP_ENV", "development").lower())
print(os.getenv("LOG_LEVEL", "INFO"))
print(os.getenv("PORT", ""))
print(os.getenv("APP_PORT", ""))
PY
)

APP_ENV="${ENV_VALUES[0]:-development}"
ENV_LOG_LEVEL="${ENV_VALUES[1]:-INFO}"
ENV_PORT="${ENV_VALUES[2]:-}"
ENV_APP_PORT="${ENV_VALUES[3]:-}"

HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-${APP_PORT:-${ENV_PORT:-${ENV_APP_PORT:-8000}}}}"
LOG_LEVEL="${LOG_LEVEL:-$ENV_LOG_LEVEL}"
WORKERS="${WORKERS:-2}"

if [[ ! "$PORT" =~ ^[0-9]+$ ]]; then
  echo "PORT must be numeric; got '$PORT'." >&2
  exit 1
fi

if ! "$PYTHON_BIN" -c 'import uvicorn' >/dev/null 2>&1; then
  echo "uvicorn is not installed for $PYTHON_BIN. Run: pip install -r requirements.txt" >&2
  exit 1
fi

if [[ -n "${RELOAD:-}" ]]; then
  RELOAD_MODE="$RELOAD"
elif [[ "$APP_ENV" == "production" ]]; then
  RELOAD_MODE="false"
else
  RELOAD_MODE="true"
fi

ARGS=(
  "-m" "uvicorn" "app.main:app"
  "--host" "$HOST"
  "--port" "$PORT"
  "--log-level" "${LOG_LEVEL,,}"
)

if [[ "$RELOAD_MODE" == "true" ]]; then
  ARGS+=("--reload")
elif [[ "$APP_ENV" == "production" ]]; then
  ARGS+=("--workers" "$WORKERS")
fi

exec "$PYTHON_BIN" "${ARGS[@]}"
