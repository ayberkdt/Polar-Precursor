"""The tests behind ``claims/*.method.json``: run them with ``ykn test``.

YKN (github.com/ayberkdt/YKN) records which code each of these tests ran and stops counting the
result when that code changes. Expected values come from a calculation by hand, from the data
file itself or from a second route to the same number; the comment says which. Without YKN
(Python 3.10) the file is skipped; the same functions are covered by the ordinary tests.
"""

from __future__ import annotations

from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("ykn", reason="needs YKN (Python 3.11 or newer)")

from ykn.evidence.pytest_plugin import observe_scenario

from polar_precursor.config import CrossValidation, ExperimentConfig, PrimaryTest, RidgeSettings
from polar_precursor.design import LADDER, polar_columns
from polar_precursor.experiment.decision import decide
from polar_precursor.metrics import per_storm_losses
from polar_precursor.statistics import (
    PermutationResult,
    holm_adjust,
    permutation_test,
    relative_rmse_reduction,
)
from polar_precursor.statistics.permutation import PolarSeries, refit_losses
from polar_precursor.synthetic import DenseConfig, dense_design
from polar_precursor.validation import cross_validate_by_satellite
from space_environment.io.kyoto import latest_complete_hour, read_kyoto_dst_hapi
from test_pp_layer_a import EPOCHS, moved_features

FIXTURES = Path(__file__).parent / "fixtures"
CONFIG = ExperimentConfig(
    name="claims",
    ladder=("B3", "M"),
    cv=CrossValidation(outer_folds=4, inner_folds=3, satellite_models="separate"),
    ridge=RidgeSettings(alphas=(0.1, 100.0)),
    test=PrimaryTest(
        bootstrap_resamples=300, permutation_unit="storm", specificity_pairs=(("B3", "M"),)
    ),
)


@pytest.mark.ykn_claim("polar_precursor.statistics.bootstrap.relative_rmse_reduction#main")
@pytest.mark.parametrize(
    ("weights", "expected"),
    [
        # by hand: MSE 1 and 7 against 1 and 1; equal weights: 1 - sqrt(2/8) = 1/2
        ("equal", 0.5),
        # 3 passes and 1 pass: 1 - sqrt((3+1)/(3+7)) = 1 - sqrt(0.4)
        ("samples", 1.0 - 0.4**0.5),
    ],
)
def test_headline_number(weights, expected):
    observe_scenario(weights=weights)
    w = np.array([1.0, 1.0]) if weights == "equal" else np.array([3.0, 1.0])
    found = relative_rmse_reduction(np.array([1.0, 7.0]), np.array([1.0, 1.0]), w)
    assert found == pytest.approx(expected, rel=1e-12)


@pytest.mark.ykn_claim("polar_precursor.design.layers.layer_a_violations#causal")
@pytest.mark.parametrize("t0", EPOCHS)
def test_layer_a_is_causal(t0):
    observe_scenario(t0=t0)
    moved, kept = moved_features(t0)  # by comparison: the same builder on altered data
    assert not moved & kept
    assert moved, "the alteration did not reach any feature, so nothing was tested"


@pytest.mark.ykn_claim("polar_precursor.statistics.permutation.permutation_test#refit")
@pytest.mark.parametrize("satellites", [1, 2])
def test_fast_refit(satellites):
    observe_scenario(satellites=satellites)
    names = ("CHAMP", "GRACE-A")[:satellites]
    world = DenseConfig(n_storms=12, passes=30, polar_gain=0.5, satellites=names)
    design = dense_design(world, seed=11)
    fitted = cross_validate_by_satellite(design, [LADDER["M"]], CONFIG)
    series = PolarSeries.of(design)
    order = series.donors(np.random.default_rng(0))
    fast = refit_losses(design, series, [partial(series.rows, order)], fitted, CONFIG, "M")[0]
    # second route: write the exchanged columns into the design and cross-validate it
    moved = design.copy()
    moved[polar_columns(design)] = series.rows(order, np.arange(len(design)))
    slow = cross_validate_by_satellite(
        moved, [LADDER["M"]], CONFIG, fold=fitted.fold, fixed_alphas=fitted.alphas
    )
    expected = per_storm_losses(moved, slow.predictions, ["M"], by_satellite=True)["M"]
    np.testing.assert_allclose(fast.mean(axis=0), expected, rtol=1e-7)


@pytest.mark.slow
@pytest.mark.ykn_claim("polar_precursor.statistics.permutation.permutation_test#level")
def test_level_of_the_whole_storm_test():
    storms, repeats = 24, 150
    observe_scenario(storms=storms, repeats=repeats)
    world = DenseConfig(n_storms=storms, passes=40, polar_gain=0.0)
    found = 0
    for seed in range(repeats):
        design = dense_design(world, seed=seed)
        fitted = cross_validate_by_satellite(design, [LADDER["B3"], LADDER["M"]], CONFIG)
        found += permutation_test(design, fitted, CONFIG, n_resamples=39, seed=seed).p_value < 0.05
    assert found < 0.10 * repeats, f"{found} of {repeats}"


CASES = {
    # mean gain, spread between storms, permutation p, outcome that section C prescribes
    "all met": (0.06, 0.05, 0.01, "supported"),
    "permutation fails": (0.06, 0.05, 1.0, "inconclusive"),
    "small and certain": (0.02, 0.01, 0.01, "no effect of that size"),
    "small and uncertain": (0.02, 0.15, 0.01, "inconclusive"),
}


@pytest.mark.ykn_claim("polar_precursor.experiment.decision.decide#rule")
@pytest.mark.parametrize("case", CASES)
def test_decision(case):
    observe_scenario(case=case)
    gain, spread, p, outcome = CASES[case]
    share = gain + spread * np.random.default_rng(0).normal(size=40)
    losses = pd.DataFrame({"n_samples": 1, "B3": 1.0, "M": (1.0 - share) ** 2})
    null = np.full(99, -1.0 if p < 0.05 else 1.0)
    result = PermutationResult("B3", "M", gain, null, 99, 0, True, "storm")
    assert result.p_value == pytest.approx(p)
    assert decide(losses, CONFIG, permutation=result).h1.outcome == outcome


@pytest.mark.ykn_claim("polar_precursor.statistics.secondary.holm_adjust#main")
def test_holm():
    observe_scenario(family=4)
    # by hand: 4 x 0.005, 3 x 0.01, 2 x 0.03, then 0.04 raised to the value before it
    assert holm_adjust([0.01, 0.04, 0.03, 0.005]) == pytest.approx(
        [0.03, 0.06, 0.06, 0.02], rel=1e-12
    )


@pytest.mark.ykn_claim("space_environment.io.kyoto.latest_complete_hour#main")
@pytest.mark.parametrize(
    ("t0", "expected"),
    [
        # read in the file: 21:29:30 -> -316, 22:29:30 -> -383; the file ends in November 2003
        ("2003-10-30T22:59:00Z", -316.0),
        ("2003-10-30T23:00:00Z", -383.0),
        ("2006-04-14T05:00:00Z", float("nan")),
    ],
)
def test_latest_dst(t0, expected):
    observe_scenario(t0=t0)
    table = read_kyoto_dst_hapi(
        FIXTURES / "hour_dst_final_20031001_20031201.csv", FIXTURES / "hour_dst_final_info.json"
    )
    assert latest_complete_hour(table, pd.Timestamp(t0)) == pytest.approx(expected, nan_ok=True)
