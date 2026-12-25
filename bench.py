"""Measure latency and disk use. Run it while the machine has nothing else to do.

Everything runs one query at a time on one connection, with the data in memory.
That gives the time a single user waits, not how many users the server can take.
"""

import argparse
import statistics
import time

import db
import embed
import rerank
from evaluate import parameters, read_queries, statement
from setups import RERANK_DEPTH, SETUPS

QUERIES = 200
MODEL_QUERIES = {"cuda": 100, "cpu": 15}


def milliseconds(action, items) -> tuple[float, float]:
    """The median and the 95th percentile over all items."""
    times = []
    for item in items:
        start = time.perf_counter()
        action(item)
        times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times), statistics.quantiles(times, n=20)[-1]


def show(label: str, times: tuple[float, float]) -> None:
    print(f"{label:44} {times[0]:9.1f} {times[1]:9.1f}", flush=True)


def bench_sql(queries) -> None:
    with db.connect() as conn:
        for name, setup in SETUPS.items():
            if setup.reranker:
                continue
            sql = statement(setup)

            def search(query):
                conn.execute(sql, parameters(setup, query, 10)).fetchall()

            milliseconds(search, queries[:50])  # Warm up.
            show(name, milliseconds(search, queries))


def bench_models(queries, device: str) -> None:
    sample = queries[: MODEL_QUERIES[device]]
    for size, model in embed.MODELS.items():
        encoder = embed.load_model(model, device)

        def encode(query):
            encoder.encode(model.query_prefix + query.text, normalize_embeddings=True)

        milliseconds(encode, sample[:5])
        show(f"embed the query, {size} model, {device}", milliseconds(encode, sample))
        del encoder

    setup = SETUPS["vectors small"]
    with db.connect() as conn:
        posts = {
            query.id: conn.execute(
                "SELECT title || ' ' || body FROM questions WHERE id = ANY(%s)",
                ([id for (id,) in conn.execute(
                    statement(setup), parameters(setup, query, RERANK_DEPTH)
                )],),
            ).fetchall()
            for query in sample
        }
    for size in rerank.MODELS:
        model = rerank.load_model(size, device)

        def reorder(query):
            model.predict([(query.text, post) for (post,) in posts[query.id]], batch_size=RERANK_DEPTH)

        milliseconds(reorder, sample[:2])
        show(f"rerank {RERANK_DEPTH} results, {size} model, {device}", milliseconds(reorder, sample))
        del model


def show_disk_use() -> None:
    with db.connect() as conn:
        row = conn.execute(
            """
            SELECT sum(pg_column_size(title) + pg_column_size(body)), sum(pg_column_size(search)),
                   sum(pg_column_size(embedding_small)), sum(pg_column_size(embedding_large))
            FROM questions
            """
        ).fetchone()
        for label, size in zip(("text", "search column", "small vectors", "large vectors"), row):
            print(f"{label:28} {size / 1e6:7.0f} MB")
        for name, _ in db.statements("indexes.sql"):
            size = conn.execute("SELECT pg_relation_size(%s)", (name,)).fetchone()[0]
            print(f"{name:28} {size / 1e6:7.0f} MB")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("part", choices=["sql", "cuda", "cpu", "disk"])
    part = parser.parse_args().part
    if part == "disk":
        return show_disk_use()
    queries = read_queries("test")[:QUERIES]
    print(f"{'':44} {'median ms':>9} {'p95 ms':>9}")
    bench_sql(queries) if part == "sql" else bench_models(queries, part)


if __name__ == "__main__":
    main()
