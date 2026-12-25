"""How good is a ranked list, given the known matches?

Every function takes the ids a search returned, best first, and the set of ids
that are known to be correct.
"""

import math
import random
from collections.abc import Sequence


def ndcg(ranked: Sequence[int], correct: set[int], k: int = 10) -> float:
    """Normalised discounted cumulative gain, 0 to 1.

    A match at position 1 counts fully and one further down counts less. The sum
    is divided by what a perfect ranking would score, so 1.0 means every match
    that fits in the top k is at the top.
    """
    gained = sum(
        1 / math.log2(position + 1)
        for position, id in enumerate(ranked[:k], start=1)
        if id in correct
    )
    best = sum(1 / math.log2(p + 1) for p in range(1, min(len(correct), k) + 1))
    return gained / best


def recall(ranked: Sequence[int], correct: set[int], k: int = 10) -> float:
    """The share of known matches that appear in the top k."""
    return len(correct.intersection(ranked[:k])) / len(correct)


def mean(values: Sequence[float]) -> float:
    return sum(values) / len(values)


def interval(values: Sequence[float], rounds: int = 2000, seed: int = 0) -> tuple[float, float]:
    """95% bootstrap interval of a mean.

    Give it per-query differences between two setups and it says whether one
    beats the other: if the interval contains 0, call it a tie.
    """
    rng = random.Random(seed)
    means = sorted(mean(rng.choices(values, k=len(values))) for _ in range(rounds))
    return means[int(rounds * 0.025)], means[int(rounds * 0.975) - 1]
