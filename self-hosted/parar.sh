#!/usr/bin/env bash
# Para o n8n e o túnel (os dados ficam salvos no volume n8n_data).
cd "$(dirname "$0")" && docker compose down
