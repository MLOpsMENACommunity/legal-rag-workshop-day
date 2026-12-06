#!/usr/bin/env bash
# Run the Workshop 2-3 API (uvicorn, on this machine) in the background.
#   scripts/api.sh start|stop|status|wait
# Logs go to logs/api.log. The models load at startup, so `start` waits until it answers.
PORT="${API_PORT:-4000}"
PID_FILE=".api.pid"
URL="http://localhost:$PORT"
mkdir -p logs

running() { [ -f "$PID_FILE" ] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; }

wait_up() {  # any HTTP answer means uvicorn is up (/health is 503 until the index exists)
  local i
  for i in $(seq 1 "${API_WAIT_SECONDS:-900}"); do
    if curl -s -o /dev/null "$URL/openapi.json"; then echo "API up on $URL (took ${i}s)"; return 0; fi
    running || { echo "API exited during startup, last log lines:"; tail -n 20 logs/api.log; return 1; }
    sleep 1
  done
  echo "API did not answer on $URL after ${API_WAIT_SECONDS:-900}s; see logs/api.log"; return 1
}

case "${1:-}" in
  start)
    if running; then echo "API already running (pid $(cat "$PID_FILE")) on $URL"; exit 0; fi
    nohup uv run --no-sync uvicorn main:app --host 127.0.0.1 --port "$PORT" > logs/api.log 2>&1 &
    echo $! > "$PID_FILE"
    echo "starting API (pid $!), loading models, log: logs/api.log"
    wait_up ;;
  stop)
    if running; then kill "$(cat "$PID_FILE")" && echo "API stopped"; else echo "API not running"; fi
    rm -f "$PID_FILE" ;;
  status)
    if running; then echo "API running (pid $(cat "$PID_FILE")) on $URL"; else echo "API not running"; exit 1; fi ;;
  wait) wait_up ;;
  *) echo "usage: $0 start|stop|status|wait"; exit 2 ;;
esac
