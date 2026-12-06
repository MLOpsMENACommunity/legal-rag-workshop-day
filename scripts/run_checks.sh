#!/usr/bin/env bash
# Run each check target (chk-<name>) and print one green/red line per check.
# Usage: scripts/run_checks.sh "<make command>" name...
#
# A check prints one line on success. On failure its last line is "FIX: <hint>".
# A line starting with "WARN:" is shown in yellow and does not turn the run red.
make_cmd="$1"; shift

if [ -t 1 ]; then G=$'\033[32m'; R=$'\033[31m'; Y=$'\033[33m'; N=$'\033[0m'; else G=; R=; Y=; N=; fi

total=0; green=0; red=""
for name in "$@"; do
  total=$((total + 1))
  out=$($make_cmd "chk-$name" 2>&1)
  rc=$?
  last=$(printf '%s\n' "$out" | grep -v -E '^(make(\[[0-9]+\])?: |[[:space:]]*$)' | tail -n 1)
  if [ $rc -eq 0 ]; then
    green=$((green + 1))
    case "$last" in
      WARN:*) printf "  ${Y}!${N} %-12s %s\n" "$name" "${last#WARN: }" ;;
      *) printf "  ${G}✔${N} %-12s %s\n" "$name" "$last" ;;
    esac
  else
    red="$red $name"
    printf "  ${R}✘${N} %-12s %s\n" "$name" "${last:-failed}"
  fi
done

echo
if [ -z "$red" ]; then
  echo "${G}${green}/${total} green${N}"
else
  echo "${R}${green}/${total} green. Red:${red}${N}"
  echo "Fix the red lines from the top (each FIX: line says how), then run make check again."
  exit 1
fi
