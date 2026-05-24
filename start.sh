#!/usr/bin/env bash
# Start EpisodicRAG — backend (uvicorn :8000) + frontend (streamlit :8501)

set -e

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

# ── Colours ───────────────────────────────────────────────────────────────────
PURPLE='\033[0;35m'; TEAL='\033[0;36m'; RED='\033[0;31m'
GREEN='\033[0;32m'; GREY='\033[0;90m'; RESET='\033[0m'; BOLD='\033[1m'

log()  { echo -e "${GREY}[$(date +%H:%M:%S)]${RESET} $*"; }
ok()   { echo -e "${GREEN}✔${RESET}  $*"; }
err()  { echo -e "${RED}✖${RESET}  $*"; }
info() { echo -e "${PURPLE}▸${RESET}  $*"; }

# ── Banner ────────────────────────────────────────────────────────────────────
echo ""
echo -e "${BOLD}${PURPLE}  🧠 EpisodicRAG${RESET}"
echo -e "${GREY}  Temporal Semantic Memory — starting services...${RESET}"
echo ""

# ── Checks ────────────────────────────────────────────────────────────────────
if [ ! -f "$ROOT/.env" ]; then
  err ".env not found — copy .env.example and fill in your credentials."
  exit 1
fi

if [ ! -d "$ROOT/.venv" ]; then
  err ".venv not found — run: python -m venv .venv && pip install -r requirements.txt"
  exit 1
fi

source "$ROOT/.venv/bin/activate"

# Free ports if something is already running there
for PORT in 8000 8501; do
  PID=$(lsof -ti ":$PORT" 2>/dev/null || true)
  if [ -n "$PID" ]; then
    log "Port $PORT in use (PID $PID) — killing..."
    kill -9 $PID 2>/dev/null || true
    sleep 0.5
  fi
done

# ── Start backend ─────────────────────────────────────────────────────────────
info "Starting backend   →  http://localhost:8000"
uvicorn backend.main:app --port 8000 --host 0.0.0.0 \
  > "$ROOT/logs/backend.log" 2>&1 &
BACKEND_PID=$!

# ── Start frontend ────────────────────────────────────────────────────────────
info "Starting frontend  →  http://localhost:8501"
mkdir -p "$ROOT/logs"
cd "$ROOT/frontend"
streamlit run app.py \
  --server.port 8501 \
  --server.address 0.0.0.0 \
  --server.headless true \
  --browser.gatherUsageStats false \
  > "$ROOT/logs/frontend.log" 2>&1 &
FRONTEND_PID=$!
cd "$ROOT"

# ── Wait for both to be ready ─────────────────────────────────────────────────
echo ""
log "Waiting for services to come up..."

READY_BACKEND=0
READY_FRONTEND=0
ATTEMPTS=0
MAX=30   # 15 seconds

while [ $ATTEMPTS -lt $MAX ]; do
  sleep 0.5
  ATTEMPTS=$((ATTEMPTS + 1))

  if [ $READY_BACKEND -eq 0 ] && curl -sf http://localhost:8000/health > /dev/null 2>&1; then
    ok "Backend  ready  →  http://localhost:8000"
    ok "API docs        →  http://localhost:8000/docs"
    READY_BACKEND=1
  fi

  if [ $READY_FRONTEND -eq 0 ] && curl -sf http://localhost:8501 > /dev/null 2>&1; then
    ok "Frontend ready  →  http://localhost:8501"
    READY_FRONTEND=1
  fi

  if [ $READY_BACKEND -eq 1 ] && [ $READY_FRONTEND -eq 1 ]; then
    break
  fi
done

echo ""
if [ $READY_BACKEND -eq 0 ]; then
  err "Backend didn't start in time. Check logs/backend.log"
fi
if [ $READY_FRONTEND -eq 0 ]; then
  err "Frontend didn't start in time. Check logs/frontend.log"
fi

if [ $READY_BACKEND -eq 1 ] && [ $READY_FRONTEND -eq 1 ]; then
  echo -e "${BOLD}${GREEN}  All systems go.${RESET}"
fi

echo ""
echo -e "${GREY}  Logs → logs/backend.log   logs/frontend.log${RESET}"
echo -e "${GREY}  Press Ctrl+C to stop both servers.${RESET}"
echo ""

# ── Trap Ctrl+C — kill both ───────────────────────────────────────────────────
cleanup() {
  echo ""
  log "Shutting down..."
  kill $BACKEND_PID  2>/dev/null || true
  kill $FRONTEND_PID 2>/dev/null || true
  wait $BACKEND_PID  2>/dev/null || true
  wait $FRONTEND_PID 2>/dev/null || true
  ok "Stopped."
  exit 0
}
trap cleanup SIGINT SIGTERM

# Keep running so logs stay tailable and Ctrl+C works
wait
