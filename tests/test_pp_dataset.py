"""Storm-window dataset builder on the one real CHAMP day available locally."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from polar_precursor.config import load_config
from polar_precursor.experiment import dataset as dataset_module
from polar_precursor.experiment.dataset import (
    FILE_PREFIX,
    Extras,
    build_dataset,
    build_storm_design,
    build_tables,
    daily_file,
    daily_files,
    storm_days,
)
from polar_precursor.twin import orbit
from space_environment.analysis.reference_density import pymsis_available
from space_environment.physics.space_weather import GfzIndexProvider

ROOT = Path(__file__).resolve().parents[1]
CDF_DIR = ROOT / "data/raw/density/CHAMP"
CDF = CDF_DIR / "CH_OPER_DNS_ACC_2__20031029T000000_20031029T235959_0001.cdf"
GFZ = ROOT / "tests/fixtures/gfz_kp_ap_f107_2003H2_excerpt.txt"

requires = pytest.mark.skipif(
    not (CDF.exists() and pymsis_available()), reason="needs the local CHAMP CDF and pymsis"
)


def _storms() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "disturbance_utc": [
                pd.Timestamp("2003-10-29T06:11:00Z"),
                pd.Timestamp("2003-11-20T08:00:00Z"),
            ],
            "window_end_utc": [
                pd.Timestamp("2003-10-30T16:19:00Z"),
                pd.Timestamp("2003-11-21T20:00:00Z"),
            ],
            "cluster": [11, 12],
            "intensity": ["extreme", "severe"],
        },
        index=[19, 23],
    )


def test_daily_file_and_storm_days(tmp_path: Path):
    for name in ("CHAMP", "GRACE-A", "GRACE-B"):
        assert FILE_PREFIX[name].endswith("ACC_2__")
    (tmp_path / "CH_OPER_DNS_ACC_2__20050101T000000_20050101T235959_0001.cdf").write_bytes(b"")
    (tmp_path / "CH_OPER_DNS_ACC_2__20050101T000000_20050101T235959_0002.cdf").write_bytes(b"")
    found = daily_file(tmp_path, "CHAMP", pd.Timestamp("2005-01-01T00:00:00Z"))
    assert found is not None and found.name.endswith("_0002.cdf")  # latest version wins
    assert daily_file(tmp_path, "CHAMP", pd.Timestamp("2005-01-02T00:00:00Z")) is None
    assert daily_files(tmp_path, "CHAMP") == {"20050101": found}
    with pytest.raises(ValueError):
        daily_file(tmp_path, "SWARM", pd.Timestamp("2005-01-02T00:00:00Z"))
    days = storm_days(pd.Timestamp("2003-10-29T00:11:00Z"), pd.Timestamp("2003-10-30T16:19:00Z"))
    assert [d.strftime("%m-%d") for d in days] == ["10-29", "10-30"]


@requires
@pytest.mark.requires_data
def test_build_dataset_on_real_day_with_cache(tmp_path: Path):
    from space_environment.analysis.reference_density import QuietNrlmsisReference

    config = load_config(ROOT / "configs/pilot.toml")
    provider = GfzIndexProvider.from_file(GFZ, geomagnetic="measured")
    model = QuietNrlmsisReference(provider)
    storms = _storms()

    def drivers(t0: pd.Timestamp) -> dict[str, float]:
        return {"hour": float(t0.hour)}

    dataset, coverage = build_dataset(
        storms,
        cdf_dir=CDF_DIR,
        satellite="CHAMP",
        reference_model=model,
        drivers=drivers,
        config=config,
        cache_dir=tmp_path,
    )
    assert list(coverage["storm_row"]) == [19, 23]
    first = coverage.iloc[0]
    on_disk = sum(
        daily_file(CDF_DIR, "CHAMP", day) is not None
        for day in storm_days(
            pd.Timestamp("2003-10-29T00:11:00Z"), pd.Timestamp("2003-10-30T16:19:00Z")
        )
    )
    assert first["days_needed"] == 2 and first["days_found"] == on_disk >= 1
    assert first["track_records"] > 8000
    rows_by_group = dataset.groupby("group").size().to_dict()
    for _, record in coverage.iterrows():
        assert record["design_rows"] == rows_by_group.get(record["group"], 0)
    assert set(dataset["group"]) <= {11, 12}
    first_storm = dataset[dataset["group"] == 11]
    assert len(first_storm) > 0
    assert (first_storm["t0_utc"] >= pd.Timestamp("2003-10-29T06:11:00Z")).all()
    assert (first_storm["t0_utc"] <= pd.Timestamp("2003-10-30T16:19:00Z")).all()
    assert np.isfinite(dataset["target_value"]).all()
    assert "drv_hour" in dataset.columns

    again, coverage_again = build_dataset(
        storms,
        cdf_dir=CDF_DIR,
        satellite="CHAMP",
        reference_model=model,
        drivers=drivers,
        config=config,
        cache_dir=tmp_path,
        storm_rows=[19],
    )
    assert coverage_again.iloc[0]["cached"]
    pd.testing.assert_frame_equal(again, first_storm.reset_index(drop=True))

    design, record = build_storm_design(
        storms.loc[19],
        storms,
        cdf_dir=CDF_DIR,
        satellite="CHAMP",
        reference_model=model,
        drivers=None,
        config=config,
    )
    assert record.cached is False and len(design) == len(first_storm)
    assert not any(c.startswith("drv_") for c in design.columns)


def test_cache_key_distinguishes_storms_with_the_same_row_number():
    from polar_precursor.experiment.dataset import _cache_key

    config = load_config(ROOT / "configs/pilot.toml")
    a = _cache_key(
        config, "CHAMP", "2003-10-29T06:11:00+00:00", 6, has_drivers=True, has_oracle=True
    )
    b = _cache_key(
        config, "CHAMP", "2006-02-05T20:00:00+00:00", 6, has_drivers=True, has_oracle=True
    )
    c = _cache_key(
        config, "CHAMP", "2003-10-29T06:11:00+00:00", 6, has_drivers=False, has_oracle=False
    )
    assert len({a, b, c}) == 3


class _Flat:
    """A reference density that does not depend on anything."""

    label = "flat"

    def density(self, times, latitude_deg, longitude_deg, altitude_m) -> np.ndarray:
        return np.full(len(times), 3e-12)


def _synthetic_day(path: Path) -> pd.DataFrame:
    """What the reader returns for a daily file, from an invented orbit and density."""
    day = pd.Timestamp(path.name[len(FILE_PREFIX["CHAMP"]) :][:8], tz="UTC")
    times = pd.date_range(day, periods=1440, freq="min", name="time_utc")
    clock = times.hour + times.minute / 60.0
    return orbit("CHAMP", times).assign(
        density_kg_m3=3e-12 * (1.5 + np.sin(clock / 4.0)),
        density_orbitmean_kg_m3=3e-12,
        validity_flag=0,
    )


def test_a_day_that_arrives_later_is_read(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """A window built with a day missing must not stay that way once the day is on disk."""
    pytest.importorskip("pyarrow")
    monkeypatch.setattr(dataset_module, "read_dns_acc_cdf", _synthetic_day)
    raw = tmp_path / "raw"
    raw.mkdir()

    def arrive(day: str) -> None:
        (raw / f"{FILE_PREFIX['CHAMP']}{day}T000000_{day}T235959_0001.cdf").write_bytes(b"")

    def build(cache: str, inputs: str = ""):
        return build_tables(
            _storms(),
            cdf_dir=raw,
            satellite="CHAMP",
            reference_model=_Flat(),
            drivers=None,
            config=load_config(ROOT / "configs/pilot.toml"),
            extras=Extras(magnetic="dipole", inputs=inputs),
            storm_rows=[19],
            cache_dir=tmp_path / cache,
        )

    arrive("20031029")
    first = build("kept").coverage.iloc[0]
    assert (first["days_found"], first["days_needed"], first["cached"]) == (1, 2, False)
    assert build("kept").coverage.iloc[0]["cached"]
    arrive("20031030")
    second = build("kept")
    assert second.coverage.iloc[0]["days_found"] == 2 and not second.coverage.iloc[0]["cached"]
    assert len(second.design) > first["design_rows"] > 0
    pd.testing.assert_frame_equal(second.design, build("empty").design)
    assert not build("kept", inputs="other indices").coverage.iloc[0]["cached"]
    # Raw files may be deleted to free the disk; what was read from them stays.
    for file in raw.glob("*.cdf"):
        file.unlink()
    third = build("kept")
    assert third.coverage.iloc[0]["cached"] and third.coverage.iloc[0]["days_found"] == 2
    pd.testing.assert_frame_equal(third.design, second.design)


def test_a_broken_day_is_named(tmp_path: Path):
    pytest.importorskip("cdflib")
    broken = tmp_path / "CH_OPER_DNS_ACC_2__20031029T000000_20031029T235959_0001.cdf"
    broken.write_bytes(b"not a CDF")
    start = pd.Timestamp("2003-10-29", tz="UTC")
    with pytest.raises(dataset_module.UnreadableDay, match="20031029.*fetch it again"):
        dataset_module.load_storm_track(
            [broken], start, start + pd.Timedelta(1, "D"), reference_model=_Flat()
        )


def test_no_forecast_time_belongs_to_two_storms(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Two storms hours apart in one cluster: together exactly the samples of one long window."""
    monkeypatch.setattr(dataset_module, "read_dns_acc_cdf", _synthetic_day)
    for day in ("20031029", "20031030", "20031031"):
        name = f"{FILE_PREFIX['CHAMP']}{day}T000000_{day}T235959_0001.cdf"
        (tmp_path / name).write_bytes(b"")

    def build(starts: list[str], ends: list[str]) -> pd.DataFrame:
        storms = pd.DataFrame(
            {
                "disturbance_utc": pd.to_datetime(starts),
                "window_end_utc": pd.to_datetime(ends),
                "cluster": 11,
                "intensity": "extreme",
            },
            index=range(19, 19 + len(starts)),
        )
        built = build_tables(
            storms,
            cdf_dir=tmp_path,
            satellite="CHAMP",
            reference_model=_Flat(),
            drivers=None,
            config=load_config(ROOT / "configs/pilot.toml"),
            extras=Extras(magnetic="dipole"),
        )
        assert (built.coverage["days_needed"] == built.coverage["days_found"]).all()
        return built.design

    border = "2003-10-30T16:19Z"
    pair = build(["2003-10-29T06:11Z", border], [border, "2003-10-31T20:00Z"])
    whole = build(["2003-10-29T06:11Z"], ["2003-10-31T20:00Z"])
    key = ["t0_utc", "target_mid_utc"]
    assert not pair.duplicated(key).any()
    pair, whole = (d.sort_values(key).reset_index(drop=True) for d in (pair, whole))
    pd.testing.assert_frame_equal(pair[key], whole[key])
    np.testing.assert_allclose(pair["target_value"], whole["target_value"], atol=1e-9)
    second = pair["info_storm_row"] == 20.0
    assert (pair["t0_utc"][second] > pd.Timestamp(border)).all() and second.any()
    assert (pair["t0_utc"][~second] <= pd.Timestamp(border)).all()
    # and the second one still knows the passes before its own window
    assert pair["polar_north_lag3"][second].notna().iloc[0]
