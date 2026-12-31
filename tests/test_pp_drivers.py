"""CombinedDrivers: one callable for build_design from real OMNI and GFZ excerpts."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from polar_precursor.design.drivers import (
    AVAILABILITY_FLAG,
    L1_TO_BOW_SHOCK_KM,
    MINUTES_AHEAD,
    CombinedDrivers,
    SolarWindAhead,
    delay_from_l1,
    measured_until,
    one_minute_earlier,
)
from polar_precursor.design.expansion import add_driver_terms, knowing_ahead
from space_environment.analysis.features import DriverFeatureBuilder
from space_environment.analysis.index_features import IndexFeatureBuilder
from space_environment.io.omni import read_omni_hro
from space_environment.physics.space_weather import GfzIndexProvider


def test_combined_drivers_merge_and_flag_missing_solar_wind(omni_path: Path, gfz_daily_path: Path):
    omni = read_omni_hro(omni_path, cadence="1min")
    solar_wind = DriverFeatureBuilder(omni)
    indices = IndexFeatureBuilder(
        GfzIndexProvider.from_file(gfz_daily_path, geomagnetic="measured")
    )
    drivers = CombinedDrivers(solar_wind=solar_wind, indices=indices)
    assert AVAILABILITY_FLAG in drivers.names
    assert len(set(drivers.names)) == len(drivers.names)

    inside = pd.Timestamp("2003-10-28T12:00:00Z")  # before the Halloween OMNI gap (plan 02)
    features = drivers(inside)
    assert set(features) == set(drivers.names)
    assert features[AVAILABILITY_FLAG] == 1.0
    assert np.isfinite(features["f107_prev_day_sfu"])
    assert np.isfinite(features["em_mv_m"])
    assert features["em_mv_m"] == solar_wind.features_at(inside)["em_mv_m"]
    gap = pd.Timestamp("2003-10-29T12:00:00Z")  # inside the frame, solar wind missing
    assert drivers(gap)[AVAILABILITY_FLAG] == 1.0 and np.isnan(drivers(gap)["em_mv_m"])

    outside = pd.Timestamp("2003-11-15T12:00:00Z")  # OMNI excerpt ends 30 Oct; GFZ reaches Dec
    features = drivers(outside)
    assert features[AVAILABILITY_FLAG] == 0.0
    assert all(np.isnan(features[name]) for name in solar_wind.feature_names)
    assert np.isfinite(features["ap_daily"])

    with pytest.raises(ValueError):
        CombinedDrivers()


def test_whole_minutes_reads_the_minute_that_is_over(omni_path: Path, gfz_daily_path: Path):
    solar_wind = DriverFeatureBuilder(read_omni_hro(omni_path, cadence="1min"))
    indices = IndexFeatureBuilder(
        GfzIndexProvider.from_file(gfz_daily_path, geomagnetic="measured")
    )
    now = pd.Timestamp("2003-10-28T12:00:00Z")
    before = now - pd.Timedelta(1, unit="min")
    strict = CombinedDrivers(solar_wind=solar_wind, indices=indices, whole_minutes=True)(now)
    loose = CombinedDrivers(solar_wind=solar_wind, indices=indices)
    assert strict["em_mem_1h"] == loose(before)["em_mem_1h"] != loose(now)["em_mem_1h"]
    assert strict["f107_prev_day_sfu"] == loose(now)["f107_prev_day_sfu"]
    earlier = one_minute_earlier(solar_wind.features_at)(now)
    pd.testing.assert_series_equal(pd.Series(earlier), pd.Series(solar_wind.features_at(before)))


def _minutes(delays_min: list[float]) -> pd.Series:
    index = pd.date_range("2003-10-28", periods=len(delays_min), freq="min", tz="UTC")
    return pd.Series(60.0 * np.asarray(delays_min, dtype=float), index=index)


def test_what_l1_has_measured_ends_at_the_first_minute_it_has_not():
    steady = measured_until(_minutes([3.0] * 10))
    assert steady.tolist() == [3, 4, 5, 6, 7, 8, 9, 9, 9, 9]
    # minute 5 was measured by a spacecraft half a minute away: nothing behind it counts before
    late = measured_until(_minutes([3.0, 3.0, 3.0, 3.0, 3.0, 0.5, 3.0, 3.0, 3.0, 3.0]))
    assert late.tolist() == [3, 4, 4, 4, 4, 8, 9, 9, 9, 9]
    # behind a hole the wind goes on being known; a delay below zero looks ahead of nothing
    hole = measured_until(_minutes([3.0, 3.0, np.nan, np.nan, 3.0, 3.0]))
    assert hole.tolist() == [1, 4, 5, 5, 5, 5]
    assert measured_until(_minutes([-2.0] * 4)).tolist() == [0, 1, 2, 3]


def test_the_forecaster_at_l1_knows_the_wind_on_its_way(omni_path: Path):
    omni = read_omni_hro(omni_path, cadence="1min")
    builder = DriverFeatureBuilder(omni)
    delay = delay_from_l1(omni)
    ahead = SolarWindAhead(builder, delay)
    now = pd.Timestamp("2003-10-28T12:00:00Z")
    told = dict(ahead(now))
    minutes = told.pop(MINUTES_AHEAD)
    assert 10.0 < minutes < 90.0 and not any(name.startswith("sym") for name in told)
    later = builder.features_at(now + pd.Timedelta(minutes, unit="min"))
    pd.testing.assert_series_equal(pd.Series(told), pd.Series(later)[list(told)])
    # whatever L1 measured after t0 leaves the features as they are
    way = pd.to_timedelta(delay.fillna(0.0).clip(lower=0.0).to_numpy(), unit="s")
    not_yet = (omni.index - way > now) & delay.notna().to_numpy()
    changed = omni.copy()
    wind = ["bz_gsm_nt", "by_gsm_nt", "flow_speed_km_s", "proton_density_cm3"]
    changed.loc[not_yet, wind] = 1.0
    again = SolarWindAhead(DriverFeatureBuilder(changed), delay)(now)
    pd.testing.assert_series_equal(pd.Series(told), pd.Series(again)[list(told)])
    assert np.isnan(ahead(pd.Timestamp("2004-06-01T00:00:00Z"))[MINUTES_AHEAD])


def test_the_delay_is_omnis_or_the_way_from_l1():
    nan = np.nan
    omni = pd.DataFrame(
        {
            "timeshift_s": [3000.0, -120.0, 60.0, nan, 30.0, nan],
            "flow_speed_km_s": [400.0, 705.0, nan, 470.0, 470.0, nan],
            "bz_gsm_nt": [1.0, 1.0, 1.0, 1.0, 1.0, nan],
        }
    )
    way = L1_TO_BOW_SHOCK_KM
    # from L1; from Geotail near the Earth; Geotail without speed; not stated; nothing at all
    expected = [3000.0, way / 705.0, 60.0, way / 470.0, way / 470.0, nan]
    np.testing.assert_allclose(delay_from_l1(omni), expected)


def test_the_l1_columns_take_the_place_of_the_arrived_wind():
    design = pd.DataFrame(
        {
            "drv_em_mem_3h": [1.0, 2.0],
            "drv_ap30_latest": [5.0, 6.0],
            "l1_em_mem_3h": [3.0, 4.0],
            f"l1_{MINUTES_AHEAD}": [40.0, 50.0],
        }
    )
    known = knowing_ahead(add_driver_terms(design))
    assert known.columns.tolist() == ["drv_em_mem_3h", "drv_ap30_latest"]
    assert known["drv_em_mem_3h"].tolist() == [3.0, 4.0]
    bent = add_driver_terms(known)["nl_em_mem_3h__bent"]
    np.testing.assert_allclose(bent, 4.0 * np.tanh(np.array([3.0, 4.0]) / 4.0))
    with pytest.raises(ValueError, match="prepare the data again"):
        knowing_ahead(design[["drv_em_mem_3h"]])
