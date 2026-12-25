-- Both searches in one query, merged by rank (reciprocal rank fusion).
-- A question at rank r in a list earns weight / (60 + r) from that list.
WITH keyword AS (
    SELECT id, row_number() OVER (ORDER BY score, id) AS rank
    FROM (
        SELECT id, (title || ' ' || body) <@> to_bm25query(%(text)s, 'questions_bm25_idx') AS score
        FROM questions
        ORDER BY score
        LIMIT 100
    ) AS top
    WHERE score < 0  -- 0 means that no word matched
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
