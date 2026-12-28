"""The tests behind ``claims/*.method.json``: run them with ``ykn test``.

YKN (github.com/ayberkdt/YKN) records which code each of these tests ran and stops counting the
result when that code changes. Expected values come from a calculation by hand, from the data
file itself or from a second route to the same number; the comment says which. Without YKN
(Python 3.10) the file is skipped; the same functions are covered by the ordinary tests.
"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("ykn", reason="needs YKN (Python 3.11 or newer)")

from ykn.evidence.pytest_plugin import observe_scenario

from polar_precursor.config import CrossValidation, ExperimentConfig, PrimaryTest, RidgeSettings
from polar_precursor.design import LADDER, polar_columns
from polar_precursor.design.history import lagged_blocks
from polar_precursor.design.matrix import build_design
from polar_precursor.experiment.decision import decide
from polar_precursor.metrics import per_storm_losses
from polar_precursor.statistics import (
    PermutationResult,
    holm_adjust,
    permutation_test,
    relative_rmse_reduction,
)
from polar_precursor.statistics.conformal import storm_quantile
from polar_precursor.statistics.exchange import StormExchange
from polar_precursor.statistics.permutation import PolarSeries
from polar_precursor.synthetic import DenseConfig, dense_design
from polar_precursor.validation import cross_validate, cross_validate_by_satellite
from polar_precursor.validation.moments import moment_cross_validate
from space_environment.analysis.empirical_models import Jb2008Model, StormNrlmsis, forecast_columns
from space_environment.analysis.passes import build_samples, segment_track
from space_environment.analysis.reference_density import (
    REFERENCE_COLUMN,
    QuietNrlmsisReference,
    add_reference_density,
)
from space_environment.io.kyoto import latest_complete_hour, read_kyoto_dst_hapi
from space_environment.io.set_jb2008 import read_dtcfile, read_solfsmy
from space_environment.physics.jb2008 import jb2008_density
from space_environment.physics.space_weather import GfzIndexProvider
from test_pp_layer_a import EPOCHS, altered_daily, moved_features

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
    exchange = StormExchange(
        design,
        spec=LADDER["M"],
        cluster=series.cluster,
        satellite=series.satellite,
        step=series.step,
        values=series.values,
        strata=series.strata,
        cv_result=fitted,
        config=CONFIG,
    )
    # second route: write the exchanged columns into the design and cross-validate it
    moved = design.copy()
    moved[polar_columns(design)] = series.rows(order, np.arange(len(design)))
    slow = cross_validate_by_satellite(
        moved, [LADDER["M"]], CONFIG, fold=fitted.fold, fixed_alphas=fitted.alphas
    )
    expected = per_storm_losses(moved, slow.predictions, ["M"], by_satellite=True)["M"]
    np.testing.assert_allclose(exchange.losses(order).mean(axis=0), expected, rtol=1e-7)


@pytest.mark.ykn_claim("polar_precursor.validation.moments.moment_cross_validate#rows")
@pytest.mark.parametrize("models", ["separate", "pooled"])
def test_moment_engine(models):
    observe_scenario(satellite_models=models)
    world = DenseConfig(
        n_storms=12, passes=30, polar_gain=0.5, satellites=("CHAMP", "GRACE-A"), gap_share=0.5
    )
    design = dense_design(world, seed=3)
    design = design[~((design["satellite"] == "GRACE-A") & (design["group"] % 4 == 0))]
    design = design.reset_index(drop=True)
    config = replace(CONFIG, cv=replace(CONFIG.cv, satellite_models=models))
    specs, apart = [LADDER[name] for name in ("D", "B3", "M")], models == "separate"
    # second route: the ridge fits on the rows themselves
    plain = (cross_validate_by_satellite if apart else cross_validate)(design, specs, config)
    rows = per_storm_losses(design, plain.predictions, by_satellite=apart)
    sums = moment_cross_validate(design, specs, config).per_storm(by_satellite=apart)
    for name in ("D", "B3", "M"):
        np.testing.assert_allclose(sums[name], rows[name], rtol=1e-8)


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


def champ_day() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Design and passes of the measured CHAMP day, one storm window over all of it."""
    track = pd.read_csv(
        FIXTURES / "champ_track_20031029_60s.csv", index_col="time_utc", parse_dates=True
    )
    segments = segment_track(track)
    day = pd.Timestamp("2003-10-29T00:00:00Z")
    storms = pd.DataFrame(
        {
            "disturbance_utc": [day],
            "window_end_utc": [day + pd.Timedelta(1, "D")],
            "cluster": [7],
            "intensity": ["extreme"],
        }
    )
    design = build_design(
        build_samples(segments),
        segments,
        storms=storms,
        satellite="CHAMP",
        lead_bin_edges_min=(60.0, 105.0, 150.0, 195.0, 240.0, 270.0),
    )
    return design, segments.assign(satellite="CHAMP", storm_row=0, group=7)


@pytest.mark.ykn_claim("polar_precursor.design.history.lagged_blocks#design")
def test_rebuilt_blocks():
    observe_scenario(day="2003-10-29")
    design, passes = champ_day()
    blocks = lagged_blocks(design, passes)
    shared = [name for name in blocks.columns if name in design.columns]
    assert len(shared) == 26  # 1 mean before the storm, 8 low, 8 polar, 8 + 1 mid-latitude
    for name in shared:
        np.testing.assert_array_equal(blocks[name], design[name], err_msg=name)


@pytest.mark.ykn_claim("polar_precursor.design.history.lagged_blocks#late")
@pytest.mark.parametrize("latency", [0, 50, 300])
def test_late_passes(latency):
    observe_scenario(latency_min=latency)
    design, passes = champ_day()
    whole = lagged_blocks(design, passes, latency_min=latency)
    moved = 0
    for t0 in design["t0_utc"].iloc[::60]:
        row = design[design["t0_utc"] == t0]
        cut = t0 - pd.Timedelta(latency, "min")
        altered = passes.copy()
        altered.loc[altered["end_utc"] > cut, "target_mean"] = 1.0e3
        moved += int((altered["target_mean"] == 1.0e3).sum())
        # by comparison: the same row on altered data; the storm's quiet mean is taken before it
        found = lagged_blocks(row, altered, latency_min=latency)
        blocks = [name for name in found if name.startswith(("low_", "polar_", "mid_"))]
        pd.testing.assert_frame_equal(found[blocks], whole.loc[row.index, blocks])
    assert moved > 0


@pytest.mark.ykn_claim("polar_precursor.statistics.conformal.storm_quantile#main")
@pytest.mark.parametrize(
    ("case", "scores", "storms", "level", "expected"),
    [
        # by hand: 4 storms and the new one weigh 1/5 each; 0.8 is reached at the 4th score
        ("equal storms", [1.0, 2.0, 3.0, 4.0], [0, 1, 2, 3], 0.8, 4.0),
        # the rows of storm 0 weigh 1/3 each, those of storms 1 and 2 one, the new storm one: out
        # of 4 the running sums are 1/12, 2/12, 3/12, 6/12, 9/12, and 0.5 is reached at 7
        ("unequal storms", [1.0, 2.0, 3.0, 7.0, 9.0], [0, 0, 0, 1, 2], 0.5, 7.0),
        # 3 storms can never hold 0.8 of 4
        ("too few storms", [1.0, 2.0, 3.0], [0, 1, 2], 0.8, float("inf")),
    ],
)
def test_storm_quantile(case, scores, storms, level, expected):
    observe_scenario(case=case)
    assert storm_quantile(np.array(scores), np.array(storms), level) == expected


@pytest.mark.ykn_claim("space_environment.physics.jb2008.jb2008_density#port")
@pytest.mark.parametrize("regime", ["120-200", "200-300", "300-500", "500-1500"])
def test_jb2008(regime):
    observe_scenario(height_km=regime)
    stored = json.loads((FIXTURES / "jb2008_pyatmos_values.json").read_text(encoding="utf-8"))
    arguments = {name: np.array(values) for name, values in stored["arguments"].items()}
    low, high = map(float, regime.split("-"))
    inside = (arguments["height_km"] >= low) & (arguments["height_km"] < high)
    assert inside.sum() >= 4
    # second route: values that pyatmos 1.2.7 gave for the same arguments
    found = jb2008_density(**{name: values[inside] for name, values in arguments.items()})
    np.testing.assert_allclose(found, np.array(stored["rho"])[inside], rtol=1e-10)


@pytest.mark.ykn_claim("space_environment.analysis.empirical_models.forecast_columns#known")
@pytest.mark.parametrize("name", ["msis", "jb08"])
def test_known_forecasts(name):
    pytest.importorskip("pymsis")
    observe_scenario(model=name)
    provider = GfzIndexProvider.from_file(FIXTURES / "gfz_kp_ap_f107_2003H2_excerpt.txt")
    solar = read_solfsmy(FIXTURES / "solfsmy_2003_doy290_315_excerpt.txt")
    dtc = read_dtcfile(FIXTURES / "dtcfile_2003_doy290_315_excerpt.txt")
    track = pd.read_csv(
        FIXTURES / "champ_track_20031029_60s.csv", index_col="time_utc", parse_dates=True
    )
    track = add_reference_density(track, QuietNrlmsisReference(provider))
    segments = segment_track(track, reference=REFERENCE_COLUMN)
    samples = build_samples(segments)
    for t0 in samples["t0_utc"].drop_duplicates().iloc[5::12]:
        rows = samples[samples["t0_utc"] == t0]
        if name == "msis":
            later = GfzIndexProvider(table=altered_daily(t0, provider.table, solar=False))
            models = StormNrlmsis(provider), StormNrlmsis(later)
        else:
            changed = dtc.copy()
            changed[changed.index + pd.Timedelta(1, "h") > t0] = 500.0
            models = Jb2008Model(solar, dtc), Jb2008Model(solar, changed)
        # by comparison: the same forecast after everything later was altered
        before, after = (forecast_columns(track, segments, rows, [model]) for model in models)
        np.testing.assert_array_equal(before[f"emp_known_{name}"], after[f"emp_known_{name}"])
        assert (before[f"emp_oracle_{name}"] != after[f"emp_oracle_{name}"]).any()
