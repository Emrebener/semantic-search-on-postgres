# Semantic search on Postgres

Keyword search, vector search and both together, all in one Postgres database, measured on
47,382 real Unix & Linux Stack Exchange questions with 1,072 test queries.

This is the code behind the blog post [Semantic Search on Postgres: Does Hybrid Beat Vectors
Alone?](https://emrebener.com/blogs/data-and-ai/ai-and-ml/semantic-search-on-postgres-does-hybrid-beat-vectors-alone).

## Results

800 test questions, plus 400 generated lookups of an exact flag or error message:

| Setup | Real questions, nDCG@10 | Flags, recall@10 | Errors, recall@10 |
| --- | --- | --- | --- |
| Strict keywords (every word required) | 0.084 | 0.766 | 0.970 |
| BM25 | 0.194 | 0.712 | 0.932 |
| Vectors, small model | 0.327 | 0.090 | 0.573 |
| Vectors + strict keywords, small model | 0.303 | 0.757 | 0.980 |
| Vectors, large model | **0.430** | 0.116 | 0.596 |
| Vectors + BM25, large model | 0.299 | 0.424 | 0.796 |
| Vectors + strict keywords, large model | 0.382 | 0.766 | 0.980 |

Hybrid search loses to vectors alone on real questions and wins clearly on exact lookups. The
lookups are built to suit keyword search, so don't average the columns. The blog post has the
rerankers, latency and cost.

## Run it

You need Docker and [uv](https://docs.astral.sh/uv/). No API key.

```bash
docker compose up -d --build --wait   # Postgres 18 with pgvector and pg_textsearch
uv run python embed.py --model small  # turn the questions into vectors, a minute on a GPU
uv run python load.py                 # load everything into Postgres and build the indexes
uv run python evaluate.py --setup "BM25" --setup "vectors small" --setup "hybrid strict small"
```

`uv run python embed.py` without `--model` also runs the large model, which took 27 minutes on a
laptop RTX 3060. After loading again, `uv run python evaluate.py` scores every setup, including
the reranked ones.

Useful options:

```bash
uv run python evaluate.py --split flag        # or error: look up exact strings
uv run python evaluate.py --setup "hybrid strict large" --against "vectors large"
uv run python load.py --keep-banners          # leave the leaked answers in (keyword setups only,
                                              # unless you also run embed.py --keep-banners)
uv run python bench.py sql                    # latency; also cuda, cpu and disk
uv run pytest
```

## What is where

| Path | What it does |
| --- | --- |
| `sql/` | The schema, and one file per search setup. Start here. |
| `setups.py` | The list of setups that get measured |
| `dataset.py` | Downloads the questions, queries and known matches |
| `clean.py` | Removes answers that leaked into the benchmark (see its docstring) |
| `lookups.py` | Builds the exact flag and error lookups |
| `embed.py` | Turns questions and queries into vectors |
| `load.py` | Loads everything into Postgres |
| `rerank.py` | Reorders results with a cross-encoder |
| `evaluate.py`, `scoring.py` | Runs the queries, prints nDCG, recall and intervals |
| `bench.py` | Latency and disk use |

## Data

The questions come from [CQADupStack](http://nlp.cis.unimelb.edu.au/resources/cqadupstack/),
through the [MTEB copy](https://huggingface.co/datasets/mteb/cqadupstack-unix) on Hugging Face.
They were written by Stack Exchange users and are licensed CC BY-SA. This repository downloads
them and does not include them.
