"""H1b kontrolü "kutba özgü" ile "daha çok ölçüm"ü ayırıyor mu? (28 Ara 2026)

    PYTHONPATH=src .venv/Scripts/python.exe plans/kanit/kontrol_esleme_kaniti.py 40

M kutup bloğundan sekiz değer alır (iki yarımküre × dört geçiş); ön kayıt s1 madde 15'in
kontrolleri B3t ve B3t2 birer orta enlem değeri (B3t2'ninki kutup geçişinden sonra). İki sentetik
dünya var, ikisinde de M, B3'ü aynı ölçüde geçer:
  yalnız kutup   alçak enleme inen işareti yalnız kutup bandı görür: H1b DOĞRU
  her iki bant   orta enlem bandı aynı işareti aynı gürültüyle görür: H1b YANLIŞ
Bir kontrol işe yarıyorsa ilkinde kabul, ikincisinde ret vermeli. Kural: nokta tahmini ≥ %3 ve
%95 alt sınır > 0. Eşlenmiş kontrol: B3m, M'nin kutup geçişlerinin hemen öncesindeki sekiz orta
enlem parçasını alır; sınanan fark Mm (B3m + kutup) ile B3m arasındadır. Tam kontrol (öneri s2):
B3c = B3m + eğrilebilen sürücü terimleri (buradaki sentetik sürücülerden ikisine uygulanır); 30
Aralık'tan beri iki kuşağın altı saatteki bütün geçişleri de (çıktısı: `…_2026-12-30.txt`).
"""

from __future__ import annotations

import sys
import time

import numpy as np
import pandas as pd

from polar_precursor.config import CrossValidation, ExperimentConfig, RidgeSettings
from polar_precursor.design.ladder import ladder
from polar_precursor.experiment.pipeline import with_needed_terms
from polar_precursor.metrics import per_storm_losses
from polar_precursor.statistics import cluster_bootstrap
from polar_precursor.synthetic import DenseConfig, dense_design
from polar_precursor.validation.moments import fast_cross_validate

CONFIG = ExperimentConfig(
    name="control",
    ladder=("B3", "B3t", "B3t2", "B3m", "B3c", "M", "Mm", "Mc"),
    cv=CrossValidation(outer_folds=5, inner_folds=3),
    ridge=RidgeSettings(alphas=(0.1, 10.0, 1000.0)),
)
WORLDS = {
    "yalnız kutup (H1b doğru)": DenseConfig(n_storms=103, polar_gain=0.4, mid_share=0.0),
    "her iki bant (H1b yanlış)": DenseConfig(n_storms=103, polar_gain=0.4, mid_share=1.0),
}
PAIRS = {
    "H1: M, B3'e karşı": ("B3", "M"),
    "s1: M, B3t'ye karşı (1 değer)": ("B3t", "M"),
    "s1: M, B3t2'ye karşı (1 değer)": ("B3t2", "M"),
    "Mm, B3m'ye karşı (8 değer)": ("B3m", "Mm"),
    "s2: Mc, B3c'ye karşı (tam)": ("B3c", "Mc"),
}


def main(argv: list[str]) -> int:
    repeats = int(argv[0]) if argv else 10
    started = time.perf_counter()
    print(f"{repeats} tekrar, {CONFIG.cv}, {CONFIG.ridge.alphas}\n")
    for label, world in WORLDS.items():
        rows = []
        for seed in range(repeats):
            design = with_needed_terms(dense_design(world, seed=seed), CONFIG.ladder)
            cv = fast_cross_validate(design, ladder(CONFIG.ladder), CONFIG)
            losses = per_storm_losses(design, cv.predictions)
            row = {}
            for name, (reference, candidate) in PAIRS.items():
                b = cluster_bootstrap(
                    losses, reference=reference, candidate=candidate, n_resamples=2_000, seed=seed
                )
                row[name, "gain"] = b.relative_rmse_reduction
                row[name, "accepted"] = b.relative_rmse_reduction >= 0.03 and b.ci_low > 0.0
            rows.append(row)
        table = pd.DataFrame(rows)
        print(f"{label}: {world.n_storms} fırtına, mid_share {world.mid_share:g}")
        for name in PAIRS:
            gain = table[name, "gain"].to_numpy(dtype=np.float64)
            print(
                f"  {name:34s} kazanç {100 * gain.mean():+5.2f} % "
                f"(SD {100 * gain.std(ddof=1):.2f})   kural sağlandı: "
                f"%{100 * table[name, 'accepted'].mean():.0f}"
            )
        print()
    print(f"{time.perf_counter() - started:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
