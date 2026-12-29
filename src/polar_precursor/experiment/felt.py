"""The merging field that reached the Earth, as far as three measures together can tell.

The monitor at L1, the polar cap index and the AE index follow the same energy input, each with
errors of its own: the monitor is 1.5 million km upstream, one magnetometer stands under one polar
cap, AE leans on a dozen stations. If those errors are independent, the covariances of the three
give the error of each without anybody knowing the truth (triple collocation; Stoffelen, 1998,
doi:10.1029/97JC03180). Whatever PC and AE share beyond the input, such as a sunlit ionosphere that
conducts better, counts as input here, so the error found for the monitor is an upper bound.

No density enters. The field serves blind worlds in which nothing travels from the pole and the
monitor misses as much as it really does, while the real PC, AE, Kp and Dst know what they really
know (``scripts/kor_dunyalar.py``, world ``l1_olculen``).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from space_environment.physics.coupling import merging_electric_field_mv_m

STEP_MIN = 5
#: Added before the logarithm: mV/m for the field and for PC, which is scaled like it; nT for AE.
FLOOR, FLOOR_AE = 0.3, 20.0
#: How long after the field at the bow shock the index answers, in minutes.
DELAY = {"pc": 20, "ae": 40}
#: Holes up to this long are bridged before a long memory is applied.
BRIDGE_MIN = 180


def three_measures(wind: pd.DataFrame, memory_min: float | None = None) -> pd.DataFrame:
    """ln of the field at L1, of PC and of AE on a five-minute grid, the indices moved back by
    their delay. Each is a mean over 20 minutes, or with ``memory_min`` an exponential memory of
    that length, which is how a density remembers its forcing."""
    field = merging_electric_field_mv_m(
        *(wind[c].to_numpy(np.float64) for c in ("flow_speed_km_s", "by_gsm_nt", "bz_gsm_nt"))
    )
    raw = pd.DataFrame(
        {"l1": np.asarray(field), "pc": wind["pc_n"].clip(lower=0.0), "ae": wind["ae_nt"]},
        index=wind.index,
    )
    grid = raw.resample(f"{STEP_MIN}min").mean()
    if memory_min is None:
        level = grid.rolling(4, min_periods=2).mean()
    else:
        whole = grid.interpolate(limit=BRIDGE_MIN // STEP_MIN)
        weight = 1.0 - np.exp(-STEP_MIN / memory_min)
        level = whole.ewm(alpha=weight, adjust=False).mean().where(whole.notna())
    out = {"l1": np.log(level["l1"] + FLOOR)}
    for name, floor in (("pc", FLOOR), ("ae", FLOOR_AE)):
        out[name] = np.log(level[name].shift(-DELAY[name] // STEP_MIN) + floor)
    return pd.DataFrame(out)


@dataclass(frozen=True, slots=True)
class Collocation:
    """Three measures of one quantity: scale, offset and error of each, in units of ``ln`` field."""

    mean: float
    truth_sd: float
    offset: tuple[float, float, float]
    slope: tuple[float, float, float]
    error_sd: tuple[float, float, float]  # L1, PC, AE


def collocate(table: pd.DataFrame) -> Collocation:
    """Errors and scales from the covariances of ``three_measures``; the first sets the scale."""
    values = table[["l1", "pc", "ae"]].dropna()
    c, mean = values.cov().to_numpy(), values.mean().to_numpy()
    if min(c[0, 1], c[0, 2], c[1, 2]) <= 0.0:
        raise ValueError("the three measures do not follow one quantity.")
    slope = (1.0, float(c[1, 2] / c[0, 2]), float(c[1, 2] / c[0, 1]))
    truth = float(c[0, 1] * c[0, 2] / c[1, 2])
    error = [np.sqrt(max(c[k, k] / slope[k] ** 2 - truth, 0.0)) for k in range(3)]
    return Collocation(
        mean=float(mean[0]),
        truth_sd=float(np.sqrt(truth)),
        offset=(0.0, float(mean[1] - slope[1] * mean[0]), float(mean[2] - slope[2] * mean[0])),
        slope=slope,
        error_sd=(float(error[0]), float(error[1]), float(error[2])),
    )


def felt_field(table: pd.DataFrame, found: Collocation) -> tuple[np.ndarray, float]:
    """The most likely true field in mV/m on the grid of ``table``, each measure weighted by its
    error and any of them allowed to be missing, and what stays uncertain, as an SD of ``ln``."""
    estimate = np.column_stack(
        [
            (table[name].to_numpy(np.float64) - found.offset[k]) / found.slope[k]
            for k, name in enumerate(("l1", "pc", "ae"))
        ]
    )
    known = np.isfinite(estimate)
    weight = np.where(known, 1.0 / np.square(np.maximum(found.error_sd, 1e-3)), 0.0)
    prior = 1.0 / found.truth_sd**2
    total = weight.sum(axis=1) + prior
    centre = ((np.where(known, estimate, 0.0) * weight).sum(axis=1) + prior * found.mean) / total
    field = np.maximum(np.exp(centre) - FLOOR, 0.0)
    complete = known.all(axis=1)
    left = float(np.median(1.0 / np.sqrt(total[complete]))) if complete.any() else float("nan")
    return field, left


__all__ = ["Collocation", "collocate", "felt_field", "three_measures"]
