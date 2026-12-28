"""Kutuptan ekvatora hiçbir şey taşınmayan dünyalarda kutup bloğu ne kadar kazandırıyor görünüyor?

    PYTHONPATH=src python plans/kanit/sahte_kazanc_2026-12-28.py <geçici klasör> [süreç]
        [dünya sırası, örnek 0-3]

`polar_precursor.twin` ham dosyaları yazar, `experiment.inputs.prepare` onları gerçek veri gibi
okur, kayıtlı katlarla dört taban sınanır: B3 (doğrusal sürücüler), B3m (aynı geçişlerin orta
enlemi), B3n (eğrilebilen sürücüler), B3c (ikisi birden, kayıtlı kontrol). Gradient boosting dört
dünyada koşulur. Dünya başına iki uydu ve yaklaşık 26 küme vardır; son üç satır beş yıllık, ana
analizin boyutundadır.

Hata düzeyi pilota ayarlıdır: B1, B2, D, B3 için pilotta 13,5 / 12,9 / 26,4 / 11,2 (plans/14,
100 x ln yoğunluk). "A" yasasında ln yoğunluk doymalı bir alanı izler; "B" yasası Liu ve ark.
(2010)'unkidir: yoğunluğun kendisi alanla doğrusal, doyma yok. Kutup payı 0 iken doğru yanıt sıfır
kazançtır. "yok" ile biten satırlar aynı fırtınalarla bir nedeni kapatır.
"""

from __future__ import annotations

import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

from polar_precursor.config import load_config
from polar_precursor.design.ladder import step
from polar_precursor.experiment.inputs import Paths, prepare
from polar_precursor.experiment.pipeline import with_needed_terms
from polar_precursor.experiment.pool import select_pool
from polar_precursor.metrics.scores import per_storm_losses
from polar_precursor.models.boosting import BoostingSettings
from polar_precursor.statistics.bootstrap import cluster_bootstrap
from polar_precursor.twin import TwinConfig, write_twin
from polar_precursor.validation.flexible import boosted_cross_validate
from polar_precursor.validation.moments import fast_cross_validate

CONFIG = Path(__file__).resolve().parents[2] / "configs/main.toml"
PAIRS = (("B3", "M"), ("B3m", "Mm"), ("B3n", "Mn"), ("B3c", "Mc"))
TREES = (("B3", "M"), ("B3m", "Mm"))
PILOT = TwinConfig(polar_gain=0.0, own_sd=0.10, drift_sd=0.22, storm_scale=0.8)
LIU = replace(PILOT, saturation=None, additive=True)
FIVE_YEARS = {"year": 2002, "years": 5, "n_storms": 140}  # both satellites flew in all of them
WORLDS: dict[str, tuple[TwinConfig, bool]] = {
    **{f"0, yasa A, tohum {s}": (replace(PILOT, seed=s), s == 1) for s in (1, 2, 3, 4)},
    **{f"0, yasa B, tohum {s}": (replace(LIU, seed=s), s == 1) for s in (1, 2, 3, 4)},
    "0, yasa A, tohum 1, eğrilik yok": (replace(PILOT, saturation=None), True),
    "0, yasa A, tohum 1, enlemlerin ortak kayması yok": (replace(PILOT, drift_sd=0.0), False),
    "0, yasa A, tohum 1, alçak enlemin kendi değişkenliği yok": (replace(PILOT, own_sd=0.0), False),
    "0,25, yasa B, tohum 1": (replace(LIU, polar_gain=0.25), True),
    "0,25, yasa B, tohum 2": (replace(LIU, polar_gain=0.25, seed=2), False),
    "0, yasa A, beş yıl": (replace(PILOT, **FIVE_YEARS), False),
    "0, yasa B, beş yıl": (replace(LIU, **FIVE_YEARS), False),
    "0,25, yasa B, beş yıl": (replace(LIU, polar_gain=0.25, **FIVE_YEARS), False),
}


def judge(name: str, folder: Path) -> str:
    world, with_trees = WORLDS[name]
    root = folder / f"dunya_{list(WORLDS).index(name)}"
    shutil.rmtree(root, ignore_errors=True)
    config = load_config(CONFIG)
    storms = replace(
        config.storms, period_start=f"{world.year}-01-01", period_end=f"{world.last_year}-12-31"
    )
    config = replace(config, storms=storms)
    write_twin(root, world)
    data = prepare(Paths(root), config, magnetic="dipole", log=lambda text: None)
    shutil.rmtree(root)
    design = with_needed_terms(select_pool(data.design, data.coverage, config).design, ["Mc"])
    names = ["B1", "B2", "D", *(m for pair in PAIRS for m in pair)]
    fitted = fast_cross_validate(design, [step(m) for m in names], config)
    losses = per_storm_losses(design, fitted.predictions, by_satellite=True)

    def gain(table, reference: str, candidate: str) -> str:
        found = cluster_bootstrap(
            table, reference=reference, candidate=candidate, n_resamples=4_000, seed=20270207
        )
        return (
            f"{100 * found.relative_rmse_reduction:+.1f} "
            f"[{100 * found.ci_low:+.1f}, {100 * found.ci_high:+.1f}]"
        )

    cells = [gain(losses, a, b) for a, b in PAIRS]
    if with_trees:
        specs = [step(m) for pair in TREES for m in pair]
        trees, _ = boosted_cross_validate(design, specs, config, settings=BoostingSettings())
        boosted = per_storm_losses(design, trees, by_satellite=True)
        cells += [gain(boosted, a, b) for a, b in TREES]
    else:
        cells += ["", ""]
    level = " / ".join(f"{100 * np.sqrt(losses[m].mean()):.1f}" for m in ("B1", "B2", "D", "B3"))
    return "| " + " | ".join([name, str(len(losses)), level, *cells]) + " |"


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    folder = Path(argv[0])
    workers = int(argv[1]) if len(argv) > 1 else 1
    first, last = map(int, argv[2].split("-")) if len(argv) > 2 else (0, len(WORLDS) - 1)
    chosen = list(WORLDS)[first : last + 1]
    print("RMSE azalması, yüzde [%95 küme aralığı]. RMSE: 100 x ln yoğunluk\n")
    heads = ["kutup payı ve dünya", "küme", "RMSE B1 / B2 / D / B3"]
    heads += [f"{b} / {a}" for a, b in PAIRS] + [f"ağaçlar {b} / {a}" for a, b in TREES]
    print("| " + " | ".join(heads) + " |")
    print("|" + " --- |" * len(heads))
    with ProcessPoolExecutor(workers) as pool:
        for line in pool.map(judge, chosen, [folder] * len(chosen)):
            print(line, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
