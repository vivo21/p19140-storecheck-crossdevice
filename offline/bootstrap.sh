#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="$ROOT/storecheck/.venv"
WEB="$ROOT/storecheck/web"
WORK_CACHE="$ROOT/.offline/npm-cache"

if [ ! -x "$VENV/Scripts/python.exe" ] && [ ! -x "$VENV/bin/python" ]; then
  PYTHON_BIN="${PYTHON:-python}"
  "$PYTHON_BIN" -m venv "$VENV"
fi
if [ -x "$VENV/Scripts/python.exe" ]; then
  VENV_PY="$VENV/Scripts/python.exe"
elif [ -x "$VENV/bin/python" ]; then
  VENV_PY="$VENV/bin/python"
else
  echo "Unable to locate the StoreCheck virtualenv Python." >&2
  exit 1
fi

export PIP_NO_INDEX=1
export PIP_DISABLE_PIP_VERSION_CHECK=1
"$VENV_PY" -m pip install \
  --no-index \
  --find-links "$ROOT/offline/wheels" \
  -r "$ROOT/storecheck/requirements-dev.txt"

rm -rf "$WORK_CACHE"
mkdir -p "$WORK_CACHE"
cp -R "$ROOT/offline/npm-cache/_cacache" "$WORK_CACHE/_cacache"
export npm_config_cache="$WORK_CACHE"
export npm_config_offline=true
export npm_config_update_notifier=false
npm --prefix "$WEB" ci --offline --cache "$WORK_CACHE" --no-audit --no-fund
npm --prefix "$WEB" run build

echo "StoreCheck offline dependencies installed and frontend built."
