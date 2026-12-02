#!/usr/bin/env python3
"""
Gera cópias configuradas dos workflows (IDs, chat IDs e credenciais preenchidos)
em uma pasta fora do repositório, para importar na instância n8n.

Uso: python3 src/aplicar_config.py <pasta_saida> <planilha_id> <chat_id> \
        --cred httpHeaderAuth=ID:Nome --cred googlePalmApi=ID:Nome ...
"""
import argparse
import glob
import json
import os

RAIZ = os.path.join(os.path.dirname(__file__), "..")
TIPO_CRED = {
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
    ap.add_argument("saida")
    ap.add_argument("planilha_id")
    ap.add_argument("chat_id")
    ap.add_argument("--erro", default="", help="ID do workflow de erros")
    ap.add_argument("--cred", action="append", default=[])
    a = ap.parse_args()
    creds = {}
    for c in a.cred:
        tipo, resto = c.split("=", 1)
        cid, nome = resto.split(":", 1)
        creds[tipo] = {"id": cid, "name": nome}

    os.makedirs(a.saida, exist_ok=True)
    for arq in sorted(glob.glob(os.path.join(RAIZ, "workflows", "*.json"))):
        txt = open(arq, encoding="utf-8").read()
        txt = txt.replace("COLE_O_ID_DA_PLANILHA", a.planilha_id)
        txt = txt.replace("COLE_O_CHAT_ID_DO_GESTOR", a.chat_id)
        txt = txt.replace("COLE_O_CHAT_ID_DO_ADMIN", a.chat_id)
        txt = txt.replace("COLE_O_CHAT_ID", a.chat_id)
        w = json.loads(txt)
        if a.erro and not os.path.basename(arq).startswith("02"):
            w.setdefault("settings", {})["errorWorkflow"] = a.erro
        for n in w["nodes"]:
            t = TIPO_CRED.get(n["type"])
            if t and t in creds:
                if n["type"] == "n8n-nodes-base.webhook" and n["parameters"].get("authentication") != "headerAuth":
                    continue
                n["credentials"] = {t: creds[t]}
        dest = os.path.join(a.saida, os.path.basename(arq))
        json.dump(w, open(dest, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("ok", dest)


if __name__ == "__main__":
    main()
