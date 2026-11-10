"""Small statistics helpers (standard library only)."""
from __future__ import annotations

import random
import statistics


def bootstrap_ci(values, stat=statistics.mean, n_resamples: int = 10000, alpha: float = 0.05, seed: int = 0):
    """Percentile bootstrap confidence interval for `stat` of `values` (seeded, so reruns agree)."""
    values = list(values)
    if not values:
        raise ValueError("no values")
    rng = random.Random(seed)
    k = len(values)
    stats = sorted(stat([values[rng.randrange(k)] for _ in range(k)]) for _ in range(n_resamples))
    lo = stats[int((alpha / 2) * n_resamples)]
    hi = stats[min(n_resamples - 1, int((1 - alpha / 2) * n_resamples))]
    return lo, hi


def summarize(values) -> dict:
    values = [v for v in values if v is not None]
    lo, hi = bootstrap_ci(values)
    return {"n": len(values), "mean": statistics.mean(values), "median": statistics.median(values),
            "min": min(values), "max": max(values), "ci95_low": lo, "ci95_high": hi}
