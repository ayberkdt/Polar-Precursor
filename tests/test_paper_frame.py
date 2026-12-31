"""The paper frame asks only for what a run produces, and the tables come out as they should."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import pytest

from polar_precursor.experiment.assets import (
    command_name,
    ladder_table,
    latex_table,
    paper_tables,
    quoted_numbers,
)
from polar_precursor.experiment.figures import FIGURES, OUTSIDE_FIGURES, Folder, draw_all
from polar_precursor.experiment.report import markdown_table

PAPER = Path(__file__).resolve().parents[1] / "paper"


def test_every_figure_has_its_place_and_every_citation_its_record():
    text = (PAPER / "main.tex").read_text(encoding="utf-8")
    placed = re.findall(r"^\\fig\{(\w+)\}", text, flags=re.MULTILINE)
    assert sorted(placed) == sorted(FIGURES)
    assert re.findall(r"^\\figdis\{(\w+)\}", text, flags=re.M) == list(OUTSIDE_FIGURES)
    cited = {
        key for group in re.findall(r"\\cite[pt]?\{([^}]+)\}", text) for key in group.split(",")
    }
    records = re.findall(r"^@\w+\{([^,]+),", (PAPER / "references.bib").read_text("utf-8"), re.M)
    assert cited <= set(records) and len(records) == len(set(records))
    planned = set(re.findall(r"`(fig\d\d_\w+)`", (PAPER / "sunum_plani.md").read_text("utf-8")))
    assert planned <= {*FIGURES, *OUTSIDE_FIGURES}


def test_tables_escape_align_and_mark_gaps():
    table = pd.DataFrame(
        {"σ, %": ["12.5", ""], "a_b": ["x & y", "z"], "p": ["< 0.001", "0.020"], "n": [3, 40]}
    )
    text = latex_table(table, caption="50% of μ", label="tab:x")
    assert r"\caption{50\% of $\mu$}" in text and r"\begin{tabular}{rlrr}" in text
    assert r"$\sigma$, \% & a\_b & p & n \\" in text
    assert r"12.5 & x \& y & $<$ 0.001 & 3 \\" in text and r"-- & z & 0.020 & 40 \\" in text
    ladder = latex_table(ladder_table(), caption="x", label="tab:y")
    assert r"\begin{tabularx}{\linewidth}{l>{\raggedright\arraybackslash}X}" in ladder
    assert r"\end{tabularx}" in ladder and "adjustbox" not in ladder and "tabularx" not in text
    steps = ladder_table().set_index("model")["inputs"]
    assert steps["Mc"] == steps["B3c"] + ", polar passes"


def test_reports_write_counts_as_counts_and_no_p_of_zero():
    table = pd.DataFrame(
        {
            "n": [434.0, 3217.0],
            "gain": [0.0, 1.0],
            "p95_m": [0.0, 0.0004],
            "p_raw": [0.0001, 0.0476],
            "late_min": [float("nan"), 45.0],
        }
    )
    rows = markdown_table(table, floats="{:.3f}").splitlines()
    assert rows[2] == "| 434 | 0.000 | 0.000 | < 0.001 |  |"
    assert rows[3] == "| 3217 | 1.000 | 0.000 | 0.048 | 45 |"


def test_quoted_numbers_follow_the_decision(tmp_path):
    pd.DataFrame(
        {
            "comparison": ["M vs B3", "Mc vs B3c"],
            "relative_rmse_reduction": [0.0612, 0.0149],
            "ci_low": [0.031, -0.002],
            "ci_high": [0.094, 0.026],
            "p_permutation": [0.0004, 1.0 / 1001.0],
        }
    ).to_csv(tmp_path / "decision.csv", index=False)
    numbers = quoted_numbers(Folder(tmp_path), {"h1_rmse_reduction_percent": 6.12, "clusters": 9})
    assert numbers["h1_rmse_reduction_percent"] == "6.1" and numbers["clusters"] == "9"
    assert numbers["M over B3 percent"] == "6.1" and numbers["M over B3 p"] == "< 0.001"
    assert numbers["Mc over B3c low percent"] == "-0.2" and numbers["Mc over B3c p"] == "= 0.001"
    assert command_name("Mc over B3c low percent") == "ppMcOverBThreecLowPercent"


def test_the_outside_test_answers_beside_the_models_that_decide(tmp_path):
    (tmp_path / "dis").mkdir()
    rows = []
    for question, answer in (("1 Value: how much?", "better"), ("2 Specificity: x", "specific")):
        row: dict[str, object] = {"question": question, "answer": answer, "decided_by": "GRACE-A"}
        for side, value in (("main run", 0.034), ("GRACE-A", 0.041)):
            row |= {f"{side}: value": value, f"{side}: low": 0.012, f"{side}: high": 0.06}
            row[f"{side}: storms"] = 40
        rows.append(row)
    pd.DataFrame(rows).to_csv(tmp_path / "dis/sorular.csv", index=False)
    table, caption = paper_tables(Folder(tmp_path))["dis_sinama"]
    assert table["question"].tolist() == ["1 Value"] * 2 + ["2 Specificity"] * 2
    assert table["forecasts by"].tolist() == ["main run", "GRACE-A"] * 2
    assert table["answer"].tolist() == ["", "better", "", "specific"]
    assert table["value, %"].tolist()[:2] == ["+3.4 [+1.2, +6.0]", "+4.1 [+1.2, +6.0]"]
    assert "unchanged" in caption


def test_a_run_that_knows_fewer_questions_leaves_a_gap(tmp_path):
    (tmp_path / "genis").mkdir()
    table = {
        "question": ["3 Lead: ahead?", "4 Instrument: survives?"],
        "value": [0.0274, float("nan")],
        "ci_low": [0.008, float("nan")],
        "ci_high": [0.046, float("nan")],
    }
    pd.DataFrame(table).to_csv(tmp_path / "genis/sorular.csv", index=False)
    numbers = quoted_numbers(Folder(tmp_path), {})
    assert numbers["lead growth points"] == "2.7" and numbers["lead growth high points"] == "4.6"
    assert numbers["other satellite points"] == numbers["missed energy low points"] == "--"


def test_a_broken_figure_is_named_and_the_others_are_drawn(tmp_path):
    pytest.importorskip("matplotlib")
    gains = {"relative_rmse_reduction": [0.05, 0.02], "ci_low": [0.01, -0.01]}
    (tmp_path / "genis").mkdir()
    pd.DataFrame(gains).to_csv(tmp_path / "lead.csv", index=False)  # half of its columns
    pd.DataFrame(
        {"true_gain": [0.0, 0.05], "n_storms": [26, 26], "share_supported": [0.0, 0.9]}
    ).to_csv(tmp_path / "genis/power.csv", index=False)
    drawn, failed = draw_all(tmp_path)
    assert [f.name for f in drawn] == ["fig13_power.png"] and failed == ["fig05_lead_time"]
    assert "KeyError" in (tmp_path / "sekiller/hata_fig05_lead_time.txt").read_text("utf-8")
    (tmp_path / "lead.csv").unlink()
    assert draw_all(tmp_path)[1] == [] and not list((tmp_path / "sekiller").glob("hata_*"))
