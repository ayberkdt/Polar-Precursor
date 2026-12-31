"""How good is this, against everything else one could have used?

The registered analysis compares two linear models. This module sets them beside

- the whole ladder and its extensions (nonlinear driver terms, auroral indices, modelled polar
  heating, published models as features, everything at once);
- published thermosphere models as forecasts, with the indices known at t0 and in three forms:
  as they are, recalibrated on the latest pass of the target's sector, and with the measured
  indices of the target time (not a forecast; an upper limit);
- gradient-boosted trees on the features of the main steps.

All are scored on the same out-of-fold rows, storms weighted equally. The question asked most
often of the result is whether the polar block still helps when the baseline is stronger or of
another kind; ``added_value`` answers it pair by pair.

Everything here is secondary. On the storms that the pilot has not seen it may run only after the
registered analysis (``experiment.extended`` enforces that).
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.ladder import GROUP, PERSISTENCE, TARGET, step
from polar_precursor.experiment.pipeline import with_needed_terms
from polar_precursor.metrics.community import assessment_table, ratio_scores
from polar_precursor.metrics.scores import of_storms, per_storm_losses, score_summary
from polar_precursor.models.boosting import BoostingSettings
from polar_precursor.statistics.bootstrap import cluster_bootstrap, forecasts
from polar_precursor.statistics.model_set import model_confidence_set
from polar_precursor.statistics.nested import clark_west, diebold_mariano
from polar_precursor.statistics.secondary import holm_adjust
from polar_precursor.validation.flexible import boosted_cross_validate
from polar_precursor.validation.moments import fast_cross_validate
from space_environment.physics.storm_phase import PHASES, threshold_phase

STEPS: tuple[str, ...] = (
    "B0", "B1", "B2", "B2p", "D", "Db", "B3", "B3m", "B3n", "B3c", "B3a", "B3h", "B3e", "B3g",
    "B3x", "B3k", "M", "Mm", "Mn", "Mc", "Ma", "Mh", "Me", "Mg", "Mx",
)  # fmt: skip
#: (without polar passes, with them): the two differ by the polar block and nothing else.
ADDED: tuple[tuple[str, str], ...] = (
    ("B3", "M"),
    ("B3m", "Mm"),
    ("B3n", "Mn"),
    ("B3c", "Mc"),
    ("B3a", "Ma"),
    ("B3h", "Mh"),
    ("B3e", "Me"),
    ("B3g", "Mg"),
    ("B3x", "Mx"),
    ("B2", "B2p"),
    ("B3 trees", "M trees"),
    ("B3m trees", "Mm trees"),
)
BOOSTED: tuple[str, ...] = ("B3", "M", "B3m", "Mm")
PUBLISHED: dict[str, str] = {
    "msis": "NRLMSIS 2.1",
    "jb08": "JB2008",
    "dtm20": "DTM2020",
    "liu10": "Liu et al. 2010",
}


@dataclass(frozen=True, slots=True)
class Benchmark:
    predictions: pd.DataFrame  # row-aligned with the design
    kinds: dict[str, str]  # model -> "ladder", "published", "trees", "measured indices"
    tables: dict[str, pd.DataFrame] = field(default_factory=dict)
    notes: tuple[str, ...] = ()


def published_forecasts(design: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str]]:
    """The published models as predictions of the target, in the forms of the module text."""
    columns: dict[str, np.ndarray] = {}
    kinds: dict[str, str] = {}
    last_seen = design[PERSISTENCE].to_numpy(dtype=np.float64)
    for short, label in PUBLISHED.items():
        if f"emp_known_{short}" not in design.columns:
            continue
        known, last, measured = (
            design[f"emp_{form}_{short}"].to_numpy(dtype=np.float64)
            for form in ("known", "last", "oracle")
        )
        if not np.isfinite(known).any():
            continue
        columns[label] = known
        columns[f"{label}, recalibrated"] = known + last_seen - last
        columns[f"{label}, measured indices"] = measured
        kinds[label] = kinds[f"{label}, recalibrated"] = "published"
        kinds[f"{label}, measured indices"] = "measured indices"
    return pd.DataFrame(columns, index=design.index), kinds


def _losses(design: pd.DataFrame, predictions: pd.DataFrame, by_satellite: bool) -> pd.DataFrame:
    return per_storm_losses(design, predictions, by_satellite=by_satellite)


def added_value(
    design: pd.DataFrame,
    predictions: pd.DataFrame,
    config: ExperimentConfig,
    pairs: Sequence[tuple[str, str]] = ADDED,
) -> pd.DataFrame:
    """What the polar block adds to each baseline: interval, and two storm-level t-tests."""
    by_satellite = config.cv.satellite_models == "separate"
    losses = _losses(design, predictions, by_satellite)
    rows = []
    for reference, candidate in pairs:
        if reference not in losses.columns or candidate not in losses.columns:
            continue
        boot = cluster_bootstrap(
            losses,
            reference=reference,
            candidate=candidate,
            n_resamples=config.test.bootstrap_resamples,
            seed=config.test.bootstrap_seed,
            confidence_level=config.test.confidence_level,
            weight=config.test.storm_weight,
        )
        p_values = {
            label: test(
                design,
                predictions,
                reference=reference,
                candidate=candidate,
                by_satellite=by_satellite,
            )["p_one_sided"]
            for label, test in (
                ("p_diebold_mariano", diebold_mariano),
                ("p_clark_west", clark_west),
            )
        }
        rows.append(
            {
                "baseline": reference,
                "with_polar": candidate,
                "rows": boot.rows,
                "n_storms": boot.n_storms,
                "rmse_baseline": float(np.sqrt(losses[reference].mean())),
                "relative_rmse_reduction": boot.relative_rmse_reduction,
                "ci_low": boot.ci_low,
                "ci_high": boot.ci_high,
                "p_raw": boot.p_one_sided,
                **p_values,
            }
        )
    out = pd.DataFrame(rows)
    if not out.empty:
        out.insert(9, "p_holm", holm_adjust(out["p_raw"].to_numpy()))
    return out


def what_remains(
    design: pd.DataFrame,
    predictions: pd.DataFrame,
    config: ExperimentConfig,
    first: tuple[str, str] = ("B3c", "Mc"),
    then: tuple[str, str] = ("B3g", "Mg"),
    *,
    only: Collection[int] | None = None,
) -> pd.DataFrame:
    """The share of one gain that is left over a stronger baseline (research question 5).

    ``B3g`` knows, beyond ``B3c``, what magnetometers on the ground and a heating model say about
    the energy that reaches the polar cap. If they said what a polar pass says, most of the gain
    would go. The interval resamples storms, both gains on the same ones; it is empty when the first
    gain itself is not above zero in 97.5 percent of the resamples. ``only`` counts these clusters.
    """
    if not {*first, *then} <= set(predictions.columns):
        return pd.DataFrame()
    losses = of_storms(_losses(design, predictions, config.cv.satellite_models == "separate"), only)
    n, test = len(losses), config.test
    if n < 2:
        return pd.DataFrame()
    draws = np.random.default_rng(test.bootstrap_seed).integers(
        0, n, size=(test.bootstrap_resamples, n)
    )

    def gain(pair: tuple[str, str], rows: np.ndarray) -> np.ndarray:
        reference, candidate = (losses[name].to_numpy(dtype=np.float64)[rows] for name in pair)
        return np.asarray(1.0 - np.sqrt(candidate.mean(axis=-1) / reference.mean(axis=-1)))

    whole = np.arange(n)
    one, two = float(gain(first, whole)), float(gain(then, whole))
    ones, twos = gain(first, draws), gain(then, draws)
    positive = ones > 0.0
    low = high = float("nan")
    if positive.mean() >= 0.975:
        low, high = np.quantile(twos[positive] / ones[positive], [0.025, 0.975])
    return pd.DataFrame(
        [
            {
                "rows": forecasts(losses),
                "n_storms": n,
                f"gain_over_{first[0]}": one,
                f"gain_over_{then[0]}": two,
                "share_left": two / one if one > 0.0 else float("nan"),
                "ci_low": float(low),
                "ci_high": float(high),
            }
        ]
    )


def energy_share(design: pd.DataFrame, config: ExperimentConfig) -> pd.DataFrame:
    """``what_remains`` for a design whose further baselines are not wanted."""
    names = ["B3c", "Mc", "B3g", "Mg"]
    rows = with_needed_terms(design, names)
    result = fast_cross_validate(rows, [step(name) for name in names], config)
    return what_remains(rows, result.predictions, config)


def score_table(
    design: pd.DataFrame,
    predictions: pd.DataFrame,
    kinds: dict[str, str],
    config: ExperimentConfig,
) -> pd.DataFrame:
    """One line per model against B3 and M, each on the rows where the model has a value."""
    by_satellite = config.cv.satellite_models == "separate"
    y = design[TARGET].to_numpy(dtype=np.float64)
    reference, candidate = config.test.reference_model, config.test.candidate_model
    rows = []
    for name in predictions.columns:
        values = predictions[name].to_numpy(dtype=np.float64)
        ok = np.isfinite(values)
        if ok.mean() < 0.05:
            continue
        subset = design[ok].reset_index(drop=True)
        trio = predictions.loc[ok, list(dict.fromkeys([reference, candidate, name]))]
        losses = _losses(subset, trio.reset_index(drop=True), by_satellite)
        row: dict[str, object] = {
            "model": name,
            "kind": kinds.get(name, "ladder"),
            "share_of_rows": float(ok.mean()),
            "n_storms": len(losses),
            "rmse": float(np.sqrt(losses[name].mean())),
        }
        for label, other, mine in (
            (f"gain_over_{reference}", reference, name),
            (f"{candidate}_gain_over_it", name, candidate),
        ):
            if other == mine or len(losses) < 2:
                row[label] = 0.0
                continue
            boot = cluster_bootstrap(
                losses,
                reference=other,
                candidate=mine,
                n_resamples=config.test.bootstrap_resamples,
                seed=config.test.bootstrap_seed,
                confidence_level=config.test.confidence_level,
            )
            row[label] = boot.relative_rmse_reduction
            row[f"{label}_low"], row[f"{label}_high"] = boot.ci_low, boot.ci_high
        row["correlation"] = score_summary(y[ok], values[ok])["correlation"]
        row |= {k: v for k, v in ratio_scores(y[ok] - values[ok]).items() if k != "n"}
        rows.append(row)
    return pd.DataFrame(rows).sort_values("rmse", ignore_index=True)


def confidence_set(
    design: pd.DataFrame,
    predictions: pd.DataFrame,
    kinds: dict[str, str],
    config: ExperimentConfig,
    *,
    min_share: float = 0.9,
) -> pd.DataFrame:
    """MCS of everything that is a forecast and covers most rows, on their common rows."""
    names = [
        n
        for n in predictions.columns
        if kinds.get(n) != "measured indices"
        and n not in ("B0", "B3k")
        and np.isfinite(predictions[n]).mean() >= min_share
    ]
    ok = np.isfinite(predictions[names].to_numpy(dtype=np.float64)).all(axis=1)
    subset = design[ok].reset_index(drop=True)
    losses = _losses(
        subset,
        predictions.loc[ok, names].reset_index(drop=True),
        config.cv.satellite_models == "separate",
    )
    table = model_confidence_set(
        losses,
        names,
        n_resamples=min(config.test.bootstrap_resamples, 2_000),
        seed=config.test.bootstrap_seed,
    )
    return table.iloc[::-1].reset_index(drop=True)


def storm_phases(design: pd.DataFrame, storms: pd.DataFrame) -> np.ndarray:
    """Phase of Wang et al. (2026) at the target time, from the cluster's ap >= 80 window."""
    window = storms.groupby("cluster")[["ap80_first_utc", "ap80_last_utc"]].first()
    mine = window.reindex(design[GROUP].to_numpy())
    times = pd.DatetimeIndex(design["target_mid_utc"])
    return threshold_phase(times, mine["ap80_first_utc"].to_list(), mine["ap80_last_utc"].to_list())


def prestorm_offset(passes: pd.DataFrame, storms: pd.DataFrame, column: str) -> pd.Series:
    """Mean ``ln(observed / model)`` of the low-latitude passes before each cluster's first
    disturbance, per satellite and cluster: the debiasing of the assessments."""
    first = storms.groupby("cluster")["disturbance_utc"].min()
    low = passes[(passes["band"] == "low") & passes["complete"].to_numpy(dtype=bool)]
    before = low[
        pd.DatetimeIndex(low["end_utc"]) <= pd.DatetimeIndex(first.reindex(low["group"]).to_list())
    ]
    error = before["target_mean"] - before[column]
    return error.groupby([before["satellite"].astype(str), before["group"]]).mean()


def phase_table(
    design: pd.DataFrame,
    predictions: pd.DataFrame,
    passes: pd.DataFrame,
    storms: pd.DataFrame,
    models: Sequence[str],
) -> pd.DataFrame:
    """``mu(o/m)``, sigma and R by storm phase, published models debiased as the assessments do."""
    keys = pd.MultiIndex.from_arrays([design["satellite"].astype(str), design[GROUP]])
    short_of = {label: short for short, label in PUBLISHED.items()}
    forecasts: dict[str, np.ndarray] = {}
    for name in models:
        if name not in predictions.columns:
            continue
        values = predictions[name].to_numpy(dtype=np.float64)
        base = name.split(",")[0]
        if base in short_of and "recalibrated" not in name:
            column = f"emp_{short_of[base]}"
            if column in passes.columns:
                values = values + prestorm_offset(passes, storms, column).reindex(keys).to_numpy()
        forecasts[name] = values
    return assessment_table(
        design[TARGET].to_numpy(dtype=np.float64),
        forecasts,
        storm_phases(design, storms),
        order=PHASES,
    )


def nowcast_table(passes: pd.DataFrame, storms: pd.DataFrame) -> pd.DataFrame:
    """The published models with measured indices on *every* pass, by band and phase.

    This is the comparison that the assessments make; numbers far from theirs would mean that a
    model is driven wrongly here.
    """
    window = storms.groupby("cluster")[["ap80_first_utc", "ap80_last_utc"]].first()
    good = passes[passes["complete"].to_numpy(dtype=bool)]
    # Storms of one cluster overlap by the hours read before and after each window.
    good = good.drop_duplicates(["satellite", "group", "start_utc"]).reset_index(drop=True)
    mine = window.reindex(good["group"].to_numpy())
    phase = threshold_phase(
        pd.DatetimeIndex(good["mid_utc"]),
        mine["ap80_first_utc"].to_list(),
        mine["ap80_last_utc"].to_list(),
    )
    first = storms.groupby("cluster")["disturbance_utc"].min()
    before = np.asarray(
        pd.DatetimeIndex(good["end_utc"])
        <= pd.DatetimeIndex(first.reindex(good["group"]).to_list())
    )
    rows = []
    for short, label in PUBLISHED.items():
        column = f"emp_{short}"
        if column not in good.columns or not good[column].notna().any():
            continue
        error = (good["target_mean"] - good[column]).to_numpy(dtype=np.float64)
        keys = [good["satellite"].astype(str), good["group"], good["band"]]
        offset = pd.Series(np.where(before, error, np.nan)).groupby(keys).transform("mean")
        for band in ("low", "mid", "polar"):
            for name in (*PHASES, "all"):
                member = (good["band"] == band).to_numpy() & (
                    (phase == name) if name != "all" else (phase != "")
                )
                if np.isfinite(error[member]).sum() < 10:
                    continue
                rows.append(
                    {
                        "model": label,
                        "band": band,
                        "phase": name,
                        **ratio_scores((error - offset.to_numpy())[member]),
                    }
                )
    return pd.DataFrame(rows)


def run_benchmark(
    design: pd.DataFrame,
    passes: pd.DataFrame,
    storms: pd.DataFrame,
    config: ExperimentConfig,
    *,
    boosting: BoostingSettings | None = None,
    steps: Sequence[str] = STEPS,
) -> Benchmark:
    """All forecasts and all tables on the rows of a pool. ``boosting=None`` leaves trees out."""
    design = with_needed_terms(design, steps)
    notes: list[str] = []
    usable = []
    for name in steps:
        absent = step(name).missing(design) if step(name).fitted else []
        if absent:
            notes.append(f"{name} left out: no data for {', '.join(absent)}.")
        else:
            usable.append(step(name))
    predictions = fast_cross_validate(design, usable, config).predictions
    kinds = {name: "ladder" for name in predictions.columns}
    published, published_kinds = published_forecasts(design)
    kinds |= published_kinds
    parts = [predictions, published]
    tables: dict[str, pd.DataFrame] = {}
    if boosting is not None:
        specs = [step(name) for name in BOOSTED if not step(name).missing(design)]
        boosted, trees = boosted_cross_validate(design, specs, config, settings=boosting)
        boosted.columns = pd.Index([f"{name} trees" for name in boosted.columns])
        kinds |= {name: "trees" for name in boosted.columns}
        parts.append(boosted)
        tables["trees"] = trees
    else:
        notes.append("Gradient-boosted trees not run (scikit-learn missing or switched off).")
    everything = pd.concat(parts, axis=1)
    if "B3k" in kinds:
        kinds["B3k"] = "measured indices"
    tables["models"] = score_table(design, everything, kinds, config)
    tables["added"] = added_value(design, everything, config)
    tables["remaining"] = what_remains(design, everything, config)
    tables["model_set"] = confidence_set(design, everything, kinds, config)
    if storms["ap80_first_utc"].notna().any():
        shown = ["B1", "B3", "M", *published.columns]
        tables["phases"] = phase_table(design, everything, passes, storms, shown)
        tables["nowcast"] = nowcast_table(passes, storms)
    else:
        notes.append("No storm reaches ap 80: no table by published storm phase.")
    return Benchmark(everything, kinds, tables, tuple(notes))


__all__ = [
    "ADDED",
    "BOOSTED",
    "PUBLISHED",
    "STEPS",
    "Benchmark",
    "added_value",
    "confidence_set",
    "nowcast_table",
    "phase_table",
    "prestorm_offset",
    "energy_share",
    "published_forecasts",
    "what_remains",
    "run_benchmark",
    "score_table",
    "storm_phases",
]
