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
    ) STORED
);

-- The benchmark's test queries. 'tune' queries are for choosing settings,
-- 'test' queries are for reporting results. No query is used for both.
CREATE TABLE queries (
    id    integer PRIMARY KEY,
    text  text NOT NULL,
    split text NOT NULL CHECK (split IN ('tune', 'test'))
);

-- Which questions Stack Exchange users marked as duplicates of which query.
CREATE TABLE matches (
    query_id    integer REFERENCES queries,
    question_id integer REFERENCES questions,
    PRIMARY KEY (query_id, question_id)
);
