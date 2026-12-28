"""Many models at once: all pairs, and the set that cannot be told apart from the best.

A table of ten models invites reading the best line as the winner. Two tools stand against that:

``pairwise_reductions``   the relative RMSE reduction of every model over every other, each with a
                          cluster bootstrap interval from the same resamples;
``model_confidence_set``  Hansen, Lunde and Nason (2011), Econometrica 79, 453-497: models are
                          eliminated from the worst while the hypothesis of equal losses is
                          rejected; what is left holds the best model with the given confidence.
                          The unit of resampling is the storm cluster here, not a block of time.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd


def _losses(per_storm: pd.DataFrame, models: Sequence[str]) -> np.ndarray:
    table = per_storm[list(models)].to_numpy(dtype=np.float64)
    if not np.isfinite(table).all():
        raise ValueError("every model needs a loss in every storm; compare on common storms.")
    if len(table) < 3 or table.shape[1] < 2:
        raise ValueError("need at least three storms and two models.")
    return table


def pairwise_reductions(
    per_storm: pd.DataFrame,
    models: Sequence[str],
    *,
    n_resamples: int,
    seed: int,
    confidence_level: float = 0.95,
) -> pd.DataFrame:
    """One row per ordered pair ``reference``, ``candidate`` with reduction and interval."""
    loss = _losses(per_storm, models)
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(loss), size=(n_resamples, len(loss)))
    rmse = np.sqrt(loss.mean(axis=0))
    resampled = np.sqrt(np.stack([loss[:, j][draws].mean(axis=1) for j in range(loss.shape[1])]))
    tail = (1.0 - confidence_level) / 2.0
    rows = []
    for i, reference in enumerate(models):
        for j, candidate in enumerate(models):
            if i == j:
                continue
            low, high = np.quantile(1.0 - resampled[j] / resampled[i], [tail, 1.0 - tail])
            rows.append(
                {
                    "reference": reference,
                    "candidate": candidate,
                    "relative_rmse_reduction": float(1.0 - rmse[j] / rmse[i]),
                    "ci_low": float(low),
                    "ci_high": float(high),
                }
            )
    return pd.DataFrame(rows)


def model_confidence_set(
    per_storm: pd.DataFrame,
    models: Sequence[str],
    *,
    n_resamples: int,
    seed: int,
    level: float = 0.10,
) -> pd.DataFrame:
    """Models from the worst to the best with their MCS p-value; ``in_set`` where p > ``level``.

    The statistic is ``T_max``, the largest studentised distance of a model's mean loss from the
    average of the models that are left.
    """
    loss = _losses(per_storm, models)
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(loss), size=(n_resamples, len(loss)))
    means = np.stack([loss[:, j][draws].mean(axis=1) for j in range(loss.shape[1])], axis=1)
    left = list(range(loss.shape[1]))
    rows = []
    p_so_far = 0.0
    while len(left) > 1:
        average = loss[:, left].mean(axis=0)
        distance = average - average.mean()
        shifted = means[:, left] - means[:, left].mean(axis=1, keepdims=True) - distance
        spread = np.sqrt((shifted**2).mean(axis=0))
        spread = np.where(spread > 0.0, spread, np.inf)
        observed = distance / spread
        null = (shifted / spread).max(axis=1)
        worst = int(np.argmax(observed))
        p_so_far = max(p_so_far, float((1 + (null >= observed[worst]).sum()) / (n_resamples + 1)))
        rows.append((left.pop(worst), p_so_far))
    rows.append((left[0], 1.0))
    return pd.DataFrame(
        {
            "model": [models[j] for j, _ in rows],
            "rmse": [float(np.sqrt(loss[:, j].mean())) for j, _ in rows],
            "p_mcs": [p for _, p in rows],
            "in_set": [p > level for _, p in rows],
        }
    )


__all__ = ["model_confidence_set", "pairwise_reductions"]
