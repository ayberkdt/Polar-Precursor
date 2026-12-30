"""Tam kontrol neyi bilmeli? Yanıtlar, kontrolün ne kadar geriye ve kutba ne kadar yakına baktığına
göre.

    PYTHONPATH=src:scripts python plans/kanit/kontrol_gecmisi_2026-12-30.py \\
        <kök> <results/kesif_…> <çıktı.csv> [tekrar]

**Ne kadar geriye.** Eklenen kutup bloğu dört kuzey ve dört güney geçişi: altı saat. Tasarım
sürümü 7'de tam kontrol (B3c) o altı saatin yalnız son üçünde alçak enlemi, orta enlemde de yalnız
kutba giderken geçilen parçaları biliyordu. Kutup geçişleri böylece, kutupla ilgisi olmayan bir
nedenle de kazanabilirdi: daha eskiyi ve daha çok yeri görmekle. Sürüm 8'in kontrolü iki kuşağın
altı saatteki bütün geçişlerini bilir.

**Kutba ne kadar yakına.** Kuşaklar (plan 04) aralıklı: alçak < 30, orta 40-55, kutup > 63 derece.
30-40 ve 55-63 hiçbir modele girmiyor (geçiş tablosunda duruyorlar, `experiment/latitudes.py` için).
Fırtınada aurora kuşağı ikincisine iner; orası, etkisi sınanan bölgenin parçası. Burada ikisi de,
ayrı ayrı ve birlikte, kontrole ekleniyor.

Buraya kadar kutup bloğu hep aynı, değişen yalnız kontrol. Son iki satırda tersi: kontrol aynı,
kutup bloğunun yerinde aynı sayıda, aynı turlardan, kutba giderken geçilen 30-40 ya da 55-63
derece. Kazandıran yalnız fazladan ölçüm olsaydı 30-40 da kazandırırdı.

Önce keşfin gerçek geçişleriyle (CHAMP, pilotun gördüğü 24 küme), sonra yanıtı bilinen dünyalarda:
kontrol, gerçekten taşınan bir bozulmanın payını da yiyor mu. Uydurma dünyada kutbun durumu 59
derecede yarı yarıya, 63'ün üstünde bütünüyle görünür (`twin.density_field`). Betimleyici: hiçbir
karara girmez.
"""

from __future__ import annotations

import sys
import tempfile
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

import kor_dunyalar
import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig, load_config
from polar_precursor.design.history import lagged_blocks
from polar_precursor.experiment.inputs import Paths
from polar_precursor.experiment.latitudes import added_block
from polar_precursor.experiment.mechanism import exchanged_roles, reversed_design
from polar_precursor.experiment.questions import quick_answers
from polar_precursor.experiment.same_storms import SameStorms

ROOT = Path(__file__).resolve().parents[2]
#: Ad: alçak enlem her yönde kaç geçiş geriye (altı saat: 4), orta enlem her yarımkürede kutba
#: giderken ve kutuptan dönerken kaçar parça geriye.
DEPTHS = {
    "sürüm 7": (2, 4, 0),
    "+ altı saatlik alçak enlem": (4, 4, 0),
    "+ dönüşteki orta enlem": (2, 4, 4),
    "sürüm 8: ikisi birden, 6 saat": (4, 4, 4),
    "12 saat": (8, 8, 8),
    "18 saat": (12, 12, 12),
}
ADOPTED = "sürüm 8: ikisi birden, 6 saat"
#: Sürüm 8'e eklenen kuşaklar, derece.
NEARER = {
    "sürüm 8 + 30-40 derece": ("30-40",),
    "sürüm 8 + 55-63 derece": ("55-63",),
    "sürüm 8 + ikisi": ("30-40", "55-63"),
}
BELTS = ("30-40", "55-63")
WORLDS = ("kutup_onde", "l1_hizli")
FIRST_SEED = 60_000
BLOCKS = ("older_", "mid_north_lag", "mid_south_lag", "mid_out_")
#: İki yönün satırları: kutuptan ekvatora ve tersi.
Ways = tuple[pd.DataFrame, pd.DataFrame]


def with_belt_as_middle(passes: pd.DataFrame, belt: str) -> pd.DataFrame:
    """Geçiş tablosu, orta enlem kuşağının yerinde ``belt``."""
    band = passes["band"].astype(str)
    return passes[band != "mid"].assign(band=band[band != "mid"].replace({belt: "mid"}))


def blocks_of(rows: Ways, passes: pd.DataFrame, reach: int = 4) -> Ways:
    """İki yönün geçiş blokları, ``reach`` geçiş geriye."""
    there, back = rows
    return (
        lagged_blocks(there, passes, inputs_polar=reach),
        lagged_blocks(back, exchanged_roles(passes), inputs_polar=reach),
    )


def looking_back(rows: Ways, longest: Ways, depth: tuple[int, int, int]) -> Ways:
    """Kontrol blokları ``depth`` kadar geriye; kutup bloğu ve geri kalan her şey aynı."""
    own, inbound, outbound = depth
    limit = {"older_": own, "mid_out_": outbound}

    def wanted(column: str) -> bool:
        return int(column.rsplit("lag", 1)[1]) <= next(
            (most for head, most in limit.items() if column.startswith(head)), inbound
        )

    out = []
    for table, old in zip(rows, longest, strict=True):
        kept = table.drop(columns=[c for c in table.columns if c.startswith(BLOCKS)])
        blocks = old[[c for c in old.columns if c.startswith(BLOCKS) and wanted(c)]]
        # Merdiven, bloğu eksik bir modeli koşmaz; kontrolde olmayan bloğun yerine sabit sütun.
        absent = [head for head in limit if not any(c.startswith(head) for c in blocks.columns)]
        blocks = blocks.set_axis(table.index).assign(**{f"{head}none": 0.0 for head in absent})
        out.append(pd.concat([kept, blocks], axis=1))
    return out[0], out[1]


def looking_nearer(rows: Ways, bands: Sequence[str], cut: dict[str, Ways]) -> Ways:
    """Satırlar, kontrolde bu kuşaklar da: her birinden, orta enlemden olduğu kadar parça."""
    out = []
    for way, table in enumerate(rows):
        parts = [table]
        for name in bands:
            blocks = cut[name][way]
            middle = blocks[[c for c in blocks.columns if c.startswith("mid_") and "_lag" in c]]
            # ``older_`` ile başlayan her sütun tam kontrole girer (`design/ladder.py`).
            parts.append(middle.add_prefix(f"older_{name}_").set_axis(table.index))
        out.append(pd.concat(parts, axis=1))
    return out[0], out[1]


def instead_of_the_cap(rows: Ways, passes: pd.DataFrame, belt: str) -> Ways:
    """Kontrol aynı; kutup bloğunun yerinde bu kuşağın aynı turlardaki sekiz parçası."""
    out = []
    for way, table in enumerate(rows):
        kept = table.drop(columns=[c for c in table.columns if c.startswith("polar_")])
        block = added_block(table, passes, belt, back=way == 1)
        out.append(pd.concat([kept, block], axis=1))
    return out[0], out[1]


def answers(name: str, rows: Ways, config: ExperimentConfig) -> dict[str, object]:
    """2., 3. ve 5. sorunun sayıları ve öngörü süresine göre iki yön."""
    table, parts = quick_answers(*rows, config)
    row: dict[str, object] = {"control": name}
    for asked in (2, 3, 5):
        one = table.iloc[asked - 1]
        row |= {f"value_{asked}": 100 * one["value"]}
        row |= {f"low_{asked}": 100 * one["ci_low"], f"high_{asked}": 100 * one["ci_high"]}
    leads = parts["direction_lead"]
    for (way, span), found in leads[leads["baseline"] == "B3c"].groupby(
        ["direction", "lead_bin"], sort=False
    ):
        short = "there" if str(way).startswith("pole") else "back"
        row[f"{short}_{span}"] = 100 * found["relative_rmse_reduction"].iloc[0]
    return row


def signed(value: float) -> str:
    return "—" if np.isnan(value) else f"{value:+.1f}"


def say(table: pd.DataFrame) -> None:
    print("\n| kontrol | 2. soru, % | 3. soru, puan | 5. soru, % | kutup → ekvator | tersi |")
    print("| --- | --- | --- | --- | --- | --- |")
    for _, row in table.iterrows():
        cells = [
            f"{signed(row[f'value_{n}'])} [{signed(row[f'low_{n}'])}, {signed(row[f'high_{n}'])}]"
            for n in (2, 3, 5)
        ]
        for way in ("there_", "back_"):
            cells.append(", ".join(f"{x:+.1f}" for x in row.filter(like=way)))
        print(f"| {row['control']} | " + " | ".join(cells) + " |", flush=True)


def main(root: Path, run: Path, out: Path, count: int) -> None:
    config = load_config(ROOT / "configs/main.toml")
    config = replace(
        config, storms=replace(config.storms, satellites=("CHAMP",), period_end="2005-12-31")
    )
    paths = Paths(root)
    catalog = pd.read_csv(run / "storms.csv", index_col=0)
    for column in catalog.filter(like="_utc"):
        catalog[column] = pd.to_datetime(catalog[column], utc=True)
    design = pd.read_parquet(run / "design.parquet")
    passes = pd.read_parquet(run / "passes.parquet")
    rows: Ways = (design, reversed_design(design, passes, catalog, config))
    longest = blocks_of(rows, passes, reach=max(max(d) for d in DEPTHS.values()))
    cut = {name: blocks_of(rows, with_belt_as_middle(passes, name)) for name in BELTS}
    found = [answers(k, looking_back(rows, longest, d), config) for k, d in DEPTHS.items()]
    found += [answers(k, looking_nearer(rows, b, cut), config) for k, b in NEARER.items()]
    for belt in BELTS:
        label = f"sürüm 8; kutup yerine {belt} derece"
        found.append(answers(label, instead_of_the_cap(rows, passes, belt), config))
    measured = pd.DataFrame(found).assign(world="measured", seed=0)
    measured.to_csv(out, index=False)
    print("Keşif; iki yönde 60-105, 105-150, 150-195, 195-240 ve 240-270 dakika sonrası, %")
    say(measured)
    if count:
        in_worlds(paths, config, catalog, design, measured, out, count)


def in_worlds(
    paths: Paths,
    config: ExperimentConfig,
    catalog: pd.DataFrame,
    design: pd.DataFrame,
    measured: pd.DataFrame,
    out: Path,
    count: int,
) -> None:
    only = list(catalog["disturbance_utc"].loc[design["info_storm_row"].astype(int).unique()])
    with tempfile.TemporaryDirectory() as folder:
        same = SameStorms(paths, config, Path(folder), every=3, only=only)
    felt, unsure = kor_dunyalar.what_the_ground_felt(paths, config)
    tables = [measured]
    for seed in range(FIRST_SEED, FIRST_SEED + count):
        for world in WORLDS:
            truth = replace(kor_dunyalar.WORLDS[world], seed=seed, driver_error_sd=unsure)
            means = same.pass_means(same.density(truth, felt))
            passes = same.passes.assign(target_mean=means)
            rows: Ways = same.designs(means)
            cut = {name: blocks_of(rows, with_belt_as_middle(passes, name)) for name in BELTS}
            old = looking_back(rows, blocks_of(rows, passes), DEPTHS["sürüm 7"])
            found = [answers("sürüm 7", old, config), answers(ADOPTED, rows, config)]
            found += [answers(k, looking_nearer(rows, b, cut), config) for k, b in NEARER.items()]
            tables.append(pd.DataFrame(found).assign(world=world, seed=seed))
        pd.concat(tables).to_csv(out, index=False)
    worlds = pd.concat(tables[1:])
    print(f"\nYanıtı bilinen dünyalar, {count}'er kez; ortalama ± saçılım")
    print("\n| dünya | kontrol | 2. soru, % | 3. soru, puan |")
    print("| --- | --- | --- | --- |")
    for (world, control), these in worlds.groupby(["world", "control"], sort=False):
        cells = [
            f"{these[f'value_{n}'].mean():+.1f} ± {these[f'value_{n}'].std():.1f}" for n in (2, 3)
        ]
        print(f"| {world} | {control} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    argv = sys.argv[1:]
    main(Path(argv[0]), Path(argv[1]), Path(argv[2]), int(argv[3]) if len(argv) > 3 else 6)
