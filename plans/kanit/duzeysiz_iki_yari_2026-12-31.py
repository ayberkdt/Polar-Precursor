"""Düzeyi görmeyen modeller keşifte ne buluyor; iki yarının farkı orada da var mı?

    PYTHONPATH=src python plans/kanit/duzeysiz_iki_yari_2026-12-31.py <kesif_ klasörü>

Keşif koşusunun satırları, kayıtlı katlar ve cezalar; tek fark modellerin gördüğü: her yoğunluk son
geçişe göre, yükseklik ve F10.7 yok (`experiment/external.py`, `level_free`). Keşiftir.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from polar_precursor.config import load_config
from polar_precursor.design.ladder import ladder
from polar_precursor.experiment.external import MODELS, level_free
from polar_precursor.experiment.pipeline import with_needed_terms
from polar_precursor.metrics.scores import per_storm_losses
from polar_precursor.statistics.bootstrap import cluster_bootstrap
from polar_precursor.validation.moments import fast_cross_validate

REPO = Path(__file__).resolve().parents[2]


def main() -> int:
    run = Path(sys.argv[1])
    config = load_config(REPO / "configs/main.toml")
    design = pd.read_parquet(run / "design.parquet").drop(columns="fold", errors="ignore")
    design = with_needed_terms(design, MODELS)
    order = design.groupby("group")["t0_utc"].min().sort_values().index
    half = len(order) // 2
    for name, rows in (("kayıtlı", design), ("düzeysiz", level_free(design))):
        found = fast_cross_validate(rows, ladder(MODELS), config).predictions
        losses = per_storm_losses(rows, found, by_satellite=True)
        rmse = np.sqrt(losses[list(MODELS)].mean())
        print(f"\n{name}: " + ", ".join(f"{m} {rmse[m]:.4f}" for m in MODELS))
        for base, candidate in (("B3", "M"), ("B3c", "Mc")):
            shown = []
            for title, part in (("hepsi", order), ("ilk yarı", order[:half]),
                                ("son yarı", order[half:])):  # fmt: skip
                one = cluster_bootstrap(losses.loc[part], reference=base, candidate=candidate,
                                        n_resamples=10_000, seed=20261231)  # fmt: skip
                low, high = 100 * one.ci_low, 100 * one.ci_high
                shown.append(
                    f"{title} {100 * one.relative_rmse_reduction:+.1f} [{low:+.1f}, {high:+.1f}]"
                )
            print(f"  {candidate} / {base}, %: " + ", ".join(shown))
    return 0


if __name__ == "__main__":
    sys.exit(main())
