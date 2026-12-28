"""The fast implementations against the plain ones: same folds, penalties, losses, forecasts."""

from __future__ import annotations

from dataclasses import replace
from functools import partial

import numpy as np
import pandas as pd
import pytest

from polar_precursor.config import CrossValidation, ExperimentConfig, PoolRules
from polar_precursor.design.ladder import LADDER, step
from polar_precursor.metrics.scores import per_storm_losses
from polar_precursor.statistics.exchange import StormExchange
from polar_precursor.statistics.permutation import PolarSeries, refit_losses
from polar_precursor.synthetic import DenseConfig, dense_design
from polar_precursor.validation.crossval import cross_validate, cross_validate_by_satellite
from polar_precursor.validation.moments import (
    MomentTable,
    assert_engines_agree,
    fast_cross_validate,
    moment_cross_validate,
)

CONFIG = ExperimentConfig(
    name="engines",
    ladder=("B3", "M"),
    cv=CrossValidation(outer_folds=4, inner_folds=3, satellite_models="separate"),
    pool=PoolRules(min_rows=1),
)
STEPS = ("B0", "B1", "D", "B3", "M", "Mm")


@pytest.fixture(scope="module")
def design() -> pd.DataFrame:
    """Two satellites, one of them missing in some storms, with gaps in both kinds of column."""
    world = DenseConfig(
        n_storms=14, passes=30, polar_gain=0.4, satellites=("CHAMP", "GRACE-A"), gap_share=0.5
    )
    table = dense_design(world, seed=5)
    table = table[~((table["satellite"] == "GRACE-A") & (table["group"] % 4 == 0))]
    table = table.reset_index(drop=True)
    rng = np.random.default_rng(0)
    issue = table.groupby(["satellite", "group", "t0_utc"]).ngroup().to_numpy()
    lost = rng.random(issue.max() + 1) < 0.05  # a missing pass is missing at every lead time
    table.loc[lost[issue], "polar_north_lag2"] = np.nan
    table["low_lag4"] = 1.0  # a constant column has no scale
    return table


@pytest.mark.parametrize("models", ["separate", "pooled"])
def test_both_cross_validations_give_the_same_forecasts(design, models):
    config = replace(CONFIG, cv=replace(CONFIG.cv, satellite_models=models))
    specs = [step(name) for name in STEPS]
    plain = cross_validate_by_satellite if models == "separate" else cross_validate
    slow, fast = plain(design, specs, config), fast_cross_validate(design, specs, config)
    np.testing.assert_array_equal(slow.fold, fast.fold)
    for key, values in fast.alphas.items():
        np.testing.assert_array_equal(values, slow.alphas[key])
    pd.testing.assert_frame_equal(slow.predictions, fast.predictions, rtol=1e-8)
    losses = per_storm_losses(design, slow.predictions, by_satellite=models == "separate")
    moments = moment_cross_validate(design, specs, config)
    again = moments.per_storm(by_satellite=models == "separate")
    for name in ("D", "B3", "M", "Mm"):
        np.testing.assert_allclose(again[name], losses[name], rtol=1e-8)
    assert list(again["n_samples"]) == list(losses["n_samples"])
    assert assert_engines_agree(design, slow, losses, specs, config) < 1e-8


def test_a_forecast_time_with_two_polar_histories_is_refused(design):
    """The mark of a storm read twice: the same forecast, once with a shorter history."""
    again = design.head(1).assign(polar_north_lag1=np.nan)
    with pytest.raises(ValueError, match="rows of one forecast time"):
        PolarSeries.of(pd.concat([design, again], ignore_index=True))


def test_a_disagreement_is_not_passed_over(design):
    specs = [LADDER["B3"]]
    result = fast_cross_validate(design, specs, CONFIG)
    losses = per_storm_losses(design, result.predictions, by_satellite=True)
    losses["B3"] *= 1.001
    with pytest.raises(RuntimeError, match="disagree"):
        assert_engines_agree(design, result, losses, specs, CONFIG)


def test_moments_add_up_over_storms(design):
    table = MomentTable.of(design, ["low_lag1", "polar_north_lag2"])
    everything = table.moments.total(np.arange(len(table.cell_cluster)))
    values = design[["low_lag1", "polar_north_lag2"]].to_numpy()
    present = np.isfinite(values)
    filled = np.where(present, values, 0.0)
    np.testing.assert_allclose(everything.xx, filled.T @ filled)
    np.testing.assert_allclose(everything.xv, filled.T @ present)
    np.testing.assert_allclose(everything.vv, present.T.astype(float) @ present)


@pytest.mark.parametrize("candidate", ["M", "Mm"])
@pytest.mark.parametrize("models", ["separate", "pooled"])
def test_the_fast_exchange_repeats_the_row_wise_refit(design, candidate, models):
    config = replace(CONFIG, cv=replace(CONFIG.cv, satellite_models=models))
    result = fast_cross_validate(design, [step(candidate)], config)
    series = PolarSeries.of(design)
    rng = np.random.default_rng(1)
    orders = [np.arange(len(series.clusters)), *(series.donors(rng) for _ in range(3))]
    assert any((order != orders[0]).any() for order in orders)
    draws = [partial(series.rows, order) for order in orders]
    plain = refit_losses(design, series, draws, result, config, candidate)
    exchange = StormExchange(
        design,
        spec=step(candidate),
        cluster=series.cluster,
        satellite=series.satellite,
        step=series.step,
        values=series.values,
        strata=series.strata,
        cv_result=result,
        config=config,
    )
    fast = np.stack([exchange.losses(order) for order in orders])
    np.testing.assert_allclose(fast, plain, rtol=1e-6)
