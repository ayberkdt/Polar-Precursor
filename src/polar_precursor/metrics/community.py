"""Scores in the form that thermosphere model assessments publish.

For densities ``o`` (observed) and ``m`` (model) the assessments of Bruinsma et al. (2021) and of
Wang et al. (2026), doi:10.1029/2025SW004782, report

    mu(o/m) = exp(mean ln(o/m)),    sigma = 100 (exp(SD ln(o/m)) - 1) percent,    Pearson R,

by storm phase, after removing each storm's pre-storm ratio. The target of this study is
``ln(o / reference)`` and a forecast is ``ln(m / reference)``, so ``ln(o/m)`` is their difference
and the same numbers follow without going back to kg/m3. R is taken over ln(o/reference), where
the assessments use the density itself.

One difference remains whatever the formula: a value here is the mean of one low-latitude pass
(about 15 minutes of flight); the assessments compare samples of a few hundred kilometres along
all latitudes. Pass means are smoother, so sigma is expected to be smaller here.
"""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np
import pandas as pd


def ratio_scores(log_ratio: np.ndarray) -> dict[str, float]:
    """``mu(o/m)`` and ``sigma`` in percent from ``ln(o/m)``; NaN rows are left out."""
    values = np.asarray(log_ratio, dtype=np.float64)
    values = values[np.isfinite(values)]
    if len(values) < 2:
        return {"n": float(len(values)), "mu_o_over_m": np.nan, "sigma_percent": np.nan}
    return {
        "n": float(len(values)),
        "mu_o_over_m": float(np.exp(values.mean())),
        "sigma_percent": float(100.0 * (np.exp(values.std(ddof=1)) - 1.0)),
    }


def assessment_table(
    observed: np.ndarray,
    forecasts: Mapping[str, np.ndarray],
    cells: np.ndarray,
    *,
    order: tuple[str, ...] = (),
) -> pd.DataFrame:
    """Scores per cell (storm phase) and model on the rows where *all* models have a value."""
    y = np.asarray(observed, dtype=np.float64)
    common = np.isfinite(y)
    for values in forecasts.values():
        common &= np.isfinite(np.asarray(values, dtype=np.float64))
    labels = [c for c in order if (cells == c).any()] or sorted(set(cells) - {""})
    rows = []
    for label in [*labels, "all"]:
        member = common & ((cells == label) if label != "all" else np.isin(cells, labels))
        for name, values in forecasts.items():
            m = np.asarray(values, dtype=np.float64)[member]
            row: dict[str, object] = {"phase": label, "model": name, **ratio_scores(y[member] - m)}
            spread = len(m) > 2 and np.std(m) > 0.0 and np.std(y[member]) > 0.0
            row["r"] = float(np.corrcoef(y[member], m)[0, 1]) if spread else np.nan
            rows.append(row)
    return pd.DataFrame(rows)


__all__ = ["assessment_table", "ratio_scores"]
