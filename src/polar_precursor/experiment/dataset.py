"""Design matrices per storm window from daily density files (the pilot's input).

The unit of the thesis is the storm. For each catalogue row the daily ESA
density files covering ``[disturbance − pre_hours, window_end]`` are read and
concatenated into one track (so that the first samples of a storm see the
passes of the previous day), then: quasi-dipole coordinates (when apexpy is
installed; geographic latitude otherwise, recorded in the coverage row),
quiet reference density, band segments, forecast samples, and the design
matrix with drivers. Samples are kept only when ``t0`` lies inside the storm
window. One parquet per storm is cached under ``cache_dir`` and reused when
its configuration digest matches.

Beside the design every storm leaves its table of passes (``segment_track`` plus the published
models on each pass). Everything that asks another question of the same storms, such as a later
data arrival, the polar passes of the other satellite or a superposed epoch, starts from it
(``design.history``). With ``Extras.track_cache`` the finished tracks are kept as well: reading
the CDF files, the coordinates and the reference model take most of the time, and a second build
with other latitude bands then takes minutes.

File names: CHAMP ``CH_OPER_DNS_ACC_2__<YYYYMMDD>T000000_<YYYYMMDD>T235959_<vvvv>.cdf`` and
GRACE-A ``GR_OPER_DNS1ACC_2__…`` (both seen on disk). GRACE-FO ``GF_OPER_DNS1ACC_2__…_0003.cdf``
stands in the listing of the server (30 December 2026) and GRACE-B ``GR_OPER_DNS2ACC_2__…`` in
plan 01; no file of either has been opened yet.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.matrix import DESIGN_VERSION, DriverFunction, build_design
from space_environment.analysis.empirical_models import (
    EmpiricalModel,
    forecast_columns,
    pass_means,
)
from space_environment.analysis.passes import (
    DEFAULT_BANDS,
    Band,
    SampleConfig,
    SegmentationConfig,
    build_samples,
    segment_track,
)
from space_environment.analysis.reference_density import (
    REFERENCE_COLUMN,
    ReferenceModel,
    add_reference_density,
)
from space_environment.io.toleos import read_dns_acc_cdf
from space_environment.physics.magnetic_coordinates import (
    add_centred_dipole,
    add_quasi_dipole,
    apexpy_available,
)

#: Hours before a disturbance from which forecast times are issued (coverage ``start``).
PRE_HOURS = 6.0

FILE_PREFIX: dict[str, str] = {
    "CHAMP": "CH_OPER_DNS_ACC_2__",
    "GRACE-A": "GR_OPER_DNS1ACC_2__",
    "GRACE-B": "GR_OPER_DNS2ACC_2__",
    "GRACE-FO": "GF_OPER_DNS1ACC_2__",  # the first of the two satellites, GRACE-C
}


class DensityStandIn(Protocol):
    """Density at the positions of a track that is handed over without its own density."""

    @property
    def label(self) -> str: ...

    def __call__(self, positions: pd.DataFrame, satellite: str) -> np.ndarray: ...


@dataclass(frozen=True, slots=True)
class Extras:
    """What a build adds to, or changes in, the registered design."""

    #: Further feature functions of t0 by column prefix: ``{"aur": ..., "heat": ...}``.
    layers: Mapping[str, DriverFunction] = field(default_factory=dict)
    #: Published models, evaluated on every pass and as forecasts.
    models: tuple[EmpiricalModel, ...] = ()
    bands: tuple[Band, ...] = DEFAULT_BANDS
    #: ``"quasi-dipole"`` (apexpy) or ``"dipole"`` (stand-in for synthetic files).
    magnetic: str = "quasi-dipole"
    track_cache: Path | None = None
    #: Takes the place of the measured density (``experiment.blind``); None: the files count.
    stand_in: DensityStandIn | None = None
    #: Digest of the driver and index values behind ``drivers``, ``layers`` and ``models``: a
    #: stored storm is built again when they change.
    inputs: str = ""

    def __post_init__(self) -> None:
        if self.magnetic not in ("quasi-dipole", "dipole"):
            raise ValueError("magnetic must be 'quasi-dipole' or 'dipole'.")

    @property
    def label(self) -> str:
        """Part of the cache identity; empty for the plain build."""
        parts = []
        if self.layers:
            parts.append("layers=" + ",".join(sorted(self.layers)))
        if self.models:
            parts.append("models=" + ",".join(sorted(m.name for m in self.models)))
        if self.bands != DEFAULT_BANDS:
            parts.append(
                "bands=" + ",".join(f"{b.name}:{b.lower_deg:g}-{b.upper_deg:g}" for b in self.bands)
            )
        if self.magnetic != "quasi-dipole":
            parts.append(f"magnetic={self.magnetic}")
        if self.stand_in is not None:
            parts.append(f"density={self.stand_in.label}")
        if self.inputs:
            parts.append(f"inputs={self.inputs}")
        return ";".join(parts)


def write_parquet(frame: pd.DataFrame, path: Path) -> None:
    """Write next to the target and rename, so that an interrupted run leaves no half file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    draft = path.with_name(path.name + ".part")
    frame.to_parquet(draft, index=False)
    draft.replace(path)


def daily_file(cdf_dir: Path, satellite: str, day: pd.Timestamp) -> Path | None:
    """The daily product file for ``day`` (any version suffix), or None."""
    if satellite not in FILE_PREFIX:
        raise ValueError(f"unknown satellite {satellite!r}; known: {list(FILE_PREFIX)}.")
    stamp = day.strftime("%Y%m%d")
    pattern = f"{FILE_PREFIX[satellite]}{stamp}T000000_{stamp}T235959_*.cdf"
    matches = sorted(cdf_dir.rglob(pattern))
    return matches[-1] if matches else None


def daily_files(cdf_dir: Path, satellite: str) -> dict[str, Path]:
    """Day (YYYYMMDD) to product file, as ``daily_file`` finds them, with one look at the folder."""
    if satellite not in FILE_PREFIX:
        raise ValueError(f"unknown satellite {satellite!r}; known: {list(FILE_PREFIX)}.")
    prefix = FILE_PREFIX[satellite]
    out: dict[str, Path] = {}
    for path in sorted(cdf_dir.rglob(f"{prefix}*.cdf")):
        stamp = path.name[len(prefix) : len(prefix) + 8]
        if path.name.startswith(f"{prefix}{stamp}T000000_{stamp}T235959_"):
            out[stamp] = path
    return out


def storm_window(
    storm: pd.Series, pre_hours: float = PRE_HOURS
) -> tuple[pd.Timestamp, pd.Timestamp]:
    """First and last moment whose density is read for a storm."""
    start = pd.Timestamp(storm["disturbance_utc"]) - pd.Timedelta(pre_hours, unit="h")
    return start, pd.Timestamp(storm["window_end_utc"])


def reach_beyond(storm: pd.Series, storms: pd.DataFrame, lead_max_min: float) -> pd.Timedelta:
    """How far past its window a storm is read: far enough for the targets of the last forecasts
    when another storm of the cluster takes over there, not at all when none does.

    A forecast issued in the last hours of a window has its targets after the end. Within a
    cluster those hours are measured (they belong to the next storm); after the last storm of a
    cluster they are not part of the study.
    """
    end = pd.Timestamp(storm["window_end_utc"])
    later = storms[
        (storms["cluster"] == storm["cluster"])
        & (storms["disturbance_utc"] > storm["disturbance_utc"])
        & (storms["disturbance_utc"] <= end + pd.Timedelta(PRE_HOURS, unit="h"))
    ]
    # half an hour more, so that the last target pass is complete
    return pd.Timedelta(lead_max_min + 30.0 if len(later) else 0.0, unit="min")


def known_at_low_ends(
    segments: pd.DataFrame,
    drivers: DriverFunction,
    start: pd.Timestamp,
    end: pd.Timestamp,
    prefix: str = "drv_",
) -> pd.DataFrame:
    """``drv_*`` at the end of every complete low-latitude pass inside a storm window, else NaN.

    The design holds the drivers at the ends of polar passes. The experiment with the roles
    exchanged (``experiment.mechanism``) forecasts from the ends of low-latitude passes and has
    to know what was known then, not one crossing earlier.
    """
    low = segments["complete"] & (segments["band"] == "low")
    at = segments.loc[low & segments["end_utc"].between(start, end), "end_utc"]
    rows = pd.DataFrame([drivers(when.floor("min")) for when in at], index=at.index)
    return rows.add_prefix(prefix).reindex(segments.index)


def storm_days(start: pd.Timestamp, end: pd.Timestamp) -> list[pd.Timestamp]:
    first = start.tz_convert("UTC").floor("D")
    last = end.tz_convert("UTC").floor("D")
    return list(pd.date_range(first, last, freq="D"))


@dataclass(frozen=True, slots=True)
class StormCoverage:
    storm_row: int
    group: int
    intensity: str
    start: pd.Timestamp
    end: pd.Timestamp
    days_needed: int
    days_found: int
    track_records: int
    valid_fraction: float
    segments: int
    samples: int
    design_rows: int
    magnetic: str
    cached: bool

    def as_dict(self) -> dict[str, object]:
        return {
            "storm_row": self.storm_row,
            "group": self.group,
            "intensity": self.intensity,
            "start": self.start,
            "end": self.end,
            "days_needed": self.days_needed,
            "days_found": self.days_found,
            "track_records": self.track_records,
            "valid_fraction": self.valid_fraction,
            "segments": self.segments,
            "samples": self.samples,
            "design_rows": self.design_rows,
            "magnetic": self.magnetic,
            "cached": self.cached,
        }


def _cache_key(
    config: ExperimentConfig,
    satellite: str,
    storm_identity: str,
    stride: int,
    *,
    has_drivers: bool,
    has_oracle: bool,
    reference_label: str = "",
    extras: str = "",
) -> str:
    """Cache identity: design version, sample settings, satellite, storm, reference stride,
    and whether driver / oracle columns were attached (a coverage-only build without
    drivers must never be served to a run that expects them). Settings of the tests are
    not part of it (``ExperimentConfig.design_digest``).

    The storm is identified by its disturbance time, not by its row in the
    catalogue table: row numbers restart in every catalogue build (measured
    2026-10-06: a 2006-2010 coverage run was served 2001-2005 designs).
    """
    text = (
        f"v{DESIGN_VERSION}|{config.design_digest()}|{satellite}|{storm_identity}|{stride}"
        f"|drv={int(has_drivers)}|oracle={int(has_oracle)}|ref={reference_label}"
        + (f"|{extras}" if extras else "")
    )
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


#: Columns of a finished track; single precision holds them far below the product's 1e-14 kg/m3.
_TRACK_COLUMNS = (
    "latitude_deg",
    "longitude_deg",
    "altitude_m",
    "local_solar_time_h",
    "density_kg_m3",
    "qd_latitude_deg",
    "mlt_h",
    REFERENCE_COLUMN,
)


class UnreadableDay(ValueError):
    """A density file is there but cannot be read; as a rule its download was cut off."""


def _read_day(path: Path) -> pd.DataFrame:
    try:
        return read_dns_acc_cdf(path)
    except Exception as problem:  # the CDF reader raises whatever the broken bytes lead to
        raise UnreadableDay(
            f"{path} cannot be read ({type(problem).__name__}: {problem}). Delete it and fetch it "
            "again."
        ) from problem


def load_storm_track(
    files: Sequence[Path],
    start: pd.Timestamp,
    end: pd.Timestamp,
    *,
    reference_model: ReferenceModel,
    reference_stride: int = 6,
    magnetic: str = "quasi-dipole",
    cache_dir: Path | None = None,
) -> tuple[pd.DataFrame, str, str | None, str]:
    """Daily files as one track in ``[start, end]`` with coordinates and reference density.

    Returns the track, the latitude column for the bands, the magnetic local time column and a
    label that says which latitude it is. ``cache_dir`` keeps the finished track.
    """
    if magnetic == "dipole":
        latitude, mlt, label = "qd_latitude_deg", "mlt_h", "centred dipole (stand-in)"
    elif apexpy_available():
        latitude, mlt, label = "qd_latitude_deg", "mlt_h", "quasi-dipole (apexpy)"
    else:
        latitude, mlt, label = "latitude_deg", None, "geographic (apexpy missing)"
    cache_file = None
    if cache_dir is not None:
        text = "|".join(
            [
                *(path.name for path in files),
                start.isoformat(),
                end.isoformat(),
                label,
                reference_model.label,
                str(reference_stride),
            ]
        )
        cache_file = cache_dir / f"track_{hashlib.sha256(text.encode()).hexdigest()[:20]}.parquet"
        if cache_file.exists():
            return _unpacked(pd.read_parquet(cache_file)), latitude, mlt, label
    track = pd.concat([_read_day(path) for path in files]).sort_index()
    track = track[(track.index >= start) & (track.index <= end)]
    if track.empty:
        return track, "latitude_deg", None, "none"
    if magnetic == "dipole":
        track = add_centred_dipole(track)
    elif mlt is not None:
        track = add_quasi_dipole(track)
    track = add_reference_density(track, reference_model, stride=reference_stride)
    packed = _packed(track)
    if cache_file is not None:
        write_parquet(packed, cache_file)
    return _unpacked(packed), latitude, mlt, label


def _packed(track: pd.DataFrame) -> pd.DataFrame:
    """Single precision; also the form in which a fresh track is used, so that a cached and a
    fresh build give the same design to the last bit."""
    out = {c: track[c].to_numpy(dtype=np.float32) for c in _TRACK_COLUMNS if c in track.columns}
    flag = track["validity_flag"].fillna(1).to_numpy(dtype=np.int8)
    return pd.DataFrame({"time_utc": track.index, **out, "validity_flag": flag})


def _unpacked(packed: pd.DataFrame) -> pd.DataFrame:
    track = packed.set_index("time_utc")
    reals = [c for c in _TRACK_COLUMNS if c in track.columns]
    return track.astype(dict.fromkeys(reals, np.float64))


@dataclass(frozen=True, slots=True)
class StormBuild:
    """What one storm window of one satellite leaves behind."""

    design: pd.DataFrame
    passes: pd.DataFrame
    coverage: StormCoverage


def build_storm(
    storm: pd.Series,
    storms: pd.DataFrame,
    *,
    cdf_dir: Path,
    satellite: str,
    reference_model: ReferenceModel,
    drivers: DriverFunction | None,
    config: ExperimentConfig,
    oracle_drivers: DriverFunction | None = None,
    extras: Extras | None = None,
    pre_hours: float = PRE_HOURS,
    reference_stride: int = 6,
    cache_dir: Path | None = None,
    force: bool = False,
    files: Mapping[str, Path] | None = None,
) -> StormBuild:
    """Design rows, passes and a coverage record of one storm window (empty when no file).

    ``files`` is what ``daily_files`` returned, when many storms are built. A stored build serves
    again unless a day has arrived that it did not read.
    """
    extra = extras or Extras()
    storm_row = int(str(storm.name))
    start, end = storm_window(storm, pre_hours)
    group = int(storm["cluster"])
    days = storm_days(start, end)
    last_read = end + reach_beyond(storm, storms, config.samples.lead_window_min[1])

    def on_disk(day: pd.Timestamp) -> Path | None:
        if files is None:
            return daily_file(cdf_dir, satellite, day)
        return files.get(day.strftime("%Y%m%d"))

    looked_up = {day: on_disk(day) for day in storm_days(start, last_read)}
    present = [path for path in looked_up.values() if path is not None]
    found = [looked_up[day] for day in days if looked_up[day] is not None]

    def coverage(found: int, magnetic: str, *, cached: bool, **counts: float) -> StormCoverage:
        return StormCoverage(
            storm_row=storm_row,
            group=group,
            intensity=str(storm["intensity"]),
            start=start,
            end=end,
            days_needed=len(days),
            days_found=found,
            track_records=int(counts.get("records", 0)),
            valid_fraction=float(counts.get("valid", float("nan"))),
            segments=int(counts.get("segments", 0)),
            samples=int(counts.get("samples", 0)),
            design_rows=int(counts.get("rows", 0)),
            magnetic=magnetic,
            cached=cached,
        )

    cache_file = passes_file = None
    if cache_dir is not None:
        key = _cache_key(
            config,
            satellite,
            f"{pd.Timestamp(storm['disturbance_utc']).isoformat()}/{last_read.isoformat()}",
            reference_stride,
            has_drivers=drivers is not None,
            has_oracle=oracle_drivers is not None,
            reference_label=reference_model.label,
            extras=extra.label,
        )
        stamp = pd.Timestamp(storm["disturbance_utc"]).strftime("%Y%m%dT%H%M")
        cache_file = cache_dir / f"{satellite}_{stamp}_{key}.parquet"
        passes_file = cache_dir / f"{satellite}_{stamp}_{key}_passes.parquet"
        stored = None
        if cache_file.exists() and passes_file.exists() and not force:
            stored = pd.read_parquet(cache_file)
        if stored is not None and {p.name for p in present} <= set(stored.attrs.get("files", [])):
            design, meta = stored, stored.attrs
            # The catalogue may have been renumbered since; the passes follow the storm.
            passes = pd.read_parquet(passes_file).assign(storm_row=storm_row, group=group)
            design["info_storm_row"] = float(storm_row)
            return StormBuild(
                design,
                passes,
                coverage(
                    int(meta.get("days_found", -1)),
                    str(meta.get("magnetic", "?")),
                    cached=True,
                    records=int(meta.get("track_records", -1)),
                    valid=float(meta.get("valid_fraction", float("nan"))),
                    segments=int(meta.get("segments", -1)),
                    samples=int(meta.get("samples", -1)),
                    rows=len(design),
                ),
            )

    nothing = pd.DataFrame()
    if not found:
        return StormBuild(nothing, nothing, coverage(0, "none", cached=False))
    track, band_latitude, mlt, magnetic = load_storm_track(
        present,
        start - pd.Timedelta(6, unit="h"),
        last_read,
        reference_model=reference_model,
        reference_stride=reference_stride,
        magnetic=extra.magnetic,
        cache_dir=extra.track_cache,
    )
    if track.empty:
        return StormBuild(nothing, nothing, coverage(len(found), "none", cached=False))
    if extra.stand_in is not None:
        positions = track.drop(columns="density_kg_m3")
        track = positions.assign(density_kg_m3=extra.stand_in(positions, satellite))
    valid = float((track["validity_flag"] == 0).mean())
    segments = segment_track(
        track,
        band_latitude=band_latitude,
        mlt=mlt,
        reference=REFERENCE_COLUMN,
        config=SegmentationConfig(bands=extra.bands),
    )
    if segments.empty:
        counts = {"records": len(track), "valid": valid}
        return StormBuild(nothing, nothing, coverage(len(found), magnetic, cached=False, **counts))
    passes = segments.assign(satellite=satellite, storm_row=storm_row, group=group)
    if drivers is not None:
        begin = storm["disturbance_utc"]
        known = [known_at_low_ends(segments, drivers, begin, end)]
        if "l1" in extra.layers:
            known.append(known_at_low_ends(segments, extra.layers["l1"], begin, end, "l1_"))
        passes = pd.concat([passes, *known], axis=1)
    for model in extra.models:
        passes[f"emp_{model.name}"] = pass_means(track, segments, segments, model)
    samples = build_samples(
        segments,
        config=SampleConfig(
            lead_window_min=config.samples.lead_window_min,
            inputs_low=config.samples.inputs_low,
            inputs_polar=config.samples.inputs_polar,
        ),
    )
    if not samples.empty:
        samples = samples[(samples["t0_utc"] >= start) & (samples["t0_utc"] <= end)].reset_index(
            drop=True
        )
    counts = {"records": len(track), "valid": valid, "segments": len(segments)}
    if samples.empty:
        return StormBuild(nothing, passes, coverage(len(found), magnetic, cached=False, **counts))
    design = build_design(
        samples,
        segments,
        storms=storms,
        satellite=satellite,
        lead_bin_edges_min=config.samples.lead_bin_edges_min,
        drivers=drivers,
        oracle_drivers=oracle_drivers,
        layers=extra.layers,
        empirical=forecast_columns(track, segments, samples, extra.models)
        if extra.models
        else None,
        inputs_low=config.samples.inputs_low,
        inputs_polar=config.samples.inputs_polar,
        keep_outside_storms=True,
    )
    # A forecast time belongs to the one storm whose window holds it. The hours read before this
    # window can lie in the window of the storm before, and that storm builds them itself. Until
    # version 5 the samples of the last hours before a second storm of a cluster counted twice
    # (471 of the pilot's 20525 rows).
    # ``assign_storms`` numbers rows by position; everything else uses the catalogue's own label.
    position = int(np.flatnonzero(storms.index == storm.name)[0])
    design = design[design["info_storm_row"] == position]
    design = design.assign(info_storm_row=float(storm_row)).reset_index(drop=True)
    design.attrs.update(
        {
            "days_found": len(found),
            "track_records": len(track),
            "valid_fraction": valid,
            "segments": len(segments),
            "samples": len(samples),
            "magnetic": magnetic,
            "reference_model": reference_model.label,
            "reference_stride": reference_stride,
            "files": [path.name for path in present],
        }
    )
    if cache_file is not None and passes_file is not None:
        write_parquet(passes, passes_file)
        write_parquet(design, cache_file)
    counts |= {"samples": len(samples), "rows": len(design)}
    return StormBuild(design, passes, coverage(len(found), magnetic, cached=False, **counts))


def build_storm_design(
    storm: pd.Series,
    storms: pd.DataFrame,
    *,
    cdf_dir: Path,
    satellite: str,
    reference_model: ReferenceModel,
    drivers: DriverFunction | None,
    config: ExperimentConfig,
    oracle_drivers: DriverFunction | None = None,
    pre_hours: float = PRE_HOURS,
    reference_stride: int = 6,
    cache_dir: Path | None = None,
    force: bool = False,
) -> tuple[pd.DataFrame, StormCoverage]:
    """Design rows of one storm window plus a coverage record (empty frame when no file)."""
    built = build_storm(
        storm,
        storms,
        cdf_dir=cdf_dir,
        satellite=satellite,
        reference_model=reference_model,
        drivers=drivers,
        config=config,
        oracle_drivers=oracle_drivers,
        pre_hours=pre_hours,
        reference_stride=reference_stride,
        cache_dir=cache_dir,
        force=force,
    )
    return built.design, built.coverage


@dataclass(frozen=True, slots=True)
class Dataset:
    design: pd.DataFrame
    coverage: pd.DataFrame
    passes: pd.DataFrame


def build_tables(
    storms: pd.DataFrame,
    *,
    cdf_dir: Path,
    satellite: str,
    reference_model: ReferenceModel,
    drivers: DriverFunction | None,
    config: ExperimentConfig,
    oracle_drivers: DriverFunction | None = None,
    extras: Extras | None = None,
    storm_rows: Sequence[int] | None = None,
    pre_hours: float = PRE_HOURS,
    reference_stride: int = 6,
    cache_dir: Path | None = None,
    force: bool = False,
    progress: Callable[[StormCoverage], None] | None = None,
) -> Dataset:
    """Design, coverage (one row per storm) and passes over the selected storms."""
    selected = storms if storm_rows is None else storms.loc[list(storm_rows)]
    files = daily_files(cdf_dir, satellite)
    designs: list[pd.DataFrame] = []
    passes: list[pd.DataFrame] = []
    records: list[dict[str, object]] = []
    for _, storm in selected.iterrows():
        built = build_storm(
            storm,
            storms,
            cdf_dir=cdf_dir,
            satellite=satellite,
            reference_model=reference_model,
            drivers=drivers,
            config=config,
            oracle_drivers=oracle_drivers,
            extras=extras,
            pre_hours=pre_hours,
            reference_stride=reference_stride,
            cache_dir=cache_dir,
            force=force,
            files=files,
        )
        records.append(built.coverage.as_dict())
        if not built.design.empty:
            designs.append(built.design)
        if not built.passes.empty:
            passes.append(built.passes)
        if progress is not None:
            progress(built.coverage)
    design = pd.concat(designs, ignore_index=True) if designs else pd.DataFrame()
    if not design.empty:
        design = design[design["group"] >= 0].reset_index(drop=True)
        if not np.isfinite(design["target_value"]).all():
            raise ValueError("a target value is not finite; the pass table holds a broken pass.")
        design = cluster_prestorm_level(design)
    return Dataset(
        design,
        pd.DataFrame(records),
        pd.concat(passes, ignore_index=True) if passes else pd.DataFrame(),
    )


def build_dataset(
    storms: pd.DataFrame,
    *,
    cdf_dir: Path,
    satellite: str,
    reference_model: ReferenceModel,
    drivers: DriverFunction | None,
    config: ExperimentConfig,
    oracle_drivers: DriverFunction | None = None,
    storm_rows: Sequence[int] | None = None,
    pre_hours: float = PRE_HOURS,
    reference_stride: int = 6,
    cache_dir: Path | None = None,
    force: bool = False,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Concatenated design over the selected storms and one coverage row per storm."""
    built = build_tables(
        storms,
        cdf_dir=cdf_dir,
        satellite=satellite,
        reference_model=reference_model,
        drivers=drivers,
        config=config,
        oracle_drivers=oracle_drivers,
        storm_rows=storm_rows,
        pre_hours=pre_hours,
        reference_stride=reference_stride,
        cache_dir=cache_dir,
        force=force,
    )
    return built.design, built.coverage


def cluster_prestorm_level(design: pd.DataFrame) -> pd.DataFrame:
    """Give every row of a cluster the level measured before its *first* storm.

    Each storm row of the catalogue brings its own ``base_*`` values, but the hours before the
    second storm of a cluster lie in the recovery of the first (plan 04, "Hedef değişken").
    The columns depend on the target's sector, so each orbit direction takes the values of its
    own first row.
    """
    columns = ["base_same_sector", "base_other_sector"]
    if not set(columns) <= set(design.columns):
        return design
    out = design.copy()
    values = out[columns].to_numpy(dtype=np.float64).copy()
    direction = out["target_direction"].to_numpy()
    order = np.argsort(out["t0_utc"].to_numpy(), kind="stable")
    keys = pd.MultiIndex.from_arrays(
        [out["satellite"].to_numpy(), out["group"].to_numpy(), direction]
    )
    codes, _ = pd.factorize(keys)
    first = np.full(codes.max() + 1, -1)
    for position in order:
        if first[codes[position]] < 0:
            first[codes[position]] = position
    out[columns] = values[first[codes]]
    return out


__all__ = [
    "FILE_PREFIX",
    "Dataset",
    "Extras",
    "StormBuild",
    "StormCoverage",
    "UnreadableDay",
    "build_dataset",
    "build_storm",
    "build_storm_design",
    "build_tables",
    "cluster_prestorm_level",
    "daily_file",
    "daily_files",
    "reach_beyond",
    "load_storm_track",
    "storm_days",
    "storm_window",
    "write_parquet",
]
