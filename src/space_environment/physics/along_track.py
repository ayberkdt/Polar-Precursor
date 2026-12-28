"""Along-track position error caused by a density error, to first order.

Emmert, Byers, Warren and Segerman (2014), AMOS, Eqs. 3-5: the mean motion of a near-circular
orbit changes as ``dn/dt = (3/2) n^(1/3) mu^(-2/3) rho B v^3`` with ``B = C_D A / m``. With
``n = v / a`` this is ``dn/dt = (3/2) rho B v^2 / a``; the along-track shift is ``a`` times the
double time integral of the error of ``dn/dt``:

    delta_s(T) = (3/2) B v^2 * integral_0^T (T - t) * (rho_true - rho_forecast) dt

A constant relative error ``eps`` gives ``(3/2) a_s eps T^2`` with ``a_s = rho B v^2 / 2``. A run of
the Sidera propagator agreed with that within 3 percent after 3 to 4 hours
(plans/kanit/sidera_tek_kosu_cikti_2026-10-06.txt).
"""

from __future__ import annotations

import numpy as np

MU_M3_S2 = 3.986004418e14
EARTH_RADIUS_M = 6378137.0

#: ``C_D A / m`` in m2/kg (plans/08): CHAMP; an assumed 3U cubesat; the largest face of a Starlink.
BALLISTIC_COEFFICIENTS: dict[str, float] = {
    "CHAMP": 0.00477,
    "3U cubesat": 0.0165,
    "large flat satellite": 0.131,
}


def circular_speed(altitude_m: float) -> float:
    return float(np.sqrt(MU_M3_S2 / (EARTH_RADIUS_M + altitude_m)))


def along_track_error(
    density_error: np.ndarray,
    start_s: np.ndarray,
    duration_s: np.ndarray,
    horizon_s: float,
    *,
    ballistic_coefficient: float,
    speed_m_s: float,
) -> float:
    """Shift in metres at ``horizon_s`` from density errors that hold over given intervals.

    ``density_error`` is truth minus forecast in kg/m3 on ``[start, start + duration]``; time
    outside the intervals contributes nothing. Positive: the satellite runs ahead of the forecast.
    """
    begin = np.minimum(np.asarray(start_s, dtype=np.float64), horizon_s)
    end = np.minimum(begin + np.asarray(duration_s, dtype=np.float64), horizon_s)
    weight = 0.5 * ((horizon_s - begin) ** 2 - (horizon_s - end) ** 2)
    total = float(np.sum(np.asarray(density_error, dtype=np.float64) * weight))
    return 1.5 * ballistic_coefficient * speed_m_s**2 * total


__all__ = ["BALLISTIC_COEFFICIENTS", "along_track_error", "circular_speed"]
