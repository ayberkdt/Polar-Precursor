"""The scripts of the main analysis on a miniature ``data/raw`` made of the test fixtures.

Only one CHAMP day and three OMNI days exist here, so nothing is scored; the point is that every
file is found, read and joined the way it will be on the full data.
"""

from __future__ import annotations

import importlib
import shutil
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from polar_precursor.config import load_config
from polar_precursor.experiment import dataset as dataset_module
from polar_precursor.statistics import cluster_bootstrap, holm_adjust
from polar_precursor.synthetic import DenseConfig, dense_coverage, dense_design
from space_environment.analysis.reference_density import pymsis_available
from space_environment.io.kyoto import read_kyoto_dst_hapi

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
    """``scripts/ana_analiz.py`` pointed at a data folder that holds the fixtures."""
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    for name in ("ana_analiz", "epok_dogrulama", "indir_dst"):
        sys.modules.pop(name, None)
    module = importlib.import_module("ana_analiz")
    raw = tmp_path / "raw"
    for source, target in FILES.items():
        (raw / target).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(FIXTURES / source, raw / target)
    (raw / DAY).parent.mkdir(parents=True)
    (raw / DAY).write_bytes(b"")  # the reader is replaced below
    original = module.RAW
    for name in ("RAW", "GFZ", "HPO", "DST_INFO", "RC"):
        monkeypatch.setattr(module, name, raw / getattr(module, name).relative_to(original))
    monkeypatch.setattr(module, "DERIVED", tmp_path / "derived")
    monkeypatch.setattr(module, "WORK", tmp_path / "ana")
    monkeypatch.setattr(module, "BLOCKS", ((2003, 2003),))

    def read_day(path: Path) -> pd.DataFrame:
        assert path.name == Path(DAY).name
        track = pd.read_csv(
            FIXTURES / "champ_track_20031029_60s.csv", index_col="time_utc", parse_dates=True
        )
        track.index = pd.DatetimeIndex(track.index, name="time_utc")
        return track

    monkeypatch.setattr(dataset_module, "read_dns_acc_cdf", read_day)
    return module


def test_missing_packages_and_files_are_listed_at_once(script, monkeypatch):
    monkeypatch.setitem(script.PACKAGES, "no_such_package", "test")
    script.RC.unlink()
    absent = script.missing_inputs()
    assert any("no_such_package" in line for line in absent)
    assert {Path(line[6:]).name for line in absent if line.startswith("dosya ")} == {
        "icmetable2.xlsx",
        "GRACE-A",
    }


def test_an_incomplete_dst_series_stops_the_preparation(script):
    with pytest.raises(ValueError, match="Dst .* saat eksik"):
        script.dst_series()


@pytest.mark.skipif(not pymsis_available(), reason="needs pymsis")
def test_preparation_and_blind_pool_counts(script, monkeypatch, capsys):
    pytest.importorskip("pyarrow")
    path = script.RAW / "kyoto/hour_dst_final_20031001_20031201.csv"
    dst = read_kyoto_dst_hapi(path, script.DST_INFO)
    monkeypatch.setattr(script, "dst_series", lambda: dst)
    config = load_config(script.CONFIG)
    assert script.prepare(config) == 1  # nothing is built while an input is missing
    assert "GRACE-A" in capsys.readouterr().out and not script.WORK.exists()
    monkeypatch.setattr(script, "missing_inputs", lambda: [])
    assert script.prepare(config) == 0
    design, coverage, storms = script.prepared()
    assert set(design["satellite"]) == {"CHAMP"} and len(design) > 0
    assert {"extreme"} == set(design["intensity"])
    # one row per storm of the wanted classes; the cached parquet is read the second time
    assert coverage["days_found"].max() == 1 and storms.index.is_unique
    assert (script.DERIVED / "omni_min/omni_min2003.parquet").exists()
    script.check_layer_a(design, config)
    for block in ("polar", "mid"):
        for hemisphere in ("north", "south"):
            assert design[f"{block}_{hemisphere}_lag1"].notna().mean() > 0.9
    assert np.isfinite(design["drv_dst_latest_hour_nt"]).all()
    assert script.show_pool(config) == 0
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


def test_exploratory_and_confirmatory_runs_from_prepared_files(script, monkeypatch, tmp_path):
    """Synthetic rows in the place of the prepared files; both runs must end in a report."""
    pytest.importorskip("pyarrow")
    monkeypatch.setattr(script, "ROOT", tmp_path)
    monkeypatch.setattr(script, "build_manifest", lambda config, **extra: extra["extra"])
    world = DenseConfig(
        n_storms=26, passes=40, polar_gain=0.5, satellites=("CHAMP", "GRACE-A"), spacing_days=200
    )
    design = dense_design(world, seed=2)
    script.WORK.mkdir()
    design.to_parquet(script.WORK / "design.parquet", index=False)
    dense_coverage(design, seed=0).assign(days_found=6).to_csv(
        script.WORK / "coverage.csv", index=False
    )
    storms = design.groupby("group")["t0_utc"].min().rename("disturbance_utc").reset_index()
    storms = storms.rename(columns={"group": "cluster"}).assign(min_symh_nt=-100.0)
    storms.to_csv(script.WORK / "storms.csv")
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
    assert script.explore(config, pilot) == 0
    folder = next((tmp_path / "results").glob("kesif_*"))
    used = pd.read_parquet(folder / "design.parquet")
    assert set(used["satellite"]) == {"CHAMP"} and used["group"].max() < 14
    assert (folder / "report.md").read_text(encoding="utf-8").startswith("# EXPLORATORY")

    monkeypatch.setattr(script, "confirm_registration", lambda root, config: "0" * 40)
    assert script.confirmatory(config, pilot) == 0
    folder = next((tmp_path / "results").glob("ana_*"))
    assert {"report.md", "numbers.json", "per_storm.csv", "lead.csv", "null.csv"} <= {
        f.name for f in folder.iterdir()
    }
    assert "clusters the pilot never saw" in (folder / "report.md").read_text(encoding="utf-8")


@pytest.mark.skipif(not pymsis_available(), reason="needs pymsis")
def test_epoch_script_reads_a_storm_and_judges_the_order(script, monkeypatch):
    epoch_script = importlib.import_module("epok_dogrulama")
    provider = epoch_script.GfzIndexProvider.from_file(script.GFZ, geomagnetic="measured")
    reference = epoch_script.QuietNrlmsisReference(provider)
    folder = script.RAW / "density/CHAMP"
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
    table, agree = check.cross_check(losses, lead, numbers)
    assert agree and (table["sonuç"] == "uyuşuyor").sum() == 6
    _, agree = check.cross_check(losses, lead, numbers | {"h1_ci_low_percent": 9.9})
    assert not agree


def test_dst_download_is_checked_against_the_calendar(script):
    downloads = importlib.import_module("indir_dst")
    assert downloads.spans(2006, 2015) == [(2006, 2010), (2011, 2015)]
    path = script.RAW / "kyoto/hour_dst_final_20031001_20031201.csv"
    gaps = downloads.missing_hours(path, script.DST_INFO, 2003, 2003)
    assert len(gaps) == 8760 - 61 * 24 and gaps[0] == pd.Timestamp("2003-01-01", tz="UTC")
