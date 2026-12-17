#!/usr/bin/env bash
set -euo pipefail
api=http://127.0.0.1:8080
for i in 1 2; do
  curl -fsS -d 'email=demo@example.invalid&coin=DEMO&pchange=25' "$api/sub"
done
poll() { docker compose run --rm -T --no-deps worker | grep -E '^(PRICE|ALERT) '; }
first=$(poll)
second=$(poll)
third=$(poll)
printf '%s\n' "$first" "$second" "$third"
[[ "$first" == 'PRICE DEMO value=100' ]]
[[ "$second" == $'PRICE DEMO value=125\nALERT DEMO change=25.00%' ]]
[[ "$third" == 'PRICE DEMO value=100' ]]
curl -fsS -d coin=DEMO "$api/history" | python3 -c '
import json, sys
assert [r["price"] for r in json.load(sys.stdin)] == ["100", "125", "100"]
'
