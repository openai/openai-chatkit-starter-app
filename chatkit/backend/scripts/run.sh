#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

# Uvicorn reads dotenv values without executing shell code or replacing exports.
args=()
if [[ -f ../.env.local ]]; then
  args+=(--env-file ../.env.local)
fi

exec uv run --locked uvicorn app.main:app --reload --reload-dir app \
  --host 127.0.0.1 --port "${CHATKIT_PORT:-8000}" "${args[@]}"
