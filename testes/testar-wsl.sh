#!/usr/bin/env bash
# WSL2: aponta para o n8n local (self-hosted/). Pega a chave do self-hosted/.env ou pede sem mostrar na tela.
# Para o n8n Cloud: N8N_URL="https://SEU.app.n8n.cloud/webhook/suporte/chamado" ./testes/testar-wsl.sh
# Uso: ./testes/testar-wsl.sh [numero]
set -euo pipefail
N8N_URL="${N8N_URL:-http://localhost:5678/webhook/suporte/chamado}"
ENV="$(dirname "$0")/../self-hosted/.env"
if [ -z "${API_KEY:-}" ] && [ -f "$ENV" ]; then API_KEY=$(grep -E '^WEBHOOK_API_KEY=' "$ENV" | cut -d= -f2-); fi
if [ -z "${API_KEY:-}" ]; then read -r -s -p "X-API-Key: " API_KEY; echo; fi
export N8N_URL API_KEY
exec "$(dirname "$0")/testar.sh" "${1:-}"
