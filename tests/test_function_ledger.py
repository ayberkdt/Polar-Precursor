"""Every public function has a basis, every source is known, and a changed formula is noticed."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def ledger():
    with pytest.MonkeyPatch.context() as patch:
        patch.syspath_prepend(str(ROOT / "scripts"))
        import islevler

        yield islevler


def test_the_ledger_agrees_with_the_code(ledger):
    """If this fails, the message says which function and what to do about it."""
    assert ledger.problems() == []


def test_the_readable_table_is_the_one_of_today(ledger):
    """After a change: python scripts/islevler.py tablo."""
    assert (ROOT / "science/FUNCTIONS.md").read_text(encoding="utf-8") == ledger.table()


def test_layout_and_words_do_not_change_a_fingerprint_but_code_does(ledger, tmp_path):
    def digest(body: str) -> str:
        folder = tmp_path / "src/made"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "__init__.py").write_text(body, encoding="utf-8")
        return next(ledger.functions(tmp_path)).digest

    first = digest('def f(x):\n    """Twice x."""\n    return 2 * x  # two\n')
    assert digest('def f(x):\n    """Other words."""\n\n    return 2*x\n') == first
    assert digest("@deco\ndef f(x):\n    return 2 * x\n") == first
    assert digest('def f(x):\n    """Twice x."""\n    return 3 * x\n') != first


def test_problems_are_found(ledger, monkeypatch, tmp_path):
    rows = ledger.read_ledger()
    name = "space_environment.physics.jb2008.jb2008_density"
    rows[name] = {**rows[name], "digest": "0" * 16}
    rows["polar_precursor.gone"] = {**rows[name], "function": "polar_precursor.gone"}
    missing = "mars_thermosphere.air.gravity"
    del rows[missing]
    path = tmp_path / "functions.csv"
    ledger.write_ledger(rows, path)
    monkeypatch.setattr(ledger, "read_ledger", lambda: {k: v for k, v in rows.items()})
    found = "\n".join(ledger.problems())
    assert f"{name}: kodu, kaynağıyla karşılaştırıldıktan sonra değişti" in found
    assert "polar_precursor.gone: defterde var, kodda yok" in found
    assert f"{missing}: sınıfı yok" in found
    assert len(ledger.problems()) == 3


def references() -> dict[str, dict]:
    entries = json.loads((ROOT / "science/references.json").read_text(encoding="utf-8"))
    return {entry["reference_id"]: entry for entry in entries}


def test_the_store_and_the_bibliography_of_the_paper_name_the_same_works():
    """One work, one DOI: every entry of paper/references.bib is in the store under its key."""
    text = (ROOT / "paper/references.bib").read_text(encoding="utf-8")
    by_alias = {alias: entry for entry in references().values() for alias in entry["aliases"]}
    entries = re.findall(r"@\w+\{(\w+),(.*?)\n\}", text, flags=re.S)
    assert len(entries) >= 23
    for key, body in entries:
        doi = re.search(r"\bdoi\s*=\s*\{([^}]+)\}", body)
        year = re.search(r"\byear\s*=\s*\{(\d{4})\}", body)
        stored = by_alias[key]
        assert year and stored["year"] == int(year.group(1)), key
        assert stored["identifiers"].get("doi") == (doi.group(1) if doi else None), key


def test_a_place_in_a_source_is_named_only_with_a_word_for_it():
    """``locator`` names an equation, table, figure, section, page or file, or is empty."""
    place = re.compile(r"\b(Eqs?\.|Table|Fig\.|Sec\.|p\.|pp\.|\S+\.py)")
    for path in sorted((ROOT / "science/sources").glob("*.method.json")):
        entry = json.loads(path.read_text(encoding="utf-8"))
        assert path.name == f"{entry['implementations'][0]['symbol']}.method.json"
        for citation in entry["citations"]:
            assert citation["note"].strip(), path.name
            if citation["locator"] is None:
                assert citation["review"] == "pending", path.name
            else:
                assert place.search(citation["locator"]), path.name


def test_sources_are_used():
    """A store that only grows helps nobody: an unused entry is cited in a document at least."""
    everything = "".join(
        path.read_text(encoding="utf-8")
        for folder, pattern in (
            ("src", "**/*.py"),
            ("science/sources", "*.json"),
            ("research", "**/*.md"),
            ("science/theories", "*.toml"),
        )
        for path in (ROOT / folder).glob(pattern)
    )
    bib = (ROOT / "paper/references.bib").read_text(encoding="utf-8")
    unused = [
        name
        for name, entry in references().items()
        if name not in everything and not any(alias in bib for alias in entry["aliases"])
    ]
    assert unused == []
