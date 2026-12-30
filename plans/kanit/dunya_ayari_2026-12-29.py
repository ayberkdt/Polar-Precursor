"""`kor_dunyalar.py`nin ölçülmüş L1 hatalı dünyaları gerçek geçişlere ne kadar benziyor?

    PYTHONPATH=src:scripts python plans/kanit/dunya_ayari_2026-12-29.py <kök> <keşif klasörü> [kaç]

1. Gerçek yoğunluk, L1, PC ve AE'nin birlikte gösterdiği alana ne kadar güçlü, ne kadar süren bir
   hafızayla ve ne kadar geç yanıt veriyor? Her kuşak ayrı; fırtına ortalaması çıkarılmış artık.
2. Her kuşak yörüngeden yörüngeye ne kadar değişiyor (RMS, %): gerçek ve uydurma.

Yalnız pilotun gördüğü 24 küme, CHAMP 2001-2005.
"""

from __future__ import annotations

import sys
import tempfile
from dataclasses import replace
from pathlib import Path

import kor_dunyalar
import numpy as np
import pandas as pd

from polar_precursor.config import load_config
from polar_precursor.experiment.blind import grid, invent
from polar_precursor.experiment.inputs import Paths, prepare
from polar_precursor.experiment.memory import DriverMemory

ROOT = Path(__file__).resolve().parents[2]
STEP_MIN = 5.0
BANDS = {"polar": ("kutup", 0.15), "mid": ("orta", 0.13), "low": ("alçak", 0.11)}
ORBITS = {1: "1,5 sa", 2: "3 sa", 4: "6 sa", 8: "12 sa"}
WORLDS = ("l1_olculen", "l1_hizli", "kutup_onde")
MINUTE = pd.Timedelta(1, unit="m")


def remembered(field: np.ndarray, memory_min: float) -> np.ndarray:
    weight = 1.0 - np.exp(-STEP_MIN / memory_min)
    return pd.Series(field).ewm(alpha=weight, adjust=False).mean().to_numpy()


def answer(passes: pd.DataFrame, field: np.ndarray, start: pd.Timestamp, unit: float) -> list[str]:
    """En iyi hafıza, gecikme ve güç (uydurma yasanın birimiyle); sonra kalan artık ve yayılım."""
    when = ((pd.DatetimeIndex(passes["mid_utc"]) - start) / MINUTE).to_numpy(np.float64)
    y, storm = passes["target_mean"].to_numpy(), passes["storm_row"].to_numpy()
    clock = np.arange(len(field)) * STEP_MIN

    def left(memory: float, lag: float, scale: float) -> float:
        x = np.interp(when - lag, clock, remembered(field, memory))
        rest = pd.Series(y - np.log1p(unit * scale * x))
        return float(100.0 * (rest - rest.groupby(storm).transform("mean")).std())

    tried = [
        (left(memory, lag, scale), memory, lag, scale)
        for memory in (120, 240, 360, 480, 720)
        for lag in (0, 30, 60, 90, 120, 180)
        for scale in np.arange(1.0, 3.41, 0.2)
    ]
    rest, memory, lag, scale = min(tried)
    plain = pd.Series(y)
    spread = 100.0 * (plain - plain.groupby(storm).transform("mean")).std()
    return [f"{memory / 60:.0f} sa", f"{lag} dk", f"{scale:.1f}", f"{rest:.1f}", f"{spread:.1f}"]


def changes(passes: pd.DataFrame) -> dict[tuple[str, str], float]:
    """Aynı yerin, aynı yönde, kaç yörünge sonraki geçişinden farkı; bir de yörüngenin öbür yanı."""
    out = {}
    for band, (name, _) in BANDS.items():
        these = passes[passes["band"] == band]
        side = these["hemisphere"] + (these["direction"] if band != "polar" else "")
        groups = these.set_index("orbit").groupby([side.to_numpy(), "storm_row"])["target_mean"]
        tracks = [track[~track.index.duplicated()] for _, track in groups]
        for gap, label in ORBITS.items():
            steps = [(t - t.reindex(t.index - gap).to_numpy()).dropna() for t in tracks]
            out[name, label] = 100.0 * float(np.sqrt(np.mean(np.concatenate(steps) ** 2)))
        other = "direction" if band == "low" else "hemisphere"
        two = these.pivot_table(index=["storm_row", "orbit"], columns=other, values="target_mean")
        gap_between = two.iloc[:, 0] - two.iloc[:, 1]
        gap_between = gap_between - gap_between.groupby("storm_row").transform("mean")
        out[name, "öbür yan"] = 100.0 * float(np.sqrt((gap_between**2).mean()))
    return out


def main(root: Path, run: Path, count: int = 3) -> int:
    config = load_config(ROOT / "configs/main.toml")
    span = replace(config.storms, satellites=("CHAMP",), period_end="2005-12-31")
    config, paths = replace(config, storms=span), Paths(root)
    clock = grid(config)
    wanted = pd.read_parquet(run / "design.parquet", columns=["group"])["group"].unique()

    def seen(passes: pd.DataFrame) -> pd.DataFrame:
        return passes[passes["complete"] & passes["group"].isin(wanted)]

    real = seen(pd.read_parquet(run / "passes.parquet"))
    felt, unsure = kor_dunyalar.what_the_ground_felt(paths, config)
    field = pd.Series(felt).interpolate(limit_direction="both").to_numpy()
    print(f"L1, PC ve AE'nin birlikte bıraktığı belirsizlik: {unsure:.2f} ln\n")
    print("| kuşak | hafıza | gecikme | güç | artık, % | fırtına içi yayılım, % |")
    print("| --- | --- | --- | --- | --- | --- |")
    for band, (name, unit) in BANDS.items():
        found = answer(real[real["band"] == band], field, clock[0], unit)
        print(f"| {name} | " + " | ".join(found) + " |")
    table = {"gerçek": pd.Series(changes(real))}
    memory = DriverMemory()
    with tempfile.TemporaryDirectory() as folder:
        for world in WORLDS:
            found_changes = []
            for seed in range(count):
                truth = replace(
                    kor_dunyalar.WORLDS[world],
                    seed=kor_dunyalar.FIRST_SEED + seed,
                    driver_error_sd=unsure,
                )
                data = prepare(
                    paths.with_tables_in(Path(folder)),
                    config,
                    magnetic="quasi-dipole",
                    with_models=False,
                    suffix="_kor",
                    stand_in=invent(paths, config, truth, merging=felt),
                    memory=memory,
                    log=lambda text: None,
                )
                found_changes.append(changes(seen(data.passes)))
            table[world] = pd.DataFrame(found_changes).mean()
    print(f"\nYörüngeden yörüngeye değişim, RMS, %; dünyalar {count} tohumun ortalaması\n")
    print("| kuşak | ne kadar sonra | " + " | ".join(table) + " |")
    print("| --- | --- |" + " --- |" * len(table))
    for (band_name, label), row in pd.DataFrame(table).iterrows():  # type: ignore[misc]
        print(f"| {band_name} | {label} | " + " | ".join(f"{v:.1f}" for v in row) + " |")
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), Path(sys.argv[2]), *map(int, sys.argv[3:])))
