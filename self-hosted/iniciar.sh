#!/usr/bin/env bash
# Sobe o n8n local + túnel público e mostra as URLs.
set -euo pipefail
cd "$(dirname "$0")"

[ -f .env ] || { echo "Crie o .env primeiro:  cp .env.exemplo .env  e preencha as chaves."; exit 1; }

gerar() { head -c 32 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 40; }
definir() {  # definir CHAVE VALOR  -> grava/atualiza no .env
  if grep -q "^$1=" .env; then sed -i "s|^$1=.*|$1=$2|" .env; else echo "$1=$2" >> .env; fi
}
for v in WEBHOOK_API_KEY MCP_API_KEY N8N_ENCRYPTION_KEY; do
  atual=$(grep -E "^$v=" .env | cut -d= -f2- || true)
  [ -n "$atual" ] || { definir "$v" "$(gerar)"; echo "• $v gerada no .env"; }
done

echo "• Subindo o túnel..."
docker compose up -d tunel >/dev/null
URL=""
for _ in $(seq 1 30); do
  URL=$(docker compose logs tunel 2>&1 | grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' | tail -1 || true)
  [ -n "$URL" ] && break; sleep 2
done
[ -n "$URL" ] || { echo "Não consegui obter a URL do túnel. Veja: docker compose logs tunel"; exit 1; }
definir PUBLIC_URL "$URL"

echo "• Subindo o n8n com a URL pública $URL ..."
docker compose up -d --force-recreate n8n >/dev/null
for _ in $(seq 1 40); do
  curl -sf http://localhost:5678/healthz >/dev/null 2>&1 && break; sleep 2
done

# O Telegram guarda o endereço antigo do bot. Republicar o workflow 04 faz o n8n registrar o novo.
API_KEY_N8N=$(grep -E '^N8N_API_KEY=' .env | cut -d= -f2- || true)
if [ -n "$API_KEY_N8N" ]; then
  for _ in $(seq 1 15); do
    curl -sf -H "X-N8N-API-KEY: $API_KEY_N8N" http://localhost:5678/api/v1/workflows/4pV1NxnT8lU7eMt2 >/dev/null 2>&1 && break; sleep 2
  done
  curl -s -o /dev/null -X POST -H "X-N8N-API-KEY: $API_KEY_N8N" http://localhost:5678/api/v1/workflows/4pV1NxnT8lU7eMt2/deactivate
  sleep 1
  if curl -sf -o /dev/null -X POST -H "X-N8N-API-KEY: $API_KEY_N8N" http://localhost:5678/api/v1/workflows/4pV1NxnT8lU7eMt2/activate; then
    echo "• Bot do Telegram re-registrado com a nova URL"
  else
    echo "⚠️  Não consegui republicar o bot (04). Abra-o no editor e clique em Unpublish → Publish."
  fi
else
  echo "⚠️  Sem N8N_API_KEY no .env: abra o workflow 04 no editor e clique em Unpublish → Publish"
  echo "    para o Telegram passar a usar a nova URL (veja self-hosted/LEIA-ME.md)."
fi

cat <<MSG

✅ n8n rodando
   Editor (só no seu computador):  http://localhost:5678
   URL pública (Telegram, MCP):    $URL
   Webhook de triagem:             $URL/webhook/suporte/chamado
   Servidor MCP:                   $URL/mcp/observabilidade

A URL pública muda a cada vez que o túnel é reiniciado (ex.: ao religar o computador).
Rode sempre ./iniciar.sh depois de religar.
MSG
