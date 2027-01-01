"""Season and local time on Mars, and its distance from the Sun.

The recipe is the one of Allison and McEwen (2000) in the form in which NASA GISS publishes it with
its clock Mars24: a mean anomaly and the mean Sun in the frame of Mars, the equation of the
centre, and seven short perturbations by the other planets. Its authors give about 0.01 degree for
the season. ``tests/test_mars_thermosphere.py`` holds it against a second way to the same numbers:
the planetary theory of ERFA with the spin axis of Mars.

Angles are in degrees, local times in hours of 1/24 sol, longitudes positive to the east.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np
import pandas as pd

from measurement_value._scimeta import scientific_method, source

#: TAI - UTC from each date on (seconds), IERS Bulletin C; no leap second has followed 2017.
_LEAP = (
    ("1990-01-01", 25),
    ("1991-01-01", 26),
    ("1992-07-01", 27),
    ("1993-07-01", 28),
    ("1994-07-01", 29),
    ("1996-01-01", 30),
    ("1997-07-01", 31),
    ("1999-01-01", 32),
    ("2006-01-01", 33),
    ("2009-01-01", 34),
    ("2012-07-01", 35),
    ("2015-07-01", 36),
    ("2017-01-01", 37),
)
_TT_MINUS_TAI_S = 32.184
#: Length of a sol, and the first instant of Mars Year 32 (its northern spring equinox).
SOL_HOURS = 24.6597936
_SOL_DAYS = 1.0274912517
AU_KM = 149597870.7

# Amplitude (degrees), period (Julian years), phase (degrees) of the perturbations of the centre.
_PERTURBATIONS = np.array(
    [
        (0.0071, 2.2353, 49.409),
        (0.0057, 2.7543, 168.173),
        (0.0039, 1.1177, 191.837),
        (0.0037, 15.7866, 21.736),
        (0.0021, 2.1354, 15.704),
        (0.0020, 2.4694, 95.528),
        (0.0018, 32.8493, 49.095),
    ]
)


class MarsSun(NamedTuple):
    """Where the Sun stands, seen from Mars."""

    ls_deg: np.ndarray  # areocentric solar longitude: 0 at the northern spring equinox
    equation_of_time_h: np.ndarray  # true minus mean solar time
    mean_time_h: np.ndarray  # mean solar time at longitude zero
    distance_au: np.ndarray


@source(
    "REF-IERS-BULLETIN-C",
    where=None,
    relation="uses_constants",
    note="table of leap seconds, written from memory; the tests count the one of 31 December 2016",
)
@scientific_method(
    "mars_thermosphere.clock.days_since_j2000",
    operation="time.scale.terrestrial",
    summary="Terrestrial Time in days since 2000-01-01 12:00 TT",
)
def days_since_j2000(times: pd.DatetimeIndex) -> np.ndarray:
    """Terrestrial Time in days since 2000-01-01 12:00 TT, for UTC time stamps from 1990 on."""
    utc = times.tz_convert("UTC") if times.tz is not None else times.tz_localize("UTC")
    if len(utc) and utc.min() < pd.Timestamp(_LEAP[0][0], tz="UTC"):
        raise ValueError("the table of leap seconds begins in 1990.")
    starts = pd.DatetimeIndex([pd.Timestamp(day, tz="UTC") for day, _ in _LEAP])
    offset = np.array([seconds for _, seconds in _LEAP], dtype=np.float64)
    ahead = offset[np.searchsorted(starts, utc, side="right") - 1] + _TT_MINUS_TAI_S
    noon = pd.Timestamp("2000-01-01T12:00", tz="UTC")
    seconds = (utc - noon) / pd.Timedelta(1, unit="s")
    return np.asarray(seconds, dtype=np.float64) / 86400.0 + ahead / 86400.0


@source(
    "REF-ALLISON-MCEWEN-2000",
    where=None,
    relation="implements",
    note="written from memory, the article was not opened; ERFA gives the same season within 0.007 "
    "degree and the same distance within 0.0003 au from 1996 to 2029",
)
@scientific_method(
    "mars_thermosphere.clock.sun_from_mars",
    operation="planet.time.solar_longitude",
    summary="Solar longitude, equation of time, mean solar time and distance of the Sun from Mars",
    required_claims=[
        {
            "claim_id": "mars_thermosphere.clock.sun_from_mars#main",
            "proposition": "season within 0.007 degree and distance within 0.0003 au of ERFA's "
            "planetary theory with the spin axis of Mars",
            "scope": {"years": {"set": ["1996-2009", "2010-2029"]}},
            "requirement": {"kind": "code_test"},
        }
    ],
)
def sun_from_mars(times: pd.DatetimeIndex) -> MarsSun:
    """Season, clock and distance for UTC time stamps."""
    t = days_since_j2000(times)
    anomaly = np.radians(19.3871 + 0.52402073 * t)
    mean_sun = 270.3871 + 0.524038496 * t
    amplitude, period, phase = _PERTURBATIONS.T
    angle = np.radians(0.985626 * t[:, None] / period + phase)
    centre = (
        (10.691 + 3.0e-7 * t) * np.sin(anomaly)
        + 0.623 * np.sin(2 * anomaly)
        + 0.050 * np.sin(3 * anomaly)
        + 0.005 * np.sin(4 * anomaly)
        + 0.0005 * np.sin(5 * anomaly)
        + np.cos(angle) @ amplitude
    )
    ls = (mean_sun + centre) % 360.0
    season = np.radians(ls)
    equation = (
        2.861 * np.sin(2 * season)
        - 0.071 * np.sin(4 * season)
        + 0.002 * np.sin(6 * season)
        - centre
    )
    sols = (t - 4.5) / _SOL_DAYS + 44796.0 - 0.0009626
    distance = 1.52367934 * (
        1.00436
        - 0.09309 * np.cos(anomaly)
        - 0.004336 * np.cos(2 * anomaly)
        - 0.00031 * np.cos(3 * anomaly)
        - 0.00003 * np.cos(4 * anomaly)
    )
    return MarsSun(ls, equation / 15.0, (24.0 * sols) % 24.0, distance)


@source(
    "REF-ALLISON-MCEWEN-2000",
    where=None,
    relation="implements",
    note="written from memory; longitude is counted to the east here, to the west in the recipe",
)
@scientific_method(
    "mars_thermosphere.clock.true_solar_time",
    operation="planet.time.local_solar",
    summary="Local true solar time at a longitude of Mars",
)
def true_solar_time(times: pd.DatetimeIndex, longitude_east_deg: np.ndarray) -> np.ndarray:
    """Hours after local midnight by the true Sun."""
    sun = sun_from_mars(times)
    lon = np.asarray(longitude_east_deg, dtype=np.float64)
    return (sun.mean_time_h + sun.equation_of_time_h + lon / 15.0) % 24.0


@source(
    "REF-ALLISON-MCEWEN-2000",
    where=None,
    relation="implements",
    note="written from memory; without the 0.25 degree term of the recipe, which makes the angle "
    "planetographic",
)
@scientific_method(
    "mars_thermosphere.clock.solar_zenith_angle",
    operation="planet.geometry.solar_zenith",
    summary="Angle between the Sun and the vertical",
)
def solar_zenith_angle(
    ls_deg: np.ndarray, latitude_deg: np.ndarray, true_time_h: np.ndarray
) -> np.ndarray:
    """Solar zenith angle in degrees, for a planetocentric latitude."""
    season = np.radians(np.asarray(ls_deg, dtype=np.float64))
    declination = np.arcsin(0.42565 * np.sin(season))
    lat = np.radians(np.asarray(latitude_deg, dtype=np.float64))
    hour = np.radians(15.0 * (np.asarray(true_time_h, dtype=np.float64) - 12.0))
    cosine = np.sin(lat) * np.sin(declination) + np.cos(lat) * np.cos(declination) * np.cos(hour)
    return np.degrees(np.arccos(np.clip(cosine, -1.0, 1.0)))


@source(
    "REF-CLANCY-2000",
    where=None,
    relation="adapts",
    note="the count that is in general use; the article was not opened",
)
@scientific_method(
    "mars_thermosphere.clock.mars_year",
    operation="planet.time.year_count",
    summary="Number of the Mars year, counted from 11 April 1955",
)
def mars_year(times: pd.DatetimeIndex) -> np.ndarray:
    """Mars year in the usual count: year 1 begins at Ls = 0 on 11 April 1955."""
    t = days_since_j2000(times)
    ls = sun_from_mars(times).ls_deg
    # The mean Sun passes Ls = 0 once a year; the true season says on which side of it we are.
    turns = (270.3871 + 0.524038496 * t - ls) / 360.0
    return (np.round(turns) + 24).astype(np.int64)


__all__ = [
    "AU_KM",
    "SOL_HOURS",
    "MarsSun",
    "days_since_j2000",
    "mars_year",
    "solar_zenith_angle",
    "sun_from_mars",
    "true_solar_time",
]
