"""The synthetic world is what its settings say; the chain test runs the commands on it."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from polar_precursor.twin import TwinConfig, density_field, make_world

SMALL = TwinConfig(n_storms=8, polar_gain=0.0, hidden_sd=0.0, storm_scale=1.0)


def equator(minutes: pd.DatetimeIndex) -> pd.DataFrame:
    """A satellite that stays at the equator at 07 h local time, where nothing adds to the lag."""
    return pd.DataFrame(
        {"qd_latitude_deg": 0.0, "local_solar_time_h": 7.0, "mlt_h": 0.0}, index=minutes[::30]
    )


def test_the_two_laws_of_the_response():
    bounded = make_world(SMALL)
    liu = make_world(replace(SMALL, saturation=None, additive=True))
    track = equator(bounded.minutes)
    quiet = 0.08 * np.cos(2.0 * np.pi * (7.0 - 15.0) / 24.0)
    late = np.roll(liu.forcing["low"], 60)[::30][2:-2]  # an hour late at this local time
    enhancement = np.expm1(density_field(liu, track)[2:-2] - quiet)
    assert late.max() > 5.0
    slope = enhancement[late > 1.0] / late[late > 1.0]
    np.testing.assert_allclose(slope, 0.11, rtol=0.01)  # density follows the field on a line
    capped = density_field(bounded, track) - quiet
    assert capped.max() < 0.11 * 7.0 and bounded.forcing["low"].max() < 7.0


@pytest.mark.chain
def test_switches_change_one_thing_and_the_years_follow_each_other():
    plain = make_world(SMALL)
    noisy = make_world(replace(SMALL, own_sd=0.1))
    np.testing.assert_array_equal(plain.merging, noisy.merging)
    np.testing.assert_array_equal(plain.symh, noisy.symh)
    assert plain.own.std() == 0.0 and noisy.own.std() > 0.03
    difference = density_field(noisy, equator(plain.minutes)) - density_field(
        plain, equator(plain.minutes)
    )
    assert np.corrcoef(difference, noisy.own[0][::30])[0, 1] > 0.99
    mild = make_world(replace(SMALL, storm_scale=0.5))
    assert mild.symh.min() > plain.symh.min()
    long = make_world(replace(SMALL, years=2, n_storms=16))
    assert long.config.last_year == 2004 and len(long.minutes) == (365 + 366) * 1440
    years = long.storms["disturbance"].dt.year.value_counts()
    assert years[2003] == pytest.approx(8, abs=1) and years[2004] == pytest.approx(8, abs=1)
