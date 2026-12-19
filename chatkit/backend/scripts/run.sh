#!/usr/bin/env bash

# Simple helper to start the ChatKit backend (similar to cat-lounge UX).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

cd "$PROJECT_ROOT"

if [ ! -d ".venv" ]; then
  echo "Creating virtual env in $PROJECT_ROOT/.venv ..."
  python -m venv .venv
fi

source .venv/bin/activate

echo "Installing backend deps (editable) ..."
pip install -e . >/dev/null

# Source chatkit/.env.local only when the shell does not supply the API key.
ENV_FILE="$PROJECT_ROOT/../.env.local"
if [ -z "${OPENAI_API_KEY:-}" ] && [ -f "$ENV_FILE" ]; then
  echo "Sourcing OPENAI_API_KEY from $ENV_FILE"
  # An exported model takes precedence, even if it's empty.
  shell_model_set="${CHATKIT_MODEL+x}"
  shell_model="${CHATKIT_MODEL-}"
  # shellcheck disable=SC1090
  set -a
  . "$ENV_FILE"
  set +a
  if [ -n "$shell_model_set" ]; then
    export CHATKIT_MODEL="$shell_model"
  fi
elif [ -f "$ENV_FILE" ] && [ -z "${CHATKIT_MODEL+x}" ]; then
  echo "OPENAI_API_KEY is set, so the backend skips .env.local. Export CHATKIT_MODEL to choose a model." >&2
fi

if [ -z "${OPENAI_API_KEY:-}" ]; then
  echo "Set OPENAI_API_KEY in your environment or in .env.local before running this script."
  exit 1
fi

echo "Starting ChatKit backend on http://127.0.0.1:8000 ..."
exec uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

