"""An invented density on the real orbits: the whole analysis, without a look at its answer.

Before the pre-registration is approved nobody may see how well a model forecasts the new storms.
Yet the run on them should not be the first time that the code meets their files. A blind
rehearsal solves this. Real are the orbits, the flags and holes of the density files, the solar
wind, the indices and the list of storms. The measured density is dropped as soon as a track has
been read; in its place comes a field whose law is known (``polar_precursor.twin``) and which
answers the real solar wind.

What it can show: that every file is readable, that every step survives the real gaps, how long
the run takes, whether the analysis finds the answer that was put in, and how wide the intervals
get with the real number of storms. What it cannot show is anything about the thermosphere.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.experiment.inputs import Paths, omni_year, years_of
from polar_precursor.twin import (
    States,
    TwinConfig,
    density_field,
    instrument_wobble,
    make_states,
    red_noise,
)
from space_environment.analysis.reference_density import REFERENCE_COLUMN
from space_environment.physics.coupling import merging_electric_field_mv_m

#: Step of the grid on which the signals live; the fastest of them remembers two hours.
STEP = "5min"
_SLOTS_PER_DAY = 8640  # ten seconds, the cadence of the density product


@dataclass(frozen=True, slots=True)
class InventedDensity:
    """Density along a real track. The measured one is not an argument, on purpose."""

    truth: TwinConfig
    states: States
    #: Slow calibration drift per satellite, one value per day of the grid.
    drift: dict[str, np.ndarray]

    @property
    def label(self) -> str:
        """Identity for the storm cache; the solar wind behind it is part of the key already."""
        text = json.dumps(asdict(self.truth), sort_keys=True)
        return f"invented:{hashlib.sha256(text.encode('utf-8')).hexdigest()[:12]}"

    def __call__(self, positions: pd.DataFrame, satellite: str) -> np.ndarray:
        """Density in kg/m3 at ``positions``: a track with coordinates and reference density."""
        if "density_kg_m3" in positions.columns:
            raise ValueError("hand over the track without its measured density.")
        reference = positions[REFERENCE_COLUMN].to_numpy(np.float64)
        return np.asarray(reference * np.exp(self.log_ratio(positions, satellite)))

    def log_ratio(self, positions: pd.DataFrame, satellite: str) -> np.ndarray:
        """``ln(rho / rho_ref)`` at ``positions``, instrument errors included."""
        times = pd.DatetimeIndex(positions.index)
        since = np.asarray((times - self.states.times[0]) / pd.Timedelta(1, unit="D"))
        log_ratio = density_field(self.truth, self.states, positions)
        log_ratio += instrument_wobble(self.states, satellite, times)
        log_ratio += np.interp(since, np.arange(len(self.drift[satellite])), self.drift[satellite])
        return np.asarray(log_ratio + self._noise(since, satellite))

    def _noise(self, since: np.ndarray, satellite: str) -> np.ndarray:
        """A function of time alone: a day that two storms read is the same day in both."""
        day = np.floor(since).astype(np.int64)
        slot = np.minimum(((since - day) * _SLOTS_PER_DAY).astype(np.int64), _SLOTS_PER_DAY - 1)
        number = self.truth.satellites.index(satellite)
        out = np.empty(len(since))
        for one in np.unique(day):
            rng = np.random.default_rng([self.truth.seed, 6, number, int(one)])
            grain = 0.035 * red_noise(rng, _SLOTS_PER_DAY, 9.0)
            grain += rng.normal(0.0, 0.008, _SLOTS_PER_DAY)
            out[day == one] = grain[slot[day == one]]
        return out


def merging_field(paths: Paths, config: ExperimentConfig, times: pd.DatetimeIndex) -> np.ndarray:
    """The measured merging field on a grid; holes are bridged, because the density of the
    invented world goes on when the solar wind monitor does not."""
    parts = []
    for year in years_of(config):
        wind = omni_year(paths, year)
        field = merging_electric_field_mv_m(
            *(wind[c].to_numpy(np.float64) for c in ("flow_speed_km_s", "by_gsm_nt", "bz_gsm_nt"))
        )
        parts.append(pd.Series(np.asarray(field), index=wind.index).resample(STEP).mean())
    whole = pd.concat(parts).reindex(times)
    if whole.notna().mean() < 0.5:
        raise ValueError("more than half of the solar wind is missing; look at the OMNI files.")
    return whole.interpolate(limit_direction="both").to_numpy()


def grid(config: ExperimentConfig) -> pd.DatetimeIndex:
    """The times on which the signals of the invented world live."""
    years = years_of(config)
    return pd.date_range(
        f"{years[0]}-01-01", f"{years[-1] + 1}-01-01", freq=STEP, tz="UTC", inclusive="left"
    )


def invent(
    paths: Paths, config: ExperimentConfig, truth: TwinConfig, *, merging: np.ndarray | None = None
) -> InventedDensity:
    """The invented density for the whole period of ``config``. ``merging`` is the measured field
    on ``grid(config)``, for a caller that needs it more than once."""
    times = grid(config)
    if merging is None:
        merging = merging_field(paths, config, times)
    states = make_states(truth, times, merging, np.random.default_rng([truth.seed, 5]))
    days = int(np.ceil((times[-1] - times[0]) / pd.Timedelta(1, unit="D"))) + 1
    drift = {}
    for number, satellite in enumerate(truth.satellites):
        rng = np.random.default_rng([truth.seed, 7, number])
        drift[satellite] = truth.drift_sd * (red_noise(rng, days, 25.0) + rng.normal())
    return InventedDensity(truth, states, drift)


__all__ = ["InventedDensity", "grid", "invent", "merging_field"]
