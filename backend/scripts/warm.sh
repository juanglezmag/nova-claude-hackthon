#!/usr/bin/env bash
# Warms the pair cache: one run per seeded attendee against a running API, so the demo loads instantly.
# Runs without the Nova search (with_nova=0). A run that ends with errors counts as failed.
# Usage: bash backend/scripts/warm.sh [base_url [id ...]]     (default http://localhost:8000). Needs ADMIN_TOKEN in the environment (never printed; sent to curl on stdin).
# Without ids it walks /event/attendees and skips source=="live"; with ids it warms only those.
# Each line shows the run's matches. For the demo, a saved pair replays at REPLAY_TURN_DELAY_MS per turn (set it on the
# API, in ms; empty or 0 means instant): about 600 looks like a live chat, 0 for tests.
# Run it before the demo opens, not during: a visitor joining a seeded person's run in flight gets no Nova outside.
# Deliberately no `set -e`: one bad call must not cut the summary.
BASE="${1:-http://localhost:8000}"
BASE="${BASE%/}"
[ $# -gt 0 ] && shift
MAX_WAIT="${WARM_MAX_WAIT_S:-300}"

field() { python3 -c 'import json,sys
try:
    d = json.load(sys.stdin)
    print(" ".join(str(d.get(k, "")) for k in sys.argv[1:]))
except Exception:
    pass' "$@"; }

if [ $# -gt 0 ]; then
  ids="$*"
else
  list=$(curl -fsS "$BASE/event/attendees") || { echo "cannot read $BASE/event/attendees" >&2; exit 1; }
  ids=$(printf '%s' "$list" | python3 -c 'import json,sys; print("\n".join(p["id"] for p in json.load(sys.stdin) if p.get("source") != "live"))' 2>/dev/null)
  [ -n "$ids" ] || { echo "no seeded attendees at $BASE (is /ready true?)" >&2; exit 1; }
fi

[ -n "${ADMIN_TOKEN:-}" ] || { echo "set ADMIN_TOKEN (the organiser's token): seeded attendees have no edit token" >&2; exit 1; }
n=0; failed=0
for pid in $ids; do
  n=$((n + 1))
  # Seeded attendees have no edit token: the organiser's ADMIN_TOKEN (from the environment, never printed) starts their runs.
  resp=$(printf 'header = "Authorization: Bearer %s"\n' "$ADMIN_TOKEN" | curl -sS -K - -X POST "$BASE/profiles/$pid/runs?with_nova=0")
  rid=$(printf '%s' "$resp" | field run_id)
  if [ -z "$rid" ]; then echo "FAIL $pid: no run ($resp)" >&2; failed=$((failed + 1)); continue; fi
  start=$(date +%s); status=""; errs=""; ms=""; bad=0
  while :; do
    out=$(curl -fsS "$BASE/runs/$rid" | field status errors duration_ms conversations matches)
    if [ -z "$out" ]; then
      bad=$((bad + 1))                                   # a failed poll is counted, not fatal
      [ "$bad" -ge 5 ] && { status="unreachable"; break; }
    else
      set -- $out; status=$1; errs=$2; ms=$3; convs=$4; nm=$5
      [ "$status" != "running" ] && break
    fi
    [ $(( $(date +%s) - start )) -ge "$MAX_WAIT" ] && { status="timeout"; break; }
    sleep 1
  done
  if [ "$status" = "done" ] && [ "${errs:-0}" = "0" ] && [ "${convs:-0}" != "0" ]; then
    echo "ok   $pid $rid ${ms}ms matches=${nm:-?}"
  else
    echo "FAIL $pid $rid status=$status errors=${errs:-?} conversations=${convs:-?}" >&2; failed=$((failed + 1))
  fi
done
echo "warmed $((n - failed)) of $n"
[ "$failed" -eq 0 ]
