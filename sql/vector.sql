-- Walk the HNSW index instead: nearly the same answers, far fewer comparisons.
SELECT id
FROM questions
ORDER BY {embedding} <=> %(vector)s
LIMIT %(limit)s;
