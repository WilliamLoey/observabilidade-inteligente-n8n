#!/usr/bin/env bash
# Sends the test scenarios to the triage webhook.
# Usage: N8N_URL="https://YOUR-N8N/webhook/support/ticket" API_KEY="your-key" ./tests/test.sh [number]
set -euo pipefail
: "${N8N_URL:?set N8N_URL}"; : "${API_KEY:?set API_KEY}"
DIR="$(cd "$(dirname "$0")" && pwd)/scenarios"
for f in "$DIR"/${1:-*}*.json; do
  echo "=== $(basename "$f")"
  curl -sS -w '\nHTTP %{http_code} in %{time_total}s\n' -X POST "$N8N_URL" \
    -H "Content-Type: application/json" -H "X-API-Key: $API_KEY" --data-binary @"$f"
  echo; sleep 3
done
