"""Kontrole kaç eğrilebilen sürücü terimi konmalı: 16 mı, 86 mı?

    PYTHONPATH=src python plans/kanit/terim_sayisi_2026-12-28.py <geçici klasör>

`design/expansion.py` dört sürücüden 16 terim üretir. İlk sürümü bütün sürücülerden 86 terim
üretiyordu: her Em özniteliğinin 2, 4 ve 8 mV/m'de doyan üç kopyası, indekslerin karekökü ve
hepsinin yerel zaman ile öngörü süresiyle çarpımı. Kutuptan hiçbir şey taşınmayan dünyalarda iyi
bir kontrolün hatası küçük, kutup bloğunun ona kattığı kazanç sıfıra yakın olmalı.
"""

from __future__ import annotations

import shutil
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from polar_precursor.config import load_config
from polar_precursor.design.expansion import add_driver_terms
from polar_precursor.design.ladder import step
from polar_precursor.experiment.inputs import Paths, prepare
from polar_precursor.experiment.pool import select_pool
from polar_precursor.statistics.bootstrap import cluster_bootstrap
from polar_precursor.twin import TwinConfig, write_twin
from polar_precursor.validation.moments import moment_cross_validate

CONFIG = Path(__file__).resolve().parents[2] / "configs/main.toml"
PILOT = TwinConfig(polar_gain=0.0, own_sd=0.10, drift_sd=0.22, storm_scale=0.8)
WEAK = replace(PILOT, own_sd=0.13, storm_scale=0.6, response_scale=0.6)
WORLDS = {
    "pilota ayarlı, tohum 1": PILOT,
    "pilota ayarlı, tohum 2": replace(PILOT, seed=2),
    "zayıf fırtınalar, tohum 1": WEAK,
    "zayıf fırtınalar, tohum 2": replace(WEAK, seed=2),
}


def many_terms(design: pd.DataFrame) -> pd.DataFrame:
    """İlk sürümün 86 terimi."""
    geometry = {
        "lst_sin": design["geo_target_lst_sin"].to_numpy(),
        "lst_cos": design["geo_target_lst_cos"].to_numpy(),
        "lead": design["geo_lead_time_h"].to_numpy(),
    }
    out: dict[str, np.ndarray] = {}
    for column in design.columns:
        name = str(column).removeprefix("drv_")
        if not str(column).startswith("drv_") or name.startswith("oracle_"):
            continue
        field = name.startswith("em_") and name not in ("em_valid_6h", "em_saturated_mv_m")
        if not field and not name.startswith(("ap30_", "dst_latest_hour_nt", "newell")):
            continue
        x = design[column].to_numpy(dtype=np.float64)
        if field:
            for level in (2.0, 4.0, 8.0):
                out[f"nl_{name}__tanh{level:g}"] = level * np.tanh(x / level)
            x = 8.0 * np.tanh(x / 8.0)
        else:
            out[f"nl_{name}__root"] = np.sign(x) * np.sqrt(np.abs(x))
        for label, values in geometry.items():
            out[f"nl_{name}__{label}"] = x * values
    return pd.concat([design, pd.DataFrame(out, index=design.index)], axis=1)


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    main_config = load_config(CONFIG)
    print("Kutup payı 0. RMSE: 100 x ln yoğunluk; kazanç: Mc / B3c, yüzde [%95 küme aralığı]\n")
    print("| dünya | küme | terim | B3 | B3c | Mc / B3c |")
    print("| --- | --- | --- | --- | --- | --- |")
    for name, world in WORLDS.items():
        root = Path(argv[0]) / "terim"
        shutil.rmtree(root, ignore_errors=True)
        period = replace(
            main_config.storms, period_start=f"{world.year}-01-01", period_end=f"{world.year}-12-31"
        )
        config = replace(main_config, storms=period)
        write_twin(root, world)
        data = prepare(Paths(root), config, magnetic="dipole", log=lambda text: None)
        shutil.rmtree(root)
        pool = select_pool(data.design, data.coverage, config).design
        for make in (add_driver_terms, many_terms):
            design = make(pool)
            count = sum(str(c).startswith("nl_") for c in design.columns)
            losses = moment_cross_validate(
                design, [step(m) for m in ("B3", "B3c", "Mc")], config
            ).per_storm(by_satellite=True)
            gain = cluster_bootstrap(
                losses, reference="B3c", candidate="Mc", n_resamples=4_000, seed=20270207
            )
            level = [f"{100 * np.sqrt(losses[m].mean()):.1f}" for m in ("B3", "B3c")]
            print(
                f"| {name} | {len(losses)} | {count} | {level[0]} | {level[1]} | "
                f"{100 * gain.relative_rmse_reduction:+.1f} "
                f"[{100 * gain.ci_low:+.1f}, {100 * gain.ci_high:+.1f}] |",
                flush=True,
            )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
