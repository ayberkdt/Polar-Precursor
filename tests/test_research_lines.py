"""The register of research lines: documents, gates in order, a table that is up to date."""

from __future__ import annotations

import copy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def register():
    with pytest.MonkeyPatch.context() as patch:
        patch.syspath_prepend(str(ROOT / "scripts"))
        import hatlar

        yield hatlar


def test_every_line_has_its_documents_and_its_gates(register):
    lines = register.read_lines()
    assert len(lines) >= 3
    assert register.problems(lines) == []


def test_the_table_in_the_readme_is_the_one_of_today(register):
    """After a change: python scripts/hatlar.py yaz."""
    text = (ROOT / "research/README.md").read_text(encoding="utf-8")
    assert register.written(text, register.read_lines()) == text


def test_gates_out_of_order_are_noticed(register):
    lines = register.read_lines()
    name = next(iter(lines))
    wrong = copy.deepcopy(lines)
    wrong[name]["gates"] |= {"rehearsal": "open", "registration": "passed"}
    assert register.problems(wrong) == [f"{name}: provası geçmeden kaydedilmiş"]
    wrong[name]["gates"] |= {"rehearsal": "passed", "registration": "open", "result": "passed"}
    assert register.problems(wrong) == [f"{name}: kaydedilmeden sonuç yazılmış"]
    wrong[name]["gates"]["result"] = "perhaps"
    assert "kapılar" in register.problems(wrong)[0]
    empty = {name: {**lines[name], "refutes": [], "closed": {}, "packages": ["no_such"]}}
    assert len(register.problems(empty)) == 3


def test_the_open_part_of_each_line_is_the_one_its_script_reads(register):
    """What a script may read stands in one place only."""
    lines = register.read_lines()
    mars = (ROOT / "scripts/mars_gecis.py").read_text(encoding="utf-8")
    assert 'line["closed"]["open_until"]' in mars
    assert lines["02_mars_next_pass"]["closed"]["open_until"] == "2016-12-31"
    storms = (ROOT / "research/03_measurement_reach/acik_firtinalar.csv").read_text("utf-8")
    dates = [line.split(",")[0] for line in storms.splitlines() if line[:2] == "20"]
    assert len(dates) == 30 and dates == sorted(dates)
    assert dates[0] >= "2001-05" and dates[-1] < "2006"
    reach = (ROOT / "scripts/olcum_erimi.py").read_text(encoding="utf-8")
    assert '"CHAMP")' in reach and "GRACE-A" not in reach.split('"""', 2)[2]
