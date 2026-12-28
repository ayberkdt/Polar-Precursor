"""Superposed epoch analysis of density along the track: latitude against storm time.

Each storm becomes one grid: the mean of a value (here ``ln(rho / rho_quiet)``) in cells of
magnetic latitude and time from the storm's epoch, minus the mean of the same latitude before the
epoch. Grids of many storms are then averaged. Oliveira et al. 2017 used cells of 3 degrees by
one orbit (1.5 h) and found the high latitudes disturbed within the first 1.5 h and the
equatorial region within 3 h (arXiv 1710.07743, as read in plans/05); a pipeline that does not
show this order has a mistake somewhere before the statistics.

The storm is the unit throughout. Band curves are averaged within a storm first, and their
interval comes from resampling storms, so a storm with a denser track does not count for more.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True, slots=True)
class EpochGrid:
    """Cells of the analysis. Hours count from the epoch."""

    first_h: float = -12.0
    last_h: float = 72.0
    step_h: float = 1.5
    latitude_step_deg: float = 3.0
    min_records: int = 3  # a 3-degree crossing holds about five 10-s records

    def __post_init__(self) -> None:
        if not self.first_h < 0.0 < self.last_h or self.step_h <= 0.0:
            raise ValueError("the grid must begin before the epoch and end after it.")
        for span, step in (
            (-self.first_h, self.step_h),
            (self.last_h, self.step_h),
            (180.0, self.latitude_step_deg),
        ):
            if abs(span / step - round(span / step)) > 1e-9:
                raise ValueError("the cells must divide the range evenly, with an edge at 0 h.")

    @property
    def hour_edges(self) -> np.ndarray:
        count = round((self.last_h - self.first_h) / self.step_h)
        return self.first_h + self.step_h * np.arange(count + 1)

    @property
    def latitude_edges(self) -> np.ndarray:
        count = round(180.0 / self.latitude_step_deg)
        return -90.0 + self.latitude_step_deg * np.arange(count + 1)


def storm_grid(
    track: pd.DataFrame,
    epoch: pd.Timestamp,
    *,
    value: str,
    latitude: str,
    grid: EpochGrid | None = None,
) -> np.ndarray:
    """(latitude, hour) cell means of ``value`` minus their pre-epoch mean; NaN where unknown.

    Records whose value is not finite are left out. A latitude without any cell before the epoch
    has no reference and is NaN throughout.
    """
    cfg = grid or EpochGrid()
    hours = (pd.DatetimeIndex(track.index) - epoch) / pd.Timedelta(1, unit="h")
    x = np.asarray(hours, dtype=np.float64)
    lat = track[latitude].to_numpy(dtype=np.float64)
    v = track[value].to_numpy(dtype=np.float64)
    ok = np.isfinite(v) & np.isfinite(lat)
    edges = (cfg.latitude_edges, cfg.hour_edges)
    count, _, _ = np.histogram2d(lat[ok], x[ok], bins=edges)
    total, _, _ = np.histogram2d(lat[ok], x[ok], bins=edges, weights=v[ok])
    with np.errstate(invalid="ignore", divide="ignore"):
        cells = np.where(count >= cfg.min_records, total / count, np.nan)
    before = cfg.hour_edges[:-1] < 0.0
    return cells - _mean(cells[:, before], axis=1)[:, None]


def _mean(values: np.ndarray, axis: int) -> np.ndarray:
    """Mean of the finite entries, NaN where there is none."""
    known = np.isfinite(values)
    n = known.sum(axis=axis)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(n > 0, np.where(known, values, 0.0).sum(axis=axis) / n, np.nan)


@dataclass(frozen=True, slots=True)
class BandCurve:
    """Mean anomaly of a latitude band over storms, with a storm bootstrap interval."""

    band: str
    hour: np.ndarray  # start of each time cell
    mean: np.ndarray
    low: np.ndarray
    high: np.ndarray
    n_storms: np.ndarray

    def arrival_h(self, *, hold: int = 2) -> float:
        """End of the first cell after the epoch from which ``hold`` cells lie above zero.

        The end of the cell, because a disturbance seen in the cell 0-1.5 h arrived "within
        1.5 h". NaN when the interval never clears zero.
        """
        above = (self.low > 0.0) & (self.hour >= 0.0)
        step = float(self.hour[1] - self.hour[0])
        for i in range(len(above) - hold + 1):
            if above[i : i + hold].all():
                return float(self.hour[i]) + step
        return float("nan")

    def peak_h(self) -> float:
        """Middle of the cell after the epoch with the highest mean."""
        after = np.where(self.hour >= 0.0, self.mean, -np.inf)
        after = np.where(np.isfinite(after), after, -np.inf)
        step = float(self.hour[1] - self.hour[0])
        return float(self.hour[int(np.argmax(after))]) + step / 2.0


def band_curves(
    grids: Sequence[np.ndarray] | np.ndarray,
    bands: Mapping[str, tuple[float, float]],
    *,
    grid: EpochGrid | None = None,
    n_resamples: int = 2_000,
    seed: int = 20270207,
    confidence_level: float = 0.95,
) -> dict[str, BandCurve]:
    """Curves for bands of absolute latitude ``name -> (lower, upper)`` in degrees."""
    cfg = grid or EpochGrid()
    stack = np.asarray(grids, dtype=np.float64)
    if stack.ndim != 3 or stack.shape[0] < 1:
        raise ValueError("grids must be a non-empty stack of (latitude, hour) arrays.")
    centre = np.abs(cfg.latitude_edges[:-1] + cfg.latitude_step_deg / 2.0)
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, stack.shape[0], size=(n_resamples, stack.shape[0]))
    tail = (1.0 - confidence_level) / 2.0
    out: dict[str, BandCurve] = {}
    for name, (lower, upper) in bands.items():
        member = (centre >= lower) & (centre < upper)
        if not member.any():
            raise ValueError(f"band {name!r} holds no cell.")
        per_storm = _mean(stack[:, member, :], axis=1)
        known = np.isfinite(per_storm)
        filled = np.where(known, per_storm, 0.0)
        sums = filled[draws].sum(axis=1)
        sizes = known[draws].sum(axis=1)
        with np.errstate(invalid="ignore", divide="ignore"):
            means = np.where(sizes > 0, sums / sizes, np.nan)
        enough = known.sum(axis=0) >= 2
        low, high = np.full((2, per_storm.shape[1]), np.nan)
        if enough.any():
            quantiles = np.nanquantile(means[:, enough], [tail, 1.0 - tail], axis=0)
            low[enough], high[enough] = quantiles
        out[name] = BandCurve(
            name, cfg.hour_edges[:-1], _mean(per_storm, axis=0), low, high, known.sum(axis=0)
        )
    return out


def composite(grids: Sequence[np.ndarray] | np.ndarray, *, min_storms: int = 5) -> np.ndarray:
    """Mean grid over storms; a cell that fewer than ``min_storms`` saw is NaN."""
    stack = np.asarray(grids, dtype=np.float64)
    return np.where(np.isfinite(stack).sum(axis=0) >= min_storms, _mean(stack, axis=0), np.nan)


__all__ = ["BandCurve", "EpochGrid", "band_curves", "composite", "storm_grid"]
