#!/usr/bin/env bash
# Stops n8n and the tunnel (data stays in the n8n_data volume).
cd "$(dirname "$0")" && docker compose down --remove-orphans
