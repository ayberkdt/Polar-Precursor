"""Published thermosphere models as forecasts: what they say with the indices known at t0.

A model run after the fact with measured indices is not a forecast, and a forecast compared only
with statistical models of one's own is compared with too little. Every model here therefore has
two forms, chosen by ``known_at``:

``known_at=None``
    the measured indices of the sample's own time ("oracle", what validation papers report);
``known_at=t0``
    only the geomagnetic index intervals that had *ended* by t0; the last one is held.

The solar input (F10.7 and its 81-day mean, S10, M10, Y10) is the same in both forms and the
same as in the quiet reference, so the difference between the forms, and between a model and the
reference, is the geomagnetic part alone.

=========  =====================================  ==============================
name       model                                  geomagnetic input
=========  =====================================  ==============================
``msis``   NRLMSIS 2.1, storm mode (pymsis)       3-hourly ap, 57 h of history
``jb08``   JB2008 (``physics.jb2008``)            dTc of the DTCFILE, hourly
``dtm20``  DTM2020, operational (``swami``)       Kp 3 h earlier, 24-h mean Kp
``liu10``  Liu et al. (2010), CHAMP storms        merging field, 3-h memory
=========  =====================================  ==============================

One caveat applies to ``jb08``: the published DTCFILE is computed from the Dst of whole storms,
so even its "known" form may know more than a forecaster did.

DTM2020 is not part of this package. Its licence is academic and non-commercial and must be
accepted by whoever installs ``swami``; the adapter only calls an installed copy.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from importlib.util import find_spec
from typing import Any, Protocol

import numpy as np
import pandas as pd

from space_environment.analysis.reference_density import REFERENCE_COLUMN, QuietNrlmsisReference
from space_environment.physics.astronomy import (
    geocentric_latitude,
    greenwich_sidereal_angle,
    modified_julian_date,
    sun_position,
)
from space_environment.physics.space_weather import JB2008_LAG_DAYS, GfzIndexProvider

_THREE_HOURS = np.timedelta64(3, "h")
_HOUR = np.timedelta64(1, "h")
_DAY = np.timedelta64(1, "D")


class EmpiricalModel(Protocol):
    @property
    def name(self) -> str:
        """Short name, used in columns."""

    @property
    def label(self) -> str:
        """Name for tables and figures."""

    def density(
        self,
        times: pd.DatetimeIndex,
        latitude_deg: np.ndarray,
        longitude_deg: np.ndarray,
        altitude_m: np.ndarray,
        *,
        known_at: pd.DatetimeIndex | None = None,
    ) -> np.ndarray:
        """Mass density in kg/m3 per sample; NaN where an input is missing."""


def _naive(times: pd.DatetimeIndex) -> np.ndarray:
    if times.tz is None:
        raise ValueError("times must be timezone-aware UTC.")
    return np.asarray(times.tz_convert("UTC").tz_localize(None).to_numpy(), dtype="datetime64[ns]")


@dataclass(frozen=True, slots=True)
class ThreeHourly:
    """A 3-hourly index as one array, with the rule for what is known at an issue time."""

    first: np.datetime64
    values: np.ndarray

    def slot(self, times: np.ndarray) -> np.ndarray:
        return np.asarray((times - self.first) // _THREE_HOURS, dtype=np.int64)

    def at(self, slots: np.ndarray, known: np.ndarray | None) -> np.ndarray:
        """Values of the slots, each capped at the last interval that had ended (``known``)."""
        index = slots if known is None else np.minimum(slots, known)
        inside = (index >= 0) & (index < len(self.values))
        return np.where(inside, self.values[np.clip(index, 0, len(self.values) - 1)], np.nan)

    def last_complete(self, known_at: np.ndarray) -> np.ndarray:
        return self.slot(known_at) - 1

    @classmethod
    def of(cls, provider: GfzIndexProvider, quantity: str) -> ThreeHourly:
        records = provider.table.records
        first = np.datetime64(records[0].day.replace(tzinfo=None), "ns")
        last = np.datetime64(records[-1].day.replace(tzinfo=None), "ns")
        values = np.full(int((last - first) // _DAY + 1) * 8, np.nan)
        for record in records:
            start = int((np.datetime64(record.day.replace(tzinfo=None), "ns") - first) // _DAY) * 8
            slots = getattr(record, quantity)
            values[start : start + 8] = [np.nan if v is None else float(v) for v in slots]
        return cls(first, values)


@dataclass(frozen=True, slots=True)
class StormNrlmsis:
    """NRLMSIS in storm mode (seven-slot ap array)."""

    provider: GfzIndexProvider  # with measured ap
    version: str = "2.1"
    name: str = "msis"
    _ap: ThreeHourly = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "_ap", ThreeHourly.of(self.provider, "ap"))

    @property
    def label(self) -> str:
        return f"NRLMSIS {self.version}, storm mode"

    def ap_array(self, times: np.ndarray, known_at: np.ndarray | None) -> np.ndarray:
        """The model's seven ap values per sample (``index_conventions.nrlmsis_ap_history``)."""
        slot = self._ap.slot(times)
        known = None if known_at is None else self._ap.last_complete(known_at)

        def mean(first: np.ndarray, steps: range) -> np.ndarray:
            return np.mean([self._ap.at(first - k, known) for k in steps], axis=0)

        day = slot - slot % 8
        return np.column_stack(
            [
                mean(day, range(0, -8, -1)),
                *(self._ap.at(slot - k, known) for k in range(4)),
                mean(slot, range(4, 12)),
                mean(slot, range(12, 20)),
            ]
        )

    def density(
        self,
        times: pd.DatetimeIndex,
        latitude_deg: np.ndarray,
        longitude_deg: np.ndarray,
        altitude_m: np.ndarray,
        *,
        known_at: pd.DatetimeIndex | None = None,
    ) -> np.ndarray:
        from pymsis import msis

        ap = self.ap_array(_naive(times), None if known_at is None else _naive(known_at))
        ok = np.isfinite(ap).all(axis=1)
        out = np.full(len(times), np.nan)
        if not ok.any():
            return out
        f107, f107a = QuietNrlmsisReference(self.provider).solar_inputs(times[ok])
        result = msis.calculate(
            _naive(times[ok]),
            np.asarray(longitude_deg, dtype=np.float64)[ok],
            np.asarray(latitude_deg, dtype=np.float64)[ok],
            np.asarray(altitude_m, dtype=np.float64)[ok] / 1000.0,
            f107,
            f107a,
            ap[ok],
            version=self.version,
            geomagnetic_activity=-1,
        )
        out[ok] = np.asarray(result[:, 0], dtype=np.float64)
        return out


@dataclass(frozen=True, slots=True)
class Jb2008Model:
    """JB2008 on the SOLFSMY table and the DTCFILE series (``io.set_jb2008``)."""

    solar: pd.DataFrame
    dtc: pd.Series
    name: str = "jb08"
    label: str = "JB2008"

    def _solar_inputs(self, times: np.ndarray) -> dict[str, np.ndarray]:
        index = _naive(pd.DatetimeIndex(self.solar.index))
        days = times.astype("datetime64[D]").astype("datetime64[ns]")
        out: dict[str, np.ndarray] = {}
        for name, lag in JB2008_LAG_DAYS.items():
            wanted = days - lag * _DAY
            at = np.clip(np.searchsorted(index, wanted), 0, len(index) - 1)
            found = index[at] == wanted
            for key, column in ((name, f"{name}_sfu"), (f"{name}b", f"{name[0]}81c_sfu")):
                values = self.solar[column].to_numpy(dtype=np.float64)
                out[key] = np.where(found, values[at], np.nan)
        return out

    def _temperature_change(self, times: np.ndarray, known_at: np.ndarray | None) -> np.ndarray:
        index = _naive(pd.DatetimeIndex(self.dtc.index))
        values = self.dtc.to_numpy(dtype=np.float64)

        def hour_value(hours: np.ndarray) -> np.ndarray:
            at = np.clip(np.searchsorted(index, hours), 0, len(index) - 1)
            return np.where(index[at] == hours, values[at], np.nan)

        if known_at is not None:
            return hour_value(known_at.astype("datetime64[h]").astype("datetime64[ns]") - _HOUR)
        # Hourly value k holds at k:30 UT, linear in between (space_weather.dtc_at).
        half = np.timedelta64(30, "m")
        earlier = (times - half).astype("datetime64[h]").astype("datetime64[ns]")
        fraction = (times - earlier - half) / _HOUR
        first, second = hour_value(earlier), hour_value(earlier + _HOUR)
        return np.asarray(first + fraction * (second - first))

    def density(
        self,
        times: pd.DatetimeIndex,
        latitude_deg: np.ndarray,
        longitude_deg: np.ndarray,
        altitude_m: np.ndarray,
        *,
        known_at: pd.DatetimeIndex | None = None,
    ) -> np.ndarray:
        from space_environment.physics.jb2008 import jb2008_density  # may have been removed

        naive = _naive(times)
        mjd = modified_julian_date(times)
        height = np.asarray(altitude_m, dtype=np.float64) / 1000.0
        sun_ra, sun_dec = sun_position(mjd)
        day = (naive - naive.astype("datetime64[Y]").astype("datetime64[ns]")) / _DAY + 1.0
        return jb2008_density(
            mjd=mjd,
            day_of_year=day,
            sun_right_ascension=sun_ra,
            sun_declination=sun_dec,
            right_ascension=greenwich_sidereal_angle(mjd)
            + np.radians(np.asarray(longitude_deg, dtype=np.float64)),
            geocentric_latitude=geocentric_latitude(latitude_deg, height),
            height_km=height,
            dtc=self._temperature_change(naive, None if known_at is None else _naive(known_at)),
            **self._solar_inputs(naive),
        )


def jb2008_available() -> bool:
    """Whether the ported model is in this copy of the package (its licence: see that file)."""
    return find_spec("space_environment.physics.jb2008") is not None


def swami_available() -> bool:
    return find_spec("swami") is not None


@dataclass(frozen=True, slots=True)
class Dtm2020Model:
    """DTM2020 through an installed ``swami`` package (operational version: F10.7 and Kp).

    ``swami`` answers one point per call. Its documentation page (read 28 Dec 2026) names the
    arguments but not the unit of ``dens``. DTM codes return g/cm3, which is assumed here; a
    median further than a factor of thirty from the quiet reference raises, so that a wrong unit
    cannot pass.
    """

    provider: GfzIndexProvider
    engine: Any = None
    to_kg_m3: float = 1000.0
    name: str = "dtm20"
    label: str = "DTM2020 (operational)"
    _kp: ThreeHourly = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "_kp", ThreeHourly.of(self.provider, "kp"))
        if self.engine is None:
            if not swami_available():
                raise ImportError(
                    "DTM2020 needs the 'swami' package (github.com/swami-h2020-eu/mcm). Its "
                    "licence is academic and non-commercial: read and accept it before installing."
                )
            from swami import MCM

            object.__setattr__(self, "engine", MCM())

    def density(
        self,
        times: pd.DatetimeIndex,
        latitude_deg: np.ndarray,
        longitude_deg: np.ndarray,
        altitude_m: np.ndarray,
        *,
        known_at: pd.DatetimeIndex | None = None,
    ) -> np.ndarray:
        naive = _naive(times)
        known = None if known_at is None else self._kp.last_complete(_naive(known_at))
        slot = self._kp.slot(naive)
        kp1 = self._kp.at(slot - 1, known)
        kp2 = np.mean([self._kp.at(slot - k, known) for k in range(1, 9)], axis=0)
        f107, f107a = QuietNrlmsisReference(self.provider).solar_inputs(times)
        hours = (naive - naive.astype("datetime64[D]").astype("datetime64[ns]")) / _HOUR
        longitude = np.asarray(longitude_deg, dtype=np.float64)
        local_time = (hours + longitude / 15.0) % 24.0
        day = (naive - naive.astype("datetime64[Y]").astype("datetime64[ns]")) / _DAY + 1.0
        table = np.column_stack(
            [
                np.asarray(altitude_m, dtype=np.float64) / 1000.0,
                day,
                local_time,
                latitude_deg,
                longitude % 360.0,
                f107,
                f107a,
                kp1,
                kp2,
            ]
        )
        out = np.full(len(times), np.nan)
        for i in np.where(np.isfinite(table).all(axis=1))[0]:
            row = [float(v) for v in table[i]]
            answer = self.engine.run(
                altitude=row[0],
                day_of_year=row[1],
                local_time=row[2],
                latitude=row[3],
                longitude=row[4],
                f107=row[5],
                f107m=row[6],
                kp1=row[7],
                kp2=row[8],
            )
            out[i] = float(answer.dens) * self.to_kg_m3
        quiet = QuietNrlmsisReference(self.provider).density(
            times, latitude_deg, longitude_deg, altitude_m
        )
        with np.errstate(invalid="ignore", divide="ignore"):
            typical = float(np.nanmedian(np.abs(np.log(out / quiet)))) if len(out) else 0.0
        if typical > np.log(30.0):
            raise ValueError("DTM2020 is off by more than a factor of 30: check the unit of dens.")
        return out


@dataclass(frozen=True, slots=True)
class LiuStormResponse:
    """Liu, Luehr, Doornbos and Ma (2010), Ann. Geophys. 28, 1633: low latitudes, 400 km.

    ``rho = 0.5 * Em + rho_ambient`` in 1e-12 kg/m3 with the merging field ``Em`` (mV/m) averaged
    with an exponential memory of 3 h and taken 1.5 h earlier at 05-09 local time and 3 h earlier
    elsewhere, on top of 15 min of travel to the thermosphere. The authors derived it from 30
    storms of CHAMP and showed it on one storm sequence. Here the quiet reference stands for the
    ambient density, and its height profile carries the storm term from 400 km to the satellite.
    """

    memory: pd.Series  # Em with 3-h memory, 1-minute steps, mV/m
    reference: QuietNrlmsisReference
    coefficient: float = 0.5e-12
    travel_h: float = 0.25
    max_latitude_deg: float = 35.0
    name: str = "liu10"
    label: str = "Liu et al. 2010"

    def density(
        self,
        times: pd.DatetimeIndex,
        latitude_deg: np.ndarray,
        longitude_deg: np.ndarray,
        altitude_m: np.ndarray,
        *,
        known_at: pd.DatetimeIndex | None = None,
    ) -> np.ndarray:
        naive = _naive(times)
        latitude = np.asarray(latitude_deg, dtype=np.float64)
        longitude = np.asarray(longitude_deg, dtype=np.float64)
        hours = (naive - naive.astype("datetime64[D]").astype("datetime64[ns]")) / _HOUR
        local_time = (hours + longitude / 15.0) % 24.0
        lag_h = np.where((local_time >= 5.0) & (local_time < 9.0), 1.5, 3.0) + self.travel_h
        when = naive - (lag_h * 3600.0).astype("timedelta64[s]")
        if known_at is not None:
            when = np.minimum(when, _naive(known_at))
        index = _naive(pd.DatetimeIndex(self.memory.index))
        at = np.searchsorted(index, when, side="right") - 1
        fresh = (at >= 0) & (when - index[np.clip(at, 0, None)] < np.timedelta64(60, "s"))
        em = np.where(fresh, self.memory.to_numpy(dtype=np.float64)[np.clip(at, 0, None)], np.nan)
        here = self.reference.density(times, latitude, longitude, altitude_m)
        at_400 = self.reference.density(times, latitude, longitude, np.full(len(times), 4.0e5))
        out = here * (1.0 + self.coefficient * em / at_400)
        return np.where(np.abs(latitude) <= self.max_latitude_deg, out, np.nan)


# ------------------------------------------------------------- along the passes


def pass_means(
    track: pd.DataFrame,
    segments: pd.DataFrame,
    wanted: pd.DataFrame,
    model: EmpiricalModel,
    *,
    node_spacing_s: float = 60.0,
) -> np.ndarray:
    """Mean of ``ln(model / reference)`` over the passes named in ``wanted``.

    ``wanted`` has ``segment_id`` and, for forecasts, ``known_at`` (one issue time per row; the
    same pass may be asked for at several). The result has the definition of ``target_mean``, so
    a model can be scored against the target directly.
    """
    if wanted.empty:
        return np.empty(0)
    if REFERENCE_COLUMN not in track.columns:
        raise ValueError("the track carries no reference density.")
    by_id = segments.set_index("segment_id")
    seconds = _naive(pd.DatetimeIndex(track.index)) - _naive(pd.DatetimeIndex(track.index[:1]))[0]
    step = float(np.median(np.diff(seconds)) / np.timedelta64(1, "s"))
    stride = max(1, int(round(node_spacing_s / step)))
    index = pd.DatetimeIndex(track.index)
    nodes: list[np.ndarray] = []
    owner: list[np.ndarray] = []
    for row, segment in enumerate(wanted["segment_id"].to_numpy()):
        first = int(index.searchsorted(by_id.at[int(segment), "start_utc"]))
        last = int(index.searchsorted(by_id.at[int(segment), "end_utc"]))
        picks = np.arange(first, last + 1, stride)
        nodes.append(picks)
        owner.append(np.full(len(picks), row))
    node = np.concatenate(nodes)
    row_of = np.concatenate(owner)
    columns = ["latitude_deg", "longitude_deg", "altitude_m", REFERENCE_COLUMN]
    values = track[columns].to_numpy(dtype=np.float64)[node]
    good = np.isfinite(values).all(axis=1)
    node, row_of, values = node[good], row_of[good], values[good]
    issue = None
    if "known_at" in wanted.columns:
        issue = pd.DatetimeIndex(wanted["known_at"])[row_of]
    density = model.density(index[node], values[:, 0], values[:, 1], values[:, 2], known_at=issue)
    with np.errstate(invalid="ignore", divide="ignore"):
        ratio = np.log(density / values[:, 3])
    ok = np.isfinite(ratio)
    count = np.bincount(row_of[ok], minlength=len(wanted))
    total = np.bincount(row_of[ok], weights=ratio[ok], minlength=len(wanted))
    asked = np.bincount(row_of, minlength=len(wanted))
    enough = (count > 0) & (count >= 0.7 * asked)
    return np.where(enough, total / np.maximum(count, 1), np.nan)


def forecast_columns(
    track: pd.DataFrame,
    segments: pd.DataFrame,
    samples: pd.DataFrame,
    models: Sequence[EmpiricalModel],
) -> pd.DataFrame:
    """``emp_known_*``, ``emp_last_*`` and ``emp_oracle_*`` per forecast sample and model.

    ``known``: the target pass with the indices known at t0. ``last``: the latest pass of the
    target's sector, evaluated with the same indices; observation minus this value is the error a
    forecaster has just seen, the basis of a recalibrated forecast. ``oracle``: the target pass
    with measured indices.
    """
    direction = dict(zip(segments["segment_id"], segments["direction"], strict=True))
    last = [
        next((i for i in reversed(inputs) if direction[i] == direction[aim]), -1)
        for inputs, aim in zip(
            samples["input_low_segments"].tolist(), samples["target_segment"].tolist(), strict=True
        )
    ]
    ask = pd.concat(
        [
            pd.DataFrame({"segment_id": samples["target_segment"], "known_at": samples["t0_utc"]}),
            pd.DataFrame({"segment_id": last, "known_at": samples["t0_utc"].to_numpy()}),
        ],
        ignore_index=True,
    )
    unique = ask[ask["segment_id"] >= 0].drop_duplicates(ignore_index=True)
    targets = pd.DataFrame({"segment_id": samples["target_segment"].unique()})
    keys = pd.MultiIndex.from_frame(ask)
    n = len(samples)
    out: dict[str, np.ndarray] = {}
    for model in models:
        known = pd.Series(
            pass_means(track, segments, unique, model), index=pd.MultiIndex.from_frame(unique)
        )
        issued = known.reindex(keys).to_numpy()
        after = pd.Series(
            pass_means(track, segments, targets, model), index=targets["segment_id"].to_numpy()
        )
        out[f"emp_known_{model.name}"] = issued[:n]
        out[f"emp_last_{model.name}"] = issued[n:]
        out[f"emp_oracle_{model.name}"] = after.reindex(samples["target_segment"]).to_numpy()
    return pd.DataFrame(out, index=samples.index)


__all__ = [
    "Dtm2020Model",
    "EmpiricalModel",
    "Jb2008Model",
    "LiuStormResponse",
    "StormNrlmsis",
    "ThreeHourly",
    "forecast_columns",
    "jb2008_available",
    "pass_means",
    "swami_available",
]
