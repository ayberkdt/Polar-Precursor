"""Confirmatory test: permute the polar input block across storms, refit, compare.

Three units can be exchanged (``config.test.permutation_unit``).

``"row"`` (pre-registration v1, item 8): the polar columns are shuffled between single samples
within strata of storm class and lead-time bin. A row then gets a polar block that has nothing to
do with the row before it, so the null distribution belongs to polar passes *without
autocorrelation*. Real ones have it: a storm contributes hundreds of rows but one history. On
synthetic storms with the pilot's sampling the row-level null is about ten times too narrow and
the test rejects a true null at twice its nominal rate
(``plans/kanit/permutasyon_birimi_kaniti_cikti_2026-12-28.txt``).

``"storm"``: the polar series of a whole cluster replaces that of another cluster of the same
class and the same satellites, pass by pass from the start of the storm. Order and
autocorrelation inside a series stay; only its link to *this* storm's low latitudes is lost. A
shorter donor series is repeated from its start. This is the exchangeable unit of the design, the
one that the bootstrap already resamples (block permutation: Winkler et al. 2015, NeuroImage 123,
253-268; not re-read in this project).

``"conditional"``: as ``"storm"``, but every storm keeps the polar passes that its own drivers and
history lead one to expect; only what is left over changes places (``statistics.conditional``).

The penalty chosen on the real data is reused per fold in all cases. The inner loop is not
repeated for every permutation; the penalty is a nuisance parameter here.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.ladder import GROUP, INTENSITY, TARGET, polar_columns, step
from polar_precursor.metrics.scores import per_storm_losses
from polar_precursor.models.ridge import column_statistics
from polar_precursor.statistics.bootstrap import relative_rmse_reduction
from polar_precursor.statistics.conditional import expected_polar
from polar_precursor.statistics.exchange import StormExchange
from polar_precursor.validation.crossval import (
    CvResult,
    alpha_key,
    cross_validate,
    cross_validate_by_satellite,
)


@dataclass(frozen=True, slots=True)
class PermutationResult:
    reference: str
    candidate: str
    observed: float
    null: np.ndarray
    n_resamples: int
    seed: int
    one_sided: bool
    unit: str = "row"
    #: Clusters that are alone in their stratum: they keep their own polar series in every
    #: rearrangement, which pulls the null towards the observed value (the safe direction).
    n_fixed: int = 0
    #: Unit "conditional" only: share of the polar block that the reference's inputs explain.
    explained: float = float("nan")

    @property
    def p_value(self) -> float:
        extreme = (
            self.null >= self.observed
            if self.one_sided
            else np.abs(self.null) >= abs(self.observed)
        )
        return float((1 + int(extreme.sum())) / (self.n_resamples + 1))

    def line(self) -> str:
        side = "one-sided" if self.one_sided else "two-sided"
        unit = {
            "row": "",
            "storm": ", whole storms exchanged",
            "conditional": ", unexpected part of whole storms exchanged",
        }[self.unit]
        return (
            f"permutation ({side}, {self.n_resamples} resamples, seed {self.seed}{unit}): observed "
            f"{100 * self.observed:+.2f}%, null mean {100 * self.null.mean():+.2f}% "
            f"(SD {100 * self.null.std(ddof=1):.2f}%), p = {self.p_value:.4f}"
            + (f"; clusters without an exchange partner: {self.n_fixed}" if self.n_fixed else "")
        )


def permute_polar_block(
    design: pd.DataFrame, *, strata: Sequence[str], rng: np.random.Generator
) -> pd.DataFrame:
    """Copy of ``design`` with the polar columns shuffled among rows of each stratum."""
    columns = polar_columns(design)
    if not columns:
        raise ValueError("design has no polar columns to permute.")
    permuted = design.copy()
    block = design[columns].to_numpy()
    if strata:
        keys = design[list(strata)].astype(str).agg("|".join, axis=1).to_numpy()
    else:
        keys = np.zeros(len(design), dtype=np.int64)
    new_block = block.copy()
    for key in np.unique(keys):
        rows = np.where(keys == key)[0]
        new_block[rows] = block[rng.permutation(rows)]
    permuted[columns] = new_block
    return permuted


def _statistic(per_storm: pd.DataFrame, reference: str, candidate: str, weight: str) -> float:
    ok = np.isfinite(per_storm[reference]) & np.isfinite(per_storm[candidate])
    table = per_storm[ok]
    weights = (
        np.ones(len(table)) if weight == "equal" else table["n_samples"].to_numpy(dtype=np.float64)
    )
    return relative_rmse_reduction(
        table[reference].to_numpy(dtype=np.float64),
        table[candidate].to_numpy(dtype=np.float64),
        weights,
    )


# --------------------------------------------------------------- whole storms


@dataclass(frozen=True, slots=True)
class PolarSeries:
    """The polar block as one series per satellite and cluster."""

    clusters: np.ndarray  # cluster ids, ascending; positions below refer to this array
    cluster: np.ndarray  # row -> position of its cluster
    satellite: np.ndarray  # row -> number of its satellite
    step: np.ndarray  # row -> number of its forecast time within satellite and cluster
    values: np.ndarray  # (satellite, cluster, step, column), short series repeated
    strata: np.ndarray  # cluster position -> stratum (class and set of satellites)

    @classmethod
    def of(cls, design: pd.DataFrame) -> PolarSeries:
        columns = polar_columns(design)
        if not columns:
            raise ValueError("design has no polar columns to permute.")
        block = design[columns].to_numpy(dtype=np.float64)
        clusters, cluster = np.unique(design[GROUP].to_numpy(), return_inverse=True)
        names, satellite = np.unique(
            design["satellite"].astype(str).to_numpy(), return_inverse=True
        )
        times = design["t0_utc"].to_numpy()
        step = np.zeros(len(design), dtype=np.int64)
        series: dict[tuple[int, int], np.ndarray] = {}
        for sat in range(len(names)):
            for position in range(len(clusters)):
                rows = np.where((satellite == sat) & (cluster == position))[0]
                if rows.size == 0:
                    continue
                _, first, inverse = np.unique(times[rows], return_index=True, return_inverse=True)
                step[rows] = inverse
                series[sat, position] = block[rows[first]]
                if not np.array_equal(block[rows], block[rows[first]][inverse], equal_nan=True):
                    raise ValueError(
                        f"cluster {clusters[position]}, {names[sat]}: rows of one forecast time "
                        "carry different polar passes, so the storm has no single polar series."
                    )
        longest = max(len(part) for part in series.values())
        values = np.full((len(names), len(clusters), longest, len(columns)), np.nan)
        for (sat, position), part in series.items():
            values[sat, position] = part[np.arange(longest) % len(part)]
        intensity = design.groupby(GROUP)[INTENSITY].first().reindex(clusters).astype(str)
        present = [
            "+".join(names[sat] for sat in range(len(names)) if (sat, position) in series)
            for position in range(len(clusters))
        ]
        strata = np.array([f"{c}|{p}" for c, p in zip(intensity, present, strict=True)])
        return cls(clusters, cluster, satellite, step, values, strata)

    @property
    def n_fixed(self) -> int:
        """Clusters that have no other cluster of their class and satellites to swap with."""
        _, size = np.unique(self.strata, return_counts=True)
        return int((size == 1).sum())

    def donors(self, rng: np.random.Generator) -> np.ndarray:
        """One rearrangement: cluster position -> position of the cluster it gets its series from.

        Both satellites of a cluster move together, because their series share the storm.
        """
        order = np.arange(len(self.clusters))
        for stratum in np.unique(self.strata):
            members = np.where(self.strata == stratum)[0]
            order[members] = members[rng.permutation(len(members))]
        return order

    def rows(self, donors: np.ndarray, rows: np.ndarray) -> np.ndarray:
        """Polar block of the given design rows under a rearrangement."""
        return self.values[self.satellite[rows], donors[self.cluster[rows]], self.step[rows]]


#: Polar block of the given design rows under one rearrangement.
Draw = Callable[[np.ndarray], np.ndarray]


def refit_losses(
    design: pd.DataFrame,
    series: PolarSeries,
    draws: Sequence[Draw],
    cv_result: CvResult,
    config: ExperimentConfig,
    candidate: str,
) -> np.ndarray:
    """MSE per rearrangement, satellite and cluster of the candidate refitted on each.

    The same fit as ``cross_validate`` with fixed penalties, on the rows. The tests compare
    ``exchange.StormExchange``, which does the work of the permutation test, with this function.
    """
    spec = step(candidate)
    polar = set(polar_columns(design))
    columns = spec.columns(design, exclude=config.drivers.exclude)
    if not polar <= set(columns):
        raise ValueError(f"{candidate} does not use the polar block.")
    fixed = design[[c for c in columns if c not in polar]].to_numpy(dtype=np.float64)
    y = design[TARGET].to_numpy(dtype=np.float64)
    standardise = config.ridge.standardise
    separate = config.cv.satellite_models == "separate"
    names = np.unique(design["satellite"].astype(str).to_numpy())
    n_sat, n_clusters = len(names), len(series.clusters)
    cell = series.satellite * n_clusters + series.cluster
    count = np.bincount(cell, minlength=n_sat * n_clusters).astype(np.float64)
    squares = np.zeros((len(draws), n_sat * n_clusters))
    parts: list[tuple[str | None, np.ndarray]] = (
        [(str(name), series.satellite == sat) for sat, name in enumerate(names)]
        if separate
        else [(None, np.ones(len(design), dtype=bool))]
    )
    n_fixed, n_polar = fixed.shape[1], len(polar)
    for satellite, member in parts:
        alphas = cv_result.alphas[alpha_key(candidate, satellite)]
        for k, alpha in enumerate(alphas):
            train = np.where(member & (cv_result.fold != k))[0]
            test = np.where(member & (cv_result.fold == k))[0]
            if test.size == 0:
                continue
            means, scales = column_statistics(fixed[train], standardise=standardise)
            z = [
                (np.where(np.isnan(fixed[rows]), means, fixed[rows]) - means) / scales
                for rows in (train, test)
            ]
            centre = float(y[train].mean())
            target = y[train] - centre
            gram = np.empty((n_fixed + n_polar, n_fixed + n_polar))
            right = np.empty(n_fixed + n_polar)
            gram[:n_fixed, :n_fixed] = z[0].T @ z[0]
            right[:n_fixed] = z[0].T @ target
            for j, draw in enumerate(draws):
                raw = [draw(rows) for rows in (train, test)]
                p_means, p_scales = column_statistics(raw[0], standardise=standardise)
                p = [(np.where(np.isnan(part), p_means, part) - p_means) / p_scales for part in raw]
                cross = z[0].T @ p[0]
                gram[:n_fixed, n_fixed:] = cross
                gram[n_fixed:, :n_fixed] = cross.T
                gram[n_fixed:, n_fixed:] = p[0].T @ p[0]
                right[n_fixed:] = p[0].T @ target
                beta = np.linalg.solve(gram + alpha * np.eye(len(right)), right)
                residual = y[test] - centre - z[1] @ beta[:n_fixed] - p[1] @ beta[n_fixed:]
                squares[j] += np.bincount(
                    cell[test], weights=residual**2, minlength=n_sat * n_clusters
                )
    with np.errstate(invalid="ignore", divide="ignore"):
        losses = np.where(count > 0, squares / count, np.nan)
    return losses.reshape(len(draws), n_sat, n_clusters)


def _storm_null(
    design: pd.DataFrame,
    series: PolarSeries,
    cv_result: CvResult,
    config: ExperimentConfig,
    observed: pd.DataFrame,
    *,
    reference: str,
    candidate: str,
    n: int,
    seed: int,
    stays: np.ndarray | None = None,
) -> np.ndarray:
    rng = np.random.default_rng(seed)
    identity = np.arange(len(series.clusters))
    orders = [identity, *(series.donors(rng) for _ in range(n))]
    exchange = StormExchange(
        design,
        spec=step(candidate),
        cluster=series.cluster,
        satellite=series.satellite,
        step=series.step,
        values=series.values,
        strata=series.strata,
        cv_result=cv_result,
        config=config,
        stays=stays,
    )
    losses = np.stack([exchange.losses(order) for order in orders])
    by_satellite = config.cv.satellite_models == "separate"
    table = observed.reindex(series.clusters)
    weights = (
        np.ones(len(table))
        if config.test.storm_weight == "equal"
        else table["n_samples"].to_numpy(dtype=np.float64)
    )
    if by_satellite:
        per_cluster = np.nanmean(losses, axis=1)
    else:
        count = np.zeros(losses.shape[1:])
        np.add.at(count, (series.satellite, series.cluster), 1.0)
        per_cluster = np.nansum(losses * count, axis=1) / count.sum(axis=0)
    # The unmoved series must give back the loss that cross-validation found.
    found = table[candidate].to_numpy(dtype=np.float64)
    if not np.allclose(per_cluster[0], found, rtol=1e-6, atol=1e-12):
        raise RuntimeError("the refit of the unpermuted design does not reproduce its losses.")
    reference_losses = table[reference].to_numpy(dtype=np.float64)
    return np.array(
        [relative_rmse_reduction(reference_losses, row, weights) for row in per_cluster[1:]]
    )


def permutation_test(
    design: pd.DataFrame,
    cv_result: CvResult,
    config: ExperimentConfig,
    *,
    n_resamples: int | None = None,
    seed: int | None = None,
    reference: str | None = None,
    candidate: str | None = None,
    unit: str | None = None,
) -> PermutationResult:
    """Null distribution of the primary metric with the polar block permuted across storms.

    ``unit`` overrides ``config.test.permutation_unit``.
    """
    reference = config.test.reference_model if reference is None else reference
    candidate = config.test.candidate_model if candidate is None else candidate
    n = config.test.permutation_resamples if n_resamples is None else n_resamples
    used_seed = config.test.permutation_seed if seed is None else seed
    weight = config.test.storm_weight
    unit = config.test.permutation_unit if unit is None else unit
    by_satellite = config.cv.satellite_models == "separate"
    observed_losses = per_storm_losses(
        design, cv_result.predictions, [reference, candidate], by_satellite=by_satellite
    )
    observed = _statistic(observed_losses, reference, candidate, weight)
    if unit in ("storm", "conditional"):
        expected = None
        if unit == "conditional":
            expected = expected_polar(design, config, reference=reference, fold=cv_result.fold)
        series = PolarSeries.of(design if expected is None else expected.remainder(design))
        null = _storm_null(
            design,
            series,
            cv_result,
            config,
            observed_losses,
            reference=reference,
            candidate=candidate,
            n=n,
            seed=used_seed,
            stays=None if expected is None else expected.values,
        )
        return PermutationResult(
            reference,
            candidate,
            observed,
            null,
            n,
            used_seed,
            config.test.one_sided,
            unit,
            series.n_fixed,
            float("nan") if expected is None else expected.explained,
        )
    reference_losses = observed_losses[reference]
    rng = np.random.default_rng(used_seed)
    spec = step(candidate)
    refit_all = cross_validate_by_satellite if by_satellite else cross_validate
    strata = (*(("satellite",) if by_satellite else ()), *config.test.permutation_strata)
    null = np.empty(n)
    for i in range(n):
        permuted = permute_polar_block(design, strata=strata, rng=rng)
        refit = refit_all(
            permuted, [spec], config, fold=cv_result.fold, fixed_alphas=cv_result.alphas
        )
        candidate_losses = per_storm_losses(
            permuted, refit.predictions, [candidate], by_satellite=by_satellite
        )
        table = pd.DataFrame(
            {
                reference: reference_losses,
                candidate: candidate_losses[candidate],
                "n_samples": observed_losses["n_samples"],
            }
        )
        null[i] = _statistic(table, reference, candidate, weight)
    return PermutationResult(
        reference, candidate, observed, null, n, used_seed, config.test.one_sided, unit
    )


__all__ = [
    "PermutationResult",
    "PolarSeries",
    "permutation_test",
    "permute_polar_block",
    "refit_losses",
]
