"""CQADupStack's Unix & Linux set: questions, test queries and known matches."""

import hashlib
import json
from functools import cache

from huggingface_hub import hf_hub_download

import lookups
from clean import letters, strip_banner

# Pinned, so that everyone who runs this gets the same rows.
DATASET = "mteb/cqadupstack-unix"
REVISION = "3197b09145642430d9db451fcdc1e1987e54d74c"
TUNE_QUERIES = 272  # The other 800 are the test set.
FIRST_LOOKUP_ID = 10_000_000  # Above every id in the dataset.


def _read_jsonl(name: str) -> list[dict]:
    path = hf_hub_download(DATASET, name, repo_type="dataset", revision=REVISION)
    with open(path, encoding="utf-8") as lines:
        return [json.loads(line) for line in lines]


@cache
def _benchmark_queries() -> list[tuple[int, str, str]]:
    rows = _read_jsonl("queries.jsonl")
    rows.sort(key=lambda row: hashlib.md5(row["_id"].encode()).digest())
    return [
        (int(row["_id"]), row["text"], "tune" if n < TUNE_QUERIES else "test")
        for n, row in enumerate(rows)
    ]


@cache
def questions(keep_banners: bool = False) -> list[tuple[int, str, str]]:
    """(id, title, body), without the leaked answers unless you ask for them."""
    rows = _read_jsonl("corpus.jsonl")
    if not keep_banners:
        titles = {letters(row["title"]) for row in rows}
        titles |= {letters(text) for _, text, _ in _benchmark_queries()}
        for row in rows:
            row["text"] = strip_banner(row["text"], titles)
    return [(int(row["_id"]), row["title"], row["text"]) for row in rows]


@cache
def _lookups() -> list[tuple[int, str, str, set[int]]]:
    """(id, query text, kind, matching question ids)."""
    return [
        (FIRST_LOOKUP_ID + n, text, kind, posts)
        for n, (kind, text, posts) in enumerate(lookups.build(questions()))
    ]


def queries() -> list[tuple[int, str, str]]:
    """(id, text, split).

    'tune' and 'test' are the benchmark's own queries, split by hash so that the
    split never changes. 'flag' and 'error' are the exact lookups in lookups.py.
    """
    return _benchmark_queries() + [(id, text, kind) for id, text, kind, _ in _lookups()]


def matches() -> list[tuple[int, int]]:
    """(query id, id of a question that is a correct answer to it)."""
    marked_by_users = [
        (int(row["query-id"]), int(row["corpus-id"])) for row in _read_jsonl("qrels/test.jsonl")
    ]
    return marked_by_users + [(id, post) for id, _, _, posts in _lookups() for post in posts]
