#!/usr/bin/env python3
"""Builds spreadsheet-template.xlsx (import it into Google Sheets)."""
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = os.path.join(os.path.dirname(__file__), "..")
HEADER = PatternFill("solid", fgColor="1F3A5F")
WHITE = Font(color="FFFFFF", bold=True)

SHEETS = {
    "Tickets": [
        "ticket_id", "received_at", "channel", "name", "email", "city", "state", "message",
        "category", "priority", "sentiment", "confidence", "summary", "suggested_reply",
        "recommended_action", "sources", "docs_retrieved", "max_similarity", "no_context",
        "team", "status", "requires_review", "ai_status", "human_decision", "sla_hours",
        "sla_deadline", "root_cause", "applied_solution", "hash", "execution_id",
    ],
    "Execution_Log": [
        "timestamp", "execution_id", "ticket_id", "result", "category", "priority",
        "ai_status", "docs_retrieved", "no_context", "human_decision", "notification",
        "persistence", "duration_ms", "details",
    ],
    "Error_Log": ["timestamp", "workflow", "execution_id", "failed_node", "error_message", "execution_url"],
    "Bot_Queries": [
        "timestamp", "execution_id", "chat_id", "user", "question", "answer", "status",
        "tools_used", "sources", "no_context", "duration_ms",
    ],
}

README = [
    "Records spreadsheet – Smart Observability (n8n + RAG + MCP)",
    "",
    "How to use: import this file into Google Sheets (File → Import → Replace spreadsheet).",
    "Copy the spreadsheet ID (the part of the URL between /d/ and /edit) and paste it into the 'Config' node of workflows 00, 01, 02, 04 and 05 and into the tool nodes of workflow 03.",
    "",
    "Sheets:",
    "• Tickets – one record per triaged ticket (AI classification, sources consulted, human decision, root cause and solution).",
    "• Execution_Log – one row per triage flow execution, with the duration and status of each step.",
    "• Error_Log – filled in by the error workflow (02) when something breaks.",
    "• Bot_Queries – questions asked to the observability bot (04) and its answers.",
    "• Metrics – indicators computed by formulas (do not edit; just follow them).",
    "",
    "Fill in root_cause and applied_solution when closing a ticket (status = resolved):",
    "workflow 00 reads these records and adds them to the knowledge base.",
]

METRICS = [
    ("Indicator", "Value", "How it is computed"),
    ("Total executions", '=COUNTA(Execution_Log!A:A)-1', "rows in Execution_Log"),
    ("Tickets routed", '=COUNTIF(Execution_Log!D:D,"routed")', "result = routed"),
    ("Rejected (validation)", '=COUNTIF(Execution_Log!D:D,"rejected")', "result = rejected"),
    ("Duplicates ignored", '=COUNTIF(Execution_Log!D:D,"duplicate_ignored")', "result = duplicate_ignored"),
    ("Success rate", '=IFERROR((B3+B5)/B2,0)', "(routed + duplicates) / total"),
    ("AI fallback", '=COUNTIF(Execution_Log!G:G,"failed")', "ai_status = failed"),
    ("AI fallback rate", '=IFERROR(B7/B2,0)', "fallback / total"),
    ("No context in knowledge base", '=COUNTIF(Execution_Log!I:I,TRUE)', "no_context = TRUE"),
    ("Human review required", '=COUNTIF(Tickets!V:V,TRUE)', "requires_review = TRUE"),
    ("Human approvals", '=COUNTIF(Tickets!X:X,"approved")', "human_decision = approved"),
    ("Human rejections", '=COUNTIF(Tickets!X:X,"rejected")', "human_decision = rejected"),
    ("Average processing time (ms)", '=IFERROR(AVERAGE(Execution_Log!M:M),0)', "average of duration_ms"),
    ("Maximum time (ms)", '=IFERROR(MAX(Execution_Log!M:M),0)', "maximum of duration_ms"),
    ("Average documents retrieved", '=IFERROR(AVERAGE(Execution_Log!H:H),0)', "average of docs_retrieved"),
    ("Average AI confidence", '=IFERROR(AVERAGE(Tickets!L:L),0)', "average of confidence"),
    ("Bot queries", '=COUNTA(Bot_Queries!A:A)-1', "rows in Bot_Queries"),
    ("Queries with no context", '=COUNTIF(Bot_Queries!G:G,"no_context")', "status = no_context"),
    ("Bot failures", '=COUNTIF(Bot_Queries!G:G,"agent_failed")', "status = agent_failed"),
    ("Average bot time (ms)", '=IFERROR(AVERAGE(Bot_Queries!K:K),0)', "average of duration_ms"),
    ("Severe errors (Error_Log)", '=COUNTA(Error_Log!A:A)-1', "rows in Error_Log"),
    ("", "", ""),
    ("By category", "", ""),
    ("technical", '=COUNTIF(Tickets!I:I,"technical")', ""),
    ("billing", '=COUNTIF(Tickets!I:I,"billing")', ""),
    ("sales", '=COUNTIF(Tickets!I:I,"sales")', ""),
    ("other", '=COUNTIF(Tickets!I:I,"other")', ""),
    ("", "", ""),
    ("By priority", "", ""),
    ("critical", '=COUNTIF(Tickets!J:J,"critical")', ""),
    ("high", '=COUNTIF(Tickets!J:J,"high")', ""),
    ("medium", '=COUNTIF(Tickets!J:J,"medium")', ""),
    ("low", '=COUNTIF(Tickets!J:J,"low")', ""),
]


def main():
    wb = Workbook()
    ws = wb.active
    ws.title = "Read_Me"
    for i, line in enumerate(README, 1):
        ws.cell(row=i, column=1, value=line)
    ws["A1"].font = Font(bold=True, size=13)
    ws.column_dimensions["A"].width = 120

    for sheet, cols in SHEETS.items():
        s = wb.create_sheet(sheet)
        for j, c in enumerate(cols, 1):
            cell = s.cell(row=1, column=j, value=c)
            cell.fill, cell.font = HEADER, WHITE
            s.column_dimensions[get_column_letter(j)].width = max(12, min(28, len(c) + 4))
        s.freeze_panes = "A2"

    m = wb.create_sheet("Metrics")
    for i, (a, b, c) in enumerate(METRICS, 1):
        m.cell(row=i, column=1, value=a)
        m.cell(row=i, column=2, value=b)
        m.cell(row=i, column=3, value=c)
        if i == 1 or a in ("By category", "By priority"):
            for col in (1, 2, 3):
                m.cell(row=i, column=col).fill, m.cell(row=i, column=col).font = HEADER, WHITE
    m["B6"].number_format = m["B8"].number_format = "0.0%"
    m.column_dimensions["A"].width = 36
    m.column_dimensions["B"].width = 16
    m.column_dimensions["C"].width = 44

    output = os.path.join(ROOT, "spreadsheet-template.xlsx")
    wb.save(output)
    print("ok ", output)


if __name__ == "__main__":
    main()
