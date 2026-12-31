"""Numbers and tables of a run in the form a manuscript takes.

``sayilar.tex`` defines one command per quoted number, so that a text which says
``\\ppHOneRmseReductionPercent\\,\\%`` follows the results folder when that changes. The tables
come as LaTeX and as Markdown; ``paper/`` holds a frame that takes them in. Nothing here writes
sentences.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from pathlib import Path

import numpy as np
import pandas as pd

from polar_precursor.design.ladder import LADDER, Family
from polar_precursor.experiment.figures import MODEL_NAME, PAIR_NAME, Folder
from polar_precursor.experiment.report import markdown_table

_ESCAPES = (
    ("\\", ""),
    ("_", r"\_"),
    ("%", r"\%"),
    ("&", r"\&"),
    ("#", r"\#"),
    ("|", r"$|$"),
    ("<", r"$<$"),
    (">", r"$>$"),
    ("°", r"$^{\circ}$"),
    ("μ", r"$\mu$"),
    ("σ", r"$\sigma$"),
    ("×", r"$\times$"),
    ("–", "--"),
)
_NUMBER = re.compile(r"[<>]?\s*[+-]?\d[\d.]*")
_LONG_CELL = 45  # characters
_DIGITS = ("Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine")


def command_name(key: str) -> str:
    """``lead_60-105_percent`` -> ``ppLeadSixZeroOneZeroFivePercent`` (letters only)."""
    words = "".join(c if c.isalnum() else " " for c in key).split()
    text = "".join(w[:1].upper() + w[1:] for w in words)
    return "pp" + "".join(_DIGITS[int(c)] if c.isdigit() else c for c in text)


def _escape(text: str) -> str:
    for old, new in _ESCAPES:
        text = text.replace(old, new)
    return text


def _is_number(cells: Iterable[str]) -> bool:
    return all(cell == "" or _NUMBER.fullmatch(cell) for cell in cells)


def latex_table(frame: pd.DataFrame, *, caption: str, label: str) -> str:
    """Words to the left, numbers to the right; needs ``booktabs``, ``adjustbox``, ``tabularx``.

    A column of long words breaks into lines: shrunk to one line, nobody could read it.
    """
    cells = frame.astype(object).where(frame.notna(), "").astype(str)
    long = {c for c in cells.columns if cells[c].str.len().max() > _LONG_CELL}
    align = "".join(
        r">{\raggedright\arraybackslash}X" if c in long else "r" if _is_number(cells[c]) else "l"
        for c in cells.columns
    )
    if long:
        begin, close = [rf"\begin{{tabularx}}{{\linewidth}}{{{align}}}"], [r"\end{tabularx}"]
    else:
        begin = [r"\begin{adjustbox}{max width=\linewidth}", rf"\begin{{tabular}}{{{align}}}"]
        close = [r"\end{tabular}", r"\end{adjustbox}"]
    lines = [
        r"\begin{table}[t]",
        rf"\caption{{{_escape(caption)}}}",
        rf"\label{{{label}}}",
        *begin,
        r"\toprule",
        " & ".join(_escape(str(c)) for c in cells.columns) + r" \\",
        r"\midrule",
    ]
    lines += [
        " & ".join(_escape(v) or "--" for v in row) + r" \\"
        for row in cells.itertuples(index=False)
    ]
    return "\n".join([*lines, r"\bottomrule", *close, r"\end{table}", ""])


def _fixed(values: pd.Series, digits: int) -> list[str]:
    return ["" if pd.isna(v) else f"{v:.{digits}f}" for v in values]


def _percent(table: pd.DataFrame, value: str, low: str, high: str) -> list[str]:
    rows = zip(table[value], table[low], table[high], strict=True)
    return [
        "" if pd.isna(v) else f"{100 * v:+.1f} [{100 * a:+.1f}, {100 * b:+.1f}]" for v, a, b in rows
    ]


def _p(values: pd.Series) -> list[str]:
    """Three digits. The smallest p of 1000 rearrangements, 0.000999, is 0.001 and not below it."""
    return ["" if pd.isna(v) else ("< 0.001" if v < 0.0005 else f"{v:.3f}") for v in values]


_INPUT_NAME = {
    Family.LOW: "own low-latitude passes",
    Family.DRIVERS: "drivers",
    Family.ORACLE: "drivers up to the target time",
    Family.POLAR: "polar passes",
    Family.MID: "one mid-latitude value",
    Family.MID_AFTER: "one later mid-latitude value",
    Family.MID_MATCHED: "matched mid-latitude passes",
    Family.MID_OUT: "outbound mid-latitude passes",
    Family.OLDER: "older low-latitude passes",
    Family.BASELINE: "pre-storm level",
    Family.NONLINEAR: "nonlinear drivers",
}


_MEASURE = {
    1: "M over B3",
    2: "Mc over B3c",
    3: "growth with lead time, to the equator minus to the pole",
    4: "Mo over B3c, polar passes of the other satellite",
    5: "share of 2 left when AE, AL, PC and modelled heating are known",
}


def ladder_table() -> pd.DataFrame:
    """The registered steps and their inputs; geometry is common to all fitted ones."""
    fixed = {"B0": "none: the reference model", "B1": "the last pass of the target's sector"}
    rows = [
        {
            "model": name,
            "inputs": fixed.get(name)
            or ", ".join(_INPUT_NAME[f] for f in spec.families if f != Family.GEOMETRY),
        }
        for name, spec in LADDER.items()
    ]
    return pd.DataFrame(rows)


def paper_tables(folder: Folder) -> dict[str, tuple[pd.DataFrame, str]]:
    """The tables a paper needs, already rounded, with a caption each."""
    out: dict[str, tuple[pd.DataFrame, str]] = {}
    out["merdiven"] = (ladder_table(), "The models. All fitted ones also know the geometry.")
    pool = folder.table("pool")
    if pool is not None:
        shown = pool.rename(columns={"two_satellites": "both sat."})
        out["havuz"] = (shown, "Storm clusters and samples left after each rule of the pool.")
    decision = folder.table("decision")
    if decision is not None:
        shown = pd.DataFrame(
            {
                "hypothesis": decision["hypothesis"],
                "comparison": decision["comparison"],
                "clusters": decision["n_storms"],
                "RMSE reduction, %": _percent(
                    decision, "relative_rmse_reduction", "ci_low", "ci_high"
                ),
                "p (permutation)": _p(decision["p_permutation"]),
                "outcome": decision["outcome"],
            }
        )
        if "rows" in decision.columns:  # runs made before 31 December 2026 did not count them
            shown.insert(3, "forecasts", decision["rows"])
        out["karar"] = (shown, "The registered comparisons and what the decision rule says.")
    asked = folder.table("sorular")
    if asked is not None:
        shown = pd.DataFrame(
            {
                "question": asked["question"].str.split(":").str[0],
                "measure": [_MEASURE[int(q.split()[0])] for q in asked["question"]],
                "value, %": _percent(asked, "value", "ci_low", "ci_high"),
                "clusters": asked["n_storms"],
                "answer": asked["answer"],
            }
        )
        out["sorular"] = (shown, "The research questions, one measure each.")
    verdicts = folder.table("hipotezler")
    if verdicts is not None:
        shown = pd.DataFrame(
            {
                "hypothesis": verdicts["hypothesis"],
                "it says": verdicts["statement"],
                "rule": verdicts["rule"],
                "outcome": verdicts["outcome"],
            }
        )
        out["hipotezler"] = (
            shown,
            "Every hypothesis and its outcome. List and rules were fixed before the main run.",
        )
    fresh = folder.table("unseen")
    if fresh is not None:
        shown = pd.DataFrame({"question": fresh["question"].str.split(":").str[0]})
        if asked is not None and len(asked) == len(fresh):
            shown["all storms, %"] = _percent(asked, "value", "ci_low", "ci_high")
        shown["new storms, %"] = _percent(fresh, "value", "ci_low", "ci_high")
        shown["new clusters"] = fresh["n_storms"]
        shown["answer on them"] = fresh["answer"]
        out["gorulmemis"] = (
            shown,
            "The same models and measures, counting only the errors on storms that the pilot never "
            "saw. Questions 3 and 5 were written after looking at the others.",
        )
    ahead = folder.table("l1_lead")
    if ahead is not None and asked is not None and len(asked) == len(ahead):
        shown = pd.DataFrame(
            {
                "question": asked["question"].str.split(":").str[0],
                "wind that has arrived, %": _percent(asked, "value", "ci_low", "ci_high"),
                "wind that L1 has measured, %": _percent(ahead, "value", "ci_low", "ci_high"),
                "answer with the latter": ahead["answer"],
            }
        )
        out["l1_onculugu"] = (
            shown,
            "The questions once more with every model, the baselines included, knowing the solar "
            "wind that L1 had measured by the time of the forecast but that had not arrived yet.",
        )
    beside = folder.table("engineering")
    if beside is not None:
        out["muhendislik"] = (
            _beside(beside, folder.table("orbit")),
            "This work and the published models on the same passes: RMS error of ln density, all "
            "lead times and the shortest and longest; relative error of the drag; error and bias "
            "on the highest pass of a storm; along-track error of CHAMP after 4.5 h. Published "
            "models as they are and recalibrated on the last pass of the same satellite.",
        )
    added = folder.table("added")
    if added is not None:
        shown = pd.DataFrame(
            {
                "baseline": [PAIR_NAME.get(str(b), str(b)) for b in added["baseline"]],
                "RMSE × 100": _fixed(100 * added["rmse_baseline"], 2),
                "reduction, %": _percent(added, "relative_rmse_reduction", "ci_low", "ci_high"),
                "p (Holm)": _p(added["p_holm"]),
            }
        )
        out["ek_kazanc"] = (shown, "RMSE of each baseline and what the polar passes take off it.")
    models = folder.table("models")
    if models is not None:
        shown = pd.DataFrame(
            {
                "model": [
                    MODEL_NAME.get(str(m).removesuffix(" trees"), str(m).removesuffix(" trees"))
                    + (", boosted trees" if str(m).endswith("trees") else "")
                    for m in models["model"]
                ],
                "RMSE × 100": _fixed(100 * models["rmse"], 2),
                "μ(o/m)": _fixed(models["mu_o_over_m"], 3),
                "σ, %": _fixed(models["sigma_percent"], 1),
                "R": _fixed(models["correlation"], 3),
            }
        )
        out["modeller"] = (shown, "All forecasts on the same passes, storms weighted equally.")
    orbit = folder.table("orbit")
    if orbit is not None:
        part = orbit[orbit["satellite"] == "both"]
        columns = [c for c in part.columns if c.startswith("rms_m ")]
        shown = pd.DataFrame({"model": [MODEL_NAME.get(str(m), str(m)) for m in part["model"]]})
        for column in columns:
            shown[f"{column.removeprefix('rms_m ')}, m"] = _fixed(part[column], 2)
        out["yorunge"] = (
            shown,
            "Along-track error after 4.5 h from the low-latitude forecast error.",
        )
    outside = folder.run_dir / "dis/sorular.csv"
    if outside.exists():
        out["dis_sinama"] = (
            _outside(pd.read_csv(outside)),
            "Models learned from the storms of the main run, unchanged, on those of the next "
            "solar cycle. The last two questions in percentage points.",
        )
    return out


def _beside(table: pd.DataFrame, orbit: pd.DataFrame | None) -> pd.DataFrame:
    """One line per forecast: how wrong the density, the drag, the peak and the orbit are."""
    whole = table[table["lead_bin"] == "all"].reset_index(drop=True)
    by_lead = table.pivot(index="model", columns="lead_bin", values="error_percent")
    bins = sorted((b for b in by_lead.columns if b != "all"), key=lambda b: int(b.split("-")[0]))
    out = pd.DataFrame(
        {
            "model": [MODEL_NAME.get(str(m), str(m)) for m in whole["model"]],
            "density, %": _fixed(whole["error_percent"], 1),
        }
    )
    for name in (bins[0], bins[-1]):
        out[f"{name} min"] = _fixed(by_lead[name].reindex(whole["model"]), 1)
    out["drag, %"] = _fixed(whole["drag_percent"], 1)
    out["peak, %"] = _fixed(whole["peak_percent"], 1)
    out["peak bias, %"] = [f"{v:+.1f}" for v in whole["peak_bias_percent"]]
    if orbit is not None:
        both = orbit[orbit["satellite"] == "both"].set_index("model")["rms_m CHAMP"]
        out["track, m"] = _fixed(both.reindex(whole["model"]), 1)
    return out


def _outside(answers: pd.DataFrame) -> pd.DataFrame:
    """The table of the outside test (``experiment.external``): a row per question and set of
    models, the answer beside the models that give it."""
    sides = [c.removesuffix(": value") for c in answers.columns if c.endswith(": value")]
    parts = [
        pd.DataFrame(
            {
                "question": answers["question"].str.split(":").str[0],
                "forecasts by": side,
                "value, %": _percent(answers, f"{side}: value", f"{side}: low", f"{side}: high"),
                "clusters": answers[f"{side}: storms"],
                "answer": answers["answer"].where(answers["decided_by"] == side, ""),
            }
        )
        for side in sides
    ]
    return pd.concat(parts).sort_index(kind="stable").reset_index(drop=True)


def quoted_numbers(folder: Folder, numbers: dict[str, object]) -> dict[str, str]:
    """What a text may quote: the numbers of the run and the outcome of every registered pair."""
    out = {
        key: f"{value:.1f}" if key.endswith("_percent") and isinstance(value, float) else str(value)
        for key, value in numbers.items()
    }
    decision = folder.table("decision")
    if decision is not None:
        for row in decision.to_dict("records"):
            name = str(row["comparison"]).replace(" vs ", " over ")
            for part, column in (("", "relative_rmse_reduction"), ("low ", "ci_low")):
                out[f"{name} {part}percent"] = f"{100 * row[column]:.1f}"
            out[f"{name} high percent"] = f"{100 * row['ci_high']:.1f}"
            p = _p(pd.Series([row["p_permutation"]]))[0]
            out[f"{name} p"] = p if p.startswith("<") else f"= {p}"  # the text says: p \\pp...P
    asked = folder.table("sorular")
    if asked is not None:
        for number, name in ((3, "lead growth"), (4, "other satellite"), (5, "missed energy")):
            rows = asked[asked["question"].str.startswith(str(number))]
            for part, column in (("", "value"), ("low ", "ci_low"), ("high ", "ci_high")):
                # a run of older code knows fewer questions
                value = float("nan") if rows.empty else float(rows[column].iloc[0])
                out[f"{name} {part}points"] = f"{100 * value:.1f}" if np.isfinite(value) else "--"
    return out


def write_assets(run_dir: Path) -> list[Path]:
    """``makale/`` below the run folder: number commands and tables."""
    folder = Folder(run_dir)
    out = run_dir / "makale"
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    numbers = run_dir / "numbers.json"
    if numbers.exists():
        values = json.loads(numbers.read_text(encoding="utf-8"))
        lines = [f"% {run_dir.name}; generated by polar_precursor.experiment.assets, do not edit"]
        if folder.mark:
            lines.append(f"% {folder.mark}")
        lines += [
            rf"\newcommand{{\{command_name(key)}}}{{{_escape(value)}}} % {key}"
            for key, value in quoted_numbers(folder, values).items()
        ]
        target = out / "sayilar.tex"
        target.write_text("\n".join(lines) + "\n", encoding="utf-8")
        written.append(target)
    for name, (table, caption) in paper_tables(folder).items():
        note = f" {folder.mark}." if folder.mark and name != "merdiven" else ""
        tex, md = out / f"tablo_{name}.tex", out / f"tablo_{name}.md"
        tex.write_text(
            latex_table(table, caption=caption + note, label=f"tab:{name}"), encoding="utf-8"
        )
        md.write_text(
            f"{caption}{note}\n\n{markdown_table(table, floats='{:g}')}\n", encoding="utf-8"
        )
        written += [tex, md]
    return written


__all__ = [
    "command_name",
    "ladder_table",
    "latex_table",
    "paper_tables",
    "quoted_numbers",
    "write_assets",
]
