"""Kyoto saatlik Dst'yi (kesin) HAPI'den indir; ana analizin 2006-2015 eksiği.

    PYTHONPATH=src .venv/Scripts/python.exe scripts/indir_dst.py 2006 2015

Pilot yalnız 2001-2005'i indirmişti. Hedef: data/raw/kyoto/hour_dst_final_<ilk>0101_<son+1>0101.csv
(en çok beş yıllık parçalar) ve yoksa hour_dst_final_info.json. İndirilen dosya okuyucudan geçer
ve saat sayısı takvimle karşılaştırılır; eksikse dosya bırakılmaz. Boyut ve SHA-256
plans/kanit/indirme_kaydi_<tarih>.txt dosyasına yazılır. Bilimsel kullanım serbest; kaynakçaya
Dst DOI 10.17593/14515-74000 girer (plans/02). Sunucu 29 Aralık 2026'da denendi: iki parça da
geliyor, kesin seri 2020 sonuna kadar.
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from indirme import ROOT, fetch, log, record, utf8_output

from space_environment.io.hapi import read_hapi_info
from space_environment.io.kyoto import read_kyoto_dst_hapi

OUT = ROOT / "data/raw/kyoto"
SERVER = "https://wdc.kugi.kyoto-u.ac.jp/hapi"
YEARS_PER_FILE = 5


def spans(first: int, last: int) -> list[tuple[int, int]]:
    """[ilk, son] yıllarını en çok beş yıllık parçalara böler."""
    return [
        (year, min(year + YEARS_PER_FILE - 1, last))
        for year in range(first, last + 1, YEARS_PER_FILE)
    ]


def missing_hours(path: Path, info: Path, first: int, last: int) -> pd.DatetimeIndex:
    """Dosyada olmayan ya da değeri boş saatler."""
    table = read_kyoto_dst_hapi(path, info)["dst_nt"].dropna()
    wanted = pd.date_range(f"{first}-01-01", f"{last + 1}-01-01", freq="h", tz="UTC")[:-1]
    return wanted.difference(pd.DatetimeIndex(table.index))


def _complete(info: Path, first: int, last: int, path: Path) -> None:
    gaps = missing_hours(path, info, first, last)
    if len(gaps):
        raise ValueError(f"{len(gaps)} saat eksik (ilki {gaps[0]:%Y-%m-%d %H} UT)")


def one_span(begin: int, end: int) -> bool:
    info = OUT / "hour_dst_final_info.json"
    target = OUT / f"hour_dst_final_{begin}0101_{end + 1}0101.csv"
    url = (
        f"{SERVER}/data?id=hour_dst_final"
        f"&start={begin}-01-01T00:00:00Z&stop={end + 1}-01-01T00:00:00Z"
    )
    if target.exists():
        try:
            _complete(info, begin, end, target)
        except ValueError as problem:
            log(f"{target.name}: diskteki eksik ({problem}); yeniden indiriliyor")
        else:
            print(f"{target.name}: var, eksik saat yok")
            return True
    try:
        fetch(url, target, check=lambda path: _complete(info, begin, end, path))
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
    log(f"# Kyoto Dst, {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    info = OUT / "hour_dst_final_info.json"
    if not info.exists():
        try:
            fetch(f"{SERVER}/info?id=hour_dst_final", info, check=read_hapi_info)
        except OSError as problem:
            log(f"{info.name}: HATA {problem}")
            return 1
    return 0 if all([one_span(*span) for span in spans(first, last)]) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
