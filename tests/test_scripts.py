"""The scripts of the main analysis on a miniature ``data/raw`` made of the test fixtures.

Only one CHAMP day and three OMNI days exist here, so nothing is scored; the point is that every
file is found, read and joined the way it will be on the full data.
"""

from __future__ import annotations

import importlib
import json
import os
import shutil
import subprocess
import sys
import zipfile
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from polar_precursor.config import ExperimentConfig, load_config
from polar_precursor.design.history import lagged_blocks
from polar_precursor.experiment import dataset as dataset_module
from polar_precursor.experiment import inputs
from polar_precursor.experiment.inputs import Paths
from polar_precursor.statistics import cluster_bootstrap, holm_adjust
from polar_precursor.synthetic import DenseConfig, dense_coverage, dense_design
from space_environment.analysis.reference_density import pymsis_available
from space_environment.io.gfz import read_gfz_hpo
from space_environment.io.kyoto import read_kyoto_dst_hapi
from space_environment.physics.space_weather import GfzIndexProvider

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures"
FILES = {
    "omni_min_2003_doy301_303_excerpt.asc": "omni/yearly_min/omni_min2003.asc",
    "gfz_kp_ap_f107_2003H2_excerpt.txt": "gfz/Kp_ap_Ap_SN_F107_since_1932.txt",
    "gfz_hp30_20031027_1101_excerpt.txt": "gfz/Hp30_ap30_complete_series.txt",
    "hour_dst_final_20031001_20031201.csv": "kyoto/hour_dst_final_20031001_20031201.csv",
    "hour_dst_final_info.json": "kyoto/hour_dst_final_info.json",
    "richardson_cane_icmetable2.xlsx": "catalog/icmetable2.xlsx",
}
DAY = "density/CHAMP/CH_OPER_DNS_ACC_2__20031029T000000_20031029T235959_0001.cdf"


@pytest.fixture
def script(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """``scripts/ana_analiz.py`` with a data folder made of the fixtures (``script.paths``)."""
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    for name in ("ana_analiz", "epok_dogrulama", "indir_dst"):
        sys.modules.pop(name, None)
    module = importlib.import_module("ana_analiz")
    module.paths = Paths(tmp_path)
    raw = module.paths.raw
    for source, target in FILES.items():
        (raw / target).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(FIXTURES / source, raw / target)
    (raw / DAY).parent.mkdir(parents=True)
    (raw / DAY).write_bytes(b"")  # the reader is replaced below
    module.log = module.Log(module.paths)

    def read_day(path: Path) -> pd.DataFrame:
        assert path.name == Path(DAY).name
        track = pd.read_csv(
            FIXTURES / "champ_track_20031029_60s.csv", index_col="time_utc", parse_dates=True
        )
        track.index = pd.DatetimeIndex(track.index, name="time_utc")
        return track

    monkeypatch.setattr(dataset_module, "read_dns_acc_cdf", read_day)
    return module


def _one_year(script) -> ExperimentConfig:
    config = load_config(script.CONFIG)
    storms = replace(config.storms, period_start="2003-01-01", period_end="2003-12-31")
    return replace(config, storms=storms)


def test_a_block_reaches_beyond_its_years(script, monkeypatch):
    """A storm that runs over New Year needs the first days of the next block's first year."""

    def year_of_data(paths, year: int) -> pd.DataFrame:
        hours = pd.date_range(f"{year}-01-01", f"{year}-12-31T23:00", freq="h", tz="UTC")
        return pd.DataFrame({"bz_gsm_nt": 0.0}, index=hours)

    monkeypatch.setattr(inputs, "omni_year", year_of_data)
    config = load_config(script.CONFIG)
    blocks = inputs.blocks_of(config)
    assert blocks[0][0] == 2001 and blocks[-1][1] == 2015
    for first, last in blocks:
        index = inputs.omni_block(script.paths, config, first, last).index
        assert index.is_monotonic_increasing and index.is_unique
        before = pd.Timestamp(f"{first}-01-01", tz="UTC") - index[0]
        beyond = index[-1] - pd.Timestamp(f"{last}-12-31T23:00", tz="UTC")
        assert before >= pd.Timedelta(0 if first == 2001 else 57, "h")
        assert beyond >= pd.Timedelta(0 if last == 2015 else 10, "D")


def test_missing_packages_and_files_are_listed_at_once(script, monkeypatch):
    monkeypatch.setitem(inputs.PACKAGES, "no_such_package", "test")
    script.paths.storm_list.unlink()
    absent = inputs.missing_inputs(script.paths, _one_year(script))
    assert any("no_such_package" in line for line in absent)
    assert any("Dst lacks" in line and "indir_dst.py 2003 2003" in line for line in absent)
    assert {Path(line[5:]).name for line in absent if line.startswith("file ")} == {
        "icmetable2.xlsx",
        "GRACE-A",
    }


def test_an_incomplete_dst_series_stops_the_preparation(script):
    with pytest.raises(ValueError, match=r"Dst lacks .*indir_dst\.py 2003 2003"):
        inputs.dst_series(script.paths, _one_year(script))


def test_an_unexpected_error_leaves_its_trace_in_the_log(script, tmp_path, monkeypatch, capsys):
    def broken(paths, config):
        raise RuntimeError("no luck")

    root = tmp_path / "elsewhere"
    monkeypatch.setattr(script, "show_pool", broken)
    assert script.main(["havuz", "--kok", str(root)]) == 1
    log = (root / "results/ana/gunluk.txt").read_text(encoding="utf-8")
    assert "HATA, havuz yarım kaldı" in log and "RuntimeError: no luck" in log
    # what can be foreseen is one line, not a trace
    assert script.main(["kos", "--kok", str(root)]) == 1
    assert "durdu: " in capsys.readouterr().out.splitlines()[-1]


def test_absent_storm_days_are_named_before_the_long_run(script):
    config = _one_year(script)
    storms = pd.DataFrame(
        {
            "disturbance_utc": pd.to_datetime(["2003-10-29T06:11Z", "2000-01-03T00:00Z"]),
            "window_end_utc": pd.to_datetime(["2003-10-30T16:19Z", "2000-01-05T00:00Z"]),
        }
    )
    table = inputs.days_on_disk(script.paths, config, storms)  # nothing flew in 2000
    assert table.to_dict("list") == {
        "satellite": ["CHAMP", "GRACE-A"],
        "year": [2003, 2003],
        "days_needed": [2, 2],
        "days_found": [1, 0],
    }
    said: list[str] = []
    inputs._say_days(table, said.append)
    assert said[0].startswith("CHAMP: 1 of 2 storm days on disk; absent: 2003 (1).")
    assert "indir_champ_pencereleri.py 2003 2003 --satellite GRACE-A" in said[1]


def test_prepared_tables_know_when_they_are_out_of_date(script):
    paths, config = script.paths, _one_year(script)
    assert not inputs.is_current(paths, config)
    paths.work.mkdir(parents=True)
    paths.prepared("design.parquet").write_bytes(b"x")
    notes = json.dumps({"inputs": inputs.inputs_fingerprint(paths, config)})
    paths.prepared("hazirlik.json").write_text(notes, encoding="utf-8")
    assert inputs.is_current(paths, config)
    assert not inputs.is_current(paths, load_config(script.CONFIG))  # other settings
    late = paths.density("GRACE-A") / "2003/GR_OPER_DNS1ACC_2__x.cdf"
    late.parent.mkdir(parents=True)
    late.write_bytes(b"day")
    assert not inputs.is_current(paths, config)


def test_stored_storms_depend_on_the_values_of_the_indices(script):
    """Files that grow at the end keep the digest; a value that changes inside does not."""
    provider = GfzIndexProvider.from_file(script.paths.gfz, geomagnetic="measured")
    hpo = read_gfz_hpo(script.paths.hpo)
    dst = read_kyoto_dst_hapi(
        script.paths.raw / "kyoto/hour_dst_final_20031001_20031201.csv", script.paths.dst_info
    )
    begin, end = (pd.Timestamp(day, tz="UTC") for day in ("2003-10-27", "2003-10-31"))

    def digest(hpo, dst) -> str:
        return inputs.content_digest(begin, end, inputs.index_tables(provider, hpo, dst))

    base = digest(hpo, dst)
    assert digest(hpo[:-20], dst[dst.index < "2003-11-20"]) == base
    inside = (dst.index >= "2003-10-30") & (dst.index < "2003-10-30T01:00Z")
    changed = dst.assign(dst_nt=dst["dst_nt"] + inside)
    assert inside.sum() == 1 and digest(hpo, changed) != base
    assert digest([*hpo[:60], replace(hpo[60], ap30=7), *hpo[61:]], dst) != base
    assert digest(hpo[10:], dst) != base  # a hole at the beginning is a change


def test_a_cached_year_without_the_auroral_columns_is_read_again(script):
    pytest.importorskip("pyarrow")
    cache = script.paths.omni_cache(2003)
    first = inputs.omni_year(script.paths, 2003)
    assert set(first.columns) == set(inputs.OMNI_COLUMNS)
    first.drop(columns=["ae_nt"]).to_parquet(cache)
    pd.testing.assert_frame_equal(inputs.omni_year(script.paths, 2003), first)
    # so is a year whose raw file was replaced after it was cached
    first.assign(bz_gsm_nt=99.0).to_parquet(cache)
    assert (inputs.omni_year(script.paths, 2003)["bz_gsm_nt"] == 99.0).all()
    later = cache.stat().st_mtime + 10.0
    os.utime(script.paths.omni(2003), (later, later))
    pd.testing.assert_frame_equal(inputs.omni_year(script.paths, 2003), first)


@pytest.mark.skipif(not pymsis_available(), reason="needs pymsis")
def test_preparation_and_blind_pool_counts(script, monkeypatch, capsys):
    pytest.importorskip("pyarrow")
    path = script.paths.raw / "kyoto/hour_dst_final_20031001_20031201.csv"
    dst = read_kyoto_dst_hapi(path, script.paths.dst_info)
    monkeypatch.setattr(inputs, "dst_series", lambda paths, config: dst)
    config = _one_year(script)
    # nothing is built while an input is missing
    assert script.prepare_all(script.paths, config, script.log, magnetic="dipole") == 1
    assert "GRACE-A" in capsys.readouterr().out and not script.paths.prepared("storms.csv").exists()
    monkeypatch.setattr(script, "missing_inputs", lambda *args, **kwargs: [])
    monkeypatch.setattr(script, "_started", 0.0)
    assert script.prepare_all(script.paths, config, script.log, magnetic="quasi-dipole") == 0
    data = inputs.load_prepared(script.paths)
    design, coverage = data.design, data.coverage
    assert set(design["satellite"]) == {"CHAMP"} and len(design) > 0
    assert {"extreme"} == set(design["intensity"])
    # one row per storm of the wanted classes; the cached parquet is read the second time
    assert coverage["days_found"].max() == 1 and data.storms.index.is_unique
    assert script.paths.omni_cache(2003).exists()
    script.check_layer_a(design, config)
    for block in ("polar", "mid"):
        for hemisphere in ("north", "south"):
            assert design[f"{block}_{hemisphere}_lag1"].notna().mean() > 0.9
    assert np.isfinite(design["drv_dst_latest_hour_nt"]).all()
    assert np.isfinite(design["emp_known_msis"]).all() and np.isfinite(design["aur_ae_now"]).any()
    # the pass table gives the same history back
    again = lagged_blocks(design, data.passes)
    for column in ("low_lag1", "polar_north_lag2", "mid_south_lag1", "persistence"):
        np.testing.assert_array_equal(again[column], design[column])
    assert "JB2008 (raw/set)" in data.notes["optional_inputs"]
    assert script.show_pool(script.paths, config) == 0
    printed = capsys.readouterr().out
    assert "cluster class at least moderate" in printed and "days found at least 70%" in printed
    assert "rmse" not in printed.lower()  # blind: no score may appear here


def test_pilot_storms_are_read_from_its_folder(script, tmp_path: Path):
    storms = pd.DataFrame(
        {
            "disturbance_utc": pd.to_datetime(["2003-10-28", "2003-10-29", "2004-01-01"], utc=True),
            "cluster": [1, 1, 2],
        }
    )
    storms.to_csv(tmp_path / "storms.csv")
    pd.DataFrame({"cluster": [1]}).to_csv(tmp_path / "clusters.csv", index=False)
    assert len(script.pilot_disturbances(tmp_path)) == 2


def test_two_runs_in_one_minute_keep_their_own_folders(script, tmp_path):
    made = []
    for _ in range(3):
        run = script.new_run(Paths(tmp_path), "kesif")
        run.mkdir(parents=True)
        made.append(run.name)
    assert len(set(made)) == 3 and all(name.startswith("kesif_20") for name in made)


def test_exploratory_and_confirmatory_runs_from_prepared_files(script, monkeypatch, tmp_path):
    """Synthetic rows in the place of the prepared files; both runs must end in a report."""
    pytest.importorskip("pyarrow")
    monkeypatch.setattr(script, "build_manifest", lambda config, **extra: extra["extra"])
    world = DenseConfig(
        n_storms=26, passes=40, polar_gain=0.5, satellites=("CHAMP", "GRACE-A"), spacing_days=200
    )
    design = dense_design(world, seed=2)
    work = script.paths.work
    work.mkdir(parents=True, exist_ok=True)
    design.to_parquet(work / "design.parquet", index=False)
    dense_coverage(design, seed=0).assign(days_found=6).to_csv(work / "coverage.csv", index=False)
    storms = design.groupby("group")["t0_utc"].min().rename("disturbance_utc").reset_index()
    storms = storms.rename(columns={"group": "cluster"}).assign(min_symh_nt=-100.0)
    storms.to_csv(work / "storms.csv")
    pilot = tmp_path / "pilot"
    pilot.mkdir()
    storms.assign(cluster=storms["cluster"] + 500).to_csv(pilot / "storms.csv")
    clusters = pd.DataFrame({"cluster": range(500, 514)})  # numbered by its own catalogue
    clusters.to_csv(pilot / "clusters.csv", index=False)
    config = load_config(script.CONFIG)
    config = replace(
        config,
        cv=replace(config.cv, outer_folds=5, inner_folds=3),
        ridge=replace(config.ridge, alphas=(0.1, 100.0)),
        test=replace(config.test, bootstrap_resamples=300, permutation_resamples=39),
    )
    folder = script.explore(script.paths, config, pilot, script.log)
    assert folder.name.startswith("kesif_")
    used = pd.read_parquet(folder / "design.parquet")
    assert set(used["satellite"]) == {"CHAMP"} and used["group"].max() < 14
    assert not any(c.startswith("nl_") for c in used.columns)  # rebuilt when needed
    assert (folder / "report.md").read_text(encoding="utf-8").startswith("# EXPLORATORY")

    with pytest.raises(script.NotRegistered):
        script.confirmatory(script.paths, replace(config, required_tag="no-tag"), pilot, script.log)
    monkeypatch.setattr(script, "confirm_registration", lambda root, config: "0" * 40)
    monkeypatch.setattr(script, "years_with_copied_dst", lambda paths, config: [2006, 2007])
    with pytest.raises(script.NotRegistered, match="vekil"):  # a stand-in for the Kyoto series
        script.confirmatory(script.paths, config, pilot, script.log)
    monkeypatch.setattr(script, "years_with_copied_dst", lambda paths, config: [])
    folder = script.confirmatory(script.paths, config, pilot, script.log)
    assert {"report.md", "numbers.json", "per_storm.csv", "lead.csv", "null.csv"} <= {
        f.name for f in folder.iterdir()
    }
    report = (folder / "report.md").read_text(encoding="utf-8")
    assert "clusters the pilot never saw" in report and "were fitted twice" in report
    with pytest.raises(script.NotRegistered, match="tek koşu"):  # registered: once
        script.confirmatory(script.paths, config, pilot, script.log)
    packed = script.pack(folder, script.paths, script.log)
    with zipfile.ZipFile(packed) as archive:
        names = archive.namelist()
    assert f"{folder.name}/report.md" in names and "ana/gunluk.txt" in names
    assert not any(name.endswith(".parquet") for name in names)


@pytest.mark.skipif(not pymsis_available(), reason="needs pymsis")
def test_epoch_script_reads_a_storm_and_judges_the_order(script, monkeypatch):
    epoch_script = importlib.import_module("epok_dogrulama")
    provider = epoch_script.GfzIndexProvider.from_file(script.paths.gfz, geomagnetic="measured")
    reference = epoch_script.QuietNrlmsisReference(provider)
    folder = script.paths.density("CHAMP")
    epoch = pd.Timestamp("2003-10-29T06:11:00Z")
    grid = epoch_script.EpochGrid(min_records=1)  # the fixture track has one record a minute
    assert epoch_script.one_storm(epoch, folder, "CHAMP", reference, grid) is None  # 1 of 5 days
    monkeypatch.setattr(
        epoch_script, "storm_days", lambda a, b: [pd.Timestamp("2003-10-29", tz="UTC")]
    )
    cells = epoch_script.one_storm(epoch, folder, "CHAMP", reference, grid)
    assert cells is not None and np.isfinite(cells).sum() > 100
    curves = epoch_script.band_curves([cells, cells], epoch_script.BANDS, n_resamples=10)
    text = epoch_script.summary(curves, 2, "deneme")
    assert "ilk yükselme" in text and "SIRA" in text


def test_cross_check_accepts_our_numbers_and_notices_a_wrong_one(script):
    pytest.importorskip("uncertis", reason="needs Uncertis (Python 3.11 or newer)")
    check = importlib.import_module("capraz_denetim")
    rng = np.random.default_rng(3)
    reference = np.exp(rng.normal(size=60))
    losses = pd.DataFrame({"n_samples": 1, "B3": reference})
    losses["M"] = reference * (1.0 - rng.normal(0.06, 0.05, 60)) ** 2
    boot = cluster_bootstrap(losses, reference="B3", candidate="M", n_resamples=10_000, seed=1)
    numbers = {
        "h1_rmse_reduction_percent": round(100 * boot.relative_rmse_reduction, 2),
        "h1_ci_low_percent": round(100 * boot.ci_low, 2),
        "h1_ci_high_percent": round(100 * boot.ci_high, 2),
    }
    p_raw = [0.004, 0.2, 0.03]
    lead = pd.DataFrame({"lead_bin": ["a", "b", "c"], "p_raw": p_raw, "p_holm": holm_adjust(p_raw)})
    losses["B3m"], losses["Mm"] = losses["B3"], losses["M"]
    decision = pd.DataFrame(
        {
            "hypothesis": ["H1", "H1b"],
            "comparison": ["M vs B3", "Mm vs B3m"],
            "relative_rmse_reduction": boot.relative_rmse_reduction,
            "ci_low": boot.ci_low,
            "ci_high": boot.ci_high,
        }
    )
    table, agree = check.cross_check(losses, lead, numbers, decision)
    assert agree and (table["sonuç"] == "uyuşuyor").sum() == 10
    _, agree = check.cross_check(losses, lead, numbers | {"h1_ci_low_percent": 9.9})
    assert not agree
    wrong = decision.assign(relative_rmse_reduction=boot.relative_rmse_reduction + 0.001)
    _, agree = check.cross_check(losses, lead, numbers, wrong)
    assert not agree
    # question 3: a gain that grows from 10 to 20 percent one way and stays at 10 the other way
    storms = [(1.0, 0.64, 2.0, 1.62, 1.0, 0.81, 3.0, 2.43), (2.0, 1.28, 1.0, 0.81) * 2]
    assert check.growth(storms[:1]) == pytest.approx(0.1)


def test_dst_download_is_checked_against_the_calendar(script):
    downloads = importlib.import_module("indir_dst")
    path = script.paths.raw / "kyoto/hour_dst_final_20031001_20031201.csv"
    gaps = downloads.missing_hours(path, script.paths.dst_info, "2003-01-01", "2004-01-01")
    assert len(gaps) == 8760 - 61 * 24 and gaps[0] == pd.Timestamp("2003-01-01", tz="UTC")


def test_the_code_counts_as_unchanged_only_from_a_clean_commit(script, monkeypatch, tmp_path):
    """Pages and the other research lines may change after a rehearsal; the code of the main
    analysis and its settings may not."""
    monkeypatch.setattr(script, "REPO", tmp_path)
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.org"]

    def git(*args: str) -> str:
        done = subprocess.run(
            ["git", "-C", str(tmp_path), *identity, *args], capture_output=True, text=True
        )
        assert done.returncode == 0, done.stderr
        return done.stdout.strip()

    for name in ("src/polar_precursor/a.py", "configs/main.toml", "plans/a.md"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("1\n", encoding="utf-8")
    git("init", "-q")
    git("add", "src", "configs", "plans")
    git("commit", "-q", "-m", "first")
    run = tmp_path / "results/kor_1"
    run.mkdir(parents=True)

    def ran_at(commit: str) -> bool:
        (run / "manifest.json").write_text(json.dumps({"code_commit": commit}), encoding="utf-8")
        return script.code_unchanged(run)

    first = script.code_commit()
    assert first == git("rev-parse", "HEAD") and ran_at(first) and not ran_at("")
    (tmp_path / "plans/a.md").write_text("2\n", encoding="utf-8")  # a page, not yet committed
    assert script.code_commit() == first and ran_at(first)
    git("add", "plans")
    git("commit", "-q", "-m", "a page")
    assert script.code_commit() != first and ran_at(first)
    (tmp_path / "src/mars_thermosphere").mkdir()
    (tmp_path / "src/mars_thermosphere/a.py").write_text("1\n", encoding="utf-8")
    assert script.code_commit() and ran_at(first)  # another line, not yet committed
    (tmp_path / "src/polar_precursor/b.py").write_text("2\n", encoding="utf-8")  # untracked counts
    assert script.code_commit() == "" and not ran_at(first)
    git("add", "src")
    git("commit", "-q", "-m", "code")
    assert script.code_commit() and not ran_at(first)


def test_a_world_without_a_gain_has_no_share_to_average(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    many = importlib.import_module("kor_dunyalar")
    columns = ["world", "seed", "number", "value", "ci_low", "ci_high", "answer"]
    gain = [("a", 1, 2, 0.04, 0.02, 0.06, "specific"), ("a", 1, 5, 0.9, 0.7, 1.1, "left")]
    none = [("a", 2, 2, 0.0, -0.01, 0.01, "small"), ("a", 2, 5, -505.0, np.nan, np.nan, "open")]
    for name, rows in (("gain", gain), ("none", none), ("run/genis", [])):
        (tmp_path / name).mkdir(parents=True)
        pd.DataFrame(rows, columns=columns).to_csv(tmp_path / name / "dunyalar.csv", index=False)
    measured = pd.DataFrame({"value": [0.09, 0.03, 0.03, np.nan, 0.96]})
    measured.to_csv(tmp_path / "run/genis/sorular.csv", index=False)
    both = many.summary([tmp_path / "gain", tmp_path / "none"], tmp_path / "run").set_index("soru")
    assert both["sayı"].to_dict() == {2: 2, 5: 1}
    assert both.loc[5, "ortalama"] == pytest.approx(90.0)
    assert both.loc[5, "yanıtlar"].count("1 x") == 2 and both.loc[5, "p"] == pytest.approx(0.5)
    text = many.as_text(many.summary([tmp_path / "none"], tmp_path / "run"))
    assert "| 5 | 0 | — | — | — | — | — | — | — | 1 x open |" in text and "505" not in text


def test_worlds_are_drawn_beside_the_measured_numbers(monkeypatch, tmp_path, capsys):
    pytest.importorskip("matplotlib")
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    many = importlib.import_module("kor_dunyalar")
    rows = [
        (world, seed, number, 0.01 * seed, 0.0, 0.03, "answer")
        for world in ("kutup_onde", "bos", "mine")
        for seed in range(3)
        for number in range(1, 6)
    ]
    columns = ["world", "seed", "number", "value", "ci_low", "ci_high", "answer"]
    pd.DataFrame(rows, columns=columns).to_csv(tmp_path / "dunyalar.csv", index=False)
    run = tmp_path / "run"
    (run / "genis").mkdir(parents=True)
    measured = pd.DataFrame({"value": 0.02, "ci_low": 0.01, "ci_high": 0.03}, index=range(5))
    measured.to_csv(run / "genis/sorular.csv", index=False)
    picture = tmp_path / "dunyalar.png"
    asked = ["--ozet", str(tmp_path), "--kosu", str(run), "--sekil", str(picture)]
    assert many.main(asked) == 0 and picture.stat().st_size > 10_000
    assert "| mine | 1 | 3 |" in capsys.readouterr().out
    with pytest.raises(SystemExit):  # nothing to draw beside
        many.main(["--ozet", str(tmp_path), "--sekil", str(picture)])
