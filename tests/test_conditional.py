"""The exchange that leaves the polar block tied to what the baseline knows."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from polar_precursor.config import CrossValidation, ExperimentConfig, PoolRules, PrimaryTest
from polar_precursor.design.ladder import GROUP, polar_columns, step
from polar_precursor.statistics.conditional import expected_polar
from polar_precursor.statistics.exchange import StormExchange
from polar_precursor.statistics.permutation import PolarSeries, permutation_test, refit_losses
from polar_precursor.synthetic import DenseConfig, dense_design
from polar_precursor.validation.moments import fast_cross_validate

CONFIG = ExperimentConfig(
    name="conditional",
    ladder=("B3", "M"),
    cv=CrossValidation(outer_folds=4, inner_folds=3, satellite_models="separate"),
    pool=PoolRules(min_rows=1),
    test=PrimaryTest(permutation_unit="conditional", permutation_resamples=99),
)
WORLD = DenseConfig(n_storms=16, passes=40, satellites=("CHAMP", "GRACE-A"), gap_share=0.3)


@pytest.fixture(scope="module")
def design() -> pd.DataFrame:
    table = dense_design(WORLD, seed=2)
    issue = table.groupby(["satellite", GROUP, "t0_utc"]).ngroup().to_numpy()
    lost = np.random.default_rng(0).random(issue.max() + 1) < 0.05
    table.loc[lost[issue], "polar_north_lag2"] = np.nan  # a missing pass, at every lead time
    return table


def test_expectation_and_remainder_give_the_block_back(design):
    fold = fast_cross_validate(design, [step("B3")], CONFIG).fold
    expected = expected_polar(design, CONFIG, reference="B3", fold=fold)
    columns = polar_columns(design)
    rest = expected.remainder(design)[columns].to_numpy()
    np.testing.assert_allclose(rest + expected.values, design[columns].to_numpy(), atol=1e-12)
    assert np.isfinite(expected.values).all()  # also where the pass itself is missing
    same = pd.DataFrame(expected.values).groupby(
        [design["satellite"], design[GROUP], design["t0_utc"]]
    )
    assert (same.nunique() == 1).all().all()  # a polar pass cannot know the lead time


def test_a_storm_is_not_used_for_its_own_expectation(design):
    fold = fast_cross_validate(design, [step("B3")], CONFIG).fold
    before = expected_polar(design, CONFIG, reference="B3", fold=fold).values
    mine = (design[GROUP] == 5).to_numpy()
    altered = design.copy()
    altered.loc[mine, polar_columns(design)] += 7.0
    after = expected_polar(altered, CONFIG, reference="B3", fold=fold).values
    np.testing.assert_allclose(after[mine], before[mine])
    others = ~mine & (fold != fold[mine][0])
    assert np.abs(after[others] - before[others]).max() > 0.01  # the others do learn from it


def test_drivers_explain_a_polar_cap_that_only_follows_them():
    shares = {}
    for label, own in (("follows", 0.0), ("has a life of its own", 0.4)):
        table = dense_design(replace(WORLD, polar_sd=own, level_sd=0.02), seed=4)
        fold = fast_cross_validate(table, [step("B3")], CONFIG).fold
        shares[label] = expected_polar(table, CONFIG, reference="B3", fold=fold).explained
    assert shares["follows"] > 0.8 > 0.5 > shares["has a life of its own"]


def test_the_conditional_exchange_repeats_the_row_wise_refit(design):
    result = fast_cross_validate(design, [step("M")], CONFIG)
    expected = expected_polar(design, CONFIG, reference="B3", fold=result.fold)
    rest = PolarSeries.of(expected.remainder(design))
    rng = np.random.default_rng(1)
    orders = [np.arange(len(rest.clusters)), *(rest.donors(rng) for _ in range(3))]
    draws = [lambda rows, o=order: expected.values[rows] + rest.rows(o, rows) for order in orders]
    plain = refit_losses(design, rest, draws, result, CONFIG, "M")
    exchange = StormExchange(
        design,
        spec=step("M"),
        cluster=rest.cluster,
        satellite=rest.satellite,
        step=rest.step,
        values=rest.values,
        strata=rest.strata,
        cv_result=result,
        config=CONFIG,
        stays=expected.values,
    )
    np.testing.assert_allclose(np.stack([exchange.losses(o) for o in orders]), plain, rtol=1e-6)


def test_it_finds_a_signal_and_nothing_where_there_is_none():
    p = {}
    for label, gain in (("signal", 0.5), ("none", 0.0)):
        # no L1 gaps: where the drivers are missing, polar passes do tell something about them
        table = dense_design(replace(WORLD, polar_gain=gain, gap_share=0.0), seed=2)
        result = fast_cross_validate(table, [step("B3"), step("M")], CONFIG)
        found = permutation_test(table, result, CONFIG)
        assert found.unit == "conditional" and 0.0 < found.explained < 1.0
        assert "unexpected part" in found.line()
        p[label] = found.p_value
    assert p["signal"] == 0.01 and p["none"] > 0.05
