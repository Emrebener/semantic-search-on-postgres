-- Built after loading, one statement at a time, so each build can be timed.
CREATE INDEX questions_search_idx ON questions USING gin (search);

CREATE INDEX questions_bm25_idx ON questions
    USING bm25 ((title || ' ' || body)) WITH (text_config = 'english');

CREATE INDEX questions_small_idx ON questions USING hnsw (embedding_small vector_cosine_ops);

CREATE INDEX questions_large_idx ON questions USING hnsw (embedding_large vector_cosine_ops);
