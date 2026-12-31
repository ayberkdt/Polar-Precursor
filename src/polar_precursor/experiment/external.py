"""Models learned from the storms of the main analysis, on the next solar cycle (``plans/22``).

Cross-validation asks whether a storm that was held out is forecast well. All its storms come from
the same satellites and years, and the rules were shaped while some of them were in view. The test
here is harder. Every model is fitted once, on the storms of the finished main run, and then meets
storms that came years later, measured by a satellite that was not in orbit yet: GRACE-FO from
2021 on. Nothing of the new storms enters a fit, not their means and not the choice of a penalty.

The main run has a model per satellite, so the models of one satellite are tried at a time. Those
of GRACE-A answer the questions, because GRACE-FO flies the same orbit with the same kind of
accelerometer; those of CHAMP, which flew lower, show how much that matters.

**Level-free models.** What does not carry over is the level. The scale of another satellite is a
few percent off; altitude and solar flux, which hardly change within a storm, carry what was
peculiar to the storms learned from. Every forecast is then off by a constant, a model with more
density inputs repairs more of it, and the polar passes seem to help. On the storms of the pilot
the models of 2003-2005 lose to persistence in 2001-2002 while the polar passes "gain" 27 percent.
So the models that answer here see every density relative to the last pass, and neither altitude
nor flux (``level_free``): a constant cancels out. In cross-validation they are as good as those of
the main run. The models of the main run as they are stand beside them and decide nothing.

Four numbers are asked for, with the rules of the main analysis: the gain from polar passes (M over
B3), the part of it that is specific to the polar cap (Mc over B3c), the lead of the polar cap, and
whether the latitude that says most lies closer to the pole the further ahead the forecast. They are
read only if the fixed baseline B3 forecasts the new storms better than the last pass does by
itself (B1); ``range`` lists the features that left the range of the old storms. The fifth research
question needs a heating model whose archive ends in 2019 and the fourth a second satellite;
neither can be asked.

Beside this the new storms go through the registered analysis by themselves, with models of their
own (``main_run.analyse``). If the two disagree, that says which one failed: the effect, or the
models.
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.ladder import (
    GROUP,
    INTENSITY,
    PERSISTENCE,
    TARGET,
    ladder,
    measured_columns,
    step,
)
from polar_precursor.experiment.inputs import link_passes
from polar_precursor.experiment.latitudes import CAP, MIDDLE, has_belts, scan
from polar_precursor.experiment.mechanism import (
    EARLY,
    LATE,
    Storms,
    reversed_design,
    span,
    two_ways,
)
from polar_precursor.experiment.pipeline import with_needed_terms
from polar_precursor.experiment.questions import (
    APART,
    SMALL_SHARE,
    Found,
    one_row,
    read_table,
    sign_answer,
    size_answer,
)
from polar_precursor.experiment.report import markdown_table
from polar_precursor.metrics.scores import per_storm_losses
from polar_precursor.statistics.bootstrap import cluster_bootstrap
from polar_precursor.validation.crossval import forecast_elsewhere
from polar_precursor.validation.moments import fast_cross_validate, fast_forecast_elsewhere

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover - exercised only on Python 3.10
    import tomli as tomllib

Tables = dict[str, pd.DataFrame]
PAIRS: tuple[tuple[str, str], ...] = (("B1", "B3"), ("B3", "M"), ("B3c", "Mc"))
MODELS: tuple[str, ...] = ("B1", "B3", "M", "B3c", "Mc")
SHIFT = f"{LATE[0]} minus {EARLY[0]}"
FAILED = "cannot be read: the fixed baseline fails on the new storms"
#: Nearly constant within a storm; a model may learn from them which storm it is looking at.
SLOW_INPUTS = ("geo_altitude_km", "drv_f107_prev_day_sfu", "drv_f107a_centred_sfu")
#: The models of the main run as they are: what is added to the name of the level-free ones, in
#: tables and as a folder.
AS_IS_NAME, AS_IS_FOLDER = ", as in the main run", "_as_in_main_run"
View = Callable[[pd.DataFrame], pd.DataFrame]
QUESTIONS: tuple[tuple[str, str], ...] = (
    ("1 Value: how much better are forecasts with polar passes?", "M over B3"),
    ("2 Specificity: how much of it is specific to the polar cap?", "Mc over B3c"),
    (
        "3 Lead: does the polar cap run ahead, or do all latitudes share a state?",
        f"Mc over B3c, ({span(LATE)} min minus {span(EARLY)} min), {APART}",
    ),
    (
        "Latitude: does the best latitude move towards the pole with lead time?",
        f"{CAP} minus {MIDDLE} degrees, {span(LATE)} min minus {span(EARLY)} min",
    ),
)


@dataclass(frozen=True, slots=True)
class Outside:
    """The settings of the test: those of the main analysis on other storms."""

    config: ExperimentConfig
    learn_from: tuple[str, ...]


def load_outside(path: str | Path, main: ExperimentConfig) -> Outside:
    """Read ``configs/dis_sinama.toml``; whatever it does not name is taken from ``main``."""
    file_path = Path(path)
    with file_path.open("rb") as handle:
        data = tomllib.load(handle)
    storms: dict[str, Any] = {
        key: tuple(value) if isinstance(value, list) else value
        for key, value in data.pop("storms", {}).items()
    }
    learn_from = tuple(data.pop("learn_from", ()))
    unknown = set(data) - {"name", "description", "required_tag"}
    if unknown:
        raise ValueError(f"{file_path.name}: unknown keys {sorted(unknown)}.")
    if not learn_from or set(learn_from) - set(main.storms.satellites):
        raise ValueError(f"{file_path.name}: learn_from must name satellites of the main run.")
    # The years that the main analysis leaves out are those of its own satellites.
    pool = replace(main.pool, excluded_years={})
    config = replace(main, storms=replace(main.storms, **storms), pool=pool, **data)
    return Outside(config, learn_from)


def storms_of(
    design: pd.DataFrame,
    passes: pd.DataFrame,
    storms: pd.DataFrame,
    config: ExperimentConfig,
    *,
    satellite: str | None = None,
) -> Storms:
    """The rows of a pool, of one satellite if asked, with the reversed experiment beside them."""
    rows = design
    if satellite is not None:
        rows = design[design["satellite"].astype(str) == satellite]
        if rows.empty:
            raise ValueError(f"the run holds no storm of {satellite}.")
    rows = rows.reset_index(drop=True)
    mine = link_passes(passes, rows)
    return Storms(rows, reversed_design(rows, mine, storms, config), mine)


def level_free(rows: pd.DataFrame) -> pd.DataFrame:
    """Every density as its distance from the last pass, and neither altitude nor solar flux.

    The error of a forecast stays what it was, in ln of the density. A constant column adds nothing
    to a standardised fit, so every model keeps its families. Few rows lack the last pass over the
    target's side of the orbit; the newest other pass of that band stands in, then the mean of all
    passes that were over when the forecast was issued.
    """
    measured = measured_columns(rows)
    own = [PERSISTENCE, *(c for c in measured if c.startswith("low_lag"))]
    last = rows[own].bfill(axis=1).iloc[:, 0]
    over = [c for c in measured if c not in (TARGET, "mid_after")]
    last = last.fillna(rows[over].mean(axis=1))
    moved = {c: rows[c] - last for c in measured}
    return rows.assign(**moved, **{c: 0.0 for c in SLOW_INPUTS if c in rows.columns})


def level_check(design: pd.DataFrame, turned: pd.DataFrame, config: ExperimentConfig) -> Tables:
    """Questions 1 to 3 on the storms of a run, cross-validated with level-free models.

    A model that sees more passes also repairs a level that is off, and that has nothing to do
    with the polar cap. Here it cannot. ``level`` has the gains, ``level_timing`` the lead.
    """
    pairs = (("B3", "M"), ("B3m", "Mm"), ("B3c", "Mc"))
    models = tuple(dict.fromkeys(m for pair in pairs for m in pair))
    rows = level_free(with_needed_terms(design, models)).reset_index(drop=True)
    found = fast_cross_validate(rows, ladder(models), config)
    by_satellite = config.cv.satellite_models == "separate"
    losses = per_storm_losses(rows, found.predictions, by_satellite=by_satellite)
    draws = config.test.bootstrap_resamples
    gains = pd.DataFrame([_gain(losses, *pair, config, draws) for pair in pairs])
    gains.insert(2, "rmse_baseline", [float(np.sqrt(losses[b].mean())) for b, _ in pairs])
    tables = {"level": gains}
    ways = two_ways(level_free(design), level_free(turned), config, pairs=pairs[2:])
    if ways:
        tables["level_timing"] = ways["timing"]
    return tables


def carried_over(
    learn: Storms,
    new: Storms,
    config: ExperimentConfig,
    *,
    view: View | None = level_free,
    severity: pd.Series | None = None,
    n_resamples: int | None = None,
) -> Tables:
    """Every table of the test with models that only ever saw ``learn``.

    ``view`` is what the models get to see of a design; None: the columns of the main run.
    ``severity`` is the minimum SYM-H per cluster of the new storms, for the table of storms.

    ``gains``      per pair of models, over all lead times, with storm intervals.
    ``errors``     per model: penalty, error, and the mean error, which shows a level that moved
                   between the satellites.
    ``storms``     the errors of every storm.
    ``range``      the features that leave the range of the old storms, the worst first.
    ``timing``, ``direction``, ``direction_lead``  the parts of question 3.
    ``latitudes``, ``latitudes_shift``  the scan over latitudes, when both sides have the belts.
    """
    draws = config.test.bootstrap_resamples if n_resamples is None else n_resamples
    specs = ladder(MODELS)
    seen = view or (lambda rows: rows)
    known, rows = (
        seen(with_needed_terms(part.design, MODELS)).reset_index(drop=True) for part in (learn, new)
    )
    result = forecast_elsewhere(known, rows, specs, config)
    again = fast_forecast_elsewhere(known, rows, specs, config)
    gap = float((result.predictions - again.predictions).abs().max().max())
    if gap > 1e-6:
        raise RuntimeError(f"the two implementations differ by {gap:.1e} in a forecast.")
    by_satellite = config.cv.satellite_models == "separate"
    losses = per_storm_losses(rows, result.predictions, by_satellite=by_satellite)
    tables = {
        "gains": pd.DataFrame([_gain(losses, *pair, config, draws) for pair in PAIRS]),
        "errors": _errors(rows, result.predictions, losses, result.alphas),
        "storms": _storms(rows, losses, severity),
        "range": _beyond(known, rows, config),
    }
    tables |= {
        name: table
        for name, table in two_ways(
            seen(new.design),
            seen(new.turned),
            config,
            pairs=(("B3c", "Mc"),),
            n_resamples=draws,
            learn=replace(learn, design=seen(learn.design), turned=seen(learn.turned)),
        ).items()
        if name != "direction_storms"
    }
    if has_belts(new.passes) and has_belts(learn.passes):
        tables |= scan(
            new.design,
            new.turned,
            new.passes,
            config,
            n_resamples=draws,
            learn=learn,
            view=view,
        )
    return tables


def _gain(
    losses: pd.DataFrame, reference: str, candidate: str, config: ExperimentConfig, draws: int
) -> dict[str, object]:
    found = cluster_bootstrap(
        losses,
        reference=reference,
        candidate=candidate,
        n_resamples=draws,
        seed=config.test.bootstrap_seed,
        confidence_level=config.test.confidence_level,
        weight=config.test.storm_weight,
    )
    return {
        "baseline": reference,
        "candidate": candidate,
        "rows": found.rows,
        "n_storms": found.n_storms,
        "relative_rmse_reduction": found.relative_rmse_reduction,
        "ci_low": found.ci_low,
        "ci_high": found.ci_high,
        "p_one_sided": found.p_one_sided,
        "storms_improved": found.fraction_storms_improved,
    }


def _beyond(known: pd.DataFrame, rows: pd.DataFrame, config: ExperimentConfig) -> pd.DataFrame:
    """How far the features of the new storms leave the range of the storms learned from."""
    columns = step("Mc").columns(known, exclude=config.drivers.exclude)
    old, new = (frame[columns].to_numpy(dtype=np.float64) for frame in (known, rows))
    low, high = np.nanmin(old, axis=0), np.nanmax(old, axis=0)
    spread = np.nanstd(old, axis=0)
    beyond = np.fmax(np.fmax(low - new, new - high), 0.0)
    with np.errstate(invalid="ignore", divide="ignore"):
        far = np.nanmax(beyond, axis=0) / spread
    table = pd.DataFrame(
        {"feature": columns, "share_outside": (beyond > 0.0).mean(axis=0), "farthest_sd": far}
    )
    table = table[table["share_outside"] > 0.0]
    return table.sort_values("share_outside", ascending=False, ignore_index=True)


def _errors(
    rows: pd.DataFrame,
    predictions: pd.DataFrame,
    losses: pd.DataFrame,
    alphas: Mapping[str, tuple[float, ...]],
) -> pd.DataFrame:
    """RMSE and mean error per model; every storm counts the same."""
    truth = rows[TARGET].to_numpy(dtype=np.float64)
    group = rows[GROUP].to_numpy()
    out = []
    for name in predictions.columns:
        error = pd.Series(predictions[name].to_numpy(dtype=np.float64) - truth)
        out.append(
            {
                "model": name,
                "penalty": alphas[name][0],
                "rmse": float(np.sqrt(losses[name].mean())),
                "mean_error": float(error.groupby(group).mean().mean()),
            }
        )
    return pd.DataFrame(out)


def _storms(rows: pd.DataFrame, losses: pd.DataFrame, severity: pd.Series | None) -> pd.DataFrame:
    begin = rows.groupby(GROUP)["t0_utc"].min()
    table = losses.assign(first_t0_utc=begin.reindex(losses.index))
    out = table[["first_t0_utc", INTENSITY, "n_samples"]].copy()
    if severity is not None:
        out["min_symh_nt"] = severity.reindex(out.index)
    for name in MODELS:
        out[f"rmse_{name}"] = np.sqrt(table[name])
    for reference, candidate in PAIRS[1:]:
        gain = 1.0 - out[f"rmse_{candidate}"] / out[f"rmse_{reference}"]
        out[f"gain_{candidate}_over_{reference}"] = gain
    return out.reset_index()


def found_in(tables: Tables) -> list[Found | None]:
    """The four numbers, in the order of ``QUESTIONS``."""
    nothing = pd.DataFrame()
    gains, name = tables.get("gains", nothing), "relative_rmse_reduction"
    return [
        one_row(gains, name, "p_one_sided", baseline="B3", candidate="M"),
        one_row(gains, name, "p_one_sided", baseline="B3c", candidate="Mc"),
        *_orders(tables.get("timing", nothing), tables.get("latitudes_shift", nothing)),
    ]


def found_in_run(run_dir: Path) -> list[Found | None]:
    """The same four numbers of a finished run, from its files."""
    decision, name = read_table(run_dir / "decision.csv"), "relative_rmse_reduction"
    return [
        one_row(decision, name, "p_permutation", hypothesis="H1"),
        one_row(decision, name, "p_permutation", hypothesis="H1b"),
        *_orders(
            read_table(run_dir / "genis/timing.csv"),
            read_table(run_dir / "genis/latitudes_shift.csv"),
        ),
    ]


def _orders(timing: pd.DataFrame, shift: pd.DataFrame) -> list[Found | None]:
    """The lead of the polar cap and the move of the best latitude."""
    lead = {"baseline": "B3c", "with_polar": "Mc", "direction": APART}
    return [
        one_row(timing, "difference", **lead),
        one_row(shift, "difference", direction="pole to equator", lead_bin=SHIFT),
    ]


def verdicts(found: Sequence[Found | None], config: ExperimentConfig) -> list[str]:
    """The rules of the main analysis, applied to the four numbers."""
    value, specific, lead, latitude = found
    effect = config.test.minimum_effect
    return [
        size_answer(value, effect, "better", None),
        size_answer(specific, effect, "specific", "a small share is specific"),
        sign_answer(lead, "the polar cap leads", "it does not lead"),
        sign_answer(latitude, "it moves towards the pole", "it does not"),
    ]


def baseline_holds(tables: Tables) -> bool:
    """Is the fixed baseline better than the last pass by itself? If not, nothing can be read."""
    found = one_row(tables["gains"], "relative_rmse_reduction", baseline="B1", candidate="B3")
    return found is not None and found.low > 0.0


def answers_outside(
    sides: Mapping[str, Sequence[Found | None]],
    config: ExperimentConfig,
    *,
    decides: str,
    holds: bool = True,
) -> pd.DataFrame:
    """One row per question; per side the number and its interval, and the answer of ``decides``.

    ``holds`` is ``baseline_holds`` of the side that decides.
    """
    rows = []
    given = verdicts(sides[decides], config) if holds else [FAILED] * len(QUESTIONS)
    for k, ((question, measure), answer) in enumerate(zip(QUESTIONS, given, strict=True)):
        row: dict[str, object] = {"question": question, "measure": measure}
        for side, numbers in sides.items():
            one = numbers[k]
            row |= {
                f"{side}: value": np.nan if one is None else one.value,
                f"{side}: low": np.nan if one is None else one.low,
                f"{side}: high": np.nan if one is None else one.high,
                f"{side}: storms": 0 if one is None else one.n_storms,
            }
        rows.append({**row, "decided_by": decides, "answer": answer})
    return pd.DataFrame(rows)


def outside_report(questions: pd.DataFrame, sides: Mapping[str, Tables], *, title: str) -> str:
    """The four answers, then the tables behind them, per set of models."""
    names = [c.removesuffix(": value") for c in questions.columns if c.endswith(": value")]
    short = questions[["question", "answer"]].copy()
    for name in names:
        short[name] = [
            _interval(row[f"{name}: value"], row[f"{name}: low"], row[f"{name}: high"])
            for _, row in questions.iterrows()
        ]
    lines = [
        f"# {title}",
        "",
        "Models fitted once on the storms of the main run and tried, unchanged, on the storms of "
        "the next solar cycle (plans/22). Gains in percent; intervals resample storm clusters. "
        f"The answers are those of the {questions['decided_by'].iloc[0]}, which see every density "
        "relative to the last pass and neither altitude nor solar flux. Rules: questions 1 and 2 "
        f"as in the main analysis (at least {QUOTED}), the others by an interval above zero; none "
        "is read if the fixed baseline B3 is not better than the last pass by itself.",
        "",
        markdown_table(short),
        "",
    ]
    for name, tables in sides.items():
        lines += [f"## {name[0].upper()}{name[1:]}", ""]
        for label in REPORTED:
            if label in tables and not tables[label].empty:
                shown = tables[label].head(60)
                if label == "range":
                    shown = shown.head(8)
                if label == "storms":
                    shown = shown.assign(first_t0_utc=shown["first_t0_utc"].dt.strftime("%Y-%m-%d"))
                lines += [f"`{label}.csv`", "", markdown_table(shown, floats="{:.3f}"), ""]
    return "\n".join(lines)


REPORTED = ("gains", "errors", "range", "timing", "latitudes", "latitudes_shift", "storms")
QUOTED = f"3 percent, interval above zero, p < 0.05; a small share from {SMALL_SHARE:.0%} on"


def _interval(value: float, low: float, high: float) -> str:
    if not np.isfinite(value):
        return "not run"
    return f"{100 * value:+.1f} [{100 * low:+.1f}, {100 * high:+.1f}]"


__all__ = [
    "AS_IS_FOLDER",
    "AS_IS_NAME",
    "MODELS",
    "PAIRS",
    "QUESTIONS",
    "SLOW_INPUTS",
    "Outside",
    "answers_outside",
    "baseline_holds",
    "carried_over",
    "found_in",
    "found_in_run",
    "level_check",
    "level_free",
    "load_outside",
    "outside_report",
    "storms_of",
    "verdicts",
]
