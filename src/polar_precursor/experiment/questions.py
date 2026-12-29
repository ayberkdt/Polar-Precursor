"""The five research questions, each with one measure, one rule and the answer of a run.

``plans/19_arastirma_sorulari.md`` holds the same five in words. One question used to carry them
all ("does polar density add anything?"), and one number could then be read as an answer to any of
them. Here every question has its own number, and the rule that turns the number into an answer was
written down before the confirmatory run.

1. *Value.* How much better are forecasts of low-latitude density with polar passes?
2. *Specificity.* How much of that is left when the baseline has the mid-latitude part of the same
   passes and drivers that may bend?
3. *Lead.* Does the polar cap run ahead of the low latitudes, or do all latitudes share a state?
4. *Instrument.* Does the gain survive when another satellite measures the polar cap?
5. *Missed energy.* How much of it is left when the baseline also has what magnetometers on the
   ground (AE, AL, PC) and a heating model say about the energy input? Where the monitor at L1
   misjudges the solar wind and nothing travels at all, a polar cap that answers sooner makes the
   questions above come out positive; but then most of the gain goes here (``plans/19``).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.experiment.decision import ALPHA
from polar_precursor.experiment.mechanism import EARLY, LATE, span

#: Question 2, below the smallest effect that counts: from this lower bound on a small share is
#: called specific to the polar cap. In worlds of the size of the main analysis in which nothing
#: comes from the pole the interval ends at +0.7 percent.
SMALL_SHARE = 0.01
#: Question 5. Where the pole is ahead nearly all of the gain is left (98 percent). Where nothing
#: travels and the monitor misjudges the field it is 23 percent, or 48 if the ground indices are
#: noisy as well: then the interval holds one half and the question stays open (``plans/19``).
SHARE_LEFT = 0.5
APART = "pole to equator minus equator to pole"


@dataclass(frozen=True, slots=True)
class Found:
    value: float
    low: float
    high: float
    n_storms: int
    p: float = float("nan")


def _size(found: Found | None, effect: float, yes: str, small: str | None) -> str:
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


def _sign(found: Found | None, yes: str, no: str, limit: float = 0.0) -> str:
    if found is None:
        return "not run"
    return yes if found.low > limit else no if found.high < limit else "not decided"


def _table(path: Path) -> pd.DataFrame:
    try:
        return pd.read_csv(path)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        return pd.DataFrame()


def _one(table: pd.DataFrame, value: str, p: str | None = None, **where: str) -> Found | None:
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
    decision = _table(run_dir / "decision.csv")
    timing = _table(run_dir / "genis" / "timing.csv")
    foreign = _table(run_dir / "genis" / "cross_satellite.csv")
    remaining = _table(run_dir / "genis" / "remaining.csv")
    gain, p = "relative_rmse_reduction", "p_permutation"
    effect = config.test.minimum_effect
    value = _one(decision, gain, p, hypothesis="H1")
    specific = _one(decision, gain, p, hypothesis="H1b")
    leads = _one(timing, "difference", baseline="B3c", with_polar="Mc", direction=APART)
    other = _one(foreign, gain, baseline="B3c", candidate="Mo", target_satellite="both")
    left = _one(remaining, "share_left")
    size = f"at least {effect:.0%}, interval above zero, p < {ALPHA:g}"
    rows = [
        (
            "1 Value: how much better are forecasts with polar passes?",
            "M over B3",
            value,
            size,
            _size(value, effect, "better", None),
        ),
        (
            "2 Specificity: how much of it is specific to the polar cap?",
            "Mc over B3c",
            specific,
            f"{size}; a small share if the interval starts above {SMALL_SHARE:.0%}",
            _size(specific, effect, "specific", "a small share is specific"),
        ),
        (
            "3 Lead: does the polar cap run ahead, or do all latitudes share a state?",
            f"Mc over B3c, ({span(LATE)} min minus {span(EARLY)} min), {APART}",
            leads,
            "interval above zero",
            _sign(leads, "the polar cap leads", "it does not lead"),
        ),
        (
            "4 Instrument: does it survive polar passes of another satellite?",
            "Mo over B3c",
            other,
            "interval above zero",
            _sign(other, "it survives", "it does not"),
        ),
        (
            "5 Missed energy: how much is left once ground measures of the energy are known?",
            "(Mg over B3g) as a share of (Mc over B3c)",
            left,
            f"interval above {SHARE_LEFT:g}",
            _sign(left, "most of it is left", "the energy explains most of it", SHARE_LEFT),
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


__all__ = ["APART", "SMALL_SHARE", "Found", "answers"]
