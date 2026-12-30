"""Hangi fırtına hangi kata düşerse düşsün aynı yanıt mı çıkıyor?

    export PYTHONPATH=src:scripts
    python plans/kanit/kat_dagitimi_2026-12-30.py kesif <results/kesif_…> [kaç]
    python plans/kanit/kat_dagitimi_2026-12-30.py dunya <melez kök> <dünya> [küme] [örneklem] [kaç]

Çapraz doğrulamada kümeler katlara zaman sırasıyla dağıtılıyor; bu bir seçim, ölçülen bir şey
değil. Burada aynı kümeler rastgele sırayla dağıtılıyor, gerisi aynı. `kesif`: gerçek keşif (CHAMP,
pilotun gördüğü kümeler). `dunya`: ana analizin boyutunda, uydurma yoğunluklu örneklemler
(`kume_ornekleme_2026-12-30.py`; `melez_kok_2026-12-29.py`nin kökü).
"""

from __future__ import annotations

import importlib.util
import sys
import tempfile
from dataclasses import replace
from pathlib import Path
from types import ModuleType

import kor_dunyalar
import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig, load_config
from polar_precursor.design.ladder import LEAD_BIN, step
from polar_precursor.experiment.inputs import Paths
from polar_precursor.experiment.mechanism import reversed_design
from polar_precursor.experiment.pipeline import with_needed_terms
from polar_precursor.experiment.same_storms import SameStorms
from polar_precursor.validation.moments import MomentTable

HERE = Path(__file__).resolve().parent
QUESTIONS = ("1. soru, %", "2. soru, %", "3. soru, puan", "5. soru, %")
Losses = list[dict[str, np.ndarray]]


def _module(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name.split("_20")[0], HERE / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


ORNEK = _module("kume_ornekleme_2026-12-30")


def part_tables(
    designs: list[dict[str, pd.DataFrame]], config: ExperimentConfig
) -> list[tuple[object, dict[str, list[str]]]]:
    """Her parçanın (yön, süre, modeller) küme toplamları; her yoğunluk için bir tasarım çifti."""
    out = []
    for way, chosen, models in ORNEK.PARTS:
        tables, columns = [], {}
        for rows in designs:
            part = with_needed_terms(rows[way], models)
            if chosen:
                part = part[(part[LEAD_BIN].astype(str) == chosen).to_numpy()]
            part = part.reset_index(drop=True)
            columns = {m: step(m).columns(part, exclude=config.drivers.exclude) for m in models}
            tables.append(
                MomentTable.of(part, [name for some in columns.values() for name in some])
            )
        out.append(ORNEK.Sums(tables, columns))
    return out


def dealt(cluster: np.ndarray, rng: np.random.Generator | None) -> tuple[np.ndarray, np.ndarray]:
    """Dış ve iç katlar; ``rng`` yoksa kayıtlı dağıtım (zaman sırası)."""
    known, rank = np.unique(cluster, return_inverse=True)
    if rng is not None:
        rank = rng.permutation(len(known))[rank]
    return ORNEK.dealt(rank)


def losses(sums: list, picks: np.ndarray, folds: tuple, alphas: np.ndarray) -> Losses:
    return [
        {m: ORNEK.losses(*part.of(picks, m), *folds, alphas) for m in part.columns} for part in sums
    ]


def answers(parts: Losses) -> np.ndarray:
    value = ORNEK.gains(parts)
    share = 100 * value[..., 4] / value[..., 1]
    return np.stack([value[..., 0], value[..., 1], value[..., 2], share], axis=-1)


def interval(parts: Losses) -> np.ndarray:
    n = len(parts[0]["B3"])
    draws = np.random.default_rng(1).integers(0, n, (10_000, n))
    many = answers([{m: loss[draws] for m, loss in part.items()} for part in parts])
    return np.quantile(many, [0.025, 0.975], axis=0)


def exploration(run: Path, count: int) -> None:
    config = load_config(HERE.parents[1] / "configs/main.toml")
    design, storms = (
        pd.read_parquet(run / "design.parquet"),
        pd.read_csv(run / "storms.csv", index_col=0),
    )
    for column in storms.filter(like="_utc"):
        storms[column] = pd.to_datetime(storms[column], utc=True)
    turned = reversed_design(design, pd.read_parquet(run / "passes.parquet"), storms, config)
    sums = part_tables([{"there": design, "back": turned}], config)
    picks, alphas = np.arange(len(sums[0].clusters)), np.array(config.ridge.alphas)
    rng = np.random.default_rng(3)
    registered = losses(sums, picks, dealt(picks, None), alphas)
    dealt_again = [losses(sums, picks, dealt(picks, rng), alphas) for _ in range(count)]
    average = [
        {m: np.mean([one[k][m] for one in dealt_again], axis=0) for m in registered[k]}
        for k in range(len(sums))
    ]
    every = np.array([answers(one) for one in dealt_again])
    print(f"{len(picks)} küme, {count} rastgele dağıtım\n")
    print(
        "| | kayıtlı dağıtım | rastgele dağıtımlar: ortanca [çeyrekler], en küçük | "
        "kayıpların dağıtımlar üstünden ortalaması |"
    )
    print("| --- | --- | --- | --- |")
    both = [(answers(p), *interval(p)) for p in (registered, average)]
    for q, name in enumerate(QUESTIONS):
        cells = [f"{v[q]:+.1f} [{low[q]:+.1f}, {high[q]:+.1f}]" for v, low, high in both]
        low, middle, high = np.quantile(every[:, q], [0.25, 0.5, 0.75])
        spread = f"{middle:+.1f} [{low:+.1f}, {high:+.1f}], {every[:, q].min():+.1f}"
        print(f"| {name} | {cells[0]} | {spread} | {cells[1]} |")


def world(root: Path, name: str, size: int, samples: int, count: int) -> None:
    config = load_config(HERE.parents[1] / "configs/main.toml")
    span = replace(config.storms, satellites=("CHAMP",), period_end="2005-12-31")
    config, paths = replace(config, storms=span), Paths(root)
    with tempfile.TemporaryDirectory() as folder:
        storms = SameStorms(paths, config, Path(folder), every=3)
    felt, unsure = kor_dunyalar.what_the_ground_felt(paths, config)
    designs = []
    for seed in range(ORNEK.FIRST_SEED, ORNEK.FIRST_SEED + ORNEK.SEEDS):
        truth, field = replace(kor_dunyalar.WORLDS[name], seed=seed), None
        if name in kor_dunyalar.FELT:
            truth, field = replace(truth, driver_error_sd=unsure), felt
        both = storms.designs(storms.pass_means(storms.density(truth, field)))
        designs.append(dict(zip(("there", "back"), both, strict=True)))
    sums, alphas = part_tables(designs, config), np.array(config.ridge.alphas)
    known, rng = len(sums[0].clusters), np.random.default_rng([11, size])
    class_of = storms.storms.groupby("cluster")["cluster_class"].first()
    classes = class_of.loc[sums[0].clusters.astype(int)].to_numpy()
    inside, registered = [], []
    for _ in range(samples):
        cluster = ORNEK.drawn(rng, classes, size)
        picks = ORNEK.copies(rng, cluster) * known + cluster
        registered.append(answers(losses(sums, picks, dealt(cluster, None), alphas)))
        again = [answers(losses(sums, picks, dealt(cluster, rng), alphas)) for _ in range(count)]
        inside.append(np.std(again, axis=0, ddof=1))
    print(f"\n{name}, {size} küme, {samples} örneklem x {count} dağıtım: standart sapma\n")
    print("| | aynı fırtınalar, başka katlar | başka fırtınalar |\n| --- | --- | --- |")
    for q, question in enumerate(QUESTIONS):
        among = np.std(np.array(registered)[:, q], ddof=1)
        print(f"| {question} | {np.median(np.array(inside)[:, q]):.2f} | {among:.2f} |")


if __name__ == "__main__":
    argv = sys.argv[1:]
    if argv[0] == "kesif":
        exploration(Path(argv[1]), int(argv[2]) if len(argv) > 2 else 200)
    else:
        size, samples, count = (int(a) for a in (argv[3:] + ["103", "20", "10"][len(argv) - 3 :]))
        world(Path(argv[1]), argv[2], size, samples, count)
