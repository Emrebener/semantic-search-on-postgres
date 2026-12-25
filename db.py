"""The one place that knows how to reach the database."""

import os
import re
from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://postgres:postgres@127.0.0.1:5433/search"
)
SQL = Path(__file__).parent / "sql"


def connect() -> psycopg.Connection:
    conn = psycopg.connect(DATABASE_URL, autocommit=True)
    if conn.execute("SELECT to_regtype('vector')").fetchone()[0]:
        register_vector(conn)  # Lets it send and receive NumPy arrays.
        # How many candidates an HNSW search keeps. The default is 40.
        conn.execute("SET hnsw.ef_search = 100")
    return conn


def statements(name: str) -> list[tuple[str, str]]:
    """The (index name, statement) pairs of a file of CREATE INDEX statements."""
    text = re.sub(r"^--.*$", "", (SQL / name).read_text(), flags=re.MULTILINE)
    found = [statement.strip() for statement in text.split(";") if statement.strip()]
    return [(re.search(r"CREATE INDEX (\w+)", s).group(1), s) for s in found]
