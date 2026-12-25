-- Compare the query with every question. The '+ 0' keeps Postgres off the index.
SELECT id
FROM questions
ORDER BY ({embedding} <=> %(vector)s) + 0
LIMIT %(limit)s;
