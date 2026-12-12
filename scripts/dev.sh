#!/usr/bin/env bash
# One command to run backend (8000) and front (3000) locally.
#   scripts/dev.sh           uses backend/.env if it exists, else MOCK_PARTS=all
#   scripts/dev.sh --mock    forces MOCK_PARTS=all (no API key needed)
# Ctrl-C stops both. Never reads or prints backend/.env.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
API_PORT=8000
WEB_PORT=3000
MOCK=0
for a in "$@"; do
  case "$a" in
    --mock) MOCK=1 ;;
    -h|--help) sed -n '2,5p' "$0"; exit 0 ;;
    *) echo "Unknown flag: $a (use --mock)" >&2; exit 2 ;;
  esac
done

port_busy() { # lsof where present, else a plain TCP connect (bash /dev/tcp)
  if command -v lsof >/dev/null 2>&1; then
    lsof -ti "tcp:$1" -sTCP:LISTEN >/dev/null 2>&1
  else
    (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null
  fi
}
for p in "$API_PORT" "$WEB_PORT"; do
  if port_busy "$p"; then
    echo "Port $p is already in use. Stop that process first." >&2
    exit 1
  fi
done

# --- backend setup ---
cd "$ROOT/backend"
if [ ! -x .venv/bin/python ]; then
  echo "Creating backend/.venv (python 3.12)..."
  if command -v uv >/dev/null 2>&1; then
    uv venv --python 3.12 .venv
  elif command -v python3.12 >/dev/null 2>&1; then
    python3.12 -m venv .venv
  else
    echo "Need python3.12 or uv installed." >&2
    exit 1
  fi
fi
STAMP=.venv/.deps-stamp
if [ ! -f "$STAMP" ] || [ requirements-dev.txt -nt "$STAMP" ] || [ requirements.txt -nt "$STAMP" ]; then
  echo "Installing requirements-dev.txt..."
  if command -v uv >/dev/null 2>&1; then
    uv pip install --python .venv/bin/python -q -r requirements-dev.txt
  else
    .venv/bin/python -m pip install -q -r requirements-dev.txt
  fi
  touch "$STAMP"
fi

# --- front setup ---
cd "$ROOT/web"
if [ ! -d node_modules ] || [ package-lock.json -nt node_modules/.package-lock.json ]; then
  echo "Installing web dependencies (npm ci)..."
  npm ci --no-audit --no-fund
fi

# --- run both, each in its own process group so Ctrl-C reaches their children ---
set -m
PIDS=()
cleanup() {
  trap - EXIT
  trap '' INT TERM                      # a second Ctrl-C must not leave the servers orphaned
  echo; echo "Stopping..."
  for pid in ${PIDS[@]+"${PIDS[@]}"}; do kill -TERM -- "-$pid" 2>/dev/null || kill -TERM "$pid" 2>/dev/null || true; done
  for _ in 1 2 3 4 5 6 7 8 9 10; do    # up to 5 s, then KILL
    alive=0
    for pid in ${PIDS[@]+"${PIDS[@]}"}; do kill -0 "$pid" 2>/dev/null && alive=1; done
    [ "$alive" = 0 ] && break
    sleep 0.5
  done
  for pid in ${PIDS[@]+"${PIDS[@]}"}; do kill -KILL -- "-$pid" 2>/dev/null || kill -KILL "$pid" 2>/dev/null || true; done
  for pid in ${PIDS[@]+"${PIDS[@]}"}; do wait "$pid" 2>/dev/null || true; done
}
trap 'cleanup; exit 130' INT TERM
trap cleanup EXIT

cd "$ROOT/backend"
UV_ARGS=(app.main:app --port "$API_PORT" --reload)
if [ "$MOCK" = 0 ] && [ -f .env ]; then
  UV_ARGS+=(--env-file .env)
  echo "Backend: using backend/.env"
else
  export MOCK_PARTS=all
  echo "Backend: MOCK_PARTS=all (no backend/.env, or --mock)"
fi
.venv/bin/python -m uvicorn "${UV_ARGS[@]}" &
PIDS+=($!)

cd "$ROOT/web"
NEXT_PUBLIC_API_URL="http://localhost:$API_PORT" PORT="$WEB_PORT" npm run dev &
PIDS+=($!)

wait_for() { # url name pid
  for _ in $(seq 1 90); do
    kill -0 "$3" 2>/dev/null || { echo "$2 exited during start-up; see the output above." >&2; return 1; }
    curl -fsS -o /dev/null "$1" 2>/dev/null && return 0
    sleep 1
  done
  echo "$2 did not answer at $1 within 90 s." >&2
  return 1
}
wait_for "http://localhost:$API_PORT/health" backend "${PIDS[0]}"
wait_for "http://localhost:$WEB_PORT" front "${PIDS[1]}"

echo
echo "Backend: http://localhost:$API_PORT  (docs: http://localhost:$API_PORT/docs)"
echo "Front:   http://localhost:$WEB_PORT"
echo "Ctrl-C to stop both."
wait
