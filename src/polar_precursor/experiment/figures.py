"""Figures of a run, drawn from its CSV files and from nothing else.

Every figure reads the table that the report prints, so a figure cannot show a number that is not
in the results folder. A figure whose table is missing is skipped. Runs on synthetic files are
marked as such inside the picture, exploratory runs too: a picture is copied without its folder.

Colours follow what is shown, not its rank: blue is the polar cap and every model that sees it,
grey a baseline without it, aqua the mid latitudes and their control, orange the nonlinear
baseline. The three hues are told apart by all common forms of colour blindness.
"""

from __future__ import annotations

import json
import traceback
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from polar_precursor.experiment.external import AS_IS_NAME

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, SOFT, GREY, GRID = "#191919", "#666666", "#9c9c9c", "#e4e4e4"
WIDE = 6.7  # inches: 17 cm, two columns of a Copernicus journal
PAIR_COLOUR = {"B3": BLUE, "B3m": AQUA, "B3c": ORANGE}
PAIR_NAME = {
    "B3": "linear drivers + own history (B3)",
    "B3m": "B3 + matched mid latitudes",
    "B3n": "B3 + nonlinear drivers",
    "B3c": "full control: low and middle latitudes (B3c)",
    "B3a": "B3 + auroral indices",
    "B3h": "B3 + modelled polar heating",
    "B3e": "B3 + published models",
    "B3g": "full control + indices and heating",
    "B3x": "B3 + all of these",
    "B2": "own history only, no solar wind",
    "B3 trees": "B3 inputs, boosted trees",
    "B3m trees": "mid-latitude inputs, boosted trees",
    "D": "drivers only",
}
MODEL_NAME = {
    "B0": "quiet reference (NRLMSIS 2.1)",
    "B1": "persistence of the last pass",
    "B2": "own history",
    "B2p": "own history + polar",
    "D": "drivers",
    "Db": "drivers + pre-storm level",
    "B3": "B3: drivers + own history",
    "B3k": "B3 with drivers up to the target time",
    "B3m": "B3 + mid latitudes",
    "B3n": "B3 + nonlinear drivers",
    "B3c": "full control (low and middle latitudes)",
    "B3a": "B3 + auroral indices",
    "B3h": "B3 + polar heating",
    "B3e": "B3 + published models",
    "B3g": "full control + indices and heating",
    "B3x": "B3 + everything but polar",
    "M": "M: B3 + polar",
    "Mm": "B3 + mid latitudes + polar",
    "Mn": "B3 + nonlinear drivers + polar",
    "Mc": "full control + polar",
    "Ma": "auroral indices + polar",
    "Mh": "polar heating + polar",
    "Me": "published models + polar",
    "Mg": "full control + indices, heating + polar",
    "Mx": "everything + polar",
}


def plotting() -> Any:
    """matplotlib's pyplot with the type, colours and lines of this project."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "Helvetica", "Liberation Sans", "DejaVu Sans"],
            "font.size": 8.0,
            "axes.titlesize": 8.5,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.labelcolor": INK,
            "axes.edgecolor": GREY,
            "axes.linewidth": 0.6,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "axes.axisbelow": True,
            "grid.color": GRID,
            "grid.linewidth": 0.6,
            "text.color": INK,
            "xtick.color": SOFT,
            "ytick.color": SOFT,
            "xtick.labelcolor": INK,
            "ytick.labelcolor": INK,
            "legend.frameon": False,
            "legend.fontsize": 7.5,
            "lines.linewidth": 1.6,
            "lines.solid_capstyle": "round",
            "figure.dpi": 100,
            "savefig.dpi": 220,
            "pdf.fonttype": 42,
        }
    )
    return plt


class Folder:
    """The tables of a run and how its figures must be marked."""

    def __init__(self, run_dir: Path) -> None:
        self.run_dir = run_dir
        self.out = run_dir / "sekiller"
        manifest = run_dir / "manifest.json"
        facts = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {}
        self.mark = ""
        if facts.get("synthetic"):
            self.mark = "SYNTHETIC DATA, NOT A RESULT"
        elif run_dir.name.startswith("kesif"):
            self.mark = "exploratory: storms of the pilot"

    def table(self, name: str) -> pd.DataFrame | None:
        for path in (self.run_dir / "genis" / f"{name}.csv", self.run_dir / f"{name}.csv"):
            if path.exists():
                try:
                    frame = pd.read_csv(path)
                except pd.errors.EmptyDataError:
                    return None
                return None if frame.empty else frame
        return None

    def save(self, figure: Any, name: str) -> Path:
        self.out.mkdir(parents=True, exist_ok=True)
        if self.mark:
            # Below the canvas: the tight bounding box grows to take it in.
            figure.text(0.995, -0.01, self.mark, ha="right", va="top", fontsize=6.5, color=SOFT)
        figure.savefig(self.out / f"{name}.png", bbox_inches="tight", pad_inches=0.06)
        figure.savefig(self.out / f"{name}.pdf", bbox_inches="tight", pad_inches=0.06)
        return self.out / f"{name}.png"


def _wash(ax: Any, x: Any, table: pd.DataFrame, colour: str, *, scale: float = 100.0) -> None:
    """The interval of a line as a light area in the line's colour."""
    low, high = scale * table["ci_low"], scale * table["ci_high"]
    ax.fill_between(x, low, high, color=colour, alpha=0.12, linewidth=0)


def _forest(
    ax: Any,
    labels: Sequence[str],
    value: np.ndarray,
    low: np.ndarray,
    high: np.ndarray,
    colours: Sequence[str],
    *,
    minimum: float | None = 0.03,
    offsets: np.ndarray | None = None,
    numbers: bool = True,
    size: float = 6.5,
) -> None:
    """Point and interval per row, in percent, first row on top."""
    y = -np.arange(len(value), dtype=np.float64) if offsets is None else offsets
    ax.axvline(0.0, color=SOFT, linewidth=0.8, zorder=1)
    if minimum is not None:
        ax.axvline(100 * minimum, color=SOFT, linewidth=1.0, linestyle=(0, (5, 3)), zorder=1)
    for row, colour in enumerate(colours):
        ax.plot(
            [100 * low[row], 100 * high[row]],
            [y[row]] * 2,
            color=colour,
            linewidth=1.8,
            zorder=2,
        )
        ax.plot(
            100 * value[row],
            y[row],
            "o",
            color=colour,
            markersize=size,
            markeredgecolor="white",
            markeredgewidth=0.15 * size,
            zorder=3,
        )
        if numbers:
            ax.annotate(
                f"{100 * value[row]:+.1f}",
                (1.0, y[row]),
                xycoords=("axes fraction", "data"),
                xytext=(4, 0),
                textcoords="offset points",
                va="center",
                fontsize=7.5,
                color=INK,
            )
    ax.set_yticks(y if offsets is None else [], labels if offsets is None else [])
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="y", visible=False)
    ax.spines["left"].set_visible(False)
    ax.set_ylim(y.min() - 0.7, y.max() + 0.7)
    if minimum is not None:
        ax.annotate(
            f"smallest effect\nthat counts, {100 * minimum:g}%",
            (100 * minimum, 1.0),
            xycoords=("data", "axes fraction"),
            xytext=(3, 1),
            textcoords="offset points",
            fontsize=6.5,
            color=SOFT,
            va="bottom",
        )


def _epoch(folder: Folder, plt: Any) -> Any | None:
    table = folder.table("epoch_curves")
    if table is None:
        return None
    epochs = list(dict.fromkeys(table["epoch"]))[:2]
    figure, axes = plt.subplots(
        1, len(epochs), figsize=(WIDE, 2.7), sharey=True, squeeze=False, constrained_layout=True
    )
    looks = {
        "polar": (BLUE, "polar cap, |lat| > 63°"),
        "mid": (AQUA, "40-55°"),
        "low": (INK, "|lat| < 30°"),
    }
    for ax, epoch in zip(axes[0], epochs, strict=True):
        for band, (colour, label) in looks.items():
            part = table[(table["epoch"] == epoch) & (table["band"] == band)]
            if part.empty:
                continue
            _wash(ax, part["hour"], part, colour, scale=1.0)
            ax.plot(part["hour"], part["mean"], color=colour, label=label)
        ax.axvline(0.0, color=SOFT, linewidth=0.8)
        ax.set_xlabel(f"hours after {epoch}")
        ax.set_title(epoch[0].upper() + epoch[1:])
    axes[0][0].set_ylabel("ln(density / quiet) above\nthe pre-storm level")
    figure.legend(*axes[0][0].get_legend_handles_labels(), loc="outside upper right", ncols=3)
    return figure


def _with_holes(part: pd.DataFrame, limit_h: float = 4.0) -> pd.DataFrame:
    """The rows and an empty one inside every gap, so that no line crosses missing days."""
    late = part["target_mid_utc"].diff() > pd.Timedelta(limit_h, unit="h")
    hole = part.loc[late, ["target_mid_utc"]] - pd.Timedelta(1, unit="min")
    return pd.concat([part, hole]).sort_values("target_mid_utc")


def _storm(folder: Folder, plt: Any) -> Any | None:
    table = folder.table("example_storm")
    if table is None:
        return None
    table["target_mid_utc"] = pd.to_datetime(table["target_mid_utc"], utc=True, format="ISO8601")
    sides = [s for s in ("ascending", "descending") if (table["target_direction"] == s).any()]
    figure, axes = plt.subplots(
        len(sides), 1, figsize=(WIDE, 1.9 * len(sides) + 0.5), sharex=True, squeeze=False,
        constrained_layout=True,
    )  # fmt: skip
    for ax, side in zip(axes[:, 0], sides, strict=True):
        part = _with_holes(table[table["target_direction"] == side])
        when = part["target_mid_utc"].dt.tz_localize(None)
        ax.plot(when, np.exp(part["target_value"]), color=INK, linewidth=0.9, alpha=0.45)
        ax.plot(
            when, np.exp(part["target_value"]), "o", color=INK, markersize=3.6, label="measured",
            markeredgewidth=0,
        )  # fmt: skip
        for name, colour, label in (("B3", GREY, "B3"), ("M", BLUE, "M, with polar passes")):
            if name in part:
                ax.plot(when, np.exp(part[name]), color=colour, label=label)
        ax.set_title(f"{side.capitalize()} passes")
        ax.set_ylabel("density / quiet")
    axes[0][0].legend(loc="upper right", ncols=3)
    cluster, satellite = int(table["cluster"].iloc[0]), str(table["satellite"].iloc[0])
    begin = table["target_mid_utc"].min()
    axes[-1][0].set_xlabel(
        f"{satellite}, storm of {begin:%d %b %Y} (cluster {cluster}); forecasts issued 1.75 to "
        "3.25 h before the pass"
    )
    figure.autofmt_xdate(rotation=0, ha="center")
    return figure


def _model_name(model: str) -> str:
    base = model.removesuffix(" trees")
    return MODEL_NAME.get(base, base) + (", boosted trees" if base != model else "")


def _models(folder: Folder, plt: Any) -> Any | None:
    table = folder.table("models")
    if table is None:
        return None
    # The quiet reference and the uncorrected models are far off the scale of the others.
    base = float(table.loc[table["model"] == "B3", "rmse"].iloc[0])
    shown = table[table["rmse"] <= 2.2 * base].reset_index(drop=True)
    left_out = table[table["rmse"] > 2.2 * base]
    figure, ax = plt.subplots(figsize=(WIDE, 0.19 * len(shown) + 0.9), constrained_layout=True)
    y = -np.arange(len(shown), dtype=np.float64)
    names = [MODEL_NAME.get(str(m).replace(" trees", ""), str(m)) for m in shown["model"]]
    names = [
        n + (", boosted trees" if str(m).endswith("trees") else "")
        for n, m in zip(names, shown["model"], strict=True)
    ]  # noqa: E501
    for row, (model, kind, rmse) in enumerate(
        zip(shown["model"], shown["kind"], shown["rmse"], strict=True)
    ):
        polar = str(model).startswith("M") or model == "B2p"
        colour = BLUE if polar else GREY
        hollow = kind == "measured indices"
        ax.plot([0.0, 100 * rmse], [y[row]] * 2, color=GRID, linewidth=0.8, zorder=1)
        ax.plot(
            100 * rmse, y[row], "o", markersize=6.0, zorder=3,
            markerfacecolor="white" if hollow else colour,
            markeredgecolor=colour if hollow else "white",
            markeredgewidth=1.4 if hollow else 1.0,
        )  # fmt: skip
    ax.set_yticks(y, names)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="y", visible=False)
    ax.spines["left"].set_visible(False)
    ax.set_xlim(left=max(0.0, 100 * float(shown["rmse"].min()) * 0.75))
    ax.set_xlabel("RMSE of ln density, 1/100 (about percent of the density); storms weigh equally")
    from matplotlib.lines import Line2D

    marks = [
        Line2D([], [], marker="o", linestyle="", color=BLUE, label="sees polar passes"),
        Line2D([], [], marker="o", linestyle="", color=GREY, label="does not"),
        Line2D(
            [], [], marker="o", linestyle="", markerfacecolor="white", markeredgecolor=GREY,
            markeredgewidth=1.4, label="uses indices measured after t0",
        ),
    ]  # fmt: skip
    ax.legend(handles=marks, loc="upper right")
    if len(left_out):
        text = "; ".join(
            f"{MODEL_NAME.get(str(m), str(m))} {100 * r:.0f}"
            for m, r in zip(left_out["model"], left_out["rmse"], strict=True)
        )
        ax.set_title(
            "Off the scale: " + text, fontsize=6.5, fontweight="normal", color=SOFT, wrap=True
        )
    return figure


def _added(folder: Folder, plt: Any) -> Any | None:
    table = folder.table("added")
    if table is None:
        return None
    figure, ax = plt.subplots(figsize=(WIDE, 0.27 * len(table) + 0.8), constrained_layout=True)
    colours = [PAIR_COLOUR.get(str(b), SOFT) for b in table["baseline"]]
    _forest(
        ax,
        [PAIR_NAME.get(str(b), str(b)) for b in table["baseline"]],
        table["relative_rmse_reduction"].to_numpy(),
        table["ci_low"].to_numpy(),
        table["ci_high"].to_numpy(),
        colours,
    )
    ax.set_xlabel(
        "what the polar passes take off the RMSE of this baseline, percent (95% interval)"
    )
    return figure


def _lead(folder: Folder, plt: Any) -> Any | None:
    table, control = folder.table("lead"), folder.table("lead_control")
    if table is None:
        return None
    figure, ax = plt.subplots(figsize=(0.62 * WIDE, 2.7), constrained_layout=True)
    ax.axhline(0.0, color=SOFT, linewidth=0.8)
    for part, shift in ((table, -0.09), (control, 0.09)):
        if part is None:
            continue
        order = part["lead_bin"].str.split("-").str[0].astype(float).argsort()
        part = part.iloc[order].reset_index(drop=True)
        x = np.arange(len(part)) + (0.0 if control is None else shift)
        colour = PAIR_COLOUR[str(part["reference"].iloc[0])]
        ax.vlines(x, 100 * part["ci_low"], 100 * part["ci_high"], color=colour, linewidth=1.8)
        ax.plot(
            x, 100 * part["relative_rmse_reduction"], "o", color=colour, markersize=6.5,
            markeredgecolor="white", markeredgewidth=1.0,
            label=f"{part['candidate'].iloc[0]} over {part['reference'].iloc[0]}",
        )  # fmt: skip
        ax.set_xticks(np.arange(len(part)), part["lead_bin"])
    ax.margins(y=0.08)
    ax.grid(axis="x", visible=False)
    ax.set_xlabel("lead time, minutes")
    ax.set_ylabel("RMSE reduction, %")
    if control is not None:
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.14), ncols=2)
    return figure


def _direction(folder: Folder, plt: Any) -> Any | None:
    """Research question 3: the gain each way against the lead time, over the full control."""
    table = folder.table("direction_lead")
    if table is None:
        return None
    table = table[table["baseline"] == "B3c"]
    figure, ax = plt.subplots(figsize=(0.62 * WIDE, 2.7), constrained_layout=True)
    ax.axhline(0.0, color=SOFT, linewidth=0.8)
    ways = (
        ("pole to equator", ORANGE, -0.09, "polar passes, forecast of low latitudes"),
        ("equator to pole", GREY, 0.09, "low-latitude passes, forecast of the polar cap"),
    )
    for way, colour, shift, label in ways:
        part = table[table["direction"] == way].reset_index(drop=True)
        x = np.arange(len(part)) + shift
        gain = 100 * part["relative_rmse_reduction"]
        ax.plot(x, gain, color=colour, linewidth=1.2, alpha=0.6)
        ax.vlines(x, 100 * part["ci_low"], 100 * part["ci_high"], color=colour, linewidth=1.8)
        ax.plot(
            x, gain, "o", color=colour, markersize=6.5, markeredgecolor="white",
            markeredgewidth=1.0, label=label,
        )  # fmt: skip
        ax.set_xticks(np.arange(len(part)), part["lead_bin"])
    ax.margins(y=0.08)
    ax.grid(axis="x", visible=False)
    ax.set_xlabel("lead time, minutes")
    ax.set_ylabel("RMSE reduction over\nthe full control, %")
    ax.legend(loc="lower left", bbox_to_anchor=(0.0, 1.0), ncols=1)
    return figure


#: The nearer the pole, the darker; the low latitudes keep the grey they have in fig16.
LATITUDE_COLOUR = {
    "< 30": GREY,
    "30-40": "#8fc1f2",
    "40-55": "#4c97e4",
    "55-63": "#1f66b8",
    "> 63": "#0d3263",
}


def _latitudes(folder: Folder, plt: Any) -> Any | None:
    """Eight more passes from one latitude: what each is worth, and the cap against the middle."""
    table, shift = folder.table("latitudes"), folder.table("latitudes_shift")
    if table is None or shift is None:
        return None
    figure, axes = plt.subplots(
        1, 3, figsize=(WIDE, 2.7), width_ratios=(1.12, 1.12, 0.9), constrained_layout=True
    )
    axes[1].sharey(axes[0])
    clear = {"facecolor": "white", "edgecolor": "none", "pad": 0.8}
    panels = (
        ("pole to equator", "Forecast of low latitudes"),
        ("equator to pole", "Forecast of the polar cap"),
    )
    for ax, (way, title) in zip(axes[:2], panels, strict=True):
        ends = []
        for source, part in table[table["direction"] == way].groupby("source_deg", sort=False):
            hours, gain = _hours(part["lead_bin"]), 100 * part["relative_rmse_reduction"]
            look = {"color": LATITUDE_COLOUR[str(source)], "zorder": 3}
            ax.plot(hours, gain, linewidth=2.0, **look)
            ax.plot(hours, gain, "o", markersize=5.5, markeredgecolor="white", **look)
            ends.append((float(gain.iloc[-1]), f"{source}°"))
        for height, (_, name) in zip(_apart([y for y, _ in ends], 1.2), ends, strict=True):
            ax.text(4.42, height, name, va="center", fontsize=7.5, color=INK, bbox=clear)
        ax.set(title=title, xlim=(1.0, 5.4))
    axes[0].set_ylabel("RMSE reduction by eight more\npasses at one latitude, %")
    bottom, top = axes[0].get_ylim()
    axes[0].set_ylim(bottom - 0.9, top)  # room for the lowest label
    ahead = shift[(shift["direction"] == "pole to equator") & ~shift["lead_bin"].str.contains(" ")]
    hours, colour = _hours(ahead["lead_bin"]), LATITUDE_COLOUR["> 63"]
    ax = axes[2]
    ax.vlines(hours, 100 * ahead["ci_low"], 100 * ahead["ci_high"], color=colour, linewidth=1.8)
    ax.plot(
        hours, 100 * ahead["difference"], "o", color=colour, markersize=6.0,
        markeredgecolor="white", markeredgewidth=1.0,
    )  # fmt: skip
    ax.set(title="> 63° minus 40-55°", xlim=(1.0, 4.65), ylabel="points, 95 % interval")
    for ax in axes:
        ax.axhline(0.0, color=SOFT, linewidth=0.8)
        ax.set_xticks((1, 2, 3, 4))
        ax.grid(axis="x", visible=False)
        ax.set_xlabel("lead time, hours")
    return figure


def _new_cycle(folder: Folder, plt: Any) -> Any | None:
    """The four numbers on the storms of the next cycle, and the gain of every storm."""
    answers = folder.table("dis/sorular")
    if answers is None:
        return None
    sides = [c.removesuffix(": value") for c in answers.columns if c.endswith(": value")]
    looks: dict[str, str] = {}
    for side in sides:  # the models of the main run as they are: the colour of theirs, hollow
        same = side.removesuffix(AS_IS_NAME)
        looks[side] = looks.get(same, (GREY, BLUE, AQUA, ORANGE)[len(set(looks.values())) % 4])
    figure, (left, right) = plt.subplots(
        1, 2, figsize=(WIDE, 3.3), width_ratios=(1.25, 1.0), constrained_layout=True
    )
    names = ("Gain from\npolar passes", "Specific to\nthe polar cap", "Lead", "Latitude")
    left.axvline(0.0, color=SOFT, linewidth=0.8, zorder=1)
    for k, side in enumerate(sides):
        height = -np.arange(len(answers)) + 0.3 - 0.15 * k
        hollow = side.endswith(AS_IS_NAME)
        value, low, high = (
            100 * answers[f"{side}: {part}"].to_numpy(dtype=np.float64)
            for part in ("value", "low", "high")
        )
        left.hlines(height, low, high, color=looks[side], linewidth=1.8, zorder=2)
        left.plot(
            value, height, "o", color="white" if hollow else looks[side], markersize=5.5,
            markeredgecolor=looks[side] if hollow else "white",
            markeredgewidth=1.4 if hollow else 0.8, zorder=3, label=side,
        )  # fmt: skip
    left.set_yticks(-np.arange(len(answers)), names[: len(answers)])
    left.tick_params(axis="y", length=0)
    left.grid(axis="y", visible=False)
    left.spines["left"].set_visible(False)
    left.set_xlabel("percent; for the last two percentage points")
    left.set_title("The four numbers")
    figure.legend(*left.get_legend_handles_labels(), loc="outside upper left", ncols=3)
    first = str(json.loads((folder.run_dir / "manifest.json").read_text("utf-8"))["learn_from"][0])
    storms = folder.table(f"dis/{first}/storms")
    if storms is None or "min_symh_nt" not in storms:
        return figure
    gain = 100 * storms["gain_M_over_B3"]
    right.axhline(0.0, color=SOFT, linewidth=0.8, zorder=1)
    right.plot(
        -storms["min_symh_nt"], gain, "o", color=BLUE, markersize=5.0, markeredgecolor="white",
        markeredgewidth=0.8, zorder=3,
    )  # fmt: skip
    for row in storms["min_symh_nt"].nsmallest(3).index:
        right.annotate(
            f"{pd.Timestamp(storms['first_t0_utc'][row]):%d %b %Y}",
            (-storms["min_symh_nt"][row], gain[row]),
            xytext=(-4, 6), textcoords="offset points", ha="right", fontsize=6.5, color=SOFT,
        )  # fmt: skip
    right.set_xlabel("strength of the storm, -SYM-H (nT)")
    right.set_ylabel("RMSE reduction by polar passes, %")
    right.set_title("Every new storm, fixed models")
    return figure


def _hours(bins: pd.Series) -> np.ndarray:
    """The middle of lead-time bins like ``60-105``, in hours."""
    edges = bins.str.split("-", expand=True).astype(np.float64)
    return np.asarray(edges.mean(axis=1) / 60.0)


def _apart(heights: list[float], gap: float) -> list[float]:
    """The heights of labels, moved so that neighbours are at least ``gap`` apart."""
    order = np.argsort(heights)
    out = np.asarray(heights, dtype=np.float64)
    for _ in range(50):
        for low, high in zip(order[:-1], order[1:], strict=True):
            short = gap - (out[high] - out[low])
            if short > 1e-9:
                out[low] -= short / 2
                out[high] += short / 2
    return [float(height) for height in out]


def _latency(folder: Folder, plt: Any) -> Any | None:
    table = folder.table("latency")
    if table is None:
        return None
    pair = table[(table["baseline"] == "B3c") & (table["candidate"] == "Mc")]
    late = pair[pair["situation"] == "all density data"].sort_values("latency_min")
    only = pair[pair["situation"] == "polar passes only"].sort_values("latency_min")
    drivers = table[(table["baseline"] == "D") & (table["latency_min"] == 0.0)]
    figure, axes = plt.subplots(1, 2, figsize=(WIDE, 2.7), constrained_layout=True)
    ticks = late["latency_min"].to_numpy()
    x = np.arange(len(ticks))
    names = ["0" if t == 0 else (f"{t:g} min" if t < 120 else f"{t / 60:g} h") for t in ticks]
    ax = axes[0]
    ax.plot(x, 100 * late["rmse_baseline"], color=GREY, marker="o", markersize=4.5, label="B3c")
    ax.plot(x, 100 * late["rmse_candidate"], color=BLUE, marker="o", markersize=4.5, label="Mc")
    if not drivers.empty:
        level = 100 * float(drivers["rmse_baseline"].iloc[0])
        ax.axhline(level, color=SOFT, linewidth=1.2, linestyle=(0, (5, 3)))
        ax.annotate(
            "drivers only, no density data", (0.0, level), xytext=(0, 3), fontsize=6.5,
            textcoords="offset points", color=SOFT,
        )  # fmt: skip
    ax.set_xticks(x, names)
    ax.set_ylabel("RMSE of ln density, 1/100")
    ax.set_title("Error when all density data are late")
    ax.legend(loc="lower right")
    ax = axes[1]
    ax.axhline(0.0, color=SOFT, linewidth=0.8)
    for part, colour, label in (
        (late, BLUE, "all density data late"),
        (only, ORANGE, "only the polar passes late"),
    ):
        if part.empty:
            continue
        where = np.searchsorted(ticks, part["latency_min"].to_numpy())
        ax.fill_between(
            where,
            100 * part["ci_low"],
            100 * part["ci_high"],
            color=colour,
            alpha=0.12,
            linewidth=0,
        )
        ax.plot(
            where, 100 * part["relative_rmse_reduction"], color=colour, marker="o", markersize=4.5,
            label=label,
        )  # fmt: skip
    ax.set_xticks(x, names)
    ax.set_ylabel("RMSE reduction of Mc over B3c, %")
    ax.set_title("Gain from the polar passes")
    ax.legend(loc="upper right")
    for ax in axes:
        ax.set_xlabel("time from the end of a pass to its use")
        ax.grid(axis="x", visible=False)
    return figure


def _travel(folder: Folder, plt: Any) -> Any | None:
    table = folder.table("travel_lags")
    if table is None:
        return None
    figure, ax = plt.subplots(figsize=(0.62 * WIDE, 2.6), constrained_layout=True)
    ax.axhline(0.0, color=SOFT, linewidth=0.8)
    ax.axvline(0.0, color=SOFT, linewidth=0.8)
    _wash(ax, table["lag_h"], table, BLUE, scale=1.0)
    ax.plot(
        table["lag_h"], table["correlation"], "o", color=GREY, markersize=3.0, markeredgewidth=0,
        label="every half orbit",
    )  # fmt: skip
    ax.plot(
        table["orbit_lag_h"], table["correlation_orbit"], color=BLUE, label="mean over an orbit"
    )
    found = folder.table("travel_time")
    if found is not None and np.isfinite(found["lag_h"].iloc[0]):
        row = found.iloc[0]
        level = float(row["correlation"])
        ax.hlines(level, row["lag_ci_low"], row["lag_ci_high"], color=INK, linewidth=1.4)
        ax.plot(
            row["lag_h"], level, "o", color=BLUE, markersize=6.5, markeredgecolor="white", zorder=5
        )
        ax.annotate(
            f"{row['lag_h']:.1f} h [{row['lag_ci_low']:.1f}, {row['lag_ci_high']:.1f}]",
            (row["lag_h"], level), xytext=(0, 9), textcoords="offset points", ha="center",
        )  # fmt: skip
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncols=2)
    ax.set_xlabel("hours from the polar pass to the low-latitude pass")
    ax.set_ylabel("correlation of what the\ndrivers do not explain")
    return figure


def _conditions(folder: Folder, plt: Any) -> Any | None:
    table = folder.table("conditions")
    if table is None:
        return None
    table = table[table["baseline"].isin(["B3", "B3c"])]  # the registered pairs; the rest is in csv
    pairs = list(dict.fromkeys(zip(table["baseline"], table["with_polar"], strict=True)))
    y, labels, heads = [], [], []
    position = 0.0
    for question, part in table.groupby("question", sort=False):
        heads.append((position, str(question)))
        position -= 1.0
        for level in dict.fromkeys(part["level"]):
            y.append(position)
            labels.append(str(level))
            position -= 1.0
        position -= 0.4
    figure, ax = plt.subplots(figsize=(WIDE, 0.19 * -position + 0.9), constrained_layout=True)
    place = dict(zip(((q, lv) for q, lv in _levels(table)), y, strict=True))
    for number, (reference, candidate) in enumerate(pairs):
        rows = table[table["baseline"] == reference]
        shift = 0.0 if len(pairs) == 1 else 0.17 * (1 - 2 * number)
        _forest(
            ax,
            [],
            rows["relative_rmse_reduction"].to_numpy(),
            rows["ci_low"].to_numpy(),
            rows["ci_high"].to_numpy(),
            [PAIR_COLOUR.get(str(reference), SOFT)] * len(rows),
            offsets=np.array(
                [place[key] + shift for key in zip(rows["question"], rows["level"], strict=True)]
            ),
            numbers=len(pairs) == 1,
            size=4.5,
        )
        ax.plot(
            [], [], "o", color=PAIR_COLOUR.get(str(reference), SOFT),
            label=f"{candidate} over {reference}",
        )  # fmt: skip
    ax.legend(loc="upper right", bbox_to_anchor=(0.0, 1.06))  # above the names, clear of the data
    ax.set_yticks([*y, *(h[0] for h in heads)], [*labels, *(h[1] for h in heads)])
    for tick, bold in zip(
        ax.get_yticklabels(), [False] * len(y) + [True] * len(heads), strict=True
    ):
        tick.set_fontweight("bold" if bold else "normal")
        tick.set_fontsize(7.0)
    ax.set_ylim(position, 0.9)
    ax.set_xlabel("RMSE reduction, percent (95% interval)")
    return figure


def _levels(table: pd.DataFrame) -> list[tuple[str, str]]:
    """(question, level) in the order of the table, each once."""
    out: list[tuple[str, str]] = []
    for question, part in table.groupby("question", sort=False):
        out += [(str(question), str(level)) for level in dict.fromkeys(part["level"])]
    return out


def _choices(folder: Folder, plt: Any) -> Any | None:
    crossed = folder.table("choices_crossed")
    table = crossed if crossed is not None else folder.table("choices")
    if table is None:
        return None
    everything = table
    table = table[table["baseline"] == "B3"].sort_values(
        "relative_rmse_reduction", ignore_index=True
    )
    facts = {"baseline", "with_polar", "rows", "n_storms", "relative_rmse_reduction", "ci_low",
             "ci_high", "p_one_sided"}  # fmt: skip
    decisions = [c for c in table.columns if c not in facts and table[c].nunique() > 1]
    options = [(d, o) for d in decisions for o in dict.fromkeys(table[d])]
    figure, (top, bottom) = plt.subplots(
        2, 1, figsize=(WIDE, 2.2 + 0.125 * len(options)), sharex=True, constrained_layout=True,
        gridspec_kw={"height_ratios": [2.0, 0.125 * len(options)]},
    )  # fmt: skip
    x = np.arange(len(table))
    top.vlines(x, 100 * table["ci_low"], 100 * table["ci_high"], color="#cce3fd", linewidth=1.2)
    top.plot(x, 100 * table["relative_rmse_reduction"], color=BLUE, linewidth=1.8)
    registered = (table[decisions] == "as registered").all(axis=1).to_numpy()
    if registered.any():
        at = int(np.where(registered)[0][0])
        top.plot(
            at, 100 * table["relative_rmse_reduction"].iloc[at], "o", color=BLUE, markersize=7,
            markeredgecolor="white",
        )  # fmt: skip
        top.annotate(
            "as registered", (at, 100 * table["relative_rmse_reduction"].iloc[at]),
            xytext=(0, 26), textcoords="offset points", ha="center", va="bottom", zorder=5,
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.85, "pad": 1.0},
            arrowprops={"arrowstyle": "-", "color": SOFT, "linewidth": 0.7, "shrinkB": 4},
        )  # fmt: skip
    control = everything[everything["baseline"] == "B3c"]
    if not control.empty:
        same = table[decisions].merge(control, on=decisions, how="left")
        top.plot(
            x, 100 * same["relative_rmse_reduction"], "o", color=PAIR_COLOUR["B3c"], markersize=3.0,
            label="Mc over B3c, same analysis",
        )  # fmt: skip
        top.plot([], [], color=BLUE, linewidth=1.8, label="M over B3")
        top.legend(loc="upper left")
    top.axhline(0.0, color=SOFT, linewidth=0.8)
    top.set_ylabel("RMSE reduction, %")
    top.grid(axis="x", visible=False)
    for row, (decision, option) in enumerate(options):
        used = np.where((table[decision] == option).to_numpy())[0]
        bottom.plot(
            used, np.full(len(used), -row), "|", color=INK, markersize=4.0, markeredgewidth=0.7
        )
    bottom.set_yticks(
        [-k for k in range(len(options))],
        [f"{d}: {o}" for d, o in options],
        fontsize=6.0,
    )
    bottom.tick_params(axis="y", length=0)
    bottom.grid(visible=False)
    bottom.spines["left"].set_visible(False)
    bottom.set_ylim(-len(options) + 0.4, 0.6)
    bottom.xaxis.get_major_locator().set_params(integer=True)
    bottom.set_xlabel(f"{len(table)} analyses, sorted by their result")
    return figure


def _null(folder: Folder, plt: Any) -> Any | None:
    path = folder.run_dir / "null.csv"
    decision = folder.table("decision")
    if not path.exists() or decision is None:
        return None
    null = 100 * np.loadtxt(path, ndmin=1)
    observed = 100 * float(decision["relative_rmse_reduction"].iloc[0])
    figure, ax = plt.subplots(figsize=(0.62 * WIDE, 2.4), constrained_layout=True)
    low, high = float(null.min()), float(null.max())
    span = max(high, observed) - min(low, observed)
    # A bar narrower than about 1/70 of the axis would vanish in its own white edge.
    count = int(min(40, max(8, len(null) // 12), max(1.0, 70.0 * (high - low) / span)))
    ax.hist(null, bins=count, color=GREY, edgecolor="white", linewidth=0.8)
    ax.axvline(observed, color=BLUE, linewidth=2.0)
    right = observed > 0.5 * (low + high)
    ax.annotate(
        f"measured {observed:+.1f}%", (observed, 0.97), xycoords=("data", "axes fraction"),
        xytext=(-5 if right else 5, 0), textcoords="offset points",
        ha="right" if right else "left", va="top",
    )  # fmt: skip
    ax.grid(axis="x", visible=False)
    ax.set_xlabel("RMSE reduction when each storm gets the polar passes of another, %")
    ax.set_ylabel("rearrangements")
    return figure


def _orbit(folder: Folder, plt: Any) -> Any | None:
    table = folder.table("orbit")
    if table is None:
        return None
    part = table[table["satellite"] == "both"]
    shown = part["model"].isin(["B1", "B3", "M", "Mc"])
    part = part[shown | part["model"].str.endswith("recalibrated")]
    part = part.sort_values("rms_m CHAMP", ascending=False, kind="stable")
    objects = [c.removeprefix("rms_m ") for c in table.columns if c.startswith("rms_m ")]
    size = (WIDE, 0.19 * len(part) + 0.95)
    figure, axes = plt.subplots(1, len(objects), figsize=size, sharey=True, constrained_layout=True)
    for ax, name in zip(np.atleast_1d(axes), objects, strict=True):
        values = part[f"rms_m {name}"].to_numpy(dtype=np.float64)
        colours = [{"M": BLUE, "Mc": ORANGE}.get(str(m), GREY) for m in part["model"]]
        ax.barh(np.arange(len(part))[::-1], values, height=0.55, color=colours)
        for row, value in enumerate(values):
            ax.annotate(
                f"{value:.1f}" if value < 100 else f"{value:.0f}",
                (value, len(part) - 1 - row), xytext=(3, 0), textcoords="offset points",
                va="center", fontsize=7.5,
            )  # fmt: skip
        names = ["persistence" if m == "B1" else str(m) for m in part["model"]]
        names = [n.replace(", recalibrated", ", recal.") for n in names]
        ax.set_yticks(np.arange(len(part))[::-1], names)
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="y", visible=False)
        ax.set_xlim(0, 1.25 * values.max())
        ax.set_title(name)
        ax.set_xlabel("metres, RMS")
    return figure


def _intervals(folder: Folder, plt: Any) -> Any | None:
    table = folder.table("intervals")
    if table is None:
        return None
    figure, axes = plt.subplots(1, 2, figsize=(WIDE, 2.5), constrained_layout=True)
    looks = {"B3": (GREY, "B3"), "M": (BLUE, "M"), "Mc": (ORANGE, "Mc, full control + polar")}
    axes[0].plot([45, 95], [45, 95], color=SOFT, linewidth=1.0, linestyle=(0, (5, 3)))
    for name, (colour, label) in looks.items():
        part = table[table["model"] == name].sort_values("nominal")
        if part.empty:
            continue
        style = {"color": colour, "marker": "o", "markersize": 5, "label": label}
        axes[0].plot(100 * part["nominal"], 100 * part["coverage"], **style)
        axes[1].plot(100 * part["nominal"], 100 * (part["density_factor"] - 1.0), **style)
    axes[0].set_ylabel("storm mean of the coverage, %")
    axes[0].set_title("Coverage for a storm not used")
    axes[1].set_ylabel("half width, % of the density")
    axes[1].set_title("Width of the interval")
    axes[1].legend(loc="upper left")
    for ax in axes:
        ax.set_xlabel("nominal coverage, %")
    return figure


def _power(folder: Folder, plt: Any) -> Any | None:
    table = folder.table("power")
    if table is None:
        return None
    figure, ax = plt.subplots(figsize=(0.62 * WIDE, 2.5), constrained_layout=True)
    counts = sorted(table["n_storms"].unique())
    shades = ["#9dc8f7", "#519ced", "#1757ac"][-len(counts) :]
    for count, colour in zip(counts, shades, strict=False):
        part = table[table["n_storms"] == count]
        ax.plot(
            100 * part["true_gain"], 100 * part["share_supported"], color=colour, marker="o",
            markersize=4.5, label=f"{count} storms",
        )  # fmt: skip
    ax.axhline(80, color=SOFT, linewidth=1.0, linestyle=(0, (5, 3)))
    ax.annotate("80%", (0, 80), xytext=(0, 3), textcoords="offset points", fontsize=6.5, color=SOFT)
    ax.set_xlabel("true RMSE reduction, %")
    ax.set_ylabel("studies that end with\n'supported', %")
    ax.legend(loc="lower right")
    return figure


def _injection(folder: Folder, plt: Any) -> Any | None:
    table = folder.table("injection")
    if table is None:
        return None
    figure, ax = plt.subplots(figsize=(0.62 * WIDE, 2.5), constrained_layout=True)
    ax.axhline(0.0, color=SOFT, linewidth=0.8)
    for baseline, part in table.groupby("baseline", sort=False):
        colour = PAIR_COLOUR.get(str(baseline), GREY)
        share = 100 * part["share_added"]
        ax.fill_between(
            share,
            100 * part["ci_low"],
            100 * part["ci_high"],
            color=colour,
            alpha=0.12,
            linewidth=0,
        )
        ax.plot(
            share, 100 * part["relative_rmse_reduction"], color=colour, marker="o", markersize=4.5,
            label=f"over {PAIR_NAME.get(str(baseline), str(baseline))}",
        )  # fmt: skip
    ax.set_xlabel("share of the polar surprise added to the low latitudes, %")
    ax.set_ylabel("RMSE reduction, %")
    figure.legend(*ax.get_legend_handles_labels(), loc="outside upper left")
    return figure


def _satellites(folder: Folder, plt: Any) -> Any | None:
    table = folder.table("cross_satellite")
    if table is None:
        return None
    names = {
        ("B3c", "Mc"): "own polar passes",
        ("B3c", "Mo"): "polar passes of the other satellite",
        ("B3c", "Mb"): "polar passes of both",
    }
    part = table[(table["baseline"] == "B3c") & (table["target_satellite"] != "both")]
    figure, ax = plt.subplots(figsize=(WIDE, 0.27 * len(part) + 0.8), constrained_layout=True)
    labels = [
        f"{s}: {names[(b, c)]}"
        for s, b, c in zip(
            part["target_satellite"], part["baseline"], part["candidate"], strict=True
        )
    ]
    colours = [{"Mc": BLUE, "Mo": ORANGE, "Mb": SOFT}[str(c)] for c in part["candidate"]]
    _forest(
        ax,
        labels,
        part["relative_rmse_reduction"].to_numpy(),
        part["ci_low"].to_numpy(),
        part["ci_high"].to_numpy(),
        colours,
    )
    ax.set_xlabel("RMSE reduction over B3c, low latitudes of the named satellite, percent")
    return figure


#: This work in the colours of the other figures; what was published, thin and dark.
_BESIDE: dict[str, tuple[str, dict[str, Any]]] = {
    "B1": ("persistence", {"color": GREY, "linestyle": (0, (1, 1.5)), "linewidth": 1.4}),
    "B3": ("B3", {"color": GREY, "linewidth": 2.0, "marker": "o"}),
    "M": ("M: B3 + polar", {"color": BLUE, "linewidth": 2.0, "marker": "o"}),
    "Mc": ("Mc: full control + polar", {"color": ORANGE, "linewidth": 2.0, "marker": "o"}),
    "NRLMSIS 2.1": ("NRLMSIS 2.1", {"color": INK, "linewidth": 1.0}),
    "JB2008": ("JB2008", {"color": INK, "linewidth": 1.0, "linestyle": (0, (5, 2))}),
    "DTM2020": ("DTM2020", {"color": INK, "linewidth": 1.0, "linestyle": (0, (5, 2, 1, 2))}),
    "Liu et al. 2010": (
        "Liu et al. 2010",
        {"color": INK, "linewidth": 1.0, "linestyle": (0, (1, 1))},
    ),
}


def _beside(folder: Folder, plt: Any) -> Any | None:
    """This work and the published models on the same passes, against the lead time."""
    table = folder.table("engineering")
    if table is None or not table["model"].str.contains("recalibrated").any():
        return None
    table = table[table["lead_bin"] != "all"]
    figure, axes = plt.subplots(1, 2, figsize=(WIDE, 2.9), constrained_layout=True)
    panels = (
        ("error_percent", "All low-latitude passes"),
        ("peak_percent", "The highest pass of each storm"),
    )
    clear = {"facecolor": "white", "edgecolor": "none", "pad": 0.6}
    for ax, (column, title) in zip(axes, panels, strict=True):
        ends = []
        for model, (name, look) in _BESIDE.items():
            known = model if model in ("B1", "B3", "M", "Mc") else f"{model}, recalibrated"
            part = table[table["model"] == known]
            if part.empty:
                continue
            part = part.assign(hours=_hours(part["lead_bin"])).sort_values("hours")
            ax.plot(part["hours"], part[column], markersize=4.5, markeredgecolor="white", **look)
            ends.append((float(part[column].iloc[-1]), name))
        bottom, top = ax.get_ylim()
        ax.set_ylim(min(bottom, 0.0), top)
        gap = 0.062 * (top - min(bottom, 0.0))
        heights = _apart([y for y, _ in ends], gap)
        for height, (_, name) in zip(heights, ends, strict=True):
            ax.text(4.38, height, name, va="center", fontsize=7.0, color=INK, bbox=clear)
        ax.set(title=title, xlim=(1.0, 6.2), xlabel="lead time, hours")
        ax.set_xticks((1, 2, 3, 4))
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("RMS error of ln density, 1/100\n(about percent)")
    axes[0].text(
        0.02, 0.03, "black: published models with the indices known\nat issue, recalibrated on the "
        "last pass", transform=axes[0].transAxes, fontsize=6.5, color=SOFT, va="bottom",
    )  # fmt: skip
    return figure


FIGURES: dict[str, Callable[[Folder, Any], Any | None]] = {
    "fig01_mean_storm": _epoch,
    "fig02_one_storm": _storm,
    "fig03_models": _models,
    "fig04_added_value": _added,
    "fig05_lead_time": _lead,
    "fig06_latency": _latency,
    "fig07_travel_time": _travel,
    "fig08_conditions": _conditions,
    "fig09_choices": _choices,
    "fig10_null": _null,
    "fig11_along_track": _orbit,
    "fig12_intervals": _intervals,
    "fig13_power": _power,
    "fig14_injection": _injection,
    "fig15_satellites": _satellites,
    "fig16_direction": _direction,
    "fig17_latitudes": _latitudes,
    "fig19_beside_published": _beside,
}
#: Drawn as well for a run of ``ana_analiz.py dis``.
OUTSIDE_FIGURES: dict[str, Callable[[Folder, Any], Any | None]] = {"fig18_new_cycle": _new_cycle}


def draw_all(run_dir: Path) -> tuple[list[Path], list[str]]:
    """Draw every figure whose table exists; the PNG files and the names of figures that failed.

    One broken figure must not take the others with it: its error goes to ``hata_<name>.txt``.
    """
    plt = plotting()
    folder = Folder(run_dir)
    drawn: list[Path] = []
    failed: list[str] = []
    outside = OUTSIDE_FIGURES if (run_dir / "dis").exists() else {}
    for name, function in (FIGURES | outside).items():
        complaint = folder.out / f"hata_{name}.txt"
        complaint.unlink(missing_ok=True)
        try:
            figure = function(folder, plt)
            if figure is not None:
                drawn.append(folder.save(figure, name))
        except Exception:  # noqa: BLE001 - reported, and the run ends with an error code
            folder.out.mkdir(parents=True, exist_ok=True)
            complaint.write_text(traceback.format_exc(), encoding="utf-8")
            failed.append(name)
        plt.close("all")
    return drawn, failed


__all__ = ["FIGURES", "OUTSIDE_FIGURES", "Folder", "draw_all"]
