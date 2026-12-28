"""Ana analiz: katalog, veri seti, havuz (kör sayım), keşif ve doğrulayıcı koşu.

    PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py prova
    PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py hazirla
    PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py havuz
    PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py kesif --pilot results/pilot_...
    PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py kos --pilot results/pilot_...

prova    Aynı zincir, sentetik iki uydulu fırtınalarla; veri gerekmez, etiket istemez.
hazirla  2001-2015 için tek katalog (küme numaraları bloklar arasında yeniden başlamaz), uydu ×
         beş yıllık blok başına tasarım. Hiçbir puan hesaplanmaz. Fırtına başına önbellek vardır;
         kesilirse aynı komut kaldığı yerden sürer.
havuz    Hangi kural kaç küme götürüyor, L1 kapsamı ne kadar. Yine puan yok: çıktısı koşudan önce
         danışmana gönderilebilir.
kesif    Aynı analiz, yalnız pilotun zaten baktığı kümelerde ve yalnız CHAMP ile. Yeni fırtınaya
         bakmadığı için etiket istemez; sonucu keşiftir.
kos      Doğrulayıcı koşu. Yalnız `required_tag` etiketini taşıyan, değişikliksiz bir çalışma
         ağacında çalışır. --pilot verilirse pilotun görmediği kümeler ayrıca raporlanır.

Girdiler data/raw altında (data/README.md); çıktı results/ana/ ve results/ana_<YYYYMMDD_HHMM>/.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import time
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig, load_config
from polar_precursor.design.drivers import CombinedDrivers
from polar_precursor.design.matrix import INTENSITY_ORDER, cluster_classes
from polar_precursor.experiment.dataset import build_dataset
from polar_precursor.experiment.main_run import (
    NotRegistered,
    analyse,
    check_layer_a,
    cluster_severity,
    clusters_of,
    confirm_registration,
    headline_numbers,
    main_report,
)
from polar_precursor.experiment.manifest import build_manifest, write_manifest
from polar_precursor.experiment.pool import driver_coverage_table, select_pool
from polar_precursor.experiment.report import markdown_table
from polar_precursor.synthetic import DenseConfig, dense_coverage, dense_design
from space_environment.analysis.catalog import build_storm_catalog, read_richardson_cane
from space_environment.analysis.features import DriverFeatureBuilder
from space_environment.analysis.index_features import IndexFeatureBuilder
from space_environment.analysis.reference_density import QuietNrlmsisReference
from space_environment.io.gfz import read_gfz_hpo
from space_environment.io.kyoto import read_kyoto_dst_hapi
from space_environment.io.omni import read_omni_hro
from space_environment.physics.shock import detect_shocks
from space_environment.physics.space_weather import GfzIndexProvider

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
DERIVED = ROOT / "data/derived"
WORK = ROOT / "results/ana"
CONFIG = ROOT / "configs/main.toml"
GFZ = RAW / "gfz/Kp_ap_Ap_SN_F107_since_1932.txt"
HPO = RAW / "gfz/Hp30_ap30_complete_series.txt"
DST_INFO = RAW / "kyoto/hour_dst_final_info.json"
RC = RAW / "catalog/icmetable2.xlsx"
BLOCKS = ((2001, 2005), (2006, 2010), (2011, 2015))
SATELLITE_YEARS = {"CHAMP": (2001, 2010), "GRACE-A": (2002, 2015)}
#: Yedi sütun: katalog dördünü, sürücü kurucu hepsini ister. 44 sütunlu yıllık çerçeve 185 MB.
OMNI_COLUMNS = [
    "bz_gsm_nt",
    "by_gsm_nt",
    "b_magnitude_nt",
    "flow_speed_km_s",
    "proton_density_cm3",
    "flow_pressure_npa",
    "sym_h_nt",
]
CATALOG_COLUMNS = ["sym_h_nt", "bz_gsm_nt", "flow_speed_km_s", "proton_density_cm3"]
#: En uzun öznitelik belleği 57 saat; blok başındaki fırtına önceki yılın son günlerini görür.
OVERLAP = pd.Timedelta(5, unit="D")
PACKAGES = {
    "apexpy": "yoksa enlemler sessizce coğrafi olur; kurulum plans/04",
    "pymsis": "referans yoğunluk",
    "cdflib": "yoğunluk dosyaları",
    "openpyxl": "fırtına listesi",
    "pyarrow": "parquet dosyaları",
}

clock = time.perf_counter()


def lap(label: str) -> None:
    global clock
    now = time.perf_counter()
    print(f"  [{now - clock:6.1f} s] {label}", flush=True)
    clock = now


def missing_inputs() -> list[str]:
    """Uzun koşudan önce sorulur: eksik paket ve dosyaların hepsi birden."""
    absent = [
        f"paket {name} ({why})"
        for name, why in PACKAGES.items()
        if importlib.util.find_spec(name) is None
    ]
    paths = [GFZ, HPO, DST_INFO, RC, *(RAW / "density" / name for name in SATELLITE_YEARS)]
    for year in range(BLOCKS[0][0], BLOCKS[-1][1] + 1):
        if not (DERIVED / f"omni_min/omni_min{year}.parquet").exists():
            paths.append(RAW / f"omni/yearly_min/omni_min{year}.asc")
    return absent + [f"dosya {path}" for path in paths if not path.exists()]


def omni_year(year: int) -> pd.DataFrame:
    """Bir yılın yedi sütunu; ilk okumadan sonra parquet'ten."""
    cache = DERIVED / f"omni_min/omni_min{year}.parquet"
    if cache.exists():
        return pd.read_parquet(cache)
    frame = read_omni_hro(RAW / f"omni/yearly_min/omni_min{year}.asc", cadence="1min")
    frame = frame[OMNI_COLUMNS]
    cache.parent.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(cache)
    return frame


def omni_block(first: int, last: int) -> pd.DataFrame:
    parts = [omni_year(year) for year in range(first, last + 1)]
    if first > BLOCKS[0][0]:
        before = omni_year(first - 1)
        parts.insert(0, before[before.index >= before.index[-1] - OVERLAP])
    return pd.concat(parts)


def dst_series() -> pd.DataFrame:
    """Kyoto Dst, klasördeki bütün dönem dosyalarından; dönem eksikse durur."""
    paths = sorted((RAW / "kyoto").glob("hour_dst_final_*_*.csv"))
    if not paths:
        raise FileNotFoundError("data/raw/kyoto altında hour_dst_final_*.csv yok.")
    table = pd.concat([read_kyoto_dst_hapi(path, DST_INFO) for path in paths]).sort_index()
    table = table[~table.index.duplicated()]
    first = pd.Timestamp(f"{BLOCKS[0][0]}-01-01", tz="UTC")
    last = pd.Timestamp(f"{BLOCKS[-1][1]}-12-31T23:00:00", tz="UTC")
    wanted = pd.date_range(first, last, freq="h")
    missing = wanted.difference(table.index)
    if len(missing):
        raise ValueError(
            f"Dst {len(missing)} saat eksik ({missing[0]:%Y-%m-%d} … {missing[-1]:%Y-%m-%d}). "
            "Eksik dönem: scripts/indir_dst.py 2006 2015"
        )
    return table


def build_catalog(config: ExperimentConfig) -> pd.DataFrame:
    years = range(BLOCKS[0][0], BLOCKS[-1][1] + 1)
    omni = pd.concat([omni_year(year)[CATALOG_COLUMNS] for year in years])
    lap(f"OMNI {len(omni)} dakika")
    storms = build_storm_catalog(
        read_richardson_cane(RC).between(years[0], years[-1]),
        omni,
        cluster_gap_h=config.cv.buffer_h,
        min_symh_coverage=config.storms.min_symh_coverage,
    )
    storms["cluster_class"] = storms["cluster"].map(cluster_classes(storms))
    lap(f"katalog: {len(storms)} ICME, {storms['cluster'].nunique()} küme")
    return storms


def prepare(config: ExperimentConfig) -> int:
    if absent := missing_inputs():
        print("eksik:\n  " + "\n  ".join(absent))
        return 1
    WORK.mkdir(parents=True, exist_ok=True)
    dst = dst_series()
    storms = build_catalog(config)
    storms.to_csv(WORK / "storms.csv")
    # Zayıf kümelerin tasarımı kurulmaz: birincil havuzda yerleri yok (madde 1).
    wanted = INTENSITY_ORDER[INTENSITY_ORDER.index(config.pool.min_class) :]
    storms = storms[storms["cluster_class"].isin(wanted)]
    provider = GfzIndexProvider.from_file(GFZ, geomagnetic="measured")
    reference = QuietNrlmsisReference(provider)
    indices = IndexFeatureBuilder(provider, hpo=read_gfz_hpo(HPO), dst=dst)
    designs, coverages = [], []
    for first, last in BLOCKS:
        omni = omni_block(first, last)
        drivers = CombinedDrivers(
            solar_wind=DriverFeatureBuilder(omni, shocks=detect_shocks(omni)), indices=indices
        )
        del omni
        lap(f"{first}-{last} sürücüleri hazır")
        year = storms["disturbance_utc"].dt.year
        for satellite, (sat_first, sat_last) in SATELLITE_YEARS.items():
            rows = storms.index[(year >= max(first, sat_first)) & (year <= min(last, sat_last))]
            if not len(rows):
                continue
            design, coverage = build_dataset(
                storms,
                cdf_dir=RAW / "density" / satellite,
                satellite=satellite,
                reference_model=reference,
                drivers=drivers,
                oracle_drivers=drivers,
                config=config,
                storm_rows=list(rows),
                cache_dir=DERIVED / "design_cache" / satellite,
            )
            designs.append(design)
            coverages.append(coverage.assign(satellite=satellite))
            lap(f"{satellite} {first}-{last}: {len(design)} satır, {len(rows)} ICME")
    pd.concat(designs, ignore_index=True).to_parquet(WORK / "design.parquet", index=False)
    pd.concat(coverages, ignore_index=True).to_csv(WORK / "coverage.csv", index=False)
    print(f"yazıldı: {WORK}")
    return 0


def prepared() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    if not (WORK / "design.parquet").exists():
        raise FileNotFoundError("önce: scripts/ana_analiz.py hazirla")
    storms = pd.read_csv(WORK / "storms.csv", index_col=0, parse_dates=["disturbance_utc"])
    coverage = pd.read_csv(WORK / "coverage.csv", parse_dates=["start"])
    return pd.read_parquet(WORK / "design.parquet"), coverage, storms


def show_pool(config: ExperimentConfig) -> int:
    design, coverage, _ = prepared()
    check_layer_a(design, config)
    pool = select_pool(design, coverage, config)
    text = "\n".join(
        [
            f"# Birincil havuz, {datetime.now():%Y-%m-%d %H:%M} (puan hesaplanmadı)",
            "",
            f"Yapılandırma `{config.name}` ({config.digest()[:12]}).",
            "",
            markdown_table(pool.funnel),
            "",
            "Madde 14 eşiği başka olsaydı (kural 1'den sonraki satırlar):",
            "",
            markdown_table(
                driver_coverage_table(design[design["intensity"].isin(INTENSITY_ORDER[1:])]),
                floats="{:.2f}",
            ),
            "",
        ]
    )
    (WORK / "havuz.md").write_text(text, encoding="utf-8")
    print(text)
    return 0


def pilot_disturbances(folder: Path) -> pd.Series:
    """Pilotun baktığı fırtınaların zamanları (küme numaraları o kataloğa özgü)."""
    storms = pd.read_csv(folder / "storms.csv", parse_dates=["disturbance_utc"])
    chosen = pd.read_csv(folder / "clusters.csv")["cluster"]
    return storms.loc[storms["cluster"].isin(chosen), "disturbance_utc"]


def write_result(out: Path, result, config: ExperimentConfig, *, title: str, extra: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.md").write_text(main_report(result, title=title), encoding="utf-8")
    numbers = headline_numbers(result)
    (out / "numbers.json").write_text(json.dumps(numbers, indent=2), encoding="utf-8")
    result.run.per_storm.to_csv(out / "per_storm.csv")
    result.run.scores.to_csv(out / "scores.csv", index=False)
    result.pool.funnel.to_csv(out / "pool.csv", index=False)
    for name, table in result.tables.items():
        table.to_csv(out / f"{name}.csv", index=False)
    if result.run.permutation is not None:
        np.savetxt(out / "null.csv", result.run.permutation.null, header="relative_rmse_reduction")
    result.pool.design.assign(fold=result.run.cv.fold).to_parquet(
        out / "design.parquet", index=False
    )
    result.run.cv.predictions.to_parquet(out / "predictions.parquet", index=False)
    write_manifest(out / "manifest.json", build_manifest(config, root=ROOT, **extra))


def explore(config: ExperimentConfig, pilot: Path) -> int:
    """Pilotun kümeleri, bugünkü kurallarla. Görülmemiş hiçbir fırtınanın puanına bakılmaz."""
    design, coverage, storms = prepared()
    seen = clusters_of(storms, pilot_disturbances(pilot))
    rows = design["group"].isin(seen) & (design["satellite"] == "CHAMP")
    days = coverage["group"].isin(seen) & (coverage["satellite"] == "CHAMP")
    lap(f"pilotun gördüğü küme: {len(seen)}")
    result = analyse(
        design[rows].reset_index(drop=True),
        coverage[days].reset_index(drop=True),
        config,
        severity=cluster_severity(storms),
    )
    lap("analiz")
    out = ROOT / "results" / f"kesif_{datetime.now():%Y%m%d_%H%M}"
    write_result(
        out,
        result,
        config,
        title="EXPLORATORY: the pilot's clusters under the current rules, CHAMP only",
        extra={"data_files": [CONFIG, WORK / "design.parquet"], "extra": {"clusters": seen}},
    )
    print(f"\nKEŞİF, doğrulama değil\n{result.run.primary_line()}\nrapor: {out / 'report.md'}")
    return 0


def confirmatory(config: ExperimentConfig, pilot: Path | None) -> int:
    commit = confirm_registration(ROOT, config)
    design, coverage, storms = prepared()
    seen = clusters_of(storms, pilot_disturbances(pilot)) if pilot is not None else []
    lap(f"kayıtlı sürüm {commit[:7]}; pilotun gördüğü küme: {len(seen)}")
    result = analyse(
        design, coverage, config, severity=cluster_severity(storms), pilot_clusters=seen
    )
    lap("analiz")
    out = ROOT / "results" / f"ana_{datetime.now():%Y%m%d_%H%M}"
    files = [CONFIG, WORK / "design.parquet", WORK / "coverage.csv", WORK / "storms.csv"]
    write_result(
        out,
        result,
        config,
        title="Main analysis",
        extra={"data_files": files, "extra": {"pilot_clusters": seen}},
    )
    print(f"\n{result.decision.reading()}\n{result.run.primary_line()}\nrapor: {out / 'report.md'}")
    return 0


def rehearsal(config: ExperimentConfig, *, full: bool) -> int:
    """Zinciri sentetik fırtınalarla uçtan uca dener. Sayıları bulgu değildir."""
    world = DenseConfig(
        n_storms=140 if full else 40,
        polar_gain=0.4,
        satellites=("CHAMP", "GRACE-A"),
        gap_share=0.25,
        spacing_days=5400 / (140 if full else 40),
    )
    design = dense_design(world, seed=1)
    coverage = dense_coverage(design, seed=1)
    lap(f"sentetik: {len(design)} satır, {design['group'].nunique()} küme")
    if not full:
        test = replace(config.test, bootstrap_resamples=1_000, permutation_resamples=99)
        config = replace(config, test=test)
    result = analyse(
        design,
        coverage,
        config,
        severity=-design.groupby("group")["target_value"].max(),
        pilot_clusters=range(0, 30, 2),
    )
    lap("analiz")
    out = ROOT / "results" / f"prova_{datetime.now():%Y%m%d_%H%M}"
    write_result(
        out,
        result,
        config,
        title="REHEARSAL on synthetic storms: these numbers are not findings",
        extra={"extra": {"synthetic": str(world)}},
    )
    print(f"\n{result.decision.reading()}\n{result.run.primary_line()}\nrapor: {out / 'report.md'}")
    return 0


def main(argv: list[str]) -> int:
    commands = {"prova", "hazirla", "havuz", "kesif", "kos"}
    if not argv or argv[0] not in commands:
        print(__doc__)
        return 2
    config = load_config(CONFIG)
    print(f"{argv[0]}: yapılandırma {config.name} {config.digest()[:12]}")
    try:
        if argv[0] == "prova":
            return rehearsal(config, full="--tam" in argv)
        if argv[0] == "hazirla":
            return prepare(config)
        if argv[0] == "havuz":
            return show_pool(config)
        pilot = Path(argv[argv.index("--pilot") + 1]) if "--pilot" in argv else None
        if argv[0] == "kos":
            return confirmatory(config, pilot)
        if pilot is None:
            print("kesif için --pilot <pilot klasörü> gerekli")
            return 2
        return explore(config, pilot)
    except (NotRegistered, FileNotFoundError) as problem:
        print(f"durdu: {problem}")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
