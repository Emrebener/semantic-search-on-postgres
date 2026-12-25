"""Download CQADupStack's Unix & Linux set and load it into Postgres."""

import argparse
import hashlib
import json

from huggingface_hub import hf_hub_download

import db
from clean import letters, strip_banner

# Pinned, so that everyone who runs this gets the same rows.
DATASET = "mteb/cqadupstack-unix"
REVISION = "3197b09145642430d9db451fcdc1e1987e54d74c"
TUNE_QUERIES = 272  # The other 800 are the test set.


def read_jsonl(name: str) -> list[dict]:
    path = hf_hub_download(DATASET, name, repo_type="dataset", revision=REVISION)
    with open(path, encoding="utf-8") as lines:
        return [json.loads(line) for line in lines]


def split_queries(queries: list[dict]) -> dict[str, str]:
    """Assign each query to 'tune' or 'test' by hash, so the split never changes."""
    shuffled = sorted(queries, key=lambda q: hashlib.md5(q["_id"].encode()).digest())
    return {
        q["_id"]: "tune" if position < TUNE_QUERIES else "test"
        for position, q in enumerate(shuffled)
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--keep-banners",
        action="store_true",
        help="leave the leaked answers in, to see what they do to the scores",
    )
    args = parser.parse_args()

    corpus = read_jsonl("corpus.jsonl")
    queries = read_jsonl("queries.jsonl")
    matches = read_jsonl("qrels/test.jsonl")
    splits = split_queries(queries)
    if not args.keep_banners:
        titles = {letters(doc["title"]) for doc in corpus} | {letters(q["text"]) for q in queries}
        for doc in corpus:
            doc["text"] = strip_banner(doc["text"], titles)

    with db.connect() as conn:
        db.run_file(conn, "schema.sql")
        with conn.cursor() as cur:
            with cur.copy("COPY questions (id, title, body) FROM STDIN") as copy:
                for doc in corpus:
                    copy.write_row((doc["_id"], doc["title"], doc["text"]))
            with cur.copy("COPY queries (id, text, split) FROM STDIN") as copy:
                for query in queries:
                    copy.write_row((query["_id"], query["text"], splits[query["_id"]]))
            with cur.copy("COPY matches (query_id, question_id) FROM STDIN") as copy:
                for match in matches:
                    copy.write_row((match["query-id"], match["corpus-id"]))
        db.run_file(conn, "keyword_indexes.sql")

    print(f"{len(corpus):,} questions, {len(queries):,} queries, {len(matches):,} matches")


if __name__ == "__main__":
    main()
