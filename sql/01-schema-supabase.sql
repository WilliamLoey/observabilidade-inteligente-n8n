-- =====================================================================
--  Smart Observability – Supabase schema (PostgreSQL + pgvector)
--  Run it in the Supabase SQL Editor (Database → SQL Editor → New query).
--
--  Embedding model: Google  models/gemini-embedding-001  (3072 dimensions)
--  Note: n8n's "Embeddings Google Gemini" node uses this model by default.
--  If you change the embedding model, adjust the vector() size here.
-- =====================================================================

-- 1) Vector extension
create extension if not exists vector with schema extensions;

-- 2) Knowledge base table (format expected by the Supabase Vector Store node)
create table if not exists public.documents (
  id         bigserial primary key,
  content    text,                 -- document chunk
  metadata   jsonb,                -- source, type, team, version...
  embedding  extensions.vector(3072),
  created_at timestamptz default now()
);

-- Metadata index (filters such as {"type":"runbook"})
create index if not exists documents_metadata_idx
  on public.documents using gin (metadata);

-- Note: pgvector HNSW/IVFFlat indexes accept at most 2000 dimensions.
-- For the prototype (hundreds of chunks) exact search is fast enough.
-- In production, use a 768/1536-dimension model or the halfvec type and create:
--   create index on public.documents using hnsw ((embedding::halfvec(3072)) halfvec_cosine_ops);

-- 3) Similarity search function (called by n8n: "Query Name" = match_documents)
create or replace function public.match_documents (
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
    1 - (d.embedding <=> query_embedding) as similarity   -- cosine similarity
  from public.documents d
  where d.metadata @> filter
  order by d.embedding <=> query_embedding
  limit match_count;
end;
$$;

-- 4) Ingestion history (traceability of what went into the knowledge base)
create table if not exists public.ingestions (
  id           bigserial primary key,
  source       text,          -- file name or "resolved_tickets"
  type         text,          -- runbook | faq | policy | procedure | history | resolved_ticket
  chunks       int,
  executed_by  text,
  execution_id text,
  created_at   timestamptz default now()
);

-- 5) Feedback on the bot's answers (answer quality)
create table if not exists public.answer_feedback (
  id          bigserial primary key,
  chat_id     text,
  question    text,
  answer      text,
  helpful     boolean,       -- true = 👍, false = 👎
  comment     text,
  created_at  timestamptz default now()
);

-- 6) View with knowledge base indicators (queried by MCP / dashboard)
create or replace view public.v_knowledge_base_stats as
select
  (select count(*) from public.documents)                           as total_chunks,
  (select count(distinct metadata->>'source') from public.documents) as total_sources,
  (select count(*) from public.documents where metadata->>'type' = 'resolved_ticket') as history_chunks,
  (select max(created_at) from public.documents)                    as last_ingestion,
  (select count(*) filter (where helpful) from public.answer_feedback)     as positive_feedback,
  (select count(*) filter (where not helpful) from public.answer_feedback) as negative_feedback;

-- 7) Security: RLS on; n8n connects with the service_role key (bypasses RLS).
alter table public.documents        enable row level security;
alter table public.ingestions       enable row level security;
alter table public.answer_feedback  enable row level security;

-- Public read access is NOT granted (no policy for anon).
-- If you need reads through the anon key, create an explicit SELECT policy.
