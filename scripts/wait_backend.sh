#!/usr/bin/env bash
# Wait until the Dockerised backend answers (it loads the models at startup).
# Usage: scripts/wait_backend.sh "<docker compose command>"
URL="${API_URL:-http://localhost:4000}"
compose="$1"
for i in $(seq 1 "${API_WAIT_SECONDS:-900}"); do
  if curl -s -o /dev/null "$URL/openapi.json"; then echo "backend up on $URL (waited ${i}s)"; exit 0; fi
  state=$($compose ps -a --format '{{.Service}} {{.State}}' 2>/dev/null | awk '$1 == "backend" {print $2}')
  if [ "$state" = "exited" ] || [ "$state" = "dead" ]; then
    echo "backend container $state, last log lines:"; $compose logs --tail 30 backend; exit 1
  fi
  sleep 1
done
echo "backend did not answer on $URL; see: $compose logs backend"; exit 1
