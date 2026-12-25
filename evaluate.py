"""Run every test query through every setup and score the results."""

import argparse
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import db
from scoring import mean, ndcg, recall

# The setups, by the name the results table uses. Each is one file in sql/.
SETUPS = {
    "keyword, all words": "keyword_all_words.sql",
    "keyword, any word": "keyword_any_word.sql",
    "BM25": "bm25.sql",
}
DEPTH = 100
CONNECTIONS = 8


@dataclass
class Query:
    id: int
    text: str
    correct: set[int]


def read_queries(split: str) -> list[Query]:
    with db.connect() as conn:
        rows = conn.execute(
            """
            SELECT q.id, q.text, array_agg(m.question_id)
            FROM queries q JOIN matches m ON m.query_id = q.id
            WHERE q.split = %s
            GROUP BY q.id
            ORDER BY q.id
            """,
            (split,),
        ).fetchall()
    return [Query(id, text, set(correct)) for id, text, correct in rows]


def run(setup: str, queries: list[Query]) -> list[list[int]]:
    """The ids each query returns, best first, in the order of `queries`."""
    sql = (db.SQL / SETUPS[setup]).read_text()
    local = threading.local()

    def search(query: Query) -> list[int]:
        if not hasattr(local, "conn"):
            local.conn = db.connect()
        rows = local.conn.execute(sql, {"text": query.text, "limit": DEPTH})
        return [id for (id,) in rows]

    with ThreadPoolExecutor(CONNECTIONS) as pool:
        return list(pool.map(search, queries))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["tune", "test"], default="test")
    parser.add_argument("--setup", choices=SETUPS, action="append")
    args = parser.parse_args()

    queries = read_queries(args.split)
    print(f"{len(queries)} {args.split} queries\n")
    print(f"{'setup':28} {'nDCG@10':>8} {'recall@10':>10} {'recall@100':>11} {'no results':>11}")
    for setup in args.setup or SETUPS:
        ranked = run(setup, queries)
        pairs = [(ids, query.correct) for ids, query in zip(ranked, queries)]
        print(
            f"{setup:28}"
            f" {mean([ndcg(*pair) for pair in pairs]):8.3f}"
            f" {mean([recall(*pair) for pair in pairs]):10.3f}"
            f" {mean([recall(*pair, k=100) for pair in pairs]):11.3f}"
            f" {sum(not ids for ids in ranked):11}"
        )


if __name__ == "__main__":
    main()
