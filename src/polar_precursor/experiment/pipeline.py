"""End-to-end run on a design frame: ladder → grouped CV → scores → tests.

``run_experiment`` is the single entry point used by the pilot, the main
analysis and the synthetic skeleton. It refuses to run when the inter-group
buffer is violated (two storms closer than the longest feature memory must be
one cluster), and it returns every table the reporting template asks for.

With ``config.cv.satellite_models = "separate"`` every step is fitted per
satellite and ``per_storm`` holds, per cluster, the equal-weight mean over its
satellites (pre-registration item 18); the tests read that table unchanged.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.expansion import add_driver_terms
from polar_precursor.design.ladder import Family, ladder, step
from polar_precursor.metrics.scores import peak_errors, per_storm_losses, report_table
from polar_precursor.statistics.bootstrap import BootstrapResult, cluster_bootstrap
from polar_precursor.statistics.permutation import PermutationResult, permutation_test
from polar_precursor.validation.crossval import (
    CvResult,
    cross_validate,
    cross_validate_by_satellite,
)
from polar_precursor.validation.folds import BufferViolation, check_group_buffer
from polar_precursor.validation.moments import fast_cross_validate


@dataclass(frozen=True, slots=True)
class ExperimentResult:
    config: ExperimentConfig
    cv: CvResult
    per_storm: pd.DataFrame
    scores: pd.DataFrame
    peaks: pd.DataFrame
    bootstrap: BootstrapResult
    permutation: PermutationResult | None
    buffer_violations: tuple[BufferViolation, ...]

    def primary_line(self) -> str:
        line = self.bootstrap.line()
        if self.permutation is not None:
            line += f"; {self.permutation.line()}"
        return line


def with_needed_terms(design: pd.DataFrame, steps: Iterable[str]) -> pd.DataFrame:
    """The design with its nonlinear driver terms if one of the steps uses them."""
    if any(Family.NONLINEAR in step(name).families for name in steps):
        return add_driver_terms(design)
    return design


def run_experiment(
    design: pd.DataFrame,
    config: ExperimentConfig,
    *,
    engine: str = "rows",
    with_permutation: bool = True,
    allow_buffer_violations: bool = False,
    bootstrap_resamples: int | None = None,
    permutation_resamples: int | None = None,
) -> ExperimentResult:
    """Ladder, scores, bootstrap and permutation on ``design``.

    ``engine`` picks one of two implementations of the same cross-validation: ``"rows"``
    (``validation.crossval``) or ``"moments"`` (``validation.moments``, about a hundred times
    faster).
    """
    if engine not in ("rows", "moments"):
        raise ValueError("engine must be 'rows' or 'moments'.")
    design = with_needed_terms(design, config.ladder)
    violations = tuple(check_group_buffer(design, buffer_h=config.cv.buffer_h))
    if violations and not allow_buffer_violations:
        first = violations[0]
        raise ValueError(
            f"{len(violations)} group pairs closer than {config.cv.buffer_h} h "
            f"(e.g. {first.earlier_group} → {first.later_group}: {first.gap_h:.1f} h); "
            "merge them into one cluster before running."
        )
    specs = ladder(config.ladder)
    by_satellite = config.cv.satellite_models == "separate"
    if engine == "moments":
        cv = fast_cross_validate(design, specs, config)
    else:
        validate = cross_validate_by_satellite if by_satellite else cross_validate
        cv = validate(design, specs, config)
    per_storm = per_storm_losses(design, cv.predictions, by_satellite=by_satellite)
    scores = report_table(
        design,
        cv.predictions,
        reference=config.test.reference_model,
        persistence="B1" if "B1" in config.ladder else config.ladder[0],
    )
    peaks = peak_errors(design, cv.predictions, config.test.candidate_model)
    bootstrap = cluster_bootstrap(
        per_storm,
        reference=config.test.reference_model,
        candidate=config.test.candidate_model,
        n_resamples=config.test.bootstrap_resamples
        if bootstrap_resamples is None
        else bootstrap_resamples,
        seed=config.test.bootstrap_seed,
        confidence_level=config.test.confidence_level,
        weight=config.test.storm_weight,
    )
    permutation = (
        permutation_test(design, cv, config, n_resamples=permutation_resamples)
        if with_permutation
        else None
    )
    return ExperimentResult(
        config, cv, per_storm, scores, peaks, bootstrap, permutation, violations
    )


__all__ = ["ExperimentResult", "run_experiment"]
