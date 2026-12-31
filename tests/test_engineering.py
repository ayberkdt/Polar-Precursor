"""This work beside the published models: every number worked out by hand on two small storms."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from polar_precursor.config import ExperimentConfig
from polar_precursor.experiment.application import engineering_table, with_published

BASE = ExperimentConfig(name="small")
CONFIG = replace(BASE, test=replace(BASE.test, bootstrap_resamples=50))
TURN = pd.Timedelta(90, unit="min")


def _storm(group: int, truth: list[float], start: str) -> pd.DataFrame:
    """Every pass forecast twice, at a short and at a long lead time."""
    begin = pd.Timestamp(start, tz="UTC")
    rows = [
        {
            "satellite": "CHAMP",
            "group": group,
            "info_storm_row": float(group),
            "info_target_segment": number,
            "target_mid_utc": begin + number * TURN,
            "target_value": value,
            "lead_bin": lead,
        }
        for number, value in enumerate(truth)
        for lead in ("60-105", "240-270")
    ]
    return pd.DataFrame(rows)


@pytest.fixture
def design() -> pd.DataFrame:
    storms = [_storm(1, [0.0, 0.8, 0.2], "2003-10-29"), _storm(2, [0.1, 0.0, 0.4], "2003-11-20")]
    table = pd.concat(storms, ignore_index=True)
    table["persistence"] = 0.1
    # a published model that is too low by 0.3 at every pass, the last one included
    table["emp_known_msis"] = table["target_value"] - 0.3
    table["emp_last_msis"] = table["persistence"] - 0.3
    table["emp_oracle_msis"] = table["target_value"]
    return table


def test_the_table_holds_what_the_numbers_give(design):
    truth = design["target_value"].to_numpy()
    far = (design["lead_bin"] == "240-270").to_numpy()
    first = (design["info_target_segment"] == 0).to_numpy()
    predictions = pd.DataFrame(
        {
            "B1": 0.1,
            "B3": truth + np.where(far, 0.2, 0.1),
            # exact, but for the first pass of a storm, which it takes for the peak
            "M": truth + np.where(first, 1.0, 0.0),
        }
    )
    forecasts = with_published(design, predictions)
    assert list(forecasts) == ["B1", "B3", "M", "NRLMSIS 2.1", "NRLMSIS 2.1, recalibrated"]
    table = engineering_table(design, forecasts, CONFIG)
    assert table.groupby("lead_bin")["rows"].first().to_dict() == {
        "all": 12, "60-105": 6, "240-270": 6,
    }  # fmt: skip
    near = table[table["lead_bin"] == "60-105"].set_index("model")
    assert near["error_percent"]["B3"] == pytest.approx(10.0)
    assert near["drag_percent"]["B3"] == pytest.approx(100 * np.expm1(0.1))
    assert near["peak_bias_percent"]["B3"] == pytest.approx(100 * np.expm1(0.1))
    whole = table[table["lead_bin"] == "all"].set_index("model")
    assert whole["error_percent"]["B3"] == pytest.approx(100 * np.sqrt((0.1**2 + 0.2**2) / 2))
    assert whole["peak_percent"]["B3"] == pytest.approx(15.0)  # one value per pass: the mean
    assert whole["peak_percent"]["M"] == pytest.approx(0.0, abs=1e-9)
    # the published model is low by 0.3; recalibrated on the last pass it is exact
    assert whole["error_percent"]["NRLMSIS 2.1"] == pytest.approx(30.0)
    assert whole["drag_bias_percent"]["NRLMSIS 2.1"] == pytest.approx(100 * np.expm1(-0.3))
    assert whole["error_percent"]["NRLMSIS 2.1, recalibrated"] == pytest.approx(0.0, abs=1e-9)
    # M sees the peak of both storms at the first pass: one turn early and two turns early
    assert whole["peak_off_by_min"]["M"] == pytest.approx(135.0)
    assert whole["peak_on_the_right_turn"]["M"] == pytest.approx(0.5)
    assert whole["peak_on_the_right_turn"]["B3"] == pytest.approx(1.0)
    # what M takes off B3: 1 - rms / rms, storms weighing equally
    error_m = np.sqrt(np.mean([1.0, 0.0, 0.0]))
    expected = 1.0 - error_m / np.sqrt((0.1**2 + 0.2**2) / 2)
    assert whole["M_reduces_error"]["B3"] == pytest.approx(expected)
    assert whole["M_reduces_error"]["M"] == 0.0
    low, high = whole["M_reduces_peak_low"]["B3"], whole["M_reduces_peak_high"]["B3"]
    assert low == pytest.approx(1.0) and high == pytest.approx(1.0)


def test_a_pass_that_one_forecast_lacks_counts_for_none(design):
    predictions = pd.DataFrame({"B3": design["target_value"] + 0.1, "M": design["target_value"]})
    forecasts = with_published(design, predictions)
    forecasts.loc[0, "NRLMSIS 2.1"] = np.nan
    table = engineering_table(design, forecasts, CONFIG)
    assert set(table.loc[table["lead_bin"] == "all", "rows"]) == {11}
