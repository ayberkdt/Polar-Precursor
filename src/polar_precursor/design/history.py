"""The lagged blocks of a design, rebuilt from the table of passes.

``build_design`` fills the low-latitude, polar and mid-latitude blocks for one situation: every
pass is available the moment it ends, and all passes come from the satellite that measures the
target. Two questions need the same blocks in another situation:

*How fast must the data arrive?*  With a latency of L minutes only passes that ended by
``t0 - L`` can be used. Operational accelerometer or orbit-derived densities arrive between about
an hour and a few days after the measurement, so the gain at L = 0 is the best case.

*Is it the thermosphere or the instrument?*  A slow drift of one accelerometer would enter the
target and that satellite's own polar passes alike. Polar passes of the *other* satellite share
the atmosphere and nothing else.

At zero latency and with the own satellite the rebuilt blocks equal those of the design; the tests
check that on real and synthetic passes, so the two code paths cannot drift apart.
"""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np
import pandas as pd

from polar_precursor.design.ladder import PERSISTENCE
from space_environment.analysis.passes import mid_partners

PASS_KEY = ["satellite", "storm_row"]


def _last(ends: np.ndarray, values: np.ndarray, cut: np.ndarray, count: int) -> np.ndarray:
    """(row, k) matrix of the k-th latest value whose pass ended at or before ``cut``."""
    out = np.full((len(cut), count), np.nan)
    if len(ends) == 0:
        return out
    newest = np.searchsorted(ends, cut, side="right") - 1
    at = newest[:, None] - np.arange(count)
    found = at >= 0
    out[found] = values[at[found]]
    return out


def _first_true(mask: np.ndarray, values: np.ndarray, count: int) -> np.ndarray:
    """Per row the first ``count`` values where ``mask`` holds, in column order."""
    order = np.argsort(~mask, axis=1, kind="stable")[:, :count]
    picked = np.take_along_axis(np.where(mask, values, np.nan), order, axis=1)
    return np.where(np.take_along_axis(mask, order, axis=1), picked, np.nan)


def lagged_blocks(
    design: pd.DataFrame,
    passes: pd.DataFrame,
    *,
    latency_min: float | Mapping[str, float] = 0.0,
    polar_from: str | None = None,
    inputs_low: int = 4,
    inputs_polar: int = 4,
) -> pd.DataFrame:
    """``low_*``, ``persistence``, ``older_*``, ``polar_*``, ``mid_*``, ``mid_out_*``, ``mid_same``.

    ``latency_min`` is one number for all density data or ``{"low": ..., "polar": ...}``; the
    mid-latitude blocks follow the polar one. ``polar_from`` names the satellite whose polar and
    mid-latitude blocks are used (default: the row's own).

    ``info_newest_polar_h`` in the result is the age of the newest polar pass used.
    """
    if isinstance(latency_min, Mapping):
        late = {k: float(latency_min.get(k, 0.0)) for k in ("low", "polar")}
    else:
        late = {"low": float(latency_min), "polar": float(latency_min)}
    if min(late.values()) < 0.0:
        raise ValueError("a latency cannot be negative.")
    same = max(1, inputs_low // 2)
    sectors = [(name, k) for name in ("same", "other") for k in range(same, inputs_polar)]
    names = [
        PERSISTENCE,
        *(f"low_lag{k + 1}" for k in range(inputs_low)),
        *(f"low_same_lag{k + 1}" for k in range(same)),
        *(f"low_other_lag{k + 1}" for k in range(same)),
        *(f"older_{name}_lag{k + 1}" for name, k in sectors),
        *(f"{b}_{h}_lag{k + 1}" for h in ("north", "south") for b in ("polar", "mid", "mid_out")
          for k in range(inputs_polar)),
        "mid_same",
        "info_newest_polar_h",
    ]  # fmt: skip
    out = {name: np.full(len(design), np.nan) for name in names}
    usable = passes[passes["complete"].to_numpy(dtype=bool)].sort_values("end_utc", kind="stable")
    table = {key: part for key, part in usable.groupby(PASS_KEY)}
    empty = usable.iloc[:0]
    rows_of = design.groupby(["satellite", "info_storm_row"]).indices
    t0 = pd.DatetimeIndex(design["t0_utc"]).tz_convert("UTC").tz_localize(None).to_numpy()
    direction = design["target_direction"].astype(str).to_numpy()
    for key, rows in rows_of.items():
        satellite, storm_row = str(key[0]), int(float(str(key[1])))  # type: ignore[index]
        own = table.get((satellite, storm_row), empty)
        donor = own if polar_from is None else table.get((polar_from, storm_row), empty)
        cut_low = t0[rows] - np.timedelta64(int(round(late["low"] * 60.0)), "s")
        cut_polar = t0[rows] - np.timedelta64(int(round(late["polar"] * 60.0)), "s")

        low = own[own["band"] == "low"]
        ends = _ends(low)
        reach = max(inputs_low, 2 * inputs_polar)
        recent = _last(ends, low["target_mean"].to_numpy(), cut_low, reach)
        for k in range(inputs_low):
            out[f"low_lag{k + 1}"][rows] = recent[:, k]
        rising = _last(
            ends, (low["direction"] == "ascending").to_numpy(dtype=np.float64), cut_low, reach
        )
        wanted = (direction[rows] == "ascending").astype(np.float64)[:, None]
        for name, mask in (("same", rising == wanted), ("other", rising == 1.0 - wanted)):
            picked = _first_true(mask[:, :inputs_low], recent[:, :inputs_low], same)
            for k in range(same):
                out[f"low_{name}_lag{k + 1}"][rows] = picked[:, k]
            before = _first_true(mask[:, inputs_low:], recent[:, inputs_low:], inputs_polar - same)
            for k in range(same, inputs_polar):
                out[f"older_{name}_lag{k + 1}"][rows] = before[:, k - same]
        out[PERSISTENCE][rows] = out["low_same_lag1"][rows]

        polar, mid = donor[donor["band"] == "polar"], donor[donor["band"] == "mid"]
        partner = mid_partners(polar, mid)
        value_of = dict(zip(mid["segment_id"], mid["target_mean"], strict=True))
        newest = []
        for hemisphere in ("north", "south"):
            part = polar[polar["hemisphere"] == hemisphere]
            ends = _ends(part)
            matched = np.array(
                [value_of.get(partner[int(i)], np.nan) for i in part["segment_id"]],
                dtype=np.float64,
            )
            for band, values in (("polar", part["target_mean"].to_numpy()), ("mid", matched)):
                lags = _last(ends, values, cut_polar, inputs_polar)
                for k in range(inputs_polar):
                    out[f"{band}_{hemisphere}_lag{k + 1}"][rows] = lags[:, k]
            hours = (ends - np.datetime64(0, "ns")) / np.timedelta64(1, "h")
            newest.append(_last(ends, hours, cut_polar, 1)[:, 0])
            away = "descending" if hemisphere == "north" else "ascending"
            outbound = mid[(mid["hemisphere"] == hemisphere) & (mid["direction"] == away)]
            lags = _last(
                _ends(outbound), outbound["target_mean"].to_numpy(), cut_polar, inputs_polar
            )
            for k in range(inputs_polar):
                out[f"mid_out_{hemisphere}_lag{k + 1}"][rows] = lags[:, k]
        issue = (t0[rows] - np.datetime64(0, "ns")) / np.timedelta64(1, "h")
        with np.errstate(invalid="ignore"):
            out["info_newest_polar_h"][rows] = issue - np.fmax(*newest)
        own_mid = own[own["band"] == "mid"]
        out["mid_same"][rows] = _last(
            _ends(own_mid), own_mid["target_mean"].to_numpy(), cut_low, 1
        )[:, 0]
    return pd.DataFrame(out, index=design.index)


def _ends(part: pd.DataFrame) -> np.ndarray:
    index = pd.DatetimeIndex(part["end_utc"])
    if index.tz is not None:
        index = index.tz_convert("UTC").tz_localize(None)
    return np.asarray(index.to_numpy(), dtype="datetime64[ns]")


def with_blocks(design: pd.DataFrame, blocks: pd.DataFrame) -> pd.DataFrame:
    """The design with its lagged blocks replaced."""
    keep = [c for c in blocks.columns if c in design.columns or c.startswith("info_")]
    return design.assign(**{name: blocks[name].to_numpy() for name in keep})


__all__ = ["PASS_KEY", "lagged_blocks", "with_blocks"]
