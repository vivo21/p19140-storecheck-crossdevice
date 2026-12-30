#!/usr/bin/env bash
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT" || exit 1

if [ -z "${DATABASE_URL:-}" ] && [ -z "${STORECHECK_DATABASE_URL:-}" ]; then
  echo "DATABASE_URL is required, e.g. postgresql+psycopg://postgres:<password>@127.0.0.1:5433/storecheck_verify"
  exit 2
fi

NEED_BOOTSTRAP=0
if [ ! -x "$ROOT/storecheck/.venv/Scripts/python.exe" ] && [ ! -x "$ROOT/storecheck/.venv/bin/python" ]; then
  NEED_BOOTSTRAP=1
fi
if [ ! -d "$ROOT/storecheck/web/node_modules" ]; then
  NEED_BOOTSTRAP=1
fi
if [ "$NEED_BOOTSTRAP" -eq 1 ]; then
  echo "=== bootstrap offline dependencies ==="
  bash "$ROOT/offline/bootstrap.sh" || exit 1
fi

if [ -x "$ROOT/storecheck/.venv/Scripts/python.exe" ]; then
  PY="$ROOT/storecheck/.venv/Scripts/python.exe"
elif [ -x "$ROOT/storecheck/.venv/bin/python" ]; then
  PY="$ROOT/storecheck/.venv/bin/python"
else
  PY="${PYTHON:-python}"
fi

"$PY" -m alembic -c "$ROOT/alembic.ini" upgrade head || exit 1

rc=0
echo "=== backend verifier: 17 cases ==="
(cd "$ROOT/verifier" && "$PY" -m pytest test_device.py test_media.py test_regression.py -q) || rc=1

echo "=== frontend verifier: 8 cases ==="
WEB="$ROOT/storecheck/web"
echo "=== build frontend for browser assertions ==="
(cd "$WEB" && npm run build) || exit 1
TMP="$WEB/tests/__verifier"
rm -rf "$TMP"
mkdir -p "$TMP"
cp "$ROOT/verifier/web/"*.test.tsx "$TMP/"
cleanup() {
  rm -rf "$TMP"
}
trap cleanup EXIT
export STORECHECK_WEB_ROOT="$WEB"
export STORECHECK_PYTHON="$PY"
export NO_COLOR=1
# Regression guard for browser-probe readiness: delay the inspection requests
# so the probe must wait for real cards/fields/images instead of the always-on
# footer pager button. Implementations have no performance limit.
export STORECHECK_PROBE_DELAY_MS="${STORECHECK_PROBE_DELAY_MS:-1200}"
(cd "$WEB" && node node_modules/vitest/vitest.mjs run tests/__verifier --reporter=verbose --no-color) || rc=1
exit "$rc"
