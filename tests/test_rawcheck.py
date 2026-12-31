"""The blind look into the raw files: a sound file passes, each kind of damage is named."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from polar_precursor.config import ExperimentConfig
from polar_precursor.experiment import rawcheck
from polar_precursor.experiment.inputs import OMNI_COLUMNS, Paths
from polar_precursor.twin import _write_cdf, orbit
from space_environment.physics.magnetic_coordinates import add_centred_dipole

pytest.importorskip("cdflib")
CONFIG = replace(
    ExperimentConfig(name="raw"),
    storms=replace(
        ExperimentConfig(name="x").storms, period_start="2003-01-01", period_end="2003-12-31"
    ),
)


def _file(
    folder: Path,
    day: str = "20030305",
    *,
    satellite: str = "CHAMP",
    of_day: str | None = None,
    step_s: int = 60,
    lift_km: float = 0.0,
    density: float = 3.0e-12,
) -> Path:
    """A day of a circular orbit; ``of_day`` puts another day behind the name."""
    prefix = {"CHAMP": "CH_OPER_DNS_ACC_2__", "GRACE-A": "GR_OPER_DNS1ACC_2__"}[satellite]
    times = pd.date_range(of_day or day, periods=86_400 // step_s, freq=f"{step_s}s", tz="UTC")
    track = add_centred_dipole(orbit(satellite, times))
    track["altitude_m"] += 1000.0 * lift_km
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{prefix}{day}T000000_{day}T235959_0001.cdf"
    values = np.full(len(times), density)
    _write_cdf(path, satellite, track, values, np.zeros(len(times), dtype=np.int8))
    return path


def test_a_sound_day_has_no_problem(tmp_path):
    row = rawcheck.inspect_day(_file(tmp_path), "CHAMP", cadence_s=60.0)
    assert row["problem"] == "" and row["records"] == 1440 and row["holes"] == 0
    assert row["good_share"] == 1.0 and row["name_in_file"] == "CHAMP"


@pytest.mark.parametrize(
    ("damage", "words"),
    [
        ({"of_day": "20030306"}, "times 2003-03-06"),
        ({"lift_km": 400.0}, "altitude"),
        ({"density": 1.0}, "no possible density"),
        ({"step_s": 120}, "step 120 s instead of 60 s"),
    ],
)
def test_each_kind_of_damage_is_named(tmp_path, damage, words):
    row = rawcheck.inspect_day(_file(tmp_path, **damage), "CHAMP", cadence_s=60.0)
    assert words in str(row["problem"])


def test_half_a_file_is_reported_and_not_raised(tmp_path):
    path = _file(tmp_path)
    path.write_bytes(path.read_bytes()[: path.stat().st_size // 2])
    assert str(rawcheck.inspect_day(path, "CHAMP")["problem"]).startswith("unreadable")


def test_the_odd_one_out_is_found_among_its_kind(tmp_path):
    folder = tmp_path / "data/raw/density/CHAMP"
    for day in ("20030305", "20030306", "20030307"):
        _file(folder, day)
    _file(folder, "20030308", step_s=120)
    days = rawcheck.density_days(Paths(tmp_path), CONFIG, log=lambda text: None)
    odd = days[days["problem"].ne("")]
    assert (
        odd["day"].tolist() == ["20030308"] and "where the others have 60" in odd["problem"].item()
    )
    years = rawcheck.by_year(days)
    assert years["files"].item() == 4 and years["files_with_a_problem"].item() == 1


def test_a_year_of_solar_wind_with_a_lost_day_and_an_impossible_field(tmp_path, monkeypatch):
    minutes = pd.date_range("2003-01-01", "2004-01-01", freq="min", tz="UTC", inclusive="left")
    values = {c: 0.0 for c in OMNI_COLUMNS} | {"flow_speed_km_s": 420.0}
    wind = pd.DataFrame(values, index=minutes)
    wind.iloc[10_000:11_500, wind.columns.get_loc("bz_gsm_nt")] = np.nan
    monkeypatch.setattr(rawcheck, "omni_year", lambda paths, year: wind)
    row = rawcheck.solar_wind_years(Paths(tmp_path), CONFIG).iloc[0]
    assert row["problem"] == "" and row["longest_hole_h"] == 25.0
    assert row["bz_gsm_nt_missing"] == pytest.approx(1_500 / len(minutes))
    wind.iloc[5, wind.columns.get_loc("by_gsm_nt")] = 9_999.99
    monkeypatch.setattr(rawcheck, "omni_year", lambda paths, year: wind.iloc[:-1440])
    row = rawcheck.solar_wind_years(Paths(tmp_path), CONFIG).iloc[0]
    assert "524160 minutes instead of 525600" in row["problem"]
    assert "by_gsm_nt: 1 minutes outside" in row["problem"]


def test_a_period_that_ends_in_april_asks_for_no_later_minute(tmp_path, monkeypatch):
    """The file of a running year has all its minutes; those that lie ahead are empty."""
    minutes = pd.date_range("2003-01-01", "2004-01-01", freq="min", tz="UTC", inclusive="left")
    values = {c: 0.0 for c in OMNI_COLUMNS} | {"flow_speed_km_s": 420.0}
    wind = pd.DataFrame(values, index=minutes)
    wind.loc["2003-05-01":] = np.nan  # type: ignore[misc]
    monkeypatch.setattr(rawcheck, "omni_year", lambda paths, year: wind)
    whole = rawcheck.solar_wind_years(Paths(tmp_path), CONFIG).iloc[0]
    assert "more than half" in whole["problem"]
    april = replace(CONFIG, storms=replace(CONFIG.storms, period_end="2003-04-30"))
    row = rawcheck.solar_wind_years(Paths(tmp_path), april).iloc[0]
    assert row["problem"] == "" and row["bz_gsm_nt_missing"] == 0.0 == row["longest_hole_h"]


def test_absent_series_are_listed_together(tmp_path):
    table = rawcheck.index_series(Paths(tmp_path), CONFIG)
    assert set(table["problem"]) == {"not on disk"} and len(table) == 8


def test_a_dst_made_from_symh_is_found_out(monkeypatch):
    config = ExperimentConfig(
        storms=replace(CONFIG.storms, period_start="2003-01-01", period_end="2004-12-31")
    )
    index = pd.date_range("2003-01-01", "2005-01-01", freq="min", tz="UTC", inclusive="left")
    symh = pd.Series(-30.0 + 25.0 * np.sin(np.arange(len(index)) / 900.0), index=index)
    hourly = symh.resample("1h").mean().round()
    own = hourly + np.where(np.arange(len(hourly)) % 7 == 0, 0.0, 4.0)  # another network
    dst = own.where(own.index.year == 2003, hourly).to_frame("dst_nt")
    monkeypatch.setattr(
        rawcheck, "omni_year", lambda paths, year: symh[index.year == year].to_frame("sym_h_nt")
    )
    monkeypatch.setattr(rawcheck, "dst_series", lambda paths, config: dst)
    assert rawcheck.years_with_copied_dst(Paths(Path(".")), config) == [2004]
