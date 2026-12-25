-- Any word may appear. Postgres has no function for this, so swap & for |.
WITH q AS (
    SELECT replace(plainto_tsquery('english', %(text)s)::text, '&', '|')::tsquery AS query
)
SELECT id
FROM questions, q
WHERE search @@ query
ORDER BY ts_rank(search, query, 1) DESC, id
LIMIT %(limit)s;
