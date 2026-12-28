"""Published models as forecasts: the right indices, nothing from after t0, the right averages."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from space_environment.analysis.empirical_models import (
    Dtm2020Model,
    Jb2008Model,
    LiuStormResponse,
    StormNrlmsis,
    ThreeHourly,
    forecast_columns,
    pass_means,
    swami_available,
)
from space_environment.analysis.passes import build_samples, segment_track
from space_environment.analysis.reference_density import (
    REFERENCE_COLUMN,
    QuietNrlmsisReference,
    add_reference_density,
    pymsis_available,
)
from space_environment.io.gfz import GfzDailyTable
from space_environment.io.set_jb2008 import read_dtcfile, read_solfsmy
from space_environment.physics.space_weather import GfzIndexProvider, dtc_at, jb2008_solar_inputs

FIXTURES = Path(__file__).parent / "fixtures"
NOON = pd.Timestamp("2003-10-29T12:00:00Z")
needs_msis = pytest.mark.skipif(not pymsis_available(), reason="pymsis not installed")


@pytest.fixture(scope="module")
def provider() -> GfzIndexProvider:
    return GfzIndexProvider.from_file(FIXTURES / "gfz_kp_ap_f107_2003H2_excerpt.txt")


@pytest.fixture(scope="module")
def jacchia() -> Jb2008Model:
    return Jb2008Model(
        read_solfsmy(FIXTURES / "solfsmy_2003_doy290_315_excerpt.txt"),
        read_dtcfile(FIXTURES / "dtcfile_2003_doy290_315_excerpt.txt"),
    )


@pytest.fixture(scope="module")
def track(provider) -> pd.DataFrame:
    pytest.importorskip("pymsis")
    table = pd.read_csv(
        FIXTURES / "champ_track_20031029_60s.csv", index_col="time_utc", parse_dates=True
    )
    return add_reference_density(table, QuietNrlmsisReference(provider))


def _naive(times: pd.DatetimeIndex) -> np.ndarray:
    return times.tz_localize(None).to_numpy().astype("datetime64[ns]")


def test_measured_ap_slots_are_those_of_the_index_provider(provider):
    rng = np.random.default_rng(0)
    seconds = np.sort(rng.integers(0, 40 * 86400, 60))
    times = pd.DatetimeIndex(pd.Timestamp("2003-10-10T00:00:00Z") + pd.to_timedelta(seconds, "s"))
    slots = StormNrlmsis(provider).ap_array(_naive(times), None)
    expected = [provider.get(t.to_pydatetime()).nrlmsis_ap_array(storm_mode=True) for t in times]
    np.testing.assert_allclose(slots[:, 1:], np.array(expected)[:, 1:])


def test_a_forecast_holds_the_last_complete_ap_interval(provider):
    """29 Oct 2003: 06-09 UT brought ap 400 after 27; at 07:00 nobody knew."""
    model = StormNrlmsis(provider)
    ap = ThreeHourly.of(provider, "ap")
    target = pd.DatetimeIndex([pd.Timestamp("2003-10-29T10:00:00Z")])
    issued = pd.DatetimeIndex([pd.Timestamp("2003-10-29T07:00:00Z")])
    known = model.ap_array(_naive(target), _naive(issued))[0]
    measured = model.ap_array(_naive(target), None)[0]
    last = ap.values[ap.slot(_naive(issued))[0] - 1]
    assert known[1] == known[2] == known[3] == last  # 09-12, 06-09 and 03-06 UT
    assert measured[2] == 400.0 and last < 100.0
    # The same values as if the later intervals had never been published.
    cut = GfzDailyTable(
        tuple(
            replace(r, ap=(*r.ap[:2], *([r.ap[1]] * 6))) if r.day.date() == issued[0].date() else r
            for r in provider.table.records
        ),
        "cut",
    )
    altered = StormNrlmsis(GfzIndexProvider(cut)).ap_array(_naive(target), _naive(issued))[0]
    np.testing.assert_array_equal(altered, known)


def test_jacchia_inputs_follow_the_documented_lags_and_the_issue_time(jacchia):
    times = pd.DatetimeIndex([NOON, NOON + pd.Timedelta(7, "h")])
    inputs = jacchia._solar_inputs(_naive(times))
    expected = jb2008_solar_inputs(jacchia.solar, NOON.to_pydatetime())
    assert {k: v[0] for k, v in inputs.items()} == {k: getattr(expected, k) for k in inputs}
    measured = jacchia._temperature_change(_naive(times), None)
    assert measured[0] == pytest.approx(dtc_at(jacchia.dtc, NOON.to_pydatetime(), interpolate=True))
    issued = pd.DatetimeIndex([NOON + pd.Timedelta(20, "min")] * 2)
    held = jacchia._temperature_change(_naive(times), _naive(issued))
    assert (held == jacchia.dtc.loc[NOON - pd.Timedelta(1, "h")]).all()


@needs_msis
def test_models_follow_the_storm_day(track, provider, jacchia):
    good = (track["validity_flag"] == 0).to_numpy()
    place = [track[c].to_numpy() for c in ("latitude_deg", "longitude_deg", "altitude_m")]
    observed = track["density_kg_m3"].to_numpy()
    quiet = np.log(observed / track[REFERENCE_COLUMN].to_numpy())[good]
    for model in (StormNrlmsis(provider), jacchia):
        density = model.density(pd.DatetimeIndex(track.index), *place)
        error = np.log(observed / density)[good]
        assert np.isfinite(density).all()
        assert error.std() < 0.75 * quiet.std()  # a storm model beats the quiet one
        assert 0.7 < np.exp(error.mean()) < 1.1


@needs_msis
def test_liu_response_is_the_published_sum(track, provider):
    memory = pd.Series(4.0, index=pd.date_range("2003-10-28", "2003-10-31", freq="min", tz="UTC"))
    memory.loc["2003-10-29T12:00:00Z":] = 10.0
    reference = QuietNrlmsisReference(provider)
    model = LiuStormResponse(memory, reference)
    when = pd.DatetimeIndex([NOON + pd.Timedelta(4, "h")])
    place = (np.array([10.0]), np.array([30.0]), np.array([4.0e5]))  # 18 h local time: 3 h lag
    ambient = reference.density(when, *place)[0]
    assert model.density(when, *place)[0] == pytest.approx(ambient + 0.5e-12 * 10.0)
    early = pd.DatetimeIndex([NOON - pd.Timedelta(1, "h")])
    assert model.density(when, *place, known_at=early)[0] == pytest.approx(ambient + 0.5e-12 * 4.0)
    assert np.isnan(model.density(when, np.array([60.0]), *place[1:])[0])


@needs_msis
def test_forecast_columns_are_pass_means_with_the_right_issue_time(track, provider):
    segments = segment_track(track, reference=REFERENCE_COLUMN)
    samples = build_samples(segments)
    model = StormNrlmsis(provider)
    columns = forecast_columns(track, segments, samples, [model])
    row = samples.iloc[40]
    wanted = segments.set_index("segment_id").loc[row["target_segment"]]
    part = track.loc[wanted["start_utc"] : wanted["end_utc"]]
    issue = pd.DatetimeIndex([row["t0_utc"]] * len(part))
    place = [part[c].to_numpy() for c in ("latitude_deg", "longitude_deg", "altitude_m")]
    by_hand = np.log(
        model.density(pd.DatetimeIndex(part.index), *place, known_at=issue)
        / part[REFERENCE_COLUMN].to_numpy()
    ).mean()
    assert columns["emp_known_msis"].iloc[40] == pytest.approx(by_hand)
    assert (columns["emp_known_msis"] != columns["emp_oracle_msis"]).any()
    # the target itself is the mean of ln(observed / reference): same definition
    whole = pass_means(track, segments, segments, model)
    assert len(whole) == len(segments) and np.isfinite(whole).all()


@needs_msis
def test_dtm_adapter_passes_documented_arguments(provider):
    seen: list[dict[str, float]] = []

    def run(**arguments: float) -> SimpleNamespace:
        seen.append(arguments)
        return SimpleNamespace(dens=4.0e-15)

    model = Dtm2020Model(provider, engine=SimpleNamespace(run=run))
    times = pd.DatetimeIndex([NOON])
    density = model.density(times, np.array([5.0]), np.array([-30.0]), np.array([4.0e5]))
    assert density[0] == pytest.approx(4.0e-12)  # g/cm3 to kg/m3
    call = seen[0]
    record = provider.table.by_day()[NOON.floor("D").to_pydatetime()]
    assert call["altitude"] == 400.0 and call["longitude"] == 330.0
    assert call["local_time"] == pytest.approx(10.0) and call["day_of_year"] == pytest.approx(302.5)
    assert call["kp1"] == record.kp[3]  # the interval before 12-15 UT
    with pytest.raises(ValueError, match="unit"):
        Dtm2020Model(provider, engine=SimpleNamespace(run=run), to_kg_m3=1.0).density(
            times, np.array([5.0]), np.array([-30.0]), np.array([4.0e5])
        )


@pytest.mark.skipif(swami_available(), reason="swami is installed here")
def test_dtm_needs_its_package(provider):
    with pytest.raises(ImportError, match="licence"):
        Dtm2020Model(provider)
