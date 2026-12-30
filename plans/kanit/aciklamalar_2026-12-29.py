"""Hangi açıklama hangi soruya hangi yanıtı veriyor? (plans/21'deki tablonun sınaması)

    PYTHONPATH=src python plans/kanit/aciklamalar_2026-12-29.py <boş klasör> [işçi] [satırlar]

Kutup geçişleri alçak enlemi birkaç ayrı nedenle öngörebilir. Her satır, yalnız bir nedenin var
olduğu, iki uydulu, üç yıllık bir sentetik dünya. Beş araştırma sorusunun kodu değişmeden koşar;
yanıt `experiment/questions.py`nin kurallarından çıkar. Yayımlanmış yoğunluk modelleri
hesaplanmaz. Bir işçi 1,5 GB bellek ister. [satırlar]: "4" ya da "5,6".
"""

from __future__ import annotations

import importlib.util
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from types import ModuleType

import pandas as pd

from polar_precursor.config import ExperimentConfig, load_config
from polar_precursor.design.ladder import step
from polar_precursor.experiment.benchmark import what_remains
from polar_precursor.experiment.extended import load_material, run_extended
from polar_precursor.experiment.inputs import Paths, prepare, read_storms
from polar_precursor.experiment.main_run import analyse, cluster_severity
from polar_precursor.experiment.pipeline import with_needed_terms
from polar_precursor.experiment.questions import answers
from polar_precursor.twin import PILOT_LIKE, TwinConfig, write_twin
from polar_precursor.validation.moments import fast_cross_validate

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
YEARS = {"year": 2002, "years": 3, "n_storms": 120, "chained": 0.4, "polar_gain": 0.0}
BASE = replace(PILOT_LIKE, **YEARS)
WORLDS: dict[str, TwinConfig] = {
    "yalnız sürücü yanıtı (taban kusurlu)": BASE,
    "kutup 130-170 dk önde, dörtte biri iniyor": replace(BASE, polar_gain=0.25),
    "bütün enlemler birlikte, sürücü göstermiyor": replace(BASE, shared_sd=0.10),
    "alet hatası, saatler içinde değişen": replace(BASE, wobble_sd=0.10),
    "kutup önde ve bütün enlemler birlikte": replace(BASE, polar_gain=0.25, shared_sd=0.10),
    # En zorlu iki hal: ortak işaret güçlü, kutbun kendi değişkenliği onu örtmüyor.
    "bütün enlemler birlikte, güçlü; kutup sakin": replace(BASE, shared_sd=0.20, hidden_sd=0.05),
    "alet hatası güçlü; kutup sakin": replace(BASE, wobble_sd=0.20, hidden_sd=0.05),
    # L1'deki ölçüm Dünya'ya varan alanı kaçırıyor. Yoğunluk ve yerdeki indeksler gerçek alana
    # yanıt veriyor, kutup daha çabuk (120 dakikalık hafıza; ekvatorda 240). Hiçbir şey taşınmıyor.
    "sürücüler eksik ölçülüyor": replace(BASE, driver_error_sd=0.5),
    # Aynısı; öngörü hataları gerçek fırtınalarınki kadar (kor_dunyalar.py ile ayarlandı).
    "sürücüler eksik ölçülüyor, hata düzeyi gerçek": replace(
        BASE, driver_error_sd=0.5, own_sd=0.04, hidden_sd=0.10
    ),
    # Yerdeki indeksler de gerçek alanı ancak kabaca gösteriyor (ln AE ve ln PC'de 0,35).
    "sürücüler eksik, yerdeki indeksler gürültülü, hata düzeyi gerçek": replace(
        BASE, driver_error_sd=0.5, own_sd=0.04, hidden_sd=0.10, index_error_sd=0.35
    ),
    "kutup önde, hata düzeyi gerçek": replace(BASE, polar_gain=0.25, own_sd=0.04, hidden_sd=0.10),
}


def script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("ana_analiz", ROOT / "scripts/ana_analiz.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["ana_analiz"] = module
    spec.loader.exec_module(module)
    return module


def missed_energy(design: pd.DataFrame, config: ExperimentConfig) -> pd.DataFrame:
    """5. sorunun ölçüsü, bütün merdiven koşulmadan."""
    names = ["B3c", "Mc", "B3g", "Mg"]
    rows = with_needed_terms(design, names)
    predictions = fast_cross_validate(rows, [step(name) for name in names], config).predictions
    return what_remains(rows, predictions, config)


def judge(name: str, folder: Path) -> str:
    world, paths = WORLDS[name], Paths(folder / f"dunya_{list(WORLDS).index(name)}")
    shutil.rmtree(paths.root, ignore_errors=True)
    config = load_config(ROOT / "configs/main.toml")
    period = replace(
        config.storms, period_start=f"{world.year}-01-01", period_end=f"{world.last_year}-12-31"
    )
    config = replace(config, storms=period)
    write_twin(paths.root, world)
    data = prepare(paths, config, magnetic="dipole", with_models=False, log=lambda text: None)
    shutil.rmtree(paths.raw)
    result = analyse(data.design, data.coverage, config, severity=cluster_severity(data.storms))
    run = paths.results / "ana"
    script().write_result(run, result, config, title="synthetic", extra={}, data=data)
    material = load_material(
        run,
        pd.read_parquet(run / "passes.parquet"),
        read_storms(run / "storms.csv"),
        config,
        trees=False,
        null_resamples=99,
        log=lambda text: None,
    )
    run_extended(run, material, parts=["satellites", "mechanism"], title="synthetic")
    left = missed_energy(material.design, config)
    left.to_csv(run / "genis/remaining.csv", index=False)
    table = answers(run, config)
    table.to_csv(folder / f"yanit_{list(WORLDS).index(name)}.csv", index=False)
    cells = [name, str(int(table["n_storms"].iloc[0]))]
    for _, row in table.iterrows():
        cells.append(
            f"{100 * row['value']:+.1f} [{100 * row['ci_low']:+.1f}, {100 * row['ci_high']:+.1f}] "
            f"{row['answer']}"
        )
    shutil.rmtree(paths.root)
    return "| " + " | ".join(cells) + " |"


def main(argv: list[str]) -> int:
    folder = Path(argv[0])
    folder.mkdir(parents=True, exist_ok=True)
    heads = ["var olan neden", "küme", "1 Değer", "2 Özgülük", "3 Öncülük", "4 Alet", "5 Kaçan"]
    print("Yüzde ve yüzde puanı [%95 küme aralığı], ardından kuralın yanıtı\n")
    print("| " + " | ".join(heads) + " |")
    print("| " + " | ".join(["---"] * len(heads)) + " |", flush=True)
    chosen = [int(k) for k in argv[2].split(",")] if len(argv) > 2 else range(len(WORLDS))
    names = [list(WORLDS)[k] for k in chosen]
    with ProcessPoolExecutor(int(argv[1]) if len(argv) > 1 else 1) as pool:
        for line in pool.map(judge, names, [folder] * len(names)):
            print(line, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
