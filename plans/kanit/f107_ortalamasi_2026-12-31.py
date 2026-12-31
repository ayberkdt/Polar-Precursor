"""Sakin başvuru modeli 40 gün sonrasının güneş akısını biliyor; bu kutup kazancını oynatıyor mu?

    PYTHONPATH=src python plans/kanit/f107_ortalamasi_2026-12-31.py <kök> <results/kesif_…>

Hedef ve bütün yoğunluk girdileri ln(ölçülen / sakin NRLMSIS 2.1). NRLMSIS, F10.7'nin güne
ortalanmış 81 günlük ortalamasını ister: 40 günü gelecekte. Sürücü sütunları arasında bu ortalama
zaten yok (`15`, madde 5), ama başvuruda var (madde 6). Burada başvuru, t0'dan önceki 81 günün
ortalamasıyla yeniden kurulur, yani bir öngörücünün o gün hesaplayabileceğiyle; her geçişin
ortalaması aradaki fark kadar kayar, dört soru aynı satırlarla yeniden yanıtlanır. Yalnız pilotun
gördüğü 24 CHAMP kümesi; keşiftir.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from pymsis import msis

from polar_precursor.config import load_config
from polar_precursor.design.ladder import TARGET
from polar_precursor.experiment.inputs import Paths, read_storms
from polar_precursor.experiment.mechanism import reversed_design
from polar_precursor.experiment.questions import quick_answers
from polar_precursor.experiment.same_storms import _Rows
from space_environment.physics.space_weather import GfzIndexProvider

ROOT = Path(__file__).resolve().parents[2]
#: Kuşağın ortası; F10.7'ye duyarlık enlemle yavaş değişir.
LATITUDE = {"low": 0.0, "30-40": 35.0, "mid": 47.5, "55-63": 59.0, "polar": 80.0}


def solar(provider: GfzIndexProvider, days: pd.DatetimeIndex) -> pd.DataFrame:
    flux = provider._f107  # noqa: SLF001 - başvurunun kullandığı, patlamaları ayıklanmış seri
    rows = []
    for day in days:
        moment = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
        past = [flux.get(moment - timedelta(days=k)) for k in range(1, 82)]
        there = [v for v in past if v is not None]
        rows.append((provider.get(moment).f107, provider.get(moment).f107a, float(np.mean(there))))
    return pd.DataFrame(rows, index=days, columns=["f107", "centred", "trailing"])


def main(root: Path, run: Path) -> None:
    config, paths = load_config(ROOT / "configs/main.toml"), Paths(root)
    config = replace(config, storms=replace(config.storms, satellites=("CHAMP",)))
    storms = read_storms(run / "storms.csv")
    design, passes = (pd.read_parquet(run / f"{n}.parquet") for n in ("design", "passes"))
    provider = GfzIndexProvider.from_file(paths.gfz, geomagnetic="measured")
    middle = pd.DatetimeIndex(passes["mid_utc"])
    flux = solar(provider, middle.floor("D").unique()).reindex(middle.floor("D"))
    north = np.where(passes["hemisphere"].astype(str) == "south", -1.0, 1.0)
    latitude = passes["band"].astype(str).map(LATITUDE).to_numpy() * north
    hours = np.asarray((middle - middle.floor("D")) / pd.Timedelta(1, unit="h"))
    longitude = (15.0 * (passes["lst_mean_h"].to_numpy() - hours)) % 360.0
    altitude = passes["altitude_mean_m"].to_numpy() / 1000.0
    quiet = np.full((len(passes), 7), 4.0)
    ok = np.isfinite(altitude) & np.isfinite(longitude)
    times = middle.tz_localize(None).to_numpy()
    level = {}
    for name in ("centred", "trailing"):
        out = np.full(len(passes), np.nan)
        out[ok] = msis.calculate(
            times[ok], longitude[ok], latitude[ok], altitude[ok], flux["f107"].to_numpy()[ok],
            flux[name].to_numpy()[ok], quiet[ok], version="2.1", geomagnetic_activity=-1,
        )[:, 0]  # fmt: skip
        level[name] = np.log(out)
    moved = level["centred"] - level["trailing"]  # ln(ölçülen / başvuru) bu kadar değişir
    per_storm = pd.Series(moved).groupby(passes["storm_row"].to_numpy())
    print(
        f"F10.7'nin iki ortalaması arasındaki fark: ortanca |fark| "
        f"{(flux['centred'] - flux['trailing']).abs().median():.1f} sfu, en çok "
        f"{(flux['centred'] - flux['trailing']).abs().max():.1f}"
    )
    print(
        f"ln yoğunluk oranındaki kayma: ortanca |kayma| {np.nanmedian(np.abs(moved)):.3f}, en çok "
        f"{np.nanmax(np.abs(moved)):.3f}; bir fırtınanın içinde oynaması (standart sapma) ortanca "
        f"{per_storm.std().median():.4f}, en çok {per_storm.std().max():.4f}\n"
    )
    turned = reversed_design(design, passes, storms, config)
    there, back = _Rows.read(design, passes), _Rows.read(turned, passes)
    measured = passes["target_mean"].to_numpy(np.float64)
    for name, means in (
        ("81 gün, ortalanmış (kayıtlı)", measured),
        ("önceki 81 gün", measured + moved),
    ):
        rows = there.with_means(means)
        answers, _ = quick_answers(rows, back.with_means(means), config)
        cells = " | ".join(
            f"{answers['question'].iloc[k][:1]}: {100 * answers['value'].iloc[k]:+.1f} "
            f"[{100 * answers['ci_low'].iloc[k]:+.1f}, {100 * answers['ci_high'].iloc[k]:+.1f}]"
            for k in (0, 1, 2, 4)
        )
        print(f"{name:30s} hedefin yayılımı {rows[TARGET].std():.3f} | {cells}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
