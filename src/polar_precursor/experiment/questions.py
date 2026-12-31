"""The five research questions, each with one measure, one rule and the answer of a run.

``plans/19_arastirma_sorulari.md`` holds the same five in words. One question used to carry them
all ("does polar density add anything?"), and one number could then be read as an answer to any of
them. Here every question has its own number, and the rule that turns the number into an answer was
written down before the confirmatory run.

1. *Value.* How much better are forecasts of low-latitude density with polar passes?
2. *Specificity.* How much of that is left when the baseline has every pass of the low (< 30) and
   middle (40-55 degrees) latitudes in the same six hours, and drivers that may bend? A yes says
   that polar passes hold information that those latitudes lack. It does not say that anything
   travels, nor that the belt at 55-63 degrees, where the aurora goes in a storm, lacks it too
   (``latitudes.py``).
3. *Lead.* Does the polar cap run ahead of the low latitudes, or do all latitudes share a state?
4. *Instrument.* Does the gain survive when another satellite measures the polar cap?
5. *Missed energy.* How much of it is left when the baseline also has what magnetometers on the
   ground (AE, AL, PC) and a heating model say about the energy input? If nearly all of it is left,
   the energy that L1 missed was not what the polar pass told. Energy that no monitor sees is not
   ruled out: L1, PC and AE together leave the field uncertain by a fifth (``plans/21``).
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.ladder import step
from polar_precursor.experiment.benchmark import what_remains
from polar_precursor.experiment.conditions import cross_satellite
from polar_precursor.experiment.decision import ALPHA
from polar_precursor.experiment.mechanism import EARLY, LATE, span, two_ways
from polar_precursor.experiment.pipeline import with_needed_terms
from polar_precursor.metrics.scores import per_storm_losses
from polar_precursor.statistics.bootstrap import cluster_bootstrap
from polar_precursor.validation.moments import fast_cross_validate

#: Question 2, below the smallest effect that counts: from this lower bound on a small share is
#: called specific to the polar cap. In 300 draws of the size of the main analysis, from a world in
#: which nothing travels and L1 errs as much as it does, no interval started above +0.5 percent;
#: from one in which the pole's share is about that of the exploration, all 300 started above 1.
SMALL_SHARE = 0.01
#: Question 5: more than two thirds of the gain is left, so the energy that the monitor missed is
#: not the reason for it. The ground measures know that energy only roughly: in the strongest world
#: in which it is the whole reason they leave 0.55 of the gain. A limit of one half, the first
#: choice, takes one in five of such worlds of the size of the main analysis for the opposite, this
#: one none of 300 (plans/21).
SHARE_LEFT = 2.0 / 3.0
APART = "pole to equator minus equator to pole"


@dataclass(frozen=True, slots=True)
class Found:
    value: float
    low: float
    high: float
    n_storms: int
    p: float = float("nan")


def size_answer(found: Found | None, effect: float, yes: str, small: str | None) -> str:
    """The rule of questions 1 and 2: large enough, above zero, and p below 0.05."""
    if found is None:
        return "not run"
    sure = found.low > 0.0 and found.p < ALPHA
    if found.value >= effect and sure:
        return yes
    if small is not None and found.low > SMALL_SHARE and sure:
        return small
    if found.high < effect:
        return f"less than {effect:.0%}"
    return "not decided"


def sign_answer(found: Found | None, yes: str, no: str, limit: float = 0.0) -> str:
    """The rule of the others: the whole interval on one side of ``limit``."""
    if found is None:
        return "not run"
    return yes if found.low > limit else no if found.high < limit else "not decided"


def read_table(path: Path) -> pd.DataFrame:
    try:
        return pd.read_csv(path)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        return pd.DataFrame()


def one_row(table: pd.DataFrame, value: str, p: str | None = None, **where: str) -> Found | None:
    if table.empty or not {value, *where} <= set(table.columns):
        return None
    keep = np.ones(len(table), dtype=bool)
    for column, wanted in where.items():
        keep &= (table[column] == wanted).to_numpy()
    if keep.sum() != 1:
        return None
    row = table[keep].iloc[0]
    return Found(
        float(row[value]),
        float(row["ci_low"]),
        float(row["ci_high"]),
        int(row["n_storms"]),
        float("nan") if p is None else float(row[p]),
    )


def answers(run_dir: Path, config: ExperimentConfig) -> pd.DataFrame:
    """One row per question, from the tables of a finished run and its secondary analyses."""
    decision = read_table(run_dir / "decision.csv")
    gain, p = "relative_rmse_reduction", "p_permutation"
    return _answered(
        one_row(decision, gain, p, hypothesis="H1"),
        one_row(decision, gain, p, hypothesis="H1b"),
        read_table(run_dir / "genis" / "timing.csv"),
        read_table(run_dir / "genis" / "cross_satellite.csv"),
        read_table(run_dir / "genis" / "remaining.csv"),
        config,
    )


def quick_answers(
    design: pd.DataFrame,
    turned: pd.DataFrame,
    config: ExperimentConfig,
    *,
    passes: pd.DataFrame | None = None,
    only: Collection[int] | None = None,
) -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    """The same table straight from the two designs of ``same_storms``, and the parts of question 3.

    Seconds instead of a whole run: nothing is written and nothing is permuted. The share of
    resamples without a gain stands in for the permutation test, which never decided a world on
    its own. Question 4 needs ``passes`` and two satellites. With ``only`` the models still learn
    from every storm but the one that they forecast; the losses of these clusters alone are counted.
    """
    models = ("B3", "M", "B3c", "Mc", "B3g", "Mg")
    rows = with_needed_terms(design, models).reset_index(drop=True)
    result = fast_cross_validate(rows, [step(name) for name in models], config)
    by_satellite = config.cv.satellite_models == "separate"
    losses = per_storm_losses(rows, result.predictions, by_satellite=by_satellite)
    if only is not None:
        losses = losses[losses.index.isin(list(only))]

    def size(reference: str, candidate: str) -> Found:
        found = cluster_bootstrap(
            losses,
            reference=reference,
            candidate=candidate,
            n_resamples=config.test.bootstrap_resamples,
            seed=config.test.bootstrap_seed,
            weight=config.test.storm_weight,
        )
        value, low, high = found.relative_rmse_reduction, found.ci_low, found.ci_high
        return Found(value, low, high, found.n_storms, found.p_one_sided)

    parts = two_ways(rows, turned, config, pairs=(("B3c", "Mc"),), only=only)
    foreign = pd.DataFrame()
    if passes is not None:
        foreign = cross_satellite(design, passes, config, only=only)
    table = _answered(
        size("B3", "M"),
        size("B3c", "Mc"),
        parts.get("timing", pd.DataFrame()),
        foreign,
        what_remains(rows, result.predictions, config, only=only),
        config,
    )
    return table, parts


def _answered(
    value: Found | None,
    specific: Found | None,
    timing: pd.DataFrame,
    foreign: pd.DataFrame,
    remaining: pd.DataFrame,
    config: ExperimentConfig,
) -> pd.DataFrame:
    gain, effect = "relative_rmse_reduction", config.test.minimum_effect
    leads = one_row(timing, "difference", baseline="B3c", with_polar="Mc", direction=APART)
    other = one_row(foreign, gain, baseline="B3c", candidate="Mo", target_satellite="both")
    left = one_row(remaining, "share_left")
    size = f"at least {effect:.0%}, interval above zero, p < {ALPHA:g}"
    rows = [
        (
            "1 Value: how much better are forecasts with polar passes?",
            "M over B3",
            value,
            size,
            size_answer(value, effect, "better", None),
        ),
        (
            "2 Specificity: how much of it is specific to the polar cap?",
            "Mc over B3c",
            specific,
            f"{size}; a small share if the interval starts above {SMALL_SHARE:.0%}",
            size_answer(specific, effect, "specific", "a small share is specific"),
        ),
        (
            "3 Lead: does the polar cap run ahead, or do all latitudes share a state?",
            f"Mc over B3c, ({span(LATE)} min minus {span(EARLY)} min), {APART}",
            leads,
            "interval above zero",
            sign_answer(leads, "the polar cap leads", "it does not lead"),
        ),
        (
            "4 Instrument: does it survive polar passes of another satellite?",
            "Mo over B3c",
            other,
            "interval above zero",
            sign_answer(other, "it survives", "it does not"),
        ),
        (
            "5 Missed energy: how much is left once ground measures of the energy are known?",
            "(Mg over B3g) as a share of (Mc over B3c)",
            left,
            "interval above two thirds",
            sign_answer(
                left, "most of it is left", "the energy explains a third or more", SHARE_LEFT
            ),
        ),
    ]
    return pd.DataFrame(
        [
            {
                "question": question,
                "measure": measure,
                "value": np.nan if found is None else found.value,
                "ci_low": np.nan if found is None else found.low,
                "ci_high": np.nan if found is None else found.high,
                "n_storms": 0 if found is None else found.n_storms,
                "rule": rule,
                "answer": answer,
            }
            for question, measure, found, rule, answer in rows
        ]
    )


__all__ = [
    "APART",
    "SHARE_LEFT",
    "SMALL_SHARE",
    "Found",
    "answers",
    "one_row",
    "quick_answers",
    "read_table",
    "sign_answer",
    "size_answer",
]
