#!/usr/bin/env bash
# The cumulative rule: branch N holds workshops 1..N and nothing from a later workshop.
#
#   scripts/check_scope.sh          this branch: every file is listed in WORKSHOP_FILES.md
#                                   under a workshop <= N, and nothing that workshop N-1
#                                   has was deleted here
#   scripts/check_scope.sh --all    every adjacent pair of origin/workshop-* branches:
#                                   git diff --name-status N N+1 has no deletions
#
# N is the highest make/wN.mk on the branch. Prints the offending files, exits 1.
set -u
cd "$(git rev-parse --show-toplevel)" || exit 1

BRANCHES="workshop-1-data workshop-2-rag workshop-3-evaluation workshop-4-serving workshop-5-observability"
branch_for() { local i=0 b; for b in $BRANCHES; do i=$((i + 1)); [ "$i" -eq "$1" ] && echo "$b"; done; }

fail=0

no_deletions() {  # $1 = older ref, $2 = newer ref
  local deleted
  deleted=$(git diff --name-status "$1" "$2" | awk -F'\t' '$1 == "D" {print $2}')
  if [ -n "$deleted" ]; then
    echo "✘ $2 deletes files that $1 has (merge $1 forward instead):"
    printf '    %s\n' $deleted
    fail=1
  else
    echo "✔ no deletions from $1 to $2"
  fi
}

ensure_ref() {  # fetch origin/<branch> if it is not here yet (CI checkouts are shallow on refs)
  git rev-parse --verify -q "origin/$1" >/dev/null || git fetch -q origin "$1:refs/remotes/origin/$1" 2>/dev/null
  git rev-parse --verify -q "origin/$1" >/dev/null
}

if [ "${1:-}" = "--all" ]; then
  prev=""
  for b in $BRANCHES; do
    ensure_ref "$b" || { echo "✘ origin/$b not found"; fail=1; continue; }
    [ -n "$prev" ] && no_deletions "origin/$prev" "origin/$b"
    prev="$b"
  done
  exit $fail
fi

n=$(ls make/w*.mk 2>/dev/null | sed -E 's|.*/w([0-9]+)\.mk|\1|' | sort -n | tail -n 1)
[ -n "$n" ] || { echo "✘ no make/wN.mk on this branch"; exit 1; }

set -f  # patterns below are matched with [[ ]], never expanded against the disk

# 1. Every tracked file is listed under a workshop <= N.
#    WORKSHOP_FILES.md: "## Workshop K" headings, then `patterns` in backticks (* and ** match /).
entries=""
section=0
while IFS= read -r line; do
  case "$line" in
    "## Workshop "*) section=$(echo "$line" | sed -E 's/^## Workshop ([0-9]+).*/\1/') ;;
    "- "*'`'*)
      [ "$section" -gt 0 ] || continue
      for p in $(echo "$line" | grep -o '`[^`]*`' | tr -d '`'); do
        entries="$entries$section $p"$'\n'
      done ;;
  esac
done < WORKSHOP_FILES.md

unlisted=""; too_early=""
while IFS= read -r f; do
  best=""
  while read -r k p; do
    [ -n "$p" ] || continue
    # shellcheck disable=SC2053  # the pattern is meant to glob
    if [[ "$f" == $p ]]; then
      if [ -z "$best" ] || [ "$k" -lt "$best" ]; then best="$k"; fi
    fi
  done <<< "$entries"
  if [ -z "$best" ]; then unlisted="$unlisted $f"
  elif [ "$best" -gt "$n" ]; then too_early="$too_early $f(w$best)"
  fi
done < <(git ls-files)

if [ -n "$unlisted" ]; then
  echo "✘ files not listed in WORKSHOP_FILES.md (add them under the workshop that introduces them):"
  printf '    %s\n' $unlisted
  fail=1
fi
if [ -n "$too_early" ]; then
  echo "✘ files from a later workshop on this workshop-$n branch:"
  printf '    %s\n' $too_early
  fail=1
fi
[ -z "$unlisted$too_early" ] && echo "✔ every file belongs to workshop <= $n"

# 2. Nothing the previous workshop branch has was deleted here.
if [ "$n" -gt 1 ]; then
  prev=$(branch_for $((n - 1)))
  if ensure_ref "$prev"; then
    no_deletions "origin/$prev" HEAD
  else
    echo "! origin/$prev not reachable, deletion check skipped"
  fi
fi

exit $fail
