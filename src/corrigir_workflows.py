#!/usr/bin/env python3
"""Correções pós-teste: modelo Gemini disponível e schema das colunas do Google Sheets."""
import glob, json, sys

MODELO = "models/gemini-3.5-flash-lite"

def schema(cols):
    return [{"id": c, "displayName": c, "required": False, "defaultMatch": False,
             "display": True, "type": "string", "canBeUsedToMatch": True, "removed": False} for c in cols]

def corrigir(caminho):
    w = json.load(open(caminho, encoding="utf-8"))
    n_mod = n_sch = 0
    for n in w["nodes"]:
        p = n["parameters"]
        if n["type"] == "@n8n/n8n-nodes-langchain.lmChatGoogleGemini":
            p["modelName"] = MODELO; n_mod += 1
        cols = p.get("columns")
        if n["type"] == "n8n-nodes-base.googleSheets" and isinstance(cols, dict) and cols.get("mappingMode") == "defineBelow":
            cols["schema"] = schema(list(cols["value"].keys()))
            cols.setdefault("attemptToConvertTypes", False)
            cols.setdefault("convertFieldsToString", False)
            n_sch += 1
    json.dump(w, open(caminho, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"{caminho}: modelo {n_mod}, schema {n_sch}")

for pasta in sys.argv[1:]:
    for f in sorted(glob.glob(pasta + "/*.json")):
        corrigir(f)
