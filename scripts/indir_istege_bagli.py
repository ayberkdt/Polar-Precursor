"""Karşılaştırmaların isteğe bağlı girdilerini indir: JB2008 indeksleri ve W05 ısıtma arşivi.

    PYTHONPATH=src .venv/Scripts/python.exe scripts/indir_istege_bagli.py set heating

set      SOLFSMY.TXT ve DTCFILE.TXT (Space Environment Technologies, 2 MB; her gün yenilenir)
heating  Heating_DeltaT.h5 (Weimer ve ark. 2023, Zenodo 7667515, 58 MB)

Diskteki dosyaya dokunulmaz. İnen dosya kendi okuyucusundan geçirilir; okunamazsa bırakılmaz.
Zenodo'nun yayımladığı MD5 de karşılaştırılır. Boyut ve SHA-256 plans/kanit/
indirme_kaydi_<tarih>.txt dosyasına yazılır. Koşullar: configs/veri_kaydi.toml.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from indirme import ROOT, fetch, log, record, utf8_output

from space_environment.io.set_jb2008 import read_dtcfile, read_solfsmy
from space_environment.io.weimer_heating import read_heating_deltat

RAW = ROOT / "data/raw"
SET = "https://sol.spacenvironment.net/JB2008/indices"
ZENODO = "https://zenodo.org/records/7667515/files"


@dataclass(frozen=True, slots=True)
class Item:
    url: str
    path: str
    read: Callable[[Path], object]
    md5: str | None = None


FILES: dict[str, list[Item]] = {
    "set": [
        Item(f"{SET}/SOLFSMY.TXT", "set/SOLFSMY.TXT", read_solfsmy),
        Item(f"{SET}/DTCFILE.TXT", "set/DTCFILE.TXT", read_dtcfile),
    ],
    "heating": [
        Item(
            f"{ZENODO}/Heating_DeltaT.h5?download=1",
            "heating/Heating_DeltaT.h5",
            read_heating_deltat,
            md5="7fdd21f0ec2573a0df5b7e5389b7ad73",  # Zenodo sayfası, 29 Aralık 2026
        )
    ],
}


def get(item: Item) -> bool:
    """Bir dosya: varsa dokunma, yoksa indir ve oku."""
    target = RAW / item.path
    if target.exists():
        print(f"var: {target.name}")
        return True
    try:
        fetch(item.url, target, check=item.read, md5=item.md5)
    except OSError as problem:
        log(f"{target.name}: HATA {problem}")
        return False
    record(target, item.url)
    return True


def main(argv: list[str]) -> int:
    utf8_output()
    if not argv or any(name not in FILES for name in argv):
        print(__doc__)
        return 2
    log(f"# İsteğe bağlı girdiler, {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    return 0 if all([get(item) for name in argv for item in FILES[name]]) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
