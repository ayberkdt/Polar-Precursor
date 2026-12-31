"""Dış sınamanın aynısı pilotun gördüğü fırtınalarda: bir dönemin modeli ötekinde tutuyor mu?

    PYTHONPATH=src:scripts python plans/kanit/dis_sinama_pilotta_2026-12-31.py <kesif_ klasörü>
        [--cizelge çıktı.csv]

Keşif: CHAMP 2001-2005, pilotun 24 kümesi, hepsi daha önce görüldü. Kümeler zamana göre sıralanır;
ilk k küme öğretir, kalanı sınar, sonra tersi: son k küme öğretir, öncekileri sınar. Bütün k'ler
yazılır, seçme yok. Kurallar `experiment/external.py`deki gibi. Her bölmede iki tür model var:
düzeyden bağımsız olanlar (yanıtı bunlar verir) ve ana koşununkiler olduğu gibi. Tabanı tutmayan
okunmaz.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import ana_analiz
import numpy as np
import pandas as pd

from polar_precursor.config import load_config
from polar_precursor.experiment.external import (
    FAILED,
    baseline_holds,
    carried_over,
    found_in,
    level_free,
    storms_of,
    verdicts,
)

NAMES = ("değer", "özgülük", "öncülük", "enlem")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kosu", type=Path)
    parser.add_argument("--kume", type=int, nargs="+", default=[10, 12, 14, 16, 18])
    parser.add_argument("--cizelge", type=Path)
    args = parser.parse_args()
    if not args.kosu.name.startswith("kesif_"):
        print("yalnız keşif koşusu: başka bir koşunun fırtınalarına böyle bakılmaz")
        return 2
    config = load_config(ana_analiz.CONFIG)
    design = pd.read_parquet(args.kosu / "design.parquet").drop(columns="fold", errors="ignore")
    passes = pd.read_parquet(args.kosu / "passes.parquet")
    storms = ana_analiz.read_storms(args.kosu / "storms.csv")
    begin = design.groupby("group")["t0_utc"].min().sort_values()
    order = begin.index.to_numpy()

    def of(groups: np.ndarray):
        return storms_of(design[design["group"].isin(groups)], passes, storms, config)

    rows = []
    for size in args.kume:
        for way, learn, new in (
            ("ileri", order[:size], order[size:]),
            ("geri", order[-size:], order[:-size]),
        ):
            old, fresh = of(learn), of(new)
            for reading, view in (("düzeysiz", level_free), ("olduğu gibi", None)):
                tables = carried_over(old, fresh, config, view=view, n_resamples=5_000)
                found, holds = found_in(tables), baseline_holds(tables)
                gains = tables["gains"].set_index("candidate")["relative_rmse_reduction"]
                row = {"yön": way, "öğreten": len(learn), "sınanan": len(new), "okuma": reading,
                       "taban_tutuyor": holds, "B3_B1": 100 * gains["B3"]}  # fmt: skip
                for name, one, said in zip(NAMES, found, verdicts(found, config), strict=True):
                    row |= {name: 100 * one.value, f"{name}_alt": 100 * one.low}
                    row[f"{name}_ust"] = 100 * one.high
                    row[f"{name}_yanit"] = said if holds else FAILED
                rows.append(row)
                shown = "  ".join(
                    f"{n} {row[n]:+.1f} [{row[n + '_alt']:+.1f}, {row[n + '_ust']:+.1f}]"
                    for n in NAMES
                )
                print(f"{way:5s} {len(learn):2d} -> {len(new):2d}  {reading:11s} B3/B1 "
                      f"{row['B3_B1']:+6.1f}  {shown}{'' if holds else '  TABAN TUTMADI'}",
                      flush=True)  # fmt: skip
    if args.cizelge:
        pd.DataFrame(rows).round(3).to_csv(args.cizelge, index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
