"""The field that reached the Earth: errors found without the truth, and the truth found again."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from polar_precursor.experiment.felt import collocate, felt_field, three_measures

ERROR = (0.45, 0.35, 0.28)


@pytest.fixture(scope="module")
def world() -> tuple[np.ndarray, pd.DataFrame]:
    rng = np.random.default_rng(8)
    truth = rng.normal(0.5, 0.8, 60_000)
    noise = rng.normal(size=(3, truth.size)) * np.array(ERROR)[:, None]
    table = {
        "l1": truth + noise[0],
        "pc": -0.2 + 1.25 * (truth + noise[1]),
        "ae": 5.0 + 1.1 * (truth + noise[2]),
    }
    return truth, pd.DataFrame(table)


def test_the_errors_are_found_without_the_truth(world):
    _, table = world
    found = collocate(table)
    assert found.error_sd == pytest.approx(ERROR, abs=0.02)
    assert found.slope == pytest.approx((1.0, 1.25, 1.1), abs=0.02)
    assert found.truth_sd == pytest.approx(0.8, abs=0.02)
    with pytest.raises(ValueError, match="one quantity"):
        collocate(table.assign(ae=-table["ae"]))


def test_three_measures_together_come_closer_than_the_best_of_them(world):
    truth, table = world
    field, left = felt_field(table, collocate(table))
    error = np.log(field + 0.3) - truth
    assert error.std() == pytest.approx(left, rel=0.05) and left < min(ERROR)
    # without the monitor the other two carry on, a little less sure
    alone, _ = felt_field(table.assign(l1=np.nan), collocate(table))
    assert np.isfinite(alone).all() and min(ERROR) > (np.log(alone + 0.3) - truth).std() > left


def test_indices_are_moved_back_by_their_delay():
    index = pd.date_range("2003-01-01", periods=2_000, freq="1min", tz="UTC")
    field = np.where(np.arange(2_000) >= 1_000, 4.0, 1.0)  # mV/m from minute 1000
    bz = -field / 400.0 * 1_000.0
    wind = pd.DataFrame({"flow_speed_km_s": 400.0, "by_gsm_nt": 0.0, "bz_gsm_nt": bz}, index=index)
    wind["pc_n"] = np.roll(field, 20)
    wind["ae_nt"] = 100.0 * np.roll(field, 40)
    table = three_measures(wind).iloc[20:-20]
    step = {name: table[name].diff().abs().idxmax() for name in table}
    assert step["l1"] == step["pc"] == step["ae"]
    slow = three_measures(wind, memory_min=240.0).iloc[20:-20]
    assert slow["l1"].iloc[-1] < table["l1"].iloc[-1]  # still remembers the quiet hours
