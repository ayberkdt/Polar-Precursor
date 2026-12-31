"""Models fixed on old storms, tried on new ones: nothing leaks back, and what holds is found."""

from __future__ import annotations

import importlib
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from polar_precursor.config import load_config
from polar_precursor.design.ladder import GROUP, TARGET, measured_columns, step
from polar_precursor.experiment.external import (
    FAILED,
    MODELS,
    QUESTIONS,
    answers_outside,
    baseline_holds,
    carried_over,
    found_in,
    found_in_run,
    level_check,
    level_free,
    load_outside,
    outside_report,
    storms_of,
)
from polar_precursor.experiment.mechanism import Storms
from polar_precursor.validation.crossval import forecast_elsewhere
from polar_precursor.validation.moments import fast_forecast_elsewhere
from test_latitudes import CONFIG, HOUR, storm_design, travelling

ROOT = Path(__file__).resolve().parents[1]
MAIN, OUTSIDE = ROOT / "configs/main.toml", ROOT / "configs/dis_sinama.toml"
SETTINGS = replace(CONFIG, test=replace(CONFIG.test, bootstrap_resamples=500))


def some_storms(numbers: range, days_back: int = 0) -> Storms:
    """Every change of the density starts at the pole and is at the equator five hours later."""
    built = []
    for row in numbers:
        track = travelling(row, crossing_min=300.0)
        track.index = track.index - pd.Timedelta(days_back, unit="D")
        built.append(storm_design(track, row, track.index[0] + 8 * HOUR, track.index[-1]))
    designs, passes, storms = (
        pd.concat(list(kind), ignore_index=k < 2) for k, kind in enumerate(zip(*built, strict=True))
    )
    return storms_of(designs, passes, storms, SETTINGS)


@pytest.fixture(scope="module")
def sides() -> tuple[Storms, Storms]:
    # the same months of the next year: a season that no model knows would be another test
    return some_storms(range(14)), some_storms(range(50, 60), days_back=500 - 365 - 5)


def test_nothing_of_the_new_storms_enters_a_fit(sides):
    old, new = sides
    models = [step(name) for name in ("B1", "B2", "M")]
    result = forecast_elsewhere(old.design, new.design, models, SETTINGS)
    # other truths, and half of the storms gone: the forecasts of the others stay
    half = new.design[new.design[GROUP] < 55].reset_index(drop=True)
    changed = half.assign(**{TARGET: 5.0 - half[TARGET]})
    again = forecast_elsewhere(old.design, changed, models, SETTINGS)
    expected = result.predictions[(new.design[GROUP] < 55).to_numpy()].reset_index(drop=True)
    pd.testing.assert_frame_equal(again.predictions, expected)
    assert again.alphas["M"] == result.alphas["M"] and again.alphas["M"][0] in (1.0, 100.0)
    # both engines, with a gap that has to be filled with a mean of the old storms
    holes = new.design.assign(polar_north_lag2=np.nan)
    slow, fast = (
        engine(old.design, holes, models, SETTINGS)
        for engine in (forecast_elsewhere, fast_forecast_elsewhere)
    )
    pd.testing.assert_frame_equal(slow.predictions, fast.predictions, rtol=1e-7)
    assert {k: v for k, v in slow.alphas.items() if k != "B1"} == fast.alphas
    with pytest.raises(ValueError, match=r"M: only one design has \['polar_north_lag1'\]"):
        forecast_elsewhere(old.design, holes.drop(columns="polar_north_lag1"), models, SETTINGS)


def test_a_lead_of_the_pole_carries_over(sides):
    old, new = sides
    severity = pd.Series(np.linspace(-60.0, -400.0, 10), index=range(50, 60))
    tables = carried_over(old, new, SETTINGS, severity=severity)
    assert baseline_holds(tables)
    value, specific, lead, latitude = found_in(tables)
    for found in (value, specific, lead, latitude):
        assert found is not None and found.low > 0.0 and found.n_storms == 10
    storms = tables["storms"].set_index(GROUP)
    assert storms["min_symh_nt"].to_dict() == severity.to_dict()
    assert (storms["gain_Mc_over_B3c"] > 0.0).all()
    errors = tables["errors"].set_index("model")
    assert list(errors.index) == list(MODELS) and errors["mean_error"].abs().max() < 0.05
    one = "models from old"
    answers = answers_outside({one: found_in(tables)}, SETTINGS, decides=one)
    assert answers["answer"].tolist() == [
        "better", "specific", "the polar cap leads", "it moves towards the pole",
    ]  # fmt: skip
    text = outside_report(answers, {one: tables}, title="t")
    assert "\n## Models from old\n" in text and "`gains.csv`" in text and "`storms.csv`" in text


def test_another_scale_of_the_new_satellite_changes_nothing(sides):
    """Ten percent more density everywhere: the level-free models cannot tell, the others can."""
    old, new = sides
    gaps = new.design.copy()  # one row without its last pass, one without any low-latitude pass
    gaps.loc[7, "persistence"] = np.nan
    gaps.loc[9, ["persistence", *(c for c in gaps if c.startswith("low_"))]] = np.nan
    new = replace(new, design=gaps)
    later = gaps.assign(mid_after=99.0)  # a pass after the forecast was issued
    for column in ("polar_north_lag1", TARGET):
        assert (level_free(later)[column] == level_free(gaps)[column]).all()

    def denser(rows: pd.DataFrame) -> pd.DataFrame:
        return rows.assign(**{c: rows[c] + 0.1 for c in measured_columns(rows)})

    passes = new.passes.assign(target_mean=new.passes["target_mean"] + 0.1)
    scaled = Storms(denser(new.design), denser(new.turned), passes)
    before, after = (carried_over(old, storms, SETTINGS) for storms in (new, scaled))
    assert set(before) >= {"gains", "errors", "storms", "timing", "latitudes", "latitudes_shift"}
    for name in set(before) - {"range"}:
        pd.testing.assert_frame_equal(before[name], after[name], rtol=1e-6, atol=1e-9)
    models = [step(name) for name in ("B3", "M")]
    felt = [forecast_elsewhere(old.design, s.design, models, SETTINGS) for s in (new, scaled)]
    moved = (felt[1].predictions - scaled.design[[TARGET]].to_numpy()) - (
        felt[0].predictions - new.design[[TARGET]].to_numpy()
    )
    # as they are, the baseline is off in every forecast and the polar passes repair most of it
    assert moved["B3"].abs().median() > 0.05 and moved["M"].abs().median() < 0.01


def test_the_level_of_a_storm_is_invisible_to_the_level_check(sides):
    """Every storm gets a scale of its own; the gains and the lead stay, to the last digit."""
    old, _ = sides
    own = np.random.default_rng(0).normal(0.0, 0.2, 100)

    def scaled(rows: pd.DataFrame) -> pd.DataFrame:
        extra = own[rows[GROUP].to_numpy()]
        return rows.assign(**{c: rows[c] + extra for c in measured_columns(rows)})

    before = level_check(old.design, old.turned, SETTINGS)
    after = level_check(scaled(old.design), scaled(old.turned), SETTINGS)
    assert list(before) == ["level", "level_timing"]
    for name in before:
        pd.testing.assert_frame_equal(before[name], after[name], rtol=1e-6, atol=1e-9)
    gains = before["level"].set_index("candidate")["ci_low"]
    assert (gains > 0.0).all() and before["level_timing"]["ci_low"].iloc[-1] > 0.0


def test_a_baseline_that_fails_says_nothing(sides):
    """An altitude that told the old storms apart and lies far from all of them in the new ones."""
    old, new = sides
    calm = np.random.default_rng(0).normal(400.0, 0.5, len(old.design))
    tilt = replace(old, design=old.design.assign(geo_altitude_km=calm))
    tilt.design[TARGET] += 0.02 * (calm - 400.0)
    moved = replace(new, design=new.design.assign(geo_altitude_km=440.0))
    as_is = carried_over(tilt, moved, SETTINGS, view=None)
    worst = as_is["range"].iloc[0]
    assert worst["feature"] == "geo_altitude_km" and worst["share_outside"] == 1.0
    assert worst["farthest_sd"] > 50.0
    free = carried_over(tilt, moved, SETTINGS)
    assert baseline_holds(free) and not baseline_holds(as_is)
    assert "geo_altitude_km" not in set(free["range"]["feature"])
    answers = answers_outside({"a": found_in(as_is)}, SETTINGS, decides="a", holds=False)
    assert set(answers["answer"]) == {FAILED} and len(answers) == len(QUESTIONS)


def test_the_settings_differ_from_the_main_analysis_in_the_storms_only(tmp_path):
    main = load_config(MAIN)
    outside = load_outside(OUTSIDE, main)
    mine, theirs = outside.config.to_dict(), main.to_dict()
    changed = {name for name in mine if mine[name] != theirs[name]}
    assert changed == {"name", "description", "required_tag", "storms", "pool"}
    assert mine["pool"] == theirs["pool"] | {"excluded_years": {}}
    kept = ("min_symh_coverage", "primary_max_symh_nt")
    assert all(mine["storms"][name] == theirs["storms"][name] for name in kept)
    assert outside.learn_from == ("GRACE-A", "CHAMP")
    assert outside.config.storms.satellites == ("GRACE-FO",)
    odd = tmp_path / "odd.toml"
    wrong = {
        "folds = 3\nlearn_from = ['CHAMP']": "unknown keys",
        "learn_from = ['GOCE']": "learn_from",
        "name = 'x'": "learn_from",
    }
    for text, said in wrong.items():
        odd.write_text(text, encoding="utf-8")
        with pytest.raises(ValueError, match=said):
            load_outside(odd, main)


def test_the_numbers_of_a_finished_run_come_from_its_files(tmp_path):
    assert found_in_run(tmp_path) == [None] * 4
    row = {"relative_rmse_reduction": 0.1, "ci_low": 0.05, "ci_high": 0.2, "n_storms": 9}
    pd.DataFrame([{**row, "hypothesis": name, "p_permutation": 0.01} for name in ("H1", "H1b")]
                 ).to_csv(tmp_path / "decision.csv", index=False)  # fmt: skip
    value, specific, lead, latitude = found_in_run(tmp_path)
    assert value == specific and value is not None and value.p == 0.01
    assert lead is None and latitude is None


def test_the_outside_test_waits_for_its_tag_and_for_the_main_run(monkeypatch, tmp_path, capsys):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    script = importlib.import_module("ana_analiz")
    root = ["--kok", str(tmp_path)]
    assert script.main(["dis", *root]) == 2 and "önce ana koşu" in capsys.readouterr().out
    assert script.main(["disprova", *root]) == 2 and "önce korprova" in capsys.readouterr().out
    run = tmp_path / "results/ana_20270301_1200"
    run.mkdir(parents=True)
    (run / "predictions.parquet").write_bytes(b"")
    asked = []
    monkeypatch.setattr(script, "outside_test", lambda *args, **kwargs: asked.append(args[2]) or 0)
    monkeypatch.setattr(script, "confirm_registration", lambda root, config: "abc")
    assert script.main(["dis", *root]) == 0 and asked == [run]
    # an exploration does not teach it, and it runs once
    other = run.with_name("kesif_20261230_1738")
    run.rename(other)
    assert script.main(["dis", str(other), *root]) == 1
    assert "bir ana koşu değil" in capsys.readouterr().out
    other.rename(run)
    before = tmp_path / "results/dis_20270401_1200"
    before.mkdir()
    (before / "predictions.parquet").write_bytes(b"")
    assert script.main(["dis", *root]) == 1 and "tek koşu" in capsys.readouterr().out
    before.joinpath("predictions.parquet").unlink()

    def no_tag(root, config):
        raise script.NotRegistered(f"HEAD does not carry the tag {config.required_tag!r}.")

    monkeypatch.setattr(script, "confirm_registration", no_tag)
    assert script.main(["dis", *root]) == 1
    assert "dis-sinama-v1" in capsys.readouterr().out and len(asked) == 1
