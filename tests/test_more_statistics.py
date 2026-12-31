"""Model sets, nested tests, storm-level intervals, assessment scores, orbit effect, power."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from polar_precursor.config import CrossValidation, ExperimentConfig, PrimaryTest, RidgeSettings
from polar_precursor.design.ladder import GROUP, INTENSITY, TARGET
from polar_precursor.experiment.conditions import FLUX, HEIGHT, altitude_or_sun, height_and_flux
from polar_precursor.experiment.extended import PARTS, Material
from polar_precursor.experiment.robustness import power_curve, specification_curve
from polar_precursor.metrics.community import assessment_table, ratio_scores
from polar_precursor.metrics.scores import per_storm_losses
from polar_precursor.statistics import cluster_bootstrap, gain_slopes, single_instants
from polar_precursor.statistics.conformal import (
    interval_table,
    leave_one_storm_out_width,
    storm_quantile,
)
from polar_precursor.statistics.model_set import model_confidence_set, pairwise_reductions
from polar_precursor.statistics.nested import _student_sf, clark_west, diebold_mariano
from polar_precursor.synthetic import DenseConfig, dense_design
from space_environment.physics.along_track import along_track_error, circular_speed


def _losses(seed: int, n: int = 60) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    base = np.exp(rng.normal(size=n))
    table = {f"m{k}": base * np.exp(rng.normal(0.0, 0.1, n)) for k in range(3)}
    return pd.DataFrame({**table, "bad": base * 1.3 * np.exp(rng.normal(0.0, 0.1, n))})


def test_the_model_set_drops_the_worse_model_and_keeps_equal_ones():
    kept = dropped = 0
    for seed in range(40):
        table = _losses(seed)
        found = model_confidence_set(table, list(table), n_resamples=200, seed=seed)
        found = found.set_index("model")["in_set"]
        dropped += not found["bad"]
        kept += found[["m0", "m1", "m2"]].all()
    assert dropped == 40 and kept >= 32  # nominal 90 percent
    with pytest.raises(ValueError, match="every storm"):
        model_confidence_set(_losses(0).replace(_losses(0).iloc[0, 0], np.nan), ["m0", "m1"],
                             n_resamples=10, seed=0)  # fmt: skip


def test_pairwise_reductions_are_consistent_in_both_directions():
    table = _losses(1)
    pairs = pairwise_reductions(table, ["m0", "bad"], n_resamples=300, seed=0)
    pairs = pairs.set_index(["reference", "candidate"])
    down, up = pairs.loc[("bad", "m0")], pairs.loc[("m0", "bad")]
    assert down["ci_low"] > 0.0 > up["ci_high"]
    ratio = (1.0 - down["relative_rmse_reduction"]) * (1.0 - up["relative_rmse_reduction"])
    assert ratio == pytest.approx(1.0)


@pytest.mark.parametrize(
    ("t", "dof", "p"),
    [(2.0, 10, 0.036694), (1.96, 1000, 0.025137), (-1.0, 5, 0.818391), (12.7062, 1, 0.025)],
)
def test_student_tail(t, dof, p):
    assert _student_sf(t, dof) == pytest.approx(p, abs=2e-6)


def test_clark_west_gives_back_the_cost_of_useless_columns():
    """The larger model is the smaller one plus noise: a worse forecast, no information."""
    rng = np.random.default_rng(3)
    n_storms, rows = 80, 25
    group = np.repeat(np.arange(n_storms), rows)
    y = rng.normal(size=group.size)
    noise = rng.normal(0.0, 0.3, group.size)
    design = pd.DataFrame({"group": group, "satellite": "CHAMP", "target_value": y})
    predictions = pd.DataFrame({"small": 0.0, "large": noise})
    pair = {"reference": "small", "candidate": "large"}
    plain = diebold_mariano(design, predictions, **pair)
    nested = clark_west(design, predictions, **pair)
    assert plain["mean"] == pytest.approx(-0.09, abs=0.03) and plain["p_one_sided"] > 0.99
    assert abs(nested["t"]) < 2.5 and nested["n_storms"] == n_storms
    informed = predictions.assign(large=0.3 * y)
    assert clark_west(design, informed, **pair)["p_one_sided"] < 1e-6


def test_a_storm_has_one_vote_however_many_rows_it_brings():
    scores = np.concatenate([np.full(1000, 9.0), np.arange(1.0, 10.0)])
    storms = np.concatenate([np.zeros(1000), np.arange(1.0, 10.0)])
    # ten storms and the one to come: level 0.5 needs 5.5 of 11 votes
    assert storm_quantile(scores, storms, 0.5) == 6.0
    assert storm_quantile(scores, storms, 0.95) == math.inf  # eleven storms cannot give 95%


def test_the_storm_quantile_agrees_with_uncertis():
    """Its weighted conformal quantile, written for covariate shift, holds ours as a case."""
    weighted = pytest.importorskip("uncertis.stats.conformal.weighted")
    rng = np.random.default_rng(4)
    storms = np.repeat(np.arange(12), rng.integers(3, 40, 12))
    scores = np.abs(rng.normal(size=storms.size))
    _, index, count = np.unique(storms, return_inverse=True, return_counts=True)
    for level in (0.5, 0.8, 0.9):
        theirs = weighted.weighted_conformal_quantile(
            scores, 1.0 / count[index], 1.0, round(1.0 - level, 10)
        )
        assert storm_quantile(scores, storms, level) == theirs


def test_storm_level_intervals_cover_new_storms():
    rng = np.random.default_rng(0)
    level = rng.normal(size=60)
    group = np.repeat(np.arange(60), 40)
    y = level[group] + 0.5 * rng.normal(size=group.size)
    design = pd.DataFrame(
        {"group": group, "satellite": "CHAMP", "lead_bin": "60-105", "target_value": y}
    )
    predictions = pd.DataFrame({"zero": np.zeros(len(y)), "good": level[group]})
    table = interval_table(design, predictions, ["zero", "good"], levels=(0.8,)).set_index("model")
    assert 0.78 <= table.loc["zero", "coverage"] <= 0.90
    assert table.loc["good", "mean_width"] < 0.6 * table.loc["zero", "mean_width"]
    assert table.loc["good", "interval_score"] < table.loc["zero", "interval_score"]
    # the width for a storm never uses that storm
    width = leave_one_storm_out_width(y, group, 0.8, np.zeros(len(y)))
    changed = y.copy()
    changed[group == 7] += 50.0
    again = leave_one_storm_out_width(changed, group, 0.8, np.zeros(len(y)))
    assert again[group == 7][0] == width[group == 7][0]


def test_assessment_scores_match_their_definition():
    observed = np.log(np.array([1.0, 2.0, 4.0, 3.0]))
    model = np.log(np.array([2.0, 2.0, 2.0, np.nan]))
    scores = ratio_scores(observed - model)
    ratios = np.log([0.5, 1.0, 2.0])
    assert scores["n"] == 3 and scores["mu_o_over_m"] == pytest.approx(1.0)
    assert scores["sigma_percent"] == pytest.approx(100 * (np.exp(ratios.std(ddof=1)) - 1))
    table = assessment_table(
        observed, {"a": model, "b": observed}, np.array(["x", "x", "y", ""]), order=("x", "y")
    )
    assert set(table["phase"]) == {"x", "y", "all"}
    assert (table["n"][table["phase"] == "all"] == 3).all()  # the common rows inside a phase


def test_along_track_error_is_the_double_integral():
    speed = 7669.0
    constant = along_track_error(
        np.array([0.2 * 4.0e-12]), np.array([0.0]), np.array([4 * 3600.0]), 4 * 3600.0,
        ballistic_coefficient=0.00477, speed_m_s=speed,
    )  # fmt: skip
    assert constant == pytest.approx(34.9, abs=0.05)  # plans/08, checked with Sidera
    # the same impulse counts more the earlier it comes, and not at all after the horizon
    early, late, after = (
        along_track_error(
            np.array([1.0e-12]), np.array([start]), np.array([900.0]), 7200.0,
            ballistic_coefficient=0.00477, speed_m_s=speed,
        )
        for start in (0.0, 6300.0, 9000.0)
    )  # fmt: skip
    assert early > 10 * late > 0.0 and after == 0.0
    assert circular_speed(400.0e3) == pytest.approx(7668.6, abs=0.5)


def test_power_grows_with_the_gain_and_with_the_storms():
    rng = np.random.default_rng(0)
    base = np.exp(rng.normal(size=30))
    losses = pd.DataFrame({"B3": base, "M": base * np.exp(rng.normal(-0.1, 0.15, 30))})
    table = power_curve(
        losses, ExperimentConfig(), storm_counts=(30, 100), gains=(0.0, 0.04, 0.10),
        n_simulations=120, n_resamples=200, seed=1,
    )  # fmt: skip
    wide = table.pivot(index="true_gain", columns="n_storms", values="share_interval_above_zero")
    assert (wide.loc[0.0] < 0.12).all() and (wide.loc[0.10] > 0.95).all()
    assert wide.loc[0.04, 100] > wide.loc[0.04, 30]
    assert (table["share_supported"] <= table["share_interval_above_zero"]).all()


def test_an_instant_is_left_out_as_if_its_rows_were_gone():
    rng = np.random.default_rng(8)
    n = 600
    design = pd.DataFrame(
        {
            GROUP: rng.integers(0, 6, n),
            INTENSITY: "strong",
            "satellite": rng.choice(["CHAMP", "GRACE-A"], n),
            "t0_utc": pd.Timestamp("2003-10-29", tz="UTC")
            + pd.to_timedelta(rng.integers(0, 40, n), unit="h"),
            TARGET: rng.normal(size=n),
        }
    )
    lonely = design.iloc[[0]].assign(**{GROUP: 99})  # a storm of one instant: it cannot go
    design = pd.concat([design, lonely], ignore_index=True)
    predictions = pd.DataFrame({m: rng.normal(size=n + 1) for m in ("B3", "M")})
    predictions.loc[5, "M"] = np.nan

    def gain(rows: np.ndarray, by_satellite: bool) -> float:
        kept = [table[rows].reset_index(drop=True) for table in (design, predictions)]
        loss = per_storm_losses(*kept, by_satellite=by_satellite)
        return float(1.0 - np.sqrt(loss["M"].mean() / loss["B3"].mean()))

    seen = np.isfinite(predictions["M"].to_numpy())
    for by_satellite in (False, True):
        table = single_instants(
            design, predictions, reference="B3", candidate="M", by_satellite=by_satellite
        )
        assert table["change"].abs().is_monotonic_decreasing and table["rows"].sum() == n
        for row in table.iloc[[0, 1, 50, len(table) // 2]].to_dict("records"):
            mine = (
                design[[GROUP, "satellite", "t0_utc"]] == pd.Series(row)[design.columns[[0, 2, 3]]]
            )
            without = gain(seen & ~mine.all(axis=1).to_numpy(), by_satellite)
            assert row["relative_rmse_reduction"] == pytest.approx(without, rel=1e-12)
        only = table[table[GROUP] == 99].iloc[0]
        assert only["change"] == pytest.approx(0.0, abs=1e-15)


def test_slopes_tell_two_conditions_apart_that_go_together():
    rng = np.random.default_rng(3)
    storms = 400
    flux = rng.normal(size=storms)
    table = pd.DataFrame(
        {
            "storm": np.repeat(np.arange(storms), 2),
            "height": np.repeat(0.8 * flux, 2) + rng.normal(0.0, 0.6, 2 * storms),
            "flux": np.repeat(flux, 2),
            "B3": np.exp(rng.normal(size=2 * storms)),
        }
    )
    # the gain falls with height and does not care about the sun
    expected = table["B3"] * np.exp(2.0 * np.log(0.9) + 0.06 * table["height"])
    table["M"] = expected * np.exp(rng.normal(-0.02, 0.2, 2 * storms))

    def slopes(*conditions: str) -> pd.DataFrame:
        return gain_slopes(
            table, reference="B3", candidate="M", conditions=conditions, cluster="storm",
            n_resamples=500, seed=1,
        ).set_index("condition")  # fmt: skip

    alone, both = slopes("flux"), slopes("height", "flux")
    assert alone.loc["flux", "ci_high"] < 0.0  # it stands in for height
    assert both.loc["flux", "ci_low"] < 0.0 < both.loc["flux", "ci_high"]
    assert both.loc["height", "ci_low"] < 0.9 * (1.0 - np.exp(0.03)) < both.loc["height", "ci_high"]
    assert both.loc["height", "ci_high"] < 0.0 and set(both["n_storms"]) == {storms}
    # without conditions: the registered measure and its interval
    means = table.groupby("storm")[["B3", "M"]].mean()
    whole = cluster_bootstrap(means, reference="B3", candidate="M", n_resamples=500, seed=1)
    found = slopes().iloc[0]
    values = [found[name] for name in ("change", "ci_low", "ci_high")]
    assert values == pytest.approx(
        [whole.relative_rmse_reduction, whole.ci_low, whole.ci_high], rel=1e-9
    )


@pytest.mark.parametrize("two_satellites", [True, False])
def test_the_height_of_the_orbit_and_the_sun_are_held_in_turn(two_satellites):
    """Forecasts whose gain depends on height alone, on satellites 100 km apart."""
    rng = np.random.default_rng(12)
    parts = []
    for storm in range(60):
        flux = rng.uniform(70.0, 230.0)
        for satellite, above in (("CHAMP", 0.0), ("GRACE-A", 100.0))[: 1 + two_satellites]:
            height = 330.0 + 0.4 * flux + above + rng.normal(0.0, 25.0)
            rows = pd.DataFrame({TARGET: rng.normal(0.0, 0.3, 200)})
            share = 0.75 + 0.05 * (height - 450.0) / 100.0  # error left by the polar passes
            rows["B3"] = rows[TARGET] + rng.normal(0.0, 0.1, 200)
            rows["M"] = rows[TARGET] + rng.normal(0.0, 0.1 * share, 200)
            parts.append(
                rows.assign(
                    **{GROUP: storm, INTENSITY: "strong", "satellite": satellite},
                    **{HEIGHT: height, FLUX: flux},
                )
            )
    design = pd.concat(parts, ignore_index=True)
    config = ExperimentConfig(name="height", test=PrimaryTest(bootstrap_resamples=400))
    table = altitude_or_sun(design, design[["B3", "M"]], config, pairs=(("B3", "M"),))
    found = table.set_index("measure")
    higher, sunnier = (
        found.loc[name] for name in ("100 km higher, same solar flux", "50 sfu more, same height")
    )
    width = higher["ci_high"] - higher["ci_low"]
    if not two_satellites:  # height and flux go together: the slope is anybody's guess
        assert len(found) == 2 and width > 0.08
        return
    assert higher["ci_low"] < -0.05 < higher["ci_high"] < 0.0 and width < 0.06
    assert higher["change"] == pytest.approx(-0.05, abs=0.02) and abs(sunnier["change"]) < 0.01
    lower = found.loc["CHAMP minus GRACE-A, same storms"]
    assert lower["change"] == pytest.approx(0.05, abs=0.015) and lower["n_storms"] == 60
    inside = found.loc["100 km higher, same solar flux, same satellite"]
    assert inside["ci_low"] < -0.05 < inside["ci_high"] and len(found) == 5
    apart = height_and_flux(design)
    assert apart.index.names == ["satellite", GROUP] and len(apart) == 120


@pytest.mark.parametrize("crossed", [False, True])
def test_the_curve_counts_no_analysis_twice(crossed):
    """One satellite, storms of 2001 to 2003, no driver excluded: options without effect."""
    world = DenseConfig(n_storms=14, passes=24, polar_gain=0.4, spacing_days=60.0)
    config = ExperimentConfig(
        name="curve",
        cv=CrossValidation(outer_folds=4, inner_folds=3, satellite_models="separate"),
        ridge=RidgeSettings(alphas=(1.0, 100.0)),
    )
    design = dense_design(world, seed=2)
    assert design["satellite"].nunique() == 1
    pairs = (("B3", "M"),) if crossed else (("B3", "M"), ("B3c", "Mc"))
    curve = specification_curve(design, config, pairs=pairs, crossed=crossed, n_resamples=50)
    assert not {"satellite", "satellites in the model", "years"} & set(curve.columns)
    assert "everything, as in the pilot" not in set(curve["drivers"])
    assert "solar wind only" in set(curve["drivers"]) and "one" in set(
        curve["passes per hemisphere"]
    )
    decisions = list(curve.columns[: list(curve.columns).index("baseline")])
    assert len(curve) > 10 and not curve.duplicated([*decisions, "baseline"]).any()
    if not crossed:  # with two passes per pole the control has no older passes: it still runs
        assert set(curve.loc[curve["baseline"] == "B3c", "passes per hemisphere"]) >= {"two", "one"}


def test_with_few_storms_the_curve_is_a_note_and_not_a_crash():
    """No analysis takes a satellite with fewer than six storms."""
    config = ExperimentConfig(
        name="few",
        cv=CrossValidation(outer_folds=4, inner_folds=3),
        ridge=RidgeSettings(alphas=(1.0, 100.0)),
    )
    design = dense_design(DenseConfig(n_storms=5, passes=24, spacing_days=60.0), seed=2)
    nothing = pd.DataFrame()
    tables, notes = PARTS["choices"].run(
        Material(design, nothing, nothing, nothing, nothing, config, log=lambda text: None)
    )
    assert tables == {} and "Too few storms" in notes[0]
