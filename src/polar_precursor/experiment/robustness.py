"""Does the answer depend on choices that could have been made otherwise?

``specification_curve``  the comparison under many defensible analyses, one change at a time and
                         all combinations of the main choices (Simonsohn, Simmons and Nelson 2020);
``null_tests``           the same null hypothesis attacked in four ways: whole-storm exchange with
                         the penalties of the real fit, the same with penalties tuned again,
                         random signs of whole storms (wild cluster), and two t-tests over storms;
``injection_recovery``   a polar signal of known size added to the measured passes: how much of
                         it does the analysis give back?
``power_curve``          the chance that the decision rule says "supported", by size of the true
                         gain and number of storms.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, replace
from itertools import product
from typing import Any

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.history import lagged_blocks, with_blocks
from polar_precursor.design.ladder import GROUP, INTENSITY, PERSISTENCE, TARGET, polar_columns, step
from polar_precursor.design.matrix import INTENSITY_ORDER
from polar_precursor.experiment.pipeline import with_needed_terms
from polar_precursor.experiment.pool import DRIVER_FRACTION
from polar_precursor.metrics.scores import per_storm_losses
from polar_precursor.statistics.bootstrap import cluster_bootstrap, relative_rmse_reduction
from polar_precursor.statistics.nested import clark_west, diebold_mariano
from polar_precursor.statistics.permutation import PolarSeries, permutation_test
from polar_precursor.validation.crossval import CvResult
from polar_precursor.validation.moments import (
    MomentTable,
    fast_cross_validate,
    moment_cross_validate,
)

_INDICES = ("f107_*", "f107a_*", "ap_*", "ap30_*", "kp_*", "dst_*", "sym_h_nt", "symh_*")
_MEMORY = ("em_mem_*", "bz_south_mem_*")


@dataclass(frozen=True, slots=True)
class Choice:
    """One option of one decision: what it changes in the rows, the columns or the settings."""

    name: str
    rows: Callable[[pd.DataFrame], np.ndarray] | None = None
    blank: Callable[[pd.DataFrame], list[str]] | None = None
    config: Callable[[ExperimentConfig], ExperimentConfig] | None = None
    metric: str = "log"


def _drivers(
    *extra: str, replace_all: bool = False
) -> Callable[[ExperimentConfig], ExperimentConfig]:
    def change(config: ExperimentConfig) -> ExperimentConfig:
        kept = () if replace_all else config.drivers.exclude
        return replace(config, drivers=replace(config.drivers, exclude=(*kept, *extra)))

    return change


def _deeper_than(limit: int) -> Callable[[pd.DataFrame], list[str]]:
    def columns(design: pd.DataFrame) -> list[str]:
        prefixes = ("polar_north_lag", "polar_south_lag", "mid_", "older_")
        return [
            c
            for c in design.columns
            if c.startswith(prefixes) and "_lag" in c and int(c.rsplit("lag", 1)[1]) > limit
        ]

    return columns


def _at_least(name: str) -> Callable[[pd.DataFrame], np.ndarray]:
    wanted = INTENSITY_ORDER[INTENSITY_ORDER.index(name) :]
    return lambda design: design[INTENSITY].isin(wanted).to_numpy()


def _lead(low: float, high: float) -> Callable[[pd.DataFrame], np.ndarray]:
    return lambda d: ((d["lead_time_min"] >= low) & (d["lead_time_min"] <= high)).to_numpy()


def _coverage(share: float) -> Callable[[pd.DataFrame], np.ndarray]:
    return lambda d: (d[DRIVER_FRACTION].fillna(0.0) >= share).to_numpy()


def _years(first: int, last: int) -> Callable[[pd.DataFrame], np.ndarray]:
    return lambda d: pd.DatetimeIndex(d["t0_utc"]).year.isin(range(first, last + 1))


def _satellite(name: str) -> Callable[[pd.DataFrame], np.ndarray]:
    return lambda d: (d["satellite"].astype(str) == name).to_numpy()


def _cv(**changes: Any) -> Callable[[ExperimentConfig], ExperimentConfig]:
    return lambda config: replace(config, cv=replace(config.cv, **changes))


def _ridge(**changes: Any) -> Callable[[ExperimentConfig], ExperimentConfig]:
    return lambda config: replace(config, ridge=replace(config.ridge, **changes))


REGISTERED = Choice("as registered")

#: Decision -> options. The first option is the registered one.
CHOICES: dict[str, tuple[Choice, ...]] = {
    "drivers": (
        REGISTERED,
        Choice("solar wind only", config=_drivers(*_INDICES)),
        Choice("no memory integrals", config=_drivers(*_MEMORY)),
        Choice("everything, as in the pilot", config=_drivers(replace_all=True)),
    ),
    "passes per hemisphere": (
        REGISTERED,
        Choice("two", blank=_deeper_than(2)),
        Choice("one", blank=_deeper_than(1)),
    ),
    "satellites in the model": (
        REGISTERED,
        Choice("one model", config=_cv(satellite_models="pooled")),
    ),
    "storm class": (
        REGISTERED,
        Choice("strong and above", rows=_at_least("strong")),
        Choice("severe and above", rows=_at_least("severe")),
    ),
    "L1 coverage": (REGISTERED, Choice("90% of the last 6 h", rows=_coverage(0.9))),
    "lead time": (
        REGISTERED,
        Choice("60-150 min", rows=_lead(60.0, 150.0)),
        Choice("150-270 min", rows=_lead(150.0, 270.0)),
    ),
    "folds": (REGISTERED, Choice("5", config=_cv(outer_folds=5)), Choice("one storm out")),
    "penalty": (
        REGISTERED,
        Choice("fixed at 10", config=_ridge(alphas=(10.0,))),
        Choice("wider grid", config=_ridge(alphas=(1e-3, 1e-1, 1e1, 1e3, 1e4, 1e5))),
    ),
    "storm weight": (REGISTERED, Choice("by samples", metric="samples")),
    "error measure": (
        REGISTERED,
        Choice("relative density error", metric="relative"),
        Choice("absolute error", metric="absolute"),
    ),
    "satellite": (
        REGISTERED,
        Choice("CHAMP only", rows=_satellite("CHAMP")),
        Choice("GRACE-A only", rows=_satellite("GRACE-A")),
    ),
    "years": (
        REGISTERED,
        Choice("2001-2005", rows=_years(2001, 2005)),
        Choice("2006-2010", rows=_years(2006, 2010)),
        Choice("2011-2015", rows=_years(2011, 2015)),
    ),
}
#: Decisions that are crossed with each other in the full curve.
CROSSED: tuple[str, ...] = (
    "drivers",
    "passes per hemisphere",
    "satellites in the model",
    "storm class",
    "L1 coverage",
    "lead time",
)


def _losses(
    design: pd.DataFrame,
    models: Sequence[str],
    config: ExperimentConfig,
    metric: str,
) -> pd.DataFrame:
    specs = [step(name) for name in models]
    by_satellite = config.cv.satellite_models == "separate"
    if metric in ("log", "samples"):
        return moment_cross_validate(design, specs, config).per_storm(by_satellite=by_satellite)
    predictions = fast_cross_validate(design, specs, config).predictions
    y = design[TARGET].to_numpy(dtype=np.float64)
    zero = design.assign(**{TARGET: 0.0})
    gap = predictions.sub(y, axis=0)
    # Written as squared errors of a target of zero, the shared table code applies.
    values = gap.to_numpy(dtype=np.float64)
    scaled = pd.DataFrame(
        np.expm1(values) if metric == "relative" else np.sqrt(np.abs(values)), columns=gap.columns
    )
    return per_storm_losses(zero, scaled, by_satellite=by_satellite)


def _evaluate(
    design: pd.DataFrame,
    config: ExperimentConfig,
    chosen: dict[str, Choice],
    pairs: Sequence[tuple[str, str]],
    *,
    n_resamples: int,
) -> list[dict[str, object]]:
    rows = np.ones(len(design), dtype=bool)
    blank: list[str] = []
    changed = config
    metric = "log"
    for option in chosen.values():
        if option.rows is not None:
            rows &= option.rows(design)
        if option.blank is not None:
            blank += option.blank(design)
        if option.config is not None:
            changed = option.config(changed)
        if option.metric != "log":
            metric = option.metric
    # A constant column adds nothing to a standardised fit. Dropping it could empty a whole family,
    # and a step without one of its families refuses to run.
    table = design[rows].assign(**dict.fromkeys(blank, 0.0)).reset_index(drop=True)
    n_storms = table[GROUP].nunique()
    if chosen.get("folds", REGISTERED).name == "one storm out":
        changed = _cv(outer_folds=n_storms)(changed)
    smallest = (
        table.groupby(table["satellite"].astype(str))[GROUP].nunique().min() if n_storms else 0
    )
    if n_storms < 2 * min(changed.cv.outer_folds, 6) or smallest < 6:
        return []
    if n_storms < changed.cv.outer_folds:
        return []
    models = list(dict.fromkeys(m for pair in pairs for m in pair))
    losses = _losses(table, models, changed, metric)
    out: list[dict[str, object]] = []
    for reference, candidate in pairs:
        boot = cluster_bootstrap(
            losses,
            reference=reference,
            candidate=candidate,
            n_resamples=n_resamples,
            seed=config.test.bootstrap_seed,
            weight="samples" if metric == "samples" else "equal",
        )
        out.append(
            {
                "baseline": reference,
                "with_polar": candidate,
                "rows": len(table),
                "n_storms": boot.n_storms,
                "relative_rmse_reduction": boot.relative_rmse_reduction,
                "ci_low": boot.ci_low,
                "ci_high": boot.ci_high,
                "p_one_sided": boot.p_one_sided,
            }
        )
    return out


def _is_empty(option: Choice, design: pd.DataFrame, config: ExperimentConfig) -> bool:
    """Whether the option leaves no row, or rows, columns and settings all as registered."""
    if option.rows is None and option.blank is None and option.config is None:
        return False  # the registered one, another metric, or one storm out
    kept = np.ones(1, dtype=bool) if option.rows is None else option.rows(design)
    if not np.any(kept):
        return True
    return (
        bool(np.all(kept))
        and (option.blank is None or not option.blank(design))
        and (option.config is None or option.config(config) == config)
    )


def _open_choices(
    design: pd.DataFrame, config: ExperimentConfig, names: Sequence[str]
) -> dict[str, tuple[Choice, ...]]:
    """The options that make a different analysis of these rows.

    A selection that keeps every row is the registered analysis under another name, and with one
    satellite there is nothing to pool; counting such copies would make the curve look firmer.
    """
    out = {
        name: tuple(o for o in CHOICES[name] if not _is_empty(o, design, config)) for name in names
    }
    if design["satellite"].nunique() == 1:
        out.pop("satellites in the model", None)
    return {name: options for name, options in out.items() if len(options) > 1}


def _variants(
    choices: dict[str, tuple[Choice, ...]], *, crossed: bool
) -> Iterator[dict[str, Choice]]:
    if crossed:
        for combination in product(*choices.values()):
            yield dict(zip(choices, combination, strict=True))
        return
    yield {}
    for name, options in choices.items():
        for option in options[1:]:
            yield {name: option}


def specification_curve(
    design: pd.DataFrame,
    config: ExperimentConfig,
    *,
    pairs: Sequence[tuple[str, str]] = (("B3", "M"), ("B3m", "Mm"), ("B3c", "Mc")),
    crossed: bool = False,
    n_resamples: int = 1_000,
    log: Callable[[str], None] | None = None,
) -> pd.DataFrame:
    """One block of rows per analysis; the columns of the decisions say what was chosen.

    Analyses that leave too few storms are absent from the table rather than reported as noise,
    and so are options that change nothing on these rows.
    """
    design = with_needed_terms(design, [m for pair in pairs for m in pair])
    choices = _open_choices(design, config, CROSSED if crossed else tuple(CHOICES))
    rows: list[dict[str, object]] = []
    for count, chosen in enumerate(_variants(choices, crossed=crossed), start=1):
        labels = {name: chosen.get(name, REGISTERED).name for name in choices}
        rows += [
            {**labels, **found}
            for found in _evaluate(design, config, chosen, pairs, n_resamples=n_resamples)
        ]
        if log is not None and count % 25 == 0:
            log(f"  {count} analyses")
    return pd.DataFrame(rows)


def curve_summary(curve: pd.DataFrame) -> pd.DataFrame:
    """Median, range and share of analyses with a gain, per pair."""
    rows = []
    for (reference, candidate), part in curve.groupby(["baseline", "with_polar"], sort=False):
        gain = part["relative_rmse_reduction"]
        rows.append(
            {
                "baseline": reference,
                "with_polar": candidate,
                "analyses": len(part),
                "median": float(gain.median()),
                "lowest": float(gain.min()),
                "highest": float(gain.max()),
                "share_positive": float((gain > 0.0).mean()),
                "share_interval_above_zero": float((part["ci_low"] > 0.0).mean()),
                "share_above_3_percent": float((gain >= 0.03).mean()),
            }
        )
    return pd.DataFrame(rows)


# --------------------------------------------------------------------- null tests


def _reduction(losses: pd.DataFrame, reference: np.ndarray, candidate: str) -> float:
    return relative_rmse_reduction(
        reference, losses[candidate].to_numpy(dtype=np.float64), np.ones(len(losses))
    )


def _with_target(table: MomentTable, design: pd.DataFrame, y: np.ndarray) -> MomentTable:
    """The moment table of the same rows with another target; the big products are kept."""
    m = table.moments
    n_cells = len(m.n)
    values = design.loc[:, list(table.columns)].to_numpy(dtype=np.float64)
    present = np.isfinite(values)
    filled = np.where(present, values, 0.0)

    def summed(weights: np.ndarray) -> np.ndarray:
        order = np.argsort(table.row_cell, kind="stable")
        starts = np.searchsorted(table.row_cell[order], np.arange(n_cells))
        return np.asarray(np.add.reduceat(weights[order], starts, axis=0))

    changed = replace(
        m,
        y=summed(y),
        yy=summed(y * y),
        xy=summed(filled * y[:, None]),
        vy=summed(present * y[:, None]),
    )
    return replace(table, moments=changed)


def wild_cluster_null(
    design: pd.DataFrame,
    config: ExperimentConfig,
    predictions: pd.DataFrame,
    *,
    n_resamples: int,
    seed: int,
) -> np.ndarray:
    """Gains when the errors of the reference model get a random sign per storm cluster.

    ``y* = B3 forecast + s * B3 error`` with ``s = +1 or -1`` for a whole cluster: size, shape and
    autocorrelation of the errors stay, their relation to the polar block averages out. Both
    models are fitted and tuned again on every ``y*``.
    """
    names = (config.test.reference_model, config.test.candidate_model)
    specs = [step(name) for name in names]
    columns = [c for s in specs for c in s.columns(design, exclude=config.drivers.exclude)]
    table = MomentTable.of(design, columns)
    y = design[TARGET].to_numpy(dtype=np.float64)
    expected = predictions[names[0]].to_numpy(dtype=np.float64)
    error = y - expected
    _, cluster = np.unique(design[GROUP].to_numpy(), return_inverse=True)
    rng = np.random.default_rng(seed)
    out = np.empty(n_resamples)
    by_satellite = config.cv.satellite_models == "separate"
    for i in range(n_resamples):
        sign = rng.choice([-1.0, 1.0], size=int(cluster.max()) + 1)
        changed = _with_target(table, design, expected + sign[cluster] * error)
        losses = moment_cross_validate(design, specs, config, table=changed).per_storm(
            by_satellite=by_satellite
        )
        out[i] = _reduction(losses, losses[names[0]].to_numpy(dtype=np.float64), names[1])
    return out


def retuned_storm_null(
    design: pd.DataFrame,
    config: ExperimentConfig,
    *,
    reference: str,
    candidate: str,
    n_resamples: int,
    seed: int,
) -> np.ndarray:
    """The registered exchange of whole polar series with the penalty tuned anew each time."""
    series = PolarSeries.of(design)
    names = polar_columns(design)
    needed = {
        c
        for m in (reference, candidate)
        for c in step(m).columns(design, exclude=config.drivers.exclude)
    }
    facts = {GROUP, INTENSITY, TARGET, "satellite", "t0_utc"}
    design = design[[c for c in design.columns if c in needed or c in facts]]
    by_satellite = config.cv.satellite_models == "separate"
    base = moment_cross_validate(design, [step(reference)], config).per_storm(
        by_satellite=by_satellite
    )[reference]
    rng = np.random.default_rng(seed)
    everyone = np.arange(len(design))
    out = np.empty(n_resamples)
    for i in range(n_resamples):
        moved = design.copy()
        moved[names] = series.rows(series.donors(rng), everyone)
        losses = moment_cross_validate(moved, [step(candidate)], config).per_storm(
            by_satellite=by_satellite
        )
        out[i] = _reduction(losses, base.to_numpy(dtype=np.float64), candidate)
    return out


def _p_value(null: np.ndarray, observed: float) -> float:
    return float((1 + int((null >= observed).sum())) / (len(null) + 1))


def null_tests(
    design: pd.DataFrame,
    config: ExperimentConfig,
    *,
    pairs: Sequence[tuple[str, str]] = (("B3", "M"), ("B3c", "Mc")),
    n_resamples: int = 199,
    n_refits: int = 99,
) -> pd.DataFrame:
    """One row per pair and test. The registered test stays the one that decides.

    ``n_refits`` limits the two tests that tune the penalties again for every rearrangement.
    """
    design = with_needed_terms(design, [m for pair in pairs for m in pair])
    by_satellite = config.cv.satellite_models == "separate"
    usable = [p for p in pairs if not step(p[1]).missing(design)]
    names = list(dict.fromkeys(m for pair in usable for m in pair))
    result: CvResult = fast_cross_validate(design, [step(n) for n in names], config)
    losses = per_storm_losses(design, result.predictions, by_satellite=by_satellite)
    rows: list[dict[str, object]] = []
    for reference, candidate in usable:
        base = losses[reference].to_numpy(dtype=np.float64)
        observed = _reduction(losses, base, candidate)

        def add(
            test: str,
            p: float,
            null: np.ndarray | None = None,
            pair: tuple[str, str] = (reference, candidate),
            found: float = observed,
        ) -> None:
            rows.append(
                {
                    "baseline": pair[0],
                    "with_polar": pair[1],
                    "observed": found,
                    "test": test,
                    "null_mean": np.nan if null is None else float(null.mean()),
                    "null_sd": np.nan if null is None else float(null.std(ddof=1)),
                    "resamples": 0 if null is None else len(null),
                    "p_one_sided": p,
                }
            )

        fixed = permutation_test(
            design,
            result,
            config,
            n_resamples=n_resamples,
            reference=reference,
            candidate=candidate,
        )
        add("whole storms exchanged, penalties kept", fixed.p_value, fixed.null)
        tied = permutation_test(
            design,
            result,
            config,
            n_resamples=n_resamples,
            reference=reference,
            candidate=candidate,
            unit="conditional",
        )
        add("only the unexpected part exchanged (conditional)", tied.p_value, tied.null)
        seed = config.test.permutation_seed
        null = retuned_storm_null(
            design,
            config,
            reference=reference,
            candidate=candidate,
            n_resamples=n_refits,
            seed=seed,
        )
        add("whole storms exchanged, penalties tuned again", _p_value(null, observed), null)
        paired = replace(
            config,
            ladder=(reference, candidate),
            test=replace(config.test, reference_model=reference, candidate_model=candidate),
        )
        null = wild_cluster_null(
            design, paired, result.predictions, n_resamples=n_refits, seed=seed
        )
        add("random sign per storm (wild cluster)", _p_value(null, observed), null)
        for label, test in (
            ("t-test of the loss difference (Diebold-Mariano)", diebold_mariano),
            ("t-test for nested models (Clark-West)", clark_west),
        ):
            found = test(
                design,
                result.predictions,
                reference=reference,
                candidate=candidate,
                by_satellite=by_satellite,
            )
            add(label, found["p_one_sided"])
    return pd.DataFrame(rows)


# ----------------------------------------------------------- signals of known size


def _polar_surprise(design: pd.DataFrame, config: ExperimentConfig) -> pd.DataFrame:
    """Per issuing polar pass: what the reference model's inputs do not explain of its density."""
    keys = ["satellite", "info_storm_row", "info_polar_segment"]
    once = design.drop_duplicates(keys).reset_index(drop=True)
    north = once["info_polar_north"].to_numpy(dtype=np.float64) > 0.5
    value = np.where(north, once["polar_north_lag1"], once["polar_south_lag1"])
    ok = np.isfinite(value)
    table = once[ok].assign(**{TARGET: value[ok]}).reset_index(drop=True)
    reference = step(config.test.reference_model)
    fitted = fast_cross_validate(table, [reference], config).predictions[reference.name]
    surprise = value[ok] - fitted.to_numpy()
    out = table[["satellite", "info_storm_row", "t0_utc"]].assign(surprise=surprise)
    mean = out.groupby(["satellite", "info_storm_row"])["surprise"].transform("mean")
    return out.assign(surprise=out["surprise"] - mean)


def injection_recovery(
    design: pd.DataFrame,
    passes: pd.DataFrame,
    config: ExperimentConfig,
    *,
    shares: Sequence[float] = (0.0, 0.1, 0.2, 0.4, 0.8),
    delay_h: float = 2.5,
) -> pd.DataFrame:
    """Add ``share`` x (polar surprise ``delay_h`` earlier) to every low-latitude pass, refit.

    The history of the baseline is rebuilt from the altered passes, so B3 sees as much of the
    signal in its own past as it would in reality. ``share = 0`` is the data as measured. The
    output says how large a real transfer from the polar cap must be to give a gain of a given
    size, which is how the size of the measured gain can be read.
    """
    surprise = _polar_surprise(design, config)
    lows = passes[passes["band"] == "low"]
    added = np.zeros(len(passes))
    clock = pd.Timestamp("2000-01-01", tz="UTC")
    for (satellite, storm), part in surprise.groupby(["satellite", "info_storm_row"]):
        rows = lows.index[
            (lows["satellite"].astype(str) == str(satellite))
            & (lows["storm_row"] == int(float(str(storm))))
        ]
        when = (pd.DatetimeIndex(part["t0_utc"]) - clock) / pd.Timedelta(1, unit="h")
        order = np.argsort(np.asarray(when))
        aim = (pd.DatetimeIndex(passes.loc[rows, "mid_utc"]) - clock) / pd.Timedelta(1, unit="h")
        added[passes.index.get_indexer(rows)] = np.interp(
            np.asarray(aim) - delay_h,
            np.asarray(when)[order],
            part["surprise"].to_numpy()[order],
            left=0.0,
            right=0.0,
        )
    keys = ["satellite", "storm_row", "segment_id"]
    target_keys = pd.MultiIndex.from_arrays(
        [
            design["satellite"].astype(str),
            design["info_storm_row"].astype(np.int64),
            design["info_target_segment"].astype(np.int64),
        ]
    )
    extra = pd.Series(added, index=pd.MultiIndex.from_frame(passes[keys])).reindex(target_keys)
    pairs = (("B3", "M"), ("B3c", "Mc"))
    models = [m for pair in pairs for m in pair]
    design = with_needed_terms(design, models)
    rows_out: list[dict[str, object]] = []
    for share in shares:
        altered = passes.assign(target_mean=passes["target_mean"] + share * added)
        blocks = lagged_blocks(
            design,
            altered,
            inputs_low=config.samples.inputs_low,
            inputs_polar=config.samples.inputs_polar,
        )
        table = with_blocks(design, blocks)
        table[TARGET] = design[TARGET].to_numpy() + share * extra.to_numpy()
        losses = _losses(table, models, config, "log")
        for reference, candidate in pairs:
            boot = cluster_bootstrap(
                losses,
                reference=reference,
                candidate=candidate,
                n_resamples=2_000,
                seed=config.test.bootstrap_seed,
            )
            rows_out.append(
                {
                    "share_added": share,
                    "sd_added": float(np.nanstd(share * extra.to_numpy())),
                    "baseline": reference,
                    "with_polar": candidate,
                    "relative_rmse_reduction": boot.relative_rmse_reduction,
                    "ci_low": boot.ci_low,
                    "ci_high": boot.ci_high,
                }
            )
    return pd.DataFrame(rows_out)


def power_curve(
    per_storm: pd.DataFrame,
    config: ExperimentConfig,
    *,
    storm_counts: Sequence[int],
    gains: Sequence[float] = (0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10),
    n_simulations: int = 1_000,
    n_resamples: int = 400,
    seed: int | None = None,
) -> pd.DataFrame:
    """Chance of the interval and size criteria at a true gain, from storms already seen.

    The per-storm loss ratios ``M / B3`` are moved in ln so that the pool shows exactly the
    wanted gain; their scatter stays. Studies of ``n`` storms are then drawn with replacement.
    The permutation criterion is left out (it agrees with the interval in all but rare cases),
    so the numbers are slightly optimistic.
    """
    test = config.test
    table = per_storm[[test.reference_model, test.candidate_model]].dropna()
    base = table[test.reference_model].to_numpy(dtype=np.float64)
    ratio = np.log(table[test.candidate_model].to_numpy(dtype=np.float64) / base)
    rng = np.random.default_rng(test.bootstrap_seed if seed is None else seed)
    rows = []
    for gain in gains:
        wanted = (1.0 - gain) ** 2 * base.sum()
        shift = np.log(wanted / float((base * np.exp(ratio)).sum()))
        candidate = base * np.exp(ratio + shift)
        for count in storm_counts:
            above = enough = 0
            for _ in range(n_simulations):
                draw = rng.integers(0, len(base), size=count)
                r, c = base[draw], candidate[draw]
                again = rng.integers(0, count, size=(n_resamples, count))
                values = 1.0 - np.sqrt(c[again].sum(axis=1) / r[again].sum(axis=1))
                low = np.quantile(values, (1.0 - test.confidence_level) / 2.0)
                point = 1.0 - np.sqrt(c.sum() / r.sum())
                above += low > 0.0
                enough += low > 0.0 and point >= test.minimum_effect
            rows.append(
                {
                    "true_gain": gain,
                    "n_storms": count,
                    "share_interval_above_zero": above / n_simulations,
                    "share_supported": enough / n_simulations,
                }
            )
    return pd.DataFrame(rows)


__all__ = [
    "CHOICES",
    "CROSSED",
    "PERSISTENCE",
    "Choice",
    "curve_summary",
    "injection_recovery",
    "null_tests",
    "power_curve",
    "retuned_storm_null",
    "specification_curve",
    "wild_cluster_null",
]
