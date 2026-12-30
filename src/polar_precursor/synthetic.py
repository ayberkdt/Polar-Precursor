"""Synthetic storms with a known polar contribution (plan 07, skeleton test).

The generator produces a design frame in the real column convention, so the
whole chain (ladder → grouped CV → bootstrap → permutation) runs on it
unchanged. Per storm, at a 46-minute pass cadence:

    d_t   = 0.8 d_{t-1} + η_t                     driver (observed at t0 and, for B3k, at target)
    h_t   = 0.7 h_{t-1} + ζ_t                     hidden high-latitude heating
    x_t   = s + a x_{t-1} + b d_t + γ h_{t-3} + ε_t  low-latitude log density ratio
    p_t   = h_t + ν_t                             polar pass (north; south adds more noise)

``polar_gain`` γ is the knob: 0 makes the polar block independent of the target
given drivers and history (null case); γ > 0 is information available only
through the polar passes, lagged by three cadences (≈ 2.3 h, the lead seen on
29 Oct 2003). ``s`` is a storm random effect so storms differ in level.

``dense_design`` is the second generator. It copies the *sampling* of the real design, which the
first one does not: about 150 polar passes per storm, every pass issuing a forecast for each of
the next low-latitude passes, bands with autocorrelated signals of their own, the matched
mid-latitude block, two satellites that share a storm, and storms without L1 data. The
permutation unit and the specificity control can only be judged on data of this shape.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from polar_precursor.design.ladder import GROUP, INTENSITY, LEAD_BIN, PERSISTENCE, TARGET
from polar_precursor.design.matrix import lead_bin_labels

CLASSES: tuple[str, ...] = ("weak", "moderate", "strong", "severe", "extreme")
CADENCE_MIN = 46.0


@dataclass(frozen=True, slots=True)
class SyntheticConfig:
    n_storms: int = 30
    samples_per_storm: int = 40
    polar_gain: float = 0.0
    polar_lag_steps: int = 3
    low_ar: float = 0.6
    driver_gain: float = 0.5
    storm_sd: float = 0.3
    noise_sd: float = 0.2
    polar_noise_sd: float = 0.3
    inputs_low: int = 4
    inputs_polar: int = 4
    n_driver_lags: int = 3
    lead_steps: tuple[int, ...] = (2, 3, 4, 5)  # 92-230 min at 46-min cadence
    lead_bin_edges_min: tuple[float, ...] = (60.0, 105.0, 150.0, 195.0, 240.0, 270.0)
    storm_spacing_h: float = 200.0
    start: str = "2003-01-01T00:00:00Z"

    def __post_init__(self) -> None:
        if self.n_storms < 2 or self.samples_per_storm < 2:
            raise ValueError("need at least two storms and two samples per storm.")
        if not 0.0 <= self.low_ar < 1.0:
            raise ValueError("low_ar must lie in [0, 1).")


def synthetic_design(config: SyntheticConfig, *, seed: int) -> pd.DataFrame:
    """Design frame with known structure; ``seed`` fixes every random draw."""
    rng = np.random.default_rng(seed)
    warmup = max(
        config.inputs_low, config.inputs_polar, config.n_driver_lags, config.polar_lag_steps
    )
    rows: list[dict[str, object]] = []
    start = pd.Timestamp(config.start)
    step = pd.Timedelta(CADENCE_MIN, unit="m")
    max_lead = max(config.lead_steps)
    for storm in range(config.n_storms):
        length = warmup + config.samples_per_storm + max_lead
        d = np.zeros(length)
        h = np.zeros(length)
        x = np.zeros(length)
        level = rng.normal(0.0, config.storm_sd)
        for t in range(1, length):
            d[t] = 0.8 * d[t - 1] + rng.normal(0.0, 1.0)
            h[t] = 0.7 * h[t - 1] + rng.normal(0.0, 1.0)
            lagged_h = h[t - config.polar_lag_steps] if t >= config.polar_lag_steps else 0.0
            x[t] = (
                level
                + config.low_ar * x[t - 1]
                + config.driver_gain * d[t]
                + config.polar_gain * lagged_h
                + rng.normal(0.0, config.noise_sd)
            )
        p_north = h + rng.normal(0.0, config.polar_noise_sd, size=length)
        p_south = h + rng.normal(0.0, 2.0 * config.polar_noise_sd, size=length)
        mid = 0.5 * x + rng.normal(0.0, config.noise_sd, size=length)
        storm_start = start + pd.Timedelta(storm * config.storm_spacing_h, unit="h")
        intensity = CLASSES[storm % len(CLASSES)]
        for t in range(warmup, warmup + config.samples_per_storm):
            lead = int(rng.choice(config.lead_steps))
            t0 = storm_start + t * step
            row: dict[str, object] = {
                "t0_utc": t0,
                "target_mid_utc": t0 + lead * step,
                "satellite": "SYNTHETIC",
                "lead_time_min": lead * CADENCE_MIN,
                TARGET: float(x[t + lead]),
                PERSISTENCE: float(x[t]),
                GROUP: storm,
                INTENSITY: intensity,
            }
            for k in range(1, config.inputs_low + 1):
                row[f"low_lag{k}"] = float(x[t - k + 1])
            for k in range(1, config.inputs_polar + 1):
                row[f"polar_north_lag{k}"] = float(p_north[t - k + 1])
                row[f"polar_south_lag{k}"] = float(p_south[t - k + 1])
            row["mid_same"] = float(mid[t])
            # second B3t definition: a mid-latitude value one cadence fresher than t0
            row["mid_after"] = float(0.5 * x[t + 1] + rng.normal(0.0, config.noise_sd))
            row["mid_after_lead_h"] = (lead - 1) * CADENCE_MIN / 60.0
            for k in range(config.n_driver_lags):
                row[f"drv_d_lag{k}"] = float(d[t - k])
            row["drv_oracle_d_target"] = float(d[t + lead])
            lst = rng.uniform(0.0, 24.0)
            row["geo_lead_time_h"] = lead * CADENCE_MIN / 60.0
            row["geo_target_lst_sin"] = float(np.sin(2.0 * np.pi * lst / 24.0))
            row["geo_target_lst_cos"] = float(np.cos(2.0 * np.pi * lst / 24.0))
            rows.append(row)
    design = pd.DataFrame(rows)
    design[LEAD_BIN] = lead_bin_labels(
        design["lead_time_min"].to_numpy(), config.lead_bin_edges_min
    )
    return design


@dataclass(frozen=True, slots=True)
class DenseConfig:
    n_storms: int = 30
    passes: int = 150  # polar passes per storm: 4.8 days, as in the 2001-2005 pilot
    polar_gain: float = 0.0  # share of the polar band's own signal that reaches low latitudes
    polar_lag_steps: int = 3
    polar_ar: float = 0.8
    polar_sd: float = 0.15
    mid_share: float = 0.0  # how much of that signal the mid-latitude band sees as well
    low_ar: float = 0.8
    low_sd: float = 0.12
    level_sd: float = 0.2  # storm-to-storm level of a band (bias of the reference model)
    noise_sd: float = 0.03  # of one pass mean, every band
    saturation: float | None = None  # None: the response is linear in the driver
    satellites: tuple[str, ...] = ("CHAMP",)
    shared: float = 0.5  # share of the bands' own variance that two satellites have in common
    gap_share: float = 0.0  # share of the storms whose main phase has no L1 data
    lead_steps: tuple[int, ...] = (2, 3, 4, 5)
    lead_bin_edges_min: tuple[float, ...] = (60.0, 105.0, 150.0, 195.0, 240.0, 270.0)
    spacing_days: float = 20.0
    start: str = "2001-06-01T00:00:00Z"

    def __post_init__(self) -> None:
        if self.n_storms < 2 or self.passes < 20:
            raise ValueError("need at least two storms and twenty passes per storm.")
        for name in ("polar_ar", "low_ar"):
            if not 0.0 <= getattr(self, name) < 1.0:
                raise ValueError(f"{name} must lie in [0, 1).")


def _autoregressive(rng: np.random.Generator, n: int, phi: float) -> np.ndarray:
    """Stationary first-order series with unit variance."""
    steps = rng.normal(size=n) * np.sqrt(1.0 - phi**2)
    out = np.empty(n)
    out[0] = rng.normal()
    for t in range(1, n):
        out[t] = phi * out[t - 1] + steps[t]
    return out


def _smoothed(x: np.ndarray, tau: float, lag: int = 0) -> np.ndarray:
    keep = np.exp(-1.0 / tau)
    out = np.empty_like(x)
    out[0] = x[0]
    for t in range(1, len(x)):
        out[t] = keep * out[t - 1] + (1.0 - keep) * x[t]
    return out if lag == 0 else np.concatenate([np.repeat(out[0], lag), out[:-lag]])


_WARMUP = 14


def _dense_storm(
    config: DenseConfig,
    rng: np.random.Generator,
    storm: int,
) -> list[pd.DataFrame]:
    """The rows of one storm, one frame per satellite."""
    n = _WARMUP + config.passes + max(config.lead_steps)
    t = np.arange(n)
    strength = float(rng.lognormal(0.0, 0.6))
    onset = _WARMUP + int(rng.integers(5, 25))
    rise = np.where(t >= onset, (t - onset) / 6.0 * np.exp(1.0 - (t - onset) / 6.0), 0.0)
    second = float(rng.uniform(0.0, 0.7)) * np.roll(rise, int(rng.integers(25, 60)))
    driver = strength * (rise + second) + 0.25 * np.abs(_autoregressive(rng, n, 0.8))
    intensity = CLASSES[int(np.searchsorted([0.55, 0.9, 1.4, 2.2], strength))]
    limit = config.saturation

    def response(x: np.ndarray) -> np.ndarray:
        return x if limit is None else limit * np.tanh(x / limit)

    common = {
        "low": _autoregressive(rng, n, config.low_ar),
        "polar": _autoregressive(rng, n, config.polar_ar),
    }
    gap = np.zeros(n, dtype=bool)
    if rng.random() < config.gap_share:
        gap[onset : onset + 40] = True
    storm_start = pd.Timestamp(config.start) + pd.Timedelta(storm * config.spacing_days, unit="D")
    frames = []
    for number, satellite in enumerate(config.satellites):
        mix = np.sqrt(config.shared), np.sqrt(1.0 - config.shared)
        own_low = config.low_sd * (
            mix[0] * common["low"] + mix[1] * _autoregressive(rng, n, config.low_ar)
        )
        own_polar = config.polar_sd * (
            mix[0] * common["polar"] + mix[1] * _autoregressive(rng, n, config.polar_ar)
        )
        level = rng.normal(0.0, config.level_sd, size=3)
        parity = (t + number) % 2
        sector = np.where(parity == 0, 0.12, -0.12)
        cap = np.where(parity == 0, 0.05, -0.05)
        delayed = np.concatenate(
            [np.zeros(config.polar_lag_steps), own_polar[: n - config.polar_lag_steps]]
        )
        noise = rng.normal(0.0, config.noise_sd, size=(3, n))
        low = (
            level[0]
            + sector
            + 0.45 * response(_smoothed(driver, 8.0, 4))
            + own_low
            + config.polar_gain * delayed
            + noise[0]
        )
        polar = level[1] + cap + 0.55 * response(_smoothed(driver, 3.0, 1)) + own_polar + noise[1]
        mid = (
            level[2]
            + 0.5 * cap
            + 0.5 * response(_smoothed(driver, 4.0, 2))
            + config.mid_share * own_polar
            + noise[2]
        )
        # The segment flown away from the pole: the same air, another measurement of it.
        outbound = mid - noise[2] + rng.spawn(1)[0].normal(0.0, config.noise_sd, size=n)
        frames.append(
            _dense_rows(
                config,
                {"low": low, "polar": polar, "mid": mid, "mid_out": outbound, "driver": driver},
                parity=parity,
                gap=gap,
                satellite=satellite,
                number=number,
                storm=storm,
                intensity=intensity,
                storm_start=storm_start,
            )
        )
    return frames


def _dense_rows(
    config: DenseConfig,
    bands: dict[str, np.ndarray],
    *,
    parity: np.ndarray,
    gap: np.ndarray,
    satellite: str,
    number: int,
    storm: int,
    intensity: str,
    storm_start: pd.Timestamp,
) -> pd.DataFrame:
    """Design rows of one storm and satellite: every pass times every lead."""
    low, polar, mid, driver = (bands[k] for k in ("low", "polar", "mid", "driver"))
    issue = np.repeat(np.arange(_WARMUP, _WARMUP + config.passes), len(config.lead_steps))
    lead = np.tile(np.array(config.lead_steps), config.passes)
    aim = issue + lead
    # The low segment before pass i has number i - 1: it ended when the pass began.
    newest = issue - 1
    same = np.where(parity[newest] == parity[aim], newest, newest - 1)
    other = np.where(parity[newest] == parity[aim], newest - 1, newest)
    north = np.where(parity[issue] == 0, issue, issue - 1)
    south = np.where(parity[issue] == 0, issue - 1, issue)
    step = pd.Timedelta(CADENCE_MIN, unit="m")
    begin = storm_start + pd.Timedelta(7.0 * number, unit="m")
    columns: dict[str, np.ndarray | pd.Series | str | int] = {
        "t0_utc": begin + pd.Series(issue - _WARMUP) * step,
        "target_mid_utc": begin + pd.Series(aim - _WARMUP) * step,
        "satellite": satellite,
        "lead_time_min": lead * CADENCE_MIN,
        "target_direction": np.where(parity[aim] == 0, "ascending", "descending"),
        TARGET: low[aim],
        PERSISTENCE: low[same],
        GROUP: storm,
        INTENSITY: intensity,
    }
    for k in range(4):
        columns[f"low_lag{k + 1}"] = low[newest - k]
    for k in range(2):
        columns[f"low_same_lag{k + 1}"] = low[same - 2 * k]
        columns[f"low_other_lag{k + 1}"] = low[other - 2 * k]
    for k in range(2, 4):
        columns[f"older_same_lag{k + 1}"] = low[same - 2 * k]
        columns[f"older_other_lag{k + 1}"] = low[other - 2 * k]
    for name, first in (("north", north), ("south", south)):
        flown = np.where(first == issue, first - 2, first)  # that of pass ``issue`` lies ahead
        for k in range(4):
            columns[f"polar_{name}_lag{k + 1}"] = polar[first - 2 * k]
            columns[f"mid_{name}_lag{k + 1}"] = mid[first - 2 * k]
            columns[f"mid_out_{name}_lag{k + 1}"] = bands["mid_out"][flown - 2 * k]
    columns["mid_same"] = mid[issue]
    columns["mid_after"] = mid[issue + 1]
    columns["mid_after_lead_h"] = (lead - 1) * CADENCE_MIN / 60.0
    quiet = low[: _WARMUP + 1]
    quiet_parity = parity[: _WARMUP + 1]
    levels = np.array([quiet[quiet_parity == 0].mean(), quiet[quiet_parity == 1].mean()])
    columns["base_same_sector"] = levels[parity[aim]]
    columns["base_other_sector"] = levels[1 - parity[aim]]
    known = np.where(gap, np.nan, driver)
    windows = {
        "now": known,
        "mem_1p5h": _smoothed(driver, 1.5),
        "mem_3h": _smoothed(driver, 4.0),
        "mem_6h": _smoothed(driver, 8.0),
        "mem_10h": _smoothed(driver, 13.0),
        "lag_3h": np.concatenate([np.repeat(driver[0], 4), driver[:-4]]),
        "lag_6h": np.concatenate([np.repeat(driver[0], 8), driver[:-8]]),
    }
    for name, values in windows.items():
        seen = np.where(gap, np.nan, values)
        columns[f"drv_em_{name}"] = seen[issue]
        columns[f"drv_oracle_em_{name}"] = seen[aim]
    recent = np.convolve((~gap).astype(float), np.ones(8) / 8.0)[: len(gap)]
    recent[:8] = 1.0
    columns["drv_em_valid_6h"] = recent[issue]
    columns["geo_lead_time_h"] = lead * CADENCE_MIN / 60.0
    columns["geo_target_lst_sin"] = np.where(parity[aim] == 0, 1.0, -1.0)
    frame = pd.DataFrame(columns)
    frame[LEAD_BIN] = lead_bin_labels(
        frame["lead_time_min"].to_numpy(dtype=np.float64), config.lead_bin_edges_min
    )
    return frame


def dense_design(config: DenseConfig, *, seed: int) -> pd.DataFrame:
    """Synthetic storms with the sampling of the real design; ``seed`` fixes every draw."""
    rng = np.random.default_rng(seed)
    frames = [f for storm in range(config.n_storms) for f in _dense_storm(config, rng, storm)]
    return pd.concat(frames, ignore_index=True)


def dense_coverage(design: pd.DataFrame, *, seed: int, days: int = 6) -> pd.DataFrame:
    """A coverage table for a dense design, one row per satellite and storm; a few miss days."""
    rng = np.random.default_rng(seed)
    rows = []
    for (satellite, group), part in design.groupby(["satellite", GROUP]):
        missing = int(rng.choice([0, 0, 0, 0, 0, 0, 1, 3]))
        rows.append(
            {
                "satellite": satellite,
                GROUP: group,
                "start": part["t0_utc"].min() - pd.Timedelta(6, unit="h"),
                "days_needed": days,
                "days_found": days - missing,
            }
        )
    return pd.DataFrame(rows)


__all__ = [
    "CADENCE_MIN",
    "CLASSES",
    "DenseConfig",
    "SyntheticConfig",
    "dense_coverage",
    "dense_design",
    "synthetic_design",
]
