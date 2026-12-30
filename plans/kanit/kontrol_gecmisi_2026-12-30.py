"""Tam kontrol ne kadar geriye bakmalı? Yanıtlar, kontrolün bildiklerine göre.

    PYTHONPATH=src:scripts python plans/kanit/kontrol_gecmisi_2026-12-30.py \\
        <kök> <results/kesif_…> <çıktı.csv> [tekrar]

Eklenen kutup bloğu dört kuzey ve dört güney geçişi: altı saat. Tasarım sürümü 7'de tam kontrol
(B3c) o altı saatin yalnız son üçünde alçak enlemi, orta enlemde de yalnız kutba giderken geçilen
parçaları biliyordu. Kutup geçişleri böylece, kutupla ilgisi olmayan bir nedenle de kazanabilirdi:
daha eskiyi ve daha çok yeri görmekle. Sürüm 8'in kontrolü, uydunun o altı saatte kutup dışında
ölçtüğü her şeyi bilir.

Burada kutup bloğu hep aynı; değişen yalnız kontrol. Önce keşfin gerçek geçişleriyle (CHAMP,
pilotun gördüğü 24 küme): daha uzun geçmişlerle, ve orta enlem kuşağının (40-55 derece) dışında
kalan 30-40 ve 55-63 derece de kontroldeyken. Sonra yanıtı bilinen dünyalarda, sürüm 7 ve 8 yan
yana: kontrol, gerçekten taşınan bir bozulmanın payını da yiyor mu. Betimleyici: hiçbir karara
girmez.
"""

from __future__ import annotations

import sys
import tempfile
from dataclasses import replace
from pathlib import Path

import kor_dunyalar
import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig, load_config
from polar_precursor.design.history import lagged_blocks
from polar_precursor.experiment.inputs import Paths, prepare
from polar_precursor.experiment.mechanism import exchanged_roles, reversed_design
from polar_precursor.experiment.questions import quick_answers
from polar_precursor.experiment.same_storms import SameStorms
from space_environment.analysis.passes import DEFAULT_BANDS, Band

ROOT = Path(__file__).resolve().parents[2]
#: Ad: alçak enlem kendi yönünde kaç geçiş geriye (iki yön birlikte, saatte 1,3 geçiş), orta enlem
#: her yarımkürede kutba giderken ve kutuptan dönerken kaçar parça geriye.
CONTROLS = {
    "sürüm 7": (2, 4, 0),
    "+ altı saatlik alçak enlem": (4, 4, 0),
    "+ dönüşteki orta enlem": (2, 4, 4),
    "sürüm 8: ikisi birden, 6 saat": (4, 4, 4),
    "9 saat": (6, 6, 6),
    "12 saat": (8, 8, 8),
    "18 saat": (12, 12, 12),
}
ADOPTED = "sürüm 8: ikisi birden, 6 saat"
IN_WORLDS = ("sürüm 7", ADOPTED)
#: Alçak enlem ile kutup arasında orta enlem kuşağının dışında kalanlar, derece.
GAPS = ((30.0, 40.0), (55.0, 63.0))
WORLDS = ("kutup_onde", "kutup_onde_zayif", "l1_hizli", "l1_olculen")
FIRST_SEED = 60_000
BLOCKS = ("older_", "mid_north_lag", "mid_south_lag", "mid_out_")


def with_control(rows: pd.DataFrame, longest: pd.DataFrame, depth: tuple[int, ...]) -> pd.DataFrame:
    """Satırlar, kontrol blokları ``depth`` kadar geriye; kutup bloğu ve geri kalan her şey aynı."""
    own, inbound, outbound = depth
    limit = {"older_": own, "mid_out_": outbound}

    def wanted(column: str) -> bool:
        return int(column.rsplit("lag", 1)[1]) <= next(
            (most for head, most in limit.items() if column.startswith(head)), inbound
        )

    kept = rows.drop(columns=[c for c in rows.columns if c.startswith(BLOCKS)])
    blocks = longest[[c for c in longest.columns if c.startswith(BLOCKS) and wanted(c)]]
    # Merdiven, bloğu eksik bir modeli koşmaz; kontrolde olmayan bloğun yerine sabit bir sütun.
    absent = [head for head in limit if not any(c.startswith(head) for c in blocks.columns)]
    blocks = blocks.set_axis(rows.index).assign(**{f"{head}none": 0.0 for head in absent})
    return pd.concat([kept, blocks], axis=1)


def answers(
    name: str, there: pd.DataFrame, back: pd.DataFrame, config: ExperimentConfig
) -> dict[str, object]:
    """2., 3. ve 5. sorunun sayıları ve öngörü süresine göre iki yön."""
    table, parts = quick_answers(there, back, config)
    row: dict[str, object] = {"control": name}
    for number in (2, 3, 5):
        one = table.iloc[number - 1]
        row |= {f"value_{number}": 100 * one["value"]}
        row |= {f"low_{number}": 100 * one["ci_low"], f"high_{number}": 100 * one["ci_high"]}
    leads = parts["direction_lead"]
    for (way, span), rows in leads[leads["baseline"] == "B3c"].groupby(
        ["direction", "lead_bin"], sort=False
    ):
        short = "there" if str(way).startswith("pole") else "back"
        row[f"{short}_{span}"] = 100 * rows["relative_rmse_reduction"].iloc[0]
    return row


def by_control(
    there: pd.DataFrame,
    back: pd.DataFrame,
    passes: pd.DataFrame,
    names: tuple[str, ...],
    config: ExperimentConfig,
) -> list[dict[str, object]]:
    deepest = max(max(CONTROLS[name]) for name in names)
    old_there = lagged_blocks(there, passes, inputs_polar=deepest)
    old_back = lagged_blocks(back, exchanged_roles(passes), inputs_polar=deepest)
    return [
        answers(
            name,
            with_control(there, old_there, CONTROLS[name]),
            with_control(back, old_back, CONTROLS[name]),
            config,
        )
        for name in names
    ]


def with_the_gaps(
    there: pd.DataFrame, back: pd.DataFrame, paths: Paths, config: ExperimentConfig
) -> list[dict[str, object]]:
    """Kontrol 6 saat, ama alçak enlem ile kutup arasındaki bütün enlemlerle."""

    def cut(lower: float, upper: float) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Orta enlem kuşağı bu sınırlarla kesilseydi iki yöndeki bloklar."""
        bands = tuple(Band("mid", lower, upper) if b.name == "mid" else b for b in DEFAULT_BANDS)
        with tempfile.TemporaryDirectory() as folder:
            passes = prepare(
                paths.with_tables_in(Path(folder)),
                config,
                bands=bands,
                with_models=False,
                suffix="_kusak",
                log=lambda text: None,
            ).passes
        return lagged_blocks(there, passes), lagged_blocks(back, exchanged_roles(passes))

    whole = cut(GAPS[0][0], GAPS[-1][1])
    # ``older_`` ile başlayan her sütun tam kontrole girer (`design/ladder.py`).
    apart: list[list[pd.DataFrame]] = [[], []]
    for lower, upper in GAPS:
        for way, blocks in enumerate(cut(lower, upper)):
            middle = blocks[[c for c in blocks.columns if c.startswith("mid_") and "_lag" in c]]
            apart[way].append(middle.add_prefix(f"older_{lower:.0f}_{upper:.0f}_"))
    depth = CONTROLS[ADOPTED]
    one = [with_control(rows, old, depth) for rows, old in zip((there, back), whole, strict=True)]
    three = [
        pd.concat([rows, *(p.set_axis(rows.index) for p in parts)], axis=1)
        for rows, parts in zip((there, back), apart, strict=True)
    ]
    return [
        answers("6 saat, orta enlem 30-63 derece, tek parça", *one, config),
        answers("6 saat, 30-40, 40-55 ve 55-63 ayrı ayrı", *three, config),
    ]


def say(table: pd.DataFrame) -> None:
    print("\n| kontrol | 2. soru, % | 3. soru, puan | 5. soru, % | kutup → ekvator | tersi |")
    print("| --- | --- | --- | --- | --- | --- |")
    for _, row in table.iterrows():
        cells = [
            f"{row[f'value_{n}']:+.1f} [{row[f'low_{n}']:+.1f}, {row[f'high_{n}']:+.1f}]"
            for n in (2, 3, 5)
        ]
        for way in ("there_", "back_"):
            cells.append(", ".join(f"{x:+.1f}" for x in row.filter(like=way)))
        print(f"| {row['control']} | " + " | ".join(cells) + " |")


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
    turned = reversed_design(design, passes, catalog, config)
    measured = pd.DataFrame(
        by_control(design, turned, passes, tuple(CONTROLS), config)
        + with_the_gaps(design, turned, paths, config)
    )
    print("Keşif; iki yönde 60-105, 105-150, 150-195, 195-240 ve 240-270 dakika sonrası, %")
    say(measured)
    tables = [measured.assign(world="measured", seed=0)]
    tables[0].to_csv(out, index=False)
    if not count:
        return
    only = catalog["disturbance_utc"].loc[design["info_storm_row"].astype(int).unique()]
    with tempfile.TemporaryDirectory() as folder:
        same = SameStorms(paths, config, Path(folder), every=3, only=list(only))
    felt, unsure = kor_dunyalar.what_the_ground_felt(paths, config)
    for seed in range(FIRST_SEED, FIRST_SEED + count):
        for name in WORLDS:
            truth = replace(kor_dunyalar.WORLDS[name], seed=seed, driver_error_sd=unsure)
            means = same.pass_means(same.density(truth, felt))
            rows = by_control(
                *same.designs(means), same.passes.assign(target_mean=means), IN_WORLDS, config
            )
            tables.append(pd.DataFrame(rows).assign(world=name, seed=seed))
        pd.concat(tables).to_csv(out, index=False)
    worlds = pd.concat(tables[1:])
    print(f"\nYanıtı bilinen dünyalar, {count}'er kez; ortalama ± saçılım")
    print("\n| dünya | kontrol | 2. soru, % | 3. soru, puan | 5. soru, % |")
    print("| --- | --- | --- | --- | --- |")
    for (world, control), rows in worlds.groupby(["world", "control"], sort=False):
        cells = [
            f"{rows[f'value_{n}'].mean():+.1f} ± {rows[f'value_{n}'].std():.1f}"
            if rows[f"low_{n}"].notna().any()
            else "—"
            for n in (2, 3, 5)
        ]
        print(f"| {world} | {control} | " + " | ".join(cells) + " |")
    pairs = worlds.pivot(index=["world", "seed"], columns="control", values="value_2")
    change = pairs[IN_WORLDS[1]] - pairs[IN_WORLDS[0]]
    print("\n2. sorunun payı, sürüm 8 eksi sürüm 7, puan:")
    for world, values in change.groupby("world", sort=False):
        print(f"- {world}: {values.mean():+.2f} ± {values.std():.2f}")
    real = np.diff(measured.set_index("control").loc[list(IN_WORLDS), "value_2"])[0]
    print(f"- keşif: {real:+.2f}")


if __name__ == "__main__":
    argv = sys.argv[1:]
    main(Path(argv[0]), Path(argv[1]), Path(argv[2]), int(argv[3]) if len(argv) > 3 else 12)
