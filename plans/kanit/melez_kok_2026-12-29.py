"""Ana analize en yakın deneme alanı, GRACE-A dosyaları elde yokken: gerçek 2001-2005, iki uydu.

    PYTHONPATH=src python plans/kanit/melez_kok_2026-12-29.py <kök> <yeni kök>

Güneş rüzgarı, indeksler ve fırtına listesi gerçek. CHAMP'ın eldeki günleri gerçek dosyalar. Ekim
indirme kaydındaki öteki günler (GRACE-A'nın hepsi) benzetilmiş yörünge: daire; gerçek eğim, periyot
ve yerel saat kayması. Yazılan dosyalarda yoğunluk yerine sabit 1e-12 var: burada yalnız uydurma
yoğunluklu deneme koşulabilir (`kor_dunyalar.py --son 2005`), gerçek analiz değil.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from polar_precursor import twin
from polar_precursor.experiment.dataset import FILE_PREFIX, daily_files, read_dns_acc_cdf
from polar_precursor.experiment.inputs import Paths

ROOT = Path(__file__).resolve().parents[2]
RECORD = ROOT / "plans/kanit/indirme_kaydi_2026-10-06.txt"
CADENCE_S = 30
LAST_YEAR = 2005


def ascending_local_time(track: pd.DataFrame) -> float:
    """Yerel saat, ekvatorun kuzeye geçildiği yerde; günün ilk geçişi."""
    latitude = track["latitude_deg"].to_numpy()
    k = np.flatnonzero((latitude[:-1] < 0.0) & (latitude[1:] >= 0.0))[0]
    return float(track["local_solar_time_h"].iloc[k])


def main(source: Path, target: Path) -> int:
    old, new = Paths(source), Paths(target)
    for folder in old.raw.iterdir():
        if folder.name != "density":
            (new.raw / folder.name).parent.mkdir(parents=True, exist_ok=True)
            (new.raw / folder.name).symlink_to(folder.resolve())
    new.derived.mkdir(parents=True, exist_ok=True)
    (new.derived / "omni_min").symlink_to((old.derived / "omni_min").resolve())

    rng = np.random.default_rng(29)
    lines = RECORD.read_text(encoding="utf-8").splitlines()
    record = "\n".join(line for line in lines if "HTTP 404" not in line)  # arşivde olmayan günler
    for satellite in ("CHAMP", "GRACE-A"):
        prefix, present = FILE_PREFIX[satellite], daily_files(old.density(satellite), satellite)
        stamps = sorted(set(re.findall(rf"{prefix}(\d{{8}})T", record)))
        days = [pd.Timestamp(s, tz="UTC") for s in stamps if int(s[:4]) <= LAST_YEAR]
        inclination, altitude, period, drift, start = twin._ORBITS[satellite]
        if present:  # benzetilmiş günler gerçeğin yerel saatinde sürsün
            stamp = sorted(present)[len(present) // 2]
            day = pd.Timestamp(stamp, tz="UTC")
            real = ascending_local_time(read_dns_acc_cdf(present[stamp]))
            since = (day - pd.Timestamp("2001-01-01", tz="UTC")).days
            start = (real - drift * since) % 24.0
        twin._ORBITS[satellite] = (inclination, altitude, period, drift, start)
        sub = twin._PRODUCT[satellite][1]
        counts = {"gerçek": 0, "benzetilmiş": 0}
        for day in days:
            stamp = f"{day:%Y%m%d}"
            folder = new.density(satellite)
            folder = folder / f"{day:%Y}" if "{year}" in sub else folder
            folder.mkdir(parents=True, exist_ok=True)
            name = folder / f"{prefix}{stamp}T000000_{stamp}T235959_0001.cdf"
            if stamp in present:
                name.symlink_to(Path(present[stamp]).resolve())
                counts["gerçek"] += 1
                continue
            times = pd.date_range(day, periods=86400 // CADENCE_S, freq=f"{CADENCE_S}s")
            flag = np.zeros(len(times), dtype=np.int8)
            if rng.random() < 0.15:
                begin = int(rng.integers(0, len(times) - 1))
                flag[begin : begin + int(rng.integers(600, 2400) // CADENCE_S)] = 1
            twin._write_cdf(
                name, satellite, twin.orbit(satellite, times), np.full(len(times), 1e-12), flag
            )
            counts["benzetilmiş"] += 1
        print(satellite, counts, f"başlangıç yerel saati {start:.1f}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), Path(sys.argv[2])))
