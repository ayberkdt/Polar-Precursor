"""The download scripts against servers that behave like the providers, on good days and bad ones.

A small web server stands in for ESA, NASA SPDF, the Kyoto HAPI service and Zenodo. It answers in
their formats (seen live on 29 December 2026) and can break off, refuse, stay silent, send an
error page with status 200 or change a file between two attempts. No test leaves this computer.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import sys
import threading
import time
from collections import Counter
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
CDF = b"\xcd\xf3\x00\x01\x00\x00\xff\xff"
MODULES = (
    "indirme",
    "indir_omni_yillik",
    "indir_dst",
    "indir_istege_bagli",
    "indir_indeksler",
    "indir_champ_pencereleri",
)


class Archive:
    """What the server holds and how it misbehaves."""

    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}
        self.listings: dict[str, list[dict[str, object]]] = {}
        self.versions: Counter[str] = Counter()  # a new version changes the ETag
        self.cut: dict[str, list[int]] = {}  # bytes after which an answer breaks off, in turn
        self.refuse: dict[str, list[int]] = {}  # status codes, in turn
        self.ranges = True
        self.asked: list[tuple[str, str, str | None]] = []  # method, path, Range


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    archive: Archive

    def log_message(self, *args: object) -> None:
        pass

    def _key(self) -> str:
        parts = urlsplit(self.path)
        query = parse_qs(parts.query)
        if query.get("do") == ["list"]:
            return f"list:{query['file'][0]}"
        if query.get("do") == ["download"]:
            return query["file"][0]
        return f"{parts.path}?{parts.query}" if parts.query else parts.path

    def _page(self, key: str) -> bytes:
        query = parse_qs(urlsplit(self.path).query)
        entries = self.archive.listings.get(key.removeprefix("list:"))
        if entries is None:
            return json.dumps({"success": False, "results": []}).encode()
        begin, many = int(query["pos"][0]), int(query["maxfiles"][0])
        page = entries[begin : begin + many]
        return json.dumps({"success": True, "is_writable": False, "results": page}).encode()

    def do_HEAD(self) -> None:
        self._answer(body=False)

    def do_GET(self) -> None:
        self._answer(body=True)

    def _answer(self, *, body: bool) -> None:
        archive, key = self.archive, self._key()
        archive.asked.append((self.command, key, self.headers.get("Range")))
        if codes := archive.refuse.get(key):
            return self._plain(codes.pop(0), b"not now", body)
        if key.startswith("list:"):
            return self._plain(200, self._page(key), body)
        if key not in archive.files:
            return self._plain(404, b"<html>no such file</html>", body)
        content, tag = archive.files[key], f'"{key}-{archive.versions[key]}"'
        begin, status = 0, 200
        asked, known = self.headers.get("Range"), self.headers.get("If-Range")
        if archive.ranges and asked and known == tag:
            begin, status = int(asked.removeprefix("bytes=").rstrip("-")), 206
            if begin >= len(content):
                return self._plain(416, b"", body)
        part = content[begin:]
        self.send_response(status)
        self.send_header("Content-Length", str(len(part)))
        if archive.ranges:
            self.send_header("ETag", tag)
        self.end_headers()
        if not body:
            return None
        if stops := archive.cut.get(key):
            self.wfile.write(part[: stops.pop(0)])
            self.wfile.flush()
            self.connection.close()
            self.close_connection = True
            return None
        self.wfile.write(part)
        return None

    def _plain(self, status: int, text: bytes, body: bool) -> None:
        self.send_response(status)
        self.send_header("Content-Length", str(len(text)))
        self.end_headers()
        if body:
            self.wfile.write(text)

    def handle_one_request(self) -> None:
        try:
            super().handle_one_request()
        except (ConnectionError, ValueError, OSError):
            self.close_connection = True


@pytest.fixture
def archive(monkeypatch: pytest.MonkeyPatch) -> Iterator[Archive]:
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    store = Archive()
    handler = type("Bound", (Handler,), {"archive": store})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    store.address = f"http://127.0.0.1:{server.server_port}"  # type: ignore[attr-defined]
    try:
        yield store
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture
def scripts(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, archive: Archive):
    """The scripts as fresh modules, with their folders in ``tmp_path`` and short pauses."""
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    for name in MODULES:
        monkeypatch.delitem(sys.modules, name, raising=False)
    loaded = {name: importlib.import_module(name) for name in MODULES}
    common = loaded["indirme"]
    monkeypatch.setattr(common, "PAUSES", (0.01, 0.01))
    monkeypatch.setattr(common, "LOG", tmp_path / "kanit/indirme_kaydi_2027-01-01.txt")
    base = archive.address  # type: ignore[attr-defined]
    yearly, dst = loaded["indir_omni_yillik"], loaded["indir_dst"]
    density, optional = loaded["indir_champ_pencereleri"], loaded["indir_istege_bagli"]
    monkeypatch.setattr(yearly, "BASE", base + "/omni_min{year}.asc")
    monkeypatch.setattr(yearly, "OUT", tmp_path / "omni")
    monkeypatch.setattr(dst, "SERVER", f"{base}/hapi")
    monkeypatch.setattr(dst, "OUT", tmp_path / "kyoto")
    monkeypatch.setattr(density, "ESA", f"{base}/")
    monkeypatch.setattr(density, "DENSITY", tmp_path / "density")
    monkeypatch.setattr(optional, "RAW", tmp_path / "raw")
    monkeypatch.setattr(loaded["indir_indeksler"], "RAW", tmp_path / "raw")
    monkeypatch.setattr(loaded["indir_indeksler"], "GFZ", f"{base}/gfz")
    yield loaded
    for name in MODULES:
        sys.modules.pop(name, None)


def leftovers(folder: Path) -> list[str]:
    return sorted(
        p.name
        for p in folder.rglob("*")
        if p.suffix in (".part", ".json", ".kilit") and p.is_file()
    )


# ------------------------------------------------------------------- one file


def test_a_broken_transfer_goes_on_where_it_stopped(scripts, archive, tmp_path):
    content = bytes(range(256)) * 40
    archive.files["/a.bin"], archive.cut["/a.bin"] = content, [3_000, 2_000]
    target = tmp_path / "a.bin"
    assert scripts["indirme"].fetch(f"{archive.address}/a.bin", target) == len(content)
    assert target.read_bytes() == content and leftovers(tmp_path) == []
    assert [r for _, _, r in archive.asked] == [None, "bytes=3000-", "bytes=5000-"]


def test_a_later_command_finishes_what_an_earlier_one_began(scripts, archive, tmp_path):
    content = b"0123456789" * 500
    archive.files["/a.bin"], archive.cut["/a.bin"] = content, [1_000, 0, 0]
    fetch, target = scripts["indirme"].fetch, tmp_path / "a.bin"
    with pytest.raises(OSError, match="1000 baytı geldi"):
        fetch(f"{archive.address}/a.bin", target)
    assert not target.exists() and (tmp_path / "a.bin.part").stat().st_size == 1_000
    fetch(f"{archive.address}/a.bin", target)
    assert target.read_bytes() == content and archive.asked[-1][2] == "bytes=1000-"


def test_a_file_that_changed_meanwhile_starts_again(scripts, archive, tmp_path):
    """Otherwise the head of one version would be joined to the tail of another."""
    archive.files["/a.bin"], archive.cut["/a.bin"] = b"a" * 5_000, [2_000, 0, 0]
    fetch, target = scripts["indirme"].fetch, tmp_path / "a.bin"
    with pytest.raises(OSError):
        fetch(f"{archive.address}/a.bin", target)
    archive.files["/a.bin"], archive.versions["/a.bin"] = b"b" * 5_000, 1
    fetch(f"{archive.address}/a.bin", target)
    assert target.read_bytes() == b"b" * 5_000


def test_without_ranges_every_attempt_is_a_whole_one(scripts, archive, tmp_path):
    archive.ranges = False
    archive.files["/a.bin"], archive.cut["/a.bin"] = b"c" * 4_000, [1_500]
    scripts["indirme"].fetch(f"{archive.address}/a.bin", tmp_path / "a.bin")
    assert (tmp_path / "a.bin").read_bytes() == b"c" * 4_000
    assert [r for _, _, r in archive.asked] == [None, None]


def test_passing_trouble_is_waited_out_and_a_refusal_is_not(scripts, archive, tmp_path):
    archive.files["/a.bin"], archive.refuse["/a.bin"] = b"d" * 10, [503, 429]
    fetch = scripts["indirme"].fetch
    fetch(f"{archive.address}/a.bin", tmp_path / "a.bin")
    assert len(archive.asked) == 3
    with pytest.raises(OSError, match="404"):
        fetch(f"{archive.address}/b.bin", tmp_path / "b.bin")
    assert len(archive.asked) == 4 and leftovers(tmp_path) == []


def test_a_silent_server_is_given_up(scripts, archive, tmp_path, monkeypatch):
    common = scripts["indirme"]
    monkeypatch.setattr(common, "SILENCE_S", 0.2)
    monkeypatch.setattr(Handler, "do_GET", lambda self: time.sleep(1.0))
    began = time.perf_counter()
    with pytest.raises(OSError):
        common.fetch(f"{archive.address}/a.bin", tmp_path / "a.bin")
    assert time.perf_counter() - began < 5.0


def test_two_processes_do_not_write_one_file(scripts, archive, tmp_path):
    """This spoiled a year of OMNI in October 2026."""
    common = scripts["indirme"]
    archive.files["/a.bin"] = b"e" * 10
    lock = tmp_path / "a.bin.kilit"
    lock.touch()
    with pytest.raises(common.Busy, match="başka bir süreç"):
        common.fetch(f"{archive.address}/a.bin", tmp_path / "a.bin")
    old = time.time() - 3_600
    __import__("os").utime(lock, (old, old))  # its owner is long gone
    common.fetch(f"{archive.address}/a.bin", tmp_path / "a.bin")
    assert not lock.exists()


def test_wrong_size_wrong_sum_and_wrong_content_are_not_kept(scripts, archive, tmp_path):
    common = scripts["indirme"]
    archive.files["/a.bin"] = b"<html>sorry</html>"
    url, target = f"{archive.address}/a.bin", tmp_path / "a.bin"
    for reason, wrong in (
        ("20 bayt olmalı", {"size": 20}),
        ("MD5", {"md5": "0" * 32}),
        ("CDF değil", {"check": scripts["indir_champ_pencereleri"].is_cdf}),
    ):
        with pytest.raises(common.Damaged, match=reason):
            common.fetch(url, target, **wrong)
        assert not target.exists() and leftovers(tmp_path) == []
    good = hashlib.md5(b"<html>sorry</html>").hexdigest()
    common.fetch(url, target, size=18, md5=good)
    assert target.exists()


def test_the_record_is_read_back(scripts, tmp_path):
    common = scripts["indirme"]
    path = tmp_path / "x.cdf"
    path.write_bytes(b"12345")
    common.record(path, "somewhere")
    assert common.recorded() == {"x.cdf": (5, common.sha256(path))}
    october = common.recorded(ROOT / "plans/kanit")
    density = {name: size for name, (size, _) in october.items() if name.endswith(".cdf")}
    assert Counter(name[:3] for name in density) == {"GR_": 748, "CH_": 531}
    assert set(density.values()) == {563_699, 563_686}


# ----------------------------------------------------------------- OMNI, Dst


def _omni_year(year: int, days: int) -> bytes:
    times = pd.date_range(f"{year}-01-01", periods=days * 1440, freq="min")
    return "".join(f"{t.year:4d}{t.dayofyear:4d}{t.hour:3d}{t.minute:3d}\n" for t in times).encode()


def test_a_year_of_omni_is_checked_minute_by_minute(scripts, archive, tmp_path, capsys):
    yearly = scripts["indir_omni_yillik"]
    archive.files["/omni_min2003.asc"] = whole = _omni_year(2003, 365)
    archive.files["/omni_min2004.asc"] = _omni_year(2004, 365)  # a leap year lacks a day
    assert yearly.main(["2003", "2004"]) == 1
    assert [p.name for p in (tmp_path / "omni").iterdir()] == ["omni_min2003.asc"]
    assert "inmeyen yıllar: [2004]" in capsys.readouterr().out
    # what is whole on disk stays, even when the server has something else by now
    archive.files["/omni_min2003.asc"] = b"another edition"
    assert yearly.main(["2003", "2003"]) == 0
    assert (tmp_path / "omni/omni_min2003.asc").read_bytes() == whole
    assert "başka boyutta" in capsys.readouterr().out
    # and what is not whole is fetched again
    archive.files["/omni_min2003.asc"] = whole
    (tmp_path / "omni/omni_min2003.asc").write_bytes(whole[:1_000])
    assert yearly.main(["2003", "2003"]) == 0
    assert (tmp_path / "omni/omni_min2003.asc").read_bytes() == whole


def _kyoto(first: str, stop: str) -> bytes:
    hours = pd.date_range(first, stop, freq="h", inclusive="left")
    return "".join(f"{t:%Y-%m-%dT%H}:29:30Z,-19,20\n" for t in hours).encode()


def test_dst_arrives_in_two_whole_pieces(scripts, archive, tmp_path, capsys):
    dst = scripts["indir_dst"]
    info = (ROOT / "tests/fixtures/hour_dst_final_info.json").read_bytes()
    archive.files["/hapi/info?id=hour_dst_final"] = info
    data = "/hapi/data?id=hour_dst_final&start={}-01-01T00:00:00Z&stop={}-01-01T00:00:00Z"
    archive.files[data.format(2006, 2011)] = _kyoto("2006-01-01", "2011-01-01")
    archive.files[data.format(2011, 2016)] = _kyoto("2011-01-01", "2015-12-31")  # a day short
    assert dst.main(["2006", "2015"]) == 1
    names = sorted(p.name for p in (tmp_path / "kyoto").iterdir())
    assert names == ["hour_dst_final_20060101_20110101.csv", "hour_dst_final_info.json"]
    assert "24 saat eksik" in capsys.readouterr().out
    archive.files[data.format(2011, 2016)] = _kyoto("2011-01-01", "2016-01-01")
    before = len(archive.asked)
    assert dst.main(["2006", "2015"]) == 0
    assert len(archive.asked) == before + 1  # only what was missing


def test_after_2020_the_best_dst_there_is_may_lack_a_few_hours(scripts, archive, tmp_path, capsys):
    dst = scripts["indir_dst"]
    today = pd.Timestamp("2027-02-14T10:00Z")
    found = [
        (p.series, f"{p.begin:%Y-%m}", f"{p.stop:%Y-%m}") for p in dst.pieces(2019, 2027, today)
    ]
    assert found == [
        ("hour_dst_final", "2019-01", "2021-01"),
        ("hour_dst", "2021-01", "2026-01"),
        ("hour_dst", "2026-01", "2027-02"),  # up to the first of this month
    ]
    assert not dst.pieces(2028, 2030, today)
    archive.files["/hapi/info?id=hour_dst"] = (
        ROOT / "tests/fixtures/hour_dst_final_info.json"
    ).read_bytes()
    data = "/hapi/data?id=hour_dst&start=2021-01-01T00:00:00Z&stop=2022-01-01T00:00:00Z"
    rows = _kyoto("2021-01-01", "2022-01-01").splitlines(keepends=True)
    archive.files[data] = b"".join(rows[:100] + rows[200:])  # more than one hour in a hundred
    assert dst.main(["2021", "2021"]) == 1 and "100 saat eksik" in capsys.readouterr().out
    archive.files[data] = b"".join(rows[:100] + rows[103:])
    assert dst.main(["2021", "2021"]) == 0 and "3 saat eksik" in capsys.readouterr().out
    before = len(archive.asked)
    assert dst.main(["2021", "2021"]) == 0 and len(archive.asked) == before  # it stays
    names = sorted(p.name for p in (tmp_path / "kyoto").iterdir())
    assert names == ["hour_dst_20210101_20220101.csv", "hour_dst_info.json"]


def test_a_service_that_answers_with_an_error_page(scripts, archive, tmp_path):
    archive.files["/hapi/info?id=hour_dst_final"] = b"<html>maintenance</html>"
    assert scripts["indir_dst"].main(["2006", "2015"]) == 1
    assert list((tmp_path / "kyoto").iterdir()) == []


# -------------------------------------------------------------------- density


def _day_file(satellite: str, day: str, version: str = "0001") -> str:
    prefix = {"CHAMP": "CH_OPER_DNS_ACC_2__", "GRACE-A": "GR_OPER_DNS1ACC_2__"}[satellite]
    return f"{prefix}{day}T000000_{day}T235959_{version}.cdf"


def _offer(archive: Archive, folder: str, names: list[str], size: int = 100) -> None:
    archive.listings[folder] = [
        {"name": name, "size": size, "path": f"{folder}/{name}", "is_dir": False} for name in names
    ]
    for name in names:
        archive.files[f"{folder}/{name}"] = CDF + name.encode().ljust(size - 8, b".")


GRACE = "swarm/Multimission/GRACE/DNS/Sat_1/{}"


@pytest.fixture
def density(scripts, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    """The density script with a fixed list of storm days (30 December 2005 to 2 January 2006)."""
    module = scripts["indir_champ_pencereleri"]
    days = list(pd.date_range("2005-12-30", "2006-01-02", freq="D", tz="UTC"))
    monkeypatch.setattr(module, "storm_days", lambda first, last: days)
    monkeypatch.setattr(module, "OMNI_DIR", tmp_path)
    for year in (2005, 2006):
        (tmp_path / f"omni_min{year}.asc").touch()
    return module


def test_days_come_from_the_listing_and_absent_ones_are_no_error(density, archive, tmp_path):
    december = ["20051230", "20051231"]
    _offer(archive, GRACE.format(2005), [_day_file("GRACE-A", day) for day in december])
    _offer(archive, GRACE.format(2006), [_day_file("GRACE-A", "20060102")])
    run = ["2005", "2006", "--satellite", "GRACE-A"]
    assert density.main([*run, "--dry-run"]) == 0 and not (tmp_path / "density").exists()
    assert density.main([*run, "--denetle"]) == 1  # three days are to be had
    assert density.main(run) == 0
    found = sorted(
        p.relative_to(tmp_path / "density").as_posix()
        for p in (tmp_path / "density").rglob("*.cdf")
    )
    assert [name.split("/")[1] for name in found] == ["2005", "2005", "2006"]
    record = (tmp_path / "kanit/indirme_kaydi_2027-01-01.txt").read_text(encoding="utf-8")
    assert f"{_day_file('GRACE-A', '20060101')}: yok" in record
    assert "indirildi 3, yok 1, hata 0" in record
    assert density.main([*run, "--denetle"]) == 0
    asked = len(archive.asked)
    assert density.main(run) == 0 and len(archive.asked) == asked + 2  # the two listings


def test_a_long_folder_is_read_page_by_page(density, archive, monkeypatch):
    monkeypatch.setattr(density, "PAGE", 3)
    folder = "swarm/Multimission/CHAMP/DNS"
    days = [f"{d:%Y%m%d}" for d in pd.date_range("2005-12-20", periods=9, freq="D")]
    _offer(archive, folder, [_day_file("CHAMP", day) for day in days])
    archive.listings[folder].append({"name": "readme.txt", "size": 1, "is_dir": False})
    found = density.listing("CHAMP", folder)
    assert sorted(found) == days and found[days[0]].size == 100
    assert sum(path.startswith("list:") for _, path, _ in archive.asked) == 4


def test_half_a_file_on_disk_is_fetched_again_and_a_new_edition_is_not(
    density, archive, tmp_path, capsys
):
    folder = tmp_path / "density/GRACE-A/2005"
    folder.mkdir(parents=True)
    half, old = _day_file("GRACE-A", "20051230"), _day_file("GRACE-A", "20051231")
    (folder / half).write_bytes(CDF + b"half")
    (folder / old).write_bytes(CDF + b"registered edition")
    offered = [half, old, _day_file("GRACE-A", "20051231", "0002")]
    _offer(archive, GRACE.format(2005), offered)
    _offer(archive, GRACE.format(2006), [])
    run = ["2005", "2006", "--satellite", "GRACE-A"]
    assert density.main([*run, "--denetle"]) == 1
    said = capsys.readouterr().out
    assert "yarım 1" in said and "yeni sürümü olan 1 gün" in said
    assert density.main(run) == 0
    assert (folder / half).stat().st_size == 100
    assert (folder / old).read_bytes() == CDF + b"registered edition"
    assert len(list(folder.iterdir())) == 2


def test_one_bad_day_does_not_stop_the_others(density, archive, tmp_path, capsys):
    days = ["20051230", "20051231"]
    names = [_day_file("GRACE-A", day) for day in days]
    _offer(archive, GRACE.format(2005), names)
    _offer(archive, GRACE.format(2006), [_day_file("GRACE-A", "20060101")])
    archive.files[f"{GRACE.format(2005)}/{names[0]}"] = b"<html>".ljust(100)  # status 200
    archive.refuse[f"{GRACE.format(2005)}/{names[1]}"] = [500] * 9
    assert density.main(["2005", "2006", "--satellite", "GRACE-A"]) == 1
    assert [p.name for p in (tmp_path / "density").rglob("*.cdf")] == [
        _day_file("GRACE-A", "20060101")
    ]
    said = capsys.readouterr().out
    assert "CDF değil" in said and "HTTP 500" in said and "hata 2" in said
    archive.refuse.clear()
    _offer(archive, GRACE.format(2005), names)
    assert density.main(["2005", "2006", "--satellite", "GRACE-A"]) == 0


def test_without_a_listing_the_names_are_guessed(density, archive, tmp_path, capsys):
    """The way of October 2026: a day that is not there answers with 404."""
    for year, day in ((2005, "20051230"), (2006, "20060101")):
        _offer(archive, GRACE.format(year), [_day_file("GRACE-A", day)])
        archive.refuse[f"list:{GRACE.format(year)}"] = [500] * 9
    assert density.main(["2005", "2006", "--satellite", "GRACE-A"]) == 0
    assert len(list((tmp_path / "density").rglob("*.cdf"))) == 2
    assert "tahmin ediliyor" in capsys.readouterr().out


# ------------------------------------------------------------------- optional


def test_the_published_sum_guards_the_heating_archive(scripts, archive, tmp_path, monkeypatch):
    optional = scripts["indir_istege_bagli"]
    archive.files["/h5?download=1"] = content = b"heating"
    item = optional.Item(
        f"{archive.address}/h5?download=1",
        "heating/Heating_DeltaT.h5",
        lambda path: path.read_bytes(),
        md5=hashlib.md5(content).hexdigest(),
    )
    monkeypatch.setitem(optional.FILES, "heating", [item])
    assert optional.main(["heating"]) == 0 and optional.main(["heating"]) == 0
    assert len(archive.asked) == 1  # the second time it is there
    (tmp_path / "raw/heating/Heating_DeltaT.h5").unlink()
    archive.files["/h5?download=1"] = b"something else"
    assert optional.main(["heating"]) == 1
    assert not (tmp_path / "raw/heating/Heating_DeltaT.h5").exists()


def test_the_indices_arrive_and_the_storm_list_is_the_registered_one(scripts, archive, tmp_path):
    small = scripts["indir_indeksler"]
    fixtures = ROOT / "tests/fixtures"
    kp = (fixtures / "gfz_kp_ap_f107_2003H2_excerpt.txt").read_bytes()
    archive.files["/gfz/Kp_ap_Ap_SN_F107_since_1932.txt"] = kp
    assert small.main() == 1  # one file of two
    assert (tmp_path / "raw/gfz/Kp_ap_Ap_SN_F107_since_1932.txt").read_bytes() == kp
    hpo = (fixtures / "gfz_hp30_20031027_1101_excerpt.txt").read_bytes()
    archive.files["/gfz/Hp30_ap30_complete_series.txt"] = hpo
    assert small.main() == 0
    (tmp_path / "raw/catalog/icmetable2.xlsx").write_bytes(b"another edition")
    assert small.main() == 1  # noticed, and left as it is
    assert (tmp_path / "raw/catalog/icmetable2.xlsx").read_bytes() == b"another edition"


def test_every_address_is_a_secure_one(scripts):
    """The fixtures above replace the addresses; the scripts themselves must name real ones."""
    text = "".join(
        (ROOT / "scripts" / f"{name}.py").read_text(encoding="utf-8") for name in MODULES
    )
    for host in (
        "https://spdf.gsfc.nasa.gov/pub/data/omni/high_res_omni/",
        "https://wdc.kugi.kyoto-u.ac.jp/hapi",
        "https://swarm-diss.eo.esa.int/",
        "https://sol.spacenvironment.net/JB2008/indices",
        "https://zenodo.org/records/7667515/files",
        "https://kp.gfz.de/app/files",
    ):
        assert host in text
    assert "http://" not in text
