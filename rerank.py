"""Reorder search results with a model that reads the query and the post together.

An embedding model reads each text on its own, so posts can be prepared in
advance. A cross-encoder reads the pair, which is more accurate and has to
happen while the user waits. That is why it only sees the first results.
"""

import json
from pathlib import Path

MODELS = {
    # 23 million parameters.
    "small": ("cross-encoder/ms-marco-MiniLM-L6-v2", "233902d25c440f23af6f7d6e94d2946bac0bee0a"),
    # 150 million parameters.
    "large": ("Alibaba-NLP/gte-reranker-modernbert-base", "f7481e6055501a30fb19d090657df9ec1f79ab2c"),
}
MAX_TOKENS = 512
SCORES = Path(__file__).parent / "data" / "clean"


def load_model(size: str, device: str | None = None):
    import torch
    from sentence_transformers import CrossEncoder

    name, revision = MODELS[size]
    device = device or ("cuda" if torch.cuda.is_available() else "cpu")
    return CrossEncoder(
        name,
        revision=revision,
        max_length=MAX_TOKENS,
        device=device,
        model_kwargs={"dtype": torch.float16 if device == "cuda" else torch.float32},
    )


def score_pairs(size: str, pairs: dict[tuple[int, int], tuple[str, str]]) -> dict:
    """A score for each (query id, question id), given their texts.

    Scores are kept in data/, because the same pairs come back in many setups.
    """
    file = SCORES / f"rerank-{size}.json"
    saved = json.loads(file.read_text()) if file.exists() else {}
    missing = [key for key in pairs if f"{key[0]}:{key[1]}" not in saved]
    if missing:
        # Similar lengths together, so that short pairs don't wait for long ones.
        missing.sort(key=lambda key: -len(pairs[key][1]))
        texts = [pairs[key] for key in missing]
        scores = load_model(size).predict(texts, batch_size=64, show_progress_bar=True)
        saved |= {f"{q}:{d}": float(score) for (q, d), score in zip(missing, scores)}
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(saved))
    return {key: saved[f"{key[0]}:{key[1]}"] for key in pairs}
