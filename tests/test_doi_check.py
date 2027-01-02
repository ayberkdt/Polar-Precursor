"""The scan of the DOIs fails for a wrong record, not for a catalogue known to be wrong."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def check():
    with pytest.MonkeyPatch.context() as patch:
        patch.syspath_prepend(str(ROOT / "scripts"))
        import doi_denetimi

        yield doi_denetimi


@pytest.fixture(scope="module")
def exceptions(check):
    return json.loads(check.EXCEPTIONS.read_text(encoding="utf-8"))


def answer(name="REF-A", status="confirmed", mismatches=(), message="", doi="10.1/a"):
    return {
        "reference_id": name,
        "doi": doi,
        "status": status,
        "mismatches": list(mismatches),
        "message": message,
    }


KNOWN = {
    "reference_id": "REF-A",
    "doi": "10.1/a",
    "status": "conflict",
    "says": ["year: record 2020, crossref 2019"],
    "why": "online first",
}


def test_every_exception_names_a_record_and_a_reason(check, exceptions):
    store = {r["reference_id"]: r for r in json.loads(check.REFERENCES.read_text(encoding="utf-8"))}
    names = [entry["reference_id"] for entry in exceptions]
    assert names == sorted(set(names))
    for entry in exceptions:
        assert store[entry["reference_id"]]["identifiers"]["doi"] == entry["doi"]
        assert entry["status"] in ("conflict", "unresolved")
        assert entry["says"] and all(entry["says"]) and entry["why"].strip()


def test_only_the_answer_that_was_looked_at_is_excused(check):
    same = answer(status="conflict", mismatches=KNOWN["says"])
    wrong, notes = check.judged([same], [KNOWN], {"REF-A"})
    assert wrong == [] and "online first" in notes[0]
    for other in (
        answer(status="conflict", mismatches=[*KNOWN["says"], "title: crossref has ['Other']"]),
        answer(status="conflict", mismatches=KNOWN["says"], doi="10.1/b"),
        answer(status="unresolved", message="neither Crossref nor DataCite knows this DOI"),
    ):
        wrong, _ = check.judged([other], [KNOWN], {"REF-A"})
        assert len(wrong) == 1 and "yanıt değişmiş" in wrong[0]


def test_what_is_not_excused_fails(check):
    conflict = answer(status="conflict", mismatches=["authors: crossref has ['B']"])
    assert check.judged([conflict], [], {"REF-A"})[0] == [
        "REF-A: conflict: authors: crossref has ['B']"
    ]
    silent = answer(status="unavailable", message="crossref: HTTP 429")
    assert "yineleyin" in check.judged([silent], [KNOWN], {"REF-A"})[0][0]
    assert check.judged([], [], {"REF-A"})[0] == ["REF-A: taramada yok"]
    assert check.judged([], [KNOWN], set())[0] == ["REF-A: istisnası var, kaydı yok"]


def test_an_exception_that_is_no_longer_needed_is_only_told(check):
    wrong, notes = check.judged([answer()], [KNOWN], {"REF-A"})
    assert wrong == [] and "silinebilir" in notes[0]


def test_a_scan_that_did_not_run_fails(check, tmp_path, capsys):
    path = tmp_path / "refs.json"
    path.write_text('{"error": {"kind": "online_required"}}', encoding="utf-8")
    assert check.main([str(path)]) == 1
    assert "tarama koşmadı" in capsys.readouterr().out


def test_on_github_what_failed_is_on_the_page_of_the_run(check, monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    check.announce(["REF-A: 100%\nwrong"])
    assert capsys.readouterr().err == "::error title=DOI::REF-A: 100%25%0Awrong\n"
    monkeypatch.delenv("GITHUB_ACTIONS")
    check.announce(["REF-A"])
    assert capsys.readouterr().err == ""
