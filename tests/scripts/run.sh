#!/usr/bin/env bash
# Runs every script that needs no pictures and prints one line each. Usage: tests/scripts/run.sh [path/to/blackfriday] [name ...]
here="$(cd "$(dirname "$0")" && pwd)"; game="${1:-$here/../../build/app/blackfriday}"; shift 2>/dev/null
[ -x "$game" ] || { echo "no program at $game (build it first: see tests/scripts/README.md)" >&2; exit 2; }
bad=0
for f in "$here"/*.txt; do
    n="$(basename "$f" .txt)"; [ $# -gt 0 ] && [[ " $* " != *" $n "* ]] && continue
    grep -qE '^[[:space:]]*(shot|measure|menu|click|point|text|film)\b' "$f" && continue
    if out="$("$game" --script "$f" 2>&1)"; then echo "ok    $n   $(tail -1 <<<"$out" | sed 's/.*txt: //')"; else bad=$((bad + 1)); echo "FAIL  $n"; grep -E 'ERROR|crash|signal' <<<"$out" | head -8 | sed 's/^/        /'; fi
done
[ $bad = 0 ] && echo "all good" || { echo "$bad failed"; exit 1; }
