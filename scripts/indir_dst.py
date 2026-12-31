"""Kyoto saatlik Dst'yi HAPI'den indir: ana analizin 2006-2015 eksiği, dış sınamanın 2021-2026'sı.

    PYTHONPATH=src .venv/Scripts/python.exe scripts/indir_dst.py 2006 2015
    PYTHONPATH=src .venv/Scripts/python.exe scripts/indir_dst.py 2021 2026

Kesin seri (hour_dst_final) 2020 sonunda bitiyor; sonraki yıllar için "eldeki en iyi" seri
(hour_dst) iner: geçici, ardından anlık değerler. İçinde bulunulan yıl ayın birine kadar istenir.
Hedef: data/raw/kyoto/<seri>_<ilk gün>_<son günün ertesi>.csv (en çok beş yıllık parçalar) ve yoksa
<seri>_info.json.

İndirilen dosya okuyucudan geçer ve saatleri takvimle karşılaştırılır. Kesin seride tek saat eksikse
dosya bırakılmaz. Öteki seride saatlerin yüzde birine kadarı boş olabilir; kaç saatin boş olduğu
yazılır. Boyut ve SHA-256 plans/kanit/indirme_kaydi_<tarih>.txt dosyasına yazılır. Bilimsel kullanım
serbest; kaynakçaya Dst DOI 10.17593/14515-74000 girer (plans/02). Kesin seri 29 Aralık 2026'da
sunucudan denendi; öteki serinin yalnız adı sunucunun listesinden doğrulandı.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from indirme import ROOT, fetch, log, record, utf8_output

from polar_precursor.experiment.inputs import DST_FINAL_UNTIL, DST_HOLES
from space_environment.io.hapi import read_hapi_info
from space_environment.io.kyoto import read_kyoto_dst_hapi

OUT = ROOT / "data/raw/kyoto"
SERVER = "https://wdc.kugi.kyoto-u.ac.jp/hapi"
YEARS_PER_FILE = 5
FINAL, BEST = "hour_dst_final", "hour_dst"
ALLOWED = {FINAL: 0.0, BEST: DST_HOLES}  # boş olabilecek saatlerin payı


@dataclass(frozen=True, slots=True)
class Piece:
    """Bir serinin bir dosyası: [begin, stop) günleri."""

    series: str
    begin: pd.Timestamp
    stop: pd.Timestamp

    @property
    def target(self) -> Path:
        return OUT / f"{self.series}_{self.begin:%Y%m%d}_{self.stop:%Y%m%d}.csv"

    @property
    def info(self) -> Path:
        return OUT / f"{self.series}_info.json"

    @property
    def url(self) -> str:
        start, stop = (f"{t:%Y-%m-%dT%H:%M:%SZ}" for t in (self.begin, self.stop))
        return f"{SERVER}/data?id={self.series}&start={start}&stop={stop}"


def pieces(first: int, last: int, today: pd.Timestamp) -> list[Piece]:
    """[ilk, son] yılları; seriler ayrı, bir dosyada en çok beş yıl, gelecek istenmez."""
    this_month = today.normalize().replace(day=1)
    out = []
    for series, a, b in (
        (FINAL, first, min(last, DST_FINAL_UNTIL)),
        (BEST, max(first, DST_FINAL_UNTIL + 1), last),
    ):
        for year in range(a, b + 1, YEARS_PER_FILE):
            begin = pd.Timestamp(f"{year}-01-01", tz="UTC")
            end = pd.Timestamp(f"{min(year + YEARS_PER_FILE, b + 1)}-01-01", tz="UTC")
            if begin < this_month:
                out.append(Piece(series, begin, min(end, this_month)))
    return out


def missing_hours(path: Path, info: Path, begin: str, stop: str) -> pd.DatetimeIndex:
    """[begin, stop) aralığının dosyada olmayan ya da değeri boş saatleri."""
    table = read_kyoto_dst_hapi(path, info)["dst_nt"].dropna()
    wanted = pd.date_range(begin, stop, freq="h", tz="UTC", inclusive="left")
    return wanted.difference(pd.DatetimeIndex(table.index))


def _complete(piece: Piece, path: Path) -> str:
    """Eksik saatleri anlatır; seriye tanınan paydan çoksa ValueError."""
    gaps = missing_hours(path, piece.info, f"{piece.begin:%Y-%m-%d}", f"{piece.stop:%Y-%m-%d}")
    if not len(gaps):
        return "eksik saat yok"
    said = f"{len(gaps)} saat eksik (ilki {gaps[0]:%Y-%m-%d %H} UT)"
    if len(gaps) > ALLOWED[piece.series] * ((piece.stop - piece.begin) / pd.Timedelta(1, unit="h")):
        raise ValueError(said)
    return f"{said}; geçici değerlerde olağan"


def one_piece(piece: Piece) -> bool:
    target = piece.target
    if not piece.info.exists():
        try:
            fetch(f"{SERVER}/info?id={piece.series}", piece.info, check=read_hapi_info)
        except OSError as problem:
            log(f"{piece.info.name}: HATA {problem}")
            return False
    if target.exists():
        try:
            print(f"{target.name}: var, {_complete(piece, target)}")
            return True
        except ValueError as problem:
            log(f"{target.name}: diskteki eksik ({problem}); yeniden indiriliyor")
    try:
        fetch(piece.url, target, check=lambda path: _complete(piece, path))
    except OSError as problem:
        log(f"{target.name}: HATA {problem}")
        return False
    print(f"{target.name}: {_complete(piece, target)}")
    record(target, piece.url)
    return True


def main(argv: list[str]) -> int:
    utf8_output()
    if len(argv) != 2:
        print(__doc__)
        return 2
    now = pd.Timestamp(datetime.now(timezone.utc))
    log(f"# Kyoto Dst, {now.isoformat(timespec='seconds')}")
    return 0 if all([one_piece(p) for p in pieces(int(argv[0]), int(argv[1]), now)]) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
