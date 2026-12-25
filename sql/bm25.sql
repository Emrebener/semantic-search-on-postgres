-- Any word may appear, and rare words count for more (pg_textsearch extension).
SELECT id
FROM questions
ORDER BY (title || ' ' || body) <@> to_bm25query(%(text)s, 'questions_bm25_idx')
LIMIT %(limit)s;
