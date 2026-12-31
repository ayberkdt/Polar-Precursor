"""Keşifteki kazanç fırtınaların iki yarısında aynı mı? Yalnız bitmiş keşif koşusunun dosyalarından.

    PYTHONPATH=src python plans/kanit/iki_yari_2026-12-31.py <kesif_ klasörü>

Çapraz doğrulamanın fırtına başına kayıpları (`per_storm.csv`, `genis/direction_storms.csv`): hiçbir
model yeniden uydurulmaz. Kümeler zamana göre sıralanır, ilk 12 ile son 12 karşılaştırılır.
Aralıklar fırtınaları yeniden çeker; p, aynı farkın rastgele 12/12 bölünmelerde ne sıklıkta
çıktığıdır. Bölme sonuç görüldükten sonra seçildi: betimleyicidir, hiçbir karara girmez.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

DRAWS = 20_000


def gain(losses: np.ndarray, pick: np.ndarray) -> np.ndarray:
    """RMSE azalması; ``losses`` iki sütun (taban, aday), ``pick`` (çekiliş, fırtına)."""
    base, candidate = (losses[:, k][pick].mean(axis=1) for k in (0, 1))
    return 1.0 - np.sqrt(candidate / base)


def growth(table: np.ndarray, pick: np.ndarray) -> np.ndarray:
    """3. soru: iki yönün, geç eksi erken kazanç farkı; sütunlar ikişer ikişer kayıplar."""
    late_out, early_out, late_back, early_back = (
        gain(table[:, 2 * k : 2 * k + 2], pick) for k in range(4)
    )
    return (late_out - early_out) - (late_back - early_back)


def storms_symh(run: Path) -> pd.Series:
    """Küme başına en düşük SYM-H."""
    return pd.read_csv(run / "storms.csv").groupby("cluster")["min_symh_nt"].min()


def main() -> int:
    run = Path(sys.argv[1])
    losses = pd.read_csv(run / "per_storm.csv", index_col=0)
    height, solar = "geo_altitude_km", "drv_f107_prev_day_sfu"
    design = pd.read_parquet(run / "design.parquet", columns=["group", "t0_utc", height, solar])
    about = design.groupby("group").agg(
        begin=("t0_utc", "min"), km=(height, "median"), flux=(solar, "median")
    )
    order = about.sort_values("begin").index
    ways = pd.read_csv(run / "genis/direction_storms.csv")
    ways = ways[ways["group"].isin(order)].set_index(["direction", "lead_time", "group"])
    columns = [
        ways.loc[(way, span), [*"B3c Mc".split()]].reindex(order).to_numpy()
        for way in ("pole to equator", "equator to pole")
        for span in ("150-195", "60-105")
    ]
    measures = {
        "1 M / B3, %": (gain, losses.loc[order, ["B3", "M"]].to_numpy()),
        "2 Mc / B3c, %": (gain, losses.loc[order, ["B3c", "Mc"]].to_numpy()),
        "3 öncülük, puan": (growth, np.hstack(columns)),
    }
    n, half = len(order), len(order) // 2
    rng = np.random.default_rng(20261231)
    for name, rows in (("ilk yarı", order[:half]), ("son yarı", order[half:])):
        part = about.loc[rows]
        print(f"{name}: {len(rows)} küme, {part['begin'].min():%Y-%m} - "
              f"{part['begin'].max():%Y-%m}, {part['km'].min():.0f}-{part['km'].max():.0f} km, "
              f"F10.7 ortanca {part['flux'].median():.0f}")  # fmt: skip
    for name, (measure, table) in measures.items():
        found, spread = [], []
        for rows in (np.arange(half), np.arange(half, n)):
            draws = measure(table, rows[rng.integers(0, len(rows), (DRAWS, len(rows)))])
            value = float(measure(table, rows[None, :])[0])
            low, high = np.quantile(draws, [0.025, 0.975])
            found.append(f"{100 * value:+.1f} [{100 * low:+.1f}, {100 * high:+.1f}]")
            spread.append((value, draws))
        apart = spread[1][0] - spread[0][0]
        low, high = np.quantile(spread[1][1] - spread[0][1], [0.025, 0.975])
        shuffled = np.argsort(rng.random((DRAWS, n)), axis=1)
        chance = measure(table, shuffled[:, half:]) - measure(table, shuffled[:, :half])
        p = float((np.abs(chance) >= abs(apart)).mean())
        print(f"{name}: ilk {found[0]}, son {found[1]}; fark {100 * apart:+.1f} "
              f"[{100 * low:+.1f}, {100 * high:+.1f}], p = {p:.3f}")  # fmt: skip
    largest = int(np.argmin(storms_symh(run).reindex(order).to_numpy()))
    rest = np.setdiff1d(np.arange(half, n), largest)
    print(f"\nson yarıdan en şiddetli küme çıkınca ({about.loc[order[largest], 'begin']:%Y-%m}):")
    for name, (measure, table) in measures.items():
        draws = measure(table, rest[rng.integers(0, len(rest), (DRAWS, len(rest)))])
        low, high = np.quantile(draws, [0.025, 0.975])
        print(f"{name}: {100 * float(measure(table, rest[None, :])[0]):+.1f} "
              f"[{100 * low:+.1f}, {100 * high:+.1f}]")  # fmt: skip
    ratio = pd.Series(1.0 - np.sqrt(losses["M"] / losses["B3"]))
    for name, column in (("yükseklik", "km"), ("F10.7", "flux")):
        rank = ratio.loc[order].rank().corr(about.loc[order, column].rank())
        print(f"fırtına başına M / B3 kazancı ile {name}: Spearman {rank:+.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
