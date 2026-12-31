"""Ridge cross-validation from second moments: the same numbers, tens of times faster.

A ridge fit with train-mean imputation and standardisation needs nothing of its training rows but
sums of products. Those sums add up over storms, so they are taken once per satellite and storm;
every fold, inner fold, penalty and subset of columns is then a small matrix problem, whatever
the number of rows.

Gaps are the only complication. A gap is replaced by the *training* mean of its column, which
changes with the fold. With ``V`` the 0/1 matrix of values present and ``X`` the data with gaps
set to zero, the standardised feature is ``Z = V * (X - mean) / scale``, and

    Z'Z = (X'X - (X'V) mean - mean (V'X) + mean mean' (V'V)) / (scale scale')

so the three products ``X'X``, ``X'V`` and ``V'V`` per storm are enough.

This is a second implementation of ``validation.crossval``, written differently on purpose. The
tests hold the two together (``assert_engines_agree``), and the main run fits the two models of its
headline with both and says in its report not to use the run if they disagree. Everything that
needs hundreds of refits (the robustness grid, permutations with re-tuned penalties, injected
signals) uses this one.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.ladder import (
    GROUP,
    INTENSITY,
    PERSISTENCE,
    TARGET,
    ModelSpec,
)
from polar_precursor.validation.crossval import CvResult, alpha_key, same_columns
from polar_precursor.validation.folds import grouped_folds


@dataclass(frozen=True, slots=True)
class Moments:
    """Sums over the rows of each cell (one satellite in one storm cluster)."""

    n: np.ndarray  # (cell,)
    y: np.ndarray  # (cell,)
    yy: np.ndarray  # (cell,)
    x: np.ndarray  # (cell, column)
    v: np.ndarray  # (cell, column)
    xy: np.ndarray  # (cell, column)
    vy: np.ndarray  # (cell, column)
    xx: np.ndarray  # (cell, column, column)
    xv: np.ndarray  # (cell, column, column)
    vv: np.ndarray  # (cell, column, column)

    def total(self, cells: np.ndarray) -> Moments:
        """One set of sums over the given cells (leading axis dropped)."""
        return Moments(*(getattr(self, name)[cells].sum(axis=0) for name in _FIELDS))

    def cell(self, index: int) -> Moments:
        return Moments(*(getattr(self, name)[index] for name in _FIELDS))

    def __sub__(self, other: Moments) -> Moments:
        return Moments(*(getattr(self, k) - getattr(other, k) for k in _FIELDS))

    def pick(self, columns: np.ndarray) -> Moments:
        """The same cells with a subset of the columns."""
        down, across = columns[:, None], columns[None, :]
        return Moments(
            self.n,
            self.y,
            self.yy,
            self.x[..., columns],
            self.v[..., columns],
            self.xy[..., columns],
            self.vy[..., columns],
            self.xx[..., down, across],
            self.xv[..., down, across],
            self.vv[..., down, across],
        )


_FIELDS = ("n", "y", "yy", "x", "v", "xy", "vy", "xx", "xv", "vv")


@dataclass(frozen=True, slots=True)
class MomentTable:
    """Moments of a design with the bookkeeping that ties cells to satellites and storms."""

    columns: tuple[str, ...]
    clusters: np.ndarray  # ascending
    satellites: tuple[str, ...]
    cell_cluster: np.ndarray  # (cell,) position in ``clusters``
    cell_satellite: np.ndarray  # (cell,) position in ``satellites``
    row_cell: np.ndarray  # (row,)
    moments: Moments
    intensity: tuple[str, ...]  # per cluster

    @classmethod
    def of(cls, design: pd.DataFrame, columns: Sequence[str]) -> MomentTable:
        names = tuple(dict.fromkeys(columns))
        clusters, cluster = np.unique(design[GROUP].to_numpy(), return_inverse=True)
        labels, satellite = np.unique(
            design["satellite"].astype(str).to_numpy(), return_inverse=True
        )
        code = satellite * len(clusters) + cluster
        used, row_cell = np.unique(code, return_inverse=True)
        values = design.loc[:, list(names)].to_numpy(dtype=np.float64)
        y = design[TARGET].to_numpy(dtype=np.float64)
        first = design.groupby(GROUP)[INTENSITY].first().reindex(clusters)
        return cls(
            names,
            clusters,
            tuple(str(s) for s in labels),
            used % len(clusters),
            used // len(clusters),
            row_cell,
            _collect(values, y, row_cell, len(used)),
            tuple(first.astype(str)),
        )

    def positions(self, columns: Sequence[str]) -> np.ndarray:
        where = {name: i for i, name in enumerate(self.columns)}
        return np.array([where[c] for c in columns], dtype=np.int64)


def _collect(values: np.ndarray, y: np.ndarray, row_cell: np.ndarray, n_cells: int) -> Moments:
    p = values.shape[1]
    out = {
        "n": np.zeros(n_cells),
        "y": np.zeros(n_cells),
        "yy": np.zeros(n_cells),
        **{k: np.zeros((n_cells, p)) for k in ("x", "v", "xy", "vy")},
        **{k: np.zeros((n_cells, p, p)) for k in ("xx", "xv", "vv")},
    }
    order = np.argsort(row_cell, kind="stable")
    edges = np.searchsorted(row_cell[order], np.arange(n_cells + 1))
    for c in range(n_cells):
        rows = order[edges[c] : edges[c + 1]]
        present = ~np.isnan(values[rows])
        v = present.astype(np.float64)
        x = np.where(present, values[rows], 0.0)
        t = y[rows]
        out["n"][c], out["y"][c], out["yy"][c] = len(rows), t.sum(), t @ t
        out["x"][c], out["v"][c] = x.sum(axis=0), v.sum(axis=0)
        out["xy"][c], out["vy"][c] = x.T @ t, v.T @ t
        out["xx"][c], out["xv"][c], out["vv"][c] = x.T @ x, x.T @ v, v.T @ v
    return Moments(**out)


@dataclass(frozen=True, slots=True)
class Scaling:
    mean: np.ndarray
    scale: np.ndarray
    centre: float  # of the target


def _scaling(m: Moments, *, standardise: bool) -> Scaling:
    """Column means and scales as ``models.ridge.column_statistics`` gives them."""
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = np.where(m.v > 0, m.x / m.v, 0.0)
        second = np.where(m.v > 0, np.diagonal(m.xx) / m.v, 0.0)
    variance = second - mean**2
    # A constant column leaves rounding noise where the row-wise formula gives exactly zero.
    floor = 1e-13 * np.maximum(second, mean**2)
    scale = (
        np.sqrt(np.where(variance > floor, variance, 0.0)) if standardise else np.ones_like(mean)
    )
    return Scaling(mean, np.where(scale > 0.0, scale, 1.0), float(m.y / m.n))


def _standardised(m: Moments, s: Scaling) -> tuple[np.ndarray, np.ndarray, float]:
    """``Z'Z``, ``Z'(y - centre)`` and ``sum (y - centre)^2`` of the rows behind ``m``."""
    cross = m.xv * s.mean
    gram = m.xx - cross - cross.T + np.outer(s.mean, s.mean) * m.vv
    gram /= np.outer(s.scale, s.scale)
    right = (m.xy - s.mean * m.vy - s.centre * (m.x - s.mean * m.v)) / s.scale
    total = float(m.yy - 2.0 * s.centre * m.y + s.centre**2 * m.n)
    return gram, right, total


def _solve(gram: np.ndarray, right: np.ndarray, alpha: float) -> np.ndarray:
    return np.linalg.solve(gram + alpha * np.eye(len(right)), right)


def _sse(m: Moments, s: Scaling, beta: np.ndarray) -> float:
    gram, right, total = _standardised(m, s)
    return float(total - 2.0 * beta @ right + beta @ gram @ beta)


def _choose_alpha(
    sub: Moments,
    train_cells: np.ndarray,
    pooled: Moments,
    inner_fold: np.ndarray,
    config: ExperimentConfig,
) -> float:
    alphas = config.ridge.alphas
    errors = np.zeros(len(alphas))
    for k in np.unique(inner_fold):
        held = sub.total(train_cells[inner_fold == k])
        fit = pooled - held
        scaling = _scaling(fit, standardise=config.ridge.standardise)
        gram, right, _ = _standardised(fit, scaling)
        g_test, r_test, total = _standardised(held, scaling)
        for i, alpha in enumerate(alphas):
            beta = _solve(gram, right, alpha)
            errors[i] += total - 2.0 * beta @ r_test + beta @ g_test @ beta
    return alphas[int(np.argmin(errors))]


@dataclass(frozen=True, slots=True)
class MomentCv:
    """Losses of a moment cross-validation: one value per satellite and storm."""

    table: MomentTable
    sse: dict[str, np.ndarray]  # model -> (cell,)
    alphas: dict[str, tuple[float, ...]]
    fold_of_cluster: np.ndarray
    predictions: pd.DataFrame | None = None  # row-aligned with the design, when asked for

    def per_storm(self, *, by_satellite: bool) -> pd.DataFrame:
        """The table that ``metrics.per_storm_losses`` builds from predictions."""
        t = self.table
        n = t.moments.n
        size = len(t.clusters)
        count = np.bincount(t.cell_cluster, weights=n, minlength=size)
        out: dict[str, object] = {
            "n_samples": count.astype(np.int64),
            INTENSITY: list(t.intensity),
        }
        if by_satellite:
            seen = np.bincount(t.cell_cluster, minlength=size)
            out["n_satellites"] = seen
        for name, sse in self.sse.items():
            if by_satellite:
                out[name] = np.bincount(t.cell_cluster, weights=sse / n, minlength=size) / seen
            else:
                out[name] = np.bincount(t.cell_cluster, weights=sse, minlength=size) / count
        return pd.DataFrame(out, index=pd.Index(t.clusters, name=GROUP))


def cluster_folds(design: pd.DataFrame, clusters: np.ndarray, n_folds: int) -> np.ndarray:
    """Fold of each cluster under the rule of ``grouped_folds`` (epoch order, dealt in turn)."""
    first = design.groupby(GROUP)["t0_utc"].min().reindex(clusters)
    return grouped_folds(clusters, first.to_numpy(), n_folds)


def moment_cross_validate(
    design: pd.DataFrame,
    specs: Sequence[ModelSpec],
    config: ExperimentConfig,
    *,
    table: MomentTable | None = None,
    fold_of_cluster: np.ndarray | None = None,
    fixed_alphas: dict[str, tuple[float, ...]] | None = None,
    predict: bool = False,
) -> MomentCv:
    """Nested storm-grouped cross-validation of fitted ladder steps.

    Same folds, scaling, imputation, penalties and tie-breaking as ``cross_validate`` or, with
    ``cv.satellite_models = "separate"``, ``cross_validate_by_satellite``. Steps that are not
    fitted (B0, B1) have no moments and are left out. ``predict`` also returns the out-of-fold
    prediction of every row. A cluster with fold -1 is learned from and never held out.
    """
    fitted = [spec for spec in specs if spec.fitted]
    columns = {s.name: s.columns(design, exclude=config.drivers.exclude) for s in fitted}
    if table is None:
        table = MomentTable.of(design, [c for part in columns.values() for c in part])
    if fold_of_cluster is None:
        fold_of_cluster = cluster_folds(design, table.clusters, config.cv.outer_folds)
    first = design.groupby(GROUP)["t0_utc"].min()
    first_by_satellite = design.groupby([design["satellite"].astype(str), GROUP])["t0_utc"].min()
    separate = config.cv.satellite_models == "separate"
    parts: list[tuple[str | None, np.ndarray]] = (
        [(s, np.where(table.cell_satellite == i)[0]) for i, s in enumerate(table.satellites)]
        if separate
        else [(None, np.arange(len(table.cell_cluster)))]
    )
    n_folds = int(fold_of_cluster.max()) + 1
    sse: dict[str, np.ndarray] = {}
    alphas: dict[str, tuple[float, ...]] = {}
    predicted: dict[str, np.ndarray] = {}
    rows_of = None
    if predict:
        order = np.argsort(table.row_cell, kind="stable")
        edges = np.searchsorted(table.row_cell[order], np.arange(len(table.cell_cluster) + 1))
        rows_of = [order[a:b] for a, b in zip(edges[:-1], edges[1:], strict=True)]
    for spec in fitted:
        sub = table.moments.pick(table.positions(columns[spec.name]))
        raw = design[columns[spec.name]].to_numpy(dtype=np.float64) if predict else None
        if predict:
            predicted[spec.name] = np.full(len(design), np.nan)
        loss = np.full(len(table.cell_cluster), np.nan)
        for satellite, cells in parts:
            key = alpha_key(spec.name, satellite)
            pooled = sub.total(cells)
            fold = fold_of_cluster[table.cell_cluster[cells]]
            chosen: list[float] = []
            for k in range(n_folds):
                test = cells[fold == k]
                train = cells[fold != k]
                fit = pooled - sub.total(test)
                if fixed_alphas is not None and key in fixed_alphas:
                    alpha = fixed_alphas[key][k]
                else:
                    alpha = _tuned(
                        sub, table, train, fit, first, first_by_satellite, satellite, config
                    )
                chosen.append(alpha)
                if len(test) == 0:  # this satellite saw no storm of the fold
                    continue
                scaling = _scaling(fit, standardise=config.ridge.standardise)
                gram, right, _ = _standardised(fit, scaling)
                beta = _solve(gram, right, alpha)
                for cell in test:
                    loss[cell] = _sse(sub.cell(int(cell)), scaling, beta)
                if raw is not None and rows_of is not None:
                    rows = np.concatenate([rows_of[int(cell)] for cell in test])
                    filled = np.where(np.isnan(raw[rows]), scaling.mean, raw[rows])
                    z = (filled - scaling.mean) / scaling.scale
                    predicted[spec.name][rows] = scaling.centre + z @ beta
            alphas[key] = tuple(chosen)
        sse[spec.name] = loss
    out = pd.DataFrame(predicted) if predict else None
    return MomentCv(table, sse, alphas, fold_of_cluster, out)


def fast_cross_validate(
    design: pd.DataFrame,
    specs: Sequence[ModelSpec],
    config: ExperimentConfig,
    *,
    fold_of_cluster: np.ndarray | None = None,
    fixed_alphas: dict[str, tuple[float, ...]] | None = None,
) -> CvResult:
    """``cross_validate`` / ``cross_validate_by_satellite`` through the moment engine.

    Returns the same type, with B0 and B1 filled in, so scores and tests do not know which
    engine made the predictions.
    """
    result = moment_cross_validate(
        design,
        specs,
        config,
        fold_of_cluster=fold_of_cluster,
        fixed_alphas=fixed_alphas,
        predict=True,
    )
    assert result.predictions is not None
    columns: dict[str, np.ndarray] = {}
    for spec in specs:
        if spec.name == "B0":
            columns[spec.name] = np.zeros(len(design))
        elif spec.name == "B1":
            columns[spec.name] = design[PERSISTENCE].to_numpy(dtype=np.float64)
        else:
            columns[spec.name] = result.predictions[spec.name].to_numpy()
    fold = result.fold_of_cluster[result.table.cell_cluster[result.table.row_cell]]
    return CvResult(pd.DataFrame(columns), fold, result.alphas)


def fast_forecast_elsewhere(
    learn: pd.DataFrame, new: pd.DataFrame, specs: Sequence[ModelSpec], config: ExperimentConfig
) -> CvResult:
    """``crossval.forecast_elsewhere`` through the moment engine."""
    same_columns(learn, new, specs, config)
    # Two catalogues number their clusters from one each; the satellites count as one.
    shift = int(learn[GROUP].max()) + 1
    both = pd.concat([learn, new.assign(**{GROUP: new[GROUP] + shift})], ignore_index=True)
    one_model = replace(config, cv=replace(config.cv, satellite_models="pooled"))
    held_out = np.where(np.unique(both[GROUP].to_numpy()) >= shift, 0, -1)
    found = fast_cross_validate(both, specs, one_model, fold_of_cluster=held_out)
    return CvResult(
        found.predictions.iloc[len(learn) :].reset_index(drop=True),
        np.zeros(len(new), dtype=np.int64),
        found.alphas,
    )


def _tuned(
    sub: Moments,
    table: MomentTable,
    train: np.ndarray,
    fit: Moments,
    first: pd.Series,
    first_by_satellite: pd.Series,
    satellite: str | None,
    config: ExperimentConfig,
) -> float:
    """Penalty from the inner loop, its folds dealt over the training storms by epoch."""
    members = np.unique(table.cell_cluster[train])
    n_inner = min(config.cv.inner_folds, len(members))
    if n_inner < 2 or len(config.ridge.alphas) == 1:
        return config.ridge.alphas[0]
    ids = table.clusters[members]
    epochs = first if satellite is None else first_by_satellite.loc[satellite]
    inner = grouped_folds(ids, epochs.reindex(ids).to_numpy(), n_inner)
    inner_of = np.full(len(table.clusters), -1)
    inner_of[members] = inner
    return _choose_alpha(sub, train, fit, inner_of[table.cell_cluster[train]], config)


def assert_engines_agree(
    design: pd.DataFrame,
    result: CvResult,
    per_storm: pd.DataFrame,
    specs: Sequence[ModelSpec],
    config: ExperimentConfig,
    *,
    rtol: float = 1e-6,
) -> float:
    """Recompute the losses of ``specs`` from moments; raise if they differ from ``per_storm``.

    Returns the largest relative difference found. The penalties are tuned again here, so an
    agreement covers the folds, the inner loop and the fit.
    """
    again = moment_cross_validate(design, specs, config)
    separate = config.cv.satellite_models == "separate"
    losses = again.per_storm(by_satellite=separate).reindex(per_storm.index)
    worst = 0.0
    for spec in specs:
        if not spec.fitted:
            continue
        a = per_storm[spec.name].to_numpy(dtype=np.float64)
        b = losses[spec.name].to_numpy(dtype=np.float64)
        worst = max(worst, float(np.nanmax(np.abs(a - b) / a)))
        keys = [k for k in again.alphas if k == spec.name or k.endswith(f"/{spec.name}")]
        differ = [k for k in keys if not np.array_equal(again.alphas[k], result.alphas[k], True)]
        if differ or worst > rtol:
            raise RuntimeError(
                f"{spec.name}: the two cross-validation engines disagree (largest relative "
                f"difference {worst:.2e}; penalties differ in {differ or 'no fold'})."
            )
    return worst


__all__ = [
    "MomentCv",
    "MomentTable",
    "Moments",
    "assert_engines_agree",
    "cluster_folds",
    "fast_cross_validate",
    "fast_forecast_elsewhere",
    "moment_cross_validate",
]
