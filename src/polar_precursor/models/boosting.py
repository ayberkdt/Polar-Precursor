"""Gradient-boosted trees as the second model class.

The registered model is linear. A gain that polar passes give a linear model could be a patch for
something that a nonlinear one gets from the drivers alone: saturation, thresholds, different
answers at day and night. Trees learn those by themselves, take gaps as they are and need no
scaling, so they are the natural counter-check.

Boosting is stopped where whole held-out *storms* stop improving. The built-in early stopping
splits rows at random and would judge a storm by its own other rows.

Needs scikit-learn (extra ``boost``).
"""

from __future__ import annotations

from dataclasses import dataclass
from importlib.util import find_spec
from typing import Any

import numpy as np


@dataclass(frozen=True, slots=True)
class BoostingSettings:
    learning_rate: float = 0.06
    max_iterations: int = 300
    max_leaf_nodes: int = 15
    min_samples_leaf: int = 60
    l2: float = 5.0
    column_share: float = 0.4
    seed: int = 20270207


def boosting_available() -> bool:
    return find_spec("sklearn") is not None


def _model(settings: BoostingSettings, iterations: int) -> Any:
    from sklearn.ensemble import HistGradientBoostingRegressor

    return HistGradientBoostingRegressor(
        learning_rate=settings.learning_rate,
        max_iter=iterations,
        max_leaf_nodes=settings.max_leaf_nodes,
        min_samples_leaf=settings.min_samples_leaf,
        l2_regularization=settings.l2,
        max_features=settings.column_share,
        early_stopping=False,
        random_state=settings.seed,
    )


def fit_boosting(
    x: np.ndarray,
    y: np.ndarray,
    storms: np.ndarray,
    held_out: np.ndarray,
    settings: BoostingSettings,
) -> tuple[Any, int]:
    """Choose the number of trees on the storms marked ``held_out``, then refit on all rows."""
    probe = _model(settings, settings.max_iterations).fit(x[~held_out], y[~held_out])
    _, index, count = np.unique(storms[held_out], return_inverse=True, return_counts=True)
    weight = 1.0 / (count[index] * len(count))
    curve = [
        float(np.sum(weight * (y[held_out] - prediction) ** 2))
        for prediction in probe.staged_predict(x[held_out])
    ]
    best = int(np.argmin(curve)) + 1
    return _model(settings, best).fit(x, y), best


__all__ = ["BoostingSettings", "boosting_available", "fit_boosting"]
