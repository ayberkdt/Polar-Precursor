"""The gas above 120 km: mass from numbers, gravity, scale height, density at one altitude."""

from __future__ import annotations

from collections.abc import Mapping
from typing import NamedTuple

import numpy as np

from measurement_value._scimeta import infrastructure, scientific_method, source

#: Exact by definition (k) and recommended (u), CODATA 2018.
BOLTZMANN = 1.380649e-23
ATOMIC_MASS = 1.66053906660e-27
#: Gravity of Mars times its mass, and its mean radius.
GM_MARS = 4.282837e13
RADIUS_KM = 3389.5
EQUATOR_KM = 3396.19
J2_MARS = 1.96045e-3
#: Relative masses of the gases that NGIMS reports and that carry the mass density.
MASS = {"co2": 44.0095, "o": 15.9994, "n2": 28.0134, "co": 28.0101, "ar": 39.948, "he": 4.0026}


class AtAltitude(NamedTuple):
    """A profile read off at one altitude."""

    ln_density: float  # ln of kg/m3
    scale_height_km: float
    scatter: float  # standard deviation of ln density about the fitted curve
    points: int


@source(
    "REF-CODATA-2018",
    where=None,
    relation="uses_constants",
    note="atomic mass constant; relative masses are the standard atomic weights, from memory",
)
@scientific_method(
    "mars_thermosphere.air.mass_density",
    operation="atmosphere.density.from_numbers",
    summary="Mass density of a gas mixture from its number densities",
)
def mass_density(numbers_cm3: Mapping[str, np.ndarray]) -> np.ndarray:
    """kg/m3 from particles per cm3; where one gas is missing, the sum is missing too."""
    unknown = sorted(set(numbers_cm3) - set(MASS))
    if unknown or not numbers_cm3:
        raise ValueError(f"no mass is known for {unknown or 'an empty mixture'}.")
    total: np.ndarray = sum(  # type: ignore[assignment]
        np.asarray(n, dtype=np.float64) * MASS[gas] for gas, n in numbers_cm3.items()
    )
    return total * 1e6 * ATOMIC_MASS


@source(
    "REF-KONOPLIV-2016",
    where=None,
    relation="uses_constants",
    note="GM of Mars, written from memory; the tests hold g at the surface to 0.001 m/s2",
)
@source(
    "REF-ARCHINAL-2018",
    where=None,
    relation="uses_constants",
    note="mean and equatorial radius of Mars, written from memory",
)
@scientific_method(
    "mars_thermosphere.air.gravity",
    operation="planet.gravity.sphere",
    summary="Gravity of a spherical Mars at an altitude above its mean radius",
)
def gravity(altitude_km: np.ndarray | float) -> np.ndarray:
    """m/s2: g = GM / (R + z)^2."""
    r = (RADIUS_KM + np.asarray(altitude_km, dtype=np.float64)) * 1e3
    return GM_MARS / r**2


@source(
    "REF-CHAMBERLAIN-HUNTEN-1987",
    where=None,
    relation="background",
    note="hydrostatic balance of an isothermal gas; derived in science/theories, book not opened",
)
@scientific_method(
    "mars_thermosphere.air.scale_height_km",
    operation="atmosphere.scale_height.isothermal",
    summary="Height over which the density of an isothermal gas falls by a factor e",
)
def scale_height_km(
    temperature_k: np.ndarray | float, mass_u: np.ndarray | float, altitude_km: np.ndarray | float
) -> np.ndarray:
    """H = k T / (m g), in km."""
    t, m = np.asarray(temperature_k, dtype=np.float64), np.asarray(mass_u, dtype=np.float64)
    return BOLTZMANN * t / (m * ATOMIC_MASS * gravity(altitude_km)) / 1e3


@infrastructure("no point, no value")
def _nothing(points: int) -> AtAltitude:
    return AtAltitude(float("nan"), float("nan"), float("nan"), points)


@scientific_method(
    "mars_thermosphere.air.at_altitude",
    operation="atmosphere.density.at_altitude",
    summary="Density and scale height at one altitude from the part of a profile around it",
)
def at_altitude(
    altitude_km: np.ndarray,
    density: np.ndarray,
    reference_km: float,
    *,
    half_width_km: float = 25.0,
    min_points: int = 6,
) -> AtAltitude:
    """Parabola in ln density over ``reference_km`` +- ``half_width_km``, read off in its middle.

    Nothing is returned when the reference lies outside the measured altitudes: a density that was
    extrapolated below the lowest point of a pass would look like a measurement.
    """
    z = np.asarray(altitude_km, dtype=np.float64) - reference_km
    with np.errstate(divide="ignore", invalid="ignore"):
        y = np.log(np.asarray(density, dtype=np.float64))
    ok = np.isfinite(z) & np.isfinite(y) & (np.abs(z) <= half_width_km)
    z, y = z[ok], y[ok]
    if len(z) < min_points or z.min() > 0.0 or z.max() < 0.0:
        return _nothing(len(z))
    powers = np.stack([np.ones_like(z), z, z**2], axis=1)
    fitted, _, rank, _ = np.linalg.lstsq(powers, y, rcond=None)
    if rank < 3:
        return _nothing(len(z))
    scatter = float(np.sqrt(np.sum((y - powers @ fitted) ** 2) / max(len(z) - 3, 1)))
    slope = float(fitted[1])
    return AtAltitude(
        float(fitted[0]), -1.0 / slope if slope < 0.0 else float("nan"), scatter, len(z)
    )


__all__ = [
    "ATOMIC_MASS",
    "BOLTZMANN",
    "EQUATOR_KM",
    "GM_MARS",
    "J2_MARS",
    "MASS",
    "RADIUS_KM",
    "AtAltitude",
    "at_altitude",
    "gravity",
    "mass_density",
    "scale_height_km",
]
