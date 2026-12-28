"""What the forecast is worth to someone who flies a satellite.

``orbit_effect``  metres along the track after 4.5 hours, from the density error of the forecast;
``intervals``     how wide a statement about the density has to be to hold for a new storm.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.ladder import GROUP, TARGET
from polar_precursor.statistics.bootstrap import relative_rmse_reduction
from polar_precursor.statistics.conformal import interval_table
from space_environment.physics.along_track import (
    BALLISTIC_COEFFICIENTS,
    along_track_error,
    circular_speed,
)


def forecast_shifts(
    design: pd.DataFrame,
    predictions: pd.DataFrame,
    passes: pd.DataFrame,
    models: Sequence[str],
    *,
    horizon_min: float,
    ballistic_coefficient: float = BALLISTIC_COEFFICIENTS["CHAMP"],
) -> pd.DataFrame:
    """Along-track shift per issue time and model (m).

    The satellite flies through the observed density; the forecaster believes ``observed *
    exp(forecast - truth)`` on the low-latitude passes it was given a forecast for, and the
    observed density elsewhere. So the number isolates the forecast, and it is a lower bound of
    the whole error: nothing before the first forecast pass (an hour) and nothing poleward of 30
    degrees counts.
    """
    limits = passes.set_index(["satellite", "storm_row", "segment_id"])[["start_utc", "end_utc"]]
    keys = pd.MultiIndex.from_arrays(
        [
            design["satellite"].astype(str),
            design["info_storm_row"].astype(np.int64),
            design["info_target_segment"].astype(np.int64),
        ]
    )
    window = limits.reindex(keys)
    issue = pd.DatetimeIndex(design["t0_utc"])
    begin = np.asarray((pd.DatetimeIndex(window["start_utc"]) - issue) / pd.Timedelta(1, unit="s"))
    stop = np.asarray((pd.DatetimeIndex(window["end_utc"]) - issue) / pd.Timedelta(1, unit="s"))
    observed = design["info_target_density"].to_numpy(dtype=np.float64)
    truth = design[TARGET].to_numpy(dtype=np.float64)
    altitude = 1000.0 * design["geo_altitude_km"].to_numpy(dtype=np.float64)
    horizon = 60.0 * horizon_min
    rows = []
    issues = design.groupby(["satellite", "info_storm_row", "t0_utc"]).indices
    for index in issues.values():
        row: dict[str, object] = {
            "satellite": str(design["satellite"].iloc[index[0]]),
            GROUP: int(design[GROUP].iloc[index[0]]),
            "t0_utc": design["t0_utc"].iloc[index[0]],
            "passes": len(index),
        }
        for name in models:
            believed = observed[index] * np.exp(predictions[name].to_numpy()[index] - truth[index])
            error = observed[index] - believed
            ok = np.isfinite(error)
            row[name] = (
                along_track_error(
                    error[ok],
                    begin[index][ok],
                    (stop - begin)[index][ok],
                    horizon,
                    ballistic_coefficient=ballistic_coefficient,
                    speed_m_s=circular_speed(float(altitude[index].mean())),
                )
                if ok.all()
                else np.nan
            )
        rows.append(row)
    return pd.DataFrame(rows)


def orbit_effect(
    design: pd.DataFrame,
    predictions: pd.DataFrame,
    passes: pd.DataFrame,
    config: ExperimentConfig,
    *,
    models: Sequence[str] = ("B0", "B1", "B3", "M"),
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """RMS and 95th percentile of the shift per model and object, and the shifts themselves.

    Storms weigh equally. The interval is for the reduction against the reference model and
    comes from resampling storms.
    """
    horizon = config.samples.lead_window_min[1]
    names = [m for m in models if m in predictions.columns]
    shifts = forecast_shifts(design, predictions, passes, names, horizon_min=horizon)
    reference = config.test.reference_model
    rng = np.random.default_rng(config.test.bootstrap_seed)
    rows = []
    for satellite, part in [*shifts.groupby("satellite"), ("both", shifts)]:
        part = part.dropna(subset=names)
        squares = part.assign(**{n: part[n] ** 2 for n in names}).groupby(GROUP)[names].mean()
        if len(squares) < 3:
            continue
        table = squares.to_numpy(dtype=np.float64)
        draws = rng.integers(0, len(table), size=(2_000, len(table)))
        base = names.index(reference)
        for position, name in enumerate(names):
            resampled = 1.0 - np.sqrt(
                table[:, position][draws].mean(axis=1) / table[:, base][draws].mean(axis=1)
            )
            low, high = np.quantile(resampled, [0.025, 0.975])
            rms = float(np.sqrt(table[:, position].mean()))
            row: dict[str, object] = {
                "satellite": satellite,
                "model": name,
                "horizon_h": horizon / 60.0,
                "issue_times": len(part),
                "n_storms": len(table),
                "p95_m_champ": float(part[name].abs().quantile(0.95)),
                "reduction_vs_reference": relative_rmse_reduction(
                    table[:, base], table[:, position], np.ones(len(table))
                ),
                "ci_low": float(low),
                "ci_high": float(high),
            }
            for label, coefficient in BALLISTIC_COEFFICIENTS.items():
                row[f"rms_m {label}"] = rms * coefficient / BALLISTIC_COEFFICIENTS["CHAMP"]
            rows.append(row)
    return pd.DataFrame(rows), shifts


def intervals(
    design: pd.DataFrame, predictions: pd.DataFrame, *, models: Sequence[str]
) -> pd.DataFrame:
    """``statistics.conformal.interval_table`` with the width of M relative to B3."""
    names = [m for m in models if m in predictions.columns]
    table = interval_table(design, predictions, names)
    if "B3" in names:
        base = table[table["model"] == "B3"].set_index("nominal")["mean_width"]
        table["width_vs_B3"] = table["mean_width"] / base.reindex(table["nominal"]).to_numpy() - 1.0
    # A factor on the density is easier to picture than a width in ln units.
    table["density_factor"] = np.exp(0.5 * table["mean_width"])
    return table


__all__ = ["forecast_shifts", "intervals", "orbit_effect"]
