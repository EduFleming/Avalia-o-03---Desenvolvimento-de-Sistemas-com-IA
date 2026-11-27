#!/usr/bin/env sh
set -eu

cd "$(dirname "$0")/.."

if [ ! -x .venv/bin/python ]; then
  printf '%s\n' "Ambiente virtual não encontrado. Execute primeiro ./scripts/install.sh" >&2
  exit 1
fi

exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
