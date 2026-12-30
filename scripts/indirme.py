"""İndirme betiklerinin ortak parçası: yeniden deneme, kaldığı yerden sürdürme, içerik denetimi.

Bir dosya ya bütün ve denetlenmiş olarak yerine konur ya da hiç konmaz. Kopan bağlantı yeniden
denenir ve sunucu izin veriyorsa kaldığı yerden sürer; sunucudaki dosya bu arada değiştiyse baştan
başlar. "Bu dosya bizde yok" (404) yeniden denenmez. Ağ erişimi yalnız scripts/indir_*.py
betiklerinde; paket kodu hiç ağa çıkmaz.
"""

from __future__ import annotations

import hashlib
import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import TypeVar

T = TypeVar("T")
ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "plans/kanit" / f"indirme_kaydi_{datetime.now():%Y-%m-%d}.txt"
#: Denemeler arasında beklenen saniyeler; uzunluğu, ilk denemeden sonraki deneme sayısıdır.
PAUSES: tuple[float, ...] = (3.0, 10.0, 30.0, 90.0)
#: Bu kadar saniye veri gelmezse bağlantı kopmuş sayılır.
SILENCE_S = 90.0
_CHUNK = 1 << 20
#: Geçici sunucu yanıtları; ötekiler (404, 403 ...) yeniden denemekle düzelmez.
_PASSING = {408, 425, 429, 500, 502, 503, 504}


class Damaged(OSError):
    """Dosya geldi ama beklenen dosya değil."""


class Busy(OSError):
    """Aynı dosyayı başka bir süreç indiriyor."""


def utf8_output() -> None:
    """Windows'ta boruya yazılan çıktı yoksa ı, ş, ğ harflerinde durabilir."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(_CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def log(line: str) -> None:
    """Ekrana ve plans/kanit/indirme_kaydi_<tarih>.txt dosyasına."""
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")
    print(line, flush=True)


def _open(url: str, *, method: str = "GET", headers: dict[str, str] | None = None):  # type: ignore[no-untyped-def]
    request = urllib.request.Request(url, method=method, headers=headers or {})
    return urllib.request.urlopen(request, timeout=SILENCE_S)


def persistent(attempt: Callable[[], T], what: str, *, retries: int | None = None) -> T:
    """``attempt`` sonuç verene dek; geçici arızada ``PAUSES`` kadar bekleyip yeniden."""
    for pause in (*PAUSES[:retries], None):
        try:
            return attempt()
        except urllib.error.HTTPError as problem:
            if problem.code not in _PASSING or pause is None:
                raise
            reason = f"HTTP {problem.code}"
        except (Damaged, Busy):
            raise
        except (OSError, http.client.HTTPException) as problem:
            if pause is None:
                raise
            reason = f"{type(problem).__name__}: {problem}"
        print(f"  {what}: {reason}; {pause:.0f} s sonra yeniden", flush=True)
        time.sleep(pause)
    raise AssertionError("ulaşılmaz")


def read_json(url: str) -> dict:
    """Küçük bir JSON yanıtı, geçici arızada iki kez daha denenerek."""

    def once() -> dict:
        with _open(url) as response:
            return dict(json.loads(response.read().decode("utf-8")))

    try:
        return persistent(once, url.split("?")[0], retries=2)
    except ValueError as problem:
        raise Damaged(f"JSON beklenirken başka bir şey geldi; kaynak={url}") from problem


def remote_size(url: str) -> int | None:
    """Sunucunun söylediği boyut; söylemiyorsa ya da HEAD'e yanıt vermiyorsa None."""
    try:
        with _open(url, method="HEAD") as response:
            length = response.headers.get("Content-Length")
            return int(length) if length else None
    except (OSError, http.client.HTTPException):
        return None


@contextmanager
def _alone(target: Path) -> Iterator[Path]:
    """Aynı hedefe iki süreç yazmasın (Ekim 2026'da bir OMNI yılı böyle bozuldu)."""
    lock = target.with_name(target.name + ".kilit")
    try:
        os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
    except FileExistsError:
        age = time.time() - lock.stat().st_mtime
        if age < 2 * SILENCE_S:
            raise Busy(
                f"{target.name}: başka bir süreç indiriyor. Değilse {lock.name} dosyasını sil."
            ) from None
        lock.touch()
    try:
        yield lock
    finally:
        lock.unlink(missing_ok=True)


def fetch(
    url: str,
    target: Path,
    *,
    check: Callable[[Path], object] | None = None,
    size: int | None = None,
    md5: str | None = None,
) -> int:
    """``url`` adresini ``target`` dosyasına indirir ve bayt sayısını verir.

    ``check`` inen dosyayı okur; hata verirse dosya yerine konmaz. ``size`` ve
    ``md5`` sunucunun başka yerde söylediği değerlerdir. Yarım kalan parça ``<ad>.part`` olarak
    durur; aynı komut onu tamamlar.
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    mark = target.with_name(target.name + ".part.json")
    with _alone(target) as lock:
        persistent(lambda: _continue(url, partial, mark, lock), target.name)
        arrived = partial.stat().st_size
        try:
            if size is not None and arrived != size:
                raise Damaged(f"{size} bayt olmalı, {arrived} bayt geldi")
            if md5 is not None and _md5(partial) != md5:
                raise Damaged("MD5 tutmuyor")
            if check is not None:
                check(partial)
        except (ValueError, OSError, LookupError) as problem:
            partial.unlink(missing_ok=True)
            mark.unlink(missing_ok=True)
            raise Damaged(f"{target.name}: {problem}; kaynak={url}") from problem
        partial.replace(target)
        mark.unlink(missing_ok=True)
    return arrived


def _continue(url: str, partial: Path, mark: Path, lock: Path) -> None:
    """Tek deneme: parçanın kalanını getirir. Bitmeden koparsa OSError; gelen baytlar kalır."""
    have = partial.stat().st_size if partial.exists() else 0
    known = json.loads(mark.read_text(encoding="utf-8")) if mark.exists() else {}
    same = known.get("url") == url and bool(known.get("version"))
    headers = {}
    if have and same:
        headers = {"Range": f"bytes={have}-", "If-Range": known["version"]}
    try:
        response = _open(url, headers=headers)
    except urllib.error.HTTPError as problem:
        if problem.code == 416 and have == known.get("total"):
            return  # bütün baytlar zaten burada
        if problem.code == 416:
            partial.unlink(missing_ok=True)
            raise OSError("parça sunucudakiyle uyuşmuyor, baştan") from problem
        raise
    with response:
        resumed = response.status == 206
        length = response.headers.get("Content-Length")
        begin = have if resumed else 0
        total = None if length is None else begin + int(length)
        version = response.headers.get("ETag") or response.headers.get("Last-Modified")
        if version and version.startswith("W/"):
            version = response.headers.get("Last-Modified")
        if not resumed:
            mark.write_text(
                json.dumps({"url": url, "version": version, "total": total}), encoding="utf-8"
            )
        with partial.open("ab" if resumed else "wb") as handle:
            while chunk := response.read(_CHUNK):
                handle.write(chunk)
                lock.touch()
    arrived = partial.stat().st_size
    if total is not None and arrived != total:
        raise OSError(f"{total} baytın {arrived} baytı geldi")


def _md5(path: Path) -> str:
    digest = hashlib.md5(usedforsecurity=False)
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(_CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def record(target: Path, url: str) -> None:
    """Dosyanın kimliği kayda: ad, boyut, özet, kaynak."""
    log(f"{target.name}: {target.stat().st_size} bayt, sha256={sha256(target)}, kaynak={url}")


def recorded(folder: Path | None = None) -> dict[str, tuple[int, str]]:
    """Bütün indirme kayıtları: dosya adı -> (bayt, sha256). Sonraki kayıt öncekini geçer."""
    out: dict[str, tuple[int, str]] = {}
    for path in sorted((folder or LOG.parent).glob("indirme_kaydi_*.txt")):
        for line in path.read_text(encoding="utf-8").splitlines():
            name, _, rest = line.partition(": ")
            if " bayt" in rest and "sha256=" in rest:
                size = rest.split(" bayt")[0].split()[-1]
                out[name] = (int(size), rest.split("sha256=")[1][:64])
    return out
