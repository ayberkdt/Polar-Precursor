"""The tests behind the claims of the research lines: run them with ``ykn test``.

These claims stand beside the functions (``required_claims`` in the decorator), those of the main
analysis in ``claims/``, because its code does not change before the registered run. The rest is as
in ``test_ykn_claims.py``: expected values come from a second route to the same number, and YKN
stops counting a result when the code behind it changes.
"""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("ykn", reason="needs YKN (Python 3.11 or newer)")

from ykn.evidence.pytest_plugin import observe_scenario

from mars_thermosphere.clock import sun_from_mars
from mars_thermosphere.design import build_design
from mars_thermosphere.worlds import made_passes
from measurement_reach.covariance import (
    NAMES,
    Reach,
    measured_covariance,
    score,
    shared_covariance,
)
from measurement_reach.places import Places, solar_direction
from measurement_reach.value import forecast_ahead
from measurement_reach.worlds import made_events
from measurement_value.bench import Settings, block_folds, checked, forecast_blocks
from measurement_value.steps import Source, Step
from polar_precursor.validation.crossval import cross_validate

LAW = Reach(0.03, 60.0, 0.02, 4.0, 40.0, 0.006, 0.003, 0.004)


@pytest.mark.ykn_claim("mars_thermosphere.clock.sun_from_mars#main")
@pytest.mark.parametrize("years", ["1996-2009", "2010-2029"])
def test_mars_season(years):
    observe_scenario(years=years)
    table = pd.read_csv(Path(__file__).parent / "fixtures/mars_sun_erfa.csv")
    times = pd.DatetimeIndex(pd.to_datetime(table["time_utc"], utc=True))
    first, last = map(int, years.split("-"))
    chosen = (times.year >= first) & (times.year <= last)
    assert chosen.sum() >= 20
    sun = sun_from_mars(times[chosen])
    # second route: ERFA's plan94 and the spin axis of Mars (research/02_mars_next_pass/kanit)
    off = (sun.ls_deg - table["ls_deg"].to_numpy()[chosen] + 180.0) % 360.0 - 180.0
    assert np.abs(off).max() < 0.007
    assert np.abs(sun.distance_au - table["distance_au"].to_numpy()[chosen]).max() < 3e-4


@pytest.mark.ykn_claim("mars_thermosphere.design.build_design#causal")
@pytest.mark.parametrize("lead", ["next pass", "1 sol", "3 sols", "10 sols", "30 sols"])
def test_mars_design_is_causal(lead):
    observe_scenario(lead=lead)
    passes, dust = made_passes(3, sols=200.0)
    design = build_design(passes, dust=dust)
    when = design["t0_utc"].iloc[len(design) // 3]
    spoiled, later_dust = passes.copy(), dust.copy()
    spoiled.loc[passes.index >= when, ["ln_density", "euv_170_220", "scatter"]] = [7.0, 9.0, 0.01]
    later_dust[dust.index + pd.Timedelta(1, unit="D") > when] = 99.0
    again = build_design(spoiled, dust=later_dust)
    known = [c for c in design if str(c).startswith(("own_", "wave_", "sun_", "dust_", "last_"))]
    # by comparison: the same rows on altered data
    rows = [d[(d["t0_utc"] <= when) & (d["lead_bin"] == lead)][known] for d in (design, again)]
    assert len(rows[0]) > 50
    pd.testing.assert_frame_equal(*(r.reset_index(drop=True) for r in rows))


@pytest.mark.ykn_claim("measurement_value.bench.forecast_blocks#main")
@pytest.mark.parametrize("case", ["own targets", "second engine"])
def test_blocks_are_forecast_by_others(case):
    observe_scenario(case=case)
    rng = np.random.default_rng(8)
    x, z = rng.normal(size=(2, 800))
    design = checked(
        pd.DataFrame(
            {
                "group": np.repeat(np.arange(20), 40),
                "t0_utc": pd.date_range("2020-01-01", periods=800, freq="h", tz="UTC"),
                "lead_bin": "near",
                "target_value": x + 0.5 * z + rng.normal(size=800),
                "a_1": x,
                "b_1": z,
            }
        )
    )
    less = Step("less", (Source("a", ("a_",), "before"),))
    more = Step("more", (*less.sources, Source("b", ("b_",), "before")))
    settings = Settings(outer_folds=5, inner_folds=3, resamples=100)
    found = forecast_blocks(design, [less, more], settings)
    if case == "own targets":
        mine = (design["group"] == 4).to_numpy()
        other = design.assign(target_value=design["target_value"].where(~mine, 1e3))
        # by comparison: the same block after its own targets were replaced
        again = forecast_blocks(other, [less, more], settings)
        pd.testing.assert_frame_equal(found[mine], again[mine])
    else:
        fold = design["group"].map(block_folds(design, 5)).to_numpy()
        # second route: the engine that fits row by row
        plain = cross_validate(design, [less, more], settings.engine(["less", "more"]), fold=fold)
        np.testing.assert_allclose(found, plain.predictions, rtol=1e-8)


@pytest.mark.ykn_claim("measurement_reach.covariance.score#gradient")
@pytest.mark.parametrize("number", NAMES)
def test_gradient_of_the_likelihood(number):
    observe_scenario(number=number)
    event = made_events(6, LAW, n_events=1, hours=9.0)[0]
    step = 1e-5
    start = float(np.log(asdict(LAW)[number])) + 0.2
    here = LAW.changed([number], np.array([start]))
    up, down = (LAW.changed([number], np.array([start + d])) for d in (step, -step))
    # second route: the difference quotient of the likelihood itself
    slope = (score(up, event)[0] - score(down, event)[0]) / (2 * step)
    assert score(here, event, [number])[1][0] == pytest.approx(slope, rel=1e-5, abs=1e-5)


@pytest.mark.ykn_claim("measurement_reach.value.forecast_ahead#main")
@pytest.mark.parametrize("lead", [0, 2, 6])
def test_forecast_from_what_was_known(lead):
    observe_scenario(lead_h=lead)
    event = made_events(7, LAW, n_events=1, hours=12.0)[0]
    hours = np.array([7.0, 9.5, 11.9])
    where = solar_direction(np.array([5.0, -40.0, 70.0]), np.array([3.0, 14.0, 21.0]))
    target = Places(hours, where, np.full(3, -1))
    found = forecast_ahead(LAW, event.places, event.value, target, lead)
    late = np.where(event.places.hours > hours.max() - lead, 99.0, event.value)
    again = forecast_ahead(LAW, event.places, late, target, lead)
    np.testing.assert_allclose(again.mean, found.mean)
    for k, hour in enumerate(hours):
        known = event.places.hours <= hour - lead
        seen, alone = event.places.pick(known), target.pick(np.array([k]))
        # second route: the normal equations of each target alone
        cross = shared_covariance(LAW, seen, alone)[:, 0]
        weight = np.linalg.solve(measured_covariance(LAW, seen), cross)
        assert found.mean[k] == pytest.approx(float(weight @ event.value[known]))
        assert found.variance[k] == pytest.approx(LAW.shared() - float(weight @ cross))
