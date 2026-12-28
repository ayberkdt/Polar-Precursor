"""The registered folds with another model class (``models.boosting``)."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.ladder import GROUP, TARGET, ModelSpec
from polar_precursor.models.boosting import BoostingSettings, fit_boosting
from polar_precursor.validation.folds import grouped_folds


def boosted_cross_validate(
    design: pd.DataFrame,
    specs: Sequence[ModelSpec],
    config: ExperimentConfig,
    *,
    settings: BoostingSettings | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Out-of-fold predictions per step and a log of the trees used.

    Outer folds, the separation of the satellites and the feature columns are those of the ridge
    runs; one of the registered inner folds holds the storms that stop the boosting.
    """
    chosen = settings or BoostingSettings()
    groups = design[GROUP].to_numpy()
    times = design["t0_utc"].to_numpy()
    fold = grouped_folds(groups, times, config.cv.outer_folds)
    satellite = design["satellite"].astype(str).to_numpy()
    separate = config.cv.satellite_models == "separate"
    parts = (
        [satellite == s for s in np.unique(satellite)] if separate else [np.ones(len(design), bool)]
    )
    y = design[TARGET].to_numpy(dtype=np.float64)
    predictions = {spec.name: np.full(len(design), np.nan) for spec in specs}
    trees = []
    for spec in specs:
        x = design[spec.columns(design, exclude=config.drivers.exclude)].to_numpy(dtype=np.float64)
        for member in parts:
            for k in range(config.cv.outer_folds):
                train = np.where(member & (fold != k))[0]
                test = np.where(member & (fold == k))[0]
                if len(test) == 0:
                    continue
                n_inner = min(config.cv.inner_folds, len(np.unique(groups[train])))
                held_out = grouped_folds(groups[train], times[train], n_inner) == 0
                model, used = fit_boosting(x[train], y[train], groups[train], held_out, chosen)
                predictions[spec.name][test] = model.predict(x[test])
                trees.append(
                    {"model": spec.name, "satellite": satellite[test[0]], "fold": k, "trees": used}
                )
    return pd.DataFrame(predictions), pd.DataFrame(trees)


__all__ = ["boosted_cross_validate"]
