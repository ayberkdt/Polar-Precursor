"""The bench of the research lines: gains that were built in, leaks, margins by hand."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from measurement_value.bench import (
    Question,
    Settings,
    block_folds,
    checked,
    evaluate,
    forecast_blocks,
)
from measurement_value.margins import margin, passes_saved
from measurement_value.rates import answer_rates
from measurement_value.steps import Source, Step, added
from polar_precursor.validation.crossval import cross_validate

OWN = Source("own", ("own_",), "before")
NEW = Source("new", ("new_",), "before")
LESS, MORE = Step("less", (OWN,)), Step("more", (OWN, NEW))
LAST = Step("last", (Source("last value", ("last_",), "before"),), fitted=False)
FEW = Settings(outer_folds=5, inner_folds=3, resamples=400)


def made(seed: int, effect: float, *, blocks: int = 24, rows: int = 60) -> pd.DataFrame:
    """y = own + effect * new + noise of unit size; two lead times, the second twice as noisy."""
    rng = np.random.default_rng(seed)
    n = blocks * rows
    own, new = rng.normal(size=n), rng.normal(size=n)
    far = np.arange(n) % 2 == 1
    y = own + effect * new + rng.normal(size=n) * np.where(far, 2.0, 1.0)
    start = pd.Timestamp("2020-01-01", tz="UTC")
    return pd.DataFrame(
        {
            "group": np.repeat(np.arange(blocks), rows),
            "t0_utc": start + pd.to_timedelta(np.arange(n), unit="h"),
            "lead_bin": np.where(far, "far", "near"),
            "target_value": y,
            "own_1": own,
            "new_1": new,
            "last_value": own + rng.normal(size=n),
        }
    )


def asked(minimum: float = 0.03) -> list[Question]:
    return [Question("q", "does new help?", LESS, MORE, minimum)]


def test_the_gain_is_the_one_that_was_built_in():
    """Without ``new`` the error is sqrt(1 + 0.75^2) = 1.25, with it 1: a fifth less.

    Over twenty seeds the means are 1.250, 0.998 and 0.202; one draw scatters by 0.015, 0.010
    and 0.006, and the limits below are three times that.
    """
    found = evaluate(made(1, 0.75, blocks=40, rows=200), asked(), FEW)
    near = found.leads.set_index("lead_bin").loc["near"]
    assert near["value"] == pytest.approx(0.20, abs=0.02)
    assert near["ci_low"] < 0.20 < near["ci_high"]
    assert found.answers["answer"].tolist() == ["it helps"]
    assert found.answers["rows"].tolist() == [8000] and near["rows"] == 4000
    assert found.answers["adds"].tolist() == ["new"]
    rmse = found.scores.set_index(["model", "lead_bin"])["rmse"]
    assert rmse["more", "near"] == pytest.approx(1.0, abs=0.03)
    assert rmse["less", "near"] == pytest.approx(1.25, abs=0.045)


def test_a_source_without_information_is_not_found_useful():
    rates = answer_rates(lambda seed: made(seed, 0.0), asked(), FEW, n_worlds=20).iloc[0]
    assert rates["yes"] == 0.0 and rates["less"] >= 0.9
    assert -0.01 < rates["median_gain"] <= 0.0  # one useless column costs a little


def test_a_block_is_forecast_without_its_own_targets():
    design = checked(made(3, 0.5))
    before = forecast_blocks(design, [LESS, MORE], FEW)
    other = design.copy()
    block = (design["group"] == 7).to_numpy()
    other.loc[block, "target_value"] = 1e3
    after = forecast_blocks(other, [LESS, MORE], FEW)
    pd.testing.assert_frame_equal(before[block], after[block])
    fold = block_folds(design, FEW.outer_folds)
    same = design["group"].map(fold == fold[7]).to_numpy()
    assert not np.allclose(before[~same], after[~same])


def test_the_second_implementation_forecasts_the_same():
    """The plain engine fits row by row, the bench from sums over blocks."""
    design = checked(made(4, 0.5))
    design.loc[design.index[::7], "own_1"] = np.nan
    fast = forecast_blocks(design, [LESS, MORE], FEW)
    folds = block_folds(design, FEW.outer_folds)
    for _, rows in design.groupby("lead_bin"):
        part = rows.reset_index(drop=True)
        plain = cross_validate(
            part,
            [LESS, MORE],
            FEW.engine(["less", "more"]),
            fold=part["group"].map(folds).to_numpy(),
        )
        np.testing.assert_allclose(plain.predictions, fast.loc[rows.index], rtol=1e-8)


def test_a_step_without_a_fit_repeats_its_column():
    design = made(5, 0.5)
    questions = [Question("practice", "better than the last?", LAST, MORE, 0.03, leads=("near",))]
    found = evaluate(design, questions, FEW)
    pd.testing.assert_series_equal(
        found.predictions["last"], design["last_value"], check_names=False
    )
    assert found.answers["answer"].tolist() == ["it helps"]
    assert found.answers["rows"].tolist() == [720]  # the near half only


def test_models_that_differ_in_more_than_the_source_are_refused():
    assert added(LESS, MORE) == ("new",)
    with pytest.raises(ValueError, match="does not know own"):
        added(LESS, Step("other", (NEW,)))
    with pytest.raises(ValueError, match="knows nothing"):
        added(MORE, MORE)
    with pytest.raises(ValueError, match="no column for new"):
        MORE.columns(pd.DataFrame({"own_1": [1.0]}))
    with pytest.raises(ValueError, match="when this is known"):
        Source("x", ("x_",), " ")


def test_the_margin_by_hand():
    """Met over forecast: 1/2, 1, 1, 2. One pass in four may exceed the limit."""
    found = margin(np.log([0.5, 1.0, 1.0, 2.0]), 0.25)
    assert found.surprise == pytest.approx(1.0)
    assert found.flown == pytest.approx(4.5 / 4)
    assert found.exceeded == pytest.approx(0.25)
    strict = margin(np.log([0.5, 1.0, 1.0, 2.0]), 0.01)
    assert (strict.surprise, strict.exceeded) == (pytest.approx(2.0), 0.0)
    assert strict.flown == pytest.approx(4.5 / 8)
    weighted = margin(np.log([0.5, 2.0]), 0.3, np.array([3.0, 1.0]))
    assert weighted.surprise == pytest.approx(0.5) and weighted.exceeded == pytest.approx(0.25)


def test_the_margin_of_normal_errors_has_a_closed_form():
    """ln(met / forecast) normal with spread s: flown = exp(s^2 / 2 - z s)."""
    error = 0.3 * np.random.default_rng(1).standard_normal(400_000)
    found = margin(error, 0.01)
    assert found.surprise == pytest.approx(np.exp(2.326348 * 0.3), rel=0.01)
    assert found.flown == pytest.approx(np.exp(0.045 - 2.326348 * 0.3), rel=0.01)


def test_passes_saved_by_hand():
    """A perfect forecast flies at the limit; the other one flies at 4.5/8 of it."""
    y = np.log(np.tile([0.5, 1.0, 1.0, 2.0], 6))
    design = pd.DataFrame({"group": np.repeat(np.arange(6), 4), "target_value": y})
    forecasts = pd.DataFrame({"flat": np.zeros(24), "perfect": y})
    found = passes_saved(design, forecasts, "flat", "perfect", risk=0.01, resamples=50)
    assert found["passes_saved"] == pytest.approx(1 - 4.5 / 8)
    assert found["ci_low"] == pytest.approx(found["ci_high"])  # every block is alike
    assert (found["surprise_reference"], found["surprise_candidate"]) == (
        pytest.approx(2.0),
        pytest.approx(1.0),
    )


def test_gaps_in_the_labels_are_refused():
    with pytest.raises(ValueError, match="lacks"):
        evaluate(made(1, 0.0).drop(columns="lead_bin"), asked(), FEW)
    with pytest.raises(ValueError, match="known in every row"):
        evaluate(made(1, 0.0).assign(target_value=np.nan), asked(), FEW)
