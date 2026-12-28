"""Jacchia-Bowman 2008 thermosphere model, vectorised in numpy.

Bowman, Tobiska, Marcos, Huang, Lin and Burke (2008), "A New Empirical Thermospheric Density
Model JB2008 Using New Solar and Geomagnetic Indices", AIAA 2008-6438.

This is a port of ``pyatmos/jb2008/JB2008_subfunc.py`` (pyatmos 1.2.7), which is itself a
translation of B. R. Bowman's Fortran source. pyatmos works on one point per call and needs numba,
astropy and wget; a storm track has tens of thousands of points, so the integration loops run here
over arrays. The step counts and the order of operations follow the original, and
``tests/test_jb2008.py`` holds stored values of the original to 1e-10.

pyatmos is distributed under the MIT licence, whose notice applies to this file:

    Copyright (c) 2019-2023 Chunxiao Li

    Permission is hereby granted, free of charge, to any person obtaining a copy of this software
    and associated documentation files (the "Software"), to deal in the Software without
    restriction, including without limitation the rights to use, copy, modify, merge, publish,
    distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the
    Software is furnished to do so, subject to the following conditions: The above copyright notice
    and this permission notice shall be included in all copies or substantial portions of the
    Software. THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED,
    INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR
    PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR
    ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE,
    ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
    SOFTWARE.

One question is open. The terms on the SET page of the original Fortran code allow free
distribution with acknowledgement and forbid modifying or adapting that software (plans/02). This
file was written from pyatmos and never from that source, but pyatmos descends from it. Ask Space
Environment Technologies before a public release that contains this file. Nothing else needs it:
delete it with its tests, fixture and claim, and only the comparison with JB2008 is gone.

Differences from pyatmos:

- heights below 120 km are refused (the original covers 90 km upwards; no satellite needs it);
- the geodetic latitude of the caller is turned into the geocentric latitude that the model asks
  for (pyatmos passes the geodetic one on);
- the caller gives the Sun's position and the sidereal angle, here from the low-precision formulas
  of ``physics.astronomy`` (0.01 degree) instead of astropy.
"""

from __future__ import annotations

import numpy as np

_LN10 = float(np.log(10.0))
_AVOGADRO = 6.02257e26
_GAS_CONSTANT = 8314.32
_PI = float(np.pi)
_HALF_PI = 1.5707963  # as in the original source
_MASS = np.array([28.0134, 31.9988, 15.9994, 39.9480, 4.0026, 1.00797])  # N2, O2, O, Ar, He, H
_THERMAL_DIFFUSION = np.array([0.0, 0.0, 0.0, 0.0, -0.38])
_FRACTION = (0.7811, 0.20955, 9.34e-3, 1.289e-5)  # sea level: N2, O2, Ar, He
_QUADRATURE = np.array([7.0, 32.0, 12.0, 32.0, 7.0]) * 2.0 / 45.0
_HIGH_ALTITUDE = (0.22, -0.2e-2, 0.115e-2, -0.211e-5)
_MEAN_MASS = (28.15204, -8.5586e-2, 1.2840e-4, -1.0056e-5, -1.0210e-5, 1.5044e-6, 9.9826e-8)

# Local-time and latitude correction of the exospheric temperature (dTc).
_B = np.array(
    [
        -4.57512297, -5.12114909, -69.3003609, 203.716701, 703.316291, -1943.49234, 1106.51308,
        -174.378996, 1885.94601, -7093.71517, 9224.54523, -3845.08073, -6.45841789, 40.9703319,
        -482.006560, 1818.70931, -2373.89204, 996.703815, 36.1416936,
    ]
)  # fmt: skip
_C = np.array(
    [
        -15.5986211, -5.12114909, -69.3003609, 203.716701, 703.316291, -1943.49234, 1106.51308,
        -220.835117, 1432.56989, -3184.81844, 3289.81513, -1353.32119, 19.9956489, -12.7093998,
        21.2825156, -2.75555432, 11.0234982, 148.881951, -751.640284, 637.876542, 12.7093998,
        -21.2825156, 2.75555432,
    ]
)  # fmt: skip

MIN_HEIGHT_KM = 120.0


def jb2008_density(
    *,
    mjd: np.ndarray,
    day_of_year: np.ndarray,
    sun_right_ascension: np.ndarray,
    sun_declination: np.ndarray,
    right_ascension: np.ndarray,
    geocentric_latitude: np.ndarray,
    height_km: np.ndarray,
    f10: np.ndarray,
    f10b: np.ndarray,
    s10: np.ndarray,
    s10b: np.ndarray,
    m10: np.ndarray,
    m10b: np.ndarray,
    y10: np.ndarray,
    y10b: np.ndarray,
    dtc: np.ndarray,
) -> np.ndarray:
    """Total mass density in kg/m3; angles in radians, solar indices with their lags applied.

    ``f10`` and ``s10`` are the values of one day earlier, ``m10`` of two and ``y10`` of five days
    earlier; the ``b`` values are the centred 81-day means at the same lags; ``dtc`` is the
    temperature change of the DTCFILE in kelvin. NaN in any input gives NaN.
    """
    inputs = np.broadcast_arrays(
        mjd, day_of_year, sun_right_ascension, sun_declination, right_ascension,
        geocentric_latitude, height_km, f10, f10b, s10, s10b, m10, m10b, y10, y10b, dtc,
    )  # fmt: skip
    table = np.array([np.asarray(x, dtype=np.float64).ravel() for x in inputs])
    present = np.isfinite(table).all(axis=0)
    out = np.full(table.shape[1], np.nan)
    if present.any():
        if (table[6][present] < MIN_HEIGHT_KM).any():
            raise ValueError(f"JB2008 is implemented here from {MIN_HEIGHT_KM:g} km upwards.")
        out[present] = _density(*table[:, present])
    return out.reshape(inputs[0].shape)


def _density(
    mjd: np.ndarray,
    day: np.ndarray,
    sun_ra: np.ndarray,
    sun_dec: np.ndarray,
    ra: np.ndarray,
    lat: np.ndarray,
    height: np.ndarray,
    f10: np.ndarray,
    f10b: np.ndarray,
    s10: np.ndarray,
    s10b: np.ndarray,
    m10: np.ndarray,
    m10b: np.ndarray,
    y10: np.ndarray,
    y10b: np.ndarray,
    dtc: np.ndarray,
) -> np.ndarray:
    fn = np.minimum((f10b / 240.0) ** 0.25, 1.0)
    fsb = f10b * fn + s10b * (1.0 - fn)
    t_c = (
        392.4
        + 3.227 * fsb
        + 0.298 * (f10 - f10b)
        + 2.259 * (s10 - s10b)
        + 0.312 * (m10 - m10b)
        + 0.178 * (y10 - y10b)
    )
    eta = np.abs(lat - sun_dec) / 2.0
    theta = np.abs(lat + sun_dec) / 2.0
    hour_angle = ra - sun_ra
    tau = hour_angle - 0.64577182 + 0.10471976 * np.sin(hour_angle + 0.75049158)
    local_time = (np.degrees(hour_angle + _PI) * 24.0 / 360.0) % 24.0
    c = np.cos(eta) ** 2.5
    s = np.sin(theta) ** 2.5
    t_l = t_c * (1.0 + 0.31 * (s + (c - s) * np.abs(np.cos(0.5 * tau)) ** 3))
    t_inf = t_l + dtc + _local_correction(f10, local_time, lat, height)

    t_x = 444.3807 + 0.02385 * t_inf - 392.8292 * np.exp(-0.0021357 * t_inf)
    g_x = 0.054285714 * (t_x - 183.0)
    a = (t_inf - t_x) / _HALF_PI
    profile = (t_x, g_x, a, g_x / a)

    # Barometric equation from 90 to 105 km.
    z = np.full_like(height, 90.0)
    ambar1, t1 = _mean_mass(z), _temperature(z, profile)
    integrand = ambar1 * _gravity(z) / t1
    log_ratio = np.log(105.0 / 90.0)
    n = np.full(z.shape, int(log_ratio / 0.01) + 1)
    z, sum2, integrand = _integrate(
        z, np.full_like(z, log_ratio), n, integrand, profile, with_mass=True
    )
    ambar2, t2 = _mean_mass(z), _temperature(z, profile)
    fact1 = 1.0e3 / _GAS_CONSTANT
    rho = 3.46e-6 * ambar2 * t1 * np.exp(-fact1 * sum2) / ambar1 / t2
    anm = _AVOGADRO * rho
    an = anm / ambar2
    fact2 = anm / 28.96
    log_n = np.array(
        [
            np.log(_FRACTION[0] * fact2),
            np.log(fact2 * (1.0 + _FRACTION[1]) - an),
            np.log(2.0 * (an - fact2)),
            np.log(_FRACTION[2] * fact2),
            np.log(_FRACTION[3] * fact2),
        ]
    )

    # Diffusion equation from 105 km to the height, by way of 500 km for hydrogen.
    integrand = _gravity(z) / t2
    first = np.log(np.minimum(height, 500.0) / z)
    z, sum2, integrand = _integrate(
        z, first, (first / 0.025).astype(np.int64) + 1, integrand, profile
    )
    t3 = _temperature(z, profile)
    second = np.log(np.maximum(height, 500.0) / z)
    step = np.where(height > 500.0, 0.075, 0.025)
    z, sum3, _ = _integrate(z, second, (second / step).astype(np.int64) + 1, integrand, profile)
    t4 = _temperature(z, profile)
    above = height > 500.0
    ratio = np.log(np.where(above, t4, t3) / t2)
    weight = fact1 * np.where(above, sum2 + sum3, sum2)
    log_n -= (1.0 + _THERMAL_DIFFUSION[:, None]) * ratio + weight * _MASS[:5, None]
    log10_t = np.log10(t_inf)
    hydrogen500 = (5.5 * log10_t - 39.4) * log10_t + 73.13
    sign = np.where(above, -1.0, 1.0)
    hydrogen = _LN10 * (hydrogen500 + 6.0) + sign * (np.log(t4 / t3) + fact1 * sum3 * _MASS[5])

    # Seasonal-latitudinal and semiannual variations.
    phase = ((mjd - 36204.0) / 365.2422) % 1.0
    seasonal = (
        0.02
        * (height - 90.0)
        * np.exp(-0.045 * (height - 90.0))
        * np.sign(lat)
        * np.sin(2.0 * _PI * phase + 1.72)
        * np.sin(lat) ** 2
    )
    delta = _LN10 * (seasonal + _semiannual(day, height, f10b, s10b, m10b))
    number = np.exp(np.vstack([log_n, hydrogen]) + delta)
    density = (number * _MASS[:, None]).sum(axis=0) / _AVOGADRO
    return np.asarray(density * _exospheric_factor(height, f10b))


def _integrate(
    z: np.ndarray,
    log_ratio: np.ndarray,
    n: np.ndarray,
    integrand: np.ndarray,
    profile: tuple[np.ndarray, ...],
    *,
    with_mass: bool = False,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Five-point Newton-Cotes over ``n`` logarithmic steps; points that are done stand still."""
    growth = np.exp(log_ratio / n)
    total = np.zeros_like(z)
    end = z
    for i in range(int(n.max())):
        z = end
        end = np.where(i < n, growth * z, z)
        dz = 0.25 * (end - z)
        part = _QUADRATURE[0] * integrand
        for weight in _QUADRATURE[1:]:
            z = z + dz
            integrand = _gravity(z) / _temperature(z, profile)
            if with_mass:
                integrand = _mean_mass(z) * integrand
            part = part + weight * integrand
        total = total + dz * part
    return z, total, integrand


def _mean_mass(z: np.ndarray) -> np.ndarray:
    dz = z - 100.0
    out = np.full_like(z, _MEAN_MASS[6])
    for coefficient in _MEAN_MASS[5::-1]:
        out = dz * out + coefficient
    return out


def _gravity(z: np.ndarray) -> np.ndarray:
    return np.asarray(9.80665 / (1.0 + z / 6356.766) ** 2)


def _temperature(z: np.ndarray, profile: tuple[np.ndarray, ...]) -> np.ndarray:
    t_x, g_x, a, b = profile
    dz = z - 125.0
    up = np.maximum(dz, 0.0)
    above = t_x + a * np.arctan(b * up * (1.0 + 4.5e-6 * up**2.5))
    below = ((-9.8204695e-6 * dz - 7.3039742e-4) * dz**2 + 1.0) * dz * g_x + t_x
    return np.asarray(np.where(dz > 0.0, above, below))


def _local_correction(
    f10: np.ndarray, local_time: np.ndarray, lat: np.ndarray, height: np.ndarray
) -> np.ndarray:
    """dTc by local solar time, latitude and height (subroutine DTSUB)."""
    x = local_time / 24.0
    y = np.cos(lat)
    f = (f10 - 100.0) / 100.0
    powers = np.array([x**k for k in range(6)])

    def poly(coefficients: np.ndarray) -> np.ndarray:
        return np.asarray(np.tensordot(coefficients, powers[: len(coefficients)], axes=1))

    def high(h: np.ndarray | float) -> np.ndarray:
        """300-600 km: linear in the height ``h`` (hundreds of km)."""
        return np.asarray(
            _B[0] + f * poly(_B[1:7]) + y * (x * poly(_B[7:12]) + h * poly(_B[12:18]) + _B[18])
        )

    slope = np.asarray(y * poly(_B[12:18]))
    low_slope = _C[0] + f * poly(_C[1:7]) + y * (x * poly(_C[7:12]) + _C[12] + f * poly(_C[13:16]))
    at_200 = _C[16] + y * (x * poly(_C[17:20]) + f * poly(_C[20:23]))
    out = np.zeros_like(x)

    zp = (height - 120.0) / 80.0
    cc = 3.0 * at_200 - low_slope
    out = np.where(height <= 200.0, cc * zp**2 + (at_200 - cc) * zp**3, out)
    middle = (height > 200.0) & (height <= 240.0)
    out = np.where(middle, low_slope * (height - 200.0) / 50.0 + at_200, out)
    aa = low_slope * 0.8 + at_200
    cc = 3.0 * high(3.0) - slope - 3.0 * aa - 2.0 * low_slope
    dd = high(3.0) - aa - low_slope - cc
    zp = (height - 240.0) / 60.0
    between = (height > 240.0) & (height <= 300.0)
    out = np.where(between, aa + low_slope * zp + cc * zp**2 + dd * zp**3, out)
    out = np.where((height > 300.0) & (height <= 600.0), high(height / 100.0), out)
    zp = (height - 600.0) / 100.0
    aa = high(6.0)
    top = aa + slope * zp - (3.0 * aa + 4.0 * slope) / 4.0 * zp**2 + (aa + slope) / 4.0 * zp**3
    return np.asarray(np.where((height > 600.0) & (height <= 800.0), top, out))


def _semiannual(
    day: np.ndarray, height: np.ndarray, f10b: np.ndarray, s10b: np.ndarray, m10b: np.ndarray
) -> np.ndarray:
    """Semiannual variation of log10 density (subroutine SEMIAN08); zero from 2000 km upwards."""
    fsmb = f10b - 0.70 * s10b - 0.04 * m10b
    z = height / 1000.0
    amplitude = (
        0.2689
        - 0.01176 * fsmb
        + 0.02782 * fsmb * z
        - 0.02782 * fsmb * z**2
        + 0.3470e-3 * fsmb**2 * z
    )
    fsmb = f10b - 0.75 * s10b - 0.37 * m10b
    angle = 2.0 * _PI * (day - 1.0) / 365.0
    s1, c1, s2, c2 = np.sin(angle), np.cos(angle), np.sin(2.0 * angle), np.cos(2.0 * angle)
    shape = (
        -0.3633
        + 0.08506 * s1
        + 0.2401 * c1
        - 0.1897 * s2
        - 0.2554 * c2
        + fsmb * (-0.01790 + 0.5650e-3 * s1 - 0.6407e-3 * c1 - 0.3418e-2 * s2 - 0.1252e-2 * c2)
    )
    return np.asarray(np.where(height < 2000.0, np.maximum(amplitude, 1e-6) * shape, 0.0))


def _exospheric_factor(height: np.ndarray, f10b: np.ndarray) -> np.ndarray:
    c0, c1, c2, c3 = _HIGH_ALTITUDE
    zeta = (height - 1000.0) * 0.002
    f15 = c0 + c1 * f10b + (c2 + c3 * f10b) * 1500.0
    slope = (c2 + c3 * f10b) * 500.0
    middle = 1.0 + (3.0 * f15 - slope - 3.0) * zeta**2 + (slope - 2.0 * f15 + 2.0) * zeta**3
    top = c0 + c1 * f10b + c2 * height + c3 * f10b * height
    return np.asarray(np.where(height < 1000.0, 1.0, np.where(height < 1500.0, middle, top)))


# ------------------------------------------------------------- astronomical arguments


__all__ = ["MIN_HEIGHT_KM", "jb2008_density"]
