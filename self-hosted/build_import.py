#!/usr/bin/env python3
"""
Builds, from .env and ../workflows/*.json, the files that import.sh
sends to the local n8n:
  import/credentials.json   (deleted right after the import)
  import/workflows/*.json

Differences from n8n Cloud:
  • Google Sheets uses a Service Account (googleApi credential) instead of OAuth;
  • the MCP clients reach the MCP server over the internal network (localhost:5678);
  • fixed workflow and credential IDs, so the references between them work.
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORKFLOWS = os.path.join(HERE, "..", "workflows")
OUTPUT = os.path.join(HERE, "import")

# Fixed workflow IDs (the same ones used on n8n Cloud)
WF_ID = {
    "00": "kFDHkdajFEpUQfDG",
    "01": "myAIjX0quV3ZZZ0F",
    "02": "3EF8eORVqmX8byF8",
    "03": "PLlkE70cOKitffg1",
    "04": "4pV1NxnT8lU7eMt2",
    "05": "hYEk7IbOHqsgATsw",
}

# Fixed credential IDs and names
CRED = {
    "webhook": {"id": "obsCredWebhook01", "name": "Webhook X-API-Key", "type": "httpHeaderAuth"},
    "mcp": {"id": "obsCredMcpAuth01", "name": "MCP Auth", "type": "httpHeaderAuth"},
    "gemini": {"id": "obsCredGemini001", "name": "Google Gemini API", "type": "googlePalmApi"},
    "supabase": {"id": "obsCredSupabase1", "name": "Supabase", "type": "supabaseApi"},
    "sheets": {"id": "obsCredGoogleSA1", "name": "Google Sheets (service account)", "type": "googleApi"},
    "telegram": {"id": "obsCredTelegram1", "name": "Telegram Bot", "type": "telegramApi"},
}

MCP_INTERNAL = "http://localhost:5678/mcp/observability"


def read_env():
    path = os.path.join(HERE, ".env")
    if not os.path.exists(path):
        sys.exit(".env file not found. Run: cp .env.example .env")
    env = {}
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    missing = [k for k in ("GEMINI_API_KEY", "SUPABASE_URL", "SUPABASE_SECRET_KEY", "TELEGRAM_BOT_TOKEN",
                           "WEBHOOK_API_KEY", "MCP_API_KEY", "SPREADSHEET_ID", "TELEGRAM_CHAT_ID") if not env.get(k)]
    if missing:
        sys.exit("Fill in .env: " + ", ".join(missing) + "\n(WEBHOOK_API_KEY and MCP_API_KEY are created by ./start.sh)")
    return env


def read_service_account(env):
    path = os.path.join(HERE, env.get("GOOGLE_SERVICE_ACCOUNT_JSON") or "service-account.json")
    if not os.path.exists(path):
        sys.exit(f"Google service account file not found: {path}")
    sa = json.load(open(path, encoding="utf-8"))
    return sa["client_email"], sa["private_key"]


def credentials(env):
    email, key = read_service_account(env)
    data = {
        "webhook": {"name": "X-API-Key", "value": env["WEBHOOK_API_KEY"]},
        "mcp": {"name": "Authorization", "value": "Bearer " + env["MCP_API_KEY"]},
        "gemini": {"host": "https://generativelanguage.googleapis.com", "apiKey": env["GEMINI_API_KEY"]},
        "supabase": {"host": env["SUPABASE_URL"].rstrip("/"), "serviceRole": env["SUPABASE_SECRET_KEY"]},
        "sheets": {"region": "global", "email": email, "privateKey": key, "inpersonate": False, "httpNode": False},
        "telegram": {"accessToken": env["TELEGRAM_BOT_TOKEN"], "baseUrl": "https://api.telegram.org"},
    }
    return [dict(CRED[k], data=data[k]) for k in CRED], email


def ref(key):
    c = CRED[key]
    return {c["type"]: {"id": c["id"], "name": c["name"]}}


def configure(path, env):
    prefix = os.path.basename(path)[:2]
    txt = open(path, encoding="utf-8").read()
    for marker, value in [("PASTE_SPREADSHEET_ID", env["SPREADSHEET_ID"]),
                          ("PASTE_MANAGER_CHAT_ID", env["TELEGRAM_CHAT_ID"]),
                          ("PASTE_ADMIN_CHAT_ID", env["TELEGRAM_CHAT_ID"]),
                          ("PASTE_CHAT_ID", env["TELEGRAM_CHAT_ID"])]:
        txt = txt.replace(marker, value)
    w = json.loads(txt)
    w["id"] = WF_ID[prefix]
    w["active"] = False
    w.setdefault("settings", {})
    if prefix != "02":
        w["settings"]["errorWorkflow"] = WF_ID["02"]

    for n in w["nodes"]:
        t, p = n["type"], n["parameters"]
        if t == "n8n-nodes-base.webhook" and p.get("authentication") == "headerAuth":
            n["credentials"] = ref("webhook")
        elif t in ("@n8n/n8n-nodes-langchain.mcpTrigger", "@n8n/n8n-nodes-langchain.mcpClientTool"):
            n["credentials"] = ref("mcp")
            if t.endswith("mcpClientTool"):
                p["endpointUrl"] = MCP_INTERNAL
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
            p["workflowId"] = {"__rl": True, "mode": "id", "value": WF_ID["05"]}

    dest = os.path.join(OUTPUT, "workflows", os.path.basename(path))
    json.dump(w, open(dest, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("  workflow", os.path.basename(path))


def main():
    env = read_env()
    os.makedirs(os.path.join(OUTPUT, "workflows"), exist_ok=True)
    creds, sa_email = credentials(env)
    path = os.path.join(OUTPUT, "credentials.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(creds, f, ensure_ascii=False, indent=2)
    os.chmod(path, 0o600)
    print(f"  {len(creds)} credentials prepared")
    for wf in sorted(glob.glob(os.path.join(WORKFLOWS, "*.json"))):
        configure(wf, env)
    print(f"\nRemember: the spreadsheet must be shared (Editor) with\n  {sa_email}\n")


if __name__ == "__main__":
    main()
