"""Low passes of an orbiter, cut from a record of its flight, one row each.

The record has one line every few seconds with the altitude, the place below the spacecraft and the
number densities of the main gases (MAVEN: the four-second key parameters). A pass is a run of
lines below ``LOW_KM``; its density is read off at one altitude, the same for all passes, on the
way *in*: on the way out a mass spectrometer also counts gas that the walls give back.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

from mars_thermosphere.air import at_altitude, mass_density
from mars_thermosphere.clock import mars_year, solar_zenith_angle, sun_from_mars, true_solar_time
from measurement_value._scimeta import infrastructure, scientific_method, source

GASES = ("co2", "o", "n2", "co", "ar")
LOW_KM = 400.0
PLACE = ("altitude_km", "latitude_deg", "longitude_deg")


@infrastructure("finds runs below an altitude")
def low_runs(
    times: pd.DatetimeIndex, altitude_km: np.ndarray, *, low_km: float, max_gap_s: float
) -> list[tuple[int, int, int]]:
    """(first, lowest, last) line of every pass whose lowest point lies inside the run.

    A hole in the record longer than ``max_gap_s`` ends a run, so a pass with a hole around its
    lowest point is left out instead of being measured on one side of an unknown minimum.
    """
    z = np.asarray(altitude_km, dtype=np.float64)
    low = np.isfinite(z) & (z < low_km)
    seconds = np.asarray((times - times[0]) / pd.Timedelta(1, unit="s"), dtype=np.float64)
    breaks = np.diff(seconds) > max_gap_s
    begins = low & np.concatenate([[True], ~low[:-1] | breaks])
    ends = low & np.concatenate([~low[1:] | breaks, [True]])
    runs = []
    for first, last in zip(np.flatnonzero(begins), np.flatnonzero(ends), strict=True):
        lowest = int(first) + int(np.argmin(z[first : last + 1]))
        if first < lowest < last:
            runs.append((int(first), lowest, int(last)))
    return runs


@source(
    "REF-BENNA-LYNESS-2014",
    where=None,
    relation="background",
    note="the archive of the densities; that outbound values of reactive gases are contaminated is "
    "common knowledge among its users, the document that says so was not opened",
)
@scientific_method(
    "mars_thermosphere.passes.pass_table",
    operation="atmosphere.density.per_pass",
    summary="One density per low pass, at a common altitude on the inbound leg, with its place",
)
def pass_table(
    records: pd.DataFrame,
    *,
    reference_km: float,
    low_km: float = LOW_KM,
    max_gap_s: float = 120.0,
    extra: Sequence[str] = (),
) -> pd.DataFrame:
    """One row per pass, indexed by the time of its lowest point.

    ``ln_density`` (kg/m3) and ``scale_height_km`` at ``reference_km``; latitude, longitude, local
    time and zenith angle where the inbound leg crosses it; ``end_utc``, when the pass is over and
    may be used for a forecast. ``extra`` names columns whose median since the last pass is kept:
    measurements of the Sun, which are made far from the planet.
    """
    missing = [c for c in (*PLACE, *GASES, *extra) if c not in records.columns]
    if missing:
        raise ValueError(f"the record lacks {missing}.")
    if not isinstance(records.index, pd.DatetimeIndex) or records.index.tz is None:
        raise ValueError("the record needs UTC time stamps.")
    if not records.index.is_monotonic_increasing or records.index.has_duplicates:
        raise ValueError("time stamps must increase.")
    z = records["altitude_km"].to_numpy(dtype=np.float64)
    density = mass_density({gas: records[gas].to_numpy(dtype=np.float64) for gas in GASES})
    rows, before = [], 0
    for first, lowest, last in low_runs(records.index, z, low_km=low_km, max_gap_s=max_gap_s):
        inbound = slice(first, lowest + 1)
        found = at_altitude(z[inbound], density[inbound], reference_km)
        here = first + int(np.nanargmin(np.abs(z[inbound] - reference_km)))
        since = records.iloc[before : last + 1]
        rows.append(
            {
                "time_utc": records.index[lowest],
                "end_utc": records.index[last],
                "crossing_utc": records.index[here],
                "periapsis_km": z[lowest],
                "latitude_deg": float(records["latitude_deg"].iloc[here]),
                "longitude_deg": float(records["longitude_deg"].iloc[here]) % 360.0,
                "ln_density": found.ln_density,
                "scale_height_km": found.scale_height_km,
                "scatter": found.scatter,
                "points": found.points,
                **{name: float(since[name].median()) for name in extra},
            }
        )
        before = last + 1
    if not rows:
        raise ValueError("the record holds no complete low pass.")
    return placed(pd.DataFrame(rows).set_index("time_utc"))


@infrastructure("adds season, clock and zenith angle to a table of passes")
def placed(passes: pd.DataFrame) -> pd.DataFrame:
    """The same passes with season, local time, zenith angle, distance of the Sun and Mars year."""
    when = pd.DatetimeIndex(passes["crossing_utc"] if "crossing_utc" in passes else passes.index)
    sun = sun_from_mars(when)
    hour = true_solar_time(when, passes["longitude_deg"].to_numpy())
    return passes.assign(
        ls_deg=sun.ls_deg,
        local_time_h=hour,
        sza_deg=solar_zenith_angle(sun.ls_deg, passes["latitude_deg"].to_numpy(), hour),
        sun_distance_au=sun.distance_au,
        mars_year=mars_year(when),
    )


__all__ = ["GASES", "LOW_KM", "PLACE", "low_runs", "pass_table", "placed"]
