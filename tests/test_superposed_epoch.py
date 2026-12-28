"""Superposed epoch grids: a track with known delays, and the real CHAMP day of 2003-10-29."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from space_environment.analysis.superposed_epoch import (
    EpochGrid,
    band_curves,
    composite,
    storm_grid,
)

FIXTURES = Path(__file__).parent / "fixtures"
BANDS = {"high": (63.0, 90.0), "low": (0.0, 30.0)}


def _track(epoch: pd.Timestamp, seed: int, *, high_h: float = 0.5, low_h: float = 4.0):
    """A polar orbit through a disturbance that starts later at low latitudes."""
    rng = np.random.default_rng(seed)
    seconds = np.arange(-12 * 3600, 40 * 3600, 10.0)
    index = pd.DatetimeIndex(epoch + pd.to_timedelta(seconds, unit="s"), name="time_utc")
    phase = seconds / (93.0 * 60.0) + rng.uniform()
    latitude = 87.0 * (2.0 / np.pi) * np.arcsin(np.sin(2.0 * np.pi * phase))
    delay = low_h + (high_h - low_h) * np.clip(np.abs(latitude) / 87.0, 0.0, 1.0)
    hours = seconds / 3600.0
    rise = np.where(hours > delay, 1.0 - np.exp(-(hours - delay) / 3.0), 0.0)
    level = rng.normal(0.0, 0.3) + 0.002 * latitude  # removed by the pre-epoch reference
    value = level + 0.8 * rise + rng.normal(0.0, 0.02, len(seconds))
    return pd.DataFrame({"latitude": latitude, "value": value}, index=index)


def test_known_delays_come_back_in_the_right_order():
    epochs = [pd.Timestamp("2003-01-01", tz="UTC") + pd.Timedelta(20 * i, "D") for i in range(12)]
    grids = [
        storm_grid(_track(epoch, i), epoch, value="value", latitude="latitude")
        for i, epoch in enumerate(epochs)
    ]
    assert grids[0].shape == (60, 56)
    curves = band_curves(grids, BANDS, n_resamples=300)
    high, low = curves["high"], curves["low"]
    # 63-87 degrees are reached 0.5-1.5 h after the epoch, 0-30 degrees 2.8-4.0 h after it
    assert high.arrival_h() in (1.5, 3.0)
    assert low.arrival_h() in (4.5, 6.0)
    assert high.arrival_h() < low.arrival_h()
    before = low.hour < 0.0
    assert np.nanmax(np.abs(low.mean[before])) < 0.02  # the storm's own level is gone
    assert low.mean[-25] == pytest.approx(0.8, abs=0.05)
    assert (low.low <= low.mean + 1e-12)[np.isfinite(low.low)].all()
    assert low.n_storms.max() == 12
    grid = composite(grids, min_storms=13)
    assert np.isnan(grid).all()  # no cell was seen by thirteen of twelve storms


def test_a_quiet_track_never_arrives():
    epochs = [pd.Timestamp("2004-01-01", tz="UTC") + pd.Timedelta(9 * i, "D") for i in range(6)]
    grids = []
    for i, epoch in enumerate(epochs):
        track = _track(epoch, 50 + i, high_h=1e3, low_h=1e3)
        grids.append(storm_grid(track, epoch, value="value", latitude="latitude"))
    curves = band_curves(grids, BANDS, n_resamples=300)
    assert np.isnan(curves["high"].arrival_h(hold=3))


def test_storms_count_equally_whatever_their_sampling():
    epoch = pd.Timestamp("2003-01-01", tz="UTC")
    dense, sparse = _track(epoch, 1), _track(epoch, 2, low_h=8.0)
    one = band_curves(
        [
            storm_grid(dense, epoch, value="value", latitude="latitude"),
            storm_grid(sparse, epoch, value="value", latitude="latitude"),
        ],
        BANDS,
        n_resamples=50,
    )["low"]
    alone = [
        band_curves([storm_grid(t, epoch, value="value", latitude="latitude")], BANDS)["low"].mean
        for t in (dense, sparse)
    ]
    both = np.isfinite(alone[0]) & np.isfinite(alone[1])
    assert one.mean[both] == pytest.approx(np.mean(alone, axis=0)[both])


def test_real_halloween_day_reaches_the_pole_before_the_equator():
    track = pd.read_csv(
        FIXTURES / "champ_track_20031029_60s.csv", index_col="time_utc", parse_dates=True
    )
    track["value"] = np.log(track["density_kg_m3"])
    epoch = pd.Timestamp("2003-10-29T06:11:00Z")  # shock; plans/01, "29 Ekim 2003 önizlemesi"
    grid = EpochGrid(first_h=-6.0, last_h=16.5, min_records=1)
    cells = storm_grid(track, epoch, value="value", latitude="latitude_deg", grid=grid)
    curves = band_curves([cells], BANDS, grid=grid, n_resamples=10)
    high, low = curves["high"], curves["low"]

    def first_above(curve, level):
        return float(curve.hour[(curve.hour >= 0.0) & (curve.mean > level)][0])

    assert first_above(high, 0.4) < first_above(low, 0.4)


def test_grid_and_bands_are_checked():
    with pytest.raises(ValueError, match="before the epoch"):
        EpochGrid(first_h=0.0)
    with pytest.raises(ValueError, match="evenly"):
        EpochGrid(step_h=1.7)
    with pytest.raises(ValueError, match="holds no cell"):
        band_curves([np.zeros((60, 56))], {"none": (1.0, 1.2)})
