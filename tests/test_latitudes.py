"""Eight more measurements from one latitude: the right segments, and the right latitude."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from polar_precursor.config import CrossValidation, ExperimentConfig, RidgeSettings
from polar_precursor.design.matrix import build_design
from polar_precursor.experiment.dataset import known_at_low_ends
from polar_precursor.experiment.latitudes import (
    CANDIDATES,
    CAP,
    LOW,
    WIDER,
    added_block,
    has_belts,
    scan,
    wider_control,
)
from polar_precursor.experiment.mechanism import OneWay, reversed_design
from polar_precursor.experiment.pipeline import with_needed_terms
from space_environment.analysis.passes import build_samples, segment_track

FIXTURES = Path(__file__).parent / "fixtures"
CONFIG = ExperimentConfig(
    name="latitudes",
    cv=CrossValidation(outer_folds=6, inner_folds=3),
    ridge=RidgeSettings(alphas=(1.0, 100.0)),
)
HOUR = pd.Timedelta(1, unit="h")


def drivers(t0: pd.Timestamp) -> dict[str, float]:
    """Nothing about the density, only the names that the full control asks for."""
    phase = 2.0 * np.pi * t0.hour / 24.0
    names = ("em_mem_3h", "em_mem_6h", "ap30_lag_0_3h", "dst_latest_hour_nt")
    return dict.fromkeys(names, float(np.sin(phase))) | {"em_valid_6h": 1.0}


def storm_design(track: pd.DataFrame, row: int, begin: pd.Timestamp, end: pd.Timestamp):
    passes = segment_track(track, band_latitude="latitude_deg")
    storms = pd.DataFrame(
        {"disturbance_utc": [begin], "window_end_utc": [end], "cluster": [row]}
        | {"intensity": ["strong"]},
        index=[row],
    )
    design = build_design(
        build_samples(passes),
        passes,
        storms=storms,
        satellite="CHAMP",
        lead_bin_edges_min=CONFIG.samples.lead_bin_edges_min,
        drivers=drivers,
    ).assign(info_storm_row=float(row))
    known = known_at_low_ends(passes, drivers, begin, end)
    named = passes.assign(satellite="CHAMP", storm_row=row)
    return design, pd.concat([named, known], axis=1), storms


def test_the_added_segments_are_those_of_the_polar_block():
    track = pd.read_csv(
        FIXTURES / "champ_track_20031029_60s.csv", index_col="time_utc", parse_dates=True
    )
    begin = pd.Timestamp("2003-10-29T00:00:00Z")
    design, passes, storms = storm_design(track, 3, begin, begin + 24 * HOUR)
    assert has_belts(passes) and not has_belts(passes[passes["band"] != "55-63"])
    names = [f"polar_{side}_lag{k}" for side in ("north", "south") for k in range(1, 5)]
    turned = reversed_design(design, passes, storms, CONFIG)
    for rows, back in ((design, False), (turned, True)):
        row = rows.iloc[len(rows) // 2]
        before = passes[passes["end_utc"] <= row["t0_utc"]]
        ends_in = "low" if back else "polar"
        newest = before[before["band"] == ends_in].iloc[-1]
        if back:
            side = "north" if newest["direction"] == "ascending" else "south"
        else:
            side = newest["hemisphere"]
        for belt, band in (("30-40", "30-40"), ("40-55", "mid"), ("55-63", "55-63")):
            block = added_block(rows, passes, belt, back=back)
            assert sorted(block.columns) == sorted(names) and block.index.equals(rows.index)
            on_the_way = before[before["band"] == band]
            way_in = on_the_way[on_the_way["end_utc"] <= newest["start_utc"]].iloc[-1]
            assert block.loc[row.name, f"polar_{side}_lag1"] == way_in["target_mean"]
        if not back:  # the belt that touches the cap is crossed minutes before it
            assert newest["start_utc"] - way_in["end_utc"] < pd.Timedelta(5, unit="min")


def travelling(seed: int, days: float = 2.5, crossing_min: float = 180.0) -> pd.DataFrame:
    """A polar orbit; every change of the density starts at the pole and is at 0 degrees 3 h on."""
    rng = np.random.default_rng(seed)
    begin = pd.Timestamp("2003-01-01", tz="UTC") + pd.Timedelta(10 * seed, unit="D")
    times = pd.date_range(begin, begin + pd.Timedelta(days, unit="D"), freq="60s")
    minute = np.arange(len(times), dtype=np.float64)
    turn = 2.0 * np.pi * minute / 93.0
    latitude = np.degrees(np.arcsin(np.sin(np.radians(87.0)) * np.sin(turn)))
    steps = rng.normal(size=len(times) + 400)
    state = np.zeros(len(steps))
    for k in range(1, len(steps)):  # remembers two hours
        state[k] = state[k - 1] * np.exp(-1 / 120.0) + steps[k]
    state /= state.std()
    delay = crossing_min * (1.0 - np.abs(latitude) / 90.0)
    ln = 0.2 * np.interp(minute + 400.0 - delay, np.arange(len(steps)), state)
    return pd.DataFrame(
        {
            "latitude_deg": latitude,
            "density_kg_m3": 1e-12 * np.exp(ln + rng.normal(0.0, 0.01, len(times))),
            "validity_flag": 0,
            "local_solar_time_h": np.where(np.cos(turn) > 0, 10.0, 22.0),
            "altitude_m": 4.0e5,
        },
        index=times,
    )


@pytest.fixture(scope="module")
def storms_with_a_wave() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    built = []
    for row in range(18):
        track = travelling(row)
        begin = track.index[0] + 8 * HOUR
        built.append(storm_design(track, row, begin, track.index[-1]))
    designs, passes, storms = (list(kind) for kind in zip(*built, strict=True))
    return (
        pd.concat(designs, ignore_index=True),
        pd.concat(passes, ignore_index=True),
        pd.concat(storms),
    )


def test_the_edge_of_the_cap_takes_a_part_of_what_the_cap_tells(storms_with_a_wave):
    design, passes, _ = storms_with_a_wave
    table = wider_control(design, passes, CONFIG).set_index("full control")
    assert list(table.index) == list(WIDER) and (table["n_storms"] == 18).all()
    losses = OneWay(with_needed_terms(design, ("Mc",)), CONFIG, ("B3c", "Mc")).losses()
    gain = table["relative_rmse_reduction"]
    first = 1.0 - np.sqrt(losses["Mc"].mean() / losses["B3c"].mean())
    assert gain["as registered"] == pytest.approx(first, rel=1e-12)
    # the wave is at 55-63 degrees minutes after the cap, at 30-40 after the middle latitudes
    assert gain["and 30-40"] == pytest.approx(gain["as registered"], rel=0.1)
    assert 0.5 * gain["as registered"] < gain["and 55-63"] < 0.9 * gain["as registered"]
    assert table["rmse_control"]["and 55-63"] < table["rmse_control"]["as registered"]


def test_what_travels_from_the_pole_is_seen_ever_closer_to_it(storms_with_a_wave):
    design, passes, storms = storms_with_a_wave
    turned = reversed_design(design, passes, storms, CONFIG)
    found = scan(design, turned, passes, CONFIG, n_resamples=500)
    table = found["latitudes"].set_index(["direction", "source_deg", "lead_bin"])
    gain = table["relative_rmse_reduction"]
    for way, candidates in CANDIDATES.items():
        assert set(gain[way].index.get_level_values("source_deg")) == set(candidates)
    ahead = gain["pole to equator"].unstack("source_deg")
    # an hour ahead the belt beside the cap says as much; later, the closer to the pole the better
    assert ahead.loc["60-105", "55-63"] > 0.95 * ahead.loc["60-105", CAP]
    for lead in ("105-150", "150-195", "195-240", "240-270"):
        order = ahead.loc[lead, list(CANDIDATES["pole to equator"])]
        assert order.is_monotonic_increasing and order.iloc[-1] > 1.5 * order.iloc[-2]
    assert gain["equator to pole"].abs().max() < 0.02  # the pole hears nothing from below
    shift = found["latitudes_shift"].set_index(["direction", "lead_bin"])
    grows = shift.loc[("pole to equator", "150-195 minus 60-105")]
    assert grows["difference"] > 0.05 and grows["ci_low"] > 0.0
    assert set(shift["measure"]) == {f"{CAP} minus 40-55", f"{LOW} minus 40-55"}
    assert (shift["n_storms"] == 18).all()
