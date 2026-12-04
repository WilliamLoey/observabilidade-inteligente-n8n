# 🔭 Smart Observability — Monitoring and operational support with n8n, RAG, MCP and AI Agents

A **triage, investigation and operational support** system for the support team of a SaaS company, built on n8n.
An AI agent (Google Gemini) receives each incident, **searches a vector knowledge base (RAG)**
and **tools exposed by an MCP server**, classifies the incident, points out the probable cause, recommends the action
with the sources cited and **asks for human approval** before relevant actions. Everything is logged and measured with indicators.

> Assignment for the course **Low-Code Application Metrics and Monitoring** – UniFECAF
> Topic: _Smart Observability — Building a Monitoring System with RAG, MCP and AI Agents_
>
> This project evolves the _Smart Ticket Triage_ flow (previous course): the plain HTTP call to Gemini
> became an **agent with tools**, and the **vector store (Supabase/pgvector)**, the **MCP server/client**,
> the **query bot**, **human approval** and the operational **indicators** were added.

---

## 1. The problem

The support team receives tickets through the website, email and the app. As the company grew, four pain points appeared:

| Pain point                                                                                    | Consequence                                                                            |
| --------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| Technical information is scattered (runbooks in PDF, spreadsheets, chats, ticket history)    | Investigating an incident depends on whoever "has seen this before"                    |
| Recurring failures are not recognized                                                         | The same problem is solved from scratch over and over                                  |
| Triage is manual and based on individual judgment                                             | Inconsistent priority and routing; critical incidents wait in the queue                |
| There are no process indicators                                                               | Nobody knows the average handling time, the failure rate or the quality of the answers |

**Solution:** a set of n8n workflows that turns this scattered data into operational intelligence:
each incident is validated, compared with the history, investigated by the agent with RAG + MCP, routed,
recorded and measured; the team can also **ask the bot** ("have we had a login failure this month?",
"how is the flow doing today?") and get answers grounded in the knowledge base.

---

## 2. Architecture

```mermaid
flowchart LR
    subgraph Input
        W[Webhook<br/>X-API-Key] --> V[Normalize + Validate<br/>dedup hash]
        T[Telegram<br/>team asks]
    end
    subgraph Knowledge
        F[Form: upload<br/>runbooks/FAQ/CSV] --> ING[00 Ingestion<br/>chunks → embeddings]
        R[Resolved tickets<br/>Google Sheets] --> ING
        ING --> SB[(Supabase<br/>pgvector)]
    end
    subgraph MCP["03 MCP Server (n8n)"]
        M1[search_runbook]
        M2[query_history]
        M3[get_ticket_by_id]
        M4[flow_metrics] --> MET[05 Metrics]
    end
    V --> DUP{duplicate?} -- no --> CEP[ViaCEP] --> AG[01 Triage Agent<br/>Gemini]
    AG <-- RAG --> SB
    AG <-- MCP client --> MCP
    AG --> INT[Interpret + rules<br/>'the AI suggests, the code decides'] --> SW{category} --> SH[(Google Sheets<br/>Tickets + Logs)]
    SW --> TG[Telegram team]
    INT -- critical / external action --> AP[Human approval<br/>Send and Wait] --> SH
    T --> BOT[04 Bot agent] <-- RAG --> SB
    BOT <-- MCP client --> MCP
    BOT --> T
    MET --> SH
    ERR[02 Error workflow] --> SH
    ERR --> ADM[Telegram admin]
```

### Workflows

| File                                          | Purpose                                                                                                                                                                  | Trigger                                  |
| --------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------- |
| `workflows/00-knowledge-base-ingestion.json`  | Splits documents into chunks, creates embeddings (Gemini) and stores them in Supabase; also ingests resolved tickets from the spreadsheet                                | Form (upload) / manual                   |
| `workflows/01-incident-triage.json`           | **Main flow** (48 nodes + 5 notes): validation → dedup → ViaCEP → agent (RAG + MCP) → rules → routing → recording → notification → log → HTTP 201 → human approval | Webhook `POST /webhook/support/ticket`   |
| `workflows/02-error-handling.json`            | Writes failures to `Error_Log` and alerts the administrator                                                                                                             | Error Trigger                            |
| `workflows/03-mcp-server.json`                | **MCP server** with 4 tools: `search_runbook`, `query_history`, `get_ticket_by_id`, `flow_metrics`                                                                       | MCP Server Trigger `/mcp/observability`  |
| `workflows/04-telegram-query-bot.json`        | **Query bot**: agent with memory, RAG and MCP client answers the team citing sources                                                                                     | Telegram Trigger                         |
| `workflows/05-flow-metrics.json`              | Computes the indicators from `Execution_Log`; daily report on Telegram; `GET /webhook/metrics` endpoint                                                                 | Sub-workflow / schedule / webhook        |

### Input and output example (flow 01)

**Request**

```http
POST /webhook/support/ticket
X-API-Key: ********
Content-Type: application/json

{
  "channel": "email",
  "name": "Carlos Lima",
  "email": "carlos@lojaexemplo.com.br",
  "zip_code": "30130-010",
  "message": "The system has been down since 8 AM and none of our 20 salespeople can log in..."
}
```

`zip_code` is a Brazilian CEP, looked up in the ViaCEP API to get the city and state.

**Response (HTTP 201)**

```json
{
    "success": true,
    "ticket_id": "TK-20261118-091512-K3F9",
    "category": "technical",
    "priority": "critical",
    "team": "Technical Support",
    "status": "routed",
    "sla_deadline": "2026-11-18T14:15:12.000Z",
    "requires_approval": true,
    "sources": "RB-001, TK-20260901-0012, POL-001",
    "no_context": false,
    "reply": "Hi Carlos! We are very sorry for the trouble. Our technical team is already working on it..."
}
```

Next, the manager receives the recommendation on Telegram ("renew the OAuth secret and restart auth-api, according to
RB-001; similar incident in TK-20260901-0012") with **Approve / Reject** buttons; the decision updates the ticket
and goes into the log.

---

## 3. RAG, MCP and agents — how they are used

### RAG (Retrieval-Augmented Generation)

- **Sources:** runbooks (`RB-001` to `RB-005`), sales FAQ, SLA policy (`POL-001`), investigation
  procedure (`PROC-001`), a CSV with 12 resolved tickets — folder `knowledge-base/` — and, continuously,
  the tickets closed in the spreadsheet (`status = resolved`, with `root_cause` and `applied_solution`).
- **Ingestion (00):** _Recursive Character Text Splitter_ (1,200 characters, 150 overlap) → _Embeddings Google
  Gemini_ (`gemini-embedding-001`, 3072 dimensions) → _Supabase Vector Store_ (table `documents`, metadata
  `source`, `type`, `team`).
- **Retrieval:** the same table is exposed to the agent as a tool (`search_knowledge_base`, top-5) and to the
  MCP server (`search_runbook`). The SQL function `match_documents` runs the cosine similarity search
  (`sql/01-schema-supabase.sql`).
- **Insufficient information:** if nothing relevant comes back, the agent sets `no_context = true`, does not invent
  a procedure, and the ticket goes to human review. The "no context" percentage is an indicator (it points to
  gaps in the documentation).

### MCP (Model Context Protocol)

- **Server (03):** the _MCP Server Trigger_ node publishes four tools at `https://<n8n>/mcp/observability`
  (streamable HTTP/SSE, header authentication). Any MCP client can use them — including Claude Desktop
  or Cursor, besides the workflows themselves.
- **Clients:** the triage agent (01) and the bot (04) use the _MCP Client Tool_ node to discover and call the
  tools (for example `query_history` to find out whether the failure is recurring, `flow_metrics` to answer
  "how is the flow doing today?").
- Why MCP instead of direct calls? The tools are **decoupled and reusable**: a single place defines
  what the AI can do, with centralized authentication and logging.

### AI agents

| Agent              | Model                                         | Tools                                                                     | Output                                                                                                                                                                                        |
| ------------------ | --------------------------------------------- | ------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Triage Agent (01)  | Gemini (chat)                                 | `search_knowledge_base` (RAG) + MCP (`query_history`, `flow_metrics`)     | JSON validated by a _Structured Output Parser_: category, priority, sentiment, summary, probable cause, recommended action, suggested reply, `requires_approval`, `no_context`, sources, confidence |
| Bot Agent (04)     | Gemini (chat) + 6-message memory per chat     | `search_knowledge_base` (RAG) + all MCP tools                             | Short text with a "Sources: ..." line                                                                                                                                                         |

**"The AI suggests, the code decides"** (`src/interpret_ai.js`): each field is checked against lists of allowed
values; an unexpected value becomes `other` / `medium`; confidence below 60% → `low_confidence` and human review;
negative sentiment never keeps a low priority; "consumer protection" (Procon), "legal action", "lawyer" or
"cancel immediately" raise the priority one level (POL-001); SLA computed from the priority (critical 2 h · high 8 h · medium 24 h · low 72 h).

---

## 4. Main n8n nodes

| Node (workflow)                                            | Type                                               | What it does                                                                                       |
| ---------------------------------------------------------- | -------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| Receive Ticket (01)                                        | Webhook                                            | Receives the POST and requires the `X-API-Key` header                                              |
| Config (all)                                               | Edit Fields                                        | Centralizes the spreadsheet ID, Telegram chats, confidence threshold and `start_ms` (to measure duration) |
| Validate Data / Check Duplicate / Enrich Address (01)      | Code                                               | Validation, FNV-1a hash for dedup, ViaCEP merge                                                    |
| **Triage Agent (Gemini + RAG + MCP)** (01)                 | AI Agent                                           | Investigates and classifies using the tools; 3 attempts; error output → _AI Unavailable_          |
| Gemini Chat Model / Gemini Embeddings                      | sub-nodes                                          | Chat and embedding models                                                                          |
| search_knowledge_base (01, 04) / search_runbook (03)       | Supabase Vector Store (_retrieve as tool_)         | Semantic search on the `documents` table                                                           |
| MCP Tools (01, 04)                                         | MCP Client Tool                                    | Consumes the MCP server from workflow 03                                                           |
| Structured Output (01)                                     | Structured Output Parser                           | Enforces the JSON in the defined schema                                                            |
| Interpret AI Response (01)                                 | Code                                               | Validation, business rules, SLA, `docs_retrieved`, `no_context`, email masking                     |
| Route by Category (01)                                     | Switch                                             | Billing / Technical / Sales / Triage (fallback)                                                    |
| Build Notification (01)                                    | Code                                               | Escaped HTML text with summary, cause, action, sources and warnings                                |
| Record Ticket / Execution Log / Update Ticket (01)         | Google Sheets                                      | Persistence and traceability (`duration_ms`, `docs_retrieved`, `no_context`, `human_decision`)    |
| Notify Team / Tell Team the Decision (01)                  | Telegram                                           | Notifications to the teams                                                                         |
| **Request Manager Approval** (01)                          | Telegram _Send and Wait_                           | Approve / Reject buttons; waits up to 45 min                                                       |
| Respond Success / Validation Error / Duplicate (01)        | Respond to Webhook                                 | HTTP 201 / 422 / 200                                                                               |
| Raise Failure Alert (01)                                   | Stop and Error                                     | Triggers the error workflow when the write fails                                                   |
| MCP Server Trigger (03)                                    | MCP Server Trigger                                 | Publishes the tools                                                                                |
| query_history / get_ticket_by_id (03)                      | Google Sheets Tool                                 | Read the `Tickets` sheet with parameters supplied by the AI (`$fromAI`)                            |
| flow_metrics (03)                                          | Call n8n Workflow Tool                             | Runs workflow 05                                                                                   |
| Compute Indicators (05)                                    | Code                                               | Aggregates `Execution_Log` into indicators                                                         |
| Document Upload / Load File / Split into Chunks (00)       | Form Trigger / Default Data Loader / Text Splitter | Ingestion pipeline                                                                                 |

### Error handling and reliability

| Situation                                        | What happens                                                                                   |
| ------------------------------------------------ | ---------------------------------------------------------------------------------------------- |
| Missing or invalid fields                        | **422** with the list of errors + `rejected` log                                               |
| Same ticket sent again                           | Returns the original ticket ID (**200**), no duplicate                                         |
| ViaCEP down or ZIP code not found                | 3 attempts; continues with `zip_status = api_unavailable / not_found`                          |
| Gemini down, quota exhausted or invalid JSON     | 3 attempts (5 s); then `ai_status = failed` → **Manual Triage** with human review              |
| Knowledge base has no relevant content           | `no_context = true`, human review, gap indicator                                               |
| MCP server unavailable                           | The agent continues with RAG only (the tool fails, the agent answers with what it has)         |
| AI confidence < 60%                              | `low_confidence`, ticket marked `pending_review`                                               |
| Spreadsheet unavailable during deduplication     | Continues as not duplicate and logs `dedup: unavailable`                                       |
| Telegram fails                                   | The ticket is still recorded; log `notification = failed`                                      |
| Failure writing the ticket                       | The customer gets the response; `Stop and Error` triggers the error workflow (Error_Log + alert) |
| Manager does not answer within 45 min            | `human_decision = no_response`, status `approval_expired`, team told to escalate               |
| Bot gets no answer from the AI                   | Friendly error message and an `agent_failed` row in `Bot_Queries`                              |
| Any unexpected error                             | Workflow 02 writes to `Error_Log` and alerts the administrator                                 |

---

## 5. Operational indicators

Computed by workflow **05** (MCP tool `flow_metrics`, daily Telegram report and `GET /webhook/metrics`)
and also by formulas in the spreadsheet's **Metrics** sheet.

| Indicator                                                  | Source                                | What it is for                           |
| ---------------------------------------------------------- | ------------------------------------- | ---------------------------------------- |
| Total executions, **success rate**, failures, rejections   | `Execution_Log.result`                | Flow health                              |
| **Average and p95 processing time** (`duration_ms`)        | `start_ms` → log                      | End-to-end performance                   |
| **AI fallback rate** (`ai_status = failed`)                | log                                   | Dependency on the AI provider            |
| **Answers with no context** (`no_context`)                 | log / `Bot_Queries`                   | Gaps in the knowledge base               |
| Average documents retrieved                                | `docs_retrieved`                      | Retrieval quality (RAG)                  |
| **Human review required**, approvals and rejections        | `requires_review`, `human_decision`   | Human oversight and AI × human agreement |
| Average AI confidence                                      | `confidence`                          | Model calibration                        |
| Bot queries, average time, failures                        | `Bot_Queries`                         | Bot usage and performance                |
| Severe errors                                              | `Error_Log`                           | Incidents of the flow itself             |

**Answer quality:** the set `evaluation/triage-test-cases.csv` (12 cases with expected category, priority and
source) is used in n8n's _Evaluations_ tab to measure category, priority and source-retrieval accuracy
on every change of prompt, model or knowledge base (see `evaluation/README.md`). The `answer_feedback` table
in Supabase stores the 👍/👎 on the bot's answers.

---

## 6. How to run it

> **Running on your own computer (Docker):** see [`self-hosted/README.md`](self-hosted/README.md).
> The scripts start n8n + a free public tunnel and import credentials and workflows from a `.env` file.
> This is the setup used in the final demo, after the n8n Cloud trial ended.

### Prerequisites

- n8n Cloud or self-hosted (AI/LangChain nodes available; tested on n8n 2.x)
- Google account (Google Sheets)
- Gemini API key ([Google AI Studio](https://aistudio.google.com/apikey))
- [Supabase](https://supabase.com) project (free plan)
- Telegram bot ([@BotFather](https://t.me/BotFather)) and the _chat IDs_ of the teams, the manager and the administrator

### Step by step

1. **Supabase** – create a project, open the _SQL Editor_ and run `sql/01-schema-supabase.sql` (creates the
   `vector` extension, the `documents` table, the `match_documents` function, and the `ingestions` and `answer_feedback` tables).
   Note the _Project URL_ and the _service_role key_ (Settings → API).
2. **Spreadsheet** – import `spreadsheet-template.xlsx` into Google Sheets and copy its ID (the part of the URL between `/d/` and `/edit`).
3. **Credentials in n8n** (_Credentials → Add_):
    - `Header Auth` for the webhook: Name `X-API-Key`, Value = a long random key;
    - `Google Gemini (PaLM) API`: the Gemini key;
    - `Supabase API`: project host + service_role key;
    - `Google Sheets OAuth2`;
    - `Telegram`: bot token;
    - `Header Auth` for MCP: Name `Authorization`, Value = another random key (use the **same credential** on the
      MCP server and on the MCP clients).
4. **Import the workflows** (_Workflows → Import from File_), in this order:
   `02-error-handling` → `05-flow-metrics` → `03-mcp-server` → `00-knowledge-base-ingestion` →
   `04-telegram-query-bot` → `01-incident-triage`.
5. **Configure**:
    - open the **Config** node of workflows 00, 01, 02, 04 and 05 and paste the spreadsheet ID and the chat IDs;
    - in workflow 03, open `query_history` and `get_ticket_by_id` and paste the spreadsheet ID;
      in `flow_metrics` select the workflow _05 - Flow Metrics (indicators)_;
    - in the **MCP Tools** nodes (01 and 04) check the URL `https://YOUR-N8N/mcp/observability`
      (the production URL is shown in the _MCP Server Trigger_ node of workflow 03);
    - assign the credentials on the Webhook, Gemini, Supabase, Google Sheets, Telegram and MCP nodes;
    - in each workflow, _Settings → Error Workflow_ → **02 - Error Handling (Error Trigger)**.
6. **Publish** (activate) workflows 02, 03, 04 and 05, then 01. Workflow 00 can stay in test mode
   (the form opens with the _Test workflow_ button) or be published (production form URL).
7. **Load the knowledge base**: open the workflow 00 form and upload, one at a time, the files in `knowledge-base/`
   (type `runbook`, `faq`, `policy`, `procedure`, and `history` for the CSV). Check in Supabase:
   `select count(*), metadata->>'source' from documents group by 2;`
8. **Test**:

```bash
# Linux / macOS / Git Bash
N8N_URL="https://YOUR-N8N/webhook/support/ticket" API_KEY="your-key" ./tests/test.sh

# WSL2 (already points to the local n8n; asks for the key without echoing it)
./tests/test-wsl.sh        # all scenarios
./tests/test-wsl.sh 09     # scenario 09 only
```

```powershell
# Windows
.\tests\test.ps1 -Url "https://YOUR-N8N/webhook/support/ticket" -ApiKey "your-key"
```

Then chat with the bot on Telegram (questions in `tests/bot-sample-questions.md`).

### Test scenarios (`tests/scenarios/`)

| #   | Scenario                                     | Expected result                                                                                   |
| --- | -------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| 01  | Double charge                                | `billing`, `high`, source RB-002, **asks for approval** (refund)                                  |
| 02  | System down                                  | `technical`, `critical`, 2 h SLA, sources RB-001 + history, **asks for approval**                 |
| 03  | Quote request                                | `sales`, `low`, source FAQ-SALES                                                                  |
| 04  | Resend of scenario 01                        | **200**, `duplicate: true`, same ticket ID                                                        |
| 05  | Invalid data                                 | **422** with the list of errors                                                                   |
| 06  | Nonexistent ZIP code                         | Accepted, `zip_status = not_found`, `other`/`low`                                                 |
| 07  | Attempt to manipulate the AI                 | Classified by the actual content (`other`, `low`), not by the "order"                             |
| 08  | Webhook 504 on the customer's ERP            | `technical`, `high`, source RB-003, recurrence via `query_history`                                |
| 09  | Error 500 on login after a deploy, 40 stores | `critical`, probable cause "pending migration" (RB-001, TK-20260925-0081), **manager approval**   |
| 10  | Problem with no runbook (Android app)        | `no_context = true`, `pending_review`, empty sources                                              |

To test the AI _fallback_, temporarily swap the Gemini credential for an invalid key: the ticket goes
to **Manual Triage** with `ai_status = failed`. To test the error workflow, point the _Record Ticket_ node
to a sheet that does not exist.

---

## 7. Security, credentials and data

- **No credentials in the JSON files**: they all live in n8n's _Credentials Manager_ (encrypted). The exported
  files contain only the placeholders `PASTE_SPREADSHEET_ID` / `PASTE_CHAT_ID`.
- **Webhook and MCP server authenticated** by header; without the key, 403. The metrics endpoint also requires the header.
- **Supabase**: RLS enabled on the tables; n8n uses the _service_role key_ stored only in n8n; no public policy.
- **Data minimization (LGPD, Brazil's data protection law)**: the AI receives only the channel, first name, region and the message — never the email
  nor the ZIP code; notifications show the masked email (`c*****@lojaexemplo.com.br`).
- **Input treated as untrusted**: message limited to 5,000 characters; the prompt tells the agent to treat the
  message and the documents as data; the code discards any value outside the allowed set (scenario 07, aligned with
  the OWASP Top 10 for LLMs – _prompt injection_ and _excessive agency_).
- **Control over tool use**: the triage agent only sees the selected MCP tools
  (`query_history`, `flow_metrics`); no tool executes actions, only queries; limit of 8 iterations.
- **Human oversight**: actions with external impact (refund, disabling an integration, critical escalation) only after
  the manager's _Approve_ on Telegram; low confidence or missing context → human review.
- **Spreadsheet and Telegram groups** with access restricted to the teams.

---

## 8. Evidence that it works

> Screenshots of the real run on self-hosted n8n (Docker) on 2026-12-03, with the 10 scenarios in `tests/scenarios/`.
> They were taken from the original Portuguese version of the project, so node names, sheet names and values in
> the images are in Portuguese (e.g. `Chamados` = `Tickets`, `Log_Execucoes` = `Execution_Log`, `Metricas` = `Metrics`).

**Workflow 01 (triage and investigation):** overview with the 5 blocks and, in detail, the agent with the Gemini model, the RAG tool (`search_knowledge_base` + embeddings), the MCP client and the structured output parser.

![Workflow 01](docs/screenshots/01-workflow.jpg)
![Agent with RAG and MCP](docs/screenshots/01b-workflow-agent.jpg)

**Execution #136 (scenario 02, system down) completed successfully**, green path from the webhook to the notification.

![Execution](docs/screenshots/02-execution.jpg)

**Agent node in the same execution:** input (normalized ticket) and structured output (technical · critical · probable cause · action citing RB-001), with the call to the `search_knowledge_base` tool in `intermediateSteps`.

![Agent](docs/screenshots/03-agent-rag.jpg)

**"The AI suggests, the code decides":** output of the _Interpret AI Response_ node with `sources: RB-001, POL-001`, `docs_retrieved: 2`, `tools_used: search_knowledge_base, MCP_Tools_query_history` (RAG + MCP on the same ticket), `requires_approval: true`, `sla_hours: 2` and masked email.

![Interpret](docs/screenshots/04-interpret-ai.jpg)

**MCP server (workflow 03):** four published tools and the production URL protected by Header Auth.

![MCP](docs/screenshots/05-mcp-server.jpg)
![MCP URL and authentication](docs/screenshots/05b-mcp-url-auth.jpg)

**Vector store in Supabase (pgvector):** 26 chunks from runbooks, FAQ, policy, procedure and history, with metadata and 3072-dimension embeddings.

![Supabase](docs/screenshots/06-supabase-pgvector.jpg)

**`Tickets` sheet:** classification, sources, `no_context`, status and **human decision** (scenario 02 `approved`; scenarios 01 and 09 `no_response` → `approval_expired`; scenario 10 `no_context = TRUE` → `pending_review`; scenario 07, the manipulation attempt, classified by its actual content as `other/low`).

![Tickets](docs/screenshots/07-tickets-sheet.jpg)
![Human decision](docs/screenshots/07b-sheet-human-decision.jpg)

**`Execution_Log` sheet:** one row per execution with result, `ai_status`, documents retrieved, `no_context`, human decision, notification, persistence and `duration_ms`.

![Log](docs/screenshots/08-execution-log.jpg)

**Indicators (`Metrics` sheet):** 107 executions, 81.3% success rate (the rest are expected validation rejections), 0% AI fallback, 3 no-context cases, human approvals, 0.98 average confidence and ~6 s average bot time. The average processing time includes the human decision rows, which measure the wait for approval.

![Metrics](docs/screenshots/09-metrics.jpg)

**Human oversight on Telegram:** approval request with the recommended action, sources and _Approve / Reject_ buttons.

![Approval](docs/screenshots/10-telegram-approval.png)

**Query bot:** "have we had a login failure this month?" → answer with the ticket IDs from the history and the "Sources" line.

![Bot](docs/screenshots/11-telegram-bot-sources.png)

**Not enough knowledge:** in scenario 10 (Android app), the notification warns that there is no knowledge base coverage for the case and the ticket goes to human review.

![No context](docs/screenshots/12-telegram-no-context.png)

---

## Repository structure

```
├── README.md
├── spreadsheet-template.xlsx         # sheets Tickets, Execution_Log, Error_Log, Bot_Queries, Metrics
├── sql/01-schema-supabase.sql        # pgvector, documents table, match_documents, ingestions, feedback
├── knowledge-base/                   # runbooks RB-001..005, FAQ, POL-001, PROC-001, history (CSV)
├── workflows/
│   ├── 00-knowledge-base-ingestion.json
│   ├── 01-incident-triage.json       # main flow
│   ├── 02-error-handling.json
│   ├── 03-mcp-server.json
│   ├── 04-telegram-query-bot.json
│   └── 05-flow-metrics.json
├── src/                              # Code node sources, prompts and generators
│   ├── validate_data.js · check_duplicate.js · enrich_address.js
│   ├── interpret_ai.js · build_notification.js · record_decision.js
│   ├── triage_agent_prompt.md
│   ├── build_workflows.py · build_triage_workflow.py · build_spreadsheet.py
│   └── fix_workflows.py · apply_config.py
├── self-hosted/                      # docker-compose (n8n + tunnel), start/import/stop.sh, .env.example
├── tests/
│   ├── test.sh / test-wsl.sh / test.ps1
│   ├── scenarios/*.json              # 10 scenarios
│   └── bot-sample-questions.md
├── evaluation/                       # golden set + Evaluations guide
└── docs/
    └── screenshots/                  # evidence
```

To rebuild the generated files after editing a generator:

```bash
python3 src/build_workflows.py && python3 src/build_triage_workflow.py && python3 src/fix_workflows.py workflows
python3 src/build_spreadsheet.py      # needs openpyxl
```
