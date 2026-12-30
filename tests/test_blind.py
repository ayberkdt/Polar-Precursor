"""The blind rehearsal uses the real orbits and drivers and never the measured density."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from polar_precursor.config import ExperimentConfig
from polar_precursor.experiment import blind
from polar_precursor.experiment import dataset as dataset_module
from polar_precursor.experiment.dataset import Extras, build_storm
from polar_precursor.experiment.inputs import Paths, prepare
from polar_precursor.experiment.memory import DriverMemory
from polar_precursor.twin import PILOT_LIKE, orbit
from space_environment.analysis.reference_density import REFERENCE_COLUMN
from space_environment.physics.magnetic_coordinates import add_centred_dipole

CONFIG = replace(
    ExperimentConfig(name="blind"),
    storms=replace(
        ExperimentConfig(name="x").storms, period_start="2003-01-01", period_end="2003-12-31"
    ),
)
WIND = ("flow_speed_km_s", "by_gsm_nt", "bz_gsm_nt")


class Flat:
    """A reference density that is the same everywhere."""

    label = "flat"

    def density(self, times, latitude_deg, longitude_deg, altitude_m) -> np.ndarray:
        return np.full(len(times), 3.0e-12)


@pytest.fixture
def density(monkeypatch: pytest.MonkeyPatch, tmp_path) -> blind.InventedDensity:
    minutes = pd.date_range("2003-01-01", "2004-01-01", freq="min", tz="UTC", inclusive="left")
    rng = np.random.default_rng(0)
    south = -4.0 + 3.0 * np.sin(np.arange(len(minutes)) / 700.0) + rng.normal(size=len(minutes))
    wind = pd.DataFrame(dict(zip(WIND, (450.0, 1.0, south), strict=True)), index=minutes)
    wind.iloc[200_000:203_000] = np.nan  # the monitor is silent for two days
    monkeypatch.setattr(blind, "omni_year", lambda paths, year: wind)
    return blind.invent(Paths(tmp_path), CONFIG, replace(PILOT_LIKE, seed=9))


def _positions(start: str, periods: int = 3_000, freq: str = "30s") -> pd.DataFrame:
    times = pd.date_range(start, periods=periods, freq=freq, tz="UTC")
    return add_centred_dipole(orbit("CHAMP", times)).assign(**{REFERENCE_COLUMN: 3.0e-12})


def test_the_field_goes_on_where_the_solar_wind_is_missing(density):
    assert np.isfinite(density.states.forcing["low"]).all()
    silent = _positions("2003-05-20")
    assert np.isfinite(density(silent, "CHAMP")).all()


def test_the_same_moment_has_one_density_and_the_satellites_differ(density):
    long, short = _positions("2003-03-01"), _positions("2003-03-01 10:00", periods=600)
    whole = pd.Series(density(long, "CHAMP"), index=long.index)
    np.testing.assert_allclose(density(short, "CHAMP"), whole[short.index].to_numpy(), rtol=1e-12)
    other = density(short, "GRACE-A")
    assert np.abs(np.log(other / density(short, "CHAMP"))).mean() > 0.02


def test_a_measured_density_is_refused(density):
    with pytest.raises(ValueError, match="without its measured density"):
        density(_positions("2003-03-01").assign(density_kg_m3=1.0e-12), "CHAMP")


def test_nothing_in_the_tables_depends_on_the_density_in_the_files(density, monkeypatch, tmp_path):
    """Two sets of files with the same orbits and different densities: one blind design."""
    day = _positions("2003-03-05", periods=2_880).drop(columns=[REFERENCE_COLUMN])
    monkeypatch.setattr(
        dataset_module, "daily_file", lambda folder, satellite, when: tmp_path / f"{when:%Y%m%d}"
    )

    def storm(files: float, stand_in: blind.InventedDensity | None) -> pd.DataFrame:
        def read(path):
            shift = pd.Timestamp(path.name, tz="UTC") - day.index[0]
            values = files * np.random.default_rng(int(files)).lognormal(size=len(day)) * 1e-12
            return day.assign(density_kg_m3=values, validity_flag=0).set_axis(day.index + shift)

        monkeypatch.setattr(dataset_module, "read_dns_acc_cdf", read)
        table = pd.DataFrame(
            {
                "cluster": [0],
                "intensity": ["intense"],
                "disturbance_utc": [pd.Timestamp("2003-03-05 09:00", tz="UTC")],
                "window_end_utc": [pd.Timestamp("2003-03-07", tz="UTC")],
            }
        )
        return build_storm(
            table.iloc[0],
            table,
            cdf_dir=tmp_path,
            satellite="CHAMP",
            reference_model=Flat(),
            drivers=None,
            config=CONFIG,
            extras=Extras(magnetic="dipole", stand_in=stand_in),
        ).design

    first, second = storm(1.0, density), storm(5.0, density)
    assert len(first) > 100
    pd.testing.assert_frame_equal(first, second)
    assert not np.allclose(storm(1.0, None)["target_value"], storm(5.0, None)["target_value"])


def test_drivers_are_asked_for_once_and_then_only_remembered():
    asked: list[pd.Timestamp] = []

    def slow(when: pd.Timestamp) -> dict[str, float]:
        asked.append(when)
        return {"em": when.hour + 0.5, "kp": float("nan")}

    first, second = pd.Timestamp("2003-01-01 03:00"), pd.Timestamp("2003-01-01 04:00")
    memory = DriverMemory()
    drivers, extras = memory.block((2003, 2004), lambda: (slow, Extras(layers={"aur": slow})))
    assert drivers(first)["em"] == drivers(first)["em"] == extras.layers["aur"](first)["em"] == 3.5
    assert np.isnan(drivers(first)["kp"]) and asked == [first, first]  # drivers and one layer
    memory.forget_the_files()

    def never() -> tuple:
        raise AssertionError("the block is known")

    later, _ = memory.block((2003, 2004), never)
    assert later(first)["em"] == 3.5
    with pytest.raises(KeyError, match="nobody asked"):
        later(second)


def test_invented_tables_never_take_the_place_of_the_real_ones(tmp_path, density):
    with pytest.raises(ValueError, match="suffix"):
        prepare(Paths(tmp_path), CONFIG, stand_in=density)
