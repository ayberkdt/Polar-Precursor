"""%95 bootstrap aralığı gerçek kazancı ne sıklıkla içeriyor? (28 Ara 2026)

    PYTHONPATH=src .venv/Scripts/python.exe plans/kanit/aralik_kapsama_kaniti.py 1000

Kazancı bilinen bir fırtına evreninden G fırtına çekilir; aralık kurulur; gerçek değerin içinde
olup olmadığına bakılır. Evren: MSE_B3 ~ lognormal (birkaç büyük fırtına toplamı belirler),
fırtına başına RMSE kazancı ~ normal. Yayılımlar, G = 30'da ortanca aralık genişliği pilotunkine
(+3,27 … +9,85, yani 6,6 puan) denk gelecek biçimde seçildi; bu bir uydurmadır, ölçüm değil.
Yüzdelik aralık `cluster_bootstrap`, BCa aralığı Uncertis (`bootstrap_confidence_interval`).
"""

from __future__ import annotations

import math
import sys
import time

import numpy as np
import pandas as pd
from uncertis.stats.inference.testing.resampling import bootstrap_confidence_interval

from polar_precursor.statistics import cluster_bootstrap

LOG_SD = 0.8  # doğal logaritmada, MSE_B3'ün fırtınadan fırtınaya yayılımı
GAIN, GAIN_SD, WITH_STRENGTH = 0.055, 0.08, 0.2
RESAMPLES = 1_000


def storms(n: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    z = rng.normal(size=n)
    own = rng.normal(size=n)
    share = GAIN + GAIN_SD * (WITH_STRENGTH * z + math.sqrt(1.0 - WITH_STRENGTH**2) * own)
    reference = 0.01 * np.exp(LOG_SD * z)
    return reference, reference * (1.0 - share) ** 2


def reduction(pairs) -> float:
    return 1.0 - math.sqrt(math.fsum(c for _, c in pairs) / math.fsum(r for r, _ in pairs))


def main(argv: list[str]) -> int:
    repeats = int(argv[0]) if argv else 200
    started = time.perf_counter()
    big = storms(4_000_000, np.random.default_rng(0))
    truth = 1.0 - math.sqrt(big[1].mean() / big[0].mean())
    print(f"gerçek kazanç {100 * truth:.2f} %, {repeats} tekrar, {RESAMPLES} yeniden örnekleme")
    for size in (30, 63, 103):
        rng = np.random.default_rng(size)
        inside = {"yüzdelik": 0, "BCa": 0}
        below = {"yüzdelik": 0, "BCa": 0}
        widths = []
        for seed in range(repeats):
            reference, candidate = storms(size, rng)
            table = pd.DataFrame({"n_samples": 1, "B3": reference, "M": candidate})
            boot = cluster_bootstrap(
                table, reference="B3", candidate="M", n_resamples=RESAMPLES, seed=seed
            )
            bca = bootstrap_confidence_interval(
                reduction,
                list(zip(reference.tolist(), candidate.tolist(), strict=True)),
                method="bca",
                replicates=RESAMPLES,
                seed=seed,
            ).interval
            widths.append(boot.ci_high - boot.ci_low)
            for name, low, high in (
                ("yüzdelik", boot.ci_low, boot.ci_high),
                ("BCa", bca.lower, bca.upper),
            ):
                inside[name] += low <= truth <= high
                below[name] += truth < low  # aralık gerçeğin üstünde: kazanç abartılı
        parts = [f"G = {size:3d}, ortanca genişlik {100 * np.median(widths):.1f} puan"]
        for name in inside:
            p = inside[name] / repeats
            error = math.sqrt(p * (1.0 - p) / repeats)
            parts.append(
                f"{name}: %{100 * p:.1f} ± {100 * error:.1f} (gerçek, altın altında: "
                f"%{100 * below[name] / repeats:.1f})"
            )
        print("; ".join(parts), flush=True)
    print(f"{time.perf_counter() - started:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
