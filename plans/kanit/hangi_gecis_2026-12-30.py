"""Kazancı hangi geçiş taşıyor: en son biten mi, bir yörünge ve daha eski olanlar mı?

    PYTHONPATH=src:scripts python plans/kanit/hangi_gecis_2026-12-30.py \\
        <kök> <results/kesif_…> <çıktı.csv> [tekrar]

Bir bozulma kutuptan alçak enleme saatlerce sonra varıyorsa, uzağa öngörüde yalnız yeni biten geçiş
işe yarar, yakına öngörüde o henüz erken gelmiş bir haberdir. Yavaş değişen ortak bir düzeyse bilgi,
eski geçişler de onu bilir. Üç Mc (sekiz öteki bant geçişi; yalnız her yanın sonuncusu; yalnız
ondan eskiler), her öngörü süresine ayrı model, taban B3c, iki yönde. Aynı ölçü, geçişlerin gerçek
yoğunluğuyla (keşif: CHAMP, pilotun gördüğü kümeler) ve yanıtı bilinen dünyalarda: `kutup_onde`,
taşınma süresi 90, 130, 170 ve 210 dakika (yerel zamana göre 40 dakika kadar fazlası), ve hiçbir
şeyin taşınmadığı iki dünya. Betimleyici: hiçbir karara girmez.

Keşifte eski geçişler iki yönde de bu dünyalardakinden çok katıyor. Son dört dünya bunun için:
`kutup_onde`ye, onu verebilecek dört neden sırayla ekleniyor. Hiçbiri vermiyor.
"""

from __future__ import annotations

import sys
import tempfile
from dataclasses import replace
from pathlib import Path

import kor_dunyalar
import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig, load_config
from polar_precursor.experiment.inputs import Paths
from polar_precursor.experiment.mechanism import OneWay, reversed_design
from polar_precursor.experiment.pipeline import with_needed_terms
from polar_precursor.experiment.same_storms import SameStorms

ROOT = Path(__file__).resolve().parents[2]
BINS = ("60-105", "105-150", "150-195", "195-240", "240-270")
#: Ad: `kor_dunyalar.py`deki dünya, değişen ayarlar, yanıtın fırtınadan fırtınaya saçılımı (ln).
WORLDS = {
    f"kutup_onde {m:.0f} dk": ("kutup_onde", {"travel_min": m}, 0.0)
    for m in (90.0, 130.0, 170.0, 210.0)
}
WORLDS |= {
    "l1_hizli": ("l1_hizli", {}, 0.0),
    "l1_olculen": ("l1_olculen", {}, 0.0),
    "+ ortak düzey, 1 saat": ("kutup_onde", {"shared_sd": 0.08, "shared_memory_min": 60.0}, 0.0),
    "+ ortak düzey, 1 gün": ("kutup_onde", {"shared_sd": 0.12, "shared_memory_min": 1500.0}, 0.0),
    "+ alet kayması": ("kutup_onde", {"wobble_sd": 0.06}, 0.0),
    "+ yanıt gücü fırtınaya göre": ("kutup_onde", {}, 0.25),
}
FIRST_SEED = 40_000
KEYS = ["world", "way", "passes"]


def gains(rows: pd.DataFrame, config: ExperimentConfig) -> list[dict[str, object]]:
    rows = with_needed_terms(rows, ("B3c", "Mc")).reset_index(drop=True)
    other = [c for c in rows.columns if c.startswith("polar_")]
    without = {
        "all": [],
        "latest": [c for c in other if not c.endswith("_lag1")],
        "older": [c for c in other if c.endswith("_lag1")],
    }
    out: list[dict[str, object]] = []
    for name in BINS:
        base = OneWay(rows, config, ("B3c",)).losses([name])["B3c"].mean()
        for which, columns in without.items():
            left = OneWay(rows.drop(columns=columns), config, ("Mc",)).losses([name])["Mc"].mean()
            out.append({"passes": which, "bin": name, "gain": 100 * (1 - np.sqrt(left / base))})
    return out


def both_ways(there: pd.DataFrame, back: pd.DataFrame, config: ExperimentConfig) -> pd.DataFrame:
    ways = {"pole to equator": there, "equator to pole": back}
    return pd.DataFrame(
        [{"way": way, **row} for way, rows in ways.items() for row in gains(rows, config)]
    )


def main(root: Path, run: Path, out: Path, count: int) -> None:
    config = load_config(ROOT / "configs/main.toml")
    storms = replace(config.storms, satellites=("CHAMP",), period_end="2005-12-31")
    config, paths = replace(config, storms=storms), Paths(root)
    catalog = pd.read_csv(run / "storms.csv", index_col=0)
    for column in catalog.filter(like="_utc"):
        catalog[column] = pd.to_datetime(catalog[column], utc=True)
    design = pd.read_parquet(run / "design.parquet")
    turned = reversed_design(design, pd.read_parquet(run / "passes.parquet"), catalog, config)
    tables = [both_ways(design, turned, config).assign(world="measured", seed=0)]
    only = catalog["disturbance_utc"].loc[design["info_storm_row"].astype(int).unique()]
    with tempfile.TemporaryDirectory() as folder:
        same = SameStorms(paths, config, Path(folder), every=3, only=list(only))
    felt, unsure = kor_dunyalar.what_the_ground_felt(paths, config)
    storm = np.unique(same.passes["storm_row"], return_inverse=True)[1]
    for seed in range(FIRST_SEED, FIRST_SEED + count):
        strength = np.random.default_rng([seed, 9]).normal(size=storm.max() + 1)[storm]
        for name, (kind, changed, spread) in WORLDS.items():
            truth = replace(kor_dunyalar.WORLDS[kind], seed=seed, driver_error_sd=unsure, **changed)
            means = same.pass_means(same.density(truth, felt)) * np.exp(spread * strength)
            rows = both_ways(*same.designs(means), config)
            tables.append(rows.assign(world=name, seed=seed))
        pd.concat(tables).to_csv(out, index=False)
    table = pd.concat(tables)
    wide = table.pivot_table(index=[*KEYS, "seed"], columns="bin", values="gain", sort=False)
    print("Hata azalması, %; dünyalarda ortalama ± saçılım")
    for key, rows in wide.groupby(KEYS, sort=False):
        cells = [
            f"{rows[b].mean():+.1f}" + (f" ± {rows[b].std():.1f}" if len(rows) > 1 else "")
            for b in BINS
        ]
        print("| " + " | ".join([*key, *cells]) + " |")


if __name__ == "__main__":
    argv = sys.argv[1:]
    main(Path(argv[0]), Path(argv[1]), Path(argv[2]), int(argv[3]) if len(argv) > 3 else 10)
