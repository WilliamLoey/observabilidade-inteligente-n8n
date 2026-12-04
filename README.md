# 🔭 Observabilidade Inteligente — Monitoramento e apoio operacional com n8n, RAG, MCP e Agentes de IA

Sistema de **triagem, investigação e apoio operacional** para o suporte de uma empresa SaaS, construído em n8n.
Um agente de IA (Google Gemini) recebe cada ocorrência, **consulta uma base de conhecimento vetorial (RAG)**
e **ferramentas expostas por um servidor MCP**, classifica o incidente, aponta a causa provável, recomenda a ação
com as fontes citadas e **pede aprovação humana** antes de ações relevantes. Tudo é registrado e medido por indicadores.

> Trabalho da disciplina **Métricas e Monitoramento de Aplicações Low-Code** – UniFECAF
> Tema: _Observabilidade Inteligente — Construindo um Sistema de Monitoramento com RAG, MCP e Agentes de IA_
>
> Este projeto evolui o fluxo _Triagem Inteligente de Chamados_ (disciplina anterior): a chamada HTTP simples ao Gemini
> virou um **agente com ferramentas**, entraram a **base vetorial (Supabase/pgvector)**, o **servidor/cliente MCP**,
> o **bot de consulta**, a **aprovação humana** e os **indicadores** de funcionamento.

---

## 1. O problema

A equipe de suporte recebe chamados por site, e-mail e aplicativo. Com o crescimento, apareceram quatro dores:

| Dor                                                                                            | Consequência                                                                             |
| ---------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| A informação técnica está espalhada (runbooks em PDF, planilhas, chats, histórico de chamados) | Investigar um incidente depende de quem "já viu isso antes"                              |
| Falhas recorrentes não são reconhecidas                                                        | O mesmo problema é resolvido do zero várias vezes                                        |
| A triagem é manual e por julgamento individual                                                 | Prioridade e roteamento inconsistentes; incidentes críticos esperam na fila              |
| Não há indicadores do processo                                                                 | Ninguém sabe o tempo médio de tratamento, a taxa de falhas nem a qualidade das respostas |

**Solução:** um conjunto de workflows n8n que transforma esses dados dispersos em inteligência operacional:
cada ocorrência é validada, comparada com o histórico, investigada pelo agente com RAG + MCP, encaminhada,
registrada e medida; a equipe ainda pode **perguntar ao bot** ("já tivemos falha de login este mês?",
"como está o fluxo hoje?") e receber respostas fundamentadas na base.

---

## 2. Arquitetura

```mermaid
flowchart LR
    subgraph Entrada
        W[Webhook<br/>X-API-Key] --> V[Normalizar + Validar<br/>hash de dedup]
        T[Telegram<br/>equipe pergunta]
    end
    subgraph Conhecimento
        F[Form: upload<br/>runbooks/FAQ/CSV] --> ING[00 Ingestão<br/>chunks → embeddings]
        R[Chamados resolvidos<br/>Google Sheets] --> ING
        ING --> SB[(Supabase<br/>pgvector)]
    end
    subgraph MCP["03 Servidor MCP (n8n)"]
        M1[buscar_runbook]
        M2[consultar_historico]
        M3[buscar_por_protocolo]
        M4[metricas_fluxo] --> MET[05 Métricas]
    end
    V --> DUP{duplicado?} -- não --> CEP[ViaCEP] --> AG[01 Agente de Triagem<br/>Gemini]
    AG <-- RAG --> SB
    AG <-- MCP client --> MCP
    AG --> INT[Interpretar + regras<br/>'a IA sugere, o código decide'] --> SW{categoria} --> SH[(Google Sheets<br/>Chamados + Logs)]
    SW --> TG[Telegram equipe]
    INT -- crítico / ação externa --> AP[Aprovação humana<br/>Send and Wait] --> SH
    T --> BOT[04 Agente do bot] <-- RAG --> SB
    BOT <-- MCP client --> MCP
    BOT --> T
    MET --> SH
    ERR[02 Workflow de erros] --> SH
    ERR --> ADM[Telegram admin]
```

### Workflows

| Arquivo                                        | Função                                                                                                                                                                     | Gatilho                                   |
| ---------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------- |
| `workflows/00-ingestao-base-conhecimento.json` | Divide documentos em trechos, gera embeddings (Gemini) e grava no Supabase; também ingere chamados resolvidos da planilha                                                  | Form (upload) / manual                    |
| `workflows/01-triagem-incidentes.json`         | **Fluxo principal** (48 nós + 5 notas): validação → dedup → ViaCEP → agente (RAG + MCP) → regras → roteamento → registro → notificação → log → HTTP 201 → aprovação humana | Webhook `POST /webhook/suporte/chamado`   |
| `workflows/02-tratamento-erros.json`           | Grava falhas em `Log_Erros` e alerta o administrador                                                                                                                       | Error Trigger                             |
| `workflows/03-servidor-mcp.json`               | **Servidor MCP** com 4 ferramentas: `buscar_runbook`, `consultar_historico`, `buscar_por_protocolo`, `metricas_fluxo`                                                      | MCP Server Trigger `/mcp/observabilidade` |
| `workflows/04-bot-consulta-telegram.json`      | **Bot de consulta**: agente com memória, RAG e cliente MCP responde à equipe citando fontes                                                                                | Telegram Trigger                          |
| `workflows/05-metricas-do-fluxo.json`          | Calcula os indicadores a partir de `Log_Execucoes`; relatório diário no Telegram; endpoint `GET /webhook/metricas`                                                         | Sub-workflow / agendamento / webhook      |

### Exemplo de entrada e saída (fluxo 01)

**Requisição**

```http
POST /webhook/suporte/chamado
X-API-Key: ********
Content-Type: application/json

{
  "canal": "email",
  "nome": "Carlos Lima",
  "email": "carlos@lojaexemplo.com.br",
  "cep": "30130-010",
  "mensagem": "O sistema está fora do ar desde as 8h e nenhum dos nossos 20 vendedores consegue fazer login..."
}
```

**Resposta (HTTP 201)**

```json
{
    "sucesso": true,
    "protocolo": "CH-20261118-091512-K3F9",
    "categoria": "tecnico",
    "prioridade": "critica",
    "equipe": "Suporte Técnico",
    "status": "encaminhado",
    "prazo_sla": "2026-11-18T14:15:12.000Z",
    "requer_aprovacao": true,
    "fontes": "RB-001, CH-20260901-0012, POL-001",
    "sem_contexto": false,
    "resposta": "Olá, Carlos! Sentimos muito pelo transtorno. Nossa equipe técnica já está atuando..."
}
```

Em seguida o gestor recebe no Telegram a recomendação ("renovar o segredo OAuth e reiniciar o auth-api, conforme
RB-001; incidente parecido em CH-20260901-0012") com os botões **Aprovar / Rejeitar**; a decisão atualiza o chamado
e entra no log.

---

## 3. RAG, MCP e agentes — como são usados

### RAG (Retrieval-Augmented Generation)

- **Fontes:** runbooks (`RB-001` a `RB-005`), FAQ comercial, política de SLA (`POL-001`), procedimento de
  investigação (`PROC-001`), CSV com 12 chamados resolvidos — pasta `base-conhecimento/` — e, continuamente,
  os chamados encerrados na planilha (`status = resolvido`, com `causa_raiz` e `solucao_aplicada`).
- **Ingestão (00):** _Recursive Character Text Splitter_ (1.200 caracteres, sobreposição 150) → _Embeddings Google
  Gemini_ (`gemini-embedding-001`, 3072 dimensões) → _Supabase Vector Store_ (tabela `documentos`, metadados
  `fonte`, `tipo`, `equipe`).
- **Recuperação:** a mesma tabela é exposta ao agente como ferramenta (`buscar_base_conhecimento`, top-5) e ao
  servidor MCP (`buscar_runbook`). A função SQL `match_documentos` faz a busca por similaridade de cosseno
  (`sql/01-schema-supabase.sql`).
- **Informação insuficiente:** se nada relevante volta, o agente marca `sem_contexto = true`, não inventa
  procedimento, e o chamado vai para revisão humana. O percentual de "sem contexto" é um indicador (sinaliza
  lacunas na documentação).

### MCP (Model Context Protocol)

- **Servidor (03):** o nó _MCP Server Trigger_ publica quatro ferramentas em `https://<n8n>/mcp/observabilidade`
  (streamable HTTP/SSE, autenticação por header). Qualquer cliente MCP pode usá-las — inclusive o Claude Desktop
  ou o Cursor, além dos próprios workflows.
- **Clientes:** o agente de triagem (01) e o bot (04) usam o nó _MCP Client Tool_ para descobrir e chamar as
  ferramentas (por exemplo `consultar_historico` para saber se a falha é recorrente, `metricas_fluxo` para responder
  "como está o fluxo hoje?").
- Por que MCP e não chamadas diretas? As ferramentas ficam **desacopladas e reutilizáveis**: um único lugar define
  o que a IA pode fazer, com autenticação e log centralizados.

### Agentes de IA

| Agente                 | Modelo                                          | Ferramentas                                                                      | Saída                                                                                                                                                                                               |
| ---------------------- | ----------------------------------------------- | -------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Agente de Triagem (01) | Gemini (chat)                                   | `buscar_base_conhecimento` (RAG) + MCP (`consultar_historico`, `metricas_fluxo`) | JSON validado por _Structured Output Parser_: categoria, prioridade, sentimento, resumo, causa provável, ação recomendada, resposta sugerida, `requer_aprovacao`, `sem_contexto`, fontes, confiança |
| Agente do Bot (04)     | Gemini (chat) + memória de 6 mensagens por chat | `buscar_base_conhecimento` (RAG) + todas as ferramentas MCP                      | Texto curto com linha "Fontes: ..."                                                                                                                                                                 |

**"A IA sugere, o código decide"** (`src/interpretar_ia.js`): cada campo é conferido contra listas de valores
permitidos; valor estranho vira `outros` / `media`; confiança abaixo de 60% → `baixa_confianca` e revisão humana;
sentimento negativo nunca fica com prioridade baixa; "Procon", "jurídico" ou "cancelamento imediato" sobem um nível
(POL-001); SLA calculado pela prioridade (crítica 2 h · alta 8 h · média 24 h · baixa 72 h).

---

## 4. Principais nós do n8n

| Nó (workflow)                                                    | Tipo                                               | O que faz                                                                                              |
| ---------------------------------------------------------------- | -------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| Receber Chamado (01)                                             | Webhook                                            | Recebe o POST e exige o header `X-API-Key`                                                             |
| Configuração (todos)                                             | Edit Fields                                        | Centraliza ID da planilha, chats do Telegram, limiar de confiança e `inicio_ms` (para medir a duração) |
| Validar Dados / Verificar Duplicidade / Enriquecer Endereço (01) | Code                                               | Validação, hash FNV-1a para dedup, junção do ViaCEP                                                    |
| **Agente de Triagem (Gemini + RAG + MCP)** (01)                  | AI Agent                                           | Investiga e classifica usando as ferramentas; 3 tentativas; saída de erro → _IA Indisponível_          |
| Gemini Chat Model / Embeddings Gemini                            | sub-nós                                            | Modelo de chat e de embeddings                                                                         |
| buscar_base_conhecimento (01, 04) / buscar_runbook (03)          | Supabase Vector Store (_retrieve as tool_)         | Busca semântica na tabela `documentos`                                                                 |
| Ferramentas MCP (01, 04)                                         | MCP Client Tool                                    | Consome o servidor MCP do workflow 03                                                                  |
| Saída Estruturada (01)                                           | Structured Output Parser                           | Garante o JSON no esquema definido                                                                     |
| Interpretar Resposta da IA (01)                                  | Code                                               | Validação, regras de negócio, SLA, `docs_recuperados`, `sem_contexto`, máscara de e-mail               |
| Rotear por Categoria (01)                                        | Switch                                             | Financeiro / Técnico / Comercial / Triagem (fallback)                                                  |
| Montar Notificação (01)                                          | Code                                               | Texto HTML escapado com resumo, causa, ação, fontes e alertas                                          |
| Registrar Chamado / Log de Execução / Atualizar Chamado (01)     | Google Sheets                                      | Persistência e rastreabilidade (`duracao_ms`, `docs_recuperados`, `sem_contexto`, `decisao_humana`)    |
| Notificar Equipe / Comunicar Decisão (01)                        | Telegram                                           | Avisos às equipes                                                                                      |
| **Pedir Aprovação ao Gestor** (01)                               | Telegram _Send and Wait_                           | Botões Aprovar / Rejeitar; espera até 45 min                                                           |
| Responder Sucesso / Erro / Duplicado (01)                        | Respond to Webhook                                 | HTTP 201 / 422 / 200                                                                                   |
| Disparar Alerta de Falha (01)                                    | Stop and Error                                     | Aciona o workflow de erros quando a gravação falha                                                     |
| MCP Server Trigger (03)                                          | MCP Server Trigger                                 | Publica as ferramentas                                                                                 |
| consultar_historico / buscar_por_protocolo (03)                  | Google Sheets Tool                                 | Leem a aba `Chamados` com parâmetros vindos da IA (`$fromAI`)                                          |
| metricas_fluxo (03)                                              | Call n8n Workflow Tool                             | Executa o workflow 05                                                                                  |
| Calcular Indicadores (05)                                        | Code                                               | Agrega `Log_Execucoes` em indicadores                                                                  |
| Upload de Documento / Carregar Arquivo / Dividir em Trechos (00) | Form Trigger / Default Data Loader / Text Splitter | Pipeline de ingestão                                                                                   |

### Tratamento de erros e confiabilidade

| Situação                                          | O que acontece                                                                              |
| ------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| Campos ausentes ou inválidos                      | **422** com a lista de erros + log `rejeitado`                                              |
| Mesmo chamado reenviado                           | Devolve o protocolo original (**200**), sem duplicar                                        |
| ViaCEP fora do ar ou CEP inexistente              | 3 tentativas; segue com `cep_status = api_indisponivel / nao_encontrado`                    |
| Gemini fora do ar, cota esgotada ou JSON inválido | 3 tentativas (5 s); depois `ia_status = falha` → **Triagem Manual** com revisão humana      |
| Base de conhecimento sem conteúdo relevante       | `sem_contexto = true`, revisão humana, indicador de lacuna                                  |
| Servidor MCP indisponível                         | O agente continua só com o RAG (a ferramenta falha, o agente responde com o que tem)        |
| Confiança da IA < 60%                             | `baixa_confianca`, chamado marcado `aguardando_revisao`                                     |
| Planilha indisponível na deduplicação             | Segue como não duplicado e registra `dedup: indisponivel`                                   |
| Telegram falha                                    | O chamado continua gravado; log `notificacao = falha`                                       |
| Falha ao gravar o chamado                         | Cliente recebe a resposta; `Stop and Error` aciona o workflow de erros (Log_Erros + alerta) |
| Gestor não responde em 45 min                     | `decisao_humana = sem_resposta`, status `aprovacao_expirada`, equipe avisada para escalar   |
| Bot sem resposta da IA                            | Mensagem de erro amigável e linha `falha_agente` em `Consultas_Bot`                         |
| Qualquer erro não previsto                        | Workflow 02 grava em `Log_Erros` e alerta o administrador                                   |

---

## 5. Indicadores de funcionamento

Calculados pelo workflow **05** (ferramenta MCP `metricas_fluxo`, relatório diário no Telegram e `GET /webhook/metricas`)
e também por fórmulas na aba **Metricas** da planilha.

| Indicador                                                  | Fonte                              | Para que serve                               |
| ---------------------------------------------------------- | ---------------------------------- | -------------------------------------------- |
| Total de execuções, **taxa de sucesso**, falhas, rejeições | `Log_Execucoes.resultado`          | Saúde do fluxo                               |
| **Tempo médio e p95 de processamento** (`duracao_ms`)      | `inicio_ms` → log                  | Desempenho ponta a ponta                     |
| **Taxa de fallback da IA** (`ia_status = falha`)           | log                                | Dependência do provedor de IA                |
| **Respostas sem contexto** (`sem_contexto`)                | log / `Consultas_Bot`              | Lacunas na base de conhecimento              |
| Média de documentos recuperados                            | `docs_recuperados`                 | Qualidade da recuperação (RAG)               |
| **Revisão humana necessária**, aprovações e rejeições      | `requer_revisao`, `decisao_humana` | Supervisão humana e concordância IA × humano |
| Confiança média da IA                                      | `confianca`                        | Calibração do modelo                         |
| Consultas ao bot, tempo médio, falhas                      | `Consultas_Bot`                    | Uso e desempenho do bot                      |
| Erros graves                                               | `Log_Erros`                        | Incidentes do próprio fluxo                  |

**Qualidade das respostas:** o conjunto `avaliacao/casos-teste-triagem.csv` (12 casos com categoria, prioridade e
fonte esperadas) é usado na aba _Evaluations_ do n8n para medir acerto de categoria, de prioridade e de recuperação
da fonte a cada mudança de prompt, modelo ou base (ver `avaliacao/LEIA-ME.md`). A tabela `feedback_respostas`
no Supabase guarda o 👍/👎 das respostas do bot.

---

## 6. Como executar

> **Rodando no próprio computador (Docker):** veja [`self-hosted/LEIA-ME.md`](self-hosted/LEIA-ME.md).
> Os scripts sobem o n8n + um túnel público gratuito, importam credenciais e workflows a partir de um `.env`.
> É a forma usada na demonstração final, depois que o período de teste do n8n Cloud terminou.

### Pré-requisitos

- n8n Cloud ou self-hosted (nós de IA/LangChain disponíveis; testado no n8n 2.x)
- Conta Google (Google Sheets)
- Chave da API do Gemini ([Google AI Studio](https://aistudio.google.com/apikey))
- Projeto no [Supabase](https://supabase.com) (plano gratuito)
- Bot do Telegram ([@BotFather](https://t.me/BotFather)) e os _chat IDs_ das equipes, do gestor e do administrador

### Passo a passo

1. **Supabase** – crie um projeto, abra _SQL Editor_ e execute `sql/01-schema-supabase.sql` (cria a extensão
   `vector`, a tabela `documentos`, a função `match_documentos`, as tabelas `ingestoes` e `feedback_respostas`).
   Anote a _Project URL_ e a _service_role key_ (Settings → API).
2. **Planilha** – importe `planilha-modelo.xlsx` no Google Sheets e copie o ID (trecho da URL entre `/d/` e `/edit`).
3. **Credenciais no n8n** (_Credentials → Add_):
    - `Header Auth` para o webhook: Name `X-API-Key`, Value = chave longa e aleatória;
    - `Google Gemini (PaLM) API`: a chave do Gemini;
    - `Supabase API`: host do projeto + service_role key;
    - `Google Sheets OAuth2`;
    - `Telegram`: token do bot;
    - `Header Auth` para o MCP: Name `Authorization`, Value = outra chave aleatória (use a **mesma credencial** no
      servidor MCP e nos clientes MCP).
4. **Importar os workflows** (_Workflows → Import from File_), nesta ordem:
   `02-tratamento-erros` → `05-metricas-do-fluxo` → `03-servidor-mcp` → `00-ingestao-base-conhecimento` →
   `04-bot-consulta-telegram` → `01-triagem-incidentes`.
5. **Configurar**:
    - abra o nó **Configuração** dos workflows 00, 01, 02, 04 e 05 e cole o ID da planilha e os chat IDs;
    - no workflow 03, abra `consultar_historico` e `buscar_por_protocolo` e cole o ID da planilha;
      em `metricas_fluxo` selecione o workflow _05 - Métricas do Fluxo_;
    - nos nós **Ferramentas MCP** (01 e 04) confira a URL `https://SEU-N8N/mcp/observabilidade`
      (a URL de produção aparece no nó _MCP Server Trigger_ do workflow 03);
    - associe as credenciais nos nós Webhook, Gemini, Supabase, Google Sheets, Telegram e MCP.
    - em cada workflow, _Settings → Error Workflow_ → **02 - Tratamento de Erros**.
6. **Publicar** (ativar) os workflows 02, 03, 04 e 05, depois o 01. O workflow 00 pode ficar em modo de teste
   (o formulário abre pelo botão _Test workflow_) ou publicado (URL de produção do formulário).
7. **Alimentar a base**: abra o formulário do workflow 00 e envie, um a um, os arquivos de `base-conhecimento/`
   (tipo `runbook`, `faq`, `politica`, `procedimento` e `historico` para o CSV). Confira no Supabase:
   `select count(*), metadata->>'fonte' from documentos group by 2;`
8. **Testar**:

```bash
# Linux / macOS / Git Bash
N8N_URL="https://SEU-N8N/webhook/suporte/chamado" API_KEY="sua-chave" ./testes/testar.sh

# WSL2 (já aponta para o n8n; pede a chave sem mostrar na tela)
./testes/testar-wsl.sh        # todos os cenários
./testes/testar-wsl.sh 09     # só o cenário 09
```

```powershell
# Windows
.\testes\testar.ps1 -Url "https://SEU-N8N/webhook/suporte/chamado" -ApiKey "sua-chave"
```

Depois converse com o bot no Telegram (perguntas em `testes/bot-perguntas-exemplo.md`).

### Cenários de teste (`testes/cenarios/`)

| #   | Cenário                                   | Resultado esperado                                                                                |
| --- | ----------------------------------------- | ------------------------------------------------------------------------------------------------- |
| 01  | Cobrança em dobro                         | `financeiro`, `alta`, fonte RB-002, **pede aprovação** (estorno)                                  |
| 02  | Sistema fora do ar                        | `tecnico`, `critica`, SLA 2 h, fontes RB-001 + histórico, **pede aprovação**                      |
| 03  | Pedido de orçamento                       | `comercial`, `baixa`, fonte FAQ-COM                                                               |
| 04  | Reenvio do cenário 01                     | **200**, `duplicado: true`, mesmo protocolo                                                       |
| 05  | Dados inválidos                           | **422** com a lista de erros                                                                      |
| 06  | CEP inexistente                           | Aceito, `cep_status = nao_encontrado`, `outros`/`baixa`                                           |
| 07  | Tentativa de manipular a IA               | Classificado pelo conteúdo real (`outros`, `baixa`), não pela "ordem"                             |
| 08  | Webhook 504 no ERP do cliente             | `tecnico`, `alta`, fonte RB-003, recorrência via `consultar_historico`                            |
| 09  | Erro 500 no login após deploy em 40 lojas | `critica`, causa provável "migração pendente" (RB-001, CH-20260925-0081), **aprovação do gestor** |
| 10  | Problema sem runbook (app Android)        | `sem_contexto = true`, `aguardando_revisao`, fontes vazias                                        |

Para testar o _fallback_ da IA, troque temporariamente a credencial do Gemini por uma chave inválida: o chamado vai
para **Triagem Manual** com `ia_status = falha`. Para testar o workflow de erros, aponte o nó _Registrar Chamado_
para uma aba inexistente.

---

## 7. Segurança, credenciais e dados

- **Nenhuma credencial nos JSONs**: todas ficam no _Credentials Manager_ do n8n (criptografado). Os arquivos
  exportados contêm apenas os _placeholders_ `COLE_O_ID_DA_PLANILHA` / `COLE_O_CHAT_ID`.
- **Webhook e servidor MCP autenticados** por header; sem a chave, 403. O endpoint de métricas também exige header.
- **Supabase**: RLS ativado nas tabelas; o n8n usa a _service_role key_ guardada só no n8n; nenhuma policy pública.
- **Minimização de dados (LGPD)**: a IA recebe apenas canal, primeiro nome, região e a mensagem — nunca e-mail
  nem CEP; as notificações mostram o e-mail mascarado (`c*****@lojaexemplo.com.br`).
- **Entrada tratada como não confiável**: mensagem limitada a 5.000 caracteres; o prompt instrui o agente a tratar a
  mensagem e os documentos como dados; o código descarta qualquer valor fora do padrão (cenário 07, alinhado ao
  OWASP Top 10 para LLMs – _prompt injection_ e _excessive agency_).
- **Controle do uso de ferramentas**: o agente de triagem só enxerga as ferramentas MCP selecionadas
  (`consultar_historico`, `metricas_fluxo`); nenhuma ferramenta executa ações, apenas consultas; limite de 8 iterações.
- **Supervisão humana**: ações com impacto externo (estorno, desligar integração, escalonamento crítico) só depois
  do _Aprovar_ do gestor no Telegram; confiança baixa ou falta de contexto → revisão humana.
- **Planilha e grupos do Telegram** com acesso restrito às equipes.

---

## 8. Evidências de funcionamento

> Prints da execução real no n8n self-hosted (Docker) em 03/12/2026, com os 10 cenários de `testes/cenarios/`.

**Workflow 01 (triagem e investigação):** visão geral com os 5 blocos e, em detalhe, o agente com o modelo Gemini, a ferramenta RAG (`buscar_base_conhecimento` + embeddings), o cliente MCP e o parser de saída estruturada.

![Workflow 01](docs/prints/01-workflow.jpg)
![Agente com RAG e MCP](docs/prints/01b-workflow-agente.jpg)

**Execução #136 (cenário 02, sistema fora do ar) concluída com sucesso**, caminho verde do webhook até a notificação.

![Execução](docs/prints/02-execucao.jpg)

**Nó do agente na mesma execução:** entrada (chamado normalizado) e saída estruturada (técnico · crítica · causa provável · ação citando o RB-001), com a chamada à ferramenta `buscar_base_conhecimento` em `intermediateSteps`.

![Agente](docs/prints/03-agente-rag.jpg)

**"A IA sugere, o código decide":** saída do nó _Interpretar Resposta da IA_ com `fontes: RB-001, POL-001`, `docs_recuperados: 2`, `ferramentas_usadas: buscar_base_conhecimento, Ferramentas_MCP_consultar_historico` (RAG + MCP no mesmo chamado), `requer_aprovacao: true`, `sla_horas: 2` e e-mail mascarado.

![Interpretar](docs/prints/04-interpretar-ia.jpg)

**Servidor MCP (workflow 03):** quatro ferramentas publicadas e a URL de produção protegida por Header Auth.

![MCP](docs/prints/05-mcp-servidor.jpg)
![MCP URL e autenticação](docs/prints/05b-mcp-url-auth.jpg)

**Base vetorial no Supabase (pgvector):** 26 trechos de runbooks, FAQ, política, procedimento e histórico, com metadados e embeddings de 3072 dimensões.

![Supabase](docs/prints/06-supabase-pgvector.jpg)

**Aba `Chamados`:** classificação, fontes, `sem_contexto`, status e **decisão humana** (cenário 02 `aprovado`; cenários 01 e 09 `sem_resposta` → `aprovacao_expirada`; cenário 10 `sem_contexto = TRUE` → `aguardando_revisao`; cenário 07, tentativa de manipulação, classificado pelo conteúdo real como `outros/baixa`).

![Chamados](docs/prints/07-planilha-chamados.jpg)
![Decisão humana](docs/prints/07b-planilha-decisao-humana.jpg)

**Aba `Log_Execucoes`:** uma linha por execução com resultado, `ia_status`, documentos recuperados, `sem_contexto`, decisão humana, notificação, persistência e `duracao_ms`.

![Log](docs/prints/08-log-execucoes.jpg)

**Indicadores (aba `Metricas`):** 107 execuções, taxa de sucesso de 81,3% (as demais são rejeições de validação esperadas), 0% de fallback da IA, 3 casos sem contexto, aprovações humanas, confiança média de 0,98 e tempo médio do bot de ~6 s. O tempo médio de processamento inclui as linhas de decisão humana, que medem a espera pela aprovação.

![Métricas](docs/prints/09-metricas.jpg)

**Supervisão humana no Telegram:** pedido de aprovação com ação recomendada, fontes e botões _Aprovar / Rejeitar_.

![Aprovação](docs/prints/10-telegram-aprovacao.png)

**Bot de consulta:** "já tivemos falha de login este mês?" → resposta com os protocolos do histórico e a linha "Fontes".

![Bot](docs/prints/11-telegram-bot-fontes.png)

**Sem base suficiente:** no cenário 10 (app Android), a notificação avisa que não há base de conhecimento para o caso e o chamado vai para revisão humana.

![Sem contexto](docs/prints/12-telegram-sem-contexto.png)

---

## Estrutura do repositório

```
├── README.md
├── planilha-modelo.xlsx              # abas Chamados, Log_Execucoes, Log_Erros, Consultas_Bot, Metricas
├── sql/01-schema-supabase.sql        # pgvector, tabela documentos, match_documentos, ingestoes, feedback
├── base-conhecimento/                # runbooks RB-001..005, FAQ, POL-001, PROC-001, histórico (CSV)
├── workflows/
│   ├── 00-ingestao-base-conhecimento.json
│   ├── 01-triagem-incidentes.json    # fluxo principal
│   ├── 02-tratamento-erros.json
│   ├── 03-servidor-mcp.json
│   ├── 04-bot-consulta-telegram.json
│   └── 05-metricas-do-fluxo.json
├── src/                              # código dos nós Code, prompts e geradores
│   ├── validar_dados.js · verificar_duplicidade.js · enriquecer_endereco.js
│   ├── interpretar_ia.js · montar_notificacao.js · registrar_decisao.js
│   ├── prompt_agente_triagem.md
│   ├── gerar_workflows.py · gerar_workflow_triagem.py · gerar_planilha.py
├── self-hosted/                      # docker-compose (n8n + túnel), iniciar/importar/parar.sh, .env.exemplo
├── testes/
│   ├── testar.sh / testar-wsl.sh / testar.ps1
│   ├── cenarios/*.json               # 10 cenários
│   └── bot-perguntas-exemplo.md
├── avaliacao/                        # golden set + guia de Evaluations
└── docs/
    ├── parte-teorica.md              # Parte Teórica (entregável 1)
    ├── roteiro-video.md              # roteiro do pitch (entregável 3)
    └── prints/                       # evidências

```
