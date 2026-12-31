"""The main analysis: matched control, one model per satellite, whole-storm permutation, pool
rules, decision rule, registration guard. Everything here runs on synthetic storms."""

from __future__ import annotations

import subprocess
from dataclasses import replace
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from polar_precursor.config import (
    CrossValidation,
    ExperimentConfig,
    PoolRules,
    PrimaryTest,
    RidgeSettings,
    load_config,
)
from polar_precursor.design import GROUP, LADDER, LAYER_A_EXCLUDED, polar_columns
from polar_precursor.design.matrix import prestorm_level
from polar_precursor.experiment.dataset import cluster_prestorm_level
from polar_precursor.experiment.decision import decide
from polar_precursor.experiment.main_run import (
    NotRegistered,
    analyse,
    check_layer_a,
    clusters_of,
    confirm_registration,
    headline_numbers,
    main_report,
)
from polar_precursor.experiment.pool import select_pool
from polar_precursor.metrics import per_storm_losses
from polar_precursor.statistics import (
    PermutationResult,
    leave_one_out,
    permutation_test,
    severity_trend,
)
from polar_precursor.statistics.permutation import PolarSeries, refit_losses
from polar_precursor.synthetic import DenseConfig, dense_coverage, dense_design
from polar_precursor.validation import cross_validate, cross_validate_by_satellite
from polar_precursor.validation.crossval import alpha_key

ROOT = Path(__file__).resolve().parents[1]
SMALL = ExperimentConfig(
    name="small",
    ladder=("B0", "B1", "B2", "D", "Db", "B3", "B3t", "B3m", "M", "Mm"),
    cv=CrossValidation(outer_folds=4, inner_folds=3, satellite_models="separate"),
    ridge=RidgeSettings(alphas=(0.1, 100.0)),
    test=PrimaryTest(
        bootstrap_resamples=300,
        permutation_resamples=39,  # 19 could not go below p = 0.05
        permutation_unit="storm",
        specificity_pairs=(("B3m", "Mm"),),
    ),
    pool=PoolRules(min_rows=20),
)
WORLD = DenseConfig(n_storms=16, passes=40, polar_gain=0.5, satellites=("CHAMP", "GRACE-A"))


@pytest.fixture(scope="module")
def design() -> pd.DataFrame:
    return dense_design(WORLD, seed=4)


@pytest.fixture(scope="module")
def fitted(design):
    specs = [LADDER[name] for name in ("B3", "M")]
    return cross_validate_by_satellite(design, specs, SMALL)


# ------------------------------------------------------------ configuration


def test_the_pilot_configuration_kept_its_identity():
    """New settings must not rename the configuration in the pilot manifests."""
    assert load_config(ROOT / "configs/pilot.toml").digest().startswith("338f28727289")


def test_main_configuration_is_the_version_2_proposal():
    main = load_config(ROOT / "configs/main.toml")
    assert main.required_tag == "on-kayit-v2"
    assert set(main.drivers.exclude) == set(LAYER_A_EXCLUDED)
    assert main.cv.satellite_models == "separate" and main.test.permutation_unit == "storm"
    assert main.test.specificity_pairs == (("B3c", "Mc"),)
    assert {"Db", "B3m", "Mm", "B3c", "Mc"} <= set(main.ladder)
    assert main.pool.excluded_years == {"GRACE-A": (2007, 2009)}
    # of all this only the rule of whole minutes (plans/23) changes a design row
    pilot = load_config(ROOT / "configs/pilot.toml")
    assert main.drivers.whole_minutes and not pilot.drivers.whole_minutes
    assert main.design_digest() != pilot.design_digest()
    running = replace(main, drivers=replace(main.drivers, whole_minutes=False))
    assert running.design_digest() == pilot.design_digest()


# ----------------------------------------------------------- design columns


def test_the_matched_control_mirrors_the_polar_block(design):
    polar = polar_columns(design)
    matched = [c for c in LADDER["B3m"].columns(design) if c not in LADDER["B3"].columns(design)]
    assert [c.replace("mid_", "polar_") for c in matched] == polar and len(polar) == 8
    assert set(LADDER["Mm"].columns(design)) == set(LADDER["B3m"].columns(design)) | set(polar)


def test_prestorm_level_reads_only_passes_that_ended_before_the_storm():
    onset = pd.Timestamp("2003-10-29T06:00:00Z")
    ends = onset + pd.to_timedelta([-5, -4, -3, -2, 1, 2], unit="h")
    segments = pd.DataFrame(
        {
            "band": "low",
            "complete": True,
            "end_utc": ends,
            "direction": ["ascending", "descending"] * 3,
            "target_mean": [0.1, 1.0, 0.3, 2.0, 50.0, 60.0],
        }
    )
    level = prestorm_level(segments, onset)
    assert level == {"ascending": pytest.approx(0.2), "descending": pytest.approx(1.5)}
    assert np.isnan(prestorm_level(segments, ends[1])["ascending"])  # one pass is too few


def test_a_cluster_keeps_the_level_from_before_its_first_storm():
    t0 = pd.to_datetime(["2003-10-29", "2003-10-29", "2003-11-01", "2003-11-01"], utc=True)
    rows = pd.DataFrame(
        {
            "t0_utc": t0[[2, 0, 1, 3]],
            "satellite": "CHAMP",
            "group": 7,
            "target_direction": ["ascending", "ascending", "descending", "descending"],
            "base_same_sector": [9.0, 0.1, 0.2, 9.0],
            "base_other_sector": [9.0, 0.2, 0.1, 9.0],
        }
    )
    out = cluster_prestorm_level(rows)
    assert out["base_same_sector"].tolist() == [0.1, 0.1, 0.2, 0.2]
    assert out["base_other_sector"].tolist() == [0.2, 0.2, 0.1, 0.1]


# ------------------------------------------------- one model per satellite


def test_satellites_have_their_own_models_on_common_folds(design, fitted):
    for satellite, rows in design.groupby("satellite").indices.items():
        part = design.iloc[rows].reset_index(drop=True)
        alone = cross_validate(part, [LADDER["M"]], SMALL, fold=fitted.fold[rows])
        assert fitted.alphas[alpha_key("M", satellite)] == alone.alphas["M"]
        np.testing.assert_allclose(fitted.predictions["M"].iloc[rows], alone.predictions["M"])
    folds = pd.Series(fitted.fold).groupby(design[GROUP].to_numpy()).nunique()
    assert (folds == 1).all()  # both satellites of a storm are held out together


def test_a_cluster_counts_its_satellites_equally(design, fitted):
    few = np.ones(len(design), dtype=bool)
    few[design.index[design["satellite"] == "GRACE-A"][::2]] = False  # half the GRACE-A rows
    kept, predictions = design[few].reset_index(drop=True), fitted.predictions[few]
    predictions = predictions.reset_index(drop=True)
    losses = per_storm_losses(kept, predictions, ["M"], by_satellite=True)
    squares = (kept["target_value"] - predictions["M"]) ** 2
    by_hand = squares.groupby([kept[GROUP], kept["satellite"]]).mean().groupby(level=0).mean()
    np.testing.assert_allclose(losses["M"], by_hand)


# ------------------------------------------------- whole-storm permutation


def test_fast_refit_equals_cross_validation_on_the_exchanged_design(design, fitted):
    series = PolarSeries.of(design)
    order = series.donors(np.random.default_rng(1))
    assert not np.array_equal(order, np.arange(len(order)))
    fast = refit_losses(design, series, [partial(series.rows, order)], fitted, SMALL, "M")[0]
    moved = design.copy()
    moved[polar_columns(design)] = series.rows(order, np.arange(len(design)))
    slow = cross_validate_by_satellite(
        moved, [LADDER["M"]], SMALL, fold=fitted.fold, fixed_alphas=fitted.alphas
    )
    expected = per_storm_losses(moved, slow.predictions, ["M"], by_satellite=True)["M"]
    np.testing.assert_allclose(fast.mean(axis=0), expected, rtol=1e-7)


def test_an_exchange_moves_whole_series_inside_a_class(design):
    series = PolarSeries.of(design)
    order = series.donors(np.random.default_rng(3))
    assert sorted(order) == list(range(len(order)))
    assert (series.strata[order] == series.strata).all()
    column = polar_columns(design)[0]
    exchanged = pd.DataFrame(series.rows(order, np.arange(len(design))))[0]
    storm = design[GROUP].iloc[0]
    donor = series.clusters[order[0]]
    rows = (design[GROUP] == storm) & (design["satellite"] == "CHAMP")
    source = (design[GROUP] == donor) & (design["satellite"] == "CHAMP")
    np.testing.assert_allclose(exchanged[rows], design.loc[source, column])


def test_row_level_null_is_too_narrow_for_autocorrelated_passes(design, fitted):
    def null_sd(unit: str) -> float:
        test = replace(SMALL.test, permutation_unit=unit, permutation_strata=("lead_bin",))
        result = permutation_test(design, fitted, replace(SMALL, test=test), n_resamples=19)
        assert result.unit == unit
        return float(result.null.std(ddof=1))

    assert null_sd("storm") > 3.0 * null_sd("row")


def test_clusters_without_a_partner_are_counted(design, fitted):
    alone = design.copy()
    alone.loc[alone[GROUP] == 0, "intensity"] = "a class of its own"
    result = permutation_test(alone, fitted, SMALL, n_resamples=5)
    assert result.n_fixed >= 1 and f"partner: {result.n_fixed}" in result.line()


# ------------------------------------------------------------ pool rules


def test_pool_applies_the_rules_in_order(design):
    data = design.copy()
    data["intensity"] = np.where(data[GROUP] == 0, "weak", "strong")
    coverage = dense_coverage(data, seed=0).assign(days_found=6)
    coverage.loc[(coverage[GROUP] == 1) & (coverage["satellite"] == "CHAMP"), "days_found"] = 4
    data.loc[data[GROUP] == 2, "drv_em_valid_6h"] = 0.0
    gap = (data[GROUP] == 3) & (data["satellite"] == "CHAMP")
    data.loc[data.index[gap][10:], "drv_em_valid_6h"] = np.nan
    first = pd.Timestamp(coverage.loc[coverage[GROUP] == 4, "start"].iloc[0])
    rules = PoolRules(min_rows=20, excluded_years={"GRACE-A": (first.year, first.year)})
    pool = select_pool(data, coverage, replace(SMALL, pool=rules))
    assert 0 not in set(pool.design[GROUP])  # class
    pairs = set(zip(pool.design["satellite"], pool.design[GROUP], strict=True))
    assert ("CHAMP", 1) not in pairs  # 4 of 6 days is below 70 %
    assert 2 not in set(pool.design[GROUP]) and 2 in set(pool.without_drivers[GROUP])
    assert ("CHAMP", 3) not in pairs  # ten rows left, twenty needed
    assert ("GRACE-A", 4) not in pairs and ("CHAMP", 4) in pairs  # excluded year
    assert pool.funnel["rows"].is_monotonic_decreasing
    assert pool.funnel["rows"].iloc[-1] == len(pool.design)
    assert pool.funnel[["moderate", "strong"]].iloc[-1].sum() == pool.n_clusters


# --------------------------------------------------------- decision rule


def _losses(gain: float, spread: float, n: int = 40) -> pd.DataFrame:
    rng = np.random.default_rng(0)
    share = gain + spread * rng.normal(size=n)
    table = pd.DataFrame({"n_samples": 100, "B3": 1.0, "M": (1.0 - share) ** 2}, index=range(n))
    return table.assign(B3m=table["B3"], Mm=table["M"])


def _null(p_small: bool) -> PermutationResult:
    null = np.full(99, -1.0 if p_small else 1.0)
    return PermutationResult("B3", "M", 0.05, null, 99, 0, True, "storm")


@pytest.mark.parametrize(
    ("gain", "spread", "p_small", "outcome"),
    [
        (0.06, 0.05, True, "supported"),
        (0.06, 0.05, False, "inconclusive"),  # the permutation test alone stops it
        (0.02, 0.01, True, "no effect of that size"),  # real but below the 3 % that count
        (0.02, 0.15, True, "inconclusive"),  # wide interval: not a null result
    ],
)
def test_decision_rule(gain, spread, p_small, outcome):
    null = _null(p_small)
    decision = decide(
        _losses(gain, spread), SMALL, permutation=null, specificity={("B3m", "Mm"): null}
    )
    assert decision.h1.outcome == outcome
    assert decision.h1b_supported == (outcome == "supported")
    assert ("H1 and H1b supported" in decision.reading()) == (outcome == "supported")


def test_h1_without_h1b_reads_as_one_more_measurement():
    losses = _losses(0.06, 0.05)
    nothing = decide(losses.assign(Mm=1.0), SMALL, permutation=_null(True))
    assert nothing.h1.outcome == "supported" and not nothing.h1b_supported
    assert nothing.reading().endswith("smaller than 3%.")
    wide = decide(losses.assign(Mm=_losses(0.02, 0.15)["M"]), SMALL, permutation=_null(True))
    assert [c.outcome for c in wide.h1b] == ["inconclusive"]
    assert wide.reading().endswith("smaller than 3% or uncertain.")  # section C, second case


# ----------------------------------------------------------- whole chain


def test_analysis_runs_from_rows_to_report():
    world = replace(WORLD, n_storms=26, gap_share=0.4)
    data = dense_design(world, seed=8)
    storms = data.groupby(GROUP)["target_value"].max()
    result = analyse(
        data, dense_coverage(data, seed=2), SMALL, severity=-storms, pilot_clusters=[0, 2, 4]
    )
    assert result.decision.h1.outcome == "supported"
    subsets = result.tables["subsets"].set_index("subset")["comparison"]
    assert list(dict.fromkeys(subsets.index))[:2] == [
        "primary pool",
        "clusters the pilot never saw",
    ]
    for label in set(subsets.index):  # both questions, also where only new storms count
        assert list(subsets[label]) == ["M vs B3", "Mm vs B3m"]
    assert "outcome" not in result.tables["subsets"].columns
    assert set(result.tables["satellites"]["satellite"]) == {"CHAMP", "GRACE-A"}
    edges = [float(b.split("-")[0]) for b in result.tables["lead"]["lead_bin"]]
    assert edges == sorted(edges) and edges[0] == 60.0
    text = main_report(result, title="Rehearsal")
    assert f"| B3 | {len(result.pool.design)} |" in text  # a count, without decimals
    for heading in ("Decision", "Pool, rule by rule", "Each satellite alone", "storm strength"):
        assert heading in text
    assert "Leaving out any one storm" in text
    numbers = headline_numbers(result)
    assert numbers["clusters"] == len(result.run.per_storm)
    assert set(result.decision.table()["rows"]) == {len(result.pool.design)}
    assert numbers["h1_rmse_reduction_percent"] == round(100 * result.decision.h1.reduction, 2)
    (control,) = result.decision.h1b
    assert numbers["h1b_ci_low_percent"] == round(100 * control.ci_low, 2)
    assert numbers["h1b_outcome"] == control.outcome


def test_matched_control_tells_a_polar_signal_from_more_measurements():
    """Both bands see the same signal: M beats B3t, yet nothing is specific to the pole."""
    config = replace(
        SMALL,
        ladder=("B3", "B3t", "B3m", "M", "Mm"),
        cv=replace(SMALL.cv, satellite_models="pooled"),
    )
    gains = {}
    for label, share in (("polar only", 0.0), ("both bands", 1.0)):
        world = DenseConfig(n_storms=40, passes=60, polar_gain=0.5, mid_share=share)
        data = dense_design(world, seed=5)
        cv = cross_validate(data, [LADDER[n] for n in config.ladder], config)
        loss = per_storm_losses(data, cv.predictions).mean(numeric_only=True)
        gains[label] = {
            pair: 1.0 - np.sqrt(loss[pair[1]] / loss[pair[0]])
            for pair in (("B3t", "M"), ("B3m", "Mm"))
        }
    assert gains["polar only"]["B3m", "Mm"] > 0.03
    assert gains["both bands"]["B3t", "M"] > 0.03  # version 1 would accept H1b here
    assert abs(gains["both bands"]["B3m", "Mm"]) < 0.01


def test_leave_one_out_finds_the_storm_that_carries_the_gain():
    losses = pd.DataFrame({"n_samples": 1, "B3": 1.0, "M": 1.0}, index=[3, 5, 8, 9])
    losses.loc[8] = [1, 13.0, 1.0]  # by hand: 1 - sqrt(4/16) = 1/2 with it, 0 without
    without = leave_one_out(losses, reference="B3", candidate="M")
    assert without[8] == pytest.approx(0.0)
    assert without[3] == pytest.approx(1.0 - np.sqrt(3.0 / 15.0))


def test_severity_trend_ranks_relative_gain():
    strength = -np.arange(1.0, 31.0) * 10.0
    share = 0.01 * np.arange(1, 31)
    losses = pd.DataFrame({"B3": 1.0, "M": (1.0 - share) ** 2}, index=range(30))
    table = severity_trend(
        losses,
        pd.Series(strength, index=range(30)),
        reference="B3",
        candidate="M",
        n_permutations=199,
        seed=1,
    ).set_index("quantity")
    row = table.loc["relative gain of the storm"]
    assert row["spearman_with_strength"] == pytest.approx(1.0) and row["p_two_sided"] <= 0.01


# ----------------------------------------------------- registration guard


def _git(root: Path, *args: str) -> None:
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.org"]
    subprocess.run(["git", "-C", str(root), *identity, *args], check=True, capture_output=True)


def test_confirmatory_run_needs_the_tag_and_a_clean_tree(tmp_path: Path):
    config = replace(SMALL, required_tag="on-kayit-v2")
    _git(tmp_path, "init", "-q")
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "first")
    with pytest.raises(NotRegistered, match="does not carry the tag"):
        confirm_registration(tmp_path, config)
    _git(tmp_path, "tag", "on-kayit-v2")
    assert len(confirm_registration(tmp_path, config)) == 40
    (tmp_path / "a.txt").write_text("b", encoding="utf-8")
    with pytest.raises(NotRegistered, match="has changes"):
        confirm_registration(tmp_path, config)
    with pytest.raises(NotRegistered, match="names no required_tag"):
        confirm_registration(tmp_path, SMALL)


def test_a_feature_outside_layer_a_stops_the_run(design):
    leaky = design.assign(drv_kp_current_3h=1.0)
    check_layer_a(design, SMALL)
    with pytest.raises(NotRegistered, match="drv_kp_current_3h"):
        check_layer_a(leaky, SMALL)


def test_pilot_clusters_are_found_by_time_not_by_number():
    storms = pd.DataFrame(
        {
            "disturbance_utc": pd.to_datetime(["2001-10-21", "2003-10-29", "2003-10-30"], utc=True),
            "cluster": [5, 9, 9],
        }
    )
    assert clusters_of(storms, [pd.Timestamp("2003-10-30", tz="UTC")]) == [9]
