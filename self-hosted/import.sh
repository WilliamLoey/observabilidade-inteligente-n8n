#!/usr/bin/env bash
# Imports the credentials (from .env) and the 6 workflows into the local n8n.
set -euo pipefail
cd "$(dirname "$0")"
command -v python3 >/dev/null || { echo "Install python3: sudo apt install -y python3"; exit 1; }

python3 build_import.py

docker compose cp import n8n:/tmp/ >/dev/null
docker compose exec -T n8n n8n import:credentials --input=/tmp/import/credentials.json
docker compose exec -T n8n n8n import:workflow --separate --input=/tmp/import/workflows
docker compose exec -T -u root n8n rm -rf /tmp/import
rm -f import/credentials.json

echo
echo "✅ Imported. Now publish the workflows in the editor (http://localhost:5678),"
echo "   in this order: 02, 05, 03, 04, 01  (Publish button on each; 00 stays unpublished)."
echo "   Then restart so the bot registers the URL:  ./start.sh"
