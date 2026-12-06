#!/usr/bin/env bash
# Print what this machine has, so a red check is quick to diagnose.
# Never prints .env values, only which keys are set.
line() { printf "  %-14s %s\n" "$1" "$2"; }

echo "Workshop branch: $(git rev-parse --abbrev-ref HEAD 2>/dev/null) (workshop $WORKSHOP)"
line "OS" "$(uname -s) $(uname -r) $(uname -m)"
if grep -qi microsoft /proc/version 2>/dev/null; then line "WSL" "yes"; fi
line "HW mode" "$HW_MODE ($HW_REASON)"
line "LLM mode" "$LLM"
if command -v nvidia-smi >/dev/null 2>&1; then
  line "GPU" "$(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader 2>/dev/null | head -n 1)"
else
  line "GPU" "none (no nvidia-smi)"
fi
line "uv" "$(uv --version 2>/dev/null || echo 'MISSING: curl -LsSf https://astral.sh/uv/install.sh | sh')"
line "Python" "$(uv run --no-sync python -c 'import sys; print(sys.version.split()[0], sys.executable)' 2>/dev/null || echo 'no project env yet: make setup')"
if command -v docker >/dev/null 2>&1; then
  server=$(docker version --format '{{.Server.Version}}' 2>/dev/null)
  line "Docker" "${server:-installed, daemon not running}"
  line "Compose" "$(docker compose version --short 2>/dev/null || echo 'missing (need Compose v2)')"
else
  line "Docker" "not installed"
fi
line "Disk free" "$(df -h . | awk 'NR==2 {print $4 " free on " $6}')"
if [ -f .env ]; then
  set_keys=""; empty_keys=""
  while IFS= read -r l; do
    case "$l" in ''|'#'*) continue ;; esac
    key="${l%%=*}"; key="$(echo "$key" | tr -d ' ')"; val="${l#*=}"; val="$(echo "$val" | tr -d ' "')"
    case "$key" in *[!A-Za-z0-9_]*|'') continue ;; esac
    if [ -n "$val" ]; then set_keys="$set_keys $key"; else empty_keys="$empty_keys $key"; fi
  done < .env
  line ".env set" "${set_keys:- none}"
  line ".env empty" "${empty_keys:- none}"
else
  line ".env" "missing: make setup creates it from .env.example"
fi
