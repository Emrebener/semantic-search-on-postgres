CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_textsearch;

DROP TABLE IF EXISTS questions, queries, matches;

CREATE TABLE questions (
    id    integer PRIMARY KEY,
    title text NOT NULL,
    body  text NOT NULL,

    -- What built-in full-text search reads. Title words get weight A, body words B.
    search tsvector GENERATED ALWAYS AS (
        setweight(to_tsvector('english', title), 'A') ||
        setweight(to_tsvector('english', body), 'B')
    ) STORED,

    -- What semantic search reads: title and body as one vector, from two models.
    embedding_small vector(384),   -- bge-small-en-v1.5
    embedding_large vector(1024)   -- Qwen3-Embedding-0.6B
);

-- 'tune' and 'test' are the benchmark's own queries: 'tune' for choosing settings,
-- 'test' for reporting results. No query is used for both.
-- 'flag' and 'error' are exact lookups made from the questions (see lookups.py).
CREATE TABLE queries (
    id    integer PRIMARY KEY,
    text  text NOT NULL,
    split text NOT NULL CHECK (split IN ('tune', 'test', 'flag', 'error')),
    embedding_small vector(384),
    embedding_large vector(1024)
);

-- The correct answers. For the benchmark's queries, users marked these as duplicates.
CREATE TABLE matches (
    query_id    integer REFERENCES queries,
    question_id integer REFERENCES questions,
    PRIMARY KEY (query_id, question_id)
);
