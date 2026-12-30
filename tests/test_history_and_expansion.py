"""Rebuilt histories and the nonlinear driver terms."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from polar_precursor.design.expansion import add_driver_terms, driver_of_term
from polar_precursor.design.history import lagged_blocks, with_blocks
from polar_precursor.design.ladder import LADDER, is_excluded_driver, step
from polar_precursor.design.matrix import build_design
from polar_precursor.synthetic import DenseConfig, dense_design
from space_environment.analysis.passes import build_samples, segment_track

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def day() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Design and passes of the real CHAMP day, one storm window over all of it."""
    track = pd.read_csv(
        FIXTURES / "champ_track_20031029_60s.csv", index_col="time_utc", parse_dates=True
    )
    segments = segment_track(track)
    storms = pd.DataFrame(
        {
            "disturbance_utc": [pd.Timestamp("2003-10-29T00:00:00Z")],
            "window_end_utc": [pd.Timestamp("2003-10-30T00:00:00Z")],
            "cluster": [7],
            "intensity": ["extreme"],
        }
    )
    design = build_design(
        build_samples(segments),
        segments,
        storms=storms,
        satellite="CHAMP",
        lead_bin_edges_min=(60.0, 105.0, 150.0, 195.0, 240.0, 270.0),
    )
    return design, segments.assign(satellite="CHAMP", storm_row=0, group=7)


def test_the_rebuilt_history_is_the_one_in_the_design(day):
    design, passes = day
    blocks = lagged_blocks(design, passes)
    shared = [c for c in blocks.columns if c in design.columns]
    # persistence, low latitudes (last and older), polar caps, middle latitudes (in, out, newest)
    assert len(shared) == 1 + (8 + 4) + 8 + (8 + 8 + 1)
    for column in shared:
        np.testing.assert_array_equal(blocks[column], design[column], err_msg=column)
    assert (blocks["info_newest_polar_h"].abs() < 1e-9).all()  # t0 is the end of a polar pass


def test_late_data_shift_the_history_and_never_lead_it(day):
    design, passes = day
    late = lagged_blocks(design, passes, latency_min=50.0)
    assert late["info_newest_polar_h"].min() >= 50.0 / 60.0
    # after 50 min the newest usable pass of a hemisphere is an older one of the same table
    known = passes.loc[passes["band"] == "polar", "target_mean"].to_numpy()
    assert np.isin(late["polar_north_lag1"].dropna(), known).all()
    assert (late["polar_north_lag1"] != design["polar_north_lag1"]).any()
    only_polar = lagged_blocks(design, passes, latency_min={"polar": 50.0})
    np.testing.assert_array_equal(only_polar["low_lag1"], design["low_lag1"])
    np.testing.assert_array_equal(only_polar["polar_south_lag1"], late["polar_south_lag1"])
    with pytest.raises(ValueError):
        lagged_blocks(design, passes, latency_min=-1.0)


def test_polar_passes_of_another_satellite_replace_only_the_polar_side(day):
    design, passes = day
    other = passes.assign(
        satellite="GRACE-A",
        target_mean=passes["target_mean"] + 100.0,
        end_utc=passes["end_utc"] - pd.Timedelta(10, "min"),
        start_utc=passes["start_utc"] - pd.Timedelta(10, "min"),
    )
    blocks = lagged_blocks(design, pd.concat([passes, other]), polar_from="GRACE-A")
    np.testing.assert_array_equal(blocks["low_lag1"], design["low_lag1"])
    moved = blocks["polar_north_lag1"] - design["polar_north_lag1"]
    assert moved.dropna().round(6).eq(100.0).mean() > 0.9
    assert blocks["info_newest_polar_h"].median() == pytest.approx(10.0 / 60.0)
    missing = lagged_blocks(design, passes, polar_from="GRACE-A")
    assert missing["polar_north_lag1"].isna().all() and missing["low_lag1"].notna().any()
    swapped = with_blocks(design, blocks)
    assert list(swapped.columns[: len(design.columns)]) == list(design.columns)


def test_nonlinear_terms_are_bounded_and_follow_their_driver():
    design = dense_design(DenseConfig(n_storms=3, passes=20), seed=0)
    ground = np.linspace(-300.0, 20.0, len(design))
    design = design.assign(drv_dst_latest_hour_nt=ground, drv_ap30_lag_0_3h=np.abs(ground))
    wide = add_driver_terms(design)
    terms = [c for c in wide.columns if c.startswith("nl_")]
    # four drivers, one bent copy and three products each (this table has no lst cosine)
    assert len(terms) == 4 * 3 and add_driver_terms(wide) is wide  # a second call adds nothing
    x = design["drv_em_mem_3h"].to_numpy()
    np.testing.assert_allclose(wide["nl_em_mem_3h__bent"], 4.0 * np.tanh(x / 4.0))
    np.testing.assert_allclose(
        wide["nl_em_mem_3h__lead"], 8.0 * np.tanh(x / 8.0) * design["geo_lead_time_h"]
    )
    np.testing.assert_allclose(
        wide["nl_dst_latest_hour_nt__bent"], np.sign(ground) * np.sqrt(np.abs(ground))
    )
    # the oracle copies stay out: they are not known at t0
    assert not any("oracle" in c for c in terms)
    assert driver_of_term("nl_ap30_lag_0_3h__lead") == "ap30_lag_0_3h"
    assert is_excluded_driver("nl_ap30_lag_0_3h__bent", ("ap30_*",))
    assert not is_excluded_driver("nl_em_mem_3h__lead", ("ap30_*",))
    polar = {c for c in wide.columns if c.startswith("polar_")}
    for without, with_polar in (("B3c", "Mc"), ("B3n", "Mn"), ("B3m", "Mm")):
        extra = set(step(with_polar).columns(wide)) - set(step(without).columns(wide))
        assert extra == polar, without
    more = set(LADDER["B3c"].columns(wide)) - set(LADDER["B3"].columns(wide))
    outside = ("mid_north_", "mid_south_", "mid_out_", "older_")
    assert more == set(terms) | {c for c in wide.columns if c.startswith(outside)}
    assert len(more) == len(terms) + 8 + 8 + 4


def test_a_step_without_one_of_its_families_is_refused():
    """A stored design has no nonlinear terms; B3c fitted on it would quietly be B3m."""
    design = dense_design(DenseConfig(n_storms=2, passes=20), seed=0)
    with pytest.raises(ValueError, match="no nonlinear columns.*add_driver_terms"):
        step("B3c").columns(design)
    assert "nl_em_mem_3h__bent" in step("B3c").columns(add_driver_terms(design))
    with pytest.raises(ValueError, match="no heating columns"):
        step("B3h").columns(design)


def test_extended_steps_say_what_they_lack():
    design = dense_design(DenseConfig(n_storms=2, passes=20), seed=0)
    assert step("B3h").missing(design) == ["heating"] and step("M").missing(design) == []
    with pytest.raises(ValueError, match="unknown step"):
        step("B9")
