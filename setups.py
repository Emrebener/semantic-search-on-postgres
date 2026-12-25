"""Every search setup that gets measured."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Setup:
    sql: str  # A file in sql/.
    vectors: str | None = None  # Which embedding model's vectors it searches.
    keyword_weight: float | None = None  # Hybrid only: 0 is all vectors, 1 all keywords.
    reranker: str | None = None  # Which model reorders the first results.


RERANK_DEPTH = 50

SETUPS = {
    "keyword, all words": Setup("keyword_all_words.sql"),
    "keyword, any word": Setup("keyword_any_word.sql"),
    "BM25": Setup("bm25.sql"),
}
for size in ("small", "large"):
    SETUPS |= {
        f"vectors {size}, exact": Setup("vector_exact.sql", size),
        f"vectors {size}": Setup("vector.sql", size),
        f"hybrid BM25 {size}": Setup("hybrid_bm25.sql", size, keyword_weight=0.5),
        f"hybrid strict {size}": Setup("hybrid_strict.sql", size, keyword_weight=0.5),
    }
    for reranker in ("small", "large"):
        SETUPS |= {
            f"vectors {size} + rerank {reranker}": Setup(
                "vector.sql", size, reranker=reranker
            ),
            f"hybrid strict {size} + rerank {reranker}": Setup(
                "hybrid_strict.sql", size, keyword_weight=0.5, reranker=reranker
            ),
        }
