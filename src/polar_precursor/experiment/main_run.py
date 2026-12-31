"""The confirmatory analysis as one call: pool → models → tests → decision → report.

``analyse`` runs what the pre-registration lists and nothing else, in its order. The primary test
comes first and does not depend on anything after it. The script ``scripts/ana_analiz.py`` reads
the files and calls this module; the same call runs on synthetic storms (``prova``), so the chain
is tried before the data are looked at.
"""

from __future__ import annotations

import subprocess
from collections.abc import Collection, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.ladder import GROUP, INTENSITY, LADDER, LEAD_BIN, Family, ladder
from polar_precursor.design.layers import layer_a_violations
from polar_precursor.design.matrix import INTENSITY_ORDER
from polar_precursor.experiment.decision import Comparison, Decision, compare, decide
from polar_precursor.experiment.pipeline import (
    ExperimentResult,
    run_experiment,
    with_needed_terms,
)
from polar_precursor.experiment.pool import Pool, driver_coverage_table, select_pool
from polar_precursor.experiment.report import markdown_table
from polar_precursor.metrics.scores import per_storm_losses, satellite_losses
from polar_precursor.statistics.permutation import PermutationResult, permutation_test
from polar_precursor.statistics.secondary import (
    comparison_table,
    h2_gain_peaks_mid_lead,
    lead_bin_tests,
    leave_one_out,
    satellite_tests,
    severity_trend,
    single_instants,
)
from polar_precursor.validation.crossval import cross_validate, cross_validate_by_satellite


class NotRegistered(RuntimeError):
    """The code or the configuration is not the one that was registered."""


def confirm_registration(root: Path, config: ExperimentConfig) -> str:
    """The commit of ``root`` if it carries the registered tag and has no local change."""

    def git(*args: str) -> str:
        done = subprocess.run(
            ["git", "-C", str(root), *args], capture_output=True, text=True, check=True
        )
        return done.stdout.strip()

    if not config.required_tag:
        raise NotRegistered("the configuration names no required_tag.")
    if config.required_tag not in git("tag", "--points-at", "HEAD").splitlines():
        raise NotRegistered(
            f"HEAD does not carry the tag {config.required_tag!r}. The confirmatory run stands "
            "on the registered code: tag it first, or try the chain with 'prova'."
        )
    changed = git("status", "--porcelain")
    if changed:
        raise NotRegistered(f"the work tree has changes:\n{changed}")
    return git("rev-parse", "HEAD")


def check_layer_a(design: pd.DataFrame, config: ExperimentConfig) -> None:
    """Refuse to fit a step on a feature that was not known, or not available, at t0."""
    design = with_needed_terms(design, config.ladder)
    for name in config.ladder:
        used = LADDER[name].columns(design, exclude=config.drivers.exclude)
        found = layer_a_violations(used, config.drivers.exclude)
        if found:
            raise NotRegistered(f"{name} uses features outside layer A: {', '.join(found)}.")


def adds_only_the_polar_block(reference: str, candidate: str) -> bool:
    """Whether ``candidate`` is ``reference`` plus the polar block: only then does exchanging
    that block give a null version of the comparison."""
    before, after = set(LADDER[reference].families), set(LADDER[candidate].families)
    return after - before == {Family.POLAR} and before <= after


@dataclass(frozen=True, slots=True)
class MainResult:
    config: ExperimentConfig
    pool: Pool
    run: ExperimentResult
    specificity: dict[tuple[str, str], PermutationResult]
    decision: Decision
    tables: dict[str, pd.DataFrame] = field(default_factory=dict)
    notes: tuple[str, ...] = ()


def analyse(
    design: pd.DataFrame,
    coverage: pd.DataFrame,
    config: ExperimentConfig,
    *,
    severity: pd.Series | None = None,
    pilot_clusters: Collection[int] = (),
) -> MainResult:
    """Everything the pre-registration asks for on the rows of all clusters.

    ``severity`` is the minimum SYM-H per cluster (H3). ``pilot_clusters`` are the clusters that
    the pilot has already looked at; the primary comparison is repeated without them.
    """
    design = with_needed_terms(design, config.ladder)
    check_layer_a(design, config)
    pool = select_pool(design, coverage, config)
    run = run_experiment(pool.design, config, engine="moments")
    specificity = {
        pair: permutation_test(pool.design, run.cv, config, reference=pair[0], candidate=pair[1])
        for pair in config.test.specificity_pairs
        if adds_only_the_polar_block(*pair)
    }
    decision = decide(run.per_storm, config, permutation=run.permutation, specificity=specificity)
    checked = _second_opinion(run, pool.design, config)
    tables, notes = _secondary(
        design,
        coverage,
        config,
        pool,
        run,
        severity=severity,
        pilot_clusters=pilot_clusters,
    )
    return MainResult(config, pool, run, specificity, decision, tables, (checked, *notes))


def _second_opinion(run: ExperimentResult, design: pd.DataFrame, config: ExperimentConfig) -> str:
    """The two models of H1 fitted again by the other cross-validation code, row by row."""
    names = [config.test.reference_model, config.test.candidate_model]
    by_satellite = config.cv.satellite_models == "separate"
    validate = cross_validate_by_satellite if by_satellite else cross_validate
    again = validate(design, ladder(names), config)
    gap = float((again.predictions - run.cv.predictions[names]).abs().max().max())
    same = all(
        np.array_equal(values, run.cv.alphas[key], equal_nan=True)
        for key, values in again.alphas.items()
    )
    if gap < 1e-6 and same:
        return (
            f"{names[0]} and {names[1]} were fitted twice, by two separate implementations: same "
            f"penalties, forecasts equal to {gap:.0e}."
        )
    return (
        f"WARNING: the two implementations of the cross-validation DISAGREE on {names[0]} or "
        f"{names[1]} (largest difference of a forecast {gap:.2e}, penalties "
        f"{'equal' if same else 'different'}). Do not use this run before the cause is known."
    )


def _secondary(
    design: pd.DataFrame,
    coverage: pd.DataFrame,
    config: ExperimentConfig,
    pool: Pool,
    run: ExperimentResult,
    *,
    severity: pd.Series | None,
    pilot_clusters: Collection[int],
) -> tuple[dict[str, pd.DataFrame], list[str]]:
    """Items 3, 13, 14, 17 and the hypotheses H2-H4: labelled secondary, never the headline."""
    test = config.test
    pair: dict[str, Any] = {
        "reference": test.reference_model,
        "candidate": test.candidate_model,
    }
    shared: dict[str, Any] = {
        "n_resamples": test.bootstrap_resamples,
        "seed": test.bootstrap_seed,
        "confidence_level": test.confidence_level,
    }
    separate = config.cv.satellite_models == "separate"
    notes: list[str] = []
    tables = {
        "pairs": comparison_table(run.per_storm, weight=test.storm_weight, **shared),
        "lead": lead_bin_tests(
            pool.design,
            run.cv.predictions,
            weight=test.storm_weight,
            by_satellite=separate,
            **pair,
            **shared,
        ),
        "satellites": satellite_tests(
            satellite_losses(pool.design, run.cv.predictions, list(pair.values())),
            **pair,
            **shared,
        ),
        "drivers": driver_coverage_table(design[design[INTENSITY].isin(_classes(config))]),
    }
    for control, on_top in test.specificity_pairs[:1]:
        tables["lead_control"] = lead_bin_tests(
            pool.design,
            run.cv.predictions,
            weight=test.storm_weight,
            by_satellite=separate,
            reference=control,
            candidate=on_top,
            **shared,
        )
    without = leave_one_out(run.per_storm, weight=test.storm_weight, **pair).sort_values()
    lowest, highest = without.index[0], without.index[-1]
    notes.append(
        f"Leaving out any one storm moves the gain between {100 * without.iloc[0]:+.2f}% (without "
        f"cluster {lowest}, {run.per_storm.loc[lowest, INTENSITY]}) and "
        f"{100 * without.iloc[-1]:+.2f}% (without cluster {highest}, "
        f"{run.per_storm.loc[highest, INTENSITY]})."
    )
    questions = [pair, *({"reference": r, "candidate": c} for r, c in test.specificity_pairs)]
    if test.storm_weight == "equal":
        tables["instants"], text = _heaviest_instants(pool.design, run, questions, separate)
        notes.append(text)
    if severity is not None:
        tables["severity"] = severity_trend(
            run.per_storm, severity, n_permutations=9_999, seed=test.permutation_seed, **pair
        )

    def again(label: str, per_storm: pd.DataFrame) -> list[dict[str, object]]:
        """H1 and H1b on other storms; a secondary row passes no judgement."""
        parts: list[Comparison] = [
            compare(per_storm, config, permutation=None, **question)
            for question in questions
            if set(question.values()) <= set(per_storm.columns)
        ]
        verdict = ("p_permutation", "failed", "outcome")
        rows = [{k: v for k, v in part.row().items() if k not in verdict} for part in parts]
        return [{"subset": label, **row} for row in rows]

    subsets = again("primary pool", run.per_storm)
    if len(pilot_clusters):
        fresh = run.per_storm[~run.per_storm.index.isin(list(pilot_clusters))]
        if len(fresh) >= 2:
            subsets += again("clusters the pilot never saw", fresh)
    if config.pool.excluded_years:
        wider = replace(config, pool=replace(config.pool, excluded_years={}))
        extra = select_pool(design, coverage, wider)
        if len(extra.design) > len(pool.design):
            rerun = run_experiment(extra.design, wider, with_permutation=False, engine="moments")
            subsets += again("with the excluded years", rerun.per_storm)
    gap = _without_drivers(config, pool, questions)
    if gap is not None:
        subsets += again("samples without L1 drivers only", gap)
    else:
        notes.append("Too few clusters have samples without L1 drivers for item 14.")
    tables["subsets"] = pd.DataFrame(subsets)
    return tables, notes


def _heaviest_instants(
    design: pd.DataFrame,
    run: ExperimentResult,
    questions: Sequence[dict[str, str]],
    by_satellite: bool,
    show: int = 5,
) -> tuple[pd.DataFrame, str]:
    """The forecast instants that move each registered gain most, and a sentence on the first."""
    parts, texts = [], []
    for question in questions:
        if not set(question.values()) <= set(run.cv.predictions.columns):
            continue
        found = single_instants(
            design, run.cv.predictions, by_satellite=by_satellite, **question
        ).head(show)
        parts.append(found.assign(**question))
        first = found.iloc[0]
        when = f"{first['t0_utc']:%Y-%m-%d %H:%M} UTC"
        texts.append(
            f"{question['candidate']} over {question['reference']} becomes "
            f"{100 * first['relative_rmse_reduction']:+.2f}% without {when} (cluster "
            f"{first[GROUP]}, {first['satellite']}, {first['rows']} forecasts)"
        )
    text = (
        f"The single forecast instant that moves a gain most: {'; '.join(texts)}. The models stay "
        "as they are (instants.csv)."
    )
    return pd.concat(parts, ignore_index=True), text


def _classes(config: ExperimentConfig) -> tuple[str, ...]:
    return INTENSITY_ORDER[INTENSITY_ORDER.index(config.pool.min_class) :]


def _without_drivers(
    config: ExperimentConfig, pool: Pool, questions: Sequence[dict[str, str]]
) -> pd.DataFrame | None:
    """Item 14: train on all rows, score only those that the driver rule removed."""
    if pool.without_drivers[GROUP].nunique() < 5:
        return None
    marked = pd.concat(
        [pool.design.assign(_gap=False), pool.without_drivers.assign(_gap=True)],
        ignore_index=True,
    ).sort_values(["satellite", "t0_utc", "lead_time_min"], ignore_index=True)
    gap = marked.pop("_gap").to_numpy(dtype=bool)
    models = tuple(dict.fromkeys(name for pair in questions for name in pair.values()))
    small = replace(config, ladder=models)
    run = run_experiment(
        marked, small, with_permutation=False, bootstrap_resamples=200, engine="moments"
    )
    return per_storm_losses(
        marked[gap].reset_index(drop=True),
        run.cv.predictions[gap].reset_index(drop=True),
        list(models),
        by_satellite=config.cv.satellite_models == "separate",
    )


def main_report(result: MainResult, *, title: str) -> str:
    """The run as Markdown: decision first, then the pool, then the secondary tables."""
    config, run, tables = result.config, result.run, result.tables
    pooled = run.scores[run.scores[LEAD_BIN] == "all"].drop(columns=[LEAD_BIN, INTENSITY])
    alone = "separate" if config.cv.satellite_models == "separate" else "one"
    lines = [
        f"# {title}",
        "",
        f"Configuration `{config.name}` (digest `{config.digest()[:12]}`), {len(run.per_storm)} "
        f"storm clusters, {len(result.pool.design)} samples, {alone} model per satellite.",
        "",
        "## Decision (pre-registration, section C)",
        "",
        result.decision.reading(),
        "",
        markdown_table(result.decision.table()),
        "",
        run.primary_line(),
        "",
        *(f"{b} vs {a}: {p.line()}" for (a, b), p in result.specificity.items()),
        "",
        "## Pool, rule by rule",
        "",
        markdown_table(result.pool.funnel),
        "",
        "Rows and clusters at other driver-coverage thresholds:",
        "",
        markdown_table(tables["drivers"], floats="{:.2f}"),
        "",
        "## Same comparison on other sets of storms (secondary)",
        "",
        markdown_table(tables["subsets"]),
        "",
        "## Each satellite alone (secondary)",
        "",
        markdown_table(tables["satellites"].drop(columns=["label"], errors="ignore")),
        "",
        "## Lead time (secondary, Holm)",
        "",
        markdown_table(tables["lead"]),
        "",
        "H2 (gain highest in the 105-195 min bins): "
        f"{'yes' if h2_gain_peaks_mid_lead(tables['lead']) else 'no'} (descriptive).",
        "",
        *(
            ["The same over the control of H1b:", "", markdown_table(tables["lead_control"]), ""]
            if "lead_control" in tables
            else []
        ),
        "## Ladder and controls (secondary)",
        "",
        markdown_table(tables["pairs"]),
        "",
        markdown_table(pooled),
        "",
    ]
    if "severity" in tables:
        lines += [
            "## Gain against storm strength (H3, two-sided, secondary)",
            "",
            "The relative gain answers H3. The difference of squared errors grows with the errors "
            "of a strong storm whatever the model, and is listed beside it.",
            "",
            markdown_table(tables["severity"]),
            "",
        ]
    lines += [*result.notes, ""] if result.notes else []
    return "\n".join(lines)


def headline_numbers(result: MainResult) -> dict[str, float | int | str]:
    """The numbers a text may quote, with the names they are quoted under."""
    decision = result.decision
    lead = result.tables["lead"].set_index(LEAD_BIN)
    out: dict[str, float | int | str] = {
        "clusters": decision.h1.n_storms,
        "samples": len(result.pool.design),
        "h1b_supported": str(decision.h1b_supported),
    }
    several = len(decision.h1b) > 1
    named = {"h1": decision.h1} | {
        f"h1b_{c.candidate}_over_{c.reference}" if several else "h1b": c for c in decision.h1b
    }
    for name, found in named.items():
        p = found.p_value
        out[f"{name}_outcome"] = found.outcome
        out[f"{name}_rmse_reduction_percent"] = round(100 * found.reduction, 2)
        out[f"{name}_ci_low_percent"] = round(100 * found.ci_low, 2)
        out[f"{name}_ci_high_percent"] = round(100 * found.ci_high, 2)
        out[f"{name}_p_permutation"] = float("nan") if p is None else round(p, 4)
    for level, row in lead.iterrows():
        out[f"lead_{level}_percent"] = round(100 * float(row["relative_rmse_reduction"]), 2)
        out[f"lead_{level}_p_holm"] = round(float(row["p_holm"]), 4)
    return out


def cluster_severity(storms: pd.DataFrame) -> pd.Series:
    """Minimum SYM-H of each cluster (nT, negative)."""
    return storms.groupby("cluster")["min_symh_nt"].min().rename("min_symh_nt")


def clusters_of(storms: pd.DataFrame, disturbances: Collection[pd.Timestamp]) -> list[int]:
    """Clusters that hold any of the given disturbance times (cluster numbers of another
    catalogue build do not carry over; the times do)."""
    wanted = pd.DatetimeIndex(pd.to_datetime(list(disturbances), utc=True))
    member = pd.DatetimeIndex(pd.to_datetime(storms["disturbance_utc"], utc=True)).isin(wanted)
    return sorted(int(c) for c in np.unique(storms.loc[member, "cluster"].to_numpy()))


__all__ = [
    "MainResult",
    "NotRegistered",
    "adds_only_the_polar_block",
    "analyse",
    "check_layer_a",
    "cluster_severity",
    "clusters_of",
    "confirm_registration",
    "headline_numbers",
    "main_report",
]
