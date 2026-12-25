"""Turn every question and query into a vector, and save them in data/.

Question vectors that are already there are kept. Delete the file to redo them.
"""

import argparse
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

import dataset


@dataclass(frozen=True)
class Model:
    name: str
    revision: str
    dimensions: int
    max_tokens: int
    # Both models want a question marked as one. Documents go in as they are.
    query_prefix: str


MODELS = {
    # 33 million parameters. Runs on a laptop CPU.
    "small": Model(
        "BAAI/bge-small-en-v1.5",
        "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a",
        dimensions=384,
        max_tokens=512,
        query_prefix="Represent this sentence for searching relevant passages: ",
    ),
    # 596 million parameters. Wants a GPU.
    "large": Model(
        "Qwen/Qwen3-Embedding-0.6B",
        "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3",
        dimensions=1024,
        max_tokens=1024,
        query_prefix=(
            "Instruct: Given a web search query, retrieve relevant passages "
            "that answer the query\nQuery:"
        ),
    ),
}


def folder(keep_banners: bool) -> Path:
    return Path(__file__).parent / "data" / ("leaky" if keep_banners else "clean")


def load_model(model: Model, device: str | None = None):
    import torch
    from sentence_transformers import SentenceTransformer

    device = device or ("cuda" if torch.cuda.is_available() else "cpu")
    encoder = SentenceTransformer(
        model.name,
        revision=model.revision,
        device=device,
        model_kwargs={"dtype": torch.float16 if device == "cuda" else torch.float32},
    )
    encoder.max_seq_length = model.max_tokens
    return encoder


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", choices=MODELS, action="append")
    parser.add_argument("--keep-banners", action="store_true")
    parser.add_argument("--batch", type=int, default=32)
    args = parser.parse_args()

    documents = [f"{title} {body}" for _, title, body in dataset.questions(args.keep_banners)]
    queries = [text for _, text, _ in dataset.queries()]
    out = folder(args.keep_banners)
    out.mkdir(parents=True, exist_ok=True)

    for key in args.model or MODELS:
        model = MODELS[key]
        encoder = load_model(model)
        options = {"batch_size": args.batch, "normalize_embeddings": True}

        file = out / f"questions-{key}.npy"
        if not file.exists():
            start = time.perf_counter()
            vectors = encoder.encode(documents, show_progress_bar=True, **options)
            np.save(file, vectors.astype(np.float32))
            seconds = time.perf_counter() - start
            print(f"{model.name}: {len(documents):,} questions in {seconds:.0f} s")

        vectors = encoder.encode([model.query_prefix + text for text in queries], **options)
        np.save(out / f"queries-{key}.npy", vectors.astype(np.float32))
        print(f"{model.name}: {len(queries):,} queries")


if __name__ == "__main__":
    main()
