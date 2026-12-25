# Semantic search on Postgres

Keyword search, vector search and both together, all in one Postgres database, measured on
47,382 real Unix & Linux Stack Exchange questions with 1,072 test queries.

This is the code behind the blog post *Semantic Search on Postgres: Does Hybrid Beat Vectors
Alone?* on [emrebener.com](https://emrebener.com).

## Run it

You need Docker and [uv](https://docs.astral.sh/uv/). No API key.

```bash
docker compose up -d --build --wait   # Postgres 18 with pgvector and pg_textsearch
uv run python load.py                 # download the questions and load them
uv run python evaluate.py             # score every setup on the 800 test queries
uv run pytest                         # tests for the scoring and the clean-up
```

## What is where

| Path | What it does |
| --- | --- |
| `sql/` | The schema, and one file per search setup. Start here. |
| `load.py` | Downloads the dataset and loads it into Postgres |
| `clean.py` | Removes answers that leaked into the benchmark (see its docstring) |
| `scoring.py` | nDCG, recall and bootstrap intervals |
| `evaluate.py` | Runs the queries and prints the results table |

## Data

The questions come from [CQADupStack](http://nlp.cis.unimelb.edu.au/resources/cqadupstack/),
through the [MTEB copy](https://huggingface.co/datasets/mteb/cqadupstack-unix) on Hugging Face.
They were written by Stack Exchange users and are licensed CC BY-SA. This repository downloads
them and does not include them.
