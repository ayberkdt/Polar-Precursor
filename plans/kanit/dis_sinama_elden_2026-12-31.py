"""Dış sınamanın kazançları bir kez daha, elle: projenin uydurma ve puanlama kodu olmadan.

    PYTHONPATH=src python plans/kanit/dis_sinama_elden_2026-12-31.py results/ana_... results/dis_...

İki koşunun `design.parquet` dosyalarından: eski fırtınalarda cezalı en küçük kareler, ceza
`errors.csv`den, yeni fırtınalarda fırtına başına ortalama karesel hata. Projeden yalnız sütun
listeleri gelir. Altıncı basamağa kadar aynı çıkmazsa 1 ile biter.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from polar_precursor.config import load_config
from polar_precursor.design.ladder import step
from polar_precursor.experiment.pipeline import with_needed_terms

MODELS = ("B3", "M", "B3c", "Mc")
SLOW = ("geo_altitude_km", "drv_f107_prev_day_sfu", "drv_f107a_centred_sfu")
DENSE = re.compile(r"target_value|persistence|mid_same|(low|older|polar|mid)_.*lag\d+")


def level_free(rows: pd.DataFrame) -> pd.DataFrame:
    """Her yoğunluk son geçişe göre; yükseklik ve güneş akısı yok."""
    dense = [c for c in rows if DENSE.fullmatch(c)]
    own = ["persistence", *(f"low_lag{k}" for k in range(1, 5))]  # ilki eksikse en yenisi
    last = rows[own].bfill(axis=1).iloc[:, 0]
    last = last.fillna(rows[[c for c in dense if c != "target_value"]].mean(axis=1))
    return rows.assign(**{c: rows[c] - last for c in dense}, **dict.fromkeys(SLOW, 0.0))


def errors(old: pd.DataFrame, new: pd.DataFrame, columns: list[str], penalty: float) -> float:
    """Eski fırtınalardan öğrenilen doğrunun yeni fırtınalardaki RMSE'si; fırtınalar eşit."""
    known, truth = old[columns].to_numpy(float), old["target_value"].to_numpy(float)
    centre, spread = np.nanmean(known, axis=0), np.nanstd(known, axis=0)
    used = spread > 1e-12

    def scaled(table: pd.DataFrame) -> np.ndarray:
        values = table[columns].to_numpy(float)
        filled = np.where(np.isnan(values), centre, values)  # boşluk: eski fırtınaların ortalaması
        return ((filled - centre)[:, used]) / spread[used]

    z = scaled(old)
    slope = np.linalg.solve(z.T @ z + penalty * np.eye(used.sum()), z.T @ (truth - truth.mean()))
    forecast = truth.mean() + scaled(new) @ slope
    squared = pd.Series((forecast - new["target_value"].to_numpy(float)) ** 2)
    return float(np.sqrt(squared.groupby(new["group"].to_numpy()).mean().mean()))


def main() -> int:
    learned, outside = (Path(p) for p in sys.argv[1:3])
    exclude = load_config(Path(__file__).parents[2] / "configs/main.toml").drivers.exclude
    a, b = (
        with_needed_terms(pd.read_parquet(run / "design.parquet"), MODELS)
        for run in (learned, outside)
    )
    worst = 0.0
    for folder in sorted(p for p in (outside / "dis").iterdir() if p.is_dir()):
        satellite, as_is = folder.name.partition("_as_in_main_run")[:2]
        old, new = a[a["satellite"].astype(str) == satellite], b
        if not as_is:
            old, new = level_free(old), level_free(new)
        penalty = pd.read_csv(folder / "errors.csv").set_index("model")["penalty"]
        gains = pd.read_csv(folder / "gains.csv").set_index("candidate")["relative_rmse_reduction"]
        rmse = {
            m: errors(old, new, list(step(m).columns(old, exclude=exclude)), penalty[m])
            for m in MODELS
        }
        for base, candidate in (("B3", "M"), ("B3c", "Mc")):
            mine = 1.0 - rmse[candidate] / rmse[base]
            theirs = gains[candidate]
            worst = max(worst, abs(mine - theirs))
            print(f"{folder.name}: {candidate} / {base}  elle {mine:.6f}  koşu {theirs:.6f}")
    print(f"en büyük fark {worst:.1e}")
    return 0 if worst < 1e-6 else 1


if __name__ == "__main__":
    sys.exit(main())
