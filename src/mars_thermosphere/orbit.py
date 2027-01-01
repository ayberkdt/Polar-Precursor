"""Where and when an orbiter passes low: an ellipse that the flattening of Mars turns slowly.

Enough for planning and for made worlds: two-body motion with the secular effect of J2 on the node
and on the argument of periapsis. Real passes take their places from the archive.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from mars_thermosphere.air import EQUATOR_KM, GM_MARS, J2_MARS, RADIUS_KM
from mars_thermosphere.clock import true_solar_time
from measurement_value._scimeta import infrastructure, scientific_method, source

#: Turn of Mars against the stars, degrees per day (IAU).
SPIN_DEG_DAY = 350.89198226


@infrastructure("the elements of an orbit at its first periapsis")
@dataclass(frozen=True, slots=True)
class Orbit:
    """Defaults: MAVEN's science orbit, 150 by 6200 km, inclined by 75 degrees."""

    periapsis_km: float = 150.0
    apoapsis_km: float = 6200.0
    inclination_deg: float = 75.0
    node_deg: float = 0.0
    argument_deg: float = 0.0

    @property
    def semi_major_km(self) -> float:
        return RADIUS_KM + 0.5 * (self.periapsis_km + self.apoapsis_km)

    @property
    def eccentricity(self) -> float:
        return 0.5 * (self.apoapsis_km - self.periapsis_km) / self.semi_major_km


@source(
    "REF-VALLADO-2022",
    where=None,
    relation="background",
    note="Kepler's third law; science/theories/turning_orbit.theory.toml ties it to this function",
)
@scientific_method(
    "mars_thermosphere.orbit.period_s",
    operation="orbit.period.kepler",
    summary="Period of an ellipse around Mars",
)
def period_s(semi_major_km: float) -> float:
    """T = 2 pi sqrt(a^3 / GM)."""
    return float(2.0 * np.pi * np.sqrt((semi_major_km * 1e3) ** 3 / GM_MARS))


@source(
    "REF-VALLADO-2022",
    where=None,
    relation="implements",
    note="textbook result, written from memory; the critical inclination and the polar orbit are "
    "checked in the tests",
)
@scientific_method(
    "mars_thermosphere.orbit.secular_rates",
    operation="orbit.perturbation.j2_secular",
    summary="Mean drift of node and argument of periapsis under J2, degrees per day",
)
def secular_rates(
    semi_major_km: float, eccentricity: float, inclination_deg: float
) -> tuple[float, float]:
    """(node, argument): -3/2 n J2 (R/p)^2 cos i and 3/2 n J2 (R/p)^2 (2 - 5/2 sin^2 i)."""
    i = np.radians(inclination_deg)
    p = semi_major_km * (1.0 - eccentricity**2)
    factor = 1.5 * 2.0 * np.pi / period_s(semi_major_km) * J2_MARS * (EQUATOR_KM / p) ** 2
    per_day = np.degrees(factor) * 86400.0
    return float(-per_day * np.cos(i)), float(per_day * (2.0 - 2.5 * np.sin(i) ** 2))


@scientific_method(
    "mars_thermosphere.orbit.low_points",
    operation="orbit.geometry.periapsis",
    summary="Time, latitude, longitude and local time of successive periapses",
)
def low_points(orbit: Orbit, start: pd.Timestamp, count: int) -> pd.DataFrame:
    """One row per periapsis, the first at ``start``."""
    a, e = orbit.semi_major_km, orbit.eccentricity
    days = np.arange(count) * period_s(a) / 86400.0
    node_rate, argument_rate = secular_rates(a, e, orbit.inclination_deg)
    w = np.radians(orbit.argument_deg + argument_rate * days)
    i = np.radians(orbit.inclination_deg)
    latitude = np.degrees(np.arcsin(np.sin(i) * np.sin(w)))
    ascension = (
        orbit.node_deg + node_rate * days + np.degrees(np.arctan2(np.cos(i) * np.sin(w), np.cos(w)))
    )
    times = pd.DatetimeIndex(start + pd.to_timedelta(days, unit="D"))
    longitude = (ascension - SPIN_DEG_DAY * days) % 360.0
    return pd.DataFrame(
        {
            "latitude_deg": latitude,
            "longitude_deg": longitude,
            "local_time_h": true_solar_time(times, longitude),
            "altitude_km": orbit.periapsis_km,
        },
        index=times.rename("time_utc"),
    )


__all__ = ["SPIN_DEG_DAY", "Orbit", "low_points", "period_s", "secular_rates"]
