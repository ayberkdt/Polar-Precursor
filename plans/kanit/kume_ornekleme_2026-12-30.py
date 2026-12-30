"""Başka fırtınalar çekilseydi? Aralıkların kapsaması ve kuralların yanılma oranı, 24 ve 103 küme.

    PYTHONPATH=src:scripts python plans/kanit/kume_ornekleme_2026-12-30.py \\
        <melez kök> <çıktı.csv> <küme sayısı> <tekrar> <dünya> [<dünya> ...]

Uydurma dünyalar (`scripts/kor_dunyalar.py`) hep aynı fırtınalarda koşuyor. Burada fırtınalar da
rastgele: 2001-2005'in 44 gerçek kümesinden (CHAMP; `melez_kok_2026-12-29.py`) çekiliyor, her
kümeye on uydurma yoğunluktan biri veriliyor. 103 küme, ana analizin havuzundaki sınıf karışımıyla
çekiliyor (2006-2015'in fırtınaları daha zayıf); bir küme birden çok kez gelir, her seferinde başka
yoğunlukla ve hep aynı katta. Her tekrar bütün analizi baştan koşar: iç içe çapraz doğrulama, ceza
seçimi, kayıtlı bootstrap. Gerçek yoğunluk hiçbir yerde yok.

Hız için bütün katlar tek seferde çözülüyor; `check` bunu paketin kendi çapraz doğrulamasıyla
karşılaştırır.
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
from polar_precursor.design.ladder import LEAD_BIN, step
from polar_precursor.experiment.inputs import Paths
from polar_precursor.experiment.pipeline import with_needed_terms
from polar_precursor.experiment.questions import SHARE_LEFT, SMALL_SHARE
from polar_precursor.experiment.same_storms import SameStorms
from polar_precursor.validation.moments import MomentTable, moment_cross_validate

ROOT = Path(__file__).resolve().parents[2]
WHOLE = ("B3", "M", "B3c", "Mc", "B3g", "Mg")
PART = ("B3c", "Mc")
#: Tasarımın parçaları: yön, öngörü süresi kutusu, modeller.
PARTS = (("there", None, WHOLE),) + tuple(
    (way, span, PART) for way in ("there", "back") for span in ("60-105", "150-195")
)
SEEDS, FIRST_SEED = 10, 30_000
#: Ana analizin havuzu, küme sınıfına göre (`havuz_senaryolari_2026-11-30.txt`, önerilen satır).
MIX = {"moderate": 57, "strong": 27, "severe": 14, "extreme": 5}
FIELDS = ("n", "y", "yy", "x", "v", "xy", "vy", "xx", "xv", "vv")


class Sums:
    """Bir parçanın, her uydurma yoğunluk ve her küme için çarpım toplamları."""

    def __init__(self, tables: list[MomentTable], columns: dict[str, list[str]]) -> None:
        self.clusters = tables[0].clusters
        self.columns = {model: tables[0].positions(names) for model, names in columns.items()}
        self.fields = {
            name: np.concatenate([getattr(t.moments, name) for t in tables]) for name in FIELDS
        }

    def of(self, picks: np.ndarray, model: str) -> tuple[np.ndarray, int]:
        """Seçilen hücreler, satır başına düz bir vektör; sütun sayısı."""
        c, f = self.columns[model], self.fields
        parts = [f[k][picks][:, None] for k in FIELDS[:3]]
        parts += [f[k][picks][:, c] for k in FIELDS[3:7]]
        parts += [f[k][picks][:, c[:, None], c[None]].reshape(len(picks), -1) for k in FIELDS[7:]]
        return np.concatenate(parts, axis=1), len(c)


def split(w: np.ndarray, p: int) -> list[np.ndarray]:
    edges = np.cumsum([1, 1, 1, p, p, p, p, p * p, p * p, p * p])[:-1]
    out = np.split(w, edges, axis=-1)
    square = [m.reshape(*w.shape[:-1], p, p) for m in out[7:]]
    return [m[..., 0] for m in out[:3]] + out[3:7] + square


def scaling(w: np.ndarray, p: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    n, y, _, x, v, _, _, xx, _, _ = split(w, p)
    with np.errstate(all="ignore"):
        mean = np.where(v > 0, x / v, 0.0)
        second = np.where(v > 0, np.diagonal(xx, axis1=-2, axis2=-1) / v, 0.0)
    spread = second - mean**2
    spread = np.where(spread > 1e-13 * np.maximum(second, mean**2), spread, 0.0)
    return mean, np.where(spread > 0, np.sqrt(spread), 1.0), y / n


def products(w: np.ndarray, p: int, scale: tuple) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    n, y, yy, x, v, xy, vy, xx, xv, vv = split(w, p)
    mean, width, centre = scale
    cross = xv * mean[..., None, :]
    gram = xx - cross - np.swapaxes(cross, -1, -2) + mean[..., None] * mean[..., None, :] * vv
    right = xy - mean * vy - centre[..., None] * (x - mean * v)
    total = yy - 2 * centre * y + centre**2 * n
    return gram / (width[..., None] * width[..., None, :]), right / width, total


def solve(gram: np.ndarray, right: np.ndarray, alpha: np.ndarray) -> np.ndarray:
    ridge = gram + alpha[:, None, None] * np.eye(right.shape[-1])
    return np.linalg.solve(ridge, right[..., None])[..., 0]


def error(w: np.ndarray, p: int, scale: tuple, beta: np.ndarray) -> np.ndarray:
    gram, right, total = products(w, p, scale)
    return total - 2 * (beta * right).sum(-1) + np.einsum("...i,...ij,...j", beta, gram, beta)


def losses(w: np.ndarray, p: int, fold: np.ndarray, inner: np.ndarray, alphas: np.ndarray):
    """Küme başına kayıp; dış katların hepsi bir arada, ceza iç katlarda."""
    folds = np.arange(fold.max() + 1)
    fit = w.sum(0) - (fold == folds[:, None]) @ w
    tried = np.zeros((len(folds), len(alphas)))
    for k in range(inner.max() + 1):
        held = (inner == k) @ w
        scale = scaling(fit - held, p)
        gram, right, _ = products(fit - held, p, scale)
        for i, alpha in enumerate(alphas):
            beta = solve(gram, right, np.full(len(folds), alpha))
            tried[:, i] += error(held, p, scale, beta)
    scale = scaling(fit, p)
    gram, right, _ = products(fit, p, scale)
    beta = solve(gram, right, alphas[tried.argmin(1)])
    return error(w, p, tuple(part[fold] for part in scale), beta[fold]) / w[:, 0]


def drawn(rng: np.random.Generator, classes: np.ndarray, size: int) -> np.ndarray:
    """Çekilen kümelerin sırası; ana analizin boyutunda onun sınıf karışımıyla."""
    if size != sum(MIX.values()):
        return np.sort(rng.choice(len(classes), size, replace=size > len(classes)))
    parts = [rng.choice(np.flatnonzero(classes == name), count) for name, count in MIX.items()]
    return np.sort(np.concatenate(parts))


def copies(rng: np.random.Generator, cluster: np.ndarray) -> np.ndarray:
    """Her çekilişin uydurma yoğunluğu; bir kümenin ilk on kopyasında yoğunluk yinelenmez."""
    times = np.bincount(cluster)
    return np.concatenate([np.resize(rng.permutation(SEEDS), n) for n in times if n])


def dealt(clusters: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Dış ve iç katlar, plan 07'deki gibi epok sırasıyla dönüşümlü (küme numarası zaman sıralı);
    bir kümenin kopyaları ayrılmaz. ``inner``: dış kat başına satır; -1 o katın sınavında."""
    rank = np.unique(clusters, return_inverse=True)[1]
    fold = rank % min(10, rank.max() + 1)
    inner = np.full((fold.max() + 1, len(clusters)), -1)
    for k in range(fold.max() + 1):
        left = np.unique(rank[fold != k])
        inner[k, fold != k] = np.searchsorted(left, rank[fold != k]) % 5
    return fold, inner


def gains(parts: list[dict[str, np.ndarray]]) -> np.ndarray:
    """1., 2., 3. soru; yalnız kutuptan ekvatora büyüme; Mg / B3g. Yüzde."""

    def gain(k: int, a: str, b: str) -> np.ndarray:
        return 100 * (1 - np.sqrt(parts[k][b].mean(-1) / parts[k][a].mean(-1)))

    ahead = gain(2, *PART) - gain(1, *PART)
    back = gain(4, *PART) - gain(3, *PART)
    both = [gain(0, "B3", "M"), gain(0, *PART), ahead - back, ahead, gain(0, "B3g", "Mg")]
    return np.stack(both, axis=-1)


def main(root: Path, out: Path, size: int, count: int, worlds: list[str]) -> None:
    config = load_config(ROOT / "configs/main.toml")
    span = replace(config.storms, satellites=("CHAMP",), period_end="2005-12-31")
    config, paths = replace(config, storms=span), Paths(root)
    alphas = np.array(config.ridge.alphas)
    with tempfile.TemporaryDirectory() as folder:
        storms = SameStorms(paths, config, Path(folder), every=3)
    felt, unsure = kor_dunyalar.what_the_ground_felt(paths, config)

    def tables(world: str) -> list[Sums]:
        built: list[list[MomentTable]] = [[] for _ in PARTS]
        columns: dict[int, dict[str, list[str]]] = {}
        for seed in range(FIRST_SEED, FIRST_SEED + SEEDS):
            truth, field = replace(kor_dunyalar.WORLDS[world], seed=seed), None
            if world in kor_dunyalar.FELT:
                truth, field = replace(truth, driver_error_sd=unsure), felt
            both = storms.designs(storms.pass_means(storms.density(truth, field)))
            rows = dict(zip(("there", "back"), both, strict=True))
            for k, (way, chosen, models) in enumerate(PARTS):
                part = with_needed_terms(rows[way], models)
                if chosen:
                    part = part[(part[LEAD_BIN].astype(str) == chosen).to_numpy()]
                part = part.reset_index(drop=True)
                exclude = config.drivers.exclude
                columns[k] = {m: step(m).columns(part, exclude=exclude) for m in models}
                names = [name for some in columns[k].values() for name in some]
                built[k].append(MomentTable.of(part, names))
                if seed == FIRST_SEED and k == 0:
                    first = part
        sums = [Sums(built[k], columns[k]) for k in range(len(PARTS))]
        check(sums[0], first)
        return sums

    def check(sums: Sums, design: pd.DataFrame) -> None:
        n = len(sums.clusters)
        fold, inner = dealt(np.arange(n))
        usual = moment_cross_validate(design, [step(m) for m in WHOLE], config)
        for model in WHOLE:
            mine = losses(*sums.of(np.arange(n), model), fold, inner, alphas)
            theirs = usual.sse[model] / usual.table.moments.n
            np.testing.assert_allclose(mine, theirs, rtol=1e-8)

    rows = []
    for world in worlds:
        sums, rng = tables(world), np.random.default_rng([7, size])
        known = len(sums[0].clusters)
        class_of = storms.storms.groupby("cluster")["cluster_class"].first()
        classes = class_of.loc[sums[0].clusters.astype(int)].to_numpy()
        for number in range(count):
            cluster = drawn(rng, classes, size)
            fold, inner = dealt(cluster)
            picks = copies(rng, cluster) * known + cluster
            parts = [
                {m: losses(*part.of(picks, m), fold, inner, alphas) for m in part.columns}
                for part in sums
            ]
            value = gains(parts)
            draws = rng.integers(0, size, (1000, size))
            many = gains([{m: loss[draws] for m, loss in part.items()} for part in parts])
            low, high = np.quantile(many, [0.025, 0.975], axis=0)
            row = {"world": world, "clusters": size, "number": number}
            for k, name in enumerate(("1", "2", "3", "ahead only")):
                row |= {name: value[k], f"{name} low": low[k], f"{name} high": high[k]}
            sure = many[:, 1] > 0
            share = np.quantile(many[sure, 4] / many[sure, 1], 0.025) if sure.mean() > 0.97 else 0
            row |= {"5": value[4] / value[1], "5 low": share}
            row["yes 1"] = value[0] >= 3.0 and low[0] > 0
            row["yes 2"] = low[1] > 100 * SMALL_SHARE
            row["yes 3"], row["yes 5"] = low[2] > 0, share > SHARE_LEFT
            row["yes 2+3+5"] = row["yes 2"] and row["yes 3"] and row["yes 5"]
            rows.append(row)
        table = pd.DataFrame(rows)
        table.to_csv(out, index=False)
        say(table[table["world"] == world])


def say(table: pd.DataFrame) -> None:
    world, size, n = table["world"].iloc[0], table["clusters"].iloc[0], len(table)
    print(f"\n{world}, {size} küme, {n} tekrar", flush=True)
    for name in ("1", "2", "3", "ahead only"):
        value, low, high = (table[f"{name}{end}"] for end in ("", " low", " high"))
        true = value.mean()
        inside = 100 * ((low <= true) & (true <= high)).mean()
        above = 100 * (low > true).mean()
        print(
            f"  {name}: {true:+.1f} ± {value.std():.1f}; aralık gerçeği %{inside:.0f} içeriyor, "
            f"alt ucu %{above:.0f} gerçeğin üstünde"
        )
    share = 100 * table["5"].quantile([0.05, 0.5, 0.95])
    print("  5: kalan pay ortanca %{1:.0f} (%5-95: {0:.0f}-{2:.0f})".format(*share))
    yes = {c.removeprefix("yes "): f"{100 * table[c].mean():.0f}" for c in table if "yes" in c}
    print("  evet, %: " + ", ".join(f"{name}. {share}" for name, share in yes.items()))


if __name__ == "__main__":
    argv = sys.argv[1:]
    main(Path(argv[0]), Path(argv[1]), int(argv[2]), int(argv[3]), argv[4:])
