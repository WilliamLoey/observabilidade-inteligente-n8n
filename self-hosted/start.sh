#!/usr/bin/env bash
# Starts the local n8n + public tunnel and prints the URLs.
set -euo pipefail
cd "$(dirname "$0")"

[ -f .env ] || { echo "Create the .env first:  cp .env.example .env  and fill in the keys."; exit 1; }

generate() { head -c 32 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 40; }
set_env() {  # set_env KEY VALUE  -> writes/updates it in .env
  if grep -q "^$1=" .env; then sed -i "s|^$1=.*|$1=$2|" .env; else echo "$1=$2" >> .env; fi
}
for v in WEBHOOK_API_KEY MCP_API_KEY N8N_ENCRYPTION_KEY; do
  current=$(grep -E "^$v=" .env | cut -d= -f2- || true)
  [ -n "$current" ] || { set_env "$v" "$(generate)"; echo "• $v generated in .env"; }
done

echo "• Starting the tunnel..."
docker compose up -d --remove-orphans tunnel >/dev/null
URL=""
for _ in $(seq 1 30); do
  URL=$(docker compose logs tunnel 2>&1 | grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' | tail -1 || true)
  [ -n "$URL" ] && break; sleep 2
done
[ -n "$URL" ] || { echo "Could not get the tunnel URL. See: docker compose logs tunnel"; exit 1; }
set_env PUBLIC_URL "$URL"

echo "• Starting n8n with the public URL $URL ..."
docker compose up -d --force-recreate n8n >/dev/null
for _ in $(seq 1 40); do
  curl -sf http://localhost:5678/healthz >/dev/null 2>&1 && break; sleep 2
done

# Telegram keeps the bot's old address. Republishing workflow 04 makes n8n register the new one.
N8N_KEY=$(grep -E '^N8N_API_KEY=' .env | cut -d= -f2- || true)
if [ -n "$N8N_KEY" ]; then
  for _ in $(seq 1 15); do
    curl -sf -H "X-N8N-API-KEY: $N8N_KEY" http://localhost:5678/api/v1/workflows/4pV1NxnT8lU7eMt2 >/dev/null 2>&1 && break; sleep 2
  done
  curl -s -o /dev/null -X POST -H "X-N8N-API-KEY: $N8N_KEY" http://localhost:5678/api/v1/workflows/4pV1NxnT8lU7eMt2/deactivate
  sleep 1
  if curl -sf -o /dev/null -X POST -H "X-N8N-API-KEY: $N8N_KEY" http://localhost:5678/api/v1/workflows/4pV1NxnT8lU7eMt2/activate; then
    echo "• Telegram bot re-registered with the new URL"
  else
    echo "⚠️  Could not republish the bot (04). Open it in the editor and click Unpublish → Publish."
  fi
else
  echo "⚠️  No N8N_API_KEY in .env: open workflow 04 in the editor and click Unpublish → Publish"
  echo "    so Telegram starts using the new URL (see self-hosted/README.md)."
fi

cat <<MSG

✅ n8n running
   Editor (only on your computer):  http://localhost:5678
   Public URL (Telegram, MCP):      $URL
   Triage webhook:                  $URL/webhook/support/ticket
   MCP server:                      $URL/mcp/observability

The public URL changes every time the tunnel restarts (e.g. after rebooting the computer).
Always run ./start.sh after a reboot.
MSG
