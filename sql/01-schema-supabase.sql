-- =====================================================================
--  Observabilidade Inteligente – esquema do Supabase (PostgreSQL + pgvector)
--  Execute no SQL Editor do Supabase (Database → SQL Editor → New query).
--
--  Modelo de embedding: Google  models/gemini-embedding-001  (3072 dimensões)
--  Obs.: o nó "Embeddings Google Gemini" do n8n usa esse modelo por padrão.
--  Se você trocar o modelo de embedding, ajuste o tamanho do vector() aqui.
-- =====================================================================

-- 1) Extensão de vetores
create extension if not exists vector with schema extensions;

-- 2) Tabela da base de conhecimento (formato esperado pelo nó Supabase Vector Store)
create table if not exists public.documentos (
  id         bigserial primary key,
  content    text,                 -- trecho do documento (chunk)
  metadata   jsonb,                -- origem, tipo, equipe, versão...
  embedding  extensions.vector(3072),
  criado_em  timestamptz default now()
);

-- Índice por metadados (filtros como {"tipo":"runbook"})
create index if not exists documentos_metadata_idx
  on public.documentos using gin (metadata);

-- Obs.: índices HNSW/IVFFlat do pgvector aceitam no máximo 2000 dimensões.
-- Para o protótipo (centenas de trechos) a busca exata é rápida o suficiente.
-- Em produção, use um modelo de 768/1536 dimensões ou o tipo halfvec e crie:
--   create index on public.documentos using hnsw ((embedding::halfvec(3072)) halfvec_cosine_ops);

-- 3) Função de busca por similaridade (chamada pelo n8n: "Query Name" = match_documentos)
create or replace function public.match_documentos (
  query_embedding extensions.vector(3072),
  match_count     int   default 5,
  filter          jsonb default '{}'
)
returns table (
  id         bigint,
  content    text,
  metadata   jsonb,
  similarity float
)
language plpgsql
as $$
begin
  return query
  select
    d.id,
    d.content,
    d.metadata,
    1 - (d.embedding <=> query_embedding) as similarity   -- similaridade de cosseno
  from public.documentos d
  where d.metadata @> filter
  order by d.embedding <=> query_embedding
  limit match_count;
end;
$$;

-- 4) Histórico de ingestões (rastreabilidade do que entrou na base)
create table if not exists public.ingestoes (
  id          bigserial primary key,
  fonte       text,          -- nome do arquivo ou "chamados_resolvidos"
  tipo        text,          -- runbook | faq | politica | chamado_resolvido
  trechos     int,
  executado_por text,
  execucao_id text,
  criado_em   timestamptz default now()
);

-- 5) Feedback sobre as respostas do bot (qualidade das respostas)
create table if not exists public.feedback_respostas (
  id          bigserial primary key,
  chat_id     text,
  pergunta    text,
  resposta    text,
  util        boolean,       -- true = 👍, false = 👎
  comentario  text,
  criado_em   timestamptz default now()
);

-- 6) Visão com os indicadores da base (consultada pelo MCP / dashboard)
create or replace view public.v_indicadores_base as
select
  (select count(*) from public.documentos)                          as total_trechos,
  (select count(distinct metadata->>'fonte') from public.documentos) as total_fontes,
  (select count(*) from public.documentos where metadata->>'tipo' = 'chamado_resolvido') as trechos_historico,
  (select max(criado_em) from public.documentos)                    as ultima_ingestao,
  (select count(*) filter (where util) from public.feedback_respostas)       as feedback_positivo,
  (select count(*) filter (where not util) from public.feedback_respostas)   as feedback_negativo;

-- 7) Segurança: RLS ligado; o n8n acessa com a service_role key (bypassa RLS).
alter table public.documentos          enable row level security;
alter table public.ingestoes           enable row level security;
alter table public.feedback_respostas  enable row level security;

-- Leitura pública NÃO é liberada (nenhuma policy para anon).
-- Se precisar de leitura via anon key, crie uma policy explícita de SELECT.
