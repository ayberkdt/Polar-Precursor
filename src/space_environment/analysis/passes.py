"""Band segments along a density track and the forecast samples built from them.

A low-Earth polar orbit crosses the polar cap, the mid latitudes and the low
latitudes twice per revolution. The thesis design (plans/04) turns an
accelerometer density track into *segments*: contiguous runs of samples inside
a latitude band, each with its times and statistics. A forecast sample is then
a pair (polar pass that just ended, low-latitude segment one to four hours
ahead), with the preceding segments as inputs.

Latitude used for the bands is whatever column the caller names (quasi-dipole
latitude when ``space_environment.physics.magnetic_coordinates`` has been
applied, geographic latitude otherwise); the orbit direction (ascending or
descending) always comes from the geographic latitude.

Rules (plans/04, "Geçiş bölütleme"):

- Samples whose validity flag is not 0 or whose density is missing count as
  invalid; a segment is ``complete`` when its valid fraction reaches
  ``min_valid_fraction`` (0.7 to start; the pilot fixes it).
- The polar band is one segment from the moment the track exceeds the
  threshold until it drops below it again, even though that spans two half
  orbits.
- Per segment: start, end, mid time, hemisphere, direction, orbit number,
  sample count, valid fraction, mean and maximum of the target quantity,
  mean altitude, mean local solar time, mean magnetic local time (if present),
  highest absolute band latitude reached, cusp fraction (polar samples with
  10-14 MLT), arithmetic means of the density and of the reference (kg/m3).

The target quantity is ``log(density / reference)`` when a reference column is
given, else ``log(density)``. Sidera destination:
``sidera.analysis.space_environment.passes``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np
import numpy.typing as npt
import pandas as pd

Hemisphere = Literal["north", "south", "both"]
Direction = Literal["ascending", "descending", "mixed"]


@dataclass(frozen=True, slots=True)
class Band:
    """Absolute-latitude band ``[lower, upper)`` in degrees; ``split`` separates the hemispheres."""

    name: str
    lower_deg: float
    upper_deg: float
    split_hemispheres: bool = True

    def __post_init__(self) -> None:
        if not 0.0 <= self.lower_deg < self.upper_deg <= 90.0:
            raise ValueError(f"Band {self.name!r}: need 0 <= lower < upper <= 90 degrees.")


#: plans/04: target |lat| < 30, polar input |lat| > 63, freshness band 40-55. The two belts between
#: them enter no model; ``polar_precursor.experiment.latitudes`` compares them with the bands.
DEFAULT_BANDS: tuple[Band, ...] = (
    Band("polar", 63.0, 90.0),
    Band("mid", 40.0, 55.0),
    Band("low", 0.0, 30.0, split_hemispheres=False),
    Band("30-40", 30.0, 40.0),
    Band("55-63", 55.0, 63.0),
)


@dataclass(frozen=True, slots=True)
class SegmentationConfig:
    bands: tuple[Band, ...] = DEFAULT_BANDS
    min_valid_fraction: float = 0.7
    cusp_mlt_h: tuple[float, float] = (10.0, 14.0)
    #: A gap in the record longer than this ends a segment.
    max_gap_s: float = 600.0
    #: Latitude extrema closer than this to the equator are jitter, not turning points.
    min_turning_latitude_deg: float = 45.0


REQUIRED_COLUMNS = (
    "latitude_deg",
    "density_kg_m3",
    "validity_flag",
    "local_solar_time_h",
    "altitude_m",
)


def _check_frame(frame: pd.DataFrame, band_latitude: str) -> None:
    missing = [c for c in (*REQUIRED_COLUMNS, band_latitude) if c not in frame.columns]
    if missing:
        raise ValueError(f"track lacks columns {missing}.")
    if not isinstance(frame.index, pd.DatetimeIndex) or not frame.index.is_monotonic_increasing:
        raise ValueError("track must have an increasing DatetimeIndex.")
    if frame.index.has_duplicates:
        raise ValueError("track has duplicate time stamps.")


def orbit_direction(latitude_deg: np.ndarray, *, min_turning_latitude_deg: float) -> np.ndarray:
    """+1 where geographic latitude is increasing (ascending), -1 where decreasing.

    Turning points are sign changes of the latitude difference at
    ``|lat| >= min_turning_latitude_deg``; sign changes nearer the equator are
    treated as noise and the previous direction is kept.
    """
    diff = np.diff(latitude_deg, prepend=latitude_deg[0])
    direction = np.zeros(len(latitude_deg), dtype=np.int8)
    current = 1 if (diff[1:] > 0).sum() >= (diff[1:] < 0).sum() else -1
    # Seed from the first non-zero difference.
    for value in diff[1:]:
        if value != 0.0:
            current = 1 if value > 0 else -1
            break
    for index, value in enumerate(diff):
        if value != 0.0:
            candidate = 1 if value > 0 else -1
            if candidate != current and abs(latitude_deg[index]) >= min_turning_latitude_deg:
                current = candidate
        direction[index] = current
    return direction


def orbit_numbers(latitude_deg: np.ndarray, direction: np.ndarray) -> np.ndarray:
    """Orbit counter incremented at each ascending equator crossing (0 before the first)."""
    crossing = (latitude_deg[1:] >= 0.0) & (latitude_deg[:-1] < 0.0) & (direction[1:] > 0)
    numbers = np.zeros(len(latitude_deg), dtype=np.int64)
    numbers[1:] = np.cumsum(crossing)
    return numbers


def segment_track(
    track: pd.DataFrame,
    *,
    band_latitude: str = "latitude_deg",
    reference: str | None = None,
    mlt: str | None = None,
    config: SegmentationConfig | None = None,
) -> pd.DataFrame:
    """One row per band segment of ``track`` (see the module docstring for the columns)."""
    cfg = config or SegmentationConfig()
    _check_frame(track, band_latitude)
    if reference is not None and reference not in track.columns:
        raise ValueError(f"reference column {reference!r} is not in the track.")
    if mlt is not None and mlt not in track.columns:
        raise ValueError(f"mlt column {mlt!r} is not in the track.")

    times = track.index
    geo_lat = track["latitude_deg"].to_numpy(dtype=np.float64)
    band_lat = track[band_latitude].to_numpy(dtype=np.float64)
    density = track["density_kg_m3"].to_numpy(dtype=np.float64)
    flags = track["validity_flag"].to_numpy()
    valid = (flags == 0) & ~np.isnan(density)
    with np.errstate(divide="ignore", invalid="ignore"):
        target = np.log(density)
        if reference is not None:
            target = target - np.log(track[reference].to_numpy(dtype=np.float64))
    # A record without a finite target (reference missing or non-positive) is
    # not a valid sample even when the density flag is nominal.
    valid &= np.isfinite(target)
    target = np.where(valid, target, np.nan)
    measured = np.where(valid, density, np.nan)
    quiet = (
        np.full(len(track), np.nan)
        if reference is None
        else np.where(valid, track[reference].to_numpy(dtype=np.float64), np.nan)
    )
    direction = orbit_direction(geo_lat, min_turning_latitude_deg=cfg.min_turning_latitude_deg)
    orbit = orbit_numbers(geo_lat, direction)
    steps_s = np.diff(times.to_numpy()).astype("timedelta64[ns]").astype(np.int64) / 1e9
    step_s = float(np.median(steps_s))
    gap_break = steps_s > cfg.max_gap_s
    mlt_values = None if mlt is None else track[mlt].to_numpy(dtype=np.float64)

    rows: list[dict[str, object]] = []
    for band in cfg.bands:
        inside = (np.abs(band_lat) >= band.lower_deg) & (np.abs(band_lat) < band.upper_deg)
        inside &= ~np.isnan(band_lat)
        if band.split_hemispheres:
            groups = [("north", inside & (band_lat >= 0.0)), ("south", inside & (band_lat < 0.0))]
        else:
            groups = [("both", inside)]
        for hemisphere, member in groups:
            for start, stop in _runs(member, gap_break):
                sl = slice(start, stop + 1)
                n = stop + 1 - start
                expected = int(round((times[stop] - times[start]).total_seconds() / step_s)) + 1
                valid_fraction = float(valid[sl].sum() / max(expected, n))
                seg_target = target[sl]
                has_valid = bool(np.any(~np.isnan(seg_target)))
                seg_dir = direction[sl]
                if np.all(seg_dir > 0):
                    direction_label: Direction = "ascending"
                elif np.all(seg_dir < 0):
                    direction_label = "descending"
                else:
                    direction_label = "mixed"
                cusp = float("nan")
                mean_mlt = float("nan")
                if mlt_values is not None:
                    seg_mlt = mlt_values[sl]
                    present = ~np.isnan(seg_mlt)
                    if present.any():
                        mean_mlt = _circular_mean_hours(seg_mlt[present])
                        lo, hi = cfg.cusp_mlt_h
                        cusp = float(((seg_mlt[present] >= lo) & (seg_mlt[present] < hi)).mean())
                rows.append(
                    {
                        "band": band.name,
                        "hemisphere": hemisphere,
                        "direction": direction_label,
                        "orbit": int(orbit[start]),
                        "start_utc": times[start],
                        "end_utc": times[stop],
                        "mid_utc": times[start] + (times[stop] - times[start]) / 2,
                        "samples": int(n),
                        "valid_fraction": valid_fraction,
                        "complete": valid_fraction >= cfg.min_valid_fraction,
                        "target_mean": float(np.nanmean(seg_target)) if has_valid else float("nan"),
                        "target_max": float(np.nanmax(seg_target)) if has_valid else float("nan"),
                        "altitude_mean_m": float(np.nanmean(track["altitude_m"].to_numpy()[sl])),
                        "lst_mean_h": _circular_mean_hours(
                            track["local_solar_time_h"].to_numpy(dtype=np.float64)[sl]
                        ),
                        "mlt_mean_h": mean_mlt,
                        "max_abs_band_latitude_deg": float(np.nanmax(np.abs(band_lat[sl]))),
                        "cusp_fraction": cusp,
                        "density_mean_kg_m3": _mean(measured[sl]),
                        "reference_mean_kg_m3": _mean(quiet[sl]),
                    }
                )
    segments = pd.DataFrame(rows)
    if segments.empty:
        return segments
    segments = segments.sort_values(["start_utc", "band"]).reset_index(drop=True)
    segments.insert(0, "segment_id", np.arange(len(segments)))
    segments.attrs["band_latitude"] = band_latitude
    segments.attrs["reference"] = reference
    segments.attrs["step_s"] = step_s
    return segments


def _runs(member: np.ndarray, gap_break: np.ndarray) -> list[tuple[int, int]]:
    """Contiguous True runs of ``member``; a flagged gap between i and i+1 also ends a run."""
    runs: list[tuple[int, int]] = []
    start: int | None = None
    for index, inside in enumerate(member):
        if inside and start is None:
            start = index
        ends_here = inside and (
            index == len(member) - 1 or not member[index + 1] or gap_break[index]
        )
        if start is not None and ends_here:
            runs.append((start, index))
            start = None
        elif not inside:
            start = None
    return runs


def _mean(values: np.ndarray) -> float:
    present = values[~np.isnan(values)]
    return float(present.mean()) if present.size else float("nan")


def _circular_mean_hours(hours: np.ndarray) -> float:
    present = hours[~np.isnan(hours)]
    if present.size == 0:
        return float("nan")
    angle = 2.0 * np.pi * present / 24.0
    mean = np.arctan2(np.sin(angle).mean(), np.cos(angle).mean())
    return float((mean / (2.0 * np.pi) * 24.0) % 24.0)


@dataclass(frozen=True, slots=True)
class SampleConfig:
    lead_window_min: tuple[float, float] = (60.0, 270.0)
    inputs_low: int = 4
    inputs_polar: int = 4
    require_complete: bool = True


@dataclass(frozen=True, slots=True)
class _PassColumns:
    """The columns of some passes as arrays, in the order of the table (by start time)."""

    ids: npt.NDArray[np.int64]
    start: npt.NDArray[np.datetime64]
    end: npt.NDArray[np.datetime64]
    mid: npt.NDArray[np.datetime64]
    hemisphere: npt.NDArray[np.str_]
    ascending: npt.NDArray[np.bool_]

    @classmethod
    def of(cls, segments: pd.DataFrame) -> _PassColumns:
        def times(name: str) -> npt.NDArray[np.datetime64]:
            index = pd.DatetimeIndex(segments[name])
            return np.asarray(index.tz_convert("UTC").tz_localize(None), dtype="datetime64[ns]")

        return cls(
            segments["segment_id"].to_numpy(dtype=np.int64),
            times("start_utc"),
            times("end_utc"),
            times("mid_utc"),
            segments["hemisphere"].to_numpy(dtype=np.str_),
            segments["direction"].astype(str).to_numpy() == "ascending",
        )

    @property
    def outbound(self) -> npt.NDArray[np.bool_]:
        """Segments flown away from the pole of their hemisphere."""
        return np.asarray((self.hemisphere == "north") != self.ascending)

    def last_before(
        self,
        t0: np.datetime64,
        count: int,
        hemisphere: str | None = None,
        among: npt.NDArray[np.bool_] | None = None,
    ) -> tuple[int, ...]:
        """Ids of the latest ``count`` passes that ended at or before ``t0``, oldest first."""
        ended = self.end <= t0
        if hemisphere is not None:
            ended = ended & (self.hemisphere == hemisphere)
        if among is not None:
            ended = ended & among
        return tuple(int(i) for i in self.ids[ended][-count:]) if count > 0 else ()


def _utc(moment: np.datetime64) -> pd.Timestamp:
    return pd.Timestamp(moment).tz_localize("UTC")


def _minutes(value: float) -> np.timedelta64:
    return np.timedelta64(int(round(value * 60.0e9)), "ns")


def build_samples(segments: pd.DataFrame, *, config: SampleConfig | None = None) -> pd.DataFrame:
    """Forecast samples: (polar pass end = t0, low-latitude target 1-4.5 h ahead).

    Inputs attached to each sample are segment ids: the last ``inputs_low``
    low segments ending at or before t0, the last ``inputs_polar`` polar passes
    per hemisphere ending at or before t0 (the one ending at t0 included), and
    the last mid-latitude segment ending at or before t0. Every input ends at
    or before t0 and the target starts after t0; ``check_no_leakage`` asserts it.

    ``input_mid_<hemisphere>_segments`` lists, for each of those polar passes in
    the same order, the mid-latitude segment the satellite crossed on its way
    in (``-1`` when that segment is missing). It gives a control block with the
    count, hemispheres and times of the polar block, a few minutes staler.

    ``input_low_older_segments`` and ``input_mid_out_<hemisphere>_segments`` complete the
    low- and mid-latitude segments of the hours that the polar block spans: two
    polar and two low-latitude passes per orbit, so as many low segments as there are polar
    passes, less the ``inputs_low`` latest; and the latest mid-latitude segments flown away
    from each pole, which the matched block leaves out.
    """
    cfg = config or SampleConfig()
    if segments.empty:
        return pd.DataFrame()
    usable = segments[segments["complete"]] if cfg.require_complete else segments
    tables = {name: usable[usable["band"] == name] for name in ("polar", "low", "mid")}
    polar, low, mid = (_PassColumns.of(tables[name]) for name in ("polar", "low", "mid"))
    target_value = tables["low"]["target_mean"].to_numpy(dtype=np.float64)
    target_lst = tables["low"]["lst_mean_h"].to_numpy(dtype=np.float64)
    first, last = (_minutes(edge) for edge in cfg.lead_window_min)
    partner = mid_partners(tables["polar"], tables["mid"])
    outbound = mid.outbound
    rows: list[dict[str, object]] = []
    for k in range(len(polar.ids)):
        t0 = polar.end[k]
        aims = np.where((low.mid >= t0 + first) & (low.mid <= t0 + last) & (low.start > t0))[0]
        if aims.size == 0:
            continue
        north = polar.last_before(t0, cfg.inputs_polar, "north")
        south = polar.last_before(t0, cfg.inputs_polar, "south")
        newest_mid = mid.last_before(t0, 1)
        newest_low = low.last_before(t0, cfg.inputs_low)
        shared: dict[str, object] = {
            "input_low_segments": newest_low,
            "input_low_older_segments": tuple(
                i for i in low.last_before(t0, 2 * cfg.inputs_polar) if i not in newest_low
            ),
            "input_polar_north_segments": north,
            "input_polar_south_segments": south,
            "input_mid_north_segments": tuple(partner[i] for i in north),
            "input_mid_south_segments": tuple(partner[i] for i in south),
            "input_mid_out_north_segments": mid.last_before(
                t0, cfg.inputs_polar, "north", outbound
            ),
            "input_mid_out_south_segments": mid.last_before(
                t0, cfg.inputs_polar, "south", outbound
            ),
            "input_mid_segment": newest_mid[0] if newest_mid else None,
        }
        later = (mid.start >= t0) & (mid.hemisphere == polar.hemisphere[k])
        for aim in aims:
            rows.append(
                {
                    "t0_utc": _utc(t0),
                    "polar_segment": int(polar.ids[k]),
                    "polar_hemisphere": str(polar.hemisphere[k]),
                    "target_segment": int(low.ids[aim]),
                    "target_mid_utc": _utc(low.mid[aim]),
                    "lead_time_min": float((low.mid[aim] - t0) / np.timedelta64(1, "m")),
                    "target_value": float(target_value[aim]),
                    "target_lst_h": float(target_lst[aim]),
                    **shared,
                    "input_mid_after_segment": _mid_after(mid, later, low.start[aim]),
                }
            )
    samples = pd.DataFrame(rows)
    if not samples.empty:
        check_no_leakage(samples, segments)
    return samples


#: From the poleward edge of the 40-55 degree band to 63 degrees is about two minutes of flight;
#: a longer wait means that the segment next to the pass is missing.
MAX_PARTNER_GAP = np.timedelta64(20, "m")


def mid_partners(polar: pd.DataFrame, mid: pd.DataFrame) -> dict[int, int]:
    """Polar segment id -> id of the mid-latitude segment just before it, or -1."""
    passes, candidates = _PassColumns.of(polar), _PassColumns.of(mid)
    partners: dict[int, int] = {}
    for hemisphere in ("north", "south"):
        mine = passes.hemisphere == hemisphere
        near = candidates.hemisphere == hemisphere
        order = np.argsort(candidates.end[near], kind="stable")
        ends, ids = candidates.end[near][order], candidates.ids[near][order]
        starts = passes.start[mine]
        position = np.searchsorted(ends, starts, side="right") - 1
        for segment_id, start, at in zip(passes.ids[mine], starts, position, strict=True):
            close = at >= 0 and start - ends[at] <= MAX_PARTNER_GAP
            partners[int(segment_id)] = int(ids[at]) if close else -1
    return partners


def _mid_after(
    mid: _PassColumns, later: npt.NDArray[np.bool_], target_start: np.datetime64
) -> int | None:
    """First mid-latitude segment after the polar pass that ends before the target starts.

    This is the second B3t definition (plan 04): a mid-latitude measurement
    *fresher* than the polar pass. It ends after t0 by construction, so it is
    exempt from the t0 rule in ``check_no_leakage`` but must end before the
    target starts.
    """
    usable = mid.ids[later & (mid.end < target_start)]
    return None if usable.size == 0 else int(usable[0])


def _ids(value: object) -> list[int]:
    """The segment ids in a cell: a tuple, one id, or nothing."""
    if isinstance(value, tuple | list):
        return [int(i) for i in value if int(i) >= 0]
    if value is None or value != value:  # None or NaN
        return []
    return [int(str(value).split(".")[0])]


_INPUT_COLUMNS = (
    "input_low_segments",
    "input_low_older_segments",
    "input_polar_north_segments",
    "input_polar_south_segments",
    "input_mid_north_segments",
    "input_mid_south_segments",
    "input_mid_out_north_segments",
    "input_mid_out_south_segments",
    "input_mid_segment",
)


def check_no_leakage(samples: pd.DataFrame, segments: pd.DataFrame) -> None:
    """Raise if an input segment ends after its sample t0 or a target starts at or before it.

    ``input_mid_after_segment`` is the one input allowed to end after t0 (it
    defines a later issue time); it must still end before the target starts.
    """
    table = _PassColumns.of(segments)
    start_of = dict(zip(table.ids.tolist(), table.start, strict=True))
    end_of = dict(zip(table.ids.tolist(), table.end, strict=True))
    issue = np.asarray(
        pd.DatetimeIndex(samples["t0_utc"]).tz_convert("UTC").tz_localize(None),
        dtype="datetime64[ns]",
    )
    present = [c for c in (*_INPUT_COLUMNS, "input_mid_after_segment") if c in samples.columns]
    cells = {name: samples[name].tolist() for name in present}
    for row, (t0, target) in enumerate(zip(issue, samples["target_segment"].tolist(), strict=True)):
        used = [i for name in _INPUT_COLUMNS if name in cells for i in _ids(cells[name][row])]
        late = [i for i in used if end_of[i] > t0]
        if late:
            raise AssertionError(f"inputs {late} end after t0 = {_utc(t0).isoformat()}.")
        target_start = start_of[int(target)]
        if target_start <= t0:
            raise AssertionError(f"target {target} starts at or before t0.")
        for after in _ids(cells.get("input_mid_after_segment", [None] * len(samples))[row]):
            if end_of[after] >= target_start:
                raise AssertionError(f"mid_after {after} ends at or after the target.")


__all__ = [
    "DEFAULT_BANDS",
    "Band",
    "SampleConfig",
    "SegmentationConfig",
    "build_samples",
    "check_no_leakage",
    "mid_partners",
    "orbit_direction",
    "orbit_numbers",
    "segment_track",
]
