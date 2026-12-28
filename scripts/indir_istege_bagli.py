"""Karşılaştırmaların isteğe bağlı girdilerini indir: JB2008 indeksleri ve W05 ısıtma arşivi.

    PYTHONPATH=src .venv/Scripts/python.exe scripts/indir_istege_bagli.py set heating

set      SOLFSMY.TXT ve DTCFILE.TXT (Space Environment Technologies, 2 MB)
heating  Heating_DeltaT.h5 (Weimer ve ark. 2023, Zenodo 7667515, yaklaşık 58 MB)

İnen dosya kendi okuyucusundan geçirilir; okunamazsa silinir. Boyut ve SHA-256
plans/kanit/indirme_kaydi_<tarih>.txt dosyasına yazılır. Koşullar: configs/veri_kaydi.toml.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

from indir_omni_yillik import download, log, sha256

from space_environment.io.set_jb2008 import read_dtcfile, read_solfsmy
from space_environment.io.weimer_heating import read_heating_deltat

RAW = Path(__file__).resolve().parents[1] / "data/raw"
SET = "https://sol.spacenvironment.net/JB2008/indices"
ZENODO = "https://zenodo.org/records/7667515/files"
FILES: dict[str, list[tuple[str, Path, Callable[[Path], object]]]] = {
    "set": [
        (f"{SET}/SOLFSMY.TXT", RAW / "set/SOLFSMY.TXT", read_solfsmy),
        (f"{SET}/DTCFILE.TXT", RAW / "set/DTCFILE.TXT", read_dtcfile),
    ],
    "heating": [
        (
            f"{ZENODO}/Heating_DeltaT.h5?download=1",
            RAW / "heating/Heating_DeltaT.h5",
            read_heating_deltat,
        )
    ],
}


def fetch(url: str, target: Path, read: Callable[[Path], object]) -> bool:
    """Bir dosya: varsa dokunma, yoksa indir ve oku."""
    if target.exists():
        print(f"var: {target.name}")
        return True
    target.parent.mkdir(parents=True, exist_ok=True)
    download(url, target)
    try:
        read(target)
    except (ValueError, OSError) as problem:
        target.unlink()
        log(f"{target.name}: okunamadı, silindi ({problem}); kaynak={url}")
        return False
    log(f"{target.name}: {target.stat().st_size} bayt, sha256={sha256(target)}, kaynak={url}")
    return True


def main(argv: list[str]) -> int:
    if not argv or any(name not in FILES for name in argv):
        print(__doc__)
        return 2
    log(f"# İsteğe bağlı girdiler, {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    return 0 if all([fetch(*entry) for name in argv for entry in FILES[name]]) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
