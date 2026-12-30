"""Ahead or together: roles exchanged, late against early gains, the research questions."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.ladder import GROUP, INTENSITY, TARGET
from polar_precursor.design.matrix import build_design
from polar_precursor.experiment.benchmark import what_remains
from polar_precursor.experiment.dataset import known_at_low_ends
from polar_precursor.experiment.mechanism import (
    EARLY,
    LATE,
    OneWay,
    contrast,
    exchanged_roles,
    reversed_design,
    span,
)
from polar_precursor.experiment.questions import APART, answers
from polar_precursor.synthetic import DenseConfig, dense_design
from space_environment.analysis.passes import build_samples, segment_track

FIXTURES = Path(__file__).parent / "fixtures"
CONFIG = ExperimentConfig(name="mechanism")


@pytest.fixture(scope="module")
def day() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Design, passes and storm table of the real CHAMP day; the driver is the hour of t0."""
    track = pd.read_csv(
        FIXTURES / "champ_track_20031029_60s.csv", index_col="time_utc", parse_dates=True
    )
    passes = segment_track(track)
    storms = pd.DataFrame(
        {
            "disturbance_utc": [pd.Timestamp("2003-10-29T00:00:00Z")],
            "window_end_utc": [pd.Timestamp("2003-10-30T00:00:00Z")],
            "cluster": [7],
            "intensity": ["extreme"],
        },
        index=[3],
    )

    def clock(t0: pd.Timestamp) -> dict[str, float]:
        return {"hour": t0.hour + t0.minute / 60.0, "em_valid_6h": 1.0}

    design = build_design(
        build_samples(passes),
        passes,
        storms=storms,
        satellite="CHAMP",
        lead_bin_edges_min=CONFIG.samples.lead_bin_edges_min,
        drivers=clock,
    )
    window = storms.loc[3, ["disturbance_utc", "window_end_utc"]]
    known = known_at_low_ends(passes, clock, *window)
    passes = pd.concat([passes.assign(satellite="CHAMP", storm_row=3), known], axis=1)
    return design.assign(info_storm_row=3.0), passes, storms


def test_two_exchanges_give_the_roles_back(day):
    _, passes, _ = day
    again = exchanged_roles(exchanged_roles(passes))
    pd.testing.assert_series_equal(again["band"], passes["band"])
    polar, low = (passes["band"] == name for name in ("polar", "low"))
    assert (again["hemisphere"][polar] == passes["hemisphere"][polar]).all()
    assert (again["direction"][low] == passes["direction"][low]).all()


def test_the_reversed_design_forecasts_the_polar_cap(day):
    design, passes, storms = day
    turned = reversed_design(design, passes, storms, CONFIG)
    polar, low, mid = (passes[passes["band"] == name] for name in ("polar", "low", "mid"))
    assert len(turned) > 30 and set(turned["group"]) == {7}
    assert set(turned["target_value"]) <= set(polar["target_mean"])
    assert set(turned["t0_utc"]) <= set(low["end_utc"])
    assert turned["lead_time_min"].between(60.0, 270.0).all()
    # own history: the last polar passes; the added block: the last low-latitude ones
    row = turned.iloc[len(turned) // 2]
    before = passes[passes["end_utc"] <= row["t0_utc"]]
    assert row["low_lag1"] == before[before["band"] == "polar"]["target_mean"].iloc[-1]
    newest = before[before["band"] == "low"].iloc[-1]
    side = "north" if newest["direction"] == "ascending" else "south"
    assert row[f"polar_{side}_lag1"] == newest["target_mean"]
    # the matched control is the mid-latitude segment crossed on the way into that pass
    way_in = mid[mid["end_utc"] <= newest["start_utc"]].iloc[-1]
    assert row[f"mid_{side}_lag1"] == way_in["target_mean"]
    # the full control holds the rest of the orbit here too: both kinds of mid-latitude segment
    # and as many polar passes as there are low-latitude ones in the added block
    blocks = [f"mid_{way}{s}_lag{k}" for way in ("", "out_") for s in ("north", "south")
              for k in range(1, 5)]  # fmt: skip
    seen = before[before["band"] == "mid"]["target_mean"].tolist()
    assert sorted(row[blocks]) == sorted(seen[-16:])
    own = [f"{name}_lag{k}" for name, first in (("low_same", 1), ("low_other", 1),
           ("older_same", 3), ("older_other", 3)) for k in (first, first + 1)]  # fmt: skip
    seen = before[before["band"] == "polar"]["target_mean"].tolist()
    assert sorted(row[own]) == sorted(seen[-8:])
    # the drivers of its own forecast time, to the minute, and not of the polar pass before
    minute = turned["t0_utc"].dt.hour + turned["t0_utc"].dt.minute / 60.0
    np.testing.assert_allclose(turned["drv_hour"], minute)
    with pytest.raises(ValueError, match="prepare the data again"):
        reversed_design(
            design, passes.drop(columns=["drv_hour", "drv_em_valid_6h"]), storms, CONFIG
        )


def test_a_contrast_is_the_difference_of_two_gains():
    rng = np.random.default_rng(0)
    reference = rng.uniform(1.0, 2.0, size=40)
    noise = rng.normal(0.0, 0.02, size=(2, 40))
    first = (reference, reference * (0.8 + noise[0]) ** 2)  # a gain of 20 percent
    second = (reference, reference * (0.9 + noise[1]) ** 2)
    found = contrast(first, second, n_resamples=2_000, seed=1)
    assert found["first_gain"] == pytest.approx(0.2, abs=0.01)
    assert found["difference"] == pytest.approx(0.1, abs=0.01)
    assert found["ci_low"] > 0.08 and found["p_one_sided"] < 0.001
    same = contrast(first, first, n_resamples=2_000, seed=1)
    assert same["difference"] == same["ci_low"] == 0.0 and same["p_one_sided"] == 1.0


def test_the_gain_grows_with_lead_time_only_if_the_pole_leads_by_hours():
    """Half orbits of 46.5 min: a lead of one is under an hour, a lead of five nearly four."""
    config = ExperimentConfig(name="lead", ladder=("B3", "M"))
    growth = {}
    for lag in (1, 5):
        world = DenseConfig(
            n_storms=40, passes=80, polar_gain=0.6, polar_ar=0.95, polar_lag_steps=lag
        )
        way = OneWay(dense_design(world, seed=3), config, ("B3", "M"))
        late, early = (
            tuple(table[name].to_numpy() for name in ("B3", "M"))
            for table in (way.losses(LATE), way.losses(EARLY))
        )
        growth[lag] = contrast(late, early, n_resamples=2_000, seed=1)
    assert growth[5]["ci_low"] > 0.0 > growth[1]["ci_high"]
    assert min(found["second_gain"] for found in growth.values()) > 0.03  # both are real signals


def _write(folder: Path, name: str, **columns: list) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(columns).to_csv(folder / name, index=False)


@pytest.mark.parametrize(
    ("control", "p", "answer"),
    [
        ((0.05, 0.02, 0.08), 0.001, "specific"),
        ((0.029, 0.012, 0.044), 0.001, "a small share is specific"),
        ((0.029, 0.012, 0.044), 0.2, "not decided"),  # the test does not agree
        ((0.02, 0.004, 0.05), 0.001, "not decided"),
        ((0.004, 0.001, 0.007), 0.001, "less than 3%"),  # a world in which nothing travels
    ],
)
def test_the_questions_follow_their_rules(tmp_path, control, p, answer):
    value, low, high = control
    _write(
        tmp_path,
        "decision.csv",
        hypothesis=["H1", "H1b"],
        n_storms=[24, 24],
        relative_rmse_reduction=[0.09, value],
        ci_low=[0.07, low],
        ci_high=[0.12, high],
        p_permutation=[0.001, p],
    )
    _write(
        tmp_path / "genis",
        "timing.csv",
        baseline=["B3c", "B3c"],
        with_polar=["Mc", "Mc"],
        direction=["pole to equator", APART],
        n_storms=[24, 24],
        difference=[0.05, 0.01],
        ci_low=[0.02, -0.01],
        ci_high=[0.08, 0.03],
    )
    found = answers(tmp_path, CONFIG)
    assert found["answer"].tolist() == ["better", answer, "not decided", "not run", "not run"]
    assert found["value"].iloc[2] == 0.01  # the difference of the two directions, not one of them
    _write(
        tmp_path / "genis",
        "cross_satellite.csv",
        target_satellite=["both", "both", "CHAMP"],
        baseline=["B3c"] * 3,
        candidate=["Mc", "Mo", "Mo"],
        n_storms=[20, 20, 20],
        relative_rmse_reduction=[0.05, 0.04, 0.01],
        ci_low=[0.02, 0.01, -0.02],
        ci_high=[0.08, 0.07, 0.04],
    )
    _write(
        tmp_path / "genis",
        "remaining.csv",
        n_storms=[24],
        gain_over_B3c=[0.03],
        gain_over_B3g=[0.006],
        share_left=[0.2],
        ci_low=[0.1],
        ci_high=[0.4],
    )
    other, energy = (answers(tmp_path, CONFIG).iloc[k] for k in (3, 4))
    assert other["answer"] == "it survives" and other["value"] == 0.04
    assert energy["answer"] == "the energy explains a third or more" and energy["value"] == 0.2


@pytest.mark.parametrize(
    ("over_control", "over_energy", "left", "answer"),
    [
        (0.10, 0.10, 1.0, "most of it is left"),
        (0.10, 0.02, 0.2, "the energy explains a third or more"),
        (0.00, 0.00, None, "not decided"),  # nothing there of which a share could be left
    ],
)
def test_the_share_of_the_gain_that_the_energy_leaves(
    tmp_path, over_control, over_energy, left, answer
):
    rng = np.random.default_rng(4)
    storms, rows = 40, 2_000
    group = np.repeat(np.arange(storms), rows)
    size = np.repeat(rng.uniform(0.05, 0.15, storms), rows)
    design = pd.DataFrame(
        {
            GROUP: group,
            INTENSITY: "strong",
            "satellite": "CHAMP",
            TARGET: rng.normal(size=len(group)),
        }
    )

    def forecast(factor: float) -> np.ndarray:
        return design[TARGET].to_numpy() + factor * size * rng.normal(size=len(group))

    predictions = pd.DataFrame(
        {
            "B3c": forecast(1.0),
            "Mc": forecast(1.0 - over_control),
            "B3g": forecast(0.9),
            "Mg": forecast(0.9 * (1.0 - over_energy)),
        }
    )
    table = what_remains(design, predictions, CONFIG)
    if left is None:
        assert table[["ci_low", "ci_high"]].isna().all().all()
    else:
        assert table["share_left"].iloc[0] == pytest.approx(left, abs=0.1)
    (tmp_path / "genis").mkdir()
    table.to_csv(tmp_path / "genis/remaining.csv", index=False)
    assert answers(tmp_path, CONFIG)["answer"].iloc[4] == answer
    assert what_remains(design, predictions.drop(columns="Mg"), CONFIG).empty


def test_neighbouring_bins_are_named_by_the_minutes_they_cover():
    assert span(("150-195",)) == "150-195"
    assert span(("60-105", "105-150")) == "60-150"
