"""One driver function for ``build_design`` from the space_environment feature builders.

``build_design(drivers=...)`` wants a callable ``t0 -> {name: value}``. The
solar-wind builder (``DriverFeatureBuilder``, 1-minute OMNI) raises when ``t0``
lies outside its frame; the index builder (``IndexFeatureBuilder``, GFZ daily,
Hp30, Dst) answers everywhere its tables reach. ``CombinedDrivers`` joins them,
keeps the feature names unique, and turns a missing solar-wind epoch into NaN
features plus a ``solar_wind_available`` flag, so that samples without L1
coverage stay in the design and the pre-registration decides what to do with
them (plan 07: proposal is a separate secondary analysis).

One-minute records are stamped with the start of their minute. ``whole_minutes`` makes a forecast
read the last minute that is over (``config.DriverLayer``); the slower indices are read at the end
of their own interval in any case.

``SolarWindAhead`` is the same solar wind for a forecaster who watches L1. OMNI stamps the wind
with its arrival at the bow shock, half an hour to an hour after L1 measured it, and the registered
baseline knows what has *arrived* by t0. A gain of the polar passes over that baseline could be
something that L1 already knew; with these features the question can be asked.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from space_environment.analysis.features import DriverFeatureBuilder
from space_environment.analysis.index_features import IndexFeatureBuilder

AVAILABILITY_FLAG = "solar_wind_available"
MINUTE = pd.Timedelta(1, unit="min")
#: From L1, 1.5 million km away, to the nose of the bow shock: an hour at 400 km/s.
L1_TO_BOW_SHOCK_KM = 1.41e6
#: A shorter delay than this (s) comes from a spacecraft near the Earth, not from L1.
NEAR_EARTH_S = 900.0
#: Nobody looks further ahead than this (minutes): the slowest wind takes less from L1.
LONGEST_WAY_MIN = 120.0
MINUTES_AHEAD = "minutes_ahead"


def one_minute_earlier(
    function: Callable[[pd.Timestamp], Mapping[str, float]],
) -> Callable[[pd.Timestamp], Mapping[str, float]]:
    """The same features from records whose minute is over at the time asked for."""

    def before(when: pd.Timestamp) -> Mapping[str, float]:
        return function(when - MINUTE)

    return before


@dataclass(frozen=True)
class CombinedDrivers:
    solar_wind: DriverFeatureBuilder | None = None
    indices: IndexFeatureBuilder | None = None
    whole_minutes: bool = False
    names: tuple[str, ...] = field(init=False)

    def __post_init__(self) -> None:
        if self.solar_wind is None and self.indices is None:
            raise ValueError("at least one builder is needed.")
        names: list[str] = []
        if self.solar_wind is not None:
            names.extend(self.solar_wind.feature_names)
            names.append(AVAILABILITY_FLAG)
        if self.indices is not None:
            clash = set(names) & set(self.indices.feature_names)
            if clash:
                raise ValueError(f"feature names clash between builders: {sorted(clash)}.")
            names.extend(self.indices.feature_names)
        object.__setattr__(self, "names", tuple(names))

    def __call__(self, t0: pd.Timestamp) -> Mapping[str, float]:
        features: dict[str, float] = {}
        if self.solar_wind is not None:
            try:
                last = t0 - MINUTE if self.whole_minutes else t0
                features.update(self.solar_wind.features_at(last))
                features[AVAILABILITY_FLAG] = 1.0
            except ValueError:
                features.update({name: float("nan") for name in self.solar_wind.feature_names})
                features[AVAILABILITY_FLAG] = 0.0
        if self.indices is not None:
            features.update(self.indices.features_at(t0))
        return features


def delay_from_l1(omni: pd.DataFrame) -> pd.Series:
    """Seconds between the measurement of a minute's wind at L1 and its stamp, the arrival at the
    bow shock.

    As OMNI states it. In 2001-2006 some wind comes from a spacecraft close to the Earth (Geotail),
    with hardly any delay or none; ACE at L1 had seen the same wind by the time it takes from there
    at the measured speed. Wind without speed or stated delay counts from its arrival; NaN stays
    where there is no wind at all.
    """
    stated, speed = omni["timeshift_s"], omni["flow_speed_km_s"]
    near = stated.isna() | (stated < NEAR_EARTH_S)
    delay = stated.where(~near, (L1_TO_BOW_SHOCK_KM / speed).fillna(stated.clip(lower=0.0)))
    return delay.where(delay.notna() | omni["bz_gsm_nt"].isna(), 0.0)


def measured_until(delay_s: pd.Series) -> np.ndarray:
    """For every minute, the latest arrival minute up to which L1 had measured all the wind there
    is. ``delay_s`` stands on regular minutes.

    Never earlier than the minute itself. Wind of one spacecraft can overtake that of another in
    the record; the first minute that had not been measured yet ends what is known. No time is
    allowed for telemetry, so a real forecaster knows a little less.
    """
    n = len(delay_s)
    minutes = np.arange(n)
    delay = delay_s.to_numpy(dtype=np.float64) / 60.0
    there = np.isfinite(delay)
    seen = np.where(there, np.ceil(minutes - np.where(there, delay, 0.0)), 0.0)
    ahead = np.zeros(n, dtype=np.int64)
    known = np.ones(n, dtype=bool)
    for step in range(1, min(int(LONGEST_WAY_MIN), n - 1) + 1):
        at = minutes[step:]
        now = minutes[: n - step]
        known[: n - step] &= ~(there[at] & (seen[at] > now))
        known[n - step :] = False
        further = known[: n - step] & there[at]
        ahead[: n - step][further] = step
    return np.asarray(minutes + ahead)


class SolarWindAhead:
    """Features of the solar wind that L1 had measured by t0, arrived or not, and by how many
    minutes that is ahead (``minutes_ahead``).

    SYM-H comes from the ground and has no such lead; its columns are left out.
    """

    def __init__(self, builder: DriverFeatureBuilder, delay_s: pd.Series) -> None:
        self._builder = builder
        self._index = pd.DatetimeIndex(delay_s.index)
        self._until = measured_until(delay_s)
        self.names = [n for n in builder.feature_names if not n.startswith(("sym_h", "symh"))]

    def __call__(self, t0: pd.Timestamp) -> Mapping[str, float]:
        at = int(self._index.get_indexer(pd.DatetimeIndex([t0]))[0])
        if at < 0:
            return dict.fromkeys([*self.names, MINUTES_AHEAD], float("nan"))
        until = int(self._until[at])
        features = self._builder.features_at(self._index[until])
        return {name: features[name] for name in self.names} | {MINUTES_AHEAD: float(until - at)}


__all__ = [
    "AVAILABILITY_FLAG",
    "L1_TO_BOW_SHOCK_KM",
    "LONGEST_WAY_MIN",
    "MINUTES_AHEAD",
    "CombinedDrivers",
    "SolarWindAhead",
    "delay_from_l1",
    "measured_until",
    "one_minute_earlier",
]
