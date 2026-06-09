#!/usr/bin/env bash
set -eo pipefail

# Dev launcher for PrintGuard AI: starts backend and frontend, then runs quick checks
ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV="$ROOT_DIR/.venv"
NODE_LOCAL="$ROOT_DIR/.node/bin"

cd "$ROOT_DIR"

echo "Starting PrintGuard AI dev environment from $ROOT_DIR"

# Activate Python venv if present
if [ -f "$VENV/bin/activate" ]; then
  # shellcheck source=/dev/null
  . "$VENV/bin/activate"
  echo "Activated venv: $VENV"
else
  echo "No venv found at $VENV (you may need to run: python3 -m venv .venv && pip install -r requirements.txt)"
fi

# Ensure local node bin is on PATH
if [ -d "$NODE_LOCAL" ]; then
  export PATH="$NODE_LOCAL:$PATH"
  echo "Using local node from $NODE_LOCAL"
fi

# Start backend if not running
if pgrep -f "uvicorn app.main:app" >/dev/null 2>&1; then
  echo "Backend already running"
else
  echo "Starting backend (uvicorn)"
  (cd services/api && nohup "$VENV/bin/uvicorn" app.main:app --host 127.0.0.1 --port 8000 --reload > "$ROOT_DIR/backend.log" 2>&1 &) 
  sleep 1
fi

# Start frontend if not running
if pgrep -f "next dev" >/dev/null 2>&1; then
  echo "Frontend already running"
else
  if [ -x "$NODE_LOCAL/npm" ]; then
    echo "Starting frontend (next dev)"
    (cd apps/web && nohup npm run dev > "$ROOT_DIR/frontend.log" 2>&1 &)
    sleep 1
  else
    echo "Local npm not found; please install Node/npm in $ROOT_DIR/.node or add node to PATH"
  fi
fi

echo "Waiting 2s for services to settle..."
sleep 2

echo "Checking backend health: http://127.0.0.1:8000/"
curl -sS http://127.0.0.1:8000/ || echo "Backend check failed"

echo "Checking frontend HTTP response (HEAD): http://127.0.0.1:3000/"
curl -sS -I http://127.0.0.1:3000/ | sed -n '1,5p' || echo "Frontend check failed"

echo "Logs: backend -> $ROOT_DIR/backend.log, frontend -> $ROOT_DIR/frontend.log"

echo "Done."
