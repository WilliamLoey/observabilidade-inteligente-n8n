#!/usr/bin/env python3
"""
Writes configured copies of the workflows (IDs, chat IDs and credentials filled in)
to a folder outside the repository, to import into the n8n instance.

Usage: python3 src/apply_config.py <output_folder> <spreadsheet_id> <chat_id> \
        --cred httpHeaderAuth=ID:Name --cred googlePalmApi=ID:Name ...
"""
import argparse
import glob
import json
import os

ROOT = os.path.join(os.path.dirname(__file__), "..")
CRED_TYPE = {
    "n8n-nodes-base.webhook": "httpHeaderAuth",
    "@n8n/n8n-nodes-langchain.mcpTrigger": "httpHeaderAuth",
    "@n8n/n8n-nodes-langchain.mcpClientTool": "httpHeaderAuth",
    "@n8n/n8n-nodes-langchain.lmChatGoogleGemini": "googlePalmApi",
    "@n8n/n8n-nodes-langchain.embeddingsGoogleGemini": "googlePalmApi",
    "@n8n/n8n-nodes-langchain.vectorStoreSupabase": "supabaseApi",
    "n8n-nodes-base.supabase": "supabaseApi",
    "n8n-nodes-base.googleSheets": "googleSheetsOAuth2Api",
    "n8n-nodes-base.googleSheetsTool": "googleSheetsOAuth2Api",
    "n8n-nodes-base.telegram": "telegramApi",
    "n8n-nodes-base.telegramTrigger": "telegramApi",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("output")
    ap.add_argument("spreadsheet_id")
    ap.add_argument("chat_id")
    ap.add_argument("--error", default="", help="ID of the error workflow")
    ap.add_argument("--cred", action="append", default=[])
    a = ap.parse_args()
    creds = {}
    for c in a.cred:
        type_, rest = c.split("=", 1)
        cid, name = rest.split(":", 1)
        creds[type_] = {"id": cid, "name": name}

    os.makedirs(a.output, exist_ok=True)
    for path in sorted(glob.glob(os.path.join(ROOT, "workflows", "*.json"))):
        txt = open(path, encoding="utf-8").read()
        txt = txt.replace("PASTE_SPREADSHEET_ID", a.spreadsheet_id)
        txt = txt.replace("PASTE_MANAGER_CHAT_ID", a.chat_id)
        txt = txt.replace("PASTE_ADMIN_CHAT_ID", a.chat_id)
        txt = txt.replace("PASTE_CHAT_ID", a.chat_id)
        w = json.loads(txt)
        if a.error and not os.path.basename(path).startswith("02"):
            w.setdefault("settings", {})["errorWorkflow"] = a.error
        for n in w["nodes"]:
            t = CRED_TYPE.get(n["type"])
            if t and t in creds:
                if n["type"] == "n8n-nodes-base.webhook" and n["parameters"].get("authentication") != "headerAuth":
                    continue
                n["credentials"] = {t: creds[t]}
        dest = os.path.join(a.output, os.path.basename(path))
        json.dump(w, open(dest, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("ok", dest)


if __name__ == "__main__":
    main()
