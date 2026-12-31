"""What the forecast is worth to someone who flies a satellite.

``engineering_table``  this work beside the published thermosphere models on the same passes:
                  density, drag and storm peak, by lead time;
``orbit_effect``  metres along the track after 4.5 hours, from the density error of the forecast;
``intervals``     how wide a statement about the density has to be to hold for a new storm.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.ladder import GROUP, LEAD_BIN, TARGET
from polar_precursor.experiment.benchmark import PUBLISHED, published_forecasts
from polar_precursor.statistics.bootstrap import relative_rmse_reduction
from polar_precursor.statistics.conformal import interval_table
from space_environment.physics.along_track import (
    BALLISTIC_COEFFICIENTS,
    along_track_error,
    circular_speed,
)

#: Beside the published models: what needs no model, the baseline, and the two with polar passes.
COMPARED: tuple[str, ...] = ("B1", "B3", "M", "Mc")
#: A forecast that puts the peak on the right turn of the orbit is off by less than this.
ONE_ORBIT_MIN = 95.0


def with_published(design: pd.DataFrame, predictions: pd.DataFrame) -> pd.DataFrame:
    """The forecasts of a run and those of the published models, with the indices known at t0 as
    they are and recalibrated on the last pass."""
    published, kinds = published_forecasts(design)
    issued = [name for name, kind in kinds.items() if kind == "published"]
    return pd.concat([predictions, published[issued]], axis=1)


def engineering_table(
    design: pd.DataFrame,
    forecasts: pd.DataFrame,
    config: ExperimentConfig,
    *,
    models: Sequence[str] = COMPARED,
) -> pd.DataFrame:
    """One line per forecast and lead time, all on the passes that every forecast covers.

    ``error``  RMSE of ln density.
    ``drag``   RMSE of (forecast / measured - 1). Drag is proportional to density, so this is the
               relative error of the drag acceleration of any satellite on that pass.
    ``peak``   the error of ln density on the highest pass of a storm (ratio to the quiet
               reference), and how far from it the forecast puts its own highest pass.

    All in percent. The satellites of a storm weigh equally, then the storms.
    ``<candidate>_reduces_*`` is what the model with polar passes takes off the error of the line,
    with the interval from resampling storms.
    """
    names = [m for m in models if m in forecasts.columns]
    names += [m for m in forecasts.columns if m not in names and m.split(",")[0] in _LABELS]
    values = forecasts[names].to_numpy(dtype=np.float64)
    ok = np.isfinite(values).all(axis=1) & np.isfinite(design[TARGET].to_numpy(dtype=np.float64))
    rows = design[ok]
    error = values[ok] - rows[TARGET].to_numpy(dtype=np.float64)[:, None]
    facts = pd.DataFrame(
        {
            "satellite": rows["satellite"].astype(str).to_numpy(),
            GROUP: rows[GROUP].to_numpy(),
            "storm": rows["info_storm_row"].to_numpy(),
            "pass": rows["info_target_segment"].to_numpy(),
            "lead": rows[LEAD_BIN].astype(str).to_numpy(),
            "minute": _minutes(rows["target_mid_utc"]),
            "truth": rows[TARGET].to_numpy(dtype=np.float64),
        }
    )
    bins = sorted(facts["lead"].unique(), key=lambda b: float(b.split("-")[0]))
    out: list[dict[str, object]] = []
    for lead in ("all", *bins):
        mine = np.ones(len(facts), dtype=bool) if lead == "all" else (facts["lead"] == lead)
        out += _one_lead(lead, facts[mine].reset_index(drop=True), error[mine], names, config)
    return pd.DataFrame(out)


_LABELS = frozenset(PUBLISHED.values())


def _minutes(times: pd.Series) -> np.ndarray:
    index = pd.DatetimeIndex(times)
    return np.asarray((index - index[0]) / pd.Timedelta(1, unit="min"), dtype=np.float64)


def _one_lead(
    lead: str,
    facts: pd.DataFrame,
    error: np.ndarray,
    names: Sequence[str],
    config: ExperimentConfig,
) -> list[dict[str, object]]:
    columns, test = list(names), config.test
    candidate = test.candidate_model

    def by_storm(table: np.ndarray, satellite: np.ndarray, storm: np.ndarray) -> pd.DataFrame:
        frame = pd.DataFrame(table, columns=columns)
        frame["satellite"], frame[GROUP] = satellite, storm
        return frame.groupby(["satellite", GROUP]).mean().groupby(level=GROUP).mean()

    flights = (facts["satellite"].to_numpy(), facts[GROUP].to_numpy())
    drag = np.expm1(error)
    losses = {"error": by_storm(error**2, *flights), "drag": by_storm(drag**2, *flights)}
    bias = by_storm(drag, *flights).mean()
    # Every pass once: it can be forecast from two times in one lead bin, and from every bin.
    turn = ["satellite", GROUP, "storm", "pass"]
    once = pd.concat([facts, pd.DataFrame(error, columns=columns)], axis=1).groupby(turn)
    seen = once[["truth", "minute", *columns]].mean().reset_index()
    truth, minute = seen["truth"].to_numpy(np.float64), seen["minute"].to_numpy(np.float64)
    told = seen[columns].to_numpy(np.float64)
    owner, peak, late = [], [], []
    for at in seen.groupby(["satellite", GROUP]).indices.values():
        top = at[int(np.argmax(truth[at]))]
        expected = at[np.argmax(told[at] + truth[at][:, None], axis=0)]
        owner.append(at[0])
        peak.append(told[top])
        late.append(np.abs(minute[expected] - minute[top]))
    storms = (seen["satellite"].to_numpy()[owner], seen[GROUP].to_numpy()[owner])
    losses["peak"] = by_storm(np.array(peak) ** 2, *storms)
    peak_bias = by_storm(np.expm1(np.array(peak)), *storms).mean()
    minutes = by_storm(np.array(late), *storms)
    near = by_storm((np.array(late) <= ONE_ORBIT_MIN).astype(np.float64), *storms).mean()
    n = len(losses["error"])
    draws = np.random.default_rng(test.bootstrap_seed).integers(
        0, n, size=(test.bootstrap_resamples, n)
    )
    rows: list[dict[str, object]] = []
    for name in columns:
        row: dict[str, object] = {
            "lead_bin": lead,
            "model": name,
            "rows": len(facts),
            "n_storms": n,
        }
        for what, table in losses.items():
            row[f"{what}_percent"] = 100.0 * float(np.sqrt(table[name].mean()))
        row |= {
            "drag_bias_percent": 100.0 * float(bias[name]),
            "peak_bias_percent": 100.0 * float(peak_bias[name]),
            "peak_off_by_min": float(minutes[name].median()),
            "peak_on_the_right_turn": float(near[name]),
        }
        if candidate in columns:
            for what, table in losses.items():
                found = _taken_off(table[name], table[candidate], draws)
                for end, value in zip(("", "_low", "_high"), found, strict=True):
                    row[f"{candidate}_reduces_{what}{end}"] = value
        rows.append(row)
    return rows


def _taken_off(
    reference: pd.Series, candidate: pd.Series, draws: np.ndarray
) -> tuple[float, float, float]:
    """Relative reduction of the root mean square, and its 95 percent storm interval."""
    if reference.name == candidate.name:
        return 0.0, 0.0, 0.0
    old, new = reference.to_numpy(np.float64), candidate.to_numpy(np.float64)
    with np.errstate(divide="ignore", invalid="ignore"):  # a forecast without any error
        whole = float(1.0 - np.sqrt(new.mean() / old.mean()))
        resampled = 1.0 - np.sqrt(new[draws].mean(axis=1) / old[draws].mean(axis=1))
        low, high = np.quantile(resampled, [0.025, 0.975])
    return whole, float(low), float(high)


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

    Storms weigh equally. The intervals come from resampling storms: of the reduction against the
    reference model, and of what the candidate (with polar passes) takes off each line. Issue times
    at which one of the models has no forecast are left out for all.
    """
    horizon = config.samples.lead_window_min[1]
    names = [m for m in models if m in predictions.columns]
    shifts = forecast_shifts(design, predictions, passes, names, horizon_min=horizon)
    reference, candidate = config.test.reference_model, config.test.candidate_model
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
            if candidate in names:
                found = _taken_off(squares[name], squares[candidate], draws)
                for end, value in zip(("", "_low", "_high"), found, strict=True):
                    row[f"{candidate}_reduces_it{end}"] = value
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


__all__ = [
    "COMPARED",
    "engineering_table",
    "forecast_shifts",
    "intervals",
    "orbit_effect",
    "with_published",
]
