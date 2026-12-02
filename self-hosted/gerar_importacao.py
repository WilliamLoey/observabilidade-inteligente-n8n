#!/usr/bin/env python3
"""
Monta, a partir do .env e de ../workflows/*.json, os arquivos que o importar.sh
envia ao n8n local:
  importar/credenciais.json   (apagado logo após a importação)
  importar/workflows/*.json

Diferenças em relação ao n8n Cloud:
  • Google Sheets usa Conta de Serviço (credencial googleApi) em vez de OAuth;
  • os clientes MCP falam com o servidor MCP pela rede interna (localhost:5678);
  • IDs fixos de workflows e credenciais, para as referências entre eles funcionarem.
"""
import glob
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
WORKFLOWS = os.path.join(AQUI, "..", "workflows")
SAIDA = os.path.join(AQUI, "importar")

# IDs fixos dos workflows (os mesmos usados no n8n Cloud)
ID_WF = {
    "00": "kFDHkdajFEpUQfDG",
    "01": "myAIjX0quV3ZZZ0F",
    "02": "3EF8eORVqmX8byF8",
    "03": "PLlkE70cOKitffg1",
    "04": "4pV1NxnT8lU7eMt2",
    "05": "hYEk7IbOHqsgATsw",
}

# IDs e nomes fixos das credenciais
CRED = {
    "webhook": {"id": "obsCredWebhook01", "name": "Webhook X-API-Key", "type": "httpHeaderAuth"},
    "mcp": {"id": "obsCredMcpAuth01", "name": "MCP Auth", "type": "httpHeaderAuth"},
    "gemini": {"id": "obsCredGemini001", "name": "Google Gemini API", "type": "googlePalmApi"},
    "supabase": {"id": "obsCredSupabase1", "name": "Supabase", "type": "supabaseApi"},
    "sheets": {"id": "obsCredGoogleSA1", "name": "Google Sheets (conta de serviço)", "type": "googleApi"},
    "telegram": {"id": "obsCredTelegram1", "name": "Telegram Bot", "type": "telegramApi"},
}

MCP_INTERNO = "http://localhost:5678/mcp/observabilidade"


def ler_env():
    caminho = os.path.join(AQUI, ".env")
    if not os.path.exists(caminho):
        sys.exit("Arquivo .env não encontrado. Rode: cp .env.exemplo .env")
    env = {}
    for linha in open(caminho, encoding="utf-8"):
        linha = linha.strip()
        if linha and not linha.startswith("#") and "=" in linha:
            k, v = linha.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    faltando = [k for k in ("GEMINI_API_KEY", "SUPABASE_URL", "SUPABASE_SECRET_KEY", "TELEGRAM_BOT_TOKEN",
                            "WEBHOOK_API_KEY", "MCP_API_KEY", "PLANILHA_ID", "TELEGRAM_CHAT_ID") if not env.get(k)]
    if faltando:
        sys.exit("Preencha no .env: " + ", ".join(faltando) + "\n(WEBHOOK_API_KEY e MCP_API_KEY são criadas pelo ./iniciar.sh)")
    return env


def ler_conta_servico(env):
    arq = os.path.join(AQUI, env.get("GOOGLE_SERVICE_ACCOUNT_JSON") or "service-account.json")
    if not os.path.exists(arq):
        sys.exit(f"Arquivo da conta de serviço do Google não encontrado: {arq}")
    sa = json.load(open(arq, encoding="utf-8"))
    return sa["client_email"], sa["private_key"]


def credenciais(env):
    email, chave = ler_conta_servico(env)
    dados = {
        "webhook": {"name": "X-API-Key", "value": env["WEBHOOK_API_KEY"]},
        "mcp": {"name": "Authorization", "value": "Bearer " + env["MCP_API_KEY"]},
        "gemini": {"host": "https://generativelanguage.googleapis.com", "apiKey": env["GEMINI_API_KEY"]},
        "supabase": {"host": env["SUPABASE_URL"].rstrip("/"), "serviceRole": env["SUPABASE_SECRET_KEY"]},
        "sheets": {"region": "global", "email": email, "privateKey": chave, "inpersonate": False, "httpNode": False},
        "telegram": {"accessToken": env["TELEGRAM_BOT_TOKEN"], "baseUrl": "https://api.telegram.org"},
    }
    return [dict(CRED[k], data=dados[k]) for k in CRED], email


def ref(chave):
    c = CRED[chave]
    return {c["type"]: {"id": c["id"], "name": c["name"]}}


def configurar(arq, env):
    prefixo = os.path.basename(arq)[:2]
    txt = open(arq, encoding="utf-8").read()
    for marcador, valor in [("COLE_O_ID_DA_PLANILHA", env["PLANILHA_ID"]),
                            ("COLE_O_CHAT_ID_DO_GESTOR", env["TELEGRAM_CHAT_ID"]),
                            ("COLE_O_CHAT_ID_DO_ADMIN", env["TELEGRAM_CHAT_ID"]),
                            ("COLE_O_CHAT_ID", env["TELEGRAM_CHAT_ID"])]:
        txt = txt.replace(marcador, valor)
    w = json.loads(txt)
    w["id"] = ID_WF[prefixo]
    w["active"] = False
    w.setdefault("settings", {})
    if prefixo != "02":
        w["settings"]["errorWorkflow"] = ID_WF["02"]

    for n in w["nodes"]:
        t, p = n["type"], n["parameters"]
        if t == "n8n-nodes-base.webhook" and p.get("authentication") == "headerAuth":
            n["credentials"] = ref("webhook")
        elif t in ("@n8n/n8n-nodes-langchain.mcpTrigger", "@n8n/n8n-nodes-langchain.mcpClientTool"):
            n["credentials"] = ref("mcp")
            if t.endswith("mcpClientTool"):
                p["endpointUrl"] = MCP_INTERNO
        elif t in ("@n8n/n8n-nodes-langchain.lmChatGoogleGemini", "@n8n/n8n-nodes-langchain.embeddingsGoogleGemini"):
            n["credentials"] = ref("gemini")
        elif t in ("@n8n/n8n-nodes-langchain.vectorStoreSupabase", "n8n-nodes-base.supabase"):
            n["credentials"] = ref("supabase")
        elif t in ("n8n-nodes-base.googleSheets", "n8n-nodes-base.googleSheetsTool"):
            p["authentication"] = "serviceAccount"
            n["credentials"] = ref("sheets")
        elif t in ("n8n-nodes-base.telegram", "n8n-nodes-base.telegramTrigger"):
            n["credentials"] = ref("telegram")
        elif t == "@n8n/n8n-nodes-langchain.toolWorkflow":
            p["workflowId"] = {"__rl": True, "mode": "id", "value": ID_WF["05"]}

    destino = os.path.join(SAIDA, "workflows", os.path.basename(arq))
    json.dump(w, open(destino, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("  workflow", os.path.basename(arq))


def main():
    env = ler_env()
    os.makedirs(os.path.join(SAIDA, "workflows"), exist_ok=True)
    creds, email_sa = credenciais(env)
    caminho = os.path.join(SAIDA, "credenciais.json")
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(creds, f, ensure_ascii=False, indent=2)
    os.chmod(caminho, 0o600)
    print(f"  {len(creds)} credenciais preparadas")
    for arq in sorted(glob.glob(os.path.join(WORKFLOWS, "*.json"))):
        configurar(arq, env)
    print(f"\nLembre-se: a planilha precisa estar compartilhada (Editor) com\n  {email_sa}\n")


if __name__ == "__main__":
    main()
