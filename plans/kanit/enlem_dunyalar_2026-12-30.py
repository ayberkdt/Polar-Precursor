"""Hangi enlem, ne kadar önceden: keşifteki örüntü, yanıtı bilinen dünyalarda da çıkıyor mu?

    PYTHONPATH=src:scripts python plans/kanit/enlem_dunyalar_2026-12-30.py \\
        <kök> <results/kesif_…> <çıktı.csv> [tekrar]

`experiment/latitudes.py` öngörüye tek bir enlemden sekiz geçiş ekliyor ve kazancı öngörü süresine
göre yazıyor. Keşifte alçak enlemi bir saat önceden en iyi orta enlem, üç saat önceden kutup
gösteriyor; tersi yönde kuşaklar neredeyse hiçbir şey katmıyor. Aynı ölçü burada keşfin aynı
fırtınalarında, uydurma yoğunlukla (`kor_dunyalar.py`): bozulmanın kutuptan alçak enleme vardığı
dünya ve hiçbir şeyin taşınmadığı iki dünya. Betimleyici: hiçbir karara girmez.

Uydurma yoğunlukta enlem üç kuşaktan ibaret, araları yumuşak geçişli: 30-40 çoğunlukla alçak
enlemin, 55-63 yarı yarıya orta enlem ile kutbun durumunu gösterir (`twin.density_field`).
"""

from __future__ import annotations

import sys
import tempfile
from dataclasses import replace
from pathlib import Path

import kor_dunyalar
import pandas as pd

from polar_precursor.config import load_config
from polar_precursor.experiment.inputs import Paths
from polar_precursor.experiment.latitudes import CANDIDATES, scan
from polar_precursor.experiment.same_storms import SameStorms

ROOT = Path(__file__).resolve().parents[2]
WORLDS = ("kutup_onde", "l1_hizli", "l1_olculen")
FIRST_SEED = 70_000


def main(root: Path, run: Path, out: Path, count: int) -> None:
    config = load_config(ROOT / "configs/main.toml")
    config = replace(
        config, storms=replace(config.storms, satellites=("CHAMP",), period_end="2005-12-31")
    )
    paths = Paths(root)
    catalog = pd.read_csv(run / "storms.csv", index_col=0)
    used = pd.read_parquet(run / "design.parquet", columns=["info_storm_row"])["info_storm_row"]
    begin = pd.to_datetime(catalog["disturbance_utc"], utc=True)
    with tempfile.TemporaryDirectory() as folder:
        only = list(begin.loc[used.astype(int).unique()])
        same = SameStorms(paths, config, Path(folder), every=2, only=only)
    felt, unsure = kor_dunyalar.what_the_ground_felt(paths, config)
    gains, shifts = [], []
    for seed in range(FIRST_SEED, FIRST_SEED + count):
        for world in WORLDS:
            truth = replace(kor_dunyalar.WORLDS[world], seed=seed, driver_error_sd=unsure)
            means = same.pass_means(same.density(truth, felt))
            passes = same.passes.assign(target_mean=means)
            found = scan(*same.designs(means), passes, config, n_resamples=200)
            gains.append(found["latitudes"].assign(world=world, seed=seed))
            shifts.append(found["latitudes_shift"].assign(world=world, seed=seed))
        pd.concat(gains).to_csv(out, index=False)
    table, moved = pd.concat(gains), pd.concat(shifts)
    order = [name for names in CANDIDATES.values() for name in names]
    print(f"Hata azalması, %; {count} dünyanın ortalaması ± saçılımı\n")
    lead = [f"{name} dk" for name in table["lead_bin"].unique()]
    print("| dünya | yön | eklenen enlem | " + " | ".join(lead) + " |")
    print("|" + " --- |" * (3 + len(lead)))
    keys = ["world", "direction", "source_deg"]
    for (world, way, source), rows in sorted(
        table.groupby(keys, sort=False),
        key=lambda kv: (WORLDS.index(kv[0][0]), kv[0][1] != "pole to equator",
                        order.index(kv[0][2])),
    ):  # fmt: skip
        value = 100 * rows.pivot(index="seed", columns="lead_bin")["relative_rmse_reduction"]
        cells = [
            f"{value[name].mean():+.1f} ± {value[name].std():.1f}"
            for name in table["lead_bin"].unique()
        ]
        print(f"| {world} | {way} | {source} | " + " | ".join(cells) + " |")
    print("\nEn uzaktaki kuşağın orta enlemden fazlası, 150-195 eksi 60-105 dakika, puan:")
    grown = moved[moved["lead_bin"].str.contains("minus")]
    for (world, way), rows in grown.groupby(["world", "direction"], sort=False):
        value = 100 * rows["difference"]
        print(f"- {world}, {way}: {value.mean():+.1f} ± {value.std():.1f}")


if __name__ == "__main__":
    argv = sys.argv[1:]
    main(Path(argv[0]), Path(argv[1]), Path(argv[2]), int(argv[3]) if len(argv) > 3 else 6)
