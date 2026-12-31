"""Design-matrix builder: forecast samples + segments + storms + drivers → one frame.

Input is the output of ``space_environment.analysis.passes.build_samples`` (one
row per (polar pass, target) pair with segment ids) together with the segment
table it came from, the storm catalogue, and driver feature callables. Output
follows the column convention in ``ladder.py``. Causality: driver features are
evaluated at t0 floored to the minute (never later than t0); oracle features
are evaluated at the target mid time and only enter B3k.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence

import numpy as np
import pandas as pd

from polar_precursor.design.ladder import GROUP, INTENSITY, LEAD_BIN, PERSISTENCE, TARGET
from space_environment.analysis.index_features import geometry_features

DriverFunction = Callable[[pd.Timestamp], Mapping[str, float]]

#: Bump when the columns or their meaning change; part of the dataset cache key.
#: 2: sector-aware low lags; 3: mid_after (second B3t definition); 4: matched mid-latitude lags
#: (``mid_north_lag*``, ``mid_south_lag*``) and the pre-storm level (``base_*``); 5: forecasts of
#: published models (``emp_*``), further layers (``aur_*``, ``heat_*``) and facts (``info_*``);
#: 6: a forecast time belongs to one storm of its cluster; 7: the latest drivers are half-hour
#: means, a short hole no longer empties a memory, the shock clock stops at 48 h, and the table of
#: passes holds the drivers known at the end of each low-latitude pass; 8: the older low-latitude
#: passes (``older_*``) and the outbound mid-latitude segments (``mid_out_*``) of the full control;
#: 9: the table of passes also holds the belts between the bands, the design is the same;
#: 10: ``l1_*``, the wind that L1 had measured by t0, in the design and in the table of passes.
DESIGN_VERSION = 10

#: Storm classes from the weakest up (space_environment.physics.storm_intensity).
INTENSITY_ORDER: tuple[str, ...] = ("weak", "moderate", "strong", "severe", "extreme")


def lead_bin_labels(lead_time_min: np.ndarray, edges_min: Sequence[float]) -> np.ndarray:
    """Bin label ``"<lo>-<hi>"`` per sample; samples outside the edges get ``"out"``."""
    edges = np.asarray(edges_min, dtype=np.float64)
    labels = np.full(lead_time_min.shape, "out", dtype=object)
    for low, high in zip(edges[:-1], edges[1:], strict=True):
        inside = (lead_time_min >= low) & (lead_time_min < high)
        labels[inside] = f"{low:g}-{high:g}"
    last = lead_time_min == edges[-1]
    labels[last] = f"{edges[-2]:g}-{edges[-1]:g}"
    return labels


def assign_storms(t0: pd.Series, storms: pd.DataFrame) -> pd.DataFrame:
    """Storm row index, cluster and intensity for each t0 inside a catalogue window.

    Windows are ``[disturbance_utc, window_end_utc]``. Catalogue windows do not
    overlap (``build_storm_catalog`` caps each at the next disturbance), so at
    most one storm matches; samples outside every window get NaN.
    """
    for column in ("disturbance_utc", "window_end_utc", "cluster", "intensity"):
        if column not in storms.columns:
            raise ValueError(f"storms lacks column {column!r}.")
    starts = np.asarray(storms["disturbance_utc"])
    ends = np.asarray(storms["window_end_utc"])
    order = np.argsort(starts)
    starts, ends = starts[order], ends[order]
    if np.any(starts[1:] < ends[:-1]):
        raise ValueError("storm windows overlap; the catalogue must cap windows.")
    times = t0.to_numpy()
    position = np.searchsorted(starts, times, side="right") - 1
    inside = (position >= 0) & (times <= ends[np.clip(position, 0, len(ends) - 1)])
    rows = np.where(inside, order[np.clip(position, 0, len(order) - 1)], -1)
    out = pd.DataFrame(index=t0.index)
    out["storm_row"] = np.where(rows >= 0, rows, np.nan)
    cluster = storms["cluster"].to_numpy()
    cluster_intensity = cluster_classes(storms)
    out[GROUP] = [int(cluster[r]) if r >= 0 else -1 for r in rows]
    out[INTENSITY] = [cluster_intensity[int(cluster[r])] if r >= 0 else "none" for r in rows]
    return out


def cluster_classes(storms: pd.DataFrame) -> dict[int, str]:
    """Class of each cluster = its most intense member (the unit of analysis is the cluster).

    A cluster that merges a moderate precursor with an extreme storm is an
    extreme event for stratification and permutation strata; labelling it by
    whichever row a sample happens to fall in would split one event over two
    classes (measured on the 2001-2005 pilot before this rule: two extreme
    clusters appeared as "moderate" and "severe").
    """
    rank = {name: i for i, name in enumerate(INTENSITY_ORDER)}
    out: dict[int, str] = {}
    for cluster, label in zip(storms["cluster"].to_numpy(), storms["intensity"], strict=True):
        name = "none" if pd.isna(label) else str(label)
        current = out.get(int(cluster), "none")
        if rank.get(name, -1) > rank.get(current, -1):
            out[int(cluster)] = name
        else:
            out.setdefault(int(cluster), current)
    return out


def prestorm_level(
    segments: pd.DataFrame, disturbance: pd.Timestamp, *, min_segments: int = 2
) -> dict[str, float]:
    """Mean low-latitude value per orbit direction over the segments that end before the storm.

    Known at every t0 of the storm, so it is causal. The dataset keeps up to twelve hours before
    a disturbance; a direction with fewer than ``min_segments`` complete segments gets NaN.
    """
    before = segments[
        (segments["band"] == "low") & segments["complete"] & (segments["end_utc"] <= disturbance)
    ]
    level: dict[str, float] = {}
    for direction in ("ascending", "descending"):
        values = before.loc[before["direction"] == direction, "target_mean"].dropna()
        level[direction] = float(values.mean()) if len(values) >= min_segments else float("nan")
    return level


_OTHER = {"ascending": "descending", "descending": "ascending"}

#: Facts about a row that no model may use: they feed the breakdowns (local time, hemisphere,
#: storm phase), the conversion back to kg/m3 and the link to the table of passes.
INFO_PREFIX = "info_"


class _Passes:
    """Per-pass values addressed by segment id."""

    def __init__(self, segments: pd.DataFrame) -> None:
        self._row = {int(i): k for k, i in enumerate(segments["segment_id"].to_numpy())}
        self._values = {
            name: segments[name].to_numpy(dtype=np.float64)
            for name in (
                "target_mean",
                "altitude_mean_m",
                "mlt_mean_h",
                "cusp_fraction",
                "lst_mean_h",
                "density_mean_kg_m3",
                "reference_mean_kg_m3",
            )
            if name in segments.columns
        }
        self.direction = segments["direction"].astype(str).to_numpy()
        self.end = pd.DatetimeIndex(segments["end_utc"])

    def value(self, segment_id: int, name: str = "target_mean") -> float:
        """NaN for a missing pass (-1) and for a table without the column."""
        if segment_id < 0 or name not in self._values:
            return float("nan")
        return float(self._values[name][self._row[segment_id]])

    def direction_of(self, segment_id: int) -> str:
        return str(self.direction[self._row[segment_id]])

    def end_of(self, segment_id: int) -> pd.Timestamp:
        return self.end[self._row[segment_id]]

    def lags(self, ids: Sequence[int], count: int) -> list[float]:
        """Values of the given passes, most recent first, padded with NaN to ``count``."""
        recent_first = [self.value(int(i)) for i in reversed(ids)]
        return (recent_first + [float("nan")] * count)[:count]


def _once_per_time(function: DriverFunction) -> DriverFunction:
    """The same function, asked only once per minute (up to five targets share a t0)."""
    seen: dict[pd.Timestamp, Mapping[str, float]] = {}

    def look_up(when: pd.Timestamp) -> Mapping[str, float]:
        if when not in seen:
            seen[when] = function(when)
        return seen[when]

    return look_up


def build_design(
    samples: pd.DataFrame,
    segments: pd.DataFrame,
    *,
    storms: pd.DataFrame,
    satellite: str,
    lead_bin_edges_min: Sequence[float],
    drivers: DriverFunction | None = None,
    oracle_drivers: DriverFunction | None = None,
    layers: Mapping[str, DriverFunction] | None = None,
    empirical: pd.DataFrame | None = None,
    inputs_low: int = 4,
    inputs_polar: int = 4,
    keep_outside_storms: bool = False,
) -> pd.DataFrame:
    """One design row per sample. Rows outside every storm window are dropped unless asked.

    ``layers`` holds further feature functions of t0 by column prefix (``{"aur": ...}`` gives
    ``aur_*``). ``empirical`` holds columns that were computed per sample beforehand (forecasts of
    published models, ``analysis.empirical_models.forecast_columns``), indexed like ``samples``.
    """
    if samples.empty:
        return pd.DataFrame()
    passes = _Passes(segments)
    storm_rows = assign_storms(samples["t0_utc"], storms)["storm_row"].to_numpy()
    disturbances = storms["disturbance_utc"].tolist()
    level_of = {
        int(row): prestorm_level(segments, pd.Timestamp(disturbances[int(row)]))
        for row in np.unique(storm_rows[np.isfinite(storm_rows)])
    }
    at_issue = {f"{k}_": _once_per_time(f) for k, f in (layers or {}).items()}
    if drivers is not None:
        at_issue["drv_"] = _once_per_time(drivers)
    at_target = None if oracle_drivers is None else _once_per_time(oracle_drivers)
    rows: list[dict[str, object]] = []
    for sample, storm_row in zip(samples.to_dict("records"), storm_rows, strict=True):
        t0 = pd.Timestamp(sample["t0_utc"])
        target_mid = pd.Timestamp(sample["target_mid_utc"])
        target = int(sample["target_segment"])
        polar = int(sample["polar_segment"])
        target_direction = passes.direction_of(target)
        low_ids = list(sample["input_low_segments"])
        # Sector-aware history: the two low-latitude sectors (ascending/descending,
        # roughly day and night) differ by a large offset, and a fixed linear
        # combination of chronological lags cannot pick "the last pass of the
        # target's sector" per row. Measured on the 2001-2005 CHAMP pilot before
        # this change: B2 (chronological lags only) was worse than persistence
        # even in sample (RMSE 0.1455 vs 0.1345).
        same_sector = [i for i in low_ids if passes.direction_of(i) == target_direction]
        other_sector = [i for i in low_ids if passes.direction_of(i) != target_direction]
        row: dict[str, object] = {
            "t0_utc": t0,
            "target_mid_utc": target_mid,
            "satellite": satellite,
            "lead_time_min": float(sample["lead_time_min"]),
            "target_direction": target_direction,
            TARGET: float(sample[TARGET]),
            PERSISTENCE: passes.value(int(same_sector[-1])) if same_sector else float("nan"),
        }
        same_count = max(1, inputs_low // 2)
        blocks: list[tuple[str, Sequence[int], int]] = [
            ("low_lag", low_ids, inputs_low),
            ("low_same_lag", same_sector, same_count),
            ("low_other_lag", other_sector, same_count),
        ]
        for hemisphere in ("north", "south"):
            ids = list(sample[f"input_polar_{hemisphere}_segments"])
            matched = list(sample.get(f"input_mid_{hemisphere}_segments", ()))
            blocks.append((f"polar_{hemisphere}_lag", ids, inputs_polar))
            blocks.append((f"mid_{hemisphere}_lag", matched, inputs_polar))
            outbound = list(sample.get(f"input_mid_out_{hemisphere}_segments", ()))
            blocks.append((f"mid_out_{hemisphere}_lag", outbound, inputs_polar))
        for name, members, count in blocks:
            for k, value in enumerate(passes.lags(members, count), start=1):
                row[f"{name}{k}"] = value
        # The lag numbers of the older passes go on where those of the last ``inputs_low`` stop.
        older = list(sample.get("input_low_older_segments", ()))
        for name, wanted in (("same", True), ("other", False)):
            members = [i for i in older if (passes.direction_of(i) == target_direction) == wanted]
            values = passes.lags(members, max(0, inputs_polar - same_count))
            for k, value in enumerate(values, start=same_count + 1):
                row[f"older_{name}_lag{k}"] = value
        level = level_of.get(int(storm_row), {}) if np.isfinite(storm_row) else {}
        row["base_same_sector"] = level.get(target_direction, float("nan"))
        row["base_other_sector"] = level.get(_OTHER.get(target_direction, ""), float("nan"))
        mid = sample["input_mid_segment"]
        row["mid_same"] = float("nan") if pd.isna(mid) else passes.value(int(mid))
        mid_after = sample.get("input_mid_after_segment")
        if mid_after is None or pd.isna(mid_after):
            row["mid_after"] = float("nan")
            row["mid_after_lead_h"] = float("nan")
        else:
            row["mid_after"] = passes.value(int(mid_after))
            row["mid_after_lead_h"] = _hours(target_mid - passes.end_of(int(mid_after)))
        geometry = geometry_features(
            t0.to_pydatetime(),
            lead_time_h=float(sample["lead_time_min"]) / 60.0,
            target_local_solar_time_h=float(sample["target_lst_h"]) % 24.0,
            altitude_m=passes.value(target, "altitude_mean_m"),
        )
        row.update({f"geo_{name}": value for name, value in geometry.items()})
        row.update(
            {
                "info_storm_row": float(storm_row),
                "info_target_segment": target,
                "info_polar_segment": polar,
                "info_polar_north": float(sample["polar_hemisphere"] == "north"),
                "info_polar_lst_h": passes.value(polar, "lst_mean_h"),
                "info_polar_mlt_h": passes.value(polar, "mlt_mean_h"),
                "info_polar_cusp": passes.value(polar, "cusp_fraction"),
                "info_target_lst_h": float(sample["target_lst_h"]) % 24.0,
                "info_target_density": passes.value(target, "density_mean_kg_m3"),
                "info_target_reference": passes.value(target, "reference_mean_kg_m3"),
                "info_age_same_h": _hours(t0 - passes.end_of(same_sector[-1]))
                if same_sector
                else float("nan"),
            }
        )
        for prefix, function in at_issue.items():
            for name, value in function(t0.floor("min")).items():
                row[f"{prefix}{name}"] = float(value)
        if at_target is not None:
            for name, value in at_target(target_mid.floor("min")).items():
                row[f"drv_oracle_{name}"] = float(value)
        rows.append(row)
    design = pd.DataFrame(rows)
    if empirical is not None:
        design = pd.concat([design, empirical.reset_index(drop=True)], axis=1)
    design[LEAD_BIN] = lead_bin_labels(design["lead_time_min"].to_numpy(), lead_bin_edges_min)
    assignment = assign_storms(design["t0_utc"], storms)
    design[GROUP] = assignment[GROUP].to_numpy()
    design[INTENSITY] = assignment[INTENSITY].to_numpy()
    if not keep_outside_storms:
        design = design[design[GROUP] >= 0].reset_index(drop=True)
    return design


def _hours(delta: pd.Timedelta) -> float:
    return float(delta / pd.Timedelta(1, unit="h"))


__all__ = [
    "DESIGN_VERSION",
    "INFO_PREFIX",
    "INTENSITY_ORDER",
    "DriverFunction",
    "assign_storms",
    "build_design",
    "cluster_classes",
    "lead_bin_labels",
    "prestorm_level",
]
