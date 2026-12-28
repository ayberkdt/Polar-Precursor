"""Pilotun +%5,99'u bugünkü kodla neden +%8,42 oluyor?

    PYTHONPATH=src python plans/kanit/pilot_farki_2026-12-28.py <ekim koşusu> <yeni koşu>

İki klasör de `scripts/pilot_kos.py 2001 2005` çıktısıdır: ilki 6 Ekim'de 26702e1 ile, ikincisi
28 Aralık'ta aynı ham dosyalar ve bu dalın koduyla koşuldu. Kümeler, katlar, modeller ve tohum
aynıdır; yalnız tasarım matrisi değişir. Ayrıca iki matrisin örnekleri tek tek eşlenir.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from polar_precursor.config import load_config
from polar_precursor.design.ladder import step
from polar_precursor.metrics.scores import per_storm_losses
from polar_precursor.statistics.bootstrap import cluster_bootstrap
from polar_precursor.validation.moments import fast_cross_validate

CONFIG = Path(__file__).resolve().parents[2] / "configs/pilot.toml"
SAMPLE = ["group", "t0", "lead"]


def keyed(folder: str) -> pd.DataFrame:
    """The design with a sample key: cluster, forecast time and lead time to the minute."""
    table = pd.read_parquet(Path(folder) / "design.parquet")
    return table.assign(
        t0=table["t0_utc"].dt.floor("min"), lead=table["lead_time_min"].round(0).astype(int)
    )


def gain(design: pd.DataFrame, label: str) -> None:
    config = load_config(CONFIG)
    design = design.drop(columns=["t0", "lead"]).reset_index(drop=True)
    result = fast_cross_validate(design, [step("B3"), step("M")], config)
    losses = per_storm_losses(design, result.predictions)
    test = config.test
    interval = cluster_bootstrap(
        losses,
        reference="B3",
        candidate="M",
        n_resamples=test.bootstrap_resamples,
        seed=test.bootstrap_seed,
    )
    rmse = {name: 100.0 * float(np.sqrt(losses[name].mean())) for name in ("B3", "M")}
    print(
        f"{label:46s} n = {len(design):5d}  B3 {rmse['B3']:5.2f}  M {rmse['M']:5.2f}  M / B3 "
        f"{100 * interval.relative_rmse_reduction:+.2f} "
        f"[{100 * interval.ci_low:+.2f}, {100 * interval.ci_high:+.2f}]"
    )


def main(argv: list[str]) -> None:
    october, today = keyed(argv[0]), keyed(argv[1])
    once = october.drop_duplicates(SAMPLE)
    shared = today.merge(once[SAMPLE], on=SAMPLE)
    print("RMSE 100 x ln yoğunluk; azalma yüzde, 30 küme\n")
    gain(october, "ekimdeki tasarım, olduğu gibi")
    gain(once, "ekimdeki tasarım, her örnek bir kez")
    gain(shared, "bugünkü tasarım, yalnız ekimin örnekleri")
    gain(today, "bugünkü tasarım")

    print(f"\naynı küme, an ve süreyle yinelenen satır: {len(october) - len(once)}")
    old, new = set(once[SAMPLE].itertuples(index=False)), set(today[SAMPLE].itertuples(index=False))
    print(f"yalnız ekimde: {len(old - new)}, yalnız bugün: {len(new - old)}")
    # A pass cut off at the end of a window has an earlier middle than the whole pass, by at most
    # half of its 15 minutes; the storm that follows measured the whole one.
    cut = sum(any((g, t, lead + k) in new for k in range(9)) for g, t, lead in old - new)
    print(f"yalnız ekimde olup aynı hedef geçişin kesilmiş hali: {cut}")

    pair = once.merge(today, on=SAMPLE, suffixes=("_old", "_new"))
    moved = (pair["target_value_old"] - pair["target_value_new"]).groupby(pair["group"])
    table = pd.DataFrame({"median": moved.median(), "largest": moved.agg(lambda d: d.abs().max())})
    table = table[table["largest"] > 0.005].round(3)
    print("\nhedefi 0,005'ten çok değişen kümeler (ekim - bugün, ln yoğunluk):")
    print(table.to_string())


if __name__ == "__main__":
    main(sys.argv[1:])
