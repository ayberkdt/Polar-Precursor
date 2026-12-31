"""From raw files to figures: the commands of ``scripts/ana_analiz.py`` on a synthetic year.

The files are written in the formats of the data providers (``polar_precursor.twin``), so readers,
catalogue, segmentation, caches, models, every secondary analysis, figures and packaging run as
they will on the real folder. Takes two to three minutes: ``pytest -m chain``.
"""

from __future__ import annotations

import importlib
import json
import os
import re
import runpy
import sys
import zipfile
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from polar_precursor.config import ExperimentConfig, load_config
from polar_precursor.experiment.blind import invent
from polar_precursor.experiment.extended import PARTS
from polar_precursor.experiment.inputs import Paths, load_prepared, prepare
from polar_precursor.experiment.mechanism import reversed_design
from polar_precursor.experiment.pipeline import with_needed_terms
from polar_precursor.experiment.pool import select_pool
from polar_precursor.experiment.random_worlds import Lead, true_lead
from polar_precursor.experiment.same_storms import SameStorms
from polar_precursor.twin import TwinConfig, write_twin

for package in ("pymsis", "cdflib", "pyarrow", "openpyxl", "h5py", "matplotlib"):
    pytest.importorskip(package)
pytestmark = pytest.mark.chain
ROOT = Path(__file__).resolve().parents[1]
WORLD = TwinConfig(
    n_storms=16, chained=0.35, polar_gain=0.6, cadence_s=60, seed=7, l1_gap_share=0.3
)


@pytest.fixture(scope="module")
def script():
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        yield importlib.import_module("ana_analiz")
    finally:
        sys.path.remove(str(ROOT / "scripts"))


@pytest.fixture(scope="module")
def config(script) -> ExperimentConfig:
    main = load_config(script.CONFIG)
    return replace(
        main,
        name="chain",
        storms=replace(main.storms, period_start="2003-01-01", period_end="2003-12-31"),
        pool=replace(main.pool, min_rows=20),
        cv=replace(main.cv, outer_folds=4, inner_folds=3),
        ridge=replace(main.ridge, alphas=(1.0, 100.0)),
        test=replace(main.test, bootstrap_resamples=200, permutation_resamples=39),
    )


@pytest.fixture(scope="module")
def paths(script, config, tmp_path_factory) -> Paths:
    root = tmp_path_factory.mktemp("world")
    write_twin(root, WORLD)
    where = Paths(root)
    assert script.prepare_all(where, config, script.Log(where), magnetic="dipole") == 0
    return where


@pytest.fixture(scope="module")
def run_dir(script, config, paths, tmp_path_factory) -> Path:
    """The confirmatory path; a synthetic root needs no tag. A pilot has seen three clusters."""
    data, pilot = load_prepared(paths), tmp_path_factory.mktemp("pilot")
    data.storms.to_csv(pilot / "storms.csv")
    seen = sorted(data.design["group"].unique())[:3]
    pd.DataFrame({"cluster": seen}).to_csv(pilot / "clusters.csv", index=False)
    return script.confirmatory(paths, config, pilot, script.Log(paths))


def test_prepared_tables_hold_every_layer(paths, config, script):
    data = load_prepared(paths)
    design = data.design
    assert set(design["satellite"]) == {"CHAMP", "GRACE-A"}
    assert data.notes["layers"] == ["aur", "heat", "l1"] and len(data.notes["models"]) == 3
    assert data.notes["magnetic"] == ["centred dipole (stand-in)"]
    for prefix in ("drv_", "aur_", "heat_", "l1_", "emp_known_", "emp_oracle_", "info_", "polar_"):
        columns = [c for c in design.columns if c.startswith(prefix)]
        assert columns and design[columns].notna().any().all(), prefix
    # storms that follow each other within hours share a cluster and no forecast time
    rows = design.drop_duplicates("info_storm_row").groupby("group").size()
    assert rows.max() >= 2
    once = ["satellite", "group", "t0_utc", "info_target_segment", "target_mid_utc"]
    assert not design.duplicated([c for c in once if c != "info_target_segment"]).any()
    # one storm lost its solar wind; the indices of the ground stayed
    assert design["drv_em_mv_m"].isna().any() and design["drv_dst_latest_hour_nt"].notna().all()
    # a second build reads the caches and changes nothing
    script.prepare_all(paths, config, script.Log(paths), magnetic="dipole")
    again = load_prepared(paths)
    pd.testing.assert_frame_equal(again.design, design)
    assert again.coverage["cached"].all()


def test_a_second_world_on_the_same_storms_is_the_one_the_chain_builds(paths, config, tmp_path):
    same = SameStorms(paths, config, tmp_path / "first", magnetic="dipole")
    truth = TwinConfig(seed=11, polar_gain=0.5, own_sd=0.05, wobble_sd=0.03, shared_sd=0.05)
    whole = prepare(
        paths.with_tables_in(tmp_path / "second"),
        config,
        magnetic="dipole",
        with_models=False,
        suffix="_kor",
        stand_in=invent(paths, config, truth),
        log=lambda text: None,
    )
    pool = select_pool(with_needed_terms(whole.design, config.ladder), whole.coverage, config)
    turned = reversed_design(pool.design, whole.passes, whole.storms, config)
    means = same.pass_means(same.density(truth))
    for fast, slow in zip(same.designs(means), (pool.design, turned), strict=True):
        assert len(fast) > 500 and set(slow.columns) - set(fast.columns) == {
            c for c in slow.columns if c.startswith(("base_", "info_target_density"))
        }
        pd.testing.assert_frame_equal(fast, slow[list(fast.columns)], rtol=1e-9)
    # fewer records per pass: nearly the same means, and no pass is lost
    thin = SameStorms(paths, config, tmp_path / "thin", magnetic="dipole", every=3)
    fewer = thin.pass_means(thin.density(truth))
    assert (np.isfinite(means) == np.isfinite(fewer)).all()
    wide = same.passes["band"].isin(("low", "mid", "polar")).to_numpy()  # a belt has few records
    assert np.nanstd((means - fewer)[wide]) < 0.1 * np.nanstd(means[wide])


def test_every_raw_file_passes_the_blind_look(script, paths, capsys):
    check = importlib.import_module("veri_denetimi")
    assert check.content_report(paths, first=2003, last=2003) == 0
    text = capsys.readouterr().out
    assert "| CHAMP | 2003 |" in text and "| GRACE-A | 2003 |" in text and "W05 heating" in text
    victim = next(paths.density("GRACE-A").rglob("*.cdf"))
    whole, times = victim.read_bytes(), victim.stat()
    victim.write_bytes(whole[: len(whole) // 3])
    try:
        assert check.content_report(paths, first=2003, last=2003) == 1
    finally:
        victim.write_bytes(whole)
        os.utime(victim, ns=(times.st_atime_ns, times.st_mtime_ns))  # nothing has changed
    assert f"`{victim.name}`: unreadable" in capsys.readouterr().out


def test_other_latitude_bands_come_from_the_kept_tracks(paths, config, script, monkeypatch):
    monkeypatch.setattr(script, "OTHER_BANDS", {"_kutup55": script.OTHER_BANDS["_kutup55"]})
    for file in paths.raw.glob("density/**/*.cdf"):
        file.rename(file.with_suffix(".away"))  # nothing may be read from them again
        file.write_bytes(b"")
    try:
        code = script.prepare_all(
            paths, config, script.Log(paths), magnetic="dipole", other_bands=True
        )
    finally:
        for file in paths.raw.glob("density/**/*.away"):
            file.replace(file.with_suffix(".cdf"))
    assert code == 0
    wide = load_prepared(paths, suffix="_kutup55")
    assert wide.notes["bands"][0] == "polar 55-90"
    main = load_prepared(paths)
    assert not np.array_equal(
        wide.passes["target_mean"].to_numpy()[:50], main.passes["target_mean"].to_numpy()[:50]
    )


def test_the_registered_analysis_finds_the_built_in_signal(run_dir):
    numbers = json.loads((run_dir / "numbers.json").read_text(encoding="utf-8"))
    assert numbers["h1_rmse_reduction_percent"] > 10.0
    decision = pd.read_csv(run_dir / "decision.csv")
    assert list(decision["comparison"]) == ["M vs B3", "Mc vs B3c"]
    report = (run_dir / "report.md").read_text(encoding="utf-8")
    assert report.startswith("# SYNTHETIC") and "were fitted twice" in report


def test_uncertis_repeats_the_numbers_of_the_run(script, run_dir, capsys):
    pytest.importorskip("uncertis", reason="needs Uncertis (Python 3.11 or newer)")
    check = importlib.import_module("capraz_denetim")
    assert check.main([str(run_dir)]) == 0
    text = (run_dir / "capraz_denetim.md").read_text(encoding="utf-8")
    assert "Mc vs B3c: azalma (%)" in text and "İki uygulama uyuşuyor." in text


def test_every_secondary_analysis_figure_and_table(script, config, paths, run_dir, monkeypatch):
    log = script.Log(paths)
    settings = {"trees": True, "quick": True}
    boost = importlib.import_module("polar_precursor.experiment.extended")
    small = replace(boost.BoostingSettings(), max_iterations=25)
    monkeypatch.setattr(boost, "BoostingSettings", lambda: small)
    shared = paths.prepared("passes.parquet")
    shared.rename(shared.with_suffix(".away"))  # a finished run stands on its own tables
    try:
        assert script.extend(paths, config, run_dir, log, **settings) == 0
    finally:
        shared.with_suffix(".away").rename(shared)
    state = json.loads((run_dir / "genis/durum.json").read_text(encoding="utf-8"))
    assert list(state) == list(PARTS) and all(record["done"] for record in state.values())
    added = pd.read_csv(run_dir / "genis/added.csv").set_index("baseline")
    assert (added["relative_rmse_reduction"][["B3", "B3m", "B3c", "B3x"]] > 0.03).all()
    lags = pd.read_csv(run_dir / "genis/travel_time.csv").iloc[0]
    assert lags["lag_ci_low"] <= lags["lag_h"] <= lags["lag_ci_high"]
    assert 1.5 <= lags["lag_h"] <= 4.0  # built in: 130 to 170 minutes
    ways = pd.read_csv(run_dir / "genis/direction.csv").set_index("with_polar")
    assert ways["ci_low"]["Mc"] > 0.0  # the signal runs one way only
    questions = pd.read_csv(run_dir / "genis/sorular.csv")
    built_in = ["better", "specific", "the polar cap leads", "it survives", "most of it is left"]
    assert questions["answer"].tolist() == built_in and questions["n_storms"].min() > 5
    # every comparison says how many forecasts stand behind it
    whole = len(pd.read_parquet(run_dir / "predictions.parquet"))
    pairs = pd.read_csv(run_dir / "pairs.csv")
    lead = pd.read_csv(run_dir / "lead.csv")
    assert set(pairs["rows"]) == {whole} and lead["rows"].sum() == whole
    assert questions["rows"][[0, 1, 4]].tolist() == [whole] * 3
    assert (questions["rows"] > 100).all() and questions["rows"][3] < whole
    # every hypothesis stands in the list, whatever came out
    verdicts = pd.read_csv(run_dir / "genis/hipotezler.csv").set_index("hypothesis")
    assert list(verdicts.index) == [
        "H1, question 1", "H1b, question 2", "question 3", "question 4", "question 5",
        "questions 2, 3 and 5 together", "H2", "H3", "H4", "expected in plans/17",
    ]  # fmt: skip
    assert (verdicts["outcome"][:6] == "supported").all()
    report = (run_dir / "genis/rapor.md").read_text(encoding="utf-8")
    assert "shows in advance a disturbance that will reach the low latitudes." in report
    # the storms that the pilot did not see: the same models, fewer errors counted
    unseen = pd.read_csv(run_dir / "genis/unseen.csv")
    assert (unseen["question"] == questions["question"]).all()
    assert (unseen["n_storms"] < questions["n_storms"]).all()
    assert (unseen["rows"] < questions["rows"]).all() and (unseen["rows"] > 0).all()
    assert "not run" not in set(unseen["answer"])
    subsets = pd.read_csv(run_dir / "subsets.csv")
    subsets = subsets[subsets["subset"] == "clusters the pilot never saw"]
    np.testing.assert_allclose(unseen["value"][:2], subsets["relative_rmse_reduction"], rtol=1e-9)
    # the wind that L1 had seen coming does not explain a signal that starts at the pole
    ahead = pd.read_csv(run_dir / "genis/l1_lead.csv")
    assert (ahead["question"] == questions["question"]).all()
    assert ahead["answer"].tolist()[:2] == built_in[:2] and "not run" not in set(ahead["answer"])
    assert not np.allclose(ahead["value"], questions["value"], rtol=1e-6)
    beside = pd.read_csv(run_dir / "genis/engineering.csv")
    assert beside["lead_bin"].nunique() == 6 and beside["model"].nunique() == 10
    whole = beside[beside["lead_bin"] == "all"].set_index("model")
    assert (whole["rows"] == whole["rows"].iloc[0]).all()  # every line on the same passes
    assert whole["error_percent"]["Mc"] < whole["error_percent"]["JB2008, recalibrated"]
    orbit = pd.read_csv(run_dir / "genis/orbit.csv")
    assert set(whole.index) <= set(orbit["model"])
    control = pd.read_csv(run_dir / "genis/latitudes_control.csv").iloc[0]
    assert control["relative_rmse_reduction"] == pytest.approx(questions["value"][1], rel=1e-9)
    apart = pd.read_csv(run_dir / "genis/altitude_or_sun.csv")
    assert {"CHAMP minus GRACE-A, same storms", "100 km higher, same solar flux"} <= set(
        apart["measure"]
    )
    instants = pd.read_csv(run_dir / "instants.csv")
    assert len(instants) >= 10 and "forecast instant" in (run_dir / "report.md").read_text("utf-8")
    foreign = pd.read_csv(run_dir / "genis/cross_satellite.csv")
    foreign = foreign[(foreign["candidate"] == "Mo") & (foreign["target_satellite"] == "both")]
    assert foreign["relative_rmse_reduction"].iloc[0] > 0.03

    started = (run_dir / "genis/durum.json").stat().st_mtime_ns
    script.extend(paths, config, run_dir, log, parts=["power"], **settings)  # nothing to do
    assert (run_dir / "genis/durum.json").stat().st_mtime_ns == started
    # a part written by older code lacks a table of today: it is missing, and only it runs again
    assert script.draw(run_dir, paths, log) == 0 and script.finished(run_dir)
    state["models"].pop("version")
    (run_dir / "genis/durum.json").write_text(json.dumps(state), encoding="utf-8")
    (run_dir / "genis/remaining.csv").unlink()
    assert not script.finished(run_dir)
    script.extend(paths, config, run_dir, log, parts=["models", "power"], **settings)
    assert (run_dir / "genis/remaining.csv").exists() and script.finished(run_dir)

    assert script.draw(run_dir, paths, log) == 0
    figures = importlib.import_module("polar_precursor.experiment.figures")
    drawn = {f.stem for f in (run_dir / "sekiller").glob("*.png")}
    assert drawn == set(figures.FIGURES)
    tex = (run_dir / "makale/sayilar.tex").read_text(encoding="utf-8")
    assert "SYNTHETIC" in tex
    frame = (ROOT / "paper/main.tex").read_text(encoding="utf-8")
    assert set(re.findall(r"\\pp[A-Za-z]+", frame)) <= set(re.findall(r"\\pp[A-Za-z]+", tex))
    for name in re.findall(r"^\\tab\{(\w+)\}", frame, flags=re.MULTILINE):
        assert (run_dir / f"makale/tablo_{name}.tex").exists(), name
    with zipfile.ZipFile(script.pack(run_dir, paths, log)) as archive:
        names = set(archive.namelist())
    assert {f"{run_dir.name}/genis/rapor.md", "ana/hazirlik.json"} <= names
    assert script.status(paths, config, "dipole") == 0


def test_uncertis_repeats_the_third_question(run_dir):
    """Needs the tables of the test above."""
    pytest.importorskip("uncertis", reason="needs Uncertis (Python 3.11 or newer)")
    check = importlib.import_module("capraz_denetim")
    assert check.main([str(run_dir)]) == 0
    text = (run_dir / "capraz_denetim.md").read_text(encoding="utf-8")
    assert "3. soru: büyüme farkı" in text


def test_the_fixed_models_meet_the_storms_of_a_later_satellite(
    script, config, run_dir, tmp_path, monkeypatch, capsys
):
    """The outside test (plans/22), from the raw files of 2022 to its figure."""
    write_twin(tmp_path, replace(WORLD, year=2022, satellites=("GRACE-FO",), seed=21))
    where = Paths(tmp_path)
    outside = script.outside_of(where, config)
    assert outside.config.storms.satellites == ("GRACE-FO",)
    assert [p.name for p in (where.raw / "kyoto").glob("*.csv")] == [
        "hour_dst_20220101_20230101.csv"
    ]
    check = importlib.import_module("veri_denetimi")
    assert check.content_report(where, first=2022, last=2022, outside=True) == 0
    assert "| GRACE-FO | 2022 |" in capsys.readouterr().out
    log, how = script.Log(where), {"magnetic": "dipole"}
    # first with an invented density on the same orbits, then with the density of the files
    assert script.outside_test(where, outside, run_dir, log, **how, gain=0.6) == 0
    assert script.outside_test(where, outside, run_dir, log, **how) == 0
    trial, run = script.last_run(where, "disprova"), script.last_run(where, "dis")
    assert trial is not None and run is not None and run.name != trial.name
    truths = [pd.read_parquet(r / "design.parquet")["target_value"] for r in (trial, run)]
    assert len(truths[0]) == len(truths[1]) and not np.allclose(*truths)

    answers = pd.read_csv(run / "dis/sorular.csv")
    decision = pd.read_csv(run_dir / "decision.csv")["relative_rmse_reduction"]
    np.testing.assert_allclose(answers["main run: value"][:2], decision, rtol=1e-12)
    alone = pd.read_csv(run / "decision.csv")
    np.testing.assert_allclose(
        answers["new storms alone: value"][:2], alone["relative_rmse_reduction"], rtol=1e-12
    )
    assert (answers["models from GRACE-A: storms"] == alone["n_storms"].iloc[0]).all()
    # the pole leads by 130-170 minutes in this world, and models from the other year see it too
    assert (answers["models from GRACE-A: low"][:2] > 0.0).all()
    folders = {f.name for f in (run / "dis").iterdir() if f.is_dir()}
    assert folders == {"GRACE-A", "GRACE-A_as_in_main_run", "CHAMP"}
    for folder in folders:
        tables = {f.stem: pd.read_csv(f) for f in (run / "dis" / folder).glob("*.csv")}
        assert {"gains", "errors", "storms", "range", "timing", "latitudes_shift"} <= set(tables)
        assert len(tables["storms"]) == alone["n_storms"].iloc[0]
        assert tables["storms"]["min_symh_nt"].notna().all()
    report = (run / "dis/rapor.md").read_text(encoding="utf-8")
    assert report.startswith("# INVENTED") and "## Models from CHAMP" in report
    assert (run / "sekiller/fig18_new_cycle.png").exists()
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["learned_from_run"] == run_dir.name
    # the same gains from the two design tables, without the project's code for fits and scores
    by_hand = runpy.run_path(str(ROOT / "plans/kanit/dis_sinama_elden_2026-12-31.py"))
    monkeypatch.setattr(sys, "argv", ["elden", str(run_dir), str(run)])
    assert by_hand["main"]() == 0
    with zipfile.ZipFile(run.with_name(f"{run.name}_paket.zip")) as pack:
        assert {"dis/sorular.csv", "dis/GRACE-A/gains.csv"} <= {
            name.split("/", 1)[1] for name in pack.namelist() if "/" in name
        } | set(pack.namelist())
    capsys.readouterr()


def test_the_one_command_repeats_only_what_changed(script, config, paths, monkeypatch):
    log = script.Log(paths)
    data = load_prepared(paths)
    pilot = paths.results / "pilot"
    pilot.mkdir()
    data.storms.to_csv(pilot / "storms.csv")
    pd.DataFrame({"cluster": sorted(data.design["group"].unique())}).to_csv(
        pilot / "clusters.csv", index=False
    )
    done: list[str] = []
    # The blind rehearsal and the checklist have tests of their own below.
    monkeypatch.setattr(script, "blind_rehearsal", lambda *args, **kwargs: 0)
    monkeypatch.setattr(script, "preflight", lambda *args, **kwargs: 0)
    for name in ("prepare_all", "explore"):
        original = getattr(script, name)

        def counted(*args, _name=name, _original=original, **kwargs):
            done.append(_name)
            return _original(*args, **kwargs)

        monkeypatch.setattr(script, name, counted)

    def everything(config: ExperimentConfig) -> list[str]:
        done.clear()
        settings = {"magnetic": "dipole", "with_dtm": False, "trees": False, "quick": True}
        assert script.everything(paths, config, pilot, log, **settings) == 0
        return list(done)

    # The tables are current, the run is new. It has one satellite, unlike the registered one.
    assert everything(config) == ["explore"]
    run = script.run_folders(paths)[-1]
    assert run.name.startswith("kesif") and set(
        pd.read_parquet(run / "design.parquet")["satellite"]
    ) == {"CHAMP"}
    drawn = {f.stem for f in (run / "sekiller").glob("*.png")}
    assert "fig05_lead_time" in drawn and "fig15_satellites" not in drawn
    assert (run.parent / f"{run.name}_paket.zip").exists()
    for name in ("extend", "draw", "pack"):
        monkeypatch.setattr(script, name, lambda *args, **kwargs: 0)
    assert everything(config) == []
    extra = paths.raw / "density/CHAMP/note.txt"
    extra.write_text("a file more", encoding="utf-8")
    assert everything(config) == ["prepare_all"]  # the same tables come out: the run stands
    other = replace(config, test=replace(config.test, bootstrap_resamples=150))
    assert everything(other) == ["prepare_all", "explore"]
    extra.unlink()


def test_the_blind_rehearsal_answers_from_what_was_put_in(script, config, paths):
    """On disk a share of 0.6 reaches the equator; the invented density carries nothing."""
    settings = {"magnetic": "dipole", "gain": 0.0, "trees": False, "quick": True}
    before = paths.prepared("design.parquet").read_bytes()
    assert script.blind_rehearsal(paths, config, None, script.Log(paths), **settings) == 0
    run = script.run_folders(paths)[-1]
    assert run.name.startswith("kor_") and script.finished(run)
    answers = pd.read_csv(run / "genis/sorular.csv")["answer"].tolist()
    assert answers[1] == "less than 3%" and answers[2] != "the polar cap leads"
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["synthetic"] is True and manifest["invented"]["polar_gain"] == 0.0
    assert "INVENTED density" in (run / "report.md").read_text(encoding="utf-8")
    # beside the real tables, never over them
    assert paths.prepared("design.parquet").read_bytes() == before
    real, invented = load_prepared(paths), load_prepared(paths, suffix=script.BLIND)
    assert real.notes["density"] == "files" and str(invented.notes["density"])[:9] == "invented:"
    key = ["satellite", "group", "t0_utc", "info_target_segment", "info_polar_segment"]
    pd.testing.assert_frame_equal(real.design[key], invented.design[key])
    assert np.corrcoef(real.design["target_value"], invented.design["target_value"])[0, 1] < 0.95


def test_many_worlds_share_the_drivers_and_nothing_else(config, paths, tmp_path):
    many = importlib.import_module("kor_dunyalar")
    before = paths.prepared("storms.csv").read_bytes()
    settings = {"magnetic": "dipole"}
    both = many.run_worlds(paths, config, tmp_path / "both", ["bos"], [3, 4], **settings)
    assert len(both) == 10 and not (tmp_path / "both/calisma").exists()
    # a world is the same alone and after another one
    kinds = ["bos", "l1_olculen"]
    alone = many.run_worlds(paths, config, tmp_path / "alone", kinds, [4], **settings)
    same = both[both["seed"] == many.FIRST_SEED + 4].reset_index(drop=True)
    pd.testing.assert_frame_equal(same, alone[:5])
    assert not np.allclose(both["value"][:4], both["value"][5:9])
    # a density that answers what L1, PC and AE show together is another density
    assert not np.allclose(alone["value"][:4], alone["value"][5:9])
    assert "not run" not in set(alone["answer"])
    # once more: both are done, and the tables of the real files were never touched
    again = many.run_worlds(paths, config, tmp_path / "both", ["bos"], [3, 4], **settings)
    assert len(again) == 10 and paths.prepared("storms.csv").read_bytes() == before
    # a run whose answers are those of the first world: at least one world reaches them
    (tmp_path / "run/genis").mkdir(parents=True)
    both[:5].to_csv(tmp_path / "run/genis/sorular.csv", index=False)
    table = many.summary([tmp_path / "both", tmp_path / "alone"], tmp_path / "run")
    empty = table[table["dünya"] == "bos"]
    assert empty["sayı"][:4].tolist() == [2] * 4 and empty["p"][:4].between(2 / 3, 1).all()
    assert empty["sayı"].iloc[4] <= 2  # a share only where there is a gain
    assert many.as_text(table).count("\n") == 1 + 2 * 5


def test_the_true_lead_of_a_world_is_what_its_law_says(config, paths, tmp_path):
    storms = SameStorms(paths, config, tmp_path / "storms", magnetic="dipole", every=3)
    nothing = TwinConfig(seed=5, polar_gain=0.0, hidden_sd=0.0)

    def lead(**law: float) -> Lead:
        truth = replace(nothing, **law)
        return true_lead(storms, truth, storms.density(truth).states)

    # 120 min on the way, up to 40 more by hour of the day
    sent = lead(hidden_sd=0.3, polar_gain=0.8, travel_min=120.0)
    assert 120.0 <= sent.minutes <= 165.0 and sent.agreement > 0.8
    # all latitudes at once
    assert lead(shared_sd=0.2) == Lead(0.0, pytest.approx(1.0))
    # each its own: nothing in common, whatever the shift
    assert lead(hidden_sd=0.3, own_sd=0.2).agreement < 0.3
    # nothing travels, but the pole answers the energy that nobody sees 90 minutes sooner
    late = {"driver_error_sd": 0.5, "lag_min": (0.0, 30.0, 60.0), "memory_min": (240.0,) * 3}
    assert 90.0 <= lead(**late).minutes <= 180.0


def test_worlds_with_random_settings_are_judged_by_their_true_lead(
    run_dir, config, paths, tmp_path
):
    many = importlib.import_module("kor_dunyalar")
    settings = {"magnetic": "dipole", "unlike": 10.0}
    table = many.run_random(paths, config, tmp_path, run_dir, range(3), **settings)
    assert len(table) == 3 and table["lead_min"].notna().all() and (table["unlike"] > 0.0).all()
    assert {"value_1", "answer_3", "low_5"} <= set(table.columns)
    assert json.loads(table["world"][0])["seed"] != json.loads(table["world"][1])["seed"]
    shares = many.by_lead(table)
    assert shares["worlds"].sum() == 3 and list(shares.index) == list(many.LEAD_NAMES)
    # what is done stays; a world unlike the measured passes is written down without answers
    more = many.run_random(
        paths, config, tmp_path, run_dir, range(5), magnetic="dipole", unlike=0.0
    )
    assert more["lead_min"].notna().tolist() == [True] * 3 + [False] * 2
    picture = tmp_path / "leads.png"
    kept = ["--rastgele", "--kosu", str(run_dir), "--ozet", str(tmp_path), "--sekil", str(picture)]
    assert many.main(kept) == 0 and picture.stat().st_size > 5_000


def test_the_checklist_is_green_only_when_nothing_is_missing(
    script, config, paths, monkeypatch, capsys
):
    pilot = paths.results / "pilot"
    log = script.Log(paths)
    script.prepare_all(paths, config, log, magnetic="dipole")  # the test above changed settings
    capsys.readouterr()
    assert script.preflight(paths, config, "dipole", None) == 1
    text = capsys.readouterr().out
    assert "[ ] pilot klasörü" in text and "kos başlatma" in text
    monkeypatch.setattr(script, "code_unchanged", lambda run: True)  # a test has no clean commit
    assert script.preflight(paths, config, "dipole", pilot) == 0
    text = capsys.readouterr().out
    assert "[ ]" not in text and "ana koşu için hazır" in text and "less than 3%" in text


def test_a_failing_part_is_reported_and_the_rest_goes_on(script, config, paths, run_dir):
    extended = importlib.import_module("polar_precursor.experiment.extended")

    def broken(material):
        raise RuntimeError("no luck")

    part = replace(PARTS["power"], run=broken)
    original = dict(PARTS)
    try:
        PARTS["power"] = part
        data = load_prepared(paths)
        material = extended.load_material(run_dir, data.passes, data.storms, config)
        state = extended.run_extended(
            run_dir, material, parts=["power", "example"], again=True, title="t"
        )
    finally:
        PARTS.update(original)
    assert not state["power"]["done"] and "no luck" in str(state["power"]["error"])
    assert state["example"]["done"]
    report = (run_dir / "genis/rapor.md").read_text(encoding="utf-8")
    assert "*Failed: RuntimeError: no luck" in report


def test_real_data_are_never_overwritten_by_the_twin(script, config, tmp_path, capsys):
    (tmp_path / "data/raw").mkdir(parents=True)
    assert script.twin(tmp_path, config, gain=0.0, storms=8, trees=False) == 1
    assert "gerçek verinin üstüne yazılmaz" in capsys.readouterr().out
