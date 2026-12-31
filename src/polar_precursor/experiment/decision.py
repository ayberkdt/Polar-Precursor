"""The decision rule of the pre-registration (section C), applied by code.

The rule was written before the data; applying it by hand afterwards would leave room for a
second reading. ``decide`` evaluates every criterion, says which ones were met, and picks one of
three outcomes:

``supported``     every criterion is met.
``no effect of that size``  the interval ends below the smallest effect that counts, so an effect
                  of at least that size is excluded at the stated confidence.
``inconclusive``  neither. The main plan asks for this word instead of a null result when the
                  interval is simply wide.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.statistics.bootstrap import cluster_bootstrap
from polar_precursor.statistics.permutation import PermutationResult

ALPHA = 0.05


@dataclass(frozen=True, slots=True)
class Criterion:
    name: str
    value: float
    threshold: float
    met: bool


@dataclass(frozen=True, slots=True)
class Comparison:
    """One reference → candidate comparison with its criteria."""

    reference: str
    candidate: str
    reduction: float
    ci_low: float
    ci_high: float
    n_storms: int
    p_value: float | None
    criteria: tuple[Criterion, ...]
    minimum_effect: float
    rows: int = 0  # forecasts behind these storms

    @property
    def outcome(self) -> str:
        if all(c.met for c in self.criteria):
            return "supported"
        if self.ci_high < self.minimum_effect:
            return "no effect of that size"
        return "inconclusive"

    def row(self) -> dict[str, object]:
        return {
            "comparison": f"{self.candidate} vs {self.reference}",
            "rows": self.rows,
            "n_storms": self.n_storms,
            "relative_rmse_reduction": self.reduction,
            "ci_low": self.ci_low,
            "ci_high": self.ci_high,
            "p_permutation": float("nan") if self.p_value is None else self.p_value,
            "failed": ", ".join(c.name for c in self.criteria if not c.met) or "none",
            "outcome": self.outcome,
        }


@dataclass(frozen=True, slots=True)
class Decision:
    h1: Comparison
    h1b: tuple[Comparison, ...]

    @property
    def h1b_supported(self) -> bool:
        return bool(self.h1b) and all(c.outcome == "supported" for c in self.h1b)

    def table(self) -> pd.DataFrame:
        rows = [{"hypothesis": "H1", **self.h1.row()}]
        rows += [{"hypothesis": "H1b", **c.row()} for c in self.h1b]
        return pd.DataFrame(rows)

    def reading(self) -> str:
        """The sentence that section C prescribes for this outcome."""
        if self.h1.outcome != "supported":
            return (
                f"H1 {self.h1.outcome}: H4 and the timing (H2) become the main result; the polar "
                "gain is reported with its interval."
            )
        if self.h1b_supported:
            return (
                "H1 and H1b supported: polar passes carry information that neither as many "
                "mid-latitude passes nor drivers with a nonlinear answer have."
            )
        excluded = bool(self.h1b) and all(c.outcome == "no effect of that size" for c in self.h1b)
        return (
            "H1 supported, H1b not: polar passes improve the linear model, as they can without any "
            "information from the polar cap (more density measurements, a repaired baseline); the "
            f"part specific to the polar cap is smaller than {self.h1.minimum_effect:.0%}"
            + ("." if excluded else " or uncertain.")
        )


def compare(
    per_storm: pd.DataFrame,
    config: ExperimentConfig,
    *,
    reference: str,
    candidate: str,
    permutation: PermutationResult | None,
) -> Comparison:
    test = config.test
    boot = cluster_bootstrap(
        per_storm,
        reference=reference,
        candidate=candidate,
        n_resamples=test.bootstrap_resamples,
        seed=test.bootstrap_seed,
        confidence_level=test.confidence_level,
        weight=test.storm_weight,
    )
    criteria = [
        Criterion(
            "point estimate",
            boot.relative_rmse_reduction,
            test.minimum_effect,
            boot.relative_rmse_reduction >= test.minimum_effect,
        ),
        Criterion("interval above zero", boot.ci_low, 0.0, boot.ci_low > 0.0),
    ]
    if permutation is not None:
        p = permutation.p_value
        criteria.append(Criterion("permutation", p, ALPHA, p < ALPHA))
    return Comparison(
        reference,
        candidate,
        boot.relative_rmse_reduction,
        boot.ci_low,
        boot.ci_high,
        boot.n_storms,
        None if permutation is None else permutation.p_value,
        tuple(criteria),
        test.minimum_effect,
        boot.rows,
    )


def decide(
    per_storm: pd.DataFrame,
    config: ExperimentConfig,
    *,
    permutation: PermutationResult | None,
    specificity: dict[tuple[str, str], PermutationResult] | None = None,
) -> Decision:
    """Section C on the per-cluster losses of a run.

    ``specificity`` holds permutation results of the H1b pairs; a pair without one is judged on
    its interval and its size alone, as in version 1.
    """
    known = specificity or {}
    h1 = compare(
        per_storm,
        config,
        reference=config.test.reference_model,
        candidate=config.test.candidate_model,
        permutation=permutation,
    )
    h1b = tuple(
        compare(
            per_storm,
            config,
            reference=reference,
            candidate=candidate,
            permutation=known.get((reference, candidate)),
        )
        for reference, candidate in config.test.specificity_pairs
        if reference in per_storm.columns and candidate in per_storm.columns
    )
    return Decision(h1, h1b)


__all__ = ["ALPHA", "Comparison", "Criterion", "Decision", "compare", "decide"]
