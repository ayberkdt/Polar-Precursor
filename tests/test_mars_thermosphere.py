"""Mars: clock against ERFA, gas physics, orbits, cutting of passes, a design without the future."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from mars_thermosphere.air import at_altitude, gravity, mass_density, scale_height_km
from mars_thermosphere.clock import (
    days_since_j2000,
    mars_year,
    solar_zenith_angle,
    sun_from_mars,
    true_solar_time,
)
from mars_thermosphere.design import DesignRules, build_design
from mars_thermosphere.kp import DATASET, find_columns, narrowed, read_kp, request_url
from mars_thermosphere.line import run_line
from mars_thermosphere.orbit import Orbit, low_points, period_s, secular_rates
from mars_thermosphere.passes import low_runs, pass_table
from mars_thermosphere.tides import wave_forecast
from mars_thermosphere.worlds import Law, made_passes
from measurement_value.bench import Settings
from space_environment.io.hapi import HapiInfo, read_hapi_info

FIXTURES = Path(__file__).parent / "fixtures"


# ------------------------------------------------------------------------ clock


def test_season_and_distance_agree_with_a_planetary_theory():
    """ERFA's plan94 and the spin axis of Mars, 1996-2029; see research/02_mars_next_pass/kanit."""
    table = pd.read_csv(FIXTURES / "mars_sun_erfa.csv")
    sun = sun_from_mars(pd.DatetimeIndex(pd.to_datetime(table["time_utc"], utc=True)))
    off = (sun.ls_deg - table["ls_deg"].to_numpy() + 180.0) % 360.0 - 180.0
    assert len(table) == 72 and np.abs(off).max() < 0.007
    assert np.abs(sun.distance_au - table["distance_au"].to_numpy()).max() < 3e-4


def test_years_begin_when_they_began():
    """First day of Mars Years 32 to 39, as the archives count them."""
    starts = [
        "2013-07-31", "2015-06-18", "2017-05-05", "2019-03-23",
        "2021-02-07", "2022-12-26", "2024-11-12", "2026-09-30",
    ]  # fmt: skip
    after = pd.DatetimeIndex(starts, tz="UTC") + pd.Timedelta(1, unit="D")
    before = pd.DatetimeIndex(starts, tz="UTC")
    assert mars_year(after).tolist() == list(range(32, 40))
    assert mars_year(before).tolist() == list(range(31, 39))


def test_noon_is_where_the_sun_stands_highest():
    when = pd.DatetimeIndex(np.repeat(pd.Timestamp("2018-06-10T07:00", tz="UTC"), 720))
    lon = np.arange(0.0, 360.0, 0.5)
    hour = true_solar_time(when, lon)
    angle = solar_zenith_angle(sun_from_mars(when).ls_deg, np.zeros(720), hour)
    assert hour[np.argmin(angle)] == pytest.approx(12.0, abs=0.02)
    # a quarter turn to the east the clock shows six hours more
    assert (true_solar_time(when[:1], np.array([90.0])) - hour[:1]) % 24.0 == pytest.approx(6.0)
    # at the solstice the Sun stands over 25.19 degrees north
    summer = solar_zenith_angle(np.array([90.0]), np.array([25.19]), np.array([12.0]))
    assert summer[0] == pytest.approx(0.0, abs=0.01)


def test_leap_seconds_and_old_dates():
    t = days_since_j2000(
        pd.DatetimeIndex(["2000-01-01T12:00Z", "2016-12-31T23:59:59Z", "2017-01-01T00:00:00Z"])
    )
    assert t[0] * 86400 == pytest.approx(64.184, abs=1e-4)
    assert (t[2] - t[1]) * 86400 == pytest.approx(2.0, abs=1e-3)  # one of them is the leap second
    with pytest.raises(ValueError, match="1990"):
        days_since_j2000(pd.DatetimeIndex(["1989-12-31T00:00Z"]))


# -------------------------------------------------------------------- gas, orbit


def test_mass_gravity_and_scale_height_by_hand():
    assert mass_density({"co2": np.array([1e9]), "o": np.array([0.0])})[0] == pytest.approx(
        1e15 * 44.0095 * 1.66053906660e-27
    )
    with pytest.raises(ValueError, match="no mass"):
        mass_density({"xe": np.array([1.0])})
    assert gravity(0.0) == pytest.approx(3.728, abs=0.001)  # 42828.37 / 3389.5^2
    # R T / (M g) with R = 8.314462618 J/mol/K
    by_mole = 8.314462618 * 200.0 / (0.0440095 * float(gravity(120.0))) / 1e3
    assert scale_height_km(200.0, 44.0095, 120.0) == pytest.approx(by_mole, rel=1e-6)


def test_a_profile_is_read_off_only_where_it_was_measured():
    z = np.linspace(170.0, 260.0, 60)
    rho = 3e-12 * np.exp(-(z - 200.0) / 15.0)
    found = at_altitude(z, rho, 200.0)
    assert np.exp(found.ln_density) == pytest.approx(3e-12)
    assert found.scale_height_km == pytest.approx(15.0) and found.scatter < 1e-10
    assert np.isnan(at_altitude(z, rho, 165.0).ln_density)  # below the lowest point
    assert np.isnan(at_altitude(z[:4], rho[:4], 172.0).ln_density)  # four points
    holes = np.where(np.arange(60) % 2, rho, np.nan)
    assert np.exp(at_altitude(z, holes, 200.0).ln_density) == pytest.approx(3e-12)


def test_the_orbit_turns_as_the_textbook_says():
    science = Orbit()
    assert period_s(science.semi_major_km) / 3600 == pytest.approx(4.49, abs=0.01)
    node, argument = secular_rates(7000.0, 0.1, 90.0)
    assert node == pytest.approx(0.0, abs=1e-12) and argument < 0.0
    assert secular_rates(7000.0, 0.1, np.degrees(np.arcsin(2 / np.sqrt(5))))[1] == pytest.approx(
        0.0, abs=1e-9
    )
    table = low_points(science, pd.Timestamp("2015-02-10", tz="UTC"), 3000)
    assert table["latitude_deg"].abs().max() <= 75.0 + 1e-9
    assert table["latitude_deg"].max() > 74.9 and table["latitude_deg"].min() < -74.9
    shift = (table["longitude_deg"].diff().iloc[1] + 360.0) % 360.0
    assert shift == pytest.approx(360.0 - 65.7, abs=0.1)  # a fifth of a turn to the west


def test_the_wave_forecast_finds_a_pattern_and_ignores_scatter():
    rng = np.random.default_rng(3)
    lon = np.cumsum(np.full(30, -65.7)) % 360.0
    target = np.linspace(0.0, 350.0, 36)

    def truth(x: np.ndarray) -> np.ndarray:
        return 0.4 * np.cos(np.radians(2 * x - 50.0)) + 0.2 * np.sin(np.radians(3 * x))

    found = wave_forecast(lon, 1.7 + truth(lon) + 0.02 * rng.normal(size=30), target)
    assert np.corrcoef(found, truth(target))[0, 1] > 0.97  # the mean level, 1.7, is not repeated
    noise = [wave_forecast(lon, 0.2 * rng.normal(size=30), target).std() for _ in range(50)]
    assert np.mean(noise) < 0.12
    assert (wave_forecast(lon[:5], truth(lon[:5]), target) == 0.0).all()


# ------------------------------------------------------------- record and passes


def flight(hours: float = 30.0) -> pd.DataFrame:
    """A made record: an ellipse of 4.5 h, a known density, more gas on the way out."""
    times = pd.date_range("2016-03-01", periods=int(hours * 900), freq="4s", tz="UTC")
    phase = (np.arange(len(times)) * 4.0 / (4.5 * 3600.0) + 0.5) % 1.0 - 0.5  # 0 at the low point
    z = 150.0 + 6050.0 * np.sin(np.pi * phase) ** 2
    outbound = phase > 0.0
    co2 = 1e9 * np.exp(-(z - 150.0) / 12.0) * np.where(outbound, 3.0, 1.0)
    return pd.DataFrame(
        {
            "altitude_km": z,
            "latitude_deg": np.clip(400.0 * phase, -75, 75),
            "longitude_deg": (-np.arange(len(times)) * 4.0 * 360.0 / 88775.0) % 360.0,
            "co2": np.where(z < 500, co2, np.nan),
            # one particle: as good as nothing, but the reader takes zero for "not measured"
            **{gas: np.where(z < 500, 1.0, np.nan) for gas in ("o", "n2", "co", "ar")},
            "euv_17_22": 2e-3,
        },
        index=times.rename("time_utc"),
    )


def test_passes_are_cut_and_read_on_the_way_in():
    record = flight()
    table = pass_table(record, reference_km=200.0, extra=("euv_17_22",))
    assert len(table) == 6  # the first low point is the first line: no way in
    expected = np.log(1e9 * np.exp(-50.0 / 12.0) * 1e6 * 44.0095 * 1.66053906660e-27)
    assert table["ln_density"].to_numpy() == pytest.approx(expected, abs=1e-6)
    assert table["scale_height_km"].to_numpy() == pytest.approx(12.0, abs=1e-5)
    assert (table["latitude_deg"] < 0).all()  # where the way in crosses 200 km
    assert (table["end_utc"] > table.index).all() and (table["crossing_utc"] < table.index).all()
    assert table["euv_17_22"].to_numpy() == pytest.approx(2e-3)
    assert np.isnan(pass_table(record, reference_km=140.0)["ln_density"]).all()


def test_a_hole_around_the_low_point_ends_the_pass():
    record = flight()
    low = int(np.flatnonzero(record["altitude_km"].to_numpy() < 150.05)[-1])
    times = pd.DatetimeIndex(record.index)
    z = record["altitude_km"].to_numpy()
    whole = low_runs(times, z, low_km=400.0, max_gap_s=120.0)
    keep = np.ones(len(z), dtype=bool)
    keep[low - 60 : low + 60] = False
    cut = low_runs(times[keep], z[keep], low_km=400.0, max_gap_s=120.0)
    assert len(cut) == len(whole) - 1


#: Our name -> (name in the archive, unit).
NAMES = {
    "altitude_km": ("SPICE_spacecraft_altitude_aeroid", "km"),
    "latitude_deg": ("SPICE_spacecraft_latitude_GEO", "deg"),
    "longitude_deg": ("SPICE_spacecraft_longitude_GEO", "deg"),
    **{gas: (f"NGIMS_{gas.upper()}_density", "cm^-3") for gas in ("co2", "o", "n2", "co", "ar")},
    "euv_17_22": ("LPW_EUV_irradiance_17_22", "W/m^2"),
}


def archive_header() -> dict:
    """The header as the server writes it: a fill, and a precision and a mark beside a density."""

    def column(name: str, unit: str | None, **more: object) -> dict:
        return {"name": name, "type": "double", "units": unit, "fill": "-1.0E31", **more}

    parameters: list[dict] = [
        {"name": "Time", "type": "isotime", "units": "UTC", "fill": None, "length": 24},
        column("SPICE_spacecraft_attitude_GEO", None, size=[3]),
    ]
    for name, unit in NAMES.values():
        parameters.append(column(name, unit))
        if name.startswith("NGIMS"):
            parameters.append(column(f"{name}_precision", "%"))
            mark = column(f"{name}_data_quality", None, type="string", fill=None, length=16)
            parameters.append(mark)
        elif name.startswith("LPW"):
            parameters.append(column(f"{name}_data_quality", None))
    return {"HAPI": "2.0", "parameters": parameters}


def archive_lines(record: pd.DataFrame, asked: HapiInfo, marks: dict[int, str]) -> str:
    """The record as the server would send it; line 3 holds upper limits (precision -1)."""
    ours = {theirs: name for name, (theirs, _) in NAMES.items()}
    lines = []
    for k, (when, row) in enumerate(record.iterrows()):
        cells = [f"{when:%Y-%m-%dT%H:%M:%S}.000Z"]
        for p in asked.parameters[1:]:
            if p.name.endswith("_precision"):
                cells.append("-1.0" if k == 3 else "12.0")
            elif p.name.endswith("_data_quality"):
                cells.append(marks.get(k, "IV") if p.type == "string" else "0.0")
            else:
                value = float(row[ours[p.name]])
                cells.append("-1.0E31" if np.isnan(value) else repr(value))
        lines.append(",".join(cells))
    return "\n".join(lines) + "\n"


def test_the_archive_is_read_by_name_and_its_marks_are_heeded(tmp_path):
    record = flight(1.0).iloc[:200]
    header = tmp_path / "info.json"
    header.write_text(json.dumps(archive_header()))
    parsed = read_hapi_info(header)
    columns = find_columns(parsed.column_names)
    assert columns["altitude_km"] == "SPICE_spacecraft_altitude_aeroid"  # not the attitude
    asked = narrowed(parsed, columns)
    data = tmp_path / "data.csv"
    data.write_text(archive_lines(record, asked, {5: "UR", 6: "OU", 7: "IU"}))
    got = read_kp(data, asked)
    assert set(got.columns) == {*record.columns}
    low = (record["altitude_km"] < 500).to_numpy()
    assert got["co2"].isna().to_numpy()[[3, 5, 6]].all()  # upper limit, unreliable, outbound
    fine = low & ~np.isin(np.arange(200), [3, 5, 6])
    assert got["co2"].to_numpy()[fine] == pytest.approx(record["co2"].to_numpy()[fine])
    url = request_url(columns, parsed, "2016-03-01T00:00:00Z", "2016-03-02T00:00:00Z")
    assert f"id={DATASET}" in url and "attitude" not in url
    order = url.split("parameters=")[1].split("&")[0].split(",")
    known = [p.name for p in parsed.parameters]
    assert order == sorted(order, key=known.index)  # HAPI wants the order of the archive
    with pytest.raises(ValueError, match="co2"):
        find_columns([c for c in parsed.column_names if "CO2" not in c])


@pytest.fixture
def script(monkeypatch, tmp_path):
    """``scripts/mars_gecis.py`` with an archive that holds two days of a made flight."""
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import mars_gecis

    record = flight(48.0)
    header = json.dumps(archive_header())
    asked_for = []

    def fetch(url: str, target: Path, *, check) -> None:
        asked_for.append(url)
        target.parent.mkdir(parents=True, exist_ok=True)
        if "/info?" in url:
            target.write_text(header)
        else:
            query = dict(part.split("=") for part in url.split("?")[1].split("&"))
            begin, end = (pd.Timestamp(query[k]) for k in ("time.min", "time.max"))
            part = record[(record.index >= begin) & (record.index < end)]
            path = tmp_path / "info.json"
            path.write_text(header)
            parsed = read_hapi_info(path)
            asked = narrowed(parsed, find_columns(parsed.column_names))
            target.write_text(archive_lines(part, asked, {}))
        check(target)

    monkeypatch.setattr(mars_gecis, "fetch", fetch)
    monkeypatch.setattr(mars_gecis, "CHUNK_DAYS", 1)
    mars_gecis.asked_for = asked_for
    return mars_gecis


def test_the_download_keeps_passes_and_not_the_record(script, tmp_path):
    """Two pieces of a day; the pass that lies on their border is there once."""
    assert script.download("2016-03-01", "2016-03-02", tmp_path, keep=False) == 0
    assert len(script.asked_for) == 3  # the header and two pieces
    assert not list((tmp_path / "raw/maven").glob("*.csv"))
    ledger = pd.read_csv(tmp_path / "interim/maven/parcalar.csv")
    assert len(ledger) == 2 and ledger["sha256"].str.len().tolist() == [64, 64]
    whole = pass_table(flight(48.0), reference_km=200.0)
    kept = script.load_passes(tmp_path, 200.0)
    assert len(kept) == len(whole) and kept.index.is_unique
    np.testing.assert_allclose(kept["ln_density"], whole["ln_density"], atol=1e-6)
    assert script.load_passes(tmp_path, 160.0)["ln_density"].notna().all()
    assert script.download("2016-03-01", "2016-03-02", tmp_path, keep=False) == 0
    assert len(script.asked_for) == 3  # nothing is fetched twice


def test_what_is_closed_stays_closed(script, tmp_path):
    script.download("2016-03-01", "2016-03-02", tmp_path, keep=False)
    passes = script.load_passes(tmp_path, 200.0)
    line = script.load_line()
    line["closed"]["open_until"] = "2016-03-01"
    known = script.open_part(passes, line)
    assert 0 < len(known) < len(passes)
    assert known.index.max() < pd.Timestamp("2016-03-02", tz="UTC")
    shown = script.geometry(passes)
    assert not [c for c in shown.columns if "density" in c or "yogunluk" in c]
    assert shown["gecis"].tolist() == [len(passes)] and shown["160_km_altina_inen"].iloc[0] == 1.0


# ------------------------------------------------------------------------ design


def test_nothing_measured_after_the_forecast_enters_it():
    passes, dust = made_passes(2, sols=200.0)
    design = build_design(passes, dust=dust)
    when = design["t0_utc"].iloc[len(design) // 3]
    later = passes.index >= when
    spoiled = passes.copy()
    spoiled.loc[later, ["ln_density", "euv_170_220", "scatter"]] = [5.0, 9.0, 0.01]
    dust_later = dust.copy()
    dust_later[dust.index + pd.Timedelta(1, unit="D") > when] = 99.0
    again = build_design(spoiled, dust=dust_later)
    known = [c for c in design.columns if c.startswith(("own_", "wave_", "sun_", "dust_", "last_"))]
    before = design["t0_utc"] <= when
    assert before.sum() > 300 and len(known) > 20
    pd.testing.assert_frame_equal(
        design.loc[before, known].reset_index(drop=True),
        again.loc[again["t0_utc"] <= when, known].reset_index(drop=True),
    )


def test_rows_stay_inside_their_block_and_lead_time():
    passes, _ = made_passes(4, sols=400.0)
    rules = DesignRules()
    design = build_design(passes, rules)
    lead = design["info_lead_sols"]
    label = design["lead_bin"]
    assert lead[label == "next pass"].max() < 0.25
    for name, sols in rules.leads[1:]:
        assert lead[label == name].between(sols, sols + 1.0).all()
    window = design.groupby("group").agg(a=("t0_utc", "min"), b=("target_mid_utc", "max"))
    ended = window["b"].shift()  # of the block before
    gaps = ((window["a"] - ended) / pd.Timedelta(1, unit="D")).dropna()
    assert gaps.min() > 10.0  # ten sols are 10.27 days
    assert not [c for c in design.columns if c.startswith(("sun_euv", "dust_"))]


def test_passes_without_a_clean_density_are_left_out():
    passes, _ = made_passes(5, sols=150.0)
    passes.iloc[100:110, passes.columns.get_loc("scatter")] = 2.0
    design = build_design(passes)
    bad = passes.index[100:110]
    assert not design["target_mid_utc"].isin(bad).any()
    assert design[["target_value", "last_density"]].notna().all().all()


@pytest.mark.parametrize(
    ("law", "expected"),
    [
        (Law(memory=0.0, waves=0.0, sun=0.0, dust=0.0), {"2 waves": False, "4 dust": False}),
        (Law(waves=0.35), {"1 memory": True, "2 waves": True}),
        (Law(dust=4.0, dust_lag_sols=10.0), {"4 dust": True}),
    ],
)
def test_the_line_finds_what_is_there_and_nothing_else(law, expected):
    passes, dust = made_passes(11, law, sols=1300.0)
    outcome, saved = run_line(
        build_design(passes, dust=dust), Settings(resamples=300), resamples=40
    )
    helps = outcome.answers.set_index("question")["answer"] == "it helps"
    assert {k: bool(helps[k]) for k in expected} == expected
    assert helps["5 practice"]
    assert (saved["passes_saved"] > 0.0).all() or law.memory > 0.0
