"""Permütasyon testinde ne karıştırılmalı: satır mı, fırtına mı? (28 Ara 2026)

    PYTHONPATH=src .venv/Scripts/python.exe plans/kanit/permutasyon_birimi_kaniti.py 200
        [--first 0] [--out dosya.csv]

Soru: kutup bandının kendi işareti alçak enleme hiç ulaşmıyorken (polar_gain = 0) testler
%5 düzeyinde ne sıklıkla "M daha iyi" diyor? Sentetik fırtınalar gerçek örneklemeyi taklit
eder (`dense_design`: fırtına başına 150 kutup geçişi, geçiş başına 4 hedef, bantlarda kendi
otokorelasyonu). Aynı uydurma üç kez yargılanır:
  satır    ön kayıt s1 madde 8: kutup bloğu tek tek satırlar arasında karışır
  fırtına  kutup dizisi bütün olarak fırtınalar arasında yer değiştirir
  aralık   birincil küme bootstrap: %95 alt sınır > 0
Her tekrar tek satır CSV yazar; özet en sonda (ya da --ozet dosya1 dosya2 ...).
"""

from __future__ import annotations

import sys
import time
from functools import partial

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig, PrimaryTest
from polar_precursor.design.ladder import ladder, polar_columns
from polar_precursor.metrics import per_storm_losses
from polar_precursor.statistics import cluster_bootstrap, relative_rmse_reduction
from polar_precursor.statistics.permutation import PolarSeries, refit_losses
from polar_precursor.synthetic import DenseConfig, dense_design
from polar_precursor.validation import cross_validate

N_PERM = 199
CONFIG = ExperimentConfig(
    name="permutation-unit",
    ladder=("B3", "M"),
    test=PrimaryTest(bootstrap_resamples=2_000, permutation_resamples=N_PERM),
)
WORLD = DenseConfig(n_storms=30, polar_gain=0.0)


def one(seed: int) -> dict[str, float]:
    design = dense_design(WORLD, seed=seed)
    cv = cross_validate(design, ladder(CONFIG.ladder), CONFIG)
    losses = per_storm_losses(design, cv.predictions)
    boot = cluster_bootstrap(losses, reference="B3", candidate="M", n_resamples=2_000, seed=seed)
    observed = boot.relative_rmse_reduction
    series = PolarSeries.of(design)
    rng = np.random.default_rng(seed)
    block = design[polar_columns(design)].to_numpy()
    strata = design[["intensity", "lead_bin"]].astype(str).agg("|".join, axis=1).to_numpy()
    groups = [np.where(strata == key)[0] for key in np.unique(strata)]

    def shuffled_rows() -> np.ndarray:
        order = np.arange(len(design))
        for rows in groups:
            order[rows] = rng.permutation(rows)
        return order

    draws = {
        "row": [partial(lambda o, r: block[o[r]], shuffled_rows()) for _ in range(N_PERM)],
        "storm": [partial(series.rows, series.donors(rng)) for _ in range(N_PERM)],
    }
    out = {"seed": seed, "observed": observed, "ci_low": boot.ci_low}
    reference = losses["B3"].to_numpy()
    weights = np.ones(len(reference))
    for unit, draw in draws.items():
        table = refit_losses(design, series, draw, cv, CONFIG, "M")[:, 0, :]
        null = np.array([relative_rmse_reduction(reference, row, weights) for row in table])
        out[f"p_{unit}"] = (1 + np.sum(null >= observed)) / (N_PERM + 1)
        out[f"null_mean_{unit}"] = null.mean()
        out[f"null_sd_{unit}"] = null.std(ddof=1)
    return out


def summary(table: pd.DataFrame) -> str:
    n = len(table)

    def rate(hit: pd.Series) -> str:
        share = float(hit.mean())
        return f"%{100 * share:.1f} (± {100 * np.sqrt(share * (1 - share) / n):.1f})"

    lines = [
        f"{n} tekrar, {WORLD.n_storms} fırtına × {WORLD.passes} geçiş × {len(WORLD.lead_steps)} "
        f"hedef, {N_PERM} permütasyon; kutup bandının işareti alçak enleme ulaşmıyor.",
        f"Dünya: {WORLD}",
        f"Gözlenen kazanç: ortalama {100 * table['observed'].mean():+.2f} %, tekrarlar arası SD "
        f"{100 * table['observed'].std(ddof=1):.2f} %",
        f"Sıfır dağılımının SD'si (ortanca): satır {100 * table['null_sd_row'].median():.3f} %, "
        f"fırtına {100 * table['null_sd_storm'].median():.3f} %",
        "",
        "%5 düzeyinde yanlış pozitif (± 1 standart hata):",
        f"  satır düzeyinde permütasyon    {rate(table['p_row'] <= 0.05)}",
        f"  fırtına düzeyinde permütasyon  {rate(table['p_storm'] <= 0.05)}",
        f"  küme bootstrap, alt sınır > 0  {rate(table['ci_low'] > 0)}",
    ]
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--ozet":
        print(summary(pd.concat([pd.read_csv(path) for path in argv[1:]], ignore_index=True)))
        return 0
    count = int(argv[0]) if argv else 20
    first = int(argv[argv.index("--first") + 1]) if "--first" in argv else 0
    started = time.perf_counter()
    table = pd.DataFrame([one(seed) for seed in range(first, first + count)])
    if "--out" in argv:
        table.to_csv(argv[argv.index("--out") + 1], index=False)
    print(summary(table))
    print(f"\n{time.perf_counter() - started:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
