-- Every word must appear. This is what plainto_tsquery gives you by default.
SELECT id
FROM questions, plainto_tsquery('english', %(text)s) AS query
WHERE search @@ query
ORDER BY ts_rank(search, query, 1) DESC, id
LIMIT %(limit)s;
