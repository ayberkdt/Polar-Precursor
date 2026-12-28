"""Auroral indices, modelled heating, storm clocks and the dipole stand-in."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from space_environment.analysis.high_latitude_features import (
    AuroralFeatureBuilder,
    HeatingFeatureBuilder,
)
from space_environment.io.omni import read_omni_hro
from space_environment.physics.magnetic_coordinates import add_centred_dipole
from space_environment.physics.storm_phase import (
    PHASES,
    ring_current_phase,
    threshold_phase,
    threshold_window,
)

FIXTURES = Path(__file__).parent / "fixtures"
T0 = pd.Timestamp("2003-10-29T09:00:00Z")


def test_auroral_features_use_nothing_after_the_issue_time():
    omni = read_omni_hro(FIXTURES / "omni_min_2003_doy301_303_excerpt.asc")
    before = AuroralFeatureBuilder(omni)(T0)
    assert set(before) >= {"ae_now", "ae_mem_3h", "al_mem_3h", "pcn_now"}
    assert np.isfinite(list(before.values())).all()
    assert before["ae_now"] > 1000.0  # the main phase had begun at 06 UT
    changed = omni.copy()
    changed.loc[changed.index > T0, ["ae_nt", "al_nt", "pc_n"]] = 1.0e5
    assert AuroralFeatureBuilder(changed)(T0) == before
    outside = AuroralFeatureBuilder(omni)(pd.Timestamp("2004-01-01T00:00:00Z"))
    assert np.isnan(list(outside.values())).all()


def test_flagged_heating_counts_as_missing_and_delta_t_needs_measured_imf():
    index = pd.date_range("2003-10-29", periods=600, freq="4min", tz="UTC", name="time_utc")
    table = pd.DataFrame(
        {
            "delta_t_k": np.linspace(0.0, 600.0, 600),
            "jh_north_gw": 100.0,
            "jh_south_gw": 50.0,
            "imf_ok": True,
        },
        index=index,
    )
    whole = HeatingFeatureBuilder(table)(index[400] + pd.Timedelta(90, "s"))
    assert whole["jh_north"] == 100.0 and whole["jh_mem_3h"] == pytest.approx(150.0)
    assert whole["dt_now"] == pytest.approx(table["delta_t_k"].iloc[400])
    assert whole["dt_lag_1h"] == pytest.approx(table["delta_t_k"].iloc[385])
    table.loc[index[340:], "imf_ok"] = False  # 60 of the last 90 stamps before number 400
    gap = HeatingFeatureBuilder(table)(index[400])
    assert np.isnan(gap["jh_north"]) and np.isnan(gap["dt_now"])


def test_threshold_phases_of_a_storm_with_two_peaks():
    index = pd.date_range("2003-10-28", periods=48, freq="3h", tz="UTC")
    ap = pd.Series(10.0, index=index)
    ap.iloc[10:12] = 150.0  # 29 Oct 06-12 UT
    ap.iloc[18] = 100.0  # 30 Oct 06-09 UT
    first, last = threshold_window(ap, index[0], index[-1])
    assert first == index[10] and last == index[19]
    hours = np.array([-40.0, -20.0, -5.0, 1.0, 40.0, 60.5, 65.0, 100.0])
    times = pd.DatetimeIndex(first + pd.to_timedelta(hours, "h"))
    label = threshold_phase(times, [first] * len(times), [last] * len(times))
    # the second peak ended 27 h after the first began, so the recovery runs to 27 + 36 h
    assert list(label) == ["", PHASES[0], PHASES[1], PHASES[2], PHASES[2], PHASES[2], PHASES[3], ""]
    assert threshold_window(ap * 0.1, index[0], index[-1]) == (None, None)
    none = threshold_phase(times[:1], [None], [None])
    assert list(none) == [""]


def test_ring_current_phase_turns_at_the_minimum():
    times = pd.DatetimeIndex([T0 - pd.Timedelta(1, "h"), T0 + pd.Timedelta(1, "h"), T0])
    label = ring_current_phase(times, [T0, T0, pd.NaT])
    assert list(label) == ["main phase", "recovery", ""]


def test_centred_dipole_is_labelled_as_a_stand_in():
    track = pd.DataFrame(
        {"latitude_deg": [79.7, -79.7, 0.0], "longitude_deg": [-71.8, 108.2, 0.0]},
        index=pd.date_range("2005-03-21T12:00", periods=3, freq="min", tz="UTC"),
    )
    out = add_centred_dipole(track)
    assert out["qd_latitude_deg"].iloc[0] > 89.8 and out["qd_latitude_deg"].iloc[1] < -89.8
    assert out["mlt_h"].iloc[2] == pytest.approx(12.0, abs=0.7)  # noon at Greenwich
    assert "not for results" in out.attrs["magnetic_coordinates"]
