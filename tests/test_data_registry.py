"""The list of raw data and its comparison with a folder."""

from __future__ import annotations

import importlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def check(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    return importlib.import_module("veri_denetimi")


def test_every_entry_says_where_from_on_what_terms_and_how(check):
    entries = check.registry()
    assert len(entries) == 12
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


def test_files_are_compared_with_the_record_of_their_download(check, tmp_path):
    (tmp_path / "density").mkdir()
    for name, text in (("a.cdf", "one"), ("b.cdf", "two")):
        (tmp_path / "density" / name).write_text(text, encoding="utf-8")
    digest = check.sha256_file(tmp_path / "density/a.cdf")
    record = {"a.cdf": (3, digest), "b.cdf": (3, digest), "c.cdf": (3, digest)}
    found = check.compare_with_record(tmp_path, record)
    assert found == {"ayni": ["a.cdf"], "degismis": ["b.cdf"], "yok": ["c.cdf"]}
