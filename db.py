"""The one place that knows how to reach the database."""

import os
from pathlib import Path

import psycopg

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://postgres:postgres@127.0.0.1:5433/search"
)
SQL = Path(__file__).parent / "sql"


def connect() -> psycopg.Connection:
    return psycopg.connect(DATABASE_URL, autocommit=True)


def run_file(conn: psycopg.Connection, name: str) -> None:
    conn.execute((SQL / name).read_text())
