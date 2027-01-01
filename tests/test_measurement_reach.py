"""Reach of a measurement: geometry and algebra by hand, what was built in is found, no future."""

from __future__ import annotations

from dataclasses import asdict, replace

import numpy as np
import pandas as pd
import pytest

from measurement_reach.covariance import NAMES, Reach, measured_covariance, score, shared_covariance
from measurement_reach.figure import draw, likeness
from measurement_reach.fit import Fitted, fit_reach, ratio
from measurement_reach.line import ALIKE, against, check, held_out, run_line
from measurement_reach.places import Event, Places, angle_between, arcs, event, solar_direction
from measurement_reach.prepare import centred, event_of, halves, surprise
from measurement_reach.value import (
    best_possible,
    delay_worth,
    forecast_ahead,
    one_measurement,
    plane_chart,
    polar_track,
    together,
)
from measurement_reach.worlds import made_events

LAW = Reach(0.03, 60.0, 0.02, 4.0, 40.0, 0.006, 0.003, 0.004)


def spot(hours: float, latitude: float, local: float, satellite: int = 0) -> Places:
    where = solar_direction(np.array([latitude]), np.array([local]))
    return Places(np.array([hours]), where, np.array([satellite]))


# ---------------------------------------------------------------------- geometry


def test_angles_by_hand():
    places = solar_direction(np.array([0.0, 0.0, 60.0, 60.0, 90.0]), np.array([3, 15, 0, 12, 7.0]))
    angle = angle_between(places, places)
    assert angle[0, 1] == pytest.approx(180.0)
    assert angle[2, 3] == pytest.approx(60.0)  # over the pole, not around it
    assert angle[4] == pytest.approx([90.0, 90.0, 30.0, 30.0, 0.0])
    close = solar_direction(np.array([10.0, 10.0 + 1e-6]), np.array([5.0, 5.0]))
    assert angle_between(close, close)[0, 1] == pytest.approx(1e-6, rel=1e-6)


def track(hours: float = 3.1, value: float = 0.0) -> pd.DataFrame:
    """A satellite over the poles, one sample in ten seconds, northward at 9 h local time."""
    times = pd.date_range("2003-10-29", periods=int(hours * 360), freq="10s", tz="UTC")
    along = (np.arange(len(times)) * 10.0 / (1.55 * 3600.0) * 360.0 - 90.0) % 360.0
    north = (along < 90.0) | (along > 270.0)
    return pd.DataFrame(
        {
            "latitude_deg": np.degrees(np.arcsin(np.sin(np.radians(along)))),
            "local_time_h": np.where(north, 9.0, 21.0),
            "value": value,
        },
        index=times.rename("time_utc"),
    )


def test_arcs_are_thirty_degrees_of_one_direction():
    flown = track(1.55)
    flown["value"] = flown["latitude_deg"] / 30.0
    table = arcs(flown)
    assert len(table) == 12
    latitude = np.degrees(np.arcsin(table["z"]))
    assert latitude.tolist()[:6] == pytest.approx([-75, -45, -15, 15, 45, 75], abs=1.0)
    assert table["value"].tolist()[:6] == pytest.approx([-2.5, -1.5, -0.5, 0.5, 1.5, 2.5], abs=0.03)
    assert (table[["x", "y", "z"]] ** 2).sum(axis=1).tolist() == pytest.approx([1.0] * 12)
    assert table["time_utc"].is_monotonic_increasing
    holes = flown.copy()
    holes.iloc[100:140, 2] = np.nan  # 400 seconds: the record ends and begins again
    assert len(arcs(holes)) in (12, 13) and np.isfinite(arcs(holes)["value"]).all()
    assert len(arcs(flown.iloc[:2])) == 0  # two samples are not an arc


def test_an_event_mixes_satellites_in_the_order_of_time():
    north, south = halves(track(3.1, 0.2))
    for half, hour in ((north, 9.0), (south, 21.0)):  # at the pole itself either will do
        assert set(half.loc[half["latitude_deg"].abs() < 89.0, "local_time_h"]) == {hour}
    start = pd.Timestamp("2003-10-29", tz="UTC")
    both = event_of([north, south], start)
    assert (np.diff(both.places.hours) >= 0).all() and set(both.places.satellite) == {0, 1}
    low = event_of([north, south], start, below_deg=60.0)
    assert len(low.value) == len(both.value) * 2 // 3
    assert np.abs(low.places.direction[:, 2]).max() < np.sin(np.radians(60.0))
    events, mean = centred([both, Event(both.places, both.value + 1.0)])
    assert mean == pytest.approx(0.7)
    assert events[1].value == pytest.approx(0.5) and events[0].value == pytest.approx(-0.5)
    with pytest.raises(ValueError, match="order of time"):
        Places(np.array([1.0, 0.0]), np.eye(3)[:2], np.array([0, 0]))
    with pytest.raises(ValueError, match="finite"):
        Event(both.places, np.full(len(both.value), np.nan))


def test_the_surprise_leaves_out_what_is_flagged():
    class Flat:
        name = label = "flat"

        def density(self, times, latitude_deg, longitude_deg, altitude_m, *, known_at=None):
            return np.full(len(times), 2e-12)

    times = pd.date_range("2003-10-29", periods=5, freq="10s", tz="UTC")
    product = pd.DataFrame(
        {
            "altitude_m": 4e5,
            "longitude_deg": 0.0,
            "latitude_deg": np.arange(5.0),
            "local_solar_time_h": 9.0,
            "density_kg_m3": [2e-12, 4e-12, 2e-12, np.nan, 1e-12],
            "validity_flag": pd.array([0, 0, 1, 0, pd.NA], dtype="Int8"),
        },
        index=times,
    )
    found = surprise(product, Flat())
    assert found["latitude_deg"].tolist() == [0.0, 1.0]
    assert found["value"].tolist() == pytest.approx([0.0, np.log(2.0)])


# ----------------------------------------------------------------------- algebra


def test_the_covariance_by_hand():
    a, b = spot(0.0, 0.0, 6.0), spot(2.0, 0.0, 8.0, satellite=1)  # 2 hours, 30 degrees
    expected = 0.03 * np.exp(-2 / 60) + (0.02 * np.exp(-0.5) + 0.006) * np.exp(-0.75)
    assert shared_covariance(LAW, a, b)[0, 0] == pytest.approx(expected)
    both = measured_covariance(LAW, together([a, b]))
    assert both[0, 1] == pytest.approx(expected)
    assert both[0, 0] == pytest.approx(0.03 + 0.02 + 0.006 + 0.003 + 0.004)
    own = measured_covariance(LAW, together([a, replace(b, satellite=np.array([0]))]))
    assert own[0, 1] == pytest.approx(expected + 0.003)
    assert LAW.shared() == pytest.approx(0.056)
    with pytest.raises(ValueError, match="noise cannot be 0"):
        replace(LAW, noise=0.0)


def test_the_gradient_is_the_slope_of_the_likelihood():
    one = made_events(3, LAW, n_events=1, hours=9.0)[0]
    at = np.log([asdict(LAW)[name] for name in NAMES]) + 0.3
    _, gradient, information = score(LAW.changed(NAMES, at), one)
    step = 1e-5
    slope = [
        (score(LAW.changed(NAMES, at + e), one)[0] - score(LAW.changed(NAMES, at - e), one)[0])
        / (2 * step)
        for e in step * np.eye(len(NAMES))
    ]
    assert gradient == pytest.approx(slope, rel=1e-6, abs=1e-6)
    assert np.linalg.eigvalsh(information).min() > 0.0
    value = score(LAW, one)[0]
    total = measured_covariance(LAW, one.places)
    by_hand = -0.5 * one.value @ np.linalg.solve(total, one.value)
    by_hand -= 0.5 * np.linalg.slogdet(2 * np.pi * total)[1]
    assert value == pytest.approx(by_hand)


def test_forecasts_use_only_what_was_measured_early_enough():
    one = made_events(4, LAW, n_events=1, hours=8.0)[0]
    target = together([spot(h, 10.0, 15.0, satellite=-1) for h in (1.0, 4.0, 7.5)])
    found = forecast_ahead(LAW, one.places, one.value, target, lead_h=1.5)
    for k, hour in enumerate(target.hours):
        known = one.places.hours <= hour - 1.5
        seen, alone = one.places.pick(known), target.pick(np.array([k]))
        cross = shared_covariance(LAW, seen, alone)[:, 0]
        weight = np.linalg.solve(measured_covariance(LAW, seen), cross) if known.any() else cross
        assert found.mean[k] == pytest.approx(float(weight @ one.value[known]))
        assert found.variance[k] == pytest.approx(LAW.shared() - float(weight @ cross))
    changed = np.where(one.places.hours > 6.0, 99.0, one.value)
    again = forecast_ahead(LAW, one.places, changed, target, lead_h=1.5)
    np.testing.assert_allclose(again.mean, found.mean)


def test_one_measurement_is_the_smallest_case():
    measured, target = spot(0.0, 0.0, 6.0), spot(3.0, 0.0, 9.0, satellite=-1)
    found = forecast_ahead(LAW, measured, np.array([0.1]), target, 0.0)
    left = np.sqrt(found.variance[0] / LAW.shared())
    assert one_measurement(LAW, 3.0, 45.0) == pytest.approx(left)
    assert one_measurement(LAW, 1e4, 0.0) == pytest.approx(
        np.sqrt(1 - 0.006**2 / (0.056 * 0.063))  # only the pattern is still known
    )


def test_the_chart_lies_between_its_two_ends():
    chart = plane_chart(LAW, planes=(1, 2, 4), ages_h=(0.0, 3.0, 12.0))
    table = chart.pivot(index="planes", columns="age_h", values="error")
    assert table.loc[0.0].tolist() == pytest.approx([np.sqrt(0.056)] * 3)
    assert (np.diff(table.to_numpy(), axis=0) < 0.0).all()  # a plane more never hurts
    assert (np.diff(table.loc[1.0:].to_numpy(), axis=1) > 0.0).all()  # nor does fresher data
    assert best_possible(LAW, 0.0) == 0.0
    assert best_possible(LAW, 1e6) == pytest.approx(np.sqrt(0.05))
    assert best_possible(LAW, 4.0) == pytest.approx(
        np.sqrt(0.03 * (1 - np.exp(-8 / 60)) + 0.02 * (1 - np.exp(-2)))
    )


def test_many_perfect_measurements_reach_the_limit():
    """A satellite that stands over the target without errors, whose last value is 2 h old."""
    perfect = replace(LAW, own=0.0, noise=1e-9)
    when = np.linspace(0.0, 20.0, 60)
    here = solar_direction(np.zeros(60), np.full(60, 6.0))
    measured = Places(when, here, np.zeros(60))
    found = forecast_ahead(perfect, measured, np.zeros(60), spot(22.0, 0.0, 6.0, satellite=-1), 2.0)
    # it cannot tell the three parts from each other, so it does a little worse than knowing them
    assert 1.0 < np.sqrt(found.variance[0]) / best_possible(perfect, 2.0) < 1.05


def test_delay_is_read_off_the_chart():
    chart = pd.DataFrame(
        {
            "planes": [0.0, 0.0, 1.0, 1.0, 2.0, 2.0, 3.0, 3.0, np.inf, np.inf],
            "age_h": [0.0, 4.0] * 5,
            "error": [9.0, 9.0, 4.0, 6.0, 3.0, 5.0, 2.0, 3.0, 0.0, 1.0],
        }
    )
    assert delay_worth(chart)["as_good_as_one_after_h"].tolist() == [2.0, np.inf]


# ------------------------------------------------------------------ what was built in


@pytest.fixture(scope="module")
def events() -> list[Event]:
    return made_events(11, LAW, n_events=30, hours=14.0)


def test_the_fit_finds_what_was_built_in(events):
    fitted = fit_reach(events, Reach(0.05, 30.0, 0.01, 8.0, 80.0, 0.01, 0.01, 0.01))
    error = np.sqrt(np.diag(fitted.covariance))
    off = (fitted.logs() - np.log([asdict(LAW)[n] for n in fitted.free])) / error
    assert fitted.free == NAMES and np.abs(off).max() < 3.5
    table = fitted.table().set_index("name")
    assert table.loc["hours", "ci_low"] < 4.0 < table.loc["hours", "ci_high"]
    assert table.loc["degrees", "ci_low"] < 40.0 < table.loc["degrees", "ci_high"]
    assert table.loc["hours", "ci_high"] / table.loc["hours", "ci_low"] < 2.5


def test_a_part_that_is_not_there_drops_out():
    bare = replace(LAW, pattern=0.0, own=0.0)
    found = fit_reach(made_events(5, bare, n_events=12, hours=12.0), LAW)
    assert found.reach.pattern + found.reach.own < 0.2 * bare.weather
    with pytest.raises(ValueError, match="cannot start at zero"):
        fit_reach(made_events(5, bare, n_events=3, hours=6.0), bare)


def test_the_promise_is_kept_in_a_right_world_and_broken_in_a_wrong_one(events):
    right = check(held_out(events, (3.0,), start=LAW, folds=3), resamples=200)
    assert right["met_over_promised"] == pytest.approx(1.0, abs=0.08)
    assert right["gain"] > 0.2 and right["events"] == 30
    wrong = [Event(e.places, np.where(e.places.hours > 9, 2.0, 0.7) * e.value) for e in events]
    kept = check(held_out(wrong, (3.0,), start=LAW, folds=3), resamples=200)
    assert kept["met_over_promised"] > 1.05


def test_a_line_compares_its_kinds(events):
    fast = made_events(12, replace(LAW, hours=1.0), n_events=15, hours=14.0)
    result = run_line({"fast": fast, "slow": events[:15]}, leads_h=(0.0,), start=LAW)
    assert list(result.fits) == ["all", "fast", "slow"]
    row = result.compared.set_index("name").loc["hours"]
    assert row["answer"] == "smaller in fast" and row["ci_low"] < 0.25 < row["ci_high"]
    assert result.checks["lead_h"].tolist() == [0.0]


def test_ratio_and_words_by_hand():
    a = Fitted(replace(LAW, hours=8.0), ("hours",), np.array([[0.03]]), 0.0, 1, 9)
    b = Fitted(replace(LAW, hours=4.0), ("noise", "hours"), np.diag([1.0, 0.01]), 0.0, 1, 9)
    value, low, high = ratio(a, b, "hours")
    assert value == pytest.approx(2.0)
    assert low == pytest.approx(2 * np.exp(-0.392), rel=1e-3)
    assert high == pytest.approx(2 * np.exp(0.392), rel=1e-3)
    words = ("less", "alike", "more")
    assert against(1.3, 2.0, ALIKE, words) == "more"
    assert against(0.5, 0.7, ALIKE, words) == "less"
    assert against(0.9, 1.1, ALIKE, words) == "alike"
    assert against(0.7, 1.1, ALIKE, words) == "not decided"


def test_the_picture_is_drawn_from_the_tables(events, tmp_path):
    table = likeness(events)
    near = table[(table["angle_low"] == 0.0) & (table["bin"] == 0.75)].iloc[0]
    expected = 0.03 * np.exp(-near["hours"] / 60) + 0.02 * np.exp(-near["hours"] / 4) + 0.009
    assert near["product"] == pytest.approx(expected, abs=4 * near["error"])
    pytest.importorskip("matplotlib")
    path = draw(table, LAW, plane_chart(LAW), tmp_path / "erim.png", title="made")
    assert path.stat().st_size > 20_000


def test_a_made_track_has_the_arcs_of_a_real_one():
    made = polar_track(9.0, 3.1)
    real = event([arcs(t) for t in halves(track(3.1))], track().index[0])
    assert abs(len(made) - len(real.value)) <= 1
    gap = angle_between(made.direction[:1], real.places.direction)
    assert gap.min() < 3.0
