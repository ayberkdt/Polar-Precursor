"""Layer A holds only what is known at t0: alter everything after t0 and see what moves."""

from __future__ import annotations

import dataclasses
from datetime import timedelta
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from polar_precursor.config import load_config
from polar_precursor.design import LADDER, LAYER_A_EXCLUDED, layer_a_violations
from polar_precursor.design.drivers import CombinedDrivers
from polar_precursor.design.ladder import is_excluded_driver
from polar_precursor.design.layers import NOT_KNOWN_AT_T0
from space_environment.analysis.features import DriverFeatureBuilder
from space_environment.analysis.index_features import IndexFeatureBuilder
from space_environment.io.gfz import GfzDailyTable, read_gfz_hpo
from space_environment.io.kyoto import latest_complete_hour, read_kyoto_dst_hapi
from space_environment.io.omni import read_omni_hro
from space_environment.physics.space_weather import GfzIndexProvider

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).parent / "fixtures"
EPOCHS = ("2003-10-28T12:00:00Z", "2003-10-29T04:40:00Z", "2003-10-29T06:20:00Z")


@lru_cache(maxsize=1)
def _sources() -> dict:
    return {
        "omni": read_omni_hro(FIXTURES / "omni_min_2003_doy301_303_excerpt.asc", cadence="1min"),
        "daily": GfzIndexProvider.from_file(FIXTURES / "gfz_kp_ap_f107_2003H2_excerpt.txt").table,
        "hpo": read_gfz_hpo(FIXTURES / "gfz_hp30_20031027_1101_excerpt.txt"),
        "dst": read_kyoto_dst_hapi(
            FIXTURES / "hour_dst_final_20031001_20031201.csv",
            FIXTURES / "hour_dst_final_info.json",
        ),
    }


@pytest.fixture(scope="module")
def sources() -> dict:
    return _sources()


def _drivers(omni, daily, hpo, dst) -> CombinedDrivers:
    return CombinedDrivers(
        solar_wind=DriverFeatureBuilder(omni),
        indices=IndexFeatureBuilder(GfzIndexProvider(table=daily), hpo=hpo, dst=dst),
    )


def _altered_after(t0: pd.Timestamp, sources: dict) -> dict:
    """The same sources with every value that belongs to a time after t0 replaced."""
    omni = sources["omni"].copy()
    omni.loc[omni.index > t0] = -1.0
    hpo = [
        dataclasses.replace(r, ap30=0) if r.start + timedelta(minutes=30) > t0 else r
        for r in sources["hpo"]
    ]
    dst = sources["dst"].copy()
    dst.loc[dst.index + pd.Timedelta(1, "h") > t0, "dst_nt"] = 0.0
    return {"omni": omni, "daily": altered_daily(t0, sources["daily"]), "hpo": hpo, "dst": dst}


def altered_daily(t0: pd.Timestamp, table: GfzDailyTable, *, solar: bool = True) -> GfzDailyTable:
    """The table with Kp, ap (and F10.7) of every interval that ends after t0 replaced."""
    records = []
    for record in table.records:
        day = pd.Timestamp(record.day)
        kp, ap = list(record.kp), list(record.ap)
        for slot in range(8):
            if day + pd.Timedelta(3 * (slot + 1), "h") > t0:  # the interval ends after t0
                kp[slot], ap[slot] = 0.0, 0
        changed = {"kp": tuple(kp), "ap": tuple(ap)}
        if day + pd.Timedelta(1, "D") > t0:
            changed["ap_daily"] = 0
            if solar:  # 10 % only: a jump would make the day before look like a radio burst
                changed["f107_obs_sfu"] = 0.9 * (record.f107_obs_sfu or 0.0)
        records.append(dataclasses.replace(record, **changed))
    return dataclasses.replace(table, records=tuple(records))


def moved_features(epoch: str) -> tuple[set[str], set[str]]:
    """Features that change when later data are altered, and those that layer A keeps."""
    t0 = pd.Timestamp(epoch)
    sources = _sources()
    before = _drivers(**sources)(t0)
    after = _drivers(**_altered_after(t0, sources))(t0)
    moved = {
        name
        for name, value in before.items()
        if not np.isclose(value, after[name], rtol=1e-9, atol=1e-9, equal_nan=True)
    }
    return moved, {n for n in before if not is_excluded_driver(f"drv_{n}", LAYER_A_EXCLUDED)}


@pytest.mark.parametrize("epoch", EPOCHS)
def test_no_layer_a_feature_sees_past_the_forecast_time(epoch):
    moved, kept = moved_features(epoch)
    assert moved.isdisjoint(kept), f"known only after {epoch}: {sorted(moved & kept)}"
    assert moved <= set(NOT_KNOWN_AT_T0)
    assert "ap_daily" in moved  # the feature that made the rule necessary


@pytest.mark.parametrize("epoch", ["2003-10-28T12:00:30Z", "2003-10-29T04:40:50Z"])
def test_the_running_minute_is_read_only_without_the_rule_of_whole_minutes(epoch):
    """A design row asks for the drivers at t0 floored to the minute (``design.matrix``)."""
    t0, sources = pd.Timestamp(epoch), _sources()
    altered = _altered_after(t0, sources)
    omni = sources["omni"].copy()
    omni.loc[omni.index + pd.Timedelta(1, "min") > t0] = -1.0  # the running minute as well
    altered["omni"] = omni

    def moved(whole: bool) -> set[str]:
        before, after = (
            dataclasses.replace(_drivers(**s), whole_minutes=whole)(t0.floor("min"))
            for s in (sources, altered)
        )
        return {
            name
            for name, value in before.items()
            if not np.isclose(value, after[name], rtol=1e-12, atol=0.0, equal_nan=True)
            and not is_excluded_driver(f"drv_{name}", LAYER_A_EXCLUDED)
        }

    assert "em_mem_1h" in moved(whole=False)
    assert moved(whole=True) == set()


def test_the_radio_burst_screen_is_the_one_look_ahead_that_stays(sources):
    """A burst day is recognised by the days around it, so the day after a burst reads an F10.7
    that later days helped to correct. Plan 02 counts 12 such days in 2001-2015."""
    t0 = pd.Timestamp("2003-11-05T06:00:00Z")  # the day after the burst of 4 Nov 2003
    screened = GfzIndexProvider(table=sources["daily"]).get(t0.to_pydatetime()).f107
    raw = GfzIndexProvider(table=sources["daily"], f107_burst_screen=False)
    assert raw.get(t0.to_pydatetime()).f107 > 500.0
    assert screened < 200.0


def test_the_pilot_used_features_outside_layer_a(sources):
    """What pre-registration v1 item 5 says of the pilot does not hold for its code."""
    features = _drivers(**sources)(pd.Timestamp(EPOCHS[0]))
    other = {"low_lag1": 0.0, "geo_lead_time_h": 1.0}
    frame = pd.DataFrame([{f"drv_{k}": v for k, v in features.items()} | other])
    pilot = load_config(ROOT / "configs/pilot.toml")
    main = load_config(ROOT / "configs/main.toml")
    used = LADDER["B3"].columns(frame, exclude=pilot.drivers.exclude)
    found = layer_a_violations(used, pilot.drivers.exclude)
    assert {"drv_sym_h_nt", "drv_symh_lag_0_1h", "drv_kp_current_3h", "drv_ap_daily"} <= set(found)
    assert len([c for c in found if "sym" in c]) == 6
    clean = LADDER["B3"].columns(frame, exclude=main.drivers.exclude)
    assert layer_a_violations(clean, main.drivers.exclude) == []
    assert {"drv_ap30_latest", "drv_dst_latest_hour_nt", "drv_em_mv_m"} <= set(clean)


def test_an_index_file_that_ends_early_gives_nan_not_its_last_value(sources):
    dst = sources["dst"]  # ends 2003-11-30
    assert latest_complete_hour(dst, pd.Timestamp("2003-10-30T23:30:00Z")) == -383.0
    assert np.isnan(latest_complete_hour(dst, pd.Timestamp("2006-04-14T05:00:00Z")))
    builder = IndexFeatureBuilder(
        GfzIndexProvider(table=sources["daily"]), hpo=sources["hpo"], dst=dst
    )
    late = builder.features_at(pd.Timestamp("2003-11-20T12:00:00Z"))  # Hp30 excerpt ends 1 Nov
    assert np.isnan(late["ap30_latest"]) and np.isfinite(late["dst_latest_hour_nt"])
