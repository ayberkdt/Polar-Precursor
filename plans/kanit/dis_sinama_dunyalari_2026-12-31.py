"""Dış sınamanın kuralları, yanıtı bilinen dünyalarda: ne sıklıkta yanılıyor, ne buluyor?

    PYTHONPATH=src:scripts python plans/kanit/dis_sinama_dunyalari_2026-12-31.py <kök> <çıktı.csv>
        [--dunya l1_olculen ...] [--ilk 0] [--kac 50]
    ... --ozet <çıktı.csv> [<çıktı.csv> ...]

Gerçek: 2002-2015'in güneş rüzgarı, indeksleri ve fırtına listesi (Dst'nin 2006 sonrası SYM-H'den).
Benzetilmiş: yörüngeler. Uydurma: yoğunluk; yasası `scripts/kor_dunyalar.py`deki dünyalarınki.
Hiçbir ölçülmüş yoğunluk okunmaz. Yanıtları düzeyden bağımsız modeller verir; "olduğu gibi" ana
koşunun modellerinin ilk sayısı.

Öğrenilen fırtınalar GRACE-A'nın 2002-2009'u, yeniler GRACE-FO'nun 2010-2015'i: iki ayrı güneş
çevrimi, gerçek sınamadaki gibi. Yeni kümeler 40'a indirilir. Listede 2021 - Nisan 2026 için Dst'si
-50 nT'nin altında 43 küme var (`dis_sinama_firtinalari_2026-12-31.py`); 2001-2015'te listenin 107
kümesine karşılık SYM-H'ye göre 113, ana analizin havuzunda 103 küme kalıyor. Gerçek sınamada
öğrenilen küme sayısı daha çok (2002-2015), bu yüzden buradaki bulma olasılıkları temkinli.
GRACE-FO burada 495 km'de uçar; GRACE-A'nın 2002-2015'te alçak enlemde geçtiği yükseklikler
393-517 km (hiç açılmamış 34 günlük dosyadan, yoğunluğa bakmadan).
"""

from __future__ import annotations

import argparse
import sys
import time
from dataclasses import replace
from pathlib import Path

import kor_dunyalar
import numpy as np
import pandas as pd

from polar_precursor import twin
from polar_precursor.config import load_config
from polar_precursor.design.ladder import ladder
from polar_precursor.experiment import inputs
from polar_precursor.experiment.dataset import FILE_PREFIX, storm_days, storm_window
from polar_precursor.experiment.external import (
    QUESTIONS,
    baseline_holds,
    carried_over,
    found_in,
    verdicts,
)
from polar_precursor.experiment.mechanism import Storms
from polar_precursor.experiment.same_storms import SameStorms
from polar_precursor.metrics.scores import per_storm_losses
from polar_precursor.validation.moments import fast_forecast_elsewhere
from space_environment.physics.magnetic_coordinates import add_centred_dipole
from space_environment.physics.space_weather import GfzIndexProvider

REPO = Path(__file__).resolve().parents[2]
NEW_STORMS = 40
CADENCE_S = 60
SPLIT = {"GRACE-A": (2002, 2009), "GRACE-FO": (2010, 2015)}
ASKED = ["l1_olculen", "l1_hizli", "gizli_enerji", "kutup_onde_zayif", "kutup_onde"]
YES = ("better", "specific", "a small share is specific", "the polar cap leads",
       "it moves towards the pole")  # fmt: skip
inputs.SATELLITE_YEARS["GRACE-FO"] = SPLIT["GRACE-FO"]
twin._ORBITS["GRACE-FO"] = (89.0, 495.0, 0.0, 94.6, -0.0745, 9.0)


def config_of(satellite: str):
    main = load_config(REPO / "configs/main.toml")
    first, last = SPLIT[satellite]
    storms = replace(main.storms, period_start=f"{first}-01-01", period_end=f"{last}-12-31",
                     satellites=(satellite,))  # fmt: skip
    test = replace(main.test, bootstrap_resamples=1_000)
    return replace(main, storms=storms, pool=replace(main.pool, excluded_years={}), test=test)


def write_orbits(paths: inputs.Paths, satellite: str) -> int:
    """Günlük CDF dosyaları: benzetilmiş konumlar, yoğunluk yerine sabit bir sayı."""
    config = config_of(satellite)
    provider = GfzIndexProvider.from_file(paths.gfz, geomagnetic="measured")
    storms = inputs.build_catalog(paths, config, provider)
    chosen = storms[storms["cluster_class"].isin(["moderate", "strong", "severe", "extreme"])]
    days = {d for _, storm in chosen.iterrows() for d in storm_days(*storm_window(storm))}
    days |= {d + pd.Timedelta(1, unit="D") for d in days}
    written = 0
    for day in sorted(days):
        stamp = f"{day:%Y%m%d}"
        folder = paths.density(satellite) / f"{day.year}"
        target = folder / f"{FILE_PREFIX[satellite]}{stamp}T000000_{stamp}T235959_0001.cdf"
        if target.exists():
            continue
        folder.mkdir(parents=True, exist_ok=True)
        times = pd.date_range(day, periods=86_400 // CADENCE_S, freq=f"{CADENCE_S}s")
        track = add_centred_dipole(twin.orbit(satellite, times))
        flag = np.zeros(len(times), dtype=np.int8)
        twin._write_cdf(target, satellite, track, np.full(len(times), 1e-12), flag)
        written += 1
    return written


class Side:
    """Bir uydunun fırtınaları; her dünyada yalnız geçiş ortalamaları değişir."""

    def __init__(self, paths: inputs.Paths, satellite: str, folder: Path, most: int | None) -> None:
        self.config = config_of(satellite)
        self.same = SameStorms(paths, self.config, folder / satellite, magnetic="dipole")
        self.field, self.unsure = kor_dunyalar.what_the_ground_felt(paths, self.config)
        design = self.same.designs(np.arange(len(self.same.passes), dtype=np.float64))[0]
        groups = np.unique(design["group"])
        if most is not None and len(groups) > most:
            groups = np.sort(np.random.default_rng(2021).choice(groups, most, replace=False))
        self.groups = groups

    def world(self, kind: str, seed: int) -> Storms:
        satellites = self.config.storms.satellites
        truth = replace(kor_dunyalar.WORLDS[kind], seed=seed, satellites=satellites)
        field = None
        if kind in kor_dunyalar.FELT:
            truth, field = replace(truth, driver_error_sd=self.unsure), self.field
        means = self.same.pass_means(self.same.density(truth, field))
        rows = [
            part[part["group"].isin(self.groups)].reset_index(drop=True)
            for part in self.same.designs(means)
        ]
        return Storms(rows[0], rows[1], self.same.passes.assign(target_mean=means))


def as_is(old: Storms, new: Storms, config) -> dict[str, float]:
    """Ana koşunun modelleri olduğu gibi, yalnız ilk sayı: düzey kayınca ne kadar şişiyor?"""
    names = ["B1", "B3", "M"]
    found = fast_forecast_elsewhere(old.design, new.design, ladder(names), config)
    losses = per_storm_losses(new.design, found.predictions, by_satellite=True)
    rmse = np.sqrt(losses[names].mean())
    return {"plain_b3_over_b1": 1.0 - rmse["B3"] / rmse["B1"],
            "plain_m_over_b3": 1.0 - rmse["M"] / rmse["B3"]}  # fmt: skip


def run(root: Path, out: Path, kinds: list[str], first: int, count: int) -> None:
    paths = inputs.Paths(root)
    for satellite in SPLIT:
        print(f"{satellite}: {write_orbits(paths, satellite)} gün yazıldı", flush=True)
    begin = time.monotonic()
    folder = out.parent / f"calisma_{out.stem}"
    old = Side(paths, "GRACE-A", folder, None)
    new = Side(paths, "GRACE-FO", folder, NEW_STORMS)
    print(f"öğrenilen {len(old.groups)} küme, yeni {len(new.groups)} küme "
          f"({time.monotonic() - begin:.0f} s)", flush=True)  # fmt: skip
    done = pd.read_csv(out) if out.exists() else pd.DataFrame(columns=["world", "draw"])
    ran = set(zip(done["world"], done["draw"], strict=True))
    for draw in range(first, first + count):
        for kind in kinds:
            if (kind, draw) in ran:
                continue
            begin = time.monotonic()
            storms = old.world(kind, 5_000 + draw), new.world(kind, 9_000 + draw)
            tables = carried_over(*storms, new.config)
            found, holds = found_in(tables), baseline_holds(tables)
            row = {"world": kind, "draw": draw, "holds": holds}
            gains = tables["gains"].set_index("candidate")
            row["b3_over_b1"] = gains["relative_rmse_reduction"]["B3"]
            row |= as_is(*storms, new.config)
            answers = verdicts(found, new.config)
            for k, (one, said) in enumerate(zip(found, answers, strict=True), 1):
                row |= {f"value_{k}": one.value, f"low_{k}": one.low, f"high_{k}": one.high}
                row[f"answer_{k}"] = said
            frame = pd.DataFrame([row])
            frame.to_csv(out, mode="a", header=not out.exists(), index=False)
            said = " ".join(f"{100 * one.value:+.1f}" for one in found)
            print(f"{kind} {draw}: {said} {'' if holds else 'OKUNAMADI '}"
                  f"({time.monotonic() - begin:.0f} s)", flush=True)  # fmt: skip


def summary(files: list[Path]) -> pd.DataFrame:
    table = pd.concat([pd.read_csv(f) for f in files], ignore_index=True).drop_duplicates(
        ["world", "draw"]
    )
    rows = []
    for kind, part in table.groupby("world", sort=False):
        row = {"dünya": kind, "çekiliş": len(part)}
        row["okunamadı %"] = 100 * (~part["holds"]).mean()
        numbers = range(1, len(QUESTIONS) + 1)
        yes = {k: part[f"answer_{k}"].isin(YES) & part["holds"] for k in numbers}
        for k, said in yes.items():
            row[f"{k}: evet %"] = 100 * said.mean()
            row[f"{k}: ortanca"] = 100 * part[f"value_{k}"].median()
        row["2 ve 3 birlikte %"] = 100 * (yes[2] & yes[3]).mean()
        row["1: olduğu gibi, ortanca"] = 100 * part["plain_m_over_b3"].median()
        row["1: olduğu gibi, en çok"] = 100 * part["plain_m_over_b3"].max()
        row["1: en çok"] = 100 * part["value_1"].max()
        rows.append(row)
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dosya", nargs="+", type=Path)
    parser.add_argument("--dunya", nargs="+", default=ASKED)
    parser.add_argument("--ilk", type=int, default=0)
    parser.add_argument("--kac", type=int, default=50)
    parser.add_argument("--ozet", action="store_true")
    args = parser.parse_args()
    if args.ozet:
        print(summary(args.dosya).round(1).to_string(index=False))
        return
    root, out = args.dosya
    out.parent.mkdir(parents=True, exist_ok=True)
    run(root, out, args.dunya, args.ilk, args.kac)


if __name__ == "__main__":
    sys.exit(main())
