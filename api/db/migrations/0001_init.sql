-- Skim initial schema (Plan 1 scope: documents + chunks only).
-- Users/sessions/chats/messages arrive in Plan 3.

create extension if not exists vector;

create table if not exists documents (
    id             uuid primary key default gen_random_uuid(),
    title          text not null,
    source_type    text not null,               -- 'pdf' | 'docx' | 'pptx' | 'url' | 'txt'
    storage_key    text not null,               -- path in the 'documents' storage bucket
    page_count     integer not null default 0,
    status         text not null default 'ready', -- 'parsing' | 'ready' | 'failed'
    created_at     timestamptz not null default now(),
    expires_at     timestamptz                  -- null = permanent (populated for anon in Plan 3)
);

create table if not exists chunks (
    id             uuid primary key default gen_random_uuid(),
    document_id    uuid not null references documents(id) on delete cascade,
    page_number    integer not null,
    text           text not null,
    embedding      vector(1024) not null,
    char_start     integer not null,
    char_end       integer not null,
    created_at     timestamptz not null default now()
);

create index if not exists chunks_document_id_idx on chunks(document_id);

-- HNSW index for pgvector cosine similarity
create index if not exists chunks_embedding_hnsw_idx
    on chunks
    using hnsw (embedding vector_cosine_ops)
    with (m = 16, ef_construction = 64);

-- Full-text search index (used by hybrid retrieval in Plan 2)
create index if not exists chunks_text_fts_idx
    on chunks
    using gin (to_tsvector('english', text));
