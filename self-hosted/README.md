# Running the project on your computer (self-hosted n8n)

n8n runs in a Docker container on your computer. A second container
(Cloudflare Quick Tunnel, free and with no sign-up) creates a public address
`https://….trycloudflare.com` so Telegram and external MCP clients can
reach n8n. Supabase (vector store) and the spreadsheet stay in the cloud.

```
 Telegram / MCP clients ──► https://xxxx.trycloudflare.com ──► tunnel ──► n8n (localhost:5678)
 tests (curl)           ───────────────────────────────────────────────► n8n (localhost:5678)
                                                   n8n ──► Gemini · Supabase · Google Sheets · ViaCEP
```

## Step by step (one time only)

### 1. Google service account (for the spreadsheet)

The local n8n does not use n8n Cloud's Google sign-in; it uses a _service account_.

1. Open the [Google Cloud Console](https://console.cloud.google.com) with the same account as the Gemini key and select the project.
2. _APIs & Services → Library_: enable **Google Sheets API** and **Google Drive API**.
3. _IAM & Admin → Service Accounts → Create service account_: name `n8n-sheets` → _Done_.
4. Click the new account → _Keys_ tab → _Add key → Create new key → JSON_. The file is downloaded.
5. Copy the file into this folder as `service-account.json`.
6. Open the _Smart Observability - Records_ spreadsheet → _Share_ → paste the service account email (ends with `iam.gserviceaccount.com`) as **Editor**.

### 2. `.env` file

```bash
cd self-hosted
cp .env.example .env
nano .env      # fill in GEMINI_API_KEY, SUPABASE_SECRET_KEY and TELEGRAM_BOT_TOKEN
```

`WEBHOOK_API_KEY`, `MCP_API_KEY` and `N8N_ENCRYPTION_KEY` are generated automatically.

### 3. Start, create the account and import

```bash
./start.sh                    # starts n8n + tunnel and prints the URLs
# open http://localhost:5678 and create your owner account
./import.sh                   # imports the 6 credentials and the 6 workflows
```

### 4. Publish

In the editor, open and click **Publish** on: 02 → 05 → 03 → 04 → 01.
**00 (ingestion)** does not need to be published once the knowledge base is loaded in Supabase. To add a
new document, use _Execute workflow_ on 00 (the form opens only for you, in test mode).
Then run `./start.sh` again so the Telegram bot registers the public URL.

### 5. n8n API key (recommended)

In the editor: _Settings → n8n API → Create an API key_ (no expiration), copy it and paste it into
`N8N_API_KEY=` in `.env`. With it, `start.sh` republishes the bot by itself whenever the tunnel
URL changes. Without it, after each `./start.sh` open workflow 04 and click
_Unpublish → Publish_.

## Day to day

| Action             | Command                                                           |
| ------------------ | ----------------------------------------------------------------- |
| Start              | `./start.sh`                                                      |
| Stop               | `./stop.sh` (data stays in the `n8n_data` volume)                 |
| Test the scenarios | `../tests/test-wsl.sh` (already uses localhost and the `.env` key) |
| View logs          | `docker compose logs -f n8n`                                      |

**The public URL changes whenever the tunnel restarts** (for example, after rebooting the computer).
Always run `./start.sh` after a reboot: it updates n8n with the new URL and, with
`N8N_API_KEY`, re-registers the Telegram bot. External MCP clients (Claude Desktop, Cursor)
need to be given the new URL.

## Security

- `.env` and `service-account.json` are in `.gitignore`: they do **not** go to GitHub.
- The credentials are imported and the temporary file with the values is deleted right after;
  inside n8n they are encrypted with `N8N_ENCRYPTION_KEY`.
- The editor only opens on `localhost`; the public URL only serves webhooks, forms and MCP,
  all protected by a key. The ingestion form (00) stays unpublished so it is not open
  on the internet, since someone could upload a malicious document to the knowledge base.
