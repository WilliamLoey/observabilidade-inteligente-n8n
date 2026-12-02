#!/usr/bin/env bash
# Importa as credenciais (do .env) e os 6 workflows para o n8n local.
set -euo pipefail
cd "$(dirname "$0")"
command -v python3 >/dev/null || { echo "Instale o python3: sudo apt install -y python3"; exit 1; }

python3 gerar_importacao.py

docker compose cp importar n8n:/tmp/ >/dev/null
docker compose exec -T n8n n8n import:credentials --input=/tmp/importar/credenciais.json
docker compose exec -T n8n n8n import:workflow --separate --input=/tmp/importar/workflows
docker compose exec -T -u root n8n rm -rf /tmp/importar
rm -f importar/credenciais.json

echo
echo "✅ Importado. Agora publique os workflows no editor (http://localhost:5678),"
echo "   nesta ordem: 02, 05, 03, 04, 01  (botão Publish em cada um; o 00 fica despublicado)."
echo "   Depois reinicie para o bot registrar a URL:  ./iniciar.sh"
