"""3. sorunun yanıtı tek bir fırtınaya ya da süre bölmesine mi dayanıyor?

    PYTHONPATH=src python plans/kanit/buyume_saglamlik_2026-12-29.py <koşu klasörü>

Ölçü (plans/19): kazancın geç sürelerdeki eksi erken sürelerdeki değeri, kutuptan ekvatora eksi
ekvatordan kutba; süreye ayrı model. İlk satır grubu önerilen bölme, ötekiler başka savunulabilir
bölmeler. Son sütun, her fırtına tek tek çıkarılınca ölçünün gezdiği aralık.
"""

from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pandas as pd

from polar_precursor.config import load_config
from polar_precursor.experiment.mechanism import EARLY, LATE, OneWay, reversed_design
from polar_precursor.experiment.pipeline import with_needed_terms

CONFIG = Path(__file__).resolve().parents[2] / "configs/main.toml"
PAIRS = (("B3", "M"), ("B3m", "Mm"), ("B3n", "Mn"), ("B3c", "Mc"))
BINS = ("60-105", "105-150", "150-195", "195-240", "240-270")
Split = tuple[Sequence[str], Sequence[str]]
SPLITS: dict[str, Split] = {
    "150-195 eksi 60-105 (önerilen)": (LATE, EARLY),
    "105-195 eksi 60-105": (BINS[1:3], BINS[:1]),
    "150-240 eksi 60-105": (BINS[2:4], BINS[:1]),
    "195-270 eksi 60-105": (BINS[3:], BINS[:1]),
    "150-270 eksi 60-150": (BINS[2:], BINS[:2]),
}


def growth(ways: Sequence[OneWay], split: Split, pair: tuple[str, str], seed: int) -> list[float]:
    """Puan: değer, aralığın iki ucu; tek fırtına çıkarılınca en küçüğü ve en büyüğü."""
    tables = [way.losses(bins) for way in ways for bins in split]  # geç, erken; geç, erken
    common = tables[0].index
    for table in tables[1:]:
        common = common.intersection(table.index)
    loss = [table.loc[common, list(pair)].to_numpy().T for table in tables]
    n = len(common)

    def measure(rows: np.ndarray) -> np.ndarray:
        late, early, back_late, back_early = (
            1.0 - np.sqrt(b[rows].mean(axis=-1) / a[rows].mean(axis=-1)) for a, b in loss
        )
        return 100.0 * ((late - early) - (back_late - back_early))

    draws = measure(np.random.default_rng(seed).integers(0, n, (10_000, n)))
    without = [float(measure(np.delete(np.arange(n), k))) for k in range(n)]
    ends = np.quantile(draws, [0.025, 0.975])
    return [float(measure(np.arange(n))), *map(float, ends), min(without), max(without)]


def main(argv: list[str]) -> int:
    run, config = Path(argv[0]), load_config(CONFIG)
    design = pd.read_parquet(run / "design.parquet")
    storms = pd.read_csv(run / "storms.csv", index_col=0)
    for column in storms.columns:
        if column.endswith("_utc"):
            storms[column] = pd.to_datetime(storms[column], utc=True, format="ISO8601")
    turned = reversed_design(design, pd.read_parquet(run / "passes.parquet"), storms, config)
    models = tuple(m for pair in PAIRS for m in pair)
    ways = [
        OneWay(with_needed_terms(rows, models).reset_index(drop=True), config, models)
        for rows in (design, turned)
    ]
    print("Puan [%95 küme aralığı]; tek fırtına çıkarılınca\n")
    for label, split in SPLITS.items():
        for reference, candidate in PAIRS:
            found = growth(ways, split, (reference, candidate), config.test.bootstrap_seed)
            print(
                f"{label:31s} {candidate:>2s}/{reference:4s} {found[0]:+.1f} "
                f"[{found[1]:+.1f}, {found[2]:+.1f}]   {found[3]:+.1f} … {found[4]:+.1f}"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
