"""Invented worlds with settings that nobody chose: when does the reading rule say yes?

A handful of hand-made worlds (``scripts/kor_dunyalar.py``) shows that a rule can err or can hold.
How often it does depends on who made the worlds. Here every setting of the law is drawn from a
wide range, and only one thing is asked of a world: that its passes behave like the measured ones.
Half of the worlds send something from the polar cap to low latitudes, half do not.

*Alike.* Seven numbers per latitude band (``describe``): how much a pass differs from the one 1, 2,
4 and 8 orbits before, how much the two sides of an orbit differ, how far the passes of a storm
spread, and what is left of that spread once the energy input is known. None of them looks at two
bands together, so none hints at an answer.

*Truth.* What a rule should find is not whether the law has a term for transfer. Two bands that
answer the same unseen energy, one two hours after the other, give the same forecasts as a
disturbance that travels for two hours. The question is whether the pole shows it earlier, and
that has an answer in every world (``true_lead``): compare what the solar wind monitor misses at
the pole with what it misses at low latitudes, and shift one against the other.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from polar_precursor.experiment.same_storms import SameStorms
from polar_precursor.twin import PILOT_LIKE, States, TwinConfig, density_field

ORBITS = (1, 2, 4, 8)
BANDS = ("polar", "mid", "low")
_MINUTE = pd.Timedelta(1, unit="m")
_FELT_MEMORY_MIN = 360.0
_FELT_LAGS_MIN = (0.0, 60.0, 120.0)
_SEARCH_MIN = 360
_STEP_MIN = 15


def random_world(rng: np.random.Generator) -> tuple[TwinConfig, bool]:
    """A world, and whether its density answers the field that L1, PC and AE show together (else
    the one at L1 alone, times an error that no instrument sees)."""

    def between(low: float, high: float) -> float:
        return float(rng.uniform(low, high))

    def by_factor(low: float, high: float) -> float:
        return float(np.exp(rng.uniform(np.log(low), np.log(high))))

    def or_none(high: float) -> float:
        return 0.0 if rng.random() < 0.4 else between(0.0, high)

    felt, additive = bool(rng.random() < 0.7), bool(rng.random() < 0.8)
    strength = between(1.6, 3.2) if additive else between(0.5, 1.5)
    truth = replace(
        PILOT_LIKE,
        polar_gain=between(0.05, 1.0) if rng.random() < 0.5 else 0.0,
        travel_min=between(20.0, 240.0),
        band_scale=(
            strength * float(np.exp(rng.normal(0.0, 0.15))),
            strength * float(np.exp(rng.normal(0.0, 0.15))),
            strength * float(np.exp(rng.normal(0.0, 0.15))),
        ),
        memory_min=(by_factor(60.0, 700.0), by_factor(90.0, 700.0), by_factor(120.0, 700.0)),
        lag_min=(between(0.0, 90.0), between(0.0, 90.0), between(0.0, 150.0)),
        mid_share=between(0.0, 1.0),
        hidden_sd=between(0.0, 0.25),
        hidden_memory_min=by_factor(90.0, 700.0),
        own_sd=between(0.0, 0.12),
        middle_own_sd=between(0.0, 0.12),
        rough_sd=(between(0.0, 0.14), between(0.0, 0.09), between(0.0, 0.06)),
        side_sd=between(0.0, 0.12),
        hemisphere_sd=between(0.0, 0.12),
        shared_sd=or_none(0.15),
        shared_memory_min=by_factor(90.0, 1000.0),
        wobble_sd=or_none(0.06),
        drift_sd=between(0.1, 0.3),
        driver_error_sd=between(0.1, 0.4) if felt else between(0.0, 0.6),
        driver_error_memory_min=by_factor(60.0, 600.0),
        additive=additive,
        saturation=None if additive else between(4.0, 14.0),
        seed=int(rng.integers(2**31)),
    )
    return truth, felt


class Describer:
    """``describe`` for one set of passes, whatever their densities."""

    def __init__(self, storms: SameStorms, felt: np.ndarray) -> None:
        passes = storms.passes
        clusters = set(storms.designs(np.zeros(len(passes)))[0]["group"])
        self._seen = (passes["complete"] & passes["group"].isin(clusters)).to_numpy()
        self._storm = passes["storm_row"].to_numpy(dtype=np.int64)
        self._pairs: dict[str, np.ndarray] = {}
        self._rows: dict[str, np.ndarray] = {}
        self._energy: dict[str, np.ndarray] = {}
        clock = storms.times
        since = np.asarray((pd.DatetimeIndex(passes["mid_utc"]) - clock[0]) / _MINUTE)
        minutes = np.asarray((clock - clock[0]) / _MINUTE)
        weight = 1.0 - np.exp(-(minutes[1] - minutes[0]) / _FELT_MEMORY_MIN)
        known = pd.Series(felt).interpolate(limit_direction="both")
        memory = np.log1p(known.ewm(alpha=weight, adjust=False).mean().to_numpy())
        for band in BANDS:
            rows = np.flatnonzero(self._seen & (passes["band"] == band).to_numpy())
            self._rows[band] = rows
            self._energy[band] = np.column_stack(
                [np.interp(since[rows] - lag, minutes, memory) for lag in _FELT_LAGS_MIN]
            )
            these = passes.iloc[rows]
            side = these["hemisphere"].astype(str) + these["direction"].astype(str)
            if band == "polar":  # a pass over the pole goes up on one side and down on the other
                side = these["hemisphere"].astype(str)
            keys = pd.DataFrame(
                {
                    "storm": these["storm_row"].to_numpy(),
                    "side": side.to_numpy(),
                    "orbit": these["orbit"].to_numpy(),
                    "row": rows,
                }
            ).drop_duplicates(["storm", "side", "orbit"])
            for gap in ORBITS:
                before = keys.assign(orbit=keys["orbit"] + gap)
                both = keys.merge(before, on=["storm", "side", "orbit"])
                self._pairs[f"{band}_{gap}"] = both[["row_x", "row_y"]].to_numpy()
            other = these["direction"] if band == "low" else these["hemisphere"]
            two = keys.assign(other=other.reindex(passes.index[keys["row"]]).to_numpy())
            across = two.merge(two, on=["storm", "orbit"]).query("other_x < other_y")
            self._pairs[f"{band}_side"] = across[["row_x", "row_y"]].to_numpy()

    def __call__(self, means: np.ndarray) -> pd.Series:
        """Percent: changes over some orbits, across an orbit, within storms, and unexplained."""
        out = {}
        for name, pair in self._pairs.items():
            step = means[pair[:, 0]] - means[pair[:, 1]]
            if name.endswith("side"):
                step = self._within(step, self._storm[pair[:, 0]])
            out[name] = 100.0 * float(np.sqrt(np.mean(step**2)))
        for band, rows in self._rows.items():
            storm = self._storm[rows]
            y = self._within(means[rows], storm)
            x = np.column_stack([self._within(c, storm) for c in self._energy[band].T])
            rest = y - x @ np.linalg.lstsq(x, y, rcond=None)[0]
            out[f"{band}_spread"] = 100.0 * float(np.sqrt(np.mean(y**2)))
            out[f"{band}_rest"] = 100.0 * float(np.sqrt(np.mean(rest**2)))
        return pd.Series(out)

    @staticmethod
    def _within(values: np.ndarray, storm: np.ndarray) -> np.ndarray:
        return values - pd.Series(values).groupby(storm).transform("mean").to_numpy()


def distance(one: pd.Series, other: pd.Series) -> float:
    """Typical ratio between two descriptions, as ``|ln|``: 0.1 is ten percent."""
    return float(np.sqrt(np.mean(np.log(one / other[one.index]) ** 2)))


@dataclass(frozen=True, slots=True)
class Lead:
    minutes: float  # the pole shows it this much earlier than low latitudes
    agreement: float  # correlation of the two at that shift


def true_lead(storms: SameStorms, truth: TwinConfig, states: States) -> Lead:
    """By how many minutes the pole shows what the monitor at L1 misses before low latitudes do.

    What it misses is the density of the world minus the answer, by the same law, to the field
    measured at L1. Mean of four local times, storm windows only, each without its own mean.
    """
    nothing = (0.0, 0.0, 0.0)
    told = replace(
        truth,
        driver_error_sd=0.0,
        polar_gain=0.0,
        hidden_sd=0.0,
        shared_sd=0.0,
        own_sd=0.0,
        middle_own_sd=0.0,
        rough_sd=nothing,
        side_sd=0.0,
        hemisphere_sd=0.0,
    )
    known = storms.density(told).states
    clock = storms.times
    reach = int(round(_SEARCH_MIN * _MINUTE / (clock[1] - clock[0])))
    step = int(round(_STEP_MIN * _MINUTE / (clock[1] - clock[0])))
    windows = [
        (
            max(int(clock.searchsorted(begin)), reach),
            min(int(clock.searchsorted(end)), len(clock) - reach),
        )
        for begin, end in storms.windows
    ]
    where = np.concatenate([np.arange(a - reach, b + reach) for a, b in windows])
    cuts = np.cumsum([b - a + 2 * reach for a, b in windows])[:-1]
    missed = {}
    for name, latitude in (("polar", 75.0), ("low", 0.0)):
        total = np.zeros(len(where))
        for hour in (3.0, 9.0, 15.0, 21.0):
            place = {"local_solar_time_h": hour, "qd_latitude_deg": latitude, "mlt_h": hour}
            track = pd.DataFrame(place, index=clock[where])
            total += density_field(truth, states, track) - density_field(told, known, track)
        missed[name] = np.split(total, cuts)

    def windowed(parts: list[np.ndarray], shift: int) -> np.ndarray:
        cut = [part[reach + shift : len(part) - reach + shift] for part in parts]
        return np.concatenate([x - x.mean() for x in cut])

    pole = windowed(missed["polar"], 0)
    best = Lead(0.0, 0.0)
    for shift in range(-reach, reach + 1, step):
        low = windowed(missed["low"], shift)
        size = np.sqrt((pole @ pole) * (low @ low))
        agreement = float(pole @ low / size) if size > 0.0 else 0.0
        if agreement > best.agreement:
            best = Lead(shift * _STEP_MIN / step, agreement)
    return best


__all__ = ["BANDS", "ORBITS", "Describer", "Lead", "distance", "random_world", "true_lead"]
