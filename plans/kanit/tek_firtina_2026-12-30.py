"""Keşfin yanıtları tek bir fırtınaya mı dayanıyor? Her küme sırayla çıkar, her şey baştan kurulur.

    PYTHONPATH=src python plans/kanit/tek_firtina_2026-12-30.py <results/kesif_…>

`kesif_yeniden_hesap` aynı şeyi yalnız kayıpların ortalamasında yapabilir; burada çıkan küme
eğitimden de çıkıyor. 4. soru iki uydu ister, burada yok.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from polar_precursor.config import load_config
from polar_precursor.design.ladder import GROUP
from polar_precursor.experiment.mechanism import reversed_design
from polar_precursor.experiment.questions import quick_answers

ROOT = Path(__file__).resolve().parents[2]


def main(run: Path) -> None:
    config = load_config(ROOT / "configs/main.toml")
    design = pd.read_parquet(run / "design.parquet")
    storms = pd.read_csv(run / "storms.csv", index_col=0)
    for column in storms.filter(like="_utc"):
        storms[column] = pd.to_datetime(storms[column], utc=True)
    turned = reversed_design(design, pd.read_parquet(run / "passes.parquet"), storms, config)
    begin = pd.to_datetime(design["t0_utc"], utc=True).groupby(design[GROUP]).min()
    rows = {}
    for left_out in [None, *begin.index]:
        found, _ = quick_answers(
            design[design[GROUP] != left_out].reset_index(drop=True),
            turned[turned[GROUP] != left_out].reset_index(drop=True),
            config,
        )
        name = "hiçbiri" if left_out is None else f"{left_out} ({begin[left_out]:%Y-%m-%d})"
        rows[name] = [
            f"{100 * row.value:+.1f} [{100 * row.ci_low:+.1f}, {100 * row.ci_high:+.1f}]"
            for row in found.itertuples()
            if row.answer != "not run"
        ]
    print("| çıkan küme | 1. soru, % | 2. soru, % | 3. soru, puan | 5. soru, % |")
    print("| --- | --- | --- | --- | --- |")
    for name, cells in rows.items():
        print(f"| {name} | " + " | ".join(cells) + " |")
    value = pd.DataFrame(rows).T.iloc[1:].map(lambda cell: float(cell.split(" ")[0]))
    ends = zip(value.min(), value.max(), strict=True)
    print("\nEn küçük ve en büyük: " + "; ".join(f"{a:+.1f} … {b:+.1f}" for a, b in ends))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
