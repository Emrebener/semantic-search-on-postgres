"""Load the questions, the queries and their vectors into Postgres."""

import argparse
import time

import numpy as np

import dataset
import db
from embed import MODELS, folder


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--keep-banners",
        action="store_true",
        help="leave the leaked answers in, to see what they do to the scores",
    )
    args = parser.parse_args()

    questions = dataset.questions(args.keep_banners)
    queries = dataset.queries()
    files = folder(args.keep_banners)

    # Models you haven't embedded with yet are left empty.
    models = [key for key in MODELS if (files / f"questions-{key}.npy").exists()]
    columns = "".join(f", embedding_{key}" for key in models)
    question_vectors = [np.load(files / f"questions-{key}.npy") for key in models]
    query_vectors = [np.load(files / f"queries-{key}.npy") for key in models]

    with db.connect() as conn:
        conn.execute((db.SQL / "schema.sql").read_text())

    # A new connection, because a cursor only learns types that existed when it opened.
    with db.connect() as conn, conn.cursor() as cur:
        with cur.copy(f"COPY questions (id, title, body{columns}) FROM STDIN") as copy:
            for row, *vectors in zip(questions, *question_vectors):
                copy.write_row((*row, *vectors))
        with cur.copy(f"COPY queries (id, text, split{columns}) FROM STDIN") as copy:
            for row, *vectors in zip(queries, *query_vectors):
                copy.write_row((*row, *vectors))
        with cur.copy("COPY matches (query_id, question_id) FROM STDIN") as copy:
            for row in dataset.matches():
                copy.write_row(row)
        print(f"{len(questions):,} questions, {len(queries):,} queries, vectors: {models or 'none'}")

        for name, statement in db.statements("indexes.sql"):
            start = time.perf_counter()
            conn.execute(statement)
            size = conn.execute("SELECT pg_size_pretty(pg_relation_size(%s))", (name,)).fetchone()
            print(f"{name:24} {time.perf_counter() - start:6.1f} s  {size[0]:>8}")
        conn.execute("VACUUM ANALYZE questions")


if __name__ == "__main__":
    main()
