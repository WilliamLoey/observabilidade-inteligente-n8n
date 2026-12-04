#!/usr/bin/env python3
"""Post-test fixes: available Gemini model and Google Sheets column schema."""
import glob, json, sys

MODEL = "models/gemini-3.5-flash-lite"

def schema(cols):
    return [{"id": c, "displayName": c, "required": False, "defaultMatch": False,
             "display": True, "type": "string", "canBeUsedToMatch": True, "removed": False} for c in cols]

def fix(path):
    w = json.load(open(path, encoding="utf-8"))
    n_mod = n_sch = 0
    for n in w["nodes"]:
        p = n["parameters"]
        if n["type"] == "@n8n/n8n-nodes-langchain.lmChatGoogleGemini":
            p["modelName"] = MODEL; n_mod += 1
        cols = p.get("columns")
        if n["type"] == "n8n-nodes-base.googleSheets" and isinstance(cols, dict) and cols.get("mappingMode") == "defineBelow":
            cols["schema"] = schema(list(cols["value"].keys()))
            cols.setdefault("attemptToConvertTypes", False)
            cols.setdefault("convertFieldsToString", False)
            n_sch += 1
    json.dump(w, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"{path}: model {n_mod}, schema {n_sch}")

for folder in sys.argv[1:]:
    for f in sorted(glob.glob(folder + "/*.json")):
        fix(f)
