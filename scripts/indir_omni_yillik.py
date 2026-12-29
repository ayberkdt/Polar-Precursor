"""OMNI HRO 1 dakikalık yıllık ASCII dosyalarını indir (NASA SPDF).

    PYTHONPATH=src .venv/Scripts/python.exe scripts/indir_omni_yillik.py 2001 2015

Hedef: data/raw/omni/yearly_min/omni_min<YYYY>.asc (yaklaşık 158 MB/yıl, plans/02). Diskteki
tam bir yıla dokunulmaz, sunucudaki değişmiş olsa bile: kayıtlı analizin girdisi durduğu yerde
değişmesin. Yarım kalan indirme aynı komutla sürer. Her dosyanın boyutu ve SHA-256'sı
plans/kanit/indirme_kaydi_<tarih>.txt dosyasına eklenir.
"""

from __future__ import annotations

import calendar
import sys
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

from indirme import ROOT, fetch, log, record, remote_size, utf8_output

OUT = ROOT / "data/raw/omni/yearly_min"
BASE = "https://spdf.gsfc.nasa.gov/pub/data/omni/high_res_omni/omni_min{year}.asc"


def whole_year(year: int) -> Callable[[Path], None]:
    """Dosya o yılın her dakikası için bir satır taşıyor mu? Taşımıyorsa ValueError."""
    days = 366 if calendar.isleap(year) else 365
    minutes = days * 1440

    def check(path: Path) -> None:
        size = path.stat().st_size
        with path.open("rb") as handle:
            line = handle.readline()
            if not line or size != len(line) * minutes:
                raise ValueError(
                    f"{minutes} eşit satır beklenir; {size} bayt, ilk satır {len(line)}"
                )
            handle.seek(size - len(line))
            last = handle.readline()
        for text, expected in ((line, [year, 1, 0, 0]), (last, [year, days, 23, 59])):
            if [int(word) for word in text.split()[:4]] != expected:
                raise ValueError(f"satır {expected} zamanını taşımalı: {text[:16]!r}")

    return check


def one_year(year: int) -> bool:
    url, target = BASE.format(year=year), OUT / f"omni_min{year}.asc"
    if target.exists():
        try:
            whole_year(year)(target)
        except ValueError as problem:
            log(f"{target.name}: diskteki eksik ({problem}); yeniden indiriliyor")
        else:
            offered = remote_size(url)
            note = "" if offered in (None, target.stat().st_size) else "; sunucudaki başka boyutta"
            print(f"{target.name}: var ve tam{note}")
            return True
    try:
        fetch(url, target, check=whole_year(year), size=remote_size(url))
    except OSError as problem:
        log(f"{target.name}: HATA {problem}")
        return False
    record(target, url)
    return True


def main(argv: list[str]) -> int:
    utf8_output()
    if len(argv) != 2:
        print(__doc__)
        return 2
    first, last = int(argv[0]), int(argv[1])
    log(f"# OMNI yıllık 1 dk indirme, {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    failed = [year for year in range(first, last + 1) if not one_year(year)]
    if failed:
        print(f"inmeyen yıllar: {failed}; aynı komutu yeniden çalıştır")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
