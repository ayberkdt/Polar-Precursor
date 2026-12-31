"""Every secondary analysis of one finished run, part by part.

A run of the registered analysis leaves a folder with its pool and its forecasts. This module
takes that folder and nothing else that holds scores, so its scope is that of the run: an
exploratory folder gives exploratory tables, and the storms that the pilot has not seen can only
be reached through the folder of the confirmatory run, which needs the registered tag.

Each part writes its tables to ``<run>/genis/`` and notes in ``durum.json`` that it is done. An
interrupted call goes on where it stopped; one failing part does not take the others with it, and
its error is in the report.
"""

from __future__ import annotations

import json
import time
import traceback
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.drivers import MINUTES_AHEAD
from polar_precursor.design.expansion import AHEAD, knowing_ahead
from polar_precursor.design.ladder import GROUP, INTENSITY
from polar_precursor.experiment.application import (
    COMPARED,
    engineering_table,
    intervals,
    orbit_effect,
    with_published,
)
from polar_precursor.experiment.benchmark import run_benchmark
from polar_precursor.experiment.conditions import (
    HEIGHT,
    altitude_or_sun,
    breakdown,
    cross_satellite,
    height_and_flux,
    innovation_lags,
    latency_curve,
    travel_time,
)
from polar_precursor.experiment.epochs import EPOCHS, arrival_hours, epoch_curves, example_storm
from polar_precursor.experiment.external import level_check
from polar_precursor.experiment.inputs import link_passes
from polar_precursor.experiment.latitudes import has_belts, scan, wider_control
from polar_precursor.experiment.mechanism import mechanism, reversed_design
from polar_precursor.experiment.pipeline import with_needed_terms
from polar_precursor.experiment.questions import (
    answers,
    hypotheses,
    quick_answers,
    what_may_be_said,
)
from polar_precursor.experiment.report import markdown_table
from polar_precursor.experiment.robustness import (
    curve_summary,
    injection_recovery,
    null_tests,
    power_curve,
    specification_curve,
)
from polar_precursor.models.boosting import BoostingSettings, boosting_available
from space_environment.physics.storm_phase import PHASES

Tables = dict[str, pd.DataFrame]
PAIRS: tuple[tuple[str, str], ...] = (("B3", "M"), ("B3m", "Mm"), ("B3c", "Mc"))


@dataclass(frozen=True, slots=True)
class Material:
    """What the parts work on."""

    design: pd.DataFrame
    predictions: pd.DataFrame
    per_storm: pd.DataFrame
    passes: pd.DataFrame
    storms: pd.DataFrame
    config: ExperimentConfig
    #: Clusters that shaped the questions (the pilot saw them).
    pilot: tuple[int, ...] = ()
    trees: bool = True
    null_resamples: int = 999
    refits: int = 99
    simulations: int = 1_000
    crossed: bool = True
    log: Callable[[str], None] = print


@dataclass(frozen=True, slots=True)
class Part:
    title: str
    question: str
    run: Callable[[Material], tuple[Tables, list[str]]]
    #: Tables shown in the report (others are only written as files).
    show: tuple[str, ...] = field(default=())
    #: Goes up when a part writes a table that it did not write before. A run of older code lacks
    #: that table; the part then counts as missing and is run again.
    version: int = 1


def _models(m: Material) -> tuple[Tables, list[str]]:
    trees = BoostingSettings() if m.trees and boosting_available() else None
    result = run_benchmark(m.design, m.passes, m.storms, m.config, boosting=trees)
    tables = dict(result.tables)
    if "phases" in tables:
        wide = tables["phases"].pivot(index="model", columns="phase", values="sigma_percent")
        wide = wide[[name for name in (*PHASES, "all") if name in wide.columns]]
        tables["phases_sigma"] = wide.reset_index()
    note = (
        "Clark-West asks whether the larger model knows anything more at all. In synthetic worlds "
        "without any transfer from the polar cap it says yes too (the polar cap shows how the "
        "thermosphere answers its drivers), so it is listed and decides nothing."
    )
    return tables, [*result.notes, note]


def _unseen(m: Material) -> tuple[Tables, list[str]]:
    left = sorted(set(m.design[GROUP]) - set(m.pilot))
    if not m.pilot:
        return {}, ["The run does not say which clusters the pilot saw; not run."]
    if len(left) < 2:
        return {}, ["The pilot saw every cluster of this run; nothing is left."]
    turned = reversed_design(m.design, m.passes, m.storms, m.config)
    table, _ = quick_answers(m.design, turned, m.config, passes=m.passes, only=left)
    return {"unseen": table}, [
        f"Models and folds are those of the run; only the errors on the {len(left)} clusters that "
        f"the pilot did not see are counted. Questions 3 and 5, and the rule that reads 2, 3 and 5 "
        f"together, were written after the exploration of the other "
        f"{m.design[GROUP].nunique() - len(left)}. Fewer storms: a wider interval alone does not "
        "contradict the table above, another sign would. p is the share of resamples without a "
        "gain; nothing is permuted here."
    ]


def _l1_lead(m: Material) -> tuple[Tables, list[str]]:
    ahead = f"{AHEAD}{MINUTES_AHEAD}"
    if ahead not in m.design.columns or ahead not in m.passes.columns:
        return {}, ["The tables do not say what L1 had measured ahead; prepare the data again."]
    minutes = m.design.drop_duplicates(["satellite", "t0_utc"])[ahead]
    design, passes = knowing_ahead(m.design), knowing_ahead(m.passes)
    turned = reversed_design(design, passes, m.storms, m.config)
    table, _ = quick_answers(design, turned, m.config, passes=passes)
    return {"l1_lead": table}, [
        "OMNI stamps the wind with its arrival at the bow shock. The registered baseline knows "
        "what has arrived by t0; here every model knows what L1 had measured by t0, with no time "
        f"for telemetry: {minutes.median():.0f} min more in the median (10th to 90th percentile "
        f"{minutes.quantile(0.1):.0f} to {minutes.quantile(0.9):.0f}). Models, storms, folds and "
        "rules are the same. A gain that is gone here was wind on its way to the Earth. p is the "
        "share of resamples without a gain; nothing is permuted here."
    ]


def _engineering(m: Material) -> tuple[Tables, list[str]]:
    table = engineering_table(m.design, with_published(m.design, m.predictions), m.config)
    if table["model"].nunique() <= len(COMPARED):
        return {"engineering": table}, ["The design holds no published model."]
    whole = table[table["lead_bin"] == "all"]
    return {"engineering": table, "engineering_all": whole}, [
        "Every line on the same passes. Published models know the indices of t0; 'recalibrated' "
        "adds the error that they made on the last pass of the same satellite, which M uses as "
        "well. Without recalibration they use no density, so a late measurement changes nothing "
        "for them; for the others see the part on late data. Percent; drag as relative error of "
        "the drag acceleration; the peak is the highest pass of a storm."
    ]


def _conditions(m: Material) -> tuple[Tables, list[str]]:
    pairs = [p for p in PAIRS if set(p) <= set(m.predictions.columns)]
    table = breakdown(m.design, m.predictions, m.storms, m.config, pairs=pairs)
    main = table[table["baseline"] == "B3"] if not table.empty else table
    apart = altitude_or_sun(m.design, m.predictions, m.config)
    return {"conditions": table, "conditions_h1": main, "altitude_or_sun": apart}, _together(m)


def _together(m: Material) -> list[str]:
    """How well this pool can tell the height of the orbit from the activity of the sun."""
    where = height_and_flux(m.design)
    if len(where) < 3:
        return []
    alone = [f"{name} alone {part.corr().iloc[0, 1]:.2f}" for name, part in where.groupby(level=0)]
    inside = f" ({', '.join(alone)})" if len(alone) > 1 else ""
    text = (
        f"Height and solar flux go together with r = {where.corr().iloc[0, 1]:.2f} over the storms "
        f"of this run{inside}: `altitude_or_sun.csv` changes one and holds the other."
    )
    height = where[HEIGHT].unstack(level=0).dropna()
    if height.shape[1] == 2 and len(height):
        first, second = height.columns
        apart = (height[second] - height[first]).mean()
        text += (
            f" In the {len(height)} storms that both satellites saw, {second} flew "
            f"{abs(apart):.0f} km {'above' if apart > 0 else 'below'} {first}."
        )
    return [text]


def _latency(m: Material) -> tuple[Tables, list[str]]:
    table = latency_curve(m.design, m.passes, m.config)
    main = table[(table["baseline"] == "B3") & (table["candidate"] == "M")]
    return {"latency": table, "latency_h1": main}, []


def _satellites(m: Material) -> tuple[Tables, list[str]]:
    table = cross_satellite(m.design, m.passes, m.config)
    if table.empty:
        return {}, ["Needs two satellites in the pool with enough common storms; not run."]
    return {"cross_satellite": table}, []


def _travel(m: Material) -> tuple[Tables, list[str]]:
    lags = innovation_lags(m.design, m.config)
    found = travel_time(lags)
    notes = [
        "Not a measured speed. Synthetic years in which nothing travels can peak at the same lag, "
        "because the polar cap answers the drivers sooner and the regression leaves part of that "
        "answer behind (plans/19)."
    ]
    if np.isfinite(found["lag_h"]):
        notes.insert(
            0,
            f"The two surprises agree best {found['lag_h']:.1f} h "
            f"[{found['lag_ci_low']:.1f}, {found['lag_ci_high']:.1f}] after the polar pass, "
            f"r = {found['correlation']:.2f}; at the opposite lag r = "
            f"{found['correlation_at_minus_lag']:.2f}.",
        )
    return {"travel_lags": lags, "travel_time": pd.DataFrame([found])}, notes


def _mechanism(m: Material) -> tuple[Tables, list[str]]:
    tables = mechanism(m.design, m.passes, m.storms, m.config)
    if not tables:
        return {}, ["Too few storms to forecast the polar cap as well; not run."]
    return dict(tables), [
        "A state that all latitudes share helps both ways, most at the shortest lead time. A polar "
        "cap that runs ahead helps the low latitudes only, and only once its lead has passed. The "
        "last row of each pair in `timing.csv` is zero in the first case and positive in the "
        "second."
    ]


def _latitudes(m: Material) -> tuple[Tables, list[str]]:
    if not has_belts(m.passes):
        return {}, ["The table of passes has no belts between the bands; prepare the data again."]
    turned = reversed_design(m.design, m.passes, m.storms, m.config)
    if turned.empty or turned[GROUP].nunique() < m.config.cv.outer_folds:
        return {}, ["Too few storms to forecast the polar cap as well; not run."]
    tables = scan(m.design, turned, m.passes, m.config)
    tables["latitudes_control"] = wider_control(m.design, m.passes, m.config)
    return tables, [
        "Eight added segments per candidate, the same passes, one model per lead time. Order in "
        "time, not travel: a high latitude that answers hidden energy at once and a low one that "
        "answers it hours later look the same (plans/19).",
        "`latitudes_control.csv` is question 2 with a control that knows the belts between the "
        "bands as well. A gain that is gone with 55-63 degrees says that the edge of the cap tells "
        "what the cap tells, and nothing about the latitudes below.",
    ]


def _level(m: Material) -> tuple[Tables, list[str]]:
    turned = reversed_design(m.design, m.passes, m.storms, m.config)
    return level_check(m.design, turned, m.config), [
        "Same storms, folds and rules as above; the models see every density relative to the last "
        "pass, and neither altitude nor solar flux. A gain that is gone here was a level that the "
        "added passes repaired. The outside test (plans/22) decides with these models."
    ]


def _epochs(m: Material) -> tuple[Tables, list[str]]:
    curves, arrivals = [], []
    for epoch, label in EPOCHS.items():
        if epoch not in m.storms.columns or m.storms[epoch].notna().sum() < 5:
            continue
        table = epoch_curves(m.passes, m.storms, epoch=epoch)
        if table.empty:
            continue
        curves.append(table)
        arrivals.append(arrival_hours(table).assign(epoch=label))
    if not curves:
        return {}, ["Fewer than five storms have an epoch."]
    return {
        "epoch_curves": pd.concat(curves, ignore_index=True),
        "epoch_arrival": pd.concat(arrivals, ignore_index=True),
    }, ["The polar cap answering first is expected and is no evidence for a gain in forecasts."]


def _orbit(m: Material) -> tuple[Tables, list[str]]:
    forecasts = with_published(m.design, m.predictions)
    published = [c for c in forecasts.columns if c not in m.predictions.columns]
    models = ("B0", *COMPARED, *published)
    table, shifts = orbit_effect(m.design, forecasts, m.passes, m.config, models=models)
    return {"orbit": table, "orbit_shifts": shifts}, [
        "Only errors on low-latitude passes 1 to 4.5 h ahead count; the whole error is larger."
    ]


def _intervals(m: Material) -> tuple[Tables, list[str]]:
    return {"intervals": intervals(m.design, m.predictions, models=("B1", "B3", "M", "Mc"))}, []


def _choices(m: Material) -> tuple[Tables, list[str]]:
    single = specification_curve(m.design, m.config)
    if single.empty:
        return {}, ["Too few storms for any of these analyses; not run."]
    tables = {"choices": single, "choices_summary": curve_summary(single).assign(set="one change")}
    if m.crossed:
        pairs = (("B3", "M"), ("B3c", "Mc"))
        full = specification_curve(m.design, m.config, crossed=True, pairs=pairs, log=m.log)
        tables["choices_crossed"] = full
        tables["choices_summary"] = pd.concat(
            [tables["choices_summary"], curve_summary(full).assign(set="all combinations")],
            ignore_index=True,
        )
    return tables, []


def _nulls(m: Material) -> tuple[Tables, list[str]]:
    table = null_tests(m.design, m.config, n_resamples=m.null_resamples, n_refits=m.refits)
    return {"nulls": table}, [
        "The registered test is the first of each block; the others ask whether it depends on "
        "how the null world is made. In the second, every storm keeps the polar passes that its "
        "own drivers and history lead one to expect; only the unexpected part changes places."
    ]


def _injection(m: Material) -> tuple[Tables, list[str]]:
    return {"injection": injection_recovery(m.design, m.passes, m.config)}, []


def _power(m: Material) -> tuple[Tables, list[str]]:
    counts = sorted({len(m.per_storm), 60, 103})
    table = power_curve(m.per_storm, m.config, storm_counts=counts, n_simulations=m.simulations)
    return {"power": table}, []


def _example(m: Material) -> tuple[Tables, list[str]]:
    table = example_storm(m.design, m.predictions, m.per_storm)
    cluster = int(table["cluster"].iloc[0])
    return {"example_storm": table}, [
        f"Cluster {cluster} ({m.per_storm.loc[cluster, INTENSITY]}): the severe or extreme storm "
        "whose gain is closest to the median of such storms."
    ]


PARTS: dict[str, Part] = {
    "unseen": Part(
        "The questions on storms that the pilot never saw",
        "Do the answers hold on the storms that had no part in writing the questions?",
        _unseen,
        ("unseen",),
    ),
    "models": Part(
        "Against other models",
        "Does the polar block still help a stronger or a different baseline, and how do the "
        "published models do?",
        _models,
        ("added", "remaining", "models", "model_set", "phases_sigma", "nowcast"),
        version=2,
    ),
    "l1_lead": Part(
        "The wind that L1 had seen coming",
        "L1 measures the solar wind up to an hour before it arrives. Is the gain what a forecaster "
        "at L1 knew already?",
        _l1_lead,
        ("l1_lead",),
    ),
    "engineering": Part(
        "Beside the published models",
        "Density, drag and storm peak on the same passes, by lead time.",
        _engineering,
        ("engineering_all",),
    ),
    "conditions": Part(
        "When and where",
        "Storm phase, local time, hemisphere, season, altitude, solar flux.",
        _conditions,
        ("altitude_or_sun", "conditions_h1"),
        version=3,
    ),
    "latency": Part(
        "How late may the data be",
        "Gain against the delay between measurement and use.",
        _latency,
        ("latency_h1",),
    ),
    "satellites": Part(
        "Polar passes of the other satellite",
        "Thermosphere or instrument?",
        _satellites,
        ("cross_satellite",),
    ),
    "travel": Part(
        "Travel time",
        "How long after a surprise in the polar cap does it appear near the equator?",
        _travel,
        ("travel_time",),
    ),
    "mechanism": Part(
        "Ahead, or together?",
        "Does the polar cap run ahead of the low latitudes, or do all latitudes share a state?",
        _mechanism,
        ("timing", "direction"),
    ),
    "latitudes": Part(
        "Which latitude tells the future?",
        "Eight more measurements from one latitude: from which one, for which lead time?",
        _latitudes,
        ("latitudes", "latitudes_shift", "latitudes_control"),
        version=3,
    ),
    "level": Part(
        "Without the level",
        "Is the gain more than a level that additional passes repair?",
        _level,
        ("level", "level_timing"),
    ),
    "epochs": Part(
        "Mean storm", "Response of the three bands after the epoch.", _epochs, ("epoch_arrival",)
    ),
    "orbit": Part("Along the track", "Metres after 4.5 hours.", _orbit, ("orbit",), version=2),
    "intervals": Part(
        "Forecast intervals",
        "Coverage for a new storm, and the width it takes.",
        _intervals,
        ("intervals",),
    ),
    "choices": Part(
        "Other choices",
        "The comparison under other defensible analyses.",
        _choices,
        ("choices_summary",),
    ),
    "nulls": Part("Null tests", "Five ways to make a world without a gain.", _nulls, ("nulls",)),
    "injection": Part(
        "Signals of known size",
        "What gain does a polar signal of a given size produce?",
        _injection,
        ("injection",),
    ),
    "power": Part("Power", "Chance that the rule says supported.", _power, ("power",)),
    "example": Part("One storm", "Forecasts beside measurements.", _example, ()),
}


def load_material(
    run_dir: Path,
    passes: pd.DataFrame,
    storms: pd.DataFrame,
    config: ExperimentConfig,
    **settings: object,
) -> Material:
    """The pool, forecasts and losses of a finished run, with the passes of its storms."""
    design = pd.read_parquet(run_dir / "design.parquet")
    predictions = pd.read_parquet(run_dir / "predictions.parquet")
    per_storm = pd.read_csv(run_dir / "per_storm.csv", index_col=0)
    if "fold" in design.columns:
        design = design.drop(columns="fold")
    steps = [c for pair in PAIRS for c in pair]
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    return Material(
        with_needed_terms(design, steps),
        predictions,
        per_storm,
        link_passes(passes, design),
        storms,
        config,
        # An exploration lists its own clusters: they are those of the pilot.
        pilot=tuple(manifest.get("pilot_clusters") or manifest.get("clusters") or ()),
        **settings,  # type: ignore[arg-type]
    )


def is_done(name: str, record: Mapping[str, object] | None) -> bool:
    """Has this part been run, by code that writes the tables of today?"""
    return (
        record is not None
        and bool(record.get("done"))
        and record.get("version", 1) == PARTS[name].version
    )


def run_extended(
    run_dir: Path,
    material: Material,
    *,
    parts: Iterable[str] = tuple(PARTS),
    again: bool = False,
    title: str = "",
) -> dict[str, dict[str, object]]:
    """Run the missing parts, write their tables and the report; returns the state per part."""
    out = run_dir / "genis"
    out.mkdir(parents=True, exist_ok=True)
    state_file = out / "durum.json"
    state: dict[str, dict[str, object]] = (
        json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else {}
    )
    wanted = list(parts)
    unknown = [p for p in wanted if p not in PARTS]
    if unknown:
        raise ValueError(f"unknown parts {unknown}; known: {list(PARTS)}.")
    for name in wanted:
        if is_done(name, state.get(name)) and not again:
            material.log(f"{name}: already done")
            continue
        started = time.perf_counter()
        record: dict[str, object] = {"done": False}
        try:
            tables, notes = PARTS[name].run(material)
            for label, table in tables.items():
                table.to_csv(out / f"{label}.csv", index=False)
            record = {"done": True, "tables": list(tables), "notes": notes}
            record["version"] = PARTS[name].version
        except Exception as problem:  # noqa: BLE001 - one part must not take the others with it
            record |= {"error": f"{type(problem).__name__}: {problem}"}
            (out / f"hata_{name}.txt").write_text(traceback.format_exc(), encoding="utf-8")
        record["seconds"] = round(time.perf_counter() - started, 1)
        record["finished_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        state[name] = record
        state_file.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
        verdict = "done" if record["done"] else str(record["error"])
        material.log(f"{name}: {verdict} ({record['seconds']} s)")
    found = answers(run_dir, material.config)
    found.to_csv(out / "sorular.csv", index=False)
    verdicts = hypotheses(run_dir, material.config, found)
    verdicts.to_csv(out / "hipotezler.csv", index=False)
    text = extended_report(out, state, title=title, questions=found, verdicts=verdicts)
    (out / "rapor.md").write_text(text, encoding="utf-8")
    return state


def extended_report(
    out: Path,
    state: dict[str, dict[str, object]],
    *,
    title: str,
    questions: pd.DataFrame | None = None,
    verdicts: pd.DataFrame | None = None,
) -> str:
    """The research questions, every hypothesis with its outcome, then all parts, in Markdown."""
    lines = [f"# {title or 'Secondary analyses'}", ""]
    lines += [
        "Everything here is secondary. Gains are relative reductions of the RMSE of ln density; "
        "0.05 means 5 percent. Intervals resample storm clusters.",
        "",
    ]
    if questions is not None:
        lines += [
            "## The research questions",
            "",
            "Each has one measure and one rule, written down before the confirmatory run "
            "(plans/19). An answer from an exploratory run is a reason to test, not a finding.",
            "",
            markdown_table(questions, floats="{:.3f}"),
            "",
        ]
        said = what_may_be_said(questions)
        lines += [f"**What these answers allow one to write:** {said}", ""] if said else []
    if verdicts is not None:
        lines += [
            "## Every hypothesis, supported or not",
            "",
            "`hipotezler.csv`. The list and its rules stood in the code before the confirmatory "
            "run (plans/15, 17 and 23).",
            "",
            markdown_table(verdicts, floats="{:.3f}"),
            "",
        ]
    for name, part in PARTS.items():
        record = state.get(name)
        lines += [f"## {part.title}", "", part.question, ""]
        if record is None:
            lines += ["*Not run.*", ""]
            continue
        if not record.get("done"):
            lines += [f"*Failed: {record.get('error')} (see hata_{name}.txt).*", ""]
            continue
        notes = record.get("notes")
        lines += [str(note) for note in notes] if isinstance(notes, list) else []
        lines += [""] if notes else []
        for label in part.show:
            path = out / f"{label}.csv"
            tables = record.get("tables")
            if not isinstance(tables, list) or label not in tables or not path.exists():
                continue
            try:
                table = pd.read_csv(path)
            except pd.errors.EmptyDataError:
                continue
            if table.empty:
                continue
            lines += [f"`{label}.csv`", "", markdown_table(table, floats="{:.3f}"), ""]
    return "\n".join(lines)


__all__ = ["PAIRS", "PARTS", "Material", "Part", "extended_report", "load_material", "run_extended"]
