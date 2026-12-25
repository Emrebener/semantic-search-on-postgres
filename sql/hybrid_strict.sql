-- Both searches in one query, merged by rank (reciprocal rank fusion).
-- A question at rank r in a list earns weight / (60 + r) from that list.
--
-- The keyword half requires every word. For most plain-language questions it
-- finds nothing and stays out of the way. For a flag or an error it is precise.
WITH keyword AS (
    SELECT id, row_number() OVER (ORDER BY score DESC, id) AS rank
    FROM (
        SELECT id, ts_rank(search, query, 1) AS score
        FROM questions, plainto_tsquery('english', %(text)s) AS query
        WHERE search @@ query
        ORDER BY score DESC, id
        LIMIT 100
    ) AS top
),
semantic AS (
    SELECT id, row_number() OVER (ORDER BY distance, id) AS rank
    FROM (
        SELECT id, {embedding} <=> %(vector)s AS distance
        FROM questions
        ORDER BY distance
        LIMIT 100
    ) AS top
)
SELECT id
FROM keyword FULL JOIN semantic USING (id)
ORDER BY
    coalesce(%(keyword_weight)s / (60 + keyword.rank), 0)
    + coalesce((1 - %(keyword_weight)s) / (60 + semantic.rank), 0) DESC,
    id
LIMIT %(limit)s;
