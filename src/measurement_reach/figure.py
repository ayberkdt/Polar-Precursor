"""One picture of the line: how likeness fades, and what it means for orbital planes."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from measurement_reach.covariance import Reach
from measurement_reach.places import Event, angle_between
from measurement_value._scimeta import infrastructure

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, SOFT, GREY, GRID = "#191919", "#666666", "#9c9c9c", "#e4e4e4"
#: Pairs of arcs by the angle between them, and by the hours between them.
ANGLES_DEG = ((0.0, 15.0), (45.0, 75.0), (135.0, 180.0))
HOURS = (0.75, 2.25, 3.75, 5.5, 8.0, 11.0, 15.0, 20.0, 27.0, 36.0, 48.0)


@infrastructure("averages products of pairs for a picture; nothing is fitted to it")
def likeness(events: Sequence[Event]) -> pd.DataFrame:
    """Mean product of two surprises by hours and degrees apart; events count equally."""
    rows = []
    for number, one in enumerate(events):
        lag = np.abs(one.places.hours[:, None] - one.places.hours[None, :])
        angle = angle_between(one.places.direction, one.places.direction)
        product = np.outer(one.value, one.value)
        for low, high in ANGLES_DEG:
            for begin, end in zip(HOURS[:-1], HOURS[1:], strict=True):
                pair = (angle >= low) & (angle < high + 1e-9) & (lag >= begin) & (lag < end)
                if pair.any():
                    rows.append(
                        {
                            "event": number,
                            "angle_low": low,
                            "angle_high": high,
                            "hours": float(lag[pair].mean()),
                            "bin": begin,
                            "angle": float(angle[pair].mean()),
                            "product": float(product[pair].mean()),
                        }
                    )
    grouped = pd.DataFrame(rows).groupby(["angle_low", "angle_high", "bin"])
    table = grouped.agg(
        hours=("hours", "mean"),
        angle=("angle", "mean"),
        product=("product", "mean"),
        error=("product", "sem"),
        events=("product", "size"),
    )
    return table.reset_index()


@infrastructure("draws the two panels")
def draw(table: pd.DataFrame, reach: Reach, chart: pd.DataFrame, path: Path, *, title: str) -> Path:
    """Left: likeness from the data with the fitted curves. Right: error against planes."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {"font.family": "sans-serif", "font.size": 8, "text.color": INK, "axes.labelcolor": INK}
    )
    figure, (left, right) = plt.subplots(1, 2, figsize=(6.7, 3.1), layout="constrained")
    lag = np.linspace(0.5, 42.0, 200)
    names = ("same place", "60° away", "other side of the globe")
    groups = list(table.groupby(["angle_low", "angle_high"]))
    for (_, part), colour, name in zip(groups, (BLUE, ORANGE, AQUA), names, strict=True):
        angle = float(part["angle"].mean())
        curve = reach.everywhere * np.exp(-lag / reach.hours_everywhere)
        local = reach.weather * np.exp(-lag / reach.hours) + reach.pattern
        curve = curve + local * np.exp(-angle / reach.degrees)
        left.plot(lag, 100 * curve, color=colour, lw=2, solid_capstyle="round")
        left.errorbar(
            part["hours"],
            100 * part["product"],
            yerr=100 * part["error"],
            fmt="o",
            ms=5,
            color=colour,
            ecolor=colour,
            elinewidth=1,
            mec="white",
            mew=0.8,
            label=name,
        )
    left.set(xlabel="hours between two arcs", ylabel="mean product of two surprises (x 100)")
    left.set_ylim(bottom=0.0)
    left.legend(frameon=False, loc="upper right", handletextpad=0.4)
    left.set_title("Most of it is the same everywhere", loc="left", fontsize=9)
    _planes(right, chart)
    figure.suptitle(title, x=0.01, ha="left", fontsize=8, color=SOFT)
    for ax in (left, right):
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color(GREY)
        ax.tick_params(color=GREY, labelcolor=SOFT)
        ax.grid(axis="y", color=GRID, lw=0.6)
        ax.set_axisbelow(True)
    figure.savefig(path, dpi=220)
    plt.close(figure)
    return path


@infrastructure("draws error against the number of planes")
def _planes(ax: Any, chart: pd.DataFrame) -> None:
    """Planes on a linear axis; the value with everything known stands at its end."""
    shown = chart[np.isfinite(chart["planes"]) & (chart["planes"] >= 1)]
    limit = chart[np.isinf(chart["planes"])].set_index("age_h")["error"]
    last = float(shown["planes"].max())
    end = last + 1.5
    for age, colour in ((0.0, "#9ec5f4"), (1.5, "#5598e7"), (3.0, "#256abf"), (12.0, "#0d366b")):
        part = shown[shown["age_h"] == age]
        error = 100 * part["error"].to_numpy(dtype=np.float64)
        ax.plot(part["planes"], error, "o-", color=colour, lw=2, ms=5, mec="white")
        known = 100 * float(limit[age])
        ax.plot([last, end], [error[-1], known], color=colour, lw=1, ls=(0, (2, 2)))
        ax.plot(end, known, "o", color=colour, ms=5, mec="white")
        label = "fresh data" if age == 0.0 else f"{age:g} h old"
        box = {"facecolor": "white", "edgecolor": "none", "pad": 1.0}
        ax.text(end + 0.25, max(known, 0.9), label, va="center", color=SOFT, bbox=box)
    nothing = 100 * float(chart.loc[chart["planes"] == 0, "error"].iloc[0])
    ax.axhline(nothing, color=GREY, lw=1, ls=(0, (4, 3)))
    ax.text(1.0, nothing * 1.01, "no measurement at all", va="bottom", color=SOFT)
    ax.set(xlabel="orbital planes that measure", ylabel="density error anywhere (%)")
    planes = [int(p) for p in shown["planes"].unique()]
    ax.set_xticks([*planes, end], [*(str(p) for p in planes), "all known"])
    ax.set_xlim(0.7, end + 2.2)
    ax.set_ylim(0.0, nothing * 1.12)
    ax.set_title("Fresh data beat more planes", loc="left", fontsize=9)


__all__ = ["draw", "likeness"]
