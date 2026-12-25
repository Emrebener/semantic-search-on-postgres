CREATE INDEX questions_search_idx ON questions USING gin (search);

CREATE INDEX questions_bm25_idx ON questions
    USING bm25 ((title || ' ' || body)) WITH (text_config = 'english');

ANALYZE questions;
