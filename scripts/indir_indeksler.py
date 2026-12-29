"""Küçük zorunlu girdiler: GFZ indeksleri ve Richardson-Cane fırtına listesi.

    PYTHONPATH=src .venv/Scripts/python.exe scripts/indir_indeksler.py

data/raw/gfz/Kp_ap_Ap_SN_F107_since_1932.txt ve Hp30_ap30_complete_series.txt GFZ'den iner
(her gün uzayan dosyalar; CC BY 4.0). data/raw/catalog/icmetable2.xlsx depodaki kopyadan gelir
(sürüm 5.1, doi 10.7910/DVN/C2MHTH, CC0): liste zamanla değişir, kayıtlı analiz bu sürümle yapılır.
Diskteki dosyaya dokunulmaz.
"""

from __future__ import annotations

import shutil
import sys
from datetime import datetime, timezone

from indirme import ROOT, fetch, log, record, sha256, utf8_output

from space_environment.io.gfz import read_gfz_daily, read_gfz_hpo

RAW = ROOT / "data/raw"
GFZ = "https://kp.gfz.de/app/files"
FILES = {
    "Kp_ap_Ap_SN_F107_since_1932.txt": read_gfz_daily,
    "Hp30_ap30_complete_series.txt": read_gfz_hpo,
}
STORM_LIST = ROOT / "tests/fixtures/richardson_cane_icmetable2.xlsx"
STORM_LIST_SHA256 = "e5e5c0d099735ec9c38dab81dbe6ce4ff224bd400195efd8d721376d58e58669"


def indices() -> bool:
    done = True
    for name, read in FILES.items():
        target, url = RAW / "gfz" / name, f"{GFZ}/{name}"
        if target.exists():
            print(f"var: {name}")
            continue
        try:
            fetch(url, target, check=read)
        except OSError as problem:
            log(f"{name}: HATA {problem}. Tarayıcıdan indirip data/raw/gfz altına koyabilirsin.")
            done = False
        else:
            record(target, url)
    return done


def storm_list() -> bool:
    target = RAW / "catalog/icmetable2.xlsx"
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(STORM_LIST, target)
    same = sha256(target) == STORM_LIST_SHA256
    print(f"{target.name}: " + ("sürüm 5.1" if same else "UYARI, kayıtlı sürüm (5.1) değil"))
    return same


def main() -> int:
    utf8_output()
    log(f"# İndeksler, {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    return 0 if all([indices(), storm_list()]) else 1


if __name__ == "__main__":
    sys.exit(main())
