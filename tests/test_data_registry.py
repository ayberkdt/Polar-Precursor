"""The list of raw data and its comparison with a folder."""

from __future__ import annotations

import importlib
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def check(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    return importlib.import_module("veri_denetimi")


def test_every_entry_says_where_from_on_what_terms_and_how(check):
    entries = check.registry()
    assert len(entries) == 9
    for entry in entries:
        assert all(entry[k] for k in ("ad", "yol", "kaynak", "komut", "kosul", "atif", "isi"))
        script = entry["komut"].split()[0]
        if script.startswith("scripts/"):
            assert (ROOT / script).exists(), script


def test_missing_files_are_told_apart_from_optional_ones(check, tmp_path, capsys):
    raw = tmp_path / "data/raw"
    (raw / "gfz").mkdir(parents=True)
    (raw / "gfz/Hp30_ap30_complete_series.txt").write_text("x\n")
    table, files = check.compare(check.registry(), raw)
    state = table.set_index("veri")["durum"]
    assert state["GFZ Hp30, ap30"] == "tam" and state["Kyoto Dst, kesin"] == "EKSİK"
    assert state["W05 ısıtma ve ΔT"] == "yok (isteğe bağlı)"
    assert [f.name for f in files["GFZ Hp30, ap30"]] == ["Hp30_ap30_complete_series.txt"]
    assert check.main(["--ozet", "--kok", str(tmp_path)]) == 1
    digest = (tmp_path / "results/ana/veri_ozeti.csv").read_text(encoding="utf-8")
    assert "gfz/Hp30_ap30_complete_series.txt" in digest and "scripts/indir_dst.py" in (
        capsys.readouterr().out
    )


def test_an_unreadable_download_is_not_kept(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    optional = importlib.import_module("indir_istege_bagli")
    monkeypatch.setattr(optional, "log", lambda line: None)
    monkeypatch.setattr(optional, "download", lambda url, target: target.write_text("<html>"))
    target = tmp_path / "SOLFSMY.TXT"
    assert not optional.fetch("https://example.org", target, optional.read_solfsmy)
    assert not target.exists()


class _CutOff(BaseHTTPRequestHandler):
    """Promises 100 bytes; ``/whole`` keeps the promise, everything else stops after 40."""

    def do_GET(self) -> None:
        self.send_response(200)
        self.send_header("Content-Length", "100")
        self.end_headers()
        self.wfile.write(b"x" * (100 if self.path == "/whole" else 40))

    def log_message(self, *args) -> None:
        pass


def test_a_download_that_breaks_off_leaves_nothing(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    yearly = importlib.import_module("indir_omni_yillik")
    server = HTTPServer(("127.0.0.1", 0), _CutOff)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        address = f"http://127.0.0.1:{server.server_port}"
        with pytest.raises(OSError, match="100"):
            yearly.download(f"{address}/broken", tmp_path / "a.asc")
        assert list(tmp_path.iterdir()) == []
        yearly.download(f"{address}/whole", tmp_path / "a.asc")
    finally:
        server.shutdown()
        server.server_close()
    assert [p.name for p in tmp_path.iterdir()] == ["a.asc"]
    assert (tmp_path / "a.asc").stat().st_size == 100
