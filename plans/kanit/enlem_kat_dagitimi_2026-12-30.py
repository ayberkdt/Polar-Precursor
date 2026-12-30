"""Enlem taraması, fırtınaların katlara dağıtılışına ne kadar bağlı?

    PYTHONPATH=src:scripts python plans/kanit/enlem_kat_dagitimi_2026-12-30.py \\
        <results/kesif_…> [kaç]

`experiment/latitudes.py` hangi enlemden eklenen sekiz geçişin ne kadar önceden haber verdiğini
ölçüyor; kümeler katlara zaman sırasıyla dağıtılmış. Burada aynı ölçü, aynı kümelerin rastgele
dağıtımlarıyla (`kat_dagitimi_2026-12-30.py` gibi): her öngörü süresinde en iyi enlem hangisi, ve
kutbun 40-55 dereceden fazlası süreyle ne kadar büyüyor. Betimleyici: hiçbir karara girmez.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd

from polar_precursor.config import load_config
from polar_precursor.design.ladder import LEAD_BIN, step
from polar_precursor.experiment.latitudes import CANDIDATES, CAP, MIDDLE, added_block
from polar_precursor.experiment.pipeline import with_needed_terms
from polar_precursor.validation.moments import MomentTable

HERE = Path(__file__).resolve().parent
WAY = "pole to equator"
LATE, EARLY = "150-195", "60-105"
Losses = dict[tuple[str, str], np.ndarray]


def _deals() -> ModuleType:
    spec = importlib.util.spec_from_file_location("deals", HERE / "kat_dagitimi_2026-12-30.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["deals"] = module
    spec.loader.exec_module(module)
    return module


def per_bin(design: pd.DataFrame, passes: pd.DataFrame, exclude: tuple[str, ...]) -> dict:
    """Her öngörü süresi için küme toplamları; modeller: taban ve taban + her enlem."""
    rows = with_needed_terms(design, ("B3c", "Mc")).reset_index(drop=True)
    polar = [c for c in rows.columns if c.startswith("polar_")]
    added = {
        name: (rows[polar] if name == CAP else added_block(rows, passes, name, back=False))
        for name in CANDIDATES[WAY]
    }
    added = {name: block.add_prefix(f"{name} ") for name, block in added.items()}
    # Taban: tam kontrol, orta enlemsiz (`latitudes.py` o sütunları sabitliyor, aynı şey).
    base = [c for c in step("B3c").columns(rows, exclude=exclude) if not c.startswith("mid_")]
    columns = {"base": base} | {name: base + list(b.columns) for name, b in added.items()}
    wide = pd.concat([rows, *added.values()], axis=1)
    names = base + [c for block in added.values() for c in block.columns]
    out = {}
    for span in sorted(rows[LEAD_BIN].astype(str).unique(), key=lambda b: float(b.split("-")[0])):
        part = wide[(wide[LEAD_BIN].astype(str) == span).to_numpy()].reset_index(drop=True)
        out[span] = DEALS.ORNEK.Sums([MomentTable.of(part, names)], columns)
    return out


def gain(losses: Losses, span: str, name: str, storms: np.ndarray) -> np.ndarray:
    before, after = losses[span, "base"][storms], losses[span, name][storms]
    return 100 * (1 - np.sqrt(after.mean(-1) / before.mean(-1)))


def ahead(losses: Losses, span: str, storms: np.ndarray) -> np.ndarray:
    return gain(losses, span, CAP, storms) - gain(losses, span, MIDDLE, storms)


def main(run: Path, count: int) -> None:
    config = load_config(HERE.parents[1] / "configs/main.toml")
    design, passes = (pd.read_parquet(run / f"{name}.parquet") for name in ("design", "passes"))
    sums = per_bin(design, passes, config.drivers.exclude)
    picks = np.arange(len(sums[EARLY].clusters))
    alphas = np.array(config.ridge.alphas)

    def losses(folds: tuple) -> Losses:
        return {
            (span, name): DEALS.ORNEK.losses(*part.of(picks, name), *folds, alphas)
            for span, part in sums.items()
            for name in part.columns
        }

    rng = np.random.default_rng(3)
    registered = losses(DEALS.dealt(picks, None))
    again = [losses(DEALS.dealt(picks, rng)) for _ in range(count)]
    average = {key: np.mean([one[key] for one in again], axis=0) for key in registered}
    draws = np.random.default_rng(1).integers(0, len(picks), (10_000, len(picks)))

    def cell(measure, one: Losses) -> str:
        low, high = np.quantile(measure(one, draws), [0.025, 0.975])
        return f"{measure(one, picks):+.1f} [{low:+.1f}, {high:+.1f}]"

    print(f"{len(picks)} küme, {count} rastgele dağıtım; yön: {WAY}\n")
    print(
        "| süre, dk | en iyi enlem, dağıtımların kaçında | kutup eksi 40-55: kayıtlı | ortalama |"
    )
    print("| --- | --- | --- | --- |")
    for span in sums:
        best = pd.Series(
            [max(CANDIDATES[WAY], key=lambda n: gain(one, span, n, picks)) for one in again]
        )
        shares = ", ".join(f"{name}: {k}" for name, k in best.value_counts().items())
        both = [cell(lambda o, s, b=span: ahead(o, b, s), one) for one in (registered, average)]
        print(f"| {span} | {shares} | " + " | ".join(both) + " |")

    def growth(one: Losses, storms: np.ndarray) -> np.ndarray:
        return ahead(one, LATE, storms) - ahead(one, EARLY, storms)

    every = np.array([growth(one, picks) for one in again])
    low, middle, high = np.quantile(every, [0.25, 0.5, 0.75])
    print(f"\n{LATE} eksi {EARLY}, puan: kayıtlı {cell(growth, registered)}, ", end="")
    print(f"dağıtımların ortancası {middle:+.1f} [çeyrekler {low:+.1f}, {high:+.1f}], ", end="")
    print(f"{int((every > 0).sum())}/{count} sıfırın üstünde, ortalama {cell(growth, average)}")


DEALS = _deals()

if __name__ == "__main__":
    main(Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 100)
