"""Tests of forecast accuracy with the storm as the unit.

``diebold_mariano``  the plain comparison: the mean of the paired loss difference over storms
                     against its standard error. Storm clusters are apart by more than the longest
                     memory, so no autocorrelation correction is needed between them.
``clark_west``       for nested models (Clark and West 2007, J. Econometrics 138, 291-311). When
                     the extra columns of the larger model are worthless, estimating their
                     coefficients still costs it accuracy, so equal losses are *not* what a true
                     null predicts. The squared gap between the two forecasts is given back:
                     ``f = e1^2 - e2^2 + (yhat1 - yhat2)^2``. It answers "do polar passes hold
                     information", where the plain comparison answers "does this forecast get
                     better"; the headline of the study is the second.

Neither paper was re-read for this project; the formulas are the standard ones.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np
import pandas as pd

from polar_precursor.design.ladder import GROUP, TARGET


def storm_t_test(per_storm: Sequence[float] | np.ndarray) -> dict[str, float]:
    """One-sided t-test that the mean over storms is above zero."""
    values = np.asarray(per_storm, dtype=np.float64)
    n = len(values)
    if n < 3:
        raise ValueError("need at least three storms.")
    mean = float(values.mean())
    error = float(values.std(ddof=1) / math.sqrt(n))
    t = mean / error if error > 0.0 else float("inf") * np.sign(mean)
    return {
        "n_storms": n,
        "mean": mean,
        "standard_error": error,
        "t": float(t),
        "p_one_sided": _student_sf(float(t), n - 1),
    }


def _student_sf(t: float, dof: int) -> float:
    """Upper tail of Student's t from the incomplete beta function (continued fraction)."""
    if math.isinf(t):
        return 0.0 if t > 0 else 1.0
    x = dof / (dof + t * t)
    tail = 0.5 * _incomplete_beta(dof / 2.0, 0.5, x)
    return tail if t >= 0.0 else 1.0 - tail


def _incomplete_beta(a: float, b: float, x: float) -> float:
    if x <= 0.0 or x >= 1.0:
        return 0.0 if x <= 0.0 else 1.0
    front = math.exp(
        math.lgamma(a + b)
        - math.lgamma(a)
        - math.lgamma(b)
        + a * math.log(x)
        + b * math.log(1.0 - x)
    )
    if x > (a + 1.0) / (a + b + 2.0):
        return 1.0 - _incomplete_beta(b, a, 1.0 - x)
    tiny = 1e-300
    c, d = 1.0, 1.0 / max(1.0 - (a + b) * x / (a + 1.0), tiny)
    h = d
    for m in range(1, 300):
        for numerator in (
            m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)),
            -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1)),
        ):
            d = 1.0 / _away_from_zero(1.0 + numerator * d, tiny)
            c = _away_from_zero(1.0 + numerator / c, tiny)
            h *= d * c
        if abs(d * c - 1.0) < 1e-14:
            break
    return front * h / a


def _away_from_zero(value: float, tiny: float) -> float:
    return value if abs(value) > tiny else tiny


def _storm_means(design: pd.DataFrame, values: np.ndarray, *, by_satellite: bool) -> np.ndarray:
    frame = pd.DataFrame(
        {"v": values, "g": design[GROUP].to_numpy(), "s": design["satellite"].astype(str)}
    ).dropna()
    if by_satellite:
        return frame.groupby(["g", "s"])["v"].mean().groupby(level="g").mean().to_numpy()
    return frame.groupby("g")["v"].mean().to_numpy()


def diebold_mariano(
    design: pd.DataFrame,
    predictions: pd.DataFrame,
    *,
    reference: str,
    candidate: str,
    by_satellite: bool = True,
) -> dict[str, float]:
    y = design[TARGET].to_numpy(dtype=np.float64)
    first = (y - predictions[reference].to_numpy()) ** 2
    second = (y - predictions[candidate].to_numpy()) ** 2
    return storm_t_test(_storm_means(design, first - second, by_satellite=by_satellite))


def clark_west(
    design: pd.DataFrame,
    predictions: pd.DataFrame,
    *,
    reference: str,
    candidate: str,
    by_satellite: bool = True,
) -> dict[str, float]:
    """``reference`` must be nested in ``candidate``."""
    y = design[TARGET].to_numpy(dtype=np.float64)
    small = predictions[reference].to_numpy(dtype=np.float64)
    large = predictions[candidate].to_numpy(dtype=np.float64)
    adjusted = (y - small) ** 2 - (y - large) ** 2 + (small - large) ** 2
    return storm_t_test(_storm_means(design, adjusted, by_satellite=by_satellite))


__all__ = ["clark_west", "diebold_mariano", "storm_t_test"]
