"""Where and when something was measured, in the frame that turns with the Sun."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from measurement_value._scimeta import infrastructure, scientific_method


@scientific_method(
    "measurement_reach.places.solar_direction",
    operation="geometry.direction.solar",
    summary="Unit vector of latitude and local solar time; the x axis points to the midnight side",
)
def solar_direction(latitude_deg: np.ndarray, local_time_h: np.ndarray) -> np.ndarray:
    """``(cos(lat) cos(a), cos(lat) sin(a), sin(lat))`` with ``a = 15 deg * local time``.

    Two places with the same local time and latitude are the same place here, whatever the Earth
    did in between. At the poles all local times meet.
    """
    lat = np.radians(np.asarray(latitude_deg, dtype=np.float64))
    hour = np.radians(15.0 * np.asarray(local_time_h, dtype=np.float64))
    return np.stack([np.cos(lat) * np.cos(hour), np.cos(lat) * np.sin(hour), np.sin(lat)], axis=-1)


@scientific_method(
    "measurement_reach.places.angle_between",
    operation="geometry.angle.great_circle",
    summary="Great-circle angle between all pairs of unit vectors, from the chord",
)
def angle_between(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """``2 asin(|a - b| / 2)`` in degrees; exact for close pairs, where ``acos(a.b)`` is not."""
    chord = np.linalg.norm(a[:, None, :] - b[None, :, :], axis=-1)
    return np.degrees(2.0 * np.arcsin(np.clip(chord / 2.0, 0.0, 1.0)))


@infrastructure("arrays that belong together")
@dataclass(frozen=True, slots=True)
class Places:
    """Measurements or targets of one event, in the order of time."""

    hours: np.ndarray  # since the start of the event
    direction: np.ndarray  # (n, 3), from ``solar_direction``
    satellite: np.ndarray  # a number per satellite; -1 for a target that is nobody's own

    def __post_init__(self) -> None:
        n = len(self.hours)
        if self.direction.shape != (n, 3) or len(self.satellite) != n:
            raise ValueError("hours, directions and satellites must have the same length.")
        if np.any(np.diff(self.hours) < 0.0):
            raise ValueError("places must be in the order of time.")

    def __len__(self) -> int:
        return len(self.hours)

    def pick(self, where: np.ndarray) -> Places:
        return Places(self.hours[where], self.direction[where], self.satellite[where])


@infrastructure("measurements with their places")
@dataclass(frozen=True, slots=True)
class Event:
    """One storm or one quiet spell: ``value`` is what the model did not expect (see ``arcs``)."""

    places: Places
    value: np.ndarray

    def __post_init__(self) -> None:
        if len(self.value) != len(self.places) or not np.isfinite(self.value).all():
            raise ValueError("every place needs one finite value.")


#: Latitudes at which an arc ends. Six arcs from pole to pole, a twelfth of an orbit each.
BANDS_DEG = np.arange(-90.0, 91.0, 30.0)


@infrastructure("means over arcs of a track")
def arcs(
    track: pd.DataFrame, *, max_gap: pd.Timedelta | None = None, min_points: int = 3
) -> pd.DataFrame:
    """Means of ``value`` over thirty degrees of latitude, northward and southward apart.

    ``track`` belongs to one satellite, has a time index and the columns ``latitude_deg``,
    ``local_time_h`` and ``value``. An arc ends where its latitude band, the direction of flight or
    the record ends. Returned are the mean time, the direction (columns x, y, z) and the mean.
    """
    max_gap = max_gap or pd.Timedelta(3, unit="m")
    data = track[np.isfinite(track["value"].to_numpy(dtype=np.float64))]
    times = pd.DatetimeIndex(data.index)
    if not times.is_monotonic_increasing:
        raise ValueError("a track must be in the order of time.")
    lat = data["latitude_deg"].to_numpy(dtype=np.float64)
    band = np.clip(np.searchsorted(BANDS_DEG, lat, side="right") - 1, 0, len(BANDS_DEG) - 2)
    north = np.gradient(lat) > 0.0 if len(lat) > 1 else np.ones(len(lat), dtype=bool)
    new = np.ones(len(lat), dtype=bool)
    gaps = np.asarray(times[1:] - times[:-1]) > max_gap.to_timedelta64()
    new[1:] = (np.diff(band) != 0) | (north[1:] != north[:-1]) | gaps
    arc = np.cumsum(new)
    where = solar_direction(lat, data["local_time_h"].to_numpy(dtype=np.float64))
    seconds = np.asarray((times - times[0]) / pd.Timedelta(1, unit="s"), dtype=np.float64)
    table = pd.DataFrame(
        {
            "seconds": seconds,
            "x": where[:, 0],
            "y": where[:, 1],
            "z": where[:, 2],
            "value": data["value"].to_numpy(dtype=np.float64),
        }
    ).groupby(arc)
    mean = table.mean()
    mean = mean[table.size() >= min_points]
    length = np.sqrt((mean[["x", "y", "z"]] ** 2).sum(axis=1))
    for axis in "xyz":
        mean[axis] = mean[axis] / length
    mean.insert(0, "time_utc", times[0] + pd.to_timedelta(mean.pop("seconds"), unit="s"))
    return mean.reset_index(drop=True)


@infrastructure("puts the arcs of several satellites into one event")
def event(tables: Sequence[pd.DataFrame], start: pd.Timestamp) -> Event:
    """Arcs of each satellite (from ``arcs``) in the order of time; numbers follow the list."""
    table = pd.concat([t.assign(satellite=k) for k, t in enumerate(tables)], ignore_index=True)
    table = table.sort_values("time_utc", kind="stable")
    hours = np.asarray((table["time_utc"] - start) / pd.Timedelta(1, unit="h"), dtype=np.float64)
    places = Places(hours, table[["x", "y", "z"]].to_numpy(), table["satellite"].to_numpy())
    return Event(places, table["value"].to_numpy(dtype=np.float64))


__all__ = [
    "BANDS_DEG",
    "Event",
    "Places",
    "angle_between",
    "arcs",
    "event",
    "solar_direction",
]
