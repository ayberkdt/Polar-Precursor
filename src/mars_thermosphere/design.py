"""From passes to forecasts: what is known when a pass ends, and what a later pass will meet.

One row is one forecast: issued when pass ``i`` is over, for the first pass at least so many sols
ahead. Every column is either geometry of the target, which the orbit gives beforehand, or was
measured before the forecast is issued.

``place_*``  season, local time, latitude and zenith angle of the target pass
``own_*``    densities of the last passes, and the place of the last one
``wave_*``   waves that stand over the ground: their phase at the target's longitude, and the
             forecast of ``tides.wave_forecast`` from the last passes
``sun_*``    extreme ultraviolet light at Mars, on the last pass and over the last solar rotation
``dust_*``   dust in the lower atmosphere on the day before the forecast, and lately
``last_density``  the last pass itself: what an operator does without a model

Blocks are ``BLOCK_SOLS`` long with ``GAP_SOLS`` left out between them, so that the weather at the
end of one block is not the weather at the start of the next.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from mars_thermosphere.clock import SOL_HOURS, days_since_j2000
from mars_thermosphere.tides import wave_forecast, wave_terms
from measurement_value._scimeta import infrastructure, scientific_method
from polar_precursor.design.ladder import GROUP, INTENSITY, LEAD_BIN, TARGET

#: Label of a lead time and its length in sols; 0 is the very next pass.
LEADS: tuple[tuple[str, float], ...] = (
    ("next pass", 0.0),
    ("1 sol", 1.0),
    ("3 sols", 3.0),
    ("10 sols", 10.0),
    ("30 sols", 30.0),
)


@infrastructure("settings of the design, fixed with the protocol")
@dataclass(frozen=True, slots=True)
class DesignRules:
    leads: tuple[tuple[str, float], ...] = LEADS
    last_passes: int = 6  # single densities kept; longer memories enter as means
    means_over_sols: tuple[float, ...] = (2.0, 8.0)
    wave_passes: int = 24  # a little over four sols on the early orbit, over three on the late one
    wave_order: int = 3
    block_sols: float = 60.0
    gap_sols: float = 10.0
    max_scatter: float = 0.35  # of ln density about the fitted profile
    min_history: int = 8  # passes with a density in the last ``means_over_sols[-1]`` sols


@infrastructure("harmonics of season, hour and latitude")
def place_terms(passes: pd.DataFrame) -> pd.DataFrame:
    """Smooth functions of where and when a pass is flown; a climatology is a sum of them."""
    season = np.radians(passes["ls_deg"].to_numpy(dtype=np.float64))
    hour = np.radians(15.0 * passes["local_time_h"].to_numpy(dtype=np.float64))
    lat = np.radians(passes["latitude_deg"].to_numpy(dtype=np.float64))
    light = np.cos(np.radians(passes["sza_deg"].to_numpy(dtype=np.float64)))
    terms = {
        "season_c1": np.cos(season),
        "season_s1": np.sin(season),
        "season_c2": np.cos(2 * season),
        "season_s2": np.sin(2 * season),
        "hour_c1": np.cos(hour) * np.cos(lat),
        "hour_s1": np.sin(hour) * np.cos(lat),
        "hour_c2": np.cos(2 * hour) * np.cos(lat) ** 2,
        "hour_s2": np.sin(2 * hour) * np.cos(lat) ** 2,
        "lat_1": np.sin(lat),
        "lat_2": np.sin(lat) ** 2,
        "lat_season_s": np.sin(lat) * np.sin(season),
        "lat_season_c": np.sin(lat) * np.cos(season),
        "light": light,
        "daylight": np.maximum(light, 0.0),
    }
    return pd.DataFrame(terms, index=passes.index)


@infrastructure("sols since J2000, not aligned with midnight anywhere")
def sols_since_j2000(times: pd.DatetimeIndex) -> np.ndarray:
    return days_since_j2000(times) * 24.0 / SOL_HOURS


@infrastructure("trailing means with a fixed length in time")
def _trailing_mean(values: np.ndarray, sols: np.ndarray, length: float) -> np.ndarray:
    """Mean of the values in (t - length, t]; missing values do not count."""
    known = np.where(np.isfinite(values), values, 0.0)
    total = np.concatenate([[0.0], np.cumsum(known)])
    count = np.concatenate([[0], np.cumsum(np.isfinite(values))])
    start = np.searchsorted(sols, sols - length, side="right")
    stop = np.arange(1, len(sols) + 1)
    n = count[stop] - count[start]
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(n > 0, (total[stop] - total[start]) / n, np.nan)


@scientific_method(
    "mars_thermosphere.design.build_design",
    operation="forecast.design.causal",
    summary="One row per forecast of a later pass, with nothing that was measured afterwards",
    required_claims=[
        {
            "claim_id": "mars_thermosphere.design.build_design#causal",
            "proposition": "no input of a forecast changes when everything measured after it is "
            "replaced",
            "scope": {"lead": {"set": ["next pass", "1 sol", "3 sols", "10 sols", "30 sols"]}},
            "requirement": {"kind": "code_test"},
        }
    ],
)
def build_design(
    passes: pd.DataFrame, rules: DesignRules | None = None, *, dust: pd.Series | None = None
) -> pd.DataFrame:
    """Forecast rows of all lead times from a table of passes (``passes.pass_table``).

    ``dust`` is a daily series, stamped with the day it was observed; a forecast uses days that
    were over when it was issued. Passes without a clean density are neither targets nor history.
    """
    rules = rules or DesignRules()
    if not passes.index.is_monotonic_increasing:
        raise ValueError("passes must be in the order of time.")
    table = passes.copy()
    clean = table["ln_density"].notna() & (table.get("scatter", 0.0) <= rules.max_scatter)
    y = np.where(clean, table["ln_density"], np.nan).astype(np.float64)
    sols = sols_since_j2000(pd.DatetimeIndex(table.index))
    ended = pd.DatetimeIndex(table["end_utc"] if "end_utc" in table else table.index)
    lon = table["longitude_deg"].to_numpy(dtype=np.float64)
    season = table["ls_deg"].to_numpy(dtype=np.float64)
    place = place_terms(table)
    phase = wave_terms(lon, rules.wave_order)
    wave_names = [f"{kind}{m}" for kind in "cs" for m in range(1, rules.wave_order + 1)]
    n = len(table)

    history: dict[str, np.ndarray] = {}
    for back in range(rules.last_passes):
        shifted = np.full(n, np.nan)
        shifted[back:] = y[: n - back]
        history[f"own_density_{back + 1}"] = shifted
    for length in rules.means_over_sols:
        history[f"own_mean_{length:g}"] = _trailing_mean(y, sols, length)
    counted = _trailing_mean(np.where(np.isfinite(y), 1.0, 0.0), sols, rules.means_over_sols[-1])
    flown = np.arange(1, n + 1) - np.searchsorted(
        sols, sols - rules.means_over_sols[-1], side="right"
    )
    enough = counted * flown >= rules.min_history - 0.5

    sun = {}
    for name in [c for c in table.columns if str(c).startswith("euv")]:
        light = table[name].to_numpy(dtype=np.float64)
        ln = np.log(np.where(light > 0.0, light, np.nan))
        sun[f"sun_now_{name}"] = _trailing_mean(ln, sols, 1.0)
        sun[f"sun_month_{name}"] = _trailing_mean(ln, sols, 26.0)
    veil = {} if dust is None else _dust_terms(dust, ended)

    block = np.floor(sols / rules.block_sols).astype(np.int64)
    within = sols - block * rules.block_sols
    parts = []
    for label, ahead in rules.leads:
        target = (
            np.arange(n) + 1 if ahead == 0.0 else np.searchsorted(sols, sols + ahead, side="left")
        )
        usable = (target < n) & enough & np.isfinite(y)
        target = np.where(usable, target, 0)
        usable &= np.isfinite(y[target]) & (block[target] == block)
        usable &= (within >= rules.gap_sols) & (ended < table.index[target])
        # a hole in the record must not turn "the next pass" into one of the next month
        usable &= sols[target] - sols <= ahead + 1.0
        i = np.flatnonzero(usable)
        j = target[i]
        if not len(i):
            continue
        columns: dict[str, object] = {
            GROUP: block[i],
            "t0_utc": ended[i],
            "target_mid_utc": table.index[j],
            LEAD_BIN: label,
            "satellite": "MAVEN",
            INTENSITY: np.where(
                table["ls_deg"].to_numpy()[i] < 180.0, "clear season", "dusty season"
            ),
            "info_lead_sols": sols[j] - sols[i],
            "info_ls_deg": season[j],
            TARGET: y[j],
            "last_density": y[i],
        }
        columns |= {f"place_{c}": place[c].to_numpy()[j] for c in place.columns}
        columns |= {name: values[i] for name, values in history.items()}
        columns |= {f"own_place_{c}": place[c].to_numpy()[i] for c in place.columns}
        columns |= {f"wave_{w}": phase[j, k] for k, w in enumerate(wave_names)}
        columns["wave_forecast"] = _waves_ahead(lon, y, i, j, rules)
        columns |= {name: values[i] for name, values in {**sun, **veil}.items()}
        parts.append(pd.DataFrame(columns))
    if not parts:
        raise ValueError("no pass has enough history and a target in its block.")
    return pd.concat(parts, ignore_index=True)


@infrastructure("applies the wave forecast to every row")
def _waves_ahead(
    lon: np.ndarray, y: np.ndarray, issued: np.ndarray, target: np.ndarray, rules: DesignRules
) -> np.ndarray:
    out = np.zeros(len(issued))
    for row, (i, j) in enumerate(zip(issued, target, strict=True)):
        first = max(0, int(i) + 1 - rules.wave_passes)
        window = slice(first, int(i) + 1)
        out[row] = wave_forecast(lon[window], y[window], lon[j : j + 1], order=rules.wave_order)[0]
    return out


@infrastructure("reads a daily series at the time of a forecast")
def _dust_terms(dust: pd.Series, issued: pd.DatetimeIndex) -> dict[str, np.ndarray]:
    """Dust of the last day that was over, and its mean over the ten days before."""
    daily = dust.sort_index().astype(np.float64)
    if daily.index.has_duplicates:
        raise ValueError("the dust series has a day twice.")
    lately = daily.rolling(10, min_periods=3).mean()
    over = pd.DatetimeIndex(daily.index) + pd.Timedelta(1, unit="D")
    at = np.searchsorted(over, issued, side="right") - 1
    known = at >= 0
    at = np.maximum(at, 0)
    return {
        "dust_now": np.where(known, daily.to_numpy()[at], np.nan),
        "dust_lately": np.where(known, lately.to_numpy()[at], np.nan),
    }


__all__ = ["LEADS", "DesignRules", "build_design", "place_terms", "sols_since_j2000"]
