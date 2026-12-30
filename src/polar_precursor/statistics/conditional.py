"""What the baseline's own inputs say about the polar passes, and what is left.

The exchange of whole polar series between storms (``permutation``) breaks two ties at once: the
one between the polar cap and the low latitudes, which is the question, and the one between the
polar cap and everything the baseline already knows, which is not. A polar block that arrives from
another storm no longer fits the drivers of this one. A real polar block does, and that alone can
help a baseline that answers its drivers along the wrong curve. A small p then says "the polar
block belongs to this storm", not "it knows something the baseline does not".

The conditional exchange keeps the second tie. Every polar value is split into

    value = expected from the inputs of the baseline + remainder,

the expectation fitted on *other* storms, and only the remainders change places between storms. A
storm in the null world so has the polar passes that its own drivers and history call for, with the
surprises of another storm of its class. If the baseline is merely repaired by the polar block, it
is repaired as well in the null world, and the gain of the null world shows by how much. The idea
is the conditional randomisation test of Candes et al. (2018) and the conditional permutation test
of Berrett et al. (2020, J. R. Stat. Soc. B 82, 175-197); here the unit is the storm, because the
passes of one storm are not independent draws.

No such test holds for every possible world (Shah and Peters 2020): its size is as good as the
expectation. That is therefore flexible: every input may act along a broken line with three bends,
and the penalty is tuned on storms that were held out. ``explained`` reports how much of the
polar block it reproduces out of fold.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.ladder import GROUP, polar_columns, step

#: Quantiles of an input at which its line may bend.
BENDS: tuple[float, ...] = (0.25, 0.5, 0.75)
#: Penalties tried, per row of the training storms (features have unit variance).
PENALTIES: tuple[float, ...] = (1e-3, 1e-2, 1e-1, 1.0, 10.0)
#: Inputs that only the target has (its lead time); a polar pass cannot depend on them.
_OF_THE_TARGET = "lead"


@dataclass(frozen=True, slots=True)
class ExpectedPolar:
    """The polar block of every row as the baseline's inputs predict it."""

    values: np.ndarray  # (row, polar column); equal for the rows of one forecast time
    explained: float  # share of the variance within storm classes that it reproduces, out of fold

    def remainder(self, design: pd.DataFrame) -> pd.DataFrame:
        """The design with the polar block replaced by what is not expected."""
        columns = polar_columns(design)
        rest = design[columns].to_numpy(dtype=np.float64) - self.values
        return design.assign(**{name: rest[:, k] for k, name in enumerate(columns)})


def expected_polar(
    design: pd.DataFrame, config: ExperimentConfig, *, reference: str, fold: np.ndarray
) -> ExpectedPolar:
    """Fit the polar block on the inputs of ``reference``; every storm is predicted by others.

    ``fold`` are the folds of the experiment, so a storm that is forecast by some model gets its
    expected polar passes from the same training storms.
    """
    inputs = [
        c
        for c in step(reference).columns(design, exclude=config.drivers.exclude)
        if _OF_THE_TARGET not in c
    ]
    wanted = design[polar_columns(design)].to_numpy(dtype=np.float64)
    first, issue = _forecast_times(design)
    x = _per_forecast_time(design, inputs, first, issue)
    y, cluster = wanted[first], design[GROUP].to_numpy()[first]
    folds = np.asarray(fold)[first]
    satellite = design["satellite"].astype(str).to_numpy()[first]
    if config.cv.satellite_models != "separate":
        satellite = np.zeros(len(first), dtype=np.int64)
    fitted = np.full(y.shape, np.nan)
    for name in np.unique(satellite):
        mine = satellite == name
        for k in np.unique(folds[mine]):
            train, test = np.where(mine & (folds != k))[0], np.where(mine & (folds == k))[0]
            fitted[test] = _fit_and_predict(x[train], y[train], cluster[train], x[test])
    return ExpectedPolar(fitted[issue], _explained(y, fitted))


def _forecast_times(design: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """First row of each forecast time and, per row, the number of its forecast time."""
    keys = ["satellite", GROUP, "t0_utc"]
    issue = design.groupby(keys, sort=False).ngroup().to_numpy()
    _, first = np.unique(issue, return_index=True)
    return first, issue


def _per_forecast_time(
    design: pd.DataFrame, inputs: Sequence[str], first: np.ndarray, issue: np.ndarray
) -> np.ndarray:
    """Inputs per forecast time. Some differ between the two sectors a target can lie in; those
    appear twice, once per sector (a gap when no target of this forecast time lies there)."""
    raw = design[list(inputs)].to_numpy(dtype=np.float64)
    rising = design["target_direction"].astype(str).to_numpy() == "ascending"
    sides = []
    for mask in (rising, ~rising):
        side = np.full((len(first), raw.shape[1]), np.nan)
        rows = np.where(mask)[0][::-1]  # the first row of a forecast time is written last
        side[issue[rows]] = raw[rows]
        sides.append(side)
    up, down = sides
    both = np.isfinite(up) & np.isfinite(down)
    same = np.array([np.array_equal(up[b, k], down[b, k]) for k, b in enumerate(both.T)])
    shared = np.where(np.isfinite(up), up, down)[:, same]
    return np.hstack([shared, up[:, ~same], down[:, ~same]])


def _features(x: np.ndarray, bends: np.ndarray) -> np.ndarray:
    """Gap flags, the inputs, and one ramp per bend; gaps sit at the middle bend."""
    gap = np.isnan(x)
    filled = np.where(gap, bends[bends.shape[0] // 2], x)
    ramps = [np.maximum(filled - bend, 0.0) for bend in bends]
    return np.hstack([gap.astype(np.float64), filled, *ramps])


def _fit_and_predict(
    x: np.ndarray, y: np.ndarray, cluster: np.ndarray, x_new: np.ndarray
) -> np.ndarray:
    seen = np.isfinite(x).any(axis=0)
    x, x_new = x[:, seen], x_new[:, seen]
    bends = np.nanquantile(x, BENDS, axis=0)
    z, z_new = _features(x, bends), _features(x_new, bends)
    centre, scale = z.mean(axis=0), z.std(axis=0)
    varies = scale > 1e-9 * np.maximum(np.abs(centre), 1.0)
    z = (z[:, varies] - centre[varies]) / scale[varies]
    z_new = (z_new[:, varies] - centre[varies]) / scale[varies]
    ids, member = np.unique(cluster, return_inverse=True)
    inner = member % min(5, len(ids))  # storms are numbered by date, so every part spans the years
    out = np.empty((len(z_new), y.shape[1]))
    for patterns, columns in _by_gap_pattern(y):
        rows = np.where(patterns)[0]
        out[:, columns] = _tuned_ridge(z[rows], y[np.ix_(rows, columns)], inner[rows], z_new)
    return out


def _by_gap_pattern(y: np.ndarray) -> list[tuple[np.ndarray, np.ndarray]]:
    """Columns that have the same rows can be fitted together."""
    present = np.isfinite(y)
    _, group = np.unique(present, axis=1, return_inverse=True)
    group = np.ravel(group)
    return [(present[:, group == g][:, 0], np.where(group == g)[0]) for g in np.unique(group)]


def _tuned_ridge(z: np.ndarray, y: np.ndarray, part: np.ndarray, z_new: np.ndarray) -> np.ndarray:
    """Ridge with the penalty that predicts held-out storms best, one for all columns."""
    scores = np.zeros(len(PENALTIES))
    for k in np.unique(part):
        train, test = part != k, part == k
        mean = y[train].mean(axis=0)
        for j, beta in enumerate(_ridge_path(z[train], y[train] - mean)):
            scores[j] += float(((y[test] - mean - z[test] @ beta) ** 2).sum())
    best = int(np.argmin(scores))
    mean = y.mean(axis=0)
    beta = _ridge_path(z, y - mean, PENALTIES[best : best + 1])[0]
    return np.asarray(mean + z_new @ beta)


def _ridge_path(
    z: np.ndarray, y: np.ndarray, penalties: Sequence[float] = PENALTIES
) -> list[np.ndarray]:
    gram, right = z.T @ z, z.T @ y
    eye = np.eye(len(gram))
    return [np.linalg.solve(gram + penalty * len(z) * eye, right) for penalty in penalties]


def _explained(y: np.ndarray, fitted: np.ndarray) -> float:
    ok = np.isfinite(y) & np.isfinite(fitted)
    spread = np.where(ok, y, np.nan) - np.nanmean(np.where(ok, y, np.nan), axis=0)
    left = np.where(ok, y - fitted, np.nan)
    return float(1.0 - np.nansum(left**2) / np.nansum(spread**2))


__all__ = ["BENDS", "PENALTIES", "ExpectedPolar", "expected_polar"]
