#!/usr/bin/env bash
# WSL2: targets the local n8n (self-hosted/). Reads the key from self-hosted/.env or asks for it without echoing.
# For n8n Cloud: N8N_URL="https://YOURS.app.n8n.cloud/webhook/support/ticket" ./tests/test-wsl.sh
# Usage: ./tests/test-wsl.sh [number]
set -euo pipefail
N8N_URL="${N8N_URL:-http://localhost:5678/webhook/support/ticket}"
ENV="$(dirname "$0")/../self-hosted/.env"
if [ -z "${API_KEY:-}" ] && [ -f "$ENV" ]; then API_KEY=$(grep -E '^WEBHOOK_API_KEY=' "$ENV" | cut -d= -f2-); fi
if [ -z "${API_KEY:-}" ]; then read -r -s -p "X-API-Key: " API_KEY; echo; fi
export N8N_URL API_KEY
exec "$(dirname "$0")/test.sh" "${1:-}"
