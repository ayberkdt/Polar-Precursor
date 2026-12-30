"""Güneş rüzgarındaki boşluklar nasıl doldurulsun? Seçim yalnız kutupsuz modellerin hatasıyla.

    PYTHONPATH=src python plans/kanit/bosluk_kurali_2026-12-30.py <kök> <keşif koşusu>

Model, boş bir sürücüyü eğitim ortalamasıyla doldurur; o zaman fırtınanın ortası sıradan bir güne
döner. İki ayar denenir: "son değer" kaç dakikanın ortalaması, ve bir hafıza sütunu dolu sayılmak
için ağırlığının ne kadarını taşımalı. Kutup sütunları hiçbir modelde yok, kazanç yazdırılmaz.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from polar_precursor.config import load_config
from polar_precursor.design.ladder import step
from polar_precursor.experiment.inputs import Paths, omni_year
from polar_precursor.experiment.pipeline import with_needed_terms
from polar_precursor.metrics.scores import per_storm_losses
from polar_precursor.validation.moments import fast_cross_validate
from space_environment.analysis.features import DriverFeatureBuilder, DriverFeatureConfig
from space_environment.physics.shock import detect_shocks

MODELS = ("B3", "B3c")


def main(root: Path, run: Path) -> None:
    config = load_config(Path(__file__).resolve().parents[2] / "configs/main.toml")
    span = replace(config.storms, satellites=("CHAMP",), period_end="2005-12-31")
    config, paths = replace(config, storms=span), Paths(root)
    design = pd.read_parquet(run / "design.parquet")
    design = design.drop(columns=[c for c in design.columns if c.startswith("nl_")])
    omni = pd.concat([omni_year(paths, year) for year in range(2001, 2006)])
    shocks = detect_shocks(omni)
    minute = pd.DatetimeIndex(design["t0_utc"]).floor("min")
    print("| son değer | hafıza: en az ağırlık | boş hücreli satır | B3 | B3c |")
    print("| --- | --- | --- | --- | --- |")
    for minutes in (1, 30):
        for least in (0.5, 0.25, 0.05, 0.0):
            rule = DriverFeatureConfig(latest_min=minutes, memory_min_weight_fraction=least)
            builder = DriverFeatureBuilder(omni, config=rule, shocks=shocks)
            table = builder.table(minute.unique()).reindex(minute).add_prefix("drv_")
            changed = [c for c in table.columns if c in design.columns]
            rows = design.assign(**{c: table[c].to_numpy() for c in changed})
            used = [c for c in changed if "_lag_" not in c and "sym_h" not in c]
            empty = int(rows[used].isna().any(axis=1).sum())
            rows = with_needed_terms(rows, MODELS)
            found = fast_cross_validate(rows, [step(m) for m in MODELS], config)
            loss = per_storm_losses(rows, found.predictions, by_satellite=True)
            error = 100.0 * np.sqrt(loss[list(MODELS)].mean())
            print(
                f"| {minutes} dakika | {least:g} | {empty} | {error['B3']:.2f} | "
                f"{error['B3c']:.2f} |",
                flush=True,
            )


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
