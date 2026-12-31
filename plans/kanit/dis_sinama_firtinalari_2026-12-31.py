"""Dış sınamaya kaç fırtına düşüyor, güneş akısı eskilerininkine benziyor mu? Yoğunluk okunmaz.

    PYTHONPATH=src python plans/kanit/dis_sinama_firtinalari_2026-12-31.py <icmetable2.xlsx>
        [<Kp_ap_Ap_SN_F107_since_1932.txt>]

Kümeler katalogdaki kuralla: pencereler 57 saatten yakınsa tek küme. Şiddet burada listenin Dst'si;
analizinki SYM-H'den gelir, bu yüzden havuzdaki sayı birkaç küme oynayabilir. Havuz ayrıca yoğunluk
dosyası, geçerli kayıt ve sürücü ister (configs/main.toml). GFZ dosyası verilirse fırtına
başlarındaki F10.7, GRACE-A'nın ana havuzdaki yıllarıyla karşılaştırılır.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from polar_precursor.config import load_config
from polar_precursor.experiment.dataset import storm_days
from space_environment.analysis.catalog import read_richardson_cane
from space_environment.physics.space_weather import GfzIndexProvider

REPO = Path(__file__).resolve().parents[2]
PERIODS = (("ana analiz", "2001-01-01", "2015-12-31"), ("dış sınama", "2021-01-01", "2026-04-30"))


def clusters(path: Path, begin: str, end: str) -> pd.DataFrame:
    """Kümeler: başlangıç, son, en düşük Dst, içindeki ICME sayısı."""
    gap = pd.Timedelta(load_config(REPO / "configs/main.toml").cv.buffer_h, unit="h")
    first, last = pd.Timestamp(begin, tz="UTC"), pd.Timestamp(f"{end}T23:59", tz="UTC")
    listed = read_richardson_cane(path).between(first.year, last.year)
    events = sorted(listed, key=lambda event: event.disturbance_utc)
    rows: list[dict] = []
    for k, event in enumerate(events):
        start = pd.Timestamp(event.disturbance_utc)
        stop = pd.Timestamp(event.icme_end_utc) + pd.Timedelta(24, unit="h")
        if k + 1 < len(events):
            stop = min(stop, pd.Timestamp(events[k + 1].disturbance_utc))
        if not first <= start <= last:
            continue
        dst = float("nan") if event.dst_nt is None else event.dst_nt
        if rows and start <= rows[-1]["son"] + gap:
            one = rows[-1]
            one["son"], one["icme"] = max(one["son"], stop), one["icme"] + 1
            one["dst"] = min((d for d in (one["dst"], dst) if d == d), default=float("nan"))
        else:
            rows.append({"baş": start, "son": stop, "dst": dst, "icme": 1})
    return pd.DataFrame(rows)


def flux(path: Path, gfz: Path) -> None:
    """Önceki günün F10.7'si ve 81 günlük ortalaması, modellerin gördüğü gibi (sfu)."""
    records = GfzIndexProvider.from_file(gfz, geomagnetic="measured").table.records
    daily = pd.Series({pd.Timestamp(r.day): r.f107_obs_sfu for r in records}, dtype=float)
    print("\nFırtına başlarında F10.7, önceki gün ve 81 günlük ortalama (Dst <= -50):")
    for name, begin, end in (
        ("GRACE-A 2002-2006", "2002-04-01", "2006-12-31"),
        ("GRACE-A 2010-2015", "2010-01-01", "2015-12-31"),
        ("GRACE-FO", *PERIODS[1][1:]),
    ):
        table = clusters(path, begin, end)
        starts = pd.DatetimeIndex(table.loc[table["dst"] <= -50, "baş"]).floor("D")
        before = daily.reindex(starts - pd.Timedelta(1, unit="D"))
        around = pd.Timedelta(40, unit="D")
        mean = [daily[day - around : day + around].mean() for day in starts]
        print(f"  {name}: ortanca {before.median():.0f}, en çok {before.max():.0f}; "
              f"81 günlük en çok {max(mean):.0f}")  # fmt: skip


def main() -> int:
    path = Path(sys.argv[1])
    for name, begin, end in PERIODS:
        table = clusters(path, begin, end)
        counts = {limit: int((table["dst"] <= limit).sum()) for limit in (-50, -100, -200)}
        moderate = table[table["dst"] <= -50]
        six = pd.Timedelta(6, unit="h")  # ilk öngörüler başlangıçtan altı saat geriye bakar
        days = {d for row in moderate.itertuples() for d in storm_days(row.baş - six, row.son)}
        print(f"{name} ({begin} - {end}): {table['icme'].sum()} ICME, {len(table)} küme; "
              + ", ".join(f"Dst <= {k}: {n}" for k, n in counts.items())
              + f"; bu kümelerin günleri: {len(days)}")  # fmt: skip
    print("\nDış sınamanın en güçlü on kümesi (listenin Dst'si, nT):")
    for row in table.nsmallest(10, "dst").itertuples():
        print(f"  {row.baş:%Y-%m-%d}  {row.dst:5.0f}  {row.icme} ICME")
    print("\nYıl başına, Dst <= -50:")
    print(" ", moderate["baş"].dt.year.value_counts().sort_index().to_dict())
    if len(sys.argv) > 2:
        flux(path, Path(sys.argv[2]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
