"""Forecast intervals whose coverage holds for a *new storm*.

The residuals of one storm resemble each other. Treating hundreds of rows of one storm as hundreds
of independent errors gives intervals that look exact on average and fail on whole storms. The
hierarchical version gives every calibration storm one vote, shared by its rows, and one more vote
to the storm to come (Dunn, Wasserman and Ramdas 2023, JASA 118, 2491-2502,
doi:10.1080/01621459.2022.2060112; Lee, Barber and Willett, arXiv:2306.06342). With ``K``
calibration storms a row of storm ``k`` weighs ``1 / ((K + 1) n_k)`` and the storm to come puts
``1 / (K + 1)`` at infinity, so a level ``1 - a`` needs ``K >= 1/a - 1`` storms at least.

Calibration uses out-of-fold residuals: for each storm the quantile comes from the residuals of
the other storms, which its own values never enter. The models differ slightly between folds, so
the guarantee is that of cross-conformal prediction (approximate), and the coverage found is
reported beside the nominal one.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

from polar_precursor.design.ladder import GROUP, LEAD_BIN, TARGET


def storm_quantile(scores: np.ndarray, storms: np.ndarray, level: float) -> float:
    """The ``level`` quantile with one vote per storm and one for a storm not seen yet."""
    if not 0.0 < level < 1.0:
        raise ValueError("level must lie in (0, 1).")
    _, index, count = np.unique(storms, return_inverse=True, return_counts=True)
    weight = 1.0 / ((len(count) + 1) * count[index])
    order = np.argsort(scores, kind="stable")
    reached = np.cumsum(weight[order])
    at = int(np.searchsorted(reached, level - 1e-12))
    return float(scores[order][at]) if at < len(scores) else float("inf")


def leave_one_storm_out_width(
    residual: np.ndarray, storms: np.ndarray, level: float, cells: np.ndarray
) -> np.ndarray:
    """Half width per row from the absolute residuals of the *other* storms in the same cell."""
    out = np.full(len(residual), np.nan)
    scores = np.abs(residual)
    known = np.isfinite(scores)
    for cell in np.unique(cells):
        member = np.where((cells == cell) & known)[0]
        for storm in np.unique(storms[member]):
            mine = member[storms[member] == storm]
            others = member[storms[member] != storm]
            if len(others):
                out[mine] = storm_quantile(scores[others], storms[others], level)
    return out


def interval_table(
    design: pd.DataFrame,
    predictions: pd.DataFrame,
    models: Sequence[str],
    *,
    levels: Sequence[float] = (0.5, 0.8, 0.9),
    cell: str = LEAD_BIN,
) -> pd.DataFrame:
    """Coverage, width and interval score per model and level, storms weighted equally.

    ``mean_width`` is in units of ln density. ``interval_score`` is the score of Gneiting and
    Raftery (2007): width plus ``2 / a`` times the distance by which a value lies outside; smaller
    is better, and it cannot be improved by intervals that are merely wide or merely narrow.
    ``naive_coverage`` is what the ordinary quantile (every row one vote) would have covered.
    ``worst_decile`` is the coverage of the storm at the 10th percentile.
    """
    y = design[TARGET].to_numpy(dtype=np.float64)
    storms = design[GROUP].to_numpy()
    satellite = design["satellite"].astype(str).to_numpy()
    level_of = design[cell].astype(str).to_numpy()
    cells = np.array([f"{s}|{c}" for s, c in zip(satellite, level_of, strict=True)])
    rows = []
    for name in models:
        residual = y - predictions[name].to_numpy(dtype=np.float64)
        for level in levels:
            half = leave_one_storm_out_width(residual, storms, level, cells)
            ok = np.isfinite(residual) & np.isfinite(half)
            miss = np.maximum(np.abs(residual[ok]) - half[ok], 0.0)
            part = pd.DataFrame(
                {
                    "storm": storms[ok],
                    "inside": (miss == 0.0).astype(np.float64),
                    "width": 2.0 * half[ok],
                    "score": 2.0 * half[ok] + 2.0 / (1.0 - level) * miss,
                }
            )
            naive = np.full(len(y), np.nan)
            for value in np.unique(cells):
                member = np.where((cells == value) & np.isfinite(residual))[0]
                naive[member] = np.quantile(np.abs(residual[member]), level)
            part["naive"] = (np.abs(residual[ok]) <= naive[ok]).astype(np.float64)
            per_storm = part.groupby("storm").mean()
            rows.append(
                {
                    "model": name,
                    "nominal": level,
                    "coverage": float(per_storm["inside"].mean()),
                    "mean_width": float(per_storm["width"].mean()),
                    "interval_score": float(per_storm["score"].mean()),
                    "worst_decile": float(per_storm["inside"].quantile(0.1)),
                    "naive_coverage": float(per_storm["naive"].mean()),
                    "n_storms": len(per_storm),
                }
            )
    return pd.DataFrame(rows)


__all__ = ["interval_table", "leave_one_storm_out_width", "storm_quantile"]
