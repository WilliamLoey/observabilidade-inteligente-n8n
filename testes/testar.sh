#!/usr/bin/env bash
# Envia os cenários de teste ao webhook de triagem.
# Uso: N8N_URL="https://SEU-N8N/webhook/suporte/chamado" API_KEY="sua-chave" ./testes/testar.sh [numero]
set -euo pipefail
: "${N8N_URL:?defina N8N_URL}"; : "${API_KEY:?defina API_KEY}"
DIR="$(cd "$(dirname "$0")" && pwd)/cenarios"
for f in "$DIR"/${1:-*}*.json; do
  echo "=== $(basename "$f")"
  curl -sS -w '\nHTTP %{http_code} em %{time_total}s\n' -X POST "$N8N_URL" \
    -H "Content-Type: application/json" -H "X-API-Key: $API_KEY" --data-binary @"$f"
  echo; sleep 3
done
