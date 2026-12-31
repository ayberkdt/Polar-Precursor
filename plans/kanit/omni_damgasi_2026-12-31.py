"""OMNI'nin damgası bazen ölçümden önce: ana havuzun kaç öngörü anında?

    python plans/kanit/omni_damgasi_2026-12-31.py <kök> <ana havuzun tasarımı>

OMNI rüzgarı yay şokuna vardığı anla damgalar. Rüzgarı Dünya'ya yakın bir uydu ölçtüyse kaydırma
süresi eksidir: ölçüm damgadan sonradır. Burada, her öngörü anından önceki bir saatin dakikalarında
o anda henüz ölçülmemiş olan var mı diye bakılır. Yoğunluk okunmaz.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT, DESIGN = Path(sys.argv[1]), Path(sys.argv[2])
MINUTE = pd.Timedelta(1, unit="min")
rows = pd.read_parquet(DESIGN, columns=["satellite", "t0_utc"]).drop_duplicates()
moments = pd.DatetimeIndex(rows["t0_utc"])
table, late = [], []
for year in range(2001, 2016):
    file = ROOT / f"data/raw/omni/yearly_min/omni_min{year}.asc"
    omni = pd.read_csv(file, sep=r"\s+", header=None, usecols=[4, 9])
    delay = omni[9].where(omni[9] < 999999).to_numpy(np.float64) / 60.0
    before_zero = delay < 0.0
    source = omni[4][before_zero].astype(int).value_counts()
    measured = np.arange(len(delay)) - delay
    mine = moments[moments.year == year]
    at = np.asarray((mine - pd.Timestamp(f"{year}-01-01", tz="UTC")) / MINUTE).astype(int)
    over = [measured[max(0, m - 60) : m] - m for m in at]
    found = [float(np.nanmax(x)) for x in over if np.any(x > 0.0)]
    late += found
    table.append(
        {
            "yıl": year,
            "eksi kaydırmalı dakika, %": round(
                100 * before_zero.sum() / np.isfinite(delay).sum(), 1
            ),
            "ortanca, dk": round(float(np.median(delay[before_zero])), 1),
            "en çok hangi uydu": source.index[0] if len(source) else "",
            "öngörü anı": len(mine),
            "son saatinde henüz ölçülmemiş dakika olan": len(found),
        }
    )
print(pd.DataFrame(table).to_string(index=False))
print("(uydu 60 Geotail, 51 Wind, 71 ACE)")
print(
    f"\n{len(moments)} öngörü anının {len(late)}'inde "
    f"(%{100 * len(late) / len(moments):.1f}). En geç ölçülen dakika öngörüden ortanca "
    f"{np.median(late):.1f}, yüzde 95'te {np.quantile(late, 0.95):.0f}, en çok {max(late):.0f} "
    "dakika sonra."
)
