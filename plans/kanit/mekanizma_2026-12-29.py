"""Kazancın kaynağını hangi ölçü ayırıyor: kutuptan gelen bir şey mi, ortak bir durum mu?

    PYTHONPATH=src python plans/kanit/mekanizma_2026-12-29.py <geçici klasör> [süreç] [sıra, 0-3]

Dünyalar `sahte_kazanc_2026-12-28.py`'dekiler: ham dosyalar üretilir, gerçek veri gibi okunur, yanıt
bellidir. Kutup payı 0 iken kutuptan ekvatora hiçbir şey taşınmaz; bütün enlemler aynı sürücülere,
kutup daha çabuk, yanıt verir ve ortak bir kaymayı paylaşır. Dünya başına:

  Mc / B3c            tam kontrole karşı kazanç
  p fırtına, koşullu  kutup dizisi bütün olarak / yalnız beklenmeyen kısmı fırtınalar arasında yer
                      değiştirince (199 yeniden düzenleme)
  yön farkı           kutup > ekvator kazancı eksi ekvator > kutup kazancı (Mc / B3c)
  büyüme              3. sorunun ölçüsü (plans/19): 60-105 dakikaya göre kazancın büyümesi, iki
                      yönün farkı; geç pencere 150-195 (önerilen), 105-195 ya da 150-240 dk
  gecikme             iki bandın sürücülerle açıklanamayan kısımlarının en çok uyuştuğu gecikme

Yayımlanmış yoğunluk modelleri (NRLMSIS, JB2008) hesaplanmaz: burada kullanılmıyorlar, süreyi iki
katına çıkarıyorlar.
"""

from __future__ import annotations

import importlib.util
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from types import ModuleType

from polar_precursor.config import ExperimentConfig, load_config
from polar_precursor.design.ladder import step
from polar_precursor.experiment import inputs
from polar_precursor.experiment.conditions import innovation_lags, travel_time
from polar_precursor.experiment.inputs import Paths, prepare
from polar_precursor.experiment.mechanism import OneWay, contrast, reversed_design
from polar_precursor.experiment.pipeline import with_needed_terms
from polar_precursor.experiment.pool import select_pool
from polar_precursor.metrics.scores import per_storm_losses
from polar_precursor.statistics.permutation import permutation_test
from polar_precursor.twin import write_twin
from polar_precursor.validation.moments import fast_cross_validate

HERE = Path(__file__).resolve().parent
CONFIG = HERE.parents[1] / "configs/main.toml"


PAIR = ("B3c", "Mc")
WINDOWS = {
    "150-195": ("150-195",),
    "105-195": ("105-150", "150-195"),
    "150-240": ("150-195", "195-240"),
}


def _module(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name.split("_2026")[0], HERE / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _worlds() -> dict:
    return _module("sahte_kazanc_2026-12-28").WORLDS


def _prepared(root: Path, config: ExperimentConfig) -> inputs.Prepared:
    whole = inputs.make_extras
    inputs.make_extras = lambda *a, **k: replace(whole(*a, **k), models=())
    try:
        return prepare(Paths(root), config, magnetic="dipole", log=lambda text: None)
    finally:
        inputs.make_extras = whole


def judge(name: str, folder: Path) -> str:
    worlds = _worlds()
    world = worlds[name][0]
    root = folder / f"dunya_{list(worlds).index(name)}"
    shutil.rmtree(root, ignore_errors=True)
    config = load_config(CONFIG)
    storms = replace(
        config.storms, period_start=f"{world.year}-01-01", period_end=f"{world.last_year}-12-31"
    )
    config = replace(config, storms=storms)
    seed = config.test.bootstrap_seed
    write_twin(root, world)
    data = _prepared(root, config)
    shutil.rmtree(root)
    design = with_needed_terms(select_pool(data.design, data.coverage, config).design, ["Mc"])
    turned = reversed_design(design, data.passes, data.storms, config)
    turned = with_needed_terms(turned, ["Mc"]).reset_index(drop=True)
    specs = [step(m) for m in PAIR]
    fitted = [fast_cross_validate(rows, specs, config) for rows in (design, turned)]
    there, back = (
        per_storm_losses(rows, result.predictions, by_satellite=True)
        for rows, result in zip((design, turned), fitted, strict=True)
    )
    both = there.index.intersection(back.index)
    ways = [table.loc[both, list(PAIR)].to_numpy().T for table in (there, back)]
    found = contrast(
        (ways[0][0], ways[0][1]), (ways[1][0], ways[1][1]), n_resamples=10_000, seed=seed
    )
    p = {
        unit: permutation_test(
            design, fitted[0], config, n_resamples=199, reference="B3c", candidate="Mc", unit=unit
        ).p_value
        for unit in ("storm", "conditional")
    }
    lag = travel_time(innovation_lags(design, config))
    sides = [OneWay(rows.reset_index(drop=True), config, PAIR) for rows in (design, turned)]
    measure = _module("buyume_saglamlik_2026-12-29").growth

    def cell(value: float, low: float, high: float) -> str:
        return f"{value:+.1f} [{low:+.1f}, {high:+.1f}]"

    cells = [
        name,
        str(len(both)),
        cell(*(100 * found[f"first_{key}"] for key in ("gain", "ci_low", "ci_high"))),
        f"{p['storm']:.3f}",
        f"{p['conditional']:.3f}",
        cell(*(100 * found[key] for key in ("difference", "ci_low", "ci_high"))),
        *(cell(*measure(sides, (late, ("60-105",)), PAIR, seed)[:3]) for late in WINDOWS.values()),
        f"{lag['lag_h']:.1f} [{lag['lag_ci_low']:.1f}, {lag['lag_ci_high']:.1f}]",
    ]
    return "| " + " | ".join(cells) + " |"


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    workers = int(argv[1]) if len(argv) > 1 else 1
    names = list(_worlds())
    first, last = map(int, argv[2].split("-")) if len(argv) > 2 else (0, len(names) - 1)
    print("Yüzde puanı [%95 küme aralığı]; gecikme saat\n")
    heads = ["kutup payı ve dünya", "küme", "Mc / B3c", "p fırtına", "p koşullu", "yön farkı"]
    heads += [f"büyüme {window}" for window in WINDOWS] + ["gecikme"]
    print("| " + " | ".join(heads) + " |")
    print("|" + " --- |" * len(heads))
    chosen = names[first : last + 1]
    with ProcessPoolExecutor(workers) as pool:
        for line in pool.map(judge, chosen, [Path(argv[0])] * len(chosen)):
            print(line, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
