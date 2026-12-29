"""Keşifteki yanıtları fırtına başına kayıplardan yeniden hesaplar (plans/19; 4. soru hariç).

    python plans/kanit/kesif_yeniden_hesap_2026-12-29.py

Projenin kodunu kullanmaz: üç CSV, numpy ve pandas yeter. Kayıp, o fırtınadaki ortalama karesel
hatadır (ln yoğunluk). Kazanç = 1 - kök(ortalama kayıp, aday / ortalama kayıp, başvuru).
"""

from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
whole = pd.read_csv(HERE / "kesif_firtina_basina_2026-12-29.csv", index_col="group")
by_time = pd.read_csv(HERE / "kesif_firtina_sure_2026-12-29.csv")
energy = pd.read_csv(HERE / "kesif_firtina_enerji_2026-12-29.csv", index_col="group").loc[
    whole.index
]
n = len(whole)
same = np.arange(n)
draws = np.random.default_rng(1).integers(0, n, (10_000, n))


def gain(table: pd.DataFrame, reference: str, candidate: str, storms: np.ndarray) -> np.ndarray:
    first, second = table[reference].to_numpy()[storms], table[candidate].to_numpy()[storms]
    return 100.0 * (1.0 - np.sqrt(second.mean(axis=-1) / first.mean(axis=-1)))


def growth(storms: np.ndarray) -> np.ndarray:
    """Kazancın 150-195 dk eksi 60-105 dk değeri, kutuptan ekvatora eksi ekvatordan kutba."""
    moved = []
    for way in ("pole to equator", "equator to pole"):
        late, early = (
            by_time[(by_time["direction"] == way) & (by_time["lead_time"] == span)]
            .set_index("group")
            .loc[whole.index]
            for span in ("150-195", "60-105")
        )
        moved.append(gain(late, "B3c", "Mc", storms) - gain(early, "B3c", "Mc", storms))
    return moved[0] - moved[1]


def show(name: str, value: np.ndarray, resampled: np.ndarray) -> None:
    low, high = np.quantile(resampled, [0.025, 0.975])
    print(f"{name:24s} {float(value):+.1f} [{low:+.1f}, {high:+.1f}]   {n} küme")


show("1 Değer, M / B3, %", gain(whole, "B3", "M", same), gain(whole, "B3", "M", draws))
show("2 Özgülük, Mc / B3c, %", gain(whole, "B3c", "Mc", same), gain(whole, "B3c", "Mc", draws))
show("3 Öncülük, puan", growth(same), growth(draws))


def share_left(storms: np.ndarray) -> np.ndarray:
    """Enerji ölçüleri de tabandayken 2. sorunun kazancından kalan pay."""
    return 100.0 * gain(energy, "B3g", "Mg", storms) / gain(energy, "B3c", "Mc", storms)


show("5 Kalan pay, %", share_left(same), share_left(draws))
