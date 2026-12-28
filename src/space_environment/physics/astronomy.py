"""Times and angles that thermosphere models take: Julian dates, the Sun, sidereal and latitude.

Low-precision formulas of the Astronomical Almanac (0.01 degree until 2050) and the WGS84
ellipsoid. Angles are in radians, times in UTC.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def modified_julian_date(times: pd.DatetimeIndex) -> np.ndarray:
    if times.tz is None:
        raise ValueError("times must be timezone-aware UTC.")
    epoch = np.datetime64("1858-11-17T00:00:00", "ns")
    naive = times.tz_convert("UTC").tz_localize(None).to_numpy().astype("datetime64[ns]")
    return np.asarray((naive - epoch) / np.timedelta64(1, "D"), dtype=np.float64)


def sun_position(mjd: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Right ascension and declination of the Sun (rad), Astronomical Almanac, 0.01 degree."""
    n = np.asarray(mjd, dtype=np.float64) - 51544.5
    mean_longitude = np.radians(280.460 + 0.9856474 * n)
    anomaly = np.radians(357.528 + 0.9856003 * n)
    longitude = mean_longitude + np.radians(1.915 * np.sin(anomaly) + 0.020 * np.sin(2.0 * anomaly))
    obliquity = np.radians(23.439 - 4.0e-7 * n)
    ra = np.arctan2(np.cos(obliquity) * np.sin(longitude), np.cos(longitude))
    return np.asarray(ra), np.asarray(np.arcsin(np.sin(obliquity) * np.sin(longitude)))


def greenwich_sidereal_angle(mjd: np.ndarray) -> np.ndarray:
    """Mean sidereal angle of Greenwich in radians."""
    n = np.asarray(mjd, dtype=np.float64) - 51544.5
    return np.asarray(np.radians((280.46061837 + 360.98564736629 * n) % 360.0))


def geocentric_latitude(latitude_deg: np.ndarray, altitude_km: np.ndarray) -> np.ndarray:
    """Geocentric latitude in radians of a geodetic WGS84 position."""
    a, e2 = 6378.137, 6.69437999014e-3
    phi = np.radians(np.asarray(latitude_deg, dtype=np.float64))
    h = np.asarray(altitude_km, dtype=np.float64)
    n = a / np.sqrt(1.0 - e2 * np.sin(phi) ** 2)
    return np.asarray(np.arctan2((n * (1.0 - e2) + h) * np.sin(phi), (n + h) * np.cos(phi)))


__all__ = [
    "geocentric_latitude",
    "greenwich_sidereal_angle",
    "modified_julian_date",
    "sun_position",
]
