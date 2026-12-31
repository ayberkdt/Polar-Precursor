"""Fırtına pencerelerini kapsayan günlük yoğunluk dosyalarını indir (ESA Swarm DISS).

    PYTHONPATH=src .venv/Scripts/python.exe scripts/indir_champ_pencereleri.py 2001 2010
        [--satellite CHAMP|GRACE-A|GRACE-B|GRACE-FO] [--dry-run] [--denetle]

Adımlar: data/raw/omni/yearly_min/omni_min<YYYY>.asc dosyalarından (önce
scripts/indir_omni_yillik.py) ve Richardson-Cane listesinden fırtına tablosu kurulur
(space_environment.analysis.catalog.build_storm_catalog); her satır için
[rahatsızlık − 6 sa, pencere sonu] aralığındaki günler listelenir; ESA'nın dizin listesinde olup
diskte olmayan günlük dosyalar girişsiz indirilir (plans/01).

Hedef: data/raw/density/<uydu>/<YYYY>/<önek><gün>T000000_<gün>T235959_<sürüm>.cdf. Listede
olmayan gün için ürün yoktur; kayda "yok" yazılır, hata sayılmaz. Diskteki dosyanın boyutu
sunucudakiyle aynı değilse dosya yarımdır ve yeniden iner. Sunucuda yeni bir sürüm varsa yalnız
haber verilir: kayıtlı analizin girdisi durduğu yerde değişmez.

--dry-run  Ne ineceğini söyler.   --denetle  Diskteki dosyaları sunucunun listesiyle karşılaştırır.
Fırtına tablosu data/derived/firtina_tablosu_<ilk>_<son>.csv olarak, her indirmenin
SHA-256'sı plans/kanit/indirme_kaydi_<tarih>.txt dosyasına yazılır.
"""

from __future__ import annotations

import argparse
import sys
import time
import urllib.error
import urllib.parse
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from indirme import ROOT, fetch, log, read_json, record, utf8_output

from space_environment.analysis.catalog import build_storm_catalog, read_richardson_cane
from space_environment.io.omni import read_omni_hro

OMNI_DIR = ROOT / "data/raw/omni/yearly_min"
RC = ROOT / "data/raw/catalog/icmetable2.xlsx"
DENSITY = ROOT / "data/raw/density"
SATELLITES: dict[str, tuple[str, str]] = {  # uydu -> (dosya öneki, uzak dizin; {year} yıl)
    "CHAMP": ("CH_OPER_DNS_ACC_2__", "swarm/Multimission/CHAMP/DNS"),
    "GRACE-A": ("GR_OPER_DNS1ACC_2__", "swarm/Multimission/GRACE/DNS/Sat_1/{year}"),
    "GRACE-B": ("GR_OPER_DNS2ACC_2__", "swarm/Multimission/GRACE/DNS/Sat_2/{year}"),
    # Dış sınama (plans/22). 30 Aralık 2026'da liste: 2018 - 30 Nisan 2026, hep 0003 sürümü.
    "GRACE-FO": ("GF_OPER_DNS1ACC_2__", "swarm/Multimission/GRACE-FO/DNS/Sat_1/{year}"),
}
DERIVED = ROOT / "data/derived"
ESA = "https://swarm-diss.eo.esa.int/"
PAGE = 2000  # listenin bir sayfası; CHAMP'ın 3500 günü tek dizinde
PRE_HOURS = 6.0
EXPECTED_BYTES = 563_686  # CHAMP; GRACE-A 563 699 (1279 dosyanın hepsinde), GRACE-FO 563 705
_CDF_STARTS = (b"\xcd\xf3\x00\x01\x00\x00\xff\xff", b"\xcd\xf3\x00\x01\xcc\xcc\x00\x01")


@dataclass(frozen=True, slots=True)
class Offer:
    """Sunucudaki bir günlük dosya; boyutu bilinmiyorsa None."""

    name: str
    size: int | None


def file_name(satellite: str, day: pd.Timestamp, version: str = "0001") -> str:
    stamp = day.strftime("%Y%m%d")
    return f"{SATELLITES[satellite][0]}{stamp}T000000_{stamp}T235959_{version}.cdf"


def on_disk(satellite: str) -> dict[str, Path]:
    """Gün (YYYYMMDD) -> diskteki dosya; birden çok sürüm varsa sonuncusu."""
    prefix = SATELLITES[satellite][0]
    found = sorted((DENSITY / satellite).rglob(f"{prefix}*.cdf"))
    return {path.name[len(prefix) : len(prefix) + 8]: path for path in found}


def folder_of(satellite: str, year: int) -> str:
    return SATELLITES[satellite][1].format(year=year)


def listing(satellite: str, folder: str) -> dict[str, Offer]:
    """Sunucunun dizin listesi: gün -> son sürümün adı ve boyutu."""
    prefix = SATELLITES[satellite][0]
    found: dict[str, Offer] = {}
    position = 0
    while True:
        query = {"do": "list", "maxfiles": PAGE, "pos": position, "file": folder}
        page = read_json(f"{ESA}?{urllib.parse.urlencode(query)}")
        entries = page.get("results") or []
        for entry in entries:
            name = str(entry["name"])
            day = name[len(prefix) : len(prefix) + 8]
            if not name.startswith(f"{prefix}{day}T000000_{day}T235959_"):
                continue
            if day not in found or name > found[day].name:
                found[day] = Offer(name, int(entry["size"]))
        if len(entries) < PAGE:
            return found
        position += len(entries)


def is_cdf(path: Path) -> None:
    """CDF 3 dosyası mı? Sunucu bir hata sayfasını da 200 ile gönderebilir."""
    with path.open("rb") as handle:
        start = handle.read(8)
    if start not in _CDF_STARTS:
        raise ValueError(f"CDF değil, ilk baytlar {start!r}")


def download_day(satellite: str, day: pd.Timestamp, offer: Offer) -> str:
    """'ok', 'yok' ya da hatanın kendisi."""
    remote = f"{folder_of(satellite, day.year)}/{offer.name}"
    url = f"{ESA}?do=download&file={urllib.parse.quote(remote, safe='')}"
    target = DENSITY / satellite / f"{day.year}" / offer.name
    try:
        fetch(url, target, check=is_cdf, size=offer.size)
    except urllib.error.HTTPError as problem:
        return "yok" if problem.code == 404 else f"HTTP {problem.code}"
    except OSError as problem:
        return str(problem)
    record(target, "ESA Swarm DISS")
    return "ok"


def storm_days(first: int, last: int) -> list[pd.Timestamp]:
    """Fırtına pencerelerinin değdiği günler; tablo da yazılır."""
    started = time.perf_counter()
    omni = pd.concat(
        [
            read_omni_hro(OMNI_DIR / f"omni_min{y}.asc", cadence="1min")
            for y in range(first, last + 1)
        ]
    )
    print(f"OMNI {first}-{last}: {len(omni)} dakika, {time.perf_counter() - started:.0f} s")
    icmes = read_richardson_cane(RC).between(first, last)
    storms = build_storm_catalog(icmes, omni, cluster_gap_h=57.0)  # = ÇD tamponu (configs)
    DERIVED.mkdir(parents=True, exist_ok=True)
    table_path = DERIVED / f"firtina_tablosu_{first}_{last}.csv"
    storms.to_csv(table_path, index=True)
    classified = storms[storms["intensity"].notna()]
    print(
        f"fırtına tablosu: {len(storms)} ICME, sınıflı {len(classified)}; "
        f"sınıflar {classified['intensity'].value_counts().to_dict()}; yazıldı {table_path.name}"
    )
    days: set[pd.Timestamp] = set()
    for _, storm in storms.iterrows():
        start = pd.Timestamp(storm["disturbance_utc"]) - pd.Timedelta(PRE_HOURS, unit="h")
        end = pd.Timestamp(storm["window_end_utc"])
        days.update(pd.date_range(start.floor("D"), end.floor("D"), freq="D"))
    return sorted(days)


def offers_for(satellite: str, days: list[pd.Timestamp]) -> dict[str, Offer]:
    """İstenen günlerden sunucuda olanlar. Liste alınamazsa adlar tahmin edilir."""
    out: dict[str, Offer] = {}
    silent = False
    for folder in sorted({folder_of(satellite, day.year) for day in days}):
        mine = [day for day in days if folder_of(satellite, day.year) == folder]
        listed = {f"{d:%Y%m%d}": Offer(file_name(satellite, d), None) for d in mine}
        if not silent:
            try:
                listed = listing(satellite, folder)
            except OSError as problem:
                print(f"dizin listesi alınamadı ({problem}); dosya adları tahmin ediliyor")
                silent = True
        out |= {f"{d:%Y%m%d}": listed[f"{d:%Y%m%d}"] for d in mine if f"{d:%Y%m%d}" in listed}
    return out


def main(argv: list[str]) -> int:
    utf8_output()
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("ilk", type=int)
    parser.add_argument("son", type=int)
    parser.add_argument("--satellite", choices=tuple(SATELLITES), default="CHAMP")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--denetle", action="store_true")
    args = parser.parse_args(argv)
    satellite, first, last = args.satellite, args.ilk, args.son
    absent = [y for y in range(first, last + 1) if not (OMNI_DIR / f"omni_min{y}.asc").exists()]
    if absent:
        print(f"OMNI yıllık dosyaları eksik: {absent}; önce scripts/indir_omni_yillik.py")
        return 1
    days = storm_days(first, last)
    offered, have = offers_for(satellite, days), on_disk(satellite)
    broken, newer, todo, none = [], [], [], []
    for day in days:
        stamp = f"{day:%Y%m%d}"
        offer, path = offered.get(stamp), have.get(stamp)
        if path is None:
            (todo if offer else none).append(day)
        elif offer is not None and offer.name != path.name:
            newer.append(day)
        elif offer is not None and offer.size not in (None, path.stat().st_size):
            broken.append(day)
    ready = len(days) - len(todo) - len(none) - len(broken)
    print(
        f"{satellite} pencere günleri: {len(days)} ({days[0]:%Y-%m-%d} .. {days[-1]:%Y-%m-%d}); "
        f"diskte tam {ready}, yarım {len(broken)}, indirilecek {len(todo)} "
        f"(~{(len(todo) + len(broken)) * EXPECTED_BYTES / 1e6:.0f} MB), ürün yok {len(none)}"
    )
    for day in broken:
        print(f"  yarım: {have[f'{day:%Y%m%d}'].name}")
    if newer:
        print(f"  sunucuda yeni sürümü olan {len(newer)} gün var; diskteki sürüm korunuyor")
    if args.dry_run or args.denetle:
        return 1 if args.denetle and (broken or todo) else 0
    log(
        f"# {satellite} pencere günleri {first}-{last}, "
        f"{datetime.now(timezone.utc).isoformat(timespec='seconds')}; {len(todo + broken)} gün"
    )
    for day in none:
        log(f"{file_name(satellite, day)}: yok (sunucunun listesinde değil)")
    started = time.perf_counter()
    counts = {"ok": 0, "yok": len(none), "hata": 0}
    queue = sorted(todo + broken)
    for i, day in enumerate(queue, start=1):
        offer = offered[f"{day:%Y%m%d}"]
        status = download_day(satellite, day, offer)
        if status == "yok":
            log(f"{offer.name}: yok (HTTP 404)")
        elif status != "ok":
            log(f"{offer.name}: HATA {status}")
        counts[status if status in counts else "hata"] += 1
        if i % 25 == 0:
            print(f"  {i}/{len(queue)} ... {counts}", flush=True)
    log(
        f"# bitti: indirildi {counts['ok']}, yok {counts['yok']}, hata {counts['hata']}, "
        f"{time.perf_counter() - started:.0f} s"
    )
    if counts["hata"]:
        print("inmeyen günler var; aynı komutu yeniden çalıştır")
    return 1 if counts["hata"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
