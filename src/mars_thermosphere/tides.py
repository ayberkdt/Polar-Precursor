"""Waves that stand still over the ground, and what they say about the next longitude.

An orbiter with a fixed local time passes over another longitude on every turn. Tides that follow
the topography look to it like a pattern fixed to the ground: one, two or three crests around the
planet. The last few dozen passes sample that pattern, and the next pass meets it at a longitude
that is known beforehand.
"""

from __future__ import annotations

import numpy as np

from measurement_value._scimeta import infrastructure, scientific_method, source


@infrastructure("cosines and sines of multiples of the longitude")
def wave_terms(longitude_deg: np.ndarray, order: int) -> np.ndarray:
    """Columns cos(m x), sin(m x) for m = 1 ... order."""
    x = np.radians(np.asarray(longitude_deg, dtype=np.float64))[..., None]
    m = np.arange(1, order + 1)
    return np.concatenate([np.cos(m * x), np.sin(m * x)], axis=-1)


@source(
    "REF-TOLSON-PRINCE-2011",
    where=None,
    relation="adapts",
    note="a wave model of the last passes helps to forecast the next one; only extracts were read, "
    "the equations here are our own",
)
@scientific_method(
    "mars_thermosphere.tides.wave_forecast",
    operation="atmosphere.waves.planet_fixed",
    summary="Anomaly at a longitude from a ridge fit of planet-fixed waves to the last passes",
)
def wave_forecast(
    longitude_deg: np.ndarray,
    anomaly: np.ndarray,
    target_longitude_deg: np.ndarray,
    *,
    order: int = 3,
    penalty: float = 2.0,
    min_passes: int = 8,
) -> np.ndarray:
    """Wave part of the anomaly at the target longitudes; the mean of the passes is left out.

    ``penalty`` is the variance of the scatter over the variance of one amplitude: with few passes
    the waves are drawn towards zero instead of following the scatter. Zero when there are fewer
    than ``min_passes``: then nothing is known about waves.
    """
    y = np.asarray(anomaly, dtype=np.float64)
    ok = np.isfinite(y) & np.isfinite(longitude_deg)
    target = np.asarray(target_longitude_deg, dtype=np.float64)
    if ok.sum() < min_passes:
        return np.zeros(target.shape)
    z = wave_terms(np.asarray(longitude_deg)[ok], order)
    middle = z.mean(axis=0)
    centred = z - middle
    gram = centred.T @ centred + penalty * np.eye(2 * order)
    amplitude = np.linalg.solve(gram, centred.T @ (y[ok] - y[ok].mean()))
    return np.asarray((wave_terms(target, order) - middle) @ amplitude)


__all__ = ["wave_forecast", "wave_terms"]
