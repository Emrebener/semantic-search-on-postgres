"""Run every test query through every setup and score the results."""

import argparse
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import numpy as np

import db
import rerank
from scoring import interval, mean, ndcg, recall
from setups import RERANK_DEPTH, SETUPS, Setup

DEPTH = 100
CONNECTIONS = 8


@dataclass
class Query:
    id: int
    text: str
    correct: set[int]
    vectors: dict[str, np.ndarray]


def read_queries(split: str) -> list[Query]:
    with db.connect() as conn:
        rows = conn.execute(
            """
            SELECT q.id, q.text, array_agg(m.question_id), q.embedding_small, q.embedding_large
            FROM queries q JOIN matches m ON m.query_id = q.id
            WHERE q.split = %s
            GROUP BY q.id
            ORDER BY q.id
            """,
            (split,),
        ).fetchall()
    return [
        Query(id, text, set(correct), {"small": small, "large": large})
        for id, text, correct, small, large in rows
    ]


def statement(setup: Setup) -> str:
    return (db.SQL / setup.sql).read_text().replace("{embedding}", f"embedding_{setup.vectors}")


def parameters(setup: Setup, query: Query, limit: int) -> dict:
    return {
        "text": query.text,
        "vector": query.vectors.get(setup.vectors),
        "keyword_weight": setup.keyword_weight,
        "limit": limit,
    }


def run(setup: Setup, queries: list[Query]) -> list[list[int]]:
    """The ids each query returns, best first, in the order of `queries`."""
    sql = statement(setup)
    local = threading.local()

    def search(query: Query) -> list[int]:
        if not hasattr(local, "conn"):
            local.conn = db.connect()
        return [id for (id,) in local.conn.execute(sql, parameters(setup, query, DEPTH))]

    with ThreadPoolExecutor(CONNECTIONS) as pool:
        ranked = list(pool.map(search, queries))
    return rerank_all(setup.reranker, queries, ranked) if setup.reranker else ranked


def rerank_all(size: str, queries: list[Query], ranked: list[list[int]]) -> list[list[int]]:
    """Reorder the first results of every query and leave the rest where they are."""
    wanted = sorted({id for ids in ranked for id in ids[:RERANK_DEPTH]})
    with db.connect() as conn:
        texts = dict(
            conn.execute(
                "SELECT id, title || ' ' || body FROM questions WHERE id = ANY(%s)", (wanted,)
            ).fetchall()
        )
    pairs = {
        (query.id, id): (query.text, texts[id])
        for query, ids in zip(queries, ranked)
        for id in ids[:RERANK_DEPTH]
    }
    scores = rerank.score_pairs(size, pairs)
    return [
        sorted(ids[:RERANK_DEPTH], key=lambda id: -scores[query.id, id]) + ids[RERANK_DEPTH:]
        for query, ids in zip(queries, ranked)
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["tune", "test", "flag", "error"], default="test")
    parser.add_argument("--setup", choices=SETUPS, action="append", metavar="NAME")
    parser.add_argument(
        "--against", choices=SETUPS, metavar="NAME", help="show the nDCG difference with this setup"
    )
    args = parser.parse_args()

    queries = read_queries(args.split)

    def ndcgs(ranked: list[list[int]]) -> list[float]:
        return [ndcg(ids, query.correct) for ids, query in zip(ranked, queries)]

    baseline = ndcgs(run(SETUPS[args.against], queries)) if args.against else None
    print(f"{len(queries)} {args.split} queries\n")
    print(f"{'setup':40} {'nDCG@10':>8} {'recall@10':>10} {'recall@100':>11} {'empty':>6}")
    for name in args.setup or SETUPS:
        ranked = run(SETUPS[name], queries)
        pairs = [(ids, query.correct) for ids, query in zip(ranked, queries)]
        scores = ndcgs(ranked)
        line = (
            f"{name:40} {mean(scores):8.3f}"
            f" {mean([recall(*pair) for pair in pairs]):10.3f}"
            f" {mean([recall(*pair, k=100) for pair in pairs]):11.3f}"
            f" {sum(not ids for ids in ranked):6}"
        )
        if baseline:
            differences = [new - old for new, old in zip(scores, baseline)]
            low, high = interval(differences)
            line += f"   {mean(differences):+.3f} [{low:+.3f}, {high:+.3f}]"
        print(line, flush=True)


if __name__ == "__main__":
    main()
