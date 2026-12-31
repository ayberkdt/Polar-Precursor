"""Enlem örüntüsü (`fig17`) fırtınaların iki yarısında da var mı?

    PYTHONPATH=src:scripts python plans/kanit/enlem_iki_yari_2026-12-31.py <kesif_ klasörü>

Tarama bitmiş keşif koşusunun satırlarıyla bir kez koşulur (`experiment/latitudes.py`, bütün
kümelerle, kayıtlı katlar); sonra fırtına başına kayıplar zamana göre iki yarıda ayrı toplanır.
Yalnız kutuptan ekvatora. "Kayma": > 63°'nin 40-55°'den fazlası, 150-195 dk eksi 60-105 dk, puan.
"""

from __future__ import annotations

import sys
from pathlib import Path

import ana_analiz
import numpy as np
import pandas as pd

from polar_precursor.config import load_config
from polar_precursor.design.ladder import LEAD_BIN
from polar_precursor.experiment.inputs import link_passes
from polar_precursor.experiment.latitudes import CANDIDATES, CAP, MIDDLE, _designs, _losses

WAY, EARLY, LATE, DRAWS = "pole to equator", "60-105", "150-195", 10_000


def main() -> int:
    run = Path(sys.argv[1])
    config = load_config(ana_analiz.CONFIG)
    design = pd.read_parquet(run / "design.parquet").drop(columns="fold", errors="ignore")
    passes = link_passes(pd.read_parquet(run / "passes.parquet"), design)
    names = CANDIDATES[WAY]
    bins = sorted(design[LEAD_BIN].astype(str).unique(), key=lambda b: float(b.split("-")[0]))
    losses = _losses(_designs(design, passes, names, back=False), None, bins, config)
    order = design.groupby("group")["t0_utc"].min().sort_values().index
    half = len(order) // 2
    rng = np.random.default_rng(20261231)

    def gain(span: str, name: str, pick: np.ndarray, rows: pd.Index) -> np.ndarray:
        table = losses[span].loc[rows]
        base, tried = (table[c].to_numpy()[pick].mean(axis=1) for c in ("base", name))
        return np.asarray(100.0 * (1.0 - np.sqrt(tried / base)))

    for title, rows in (("bütün kümeler", order), (f"ilk {half}", order[:half]),
                        (f"son {len(order) - half}", order[half:])):  # fmt: skip
        whole = np.arange(len(rows))[None, :]
        table = {b: {n: gain(b, n, whole, rows)[0] for n in names} for b in bins}
        print(f"\n{title}; hata azalması, %")
        print(pd.DataFrame(table).round(1).to_string())
        pick = rng.integers(0, len(rows), (DRAWS, len(rows)))
        apart = [
            (gain(LATE, CAP, k, rows) - gain(LATE, MIDDLE, k, rows))
            - (gain(EARLY, CAP, k, rows) - gain(EARLY, MIDDLE, k, rows))
            for k in (whole, pick)
        ]
        low, high = np.quantile(apart[1], [0.025, 0.975])
        print(f"kayma {apart[0][0]:+.1f} [{low:+.1f}, {high:+.1f}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
