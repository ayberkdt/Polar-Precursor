"""Made passes of a made Mars: the flight is real in kind, the densities follow a law we wrote.

They answer two questions before any measured density is looked at. Does the analysis find what is
there, and how often does it find what is not? Each ingredient has a switch. Nothing that comes
out of these worlds says anything about Mars.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from mars_thermosphere.clock import SOL_HOURS, sun_from_mars
from mars_thermosphere.design import sols_since_j2000
from mars_thermosphere.orbit import Orbit, low_points
from mars_thermosphere.passes import placed
from measurement_value._scimeta import infrastructure

START = pd.Timestamp("2015-02-10T00:00", tz="UTC")


@infrastructure("strengths of a made law, in ln density")
@dataclass(frozen=True, slots=True)
class Law:
    """Size of every ingredient; zero switches it off."""

    scatter: float = 0.22  # from pass to pass, without memory
    memory: float = 0.16  # slow weather, forgotten in ``memory_sols``
    memory_sols: float = 8.0
    waves: float = 0.22  # amplitude of the wave with two crests; one and three crests have half
    wave_sols: float = 25.0  # the waves change their strength and phase over this time
    sun: float = 0.8  # exponent of the ultraviolet light
    dust: float = 1.2  # per unit of optical depth
    dust_lag_sols: float = 0.0  # the density follows the dust this much later


@infrastructure("a wandering number with a memory")
def _wander(rng: np.random.Generator, sols: np.ndarray, memory: float) -> np.ndarray:
    """Ornstein-Uhlenbeck process with unit spread at the given times."""
    out = np.empty(len(sols))
    out[0] = rng.normal()
    keep = np.exp(-np.diff(sols) / memory)
    push = np.sqrt(1.0 - keep**2) * rng.normal(size=len(sols) - 1)
    for k in range(1, len(sols)):
        out[k] = keep[k - 1] * out[k - 1] + push[k - 1]
    return out


@infrastructure("made weather of dust: a seasonal level with regional storms")
def made_dust(rng: np.random.Generator, days: pd.DatetimeIndex) -> pd.Series:
    """Optical depth per day. Storms come in the dusty half of the year, rise fast, fade slowly."""
    ls = sun_from_mars(days).ls_deg
    level = 0.18 + 0.12 * np.clip(np.sin(np.radians(ls - 180.0)), 0.0, None)
    sols = sols_since_j2000(days)
    for begin in np.flatnonzero((ls > 200.0) & (ls < 330.0) & (rng.random(len(days)) < 0.012)):
        age = sols - sols[begin]
        level = level + rng.uniform(0.1, 0.5) * np.where(
            age < 0.0, 0.0, np.where(age < 6.0, age / 6.0, np.exp(-(age - 6.0) / 25.0))
        )
    return pd.Series(level * np.exp(0.05 * rng.normal(size=len(days))), index=days, name="dust")


@infrastructure("made passes; their densities follow the law")
def made_passes(
    seed: int,
    law: Law | None = None,
    *,
    sols: float = 1300.0,
    orbit: Orbit | None = None,
    start: pd.Timestamp = START,
    geometry: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, pd.Series]:
    """(passes, daily dust). ``geometry`` gives the law to passes that were really flown."""
    law = law or Law()
    rng = np.random.default_rng([20270101, seed])
    if geometry is None:
        orbit = orbit or Orbit(argument_deg=float(rng.uniform(0, 360)), node_deg=40.0)
        flown = low_points(orbit, start, 2)
        turn = (flown.index[1] - flown.index[0]) / pd.Timedelta(SOL_HOURS, unit="h")
        passes = placed(low_points(orbit, start, int(sols / turn)))
    else:
        passes = placed(geometry[["latitude_deg", "longitude_deg"]])
    when = pd.DatetimeIndex(passes.index)
    t = sols_since_j2000(when)
    days = pd.date_range(when[0].normalize() - pd.Timedelta(40, unit="D"), when[-1].normalize())
    dust = made_dust(rng, days)
    rotation = 2 * np.pi * t * 1.0275 / 26.0
    light = (
        2.5e-3
        * (1.52 / passes["sun_distance_au"].to_numpy()) ** 2
        * np.exp(0.08 * np.sin(rotation + 0.4 * _wander(rng, t, 60.0)) + 0.1 * _wander(rng, t, 400))
    )
    ls, lat = np.radians(passes["ls_deg"]), np.radians(passes["latitude_deg"])
    cosine = np.cos(np.radians(passes["sza_deg"]))
    quiet = (
        -25.5 + 0.9 * cosine + 0.25 * np.cos(ls - np.radians(250)) + 0.15 * np.sin(lat) * np.sin(ls)
    )
    x = np.radians(passes["longitude_deg"].to_numpy())
    waves = np.zeros(len(t))
    for m, share in ((1, 0.5), (2, 1.0), (3, 0.5)):
        a, b = _wander(rng, t, law.wave_sols), _wander(rng, t, law.wave_sols)
        waves += share * (a * np.cos(m * x) + b * np.sin(m * x)) / np.sqrt(2.0)
    late = when - pd.Timedelta(law.dust_lag_sols * SOL_HOURS, unit="h")
    at = np.clip(np.searchsorted(dust.index, late, side="right") - 1, 0, len(dust) - 1)
    density = (
        quiet.to_numpy()
        + law.sun * np.log(light / 2.5e-3)
        + law.dust * (dust.to_numpy()[at] - 0.2)
        + law.waves * waves
        + law.memory * _wander(rng, t, law.memory_sols)
        + law.scatter * rng.normal(size=len(t))
    )
    out = passes.assign(
        ln_density=density,
        scatter=0.05,
        euv_170_220=light,
        end_utc=when + pd.Timedelta(15, unit="m"),
    )
    return out, dust


__all__ = ["START", "Law", "made_dust", "made_passes"]
