"""The synthetic world is what its settings say; the chain test runs the commands on it."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from polar_precursor.twin import (
    TwinConfig,
    World,
    density_field,
    instrument_wobble,
    make_world,
)

SMALL = TwinConfig(n_storms=8, polar_gain=0.0, hidden_sd=0.0, storm_scale=1.0)


def equator(minutes: pd.DatetimeIndex) -> pd.DataFrame:
    """A satellite that stays at the equator at 07 h local time, where nothing adds to the lag."""
    return pd.DataFrame(
        {"qd_latitude_deg": 0.0, "local_solar_time_h": 7.0, "mlt_h": 0.0}, index=minutes[::30]
    )


def along(world: World, track: pd.DataFrame) -> np.ndarray:
    return density_field(world.config, world.states, track)


def test_the_two_laws_of_the_response():
    bounded = make_world(SMALL)
    liu = make_world(replace(SMALL, saturation=None, additive=True))
    track = equator(bounded.minutes)
    quiet = 0.08 * np.cos(2.0 * np.pi * (7.0 - 15.0) / 24.0)
    late = np.roll(liu.states.forcing["low"], 60)[::30][2:-2]  # an hour late at this local time
    enhancement = np.expm1(along(liu, track)[2:-2] - quiet)
    assert late.max() > 5.0
    slope = enhancement[late > 1.0] / late[late > 1.0]
    np.testing.assert_allclose(slope, 0.11, rtol=0.01)  # density follows the field on a line
    capped = along(bounded, track) - quiet
    assert capped.max() < 0.11 * 7.0 and bounded.states.forcing["low"].max() < 7.0


@pytest.mark.chain
def test_switches_change_one_thing_and_the_years_follow_each_other():
    plain = make_world(SMALL)
    noisy = make_world(replace(SMALL, own_sd=0.1))
    np.testing.assert_array_equal(plain.merging, noisy.merging)
    np.testing.assert_array_equal(plain.symh, noisy.symh)
    assert plain.states.own.std() == 0.0 and noisy.states.own.std() > 0.03
    track = equator(plain.minutes)
    difference = along(noisy, track) - along(plain, track)
    assert np.corrcoef(difference, noisy.states.own[0][::30])[0, 1] > 0.99
    mild = make_world(replace(SMALL, storm_scale=0.5))
    assert mild.symh.min() > plain.symh.min()
    long = make_world(replace(SMALL, years=2, n_storms=16))
    assert long.config.last_year == 2004 and len(long.minutes) == (365 + 366) * 1440
    years = long.storms["disturbance"].dt.year.value_counts()
    assert years[2003] == pytest.approx(8, abs=1) and years[2004] == pytest.approx(8, abs=1)


def test_the_rival_explanations_of_a_gain_stay_apart():
    """A state that all latitudes share is in both satellites; an instrument's error in one."""
    plain = make_world(SMALL)
    shared = make_world(replace(SMALL, shared_sd=0.1))
    track = equator(plain.minutes)
    pole = track.assign(qd_latitude_deg=85.0)
    low, high = (along(shared, t) - along(plain, t) for t in (track, pole))
    assert low.std() > 0.03
    np.testing.assert_allclose(low, high, atol=1e-12)  # at once, and equally strong
    assert instrument_wobble(plain.states, "CHAMP", track.index).std() == 0.0
    faulty = make_world(replace(SMALL, wobble_sd=0.1)).states
    champ, grace = (instrument_wobble(faulty, s, track.index) for s in ("CHAMP", "GRACE-A"))
    assert champ.std() > 0.05 and abs(np.corrcoef(champ, grace)[0, 1]) < 0.3
    np.testing.assert_array_equal(faulty.hidden, plain.states.hidden)
    # a monitor that misjudges the field: files as before, a density that answers something else,
    # at every latitude, the pole first
    misled = make_world(replace(SMALL, driver_error_sd=0.5))
    pd.testing.assert_frame_equal(misled.solar_wind, plain.solar_wind)
    assert not np.allclose(misled.symh, plain.symh)  # the ground feels what the density feels
    np.testing.assert_array_equal(misled.states.hidden, plain.states.hidden)
    slip = {b: misled.states.forcing[b] - plain.states.forcing[b] for b in ("polar", "low")}
    assert min(one.std() for one in slip.values()) > 0.05
    ahead, behind = (
        np.corrcoef(slip[first][:-90], slip[then][90:])[0, 1]
        for first, then in (("polar", "low"), ("low", "polar"))
    )
    assert ahead > behind + 0.05
    # bands that are restless from pass to pass, and a common state that lasts for days
    restless = make_world(replace(SMALL, rough_sd=(0.1, 0.1, 0.0), shared_sd=0.1)).states
    lasting = make_world(replace(SMALL, shared_sd=0.1, shared_memory_min=2880.0)).states

    def after(series: np.ndarray, minutes: int) -> float:
        return float(np.corrcoef(series[:-minutes], series[minutes:])[0, 1])

    np.testing.assert_array_equal(restless.hidden, plain.states.hidden)
    assert after(restless.rough[0], 90) < 0.2 < after(restless.shared, 90)
    assert restless.rough[1].std() > 0.03 and not restless.rough[2].any()
    assert after(lasting.shared, 600) > after(restless.shared, 600) + 0.2


def test_every_band_may_answer_and_vary_in_its_own_way():
    plain = make_world(SMALL)
    track = equator(plain.minutes)
    places = {
        "polar": track.assign(qd_latitude_deg=85.0),
        "middle": track.assign(qd_latitude_deg=47.5),
        "low": track,
    }

    def change(**settings: object) -> dict[str, np.ndarray]:
        other = make_world(replace(SMALL, **settings))
        np.testing.assert_array_equal(other.states.hidden, plain.states.hidden)
        return {name: along(other, t) - along(plain, t) for name, t in places.items()}

    stronger = change(band_scale=(1.0, 1.0, 2.0))
    assert stronger["low"].max() > 0.1 and abs(stronger["polar"]).max() < 1e-3
    usual = along(plain, track)
    later = along(make_world(replace(SMALL, lag_min=(30.0, 60.0, 120.0))), track)
    np.testing.assert_allclose(later[2:], usual[:-2], atol=1e-6)  # an hour is two samples
    slower = along(make_world(replace(SMALL, memory_min=(120.0, 200.0, 720.0))), track)
    kept = [np.corrcoef(series[:-20], series[20:])[0, 1] for series in (usual, slower)]
    assert kept[1] > kept[0] + 0.05  # ten hours on, more of a storm is left
    restless = change(own_sd=0.0, middle_own_sd=0.1)
    assert restless["middle"].std() > 0.03 > 10 * restless["low"].std()
    # opposite signs on the two sides of the orbit and in the two hemispheres
    noon, midnight = (
        track.assign(local_solar_time_h=hour, mlt_h=track["mlt_h"]) for hour in (15.0, 3.0)
    )
    sided = make_world(replace(SMALL, side_sd=0.1))
    one, other = (along(sided, t) - along(plain, t) for t in (noon, midnight))
    assert one.std() > 0.03
    np.testing.assert_allclose(one, -other, atol=1e-12)
    north = change(hemisphere_sd=0.1)["polar"]
    tilted = make_world(replace(SMALL, hemisphere_sd=0.1))
    southern = places["polar"].assign(qd_latitude_deg=-85.0)
    south = along(tilted, southern) - along(plain, southern)
    assert north.std() > 0.03
    np.testing.assert_allclose(north, -south, atol=1e-12)
