"""Uydurma dünyalar keşfin fırtınalarına ne kadar benziyor? Öngörü hatası ve kazanç, iki yönde.

    python plans/kanit/dunyalar_ve_gercek_2026-12-29.py <keşif klasörü> <dünya klasörü> [...]

Hata: B3c'nin RMSE'si, ln biriminin yüzdesi; fırtınalar eşit ağırlıklı. Kontrolün payı: B3'ün
hatasından B3c'ye geçince giden, %. Kazanç: Mc, B3c'ye karşı, %. Dünya sütunları,
`scripts/kor_dunyalar.py` klasörlerindeki dünyaların ortalaması ± saçılımı.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

BINS = ("60-105", "105-150", "150-195", "195-240", "240-270")
STORED = ("60-105", "150-195")  # fırtına başına hatanın saklandığı iki süre
WAYS = {"pole to equator": "kutup → ekvator", "equator to pole": "ekvator → kutup"}


def numbers(storms: pd.DataFrame, gains: pd.DataFrame) -> pd.Series:
    """Bir koşunun ya da bir dünyanın satırları."""
    rmse = np.sqrt(storms.groupby(["direction", "lead_time"])[["B3", "B3c"]].mean())
    error, control = 100 * rmse["B3c"], 100 * (1 - rmse["B3c"] / rmse["B3"])
    gain = (
        100
        * gains[gains["baseline"] == "B3c"].set_index(["direction", "lead_bin"])[
            "relative_rmse_reduction"
        ]
    )
    rows = {("B3c'nin hatası", WAYS[way], b): error[way, b] for way in WAYS for b in STORED}
    rows |= {("kontrolün payı", WAYS[way], b): control[way, b] for way in WAYS for b in STORED}
    rows |= {("kazanç", WAYS[way], b): gain[way, b] for way in WAYS for b in BINS}
    return pd.Series(rows)


def main(run: Path, folders: list[Path]) -> int:
    parts = run / "genis"
    columns = {
        "keşif": numbers(
            pd.read_csv(parts / "direction_storms.csv"), pd.read_csv(parts / "direction_lead.csv")
        ).map("{:.1f}".format)
    }
    storms = pd.concat([pd.read_csv(folder / "direction_storms.csv") for folder in folders])
    gains = pd.concat([pd.read_csv(folder / "direction_lead.csv") for folder in folders])
    for world, these in storms.groupby("world", sort=False):
        table = pd.DataFrame(
            {
                seed: numbers(part, gains[(gains["world"] == world) & (gains["seed"] == seed)])
                for seed, part in these.groupby("seed")
            }
        )
        columns[f"{world} ({table.shape[1]})"] = (
            table.mean(axis=1).map("{:.1f}".format) + " ± " + table.std(axis=1).map("{:.1f}".format)
        )
    result = pd.DataFrame(columns)
    print("| ne | yön | dk | " + " | ".join(result.columns) + " |")
    print("|" + " --- |" * (3 + result.shape[1]))
    for name, row in result.iterrows():
        print("| " + " | ".join([*map(str, name), *row]) + " |")  # type: ignore[misc]
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), [Path(name) for name in sys.argv[2:]]))
