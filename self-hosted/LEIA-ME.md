# Rodando o projeto no seu computador (n8n self-hosted)

O n8n roda em um container Docker no seu computador. Um segundo container
(Cloudflare Quick Tunnel, gratuito e sem cadastro) cria um endereço público
`https://….trycloudflare.com` para o Telegram e para clientes MCP externos
alcançarem o n8n. O Supabase (base vetorial) e a planilha continuam na nuvem.

```
 Telegram / clientes MCP ──► https://xxxx.trycloudflare.com ──► túnel ──► n8n (localhost:5678)
 testes (curl)          ───────────────────────────────────────────────► n8n (localhost:5678)
                                                   n8n ──► Gemini · Supabase · Google Sheets · ViaCEP
```

## Passo a passo (uma vez só)

### 1. Conta de serviço do Google (para a planilha)

O n8n local não usa o login do Google do n8n Cloud; usa uma _conta de serviço_.

1. Abra o [Google Cloud Console](https://console.cloud.google.com) com a mesma conta da chave do Gemini e selecione o projeto.
2. _APIs e serviços → Biblioteca_: ative **Google Sheets API** e **Google Drive API**.
3. _IAM e administrador → Contas de serviço → Criar conta de serviço_: nome `n8n-planilha` → _Concluir_.
4. Clique na conta criada → aba _Chaves_ → _Adicionar chave → Criar nova chave → JSON_. O arquivo é baixado.
5. Copie o arquivo para esta pasta com o nome `service-account.json`.
6. Abra a planilha _Observabilidade Inteligente - Registros_ → _Compartilhar_ → cole o e-mail da conta de serviço (termina em `iam.gserviceaccount.com`) como **Editor**.

### 2. Arquivo `.env`

```bash
cd self-hosted
cp .env.exemplo .env
nano .env      # preencha GEMINI_API_KEY, SUPABASE_SECRET_KEY e TELEGRAM_BOT_TOKEN
```

`WEBHOOK_API_KEY`, `MCP_API_KEY` e `N8N_ENCRYPTION_KEY` são geradas sozinhas.

### 3. Subir, criar a conta e importar

```bash
./iniciar.sh                  # sobe n8n + túnel e mostra as URLs
# abra http://localhost:5678 e crie sua conta de dono (owner)
./importar.sh                 # importa as 6 credenciais e os 6 workflows
```

### 4. Publicar

No editor, abra e clique **Publish** em: 02 → 05 → 03 → 04 → 01.
O **00 (ingestão)** não precisa ser publicado: a base já está no Supabase. Para adicionar um
documento novo, use _Execute workflow_ no 00 (o formulário abre só para você, em modo de teste).
Depois rode `./iniciar.sh` de novo para o bot do Telegram registrar a URL pública.

### 5. Chave da API do n8n (recomendado)

No editor: _Settings → n8n API → Create an API key_ (sem data de expiração), copie e cole em
`N8N_API_KEY=` no `.env`. Com ela, o `iniciar.sh` republica o bot sozinho sempre que a URL do
túnel muda. Sem ela, depois de cada `./iniciar.sh` abra o workflow 04 e clique em
_Unpublish → Publish_.

## No dia a dia

| Ação               | Comando                                                            |
| ------------------ | ------------------------------------------------------------------ |
| Ligar              | `./iniciar.sh`                                                     |
| Desligar           | `./parar.sh` (os dados ficam no volume `n8n_data`)                 |
| Testar os cenários | `../testes/testar-wsl.sh` (já usa o localhost e a chave do `.env`) |
| Ver logs           | `docker compose logs -f n8n`                                       |

**A URL pública muda sempre que o túnel reinicia** (por exemplo, ao religar o computador).
Rode sempre `./iniciar.sh` depois de religar: ele atualiza o n8n com a nova URL e, com a
`N8N_API_KEY`, re-registra o bot do Telegram. Clientes MCP externos (Claude Desktop, Cursor)
precisam receber a URL nova.

## Segurança

- `.env` e `service-account.json` estão no `.gitignore`: **não** vão para o GitHub.
- As credenciais são importadas e o arquivo temporário com os valores é apagado em seguida;
  no n8n elas ficam criptografadas com a `N8N_ENCRYPTION_KEY`.
- O editor só abre em `localhost`; pela URL pública só respondem webhooks, formulários e o MCP,
  todos protegidos por chave. O formulário de ingestão (00) fica despublicado para não ficar
  aberto na internet, já que alguém poderia enviar um documento malicioso para a base.
