"""Short functions that the ledger (scripts/islevler.py) found in no other test."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from polar_precursor.experiment import benchmark
from polar_precursor.experiment.random_worlds import random_world
from polar_precursor.experiment.same_storms import SameStorms
from polar_precursor.experiment.skeleton import SkeletonResult
from polar_precursor.metrics.scores import per_storm_losses
from polar_precursor.statistics.bootstrap import cluster_bootstrap
from polar_precursor.twin import TwinConfig, solar_declination
from space_environment.analysis.superposed_epoch import BandCurve


def test_the_sun_stands_over_the_tropics_at_the_solstices():
    days = pd.DatetimeIndex(["2003-06-21T19:10", "2003-12-22T07:04", "2003-03-21T01:00"], tz="UTC")
    declination = np.degrees(solar_declination(days))
    assert declination == pytest.approx([23.44, -23.44, 0.0], abs=0.01)


def test_the_peak_is_looked_for_after_the_epoch():
    hour = np.array([-3.0, -1.5, 0.0, 1.5, 3.0])
    mean = np.array([9.0, 0.0, 0.1, 0.4, np.nan])
    curve = BandCurve("polar", hour, mean, mean - 0.2, mean + 0.2, np.full(5, 7))
    assert curve.peak_h() == pytest.approx(2.25)  # the middle of 1.5 to 3 hours


@pytest.mark.parametrize(("shift", "outside"), [(0.0, False), (3.0, True)])
def test_an_interval_excludes_zero_on_either_side(shift, outside):
    rng = np.random.default_rng(4)
    y = rng.normal(size=600)
    design = pd.DataFrame(
        {
            "group": np.repeat(np.arange(20), 30),
            "target_value": y,
            "satellite": "one",
            "cluster_intensity": "strong",
            "intensity": "strong",
        }
    )
    forecasts = pd.DataFrame({"a": rng.normal(size=600), "b": rng.normal(size=600) * (1 + shift)})
    losses = per_storm_losses(design, forecasts)
    found = cluster_bootstrap(losses, reference="a", candidate="b", n_resamples=300, seed=1)
    assert found.excludes_zero is outside
    assert found.excludes_zero == (found.ci_low > 0.0 or found.ci_high < 0.0)


def test_shares_of_a_repeated_experiment():
    low, high = np.array([0.1, -0.2, -0.3, 0.2]), np.array([0.3, 0.1, -0.1, 0.5])
    result = SkeletonResult(0.0, 4, 1, (low + high) / 2, low, high, 1.0)
    assert result.fraction_excluding_zero == 0.75
    assert result.fraction_positive_significant == 0.5
    assert result.fraction_negative_significant == 0.25


def test_random_worlds_repeat_and_stay_within_their_ranges():
    worlds = [random_world(np.random.default_rng([7, k])) for k in range(200)]
    again, _ = random_world(np.random.default_rng([7, 0]))
    assert again == worlds[0][0] and isinstance(again, TwinConfig)
    gains = np.array([w.polar_gain for w, _ in worlds])
    assert 0.35 < np.mean(gains == 0.0) < 0.65  # half of the worlds have no polar signal
    assert gains.max() <= 1.0 and all(20.0 <= w.travel_min <= 240.0 for w, _ in worlds)
    assert 0.55 < np.mean([felt for _, felt in worlds]) < 0.85


def test_means_of_other_passes_come_back_in_the_order_of_the_own():
    when = pd.date_range("2003-10-29", periods=3, freq="90min", tz="UTC")
    mine = pd.DataFrame(
        {"satellite": "CHAMP", "storm_row": 1, "segment_id": [1, 2, 3], "start_utc": when}
    )
    storms = SimpleNamespace(passes=mine)
    other = mine.iloc[[2, 0]].assign(target_mean=[0.3, 0.1])
    found = SameStorms.means_of(storms, other)  # type: ignore[arg-type]
    assert found[[0, 2]] == pytest.approx([0.1, 0.3]) and np.isnan(found[1])
    later = other.assign(start_utc=other["start_utc"] + pd.Timedelta(1, unit="m"))
    with pytest.raises(ValueError, match="other storms"):
        SameStorms.means_of(storms, later)  # type: ignore[arg-type]


def test_the_share_that_remains_is_asked_of_four_models(monkeypatch):
    asked = {}
    monkeypatch.setattr(benchmark, "with_needed_terms", lambda design, names: design)
    monkeypatch.setattr(
        benchmark,
        "fast_cross_validate",
        lambda rows, steps, config: asked.update(steps=[s.name for s in steps])
        or SimpleNamespace(predictions="forecasts"),
    )
    monkeypatch.setattr(benchmark, "what_remains", lambda rows, forecasts, config: forecasts)
    assert benchmark.energy_share(pd.DataFrame(), None) == "forecasts"  # type: ignore[arg-type]
    assert asked["steps"] == ["B3c", "Mc", "B3g", "Mg"]
