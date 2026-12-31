"""When, where and for how late a polar pass helps.

``breakdown``        the gain on subsets of the same out-of-fold rows: storm phase, local time of
                     the target, hemisphere and magnetic local time of the pass, season, strength,
                     altitude.
``latency_curve``    the gain when density data arrive minutes to a day after the measurement.
``cross_satellite``  polar passes of the *other* satellite: the thermosphere without the
                     instrument.
``innovation_lags``  how long after a surprise in the polar cap the surprise shows up near the
                     equator; a lag gives a speed that can be set beside published ones.
``altitude_or_sun``  the gain against the height of the orbit and the solar flux together: over the
                     years both change, and a cut by one is a cut by the other.

No model is refitted per subset in ``breakdown`` and ``altitude_or_sun``: a model trained on one
phase of a storm would be another model. The other three refit, on the registered folds.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.history import lagged_blocks, with_blocks
from polar_precursor.design.ladder import GROUP, INTENSITY, TARGET, Family, ModelSpec, step
from polar_precursor.experiment.benchmark import storm_phases
from polar_precursor.experiment.mechanism import contrast
from polar_precursor.experiment.pipeline import with_needed_terms
from polar_precursor.metrics.scores import per_storm_losses, satellite_losses
from polar_precursor.statistics.bootstrap import cluster_bootstrap
from polar_precursor.statistics.secondary import holm_adjust
from polar_precursor.statistics.slopes import gain_slopes
from polar_precursor.validation.moments import fast_cross_validate

LATENCIES_MIN: tuple[float, ...] = (0.0, 45.0, 90.0, 180.0, 360.0, 720.0, 1440.0)
_LOCAL_TIME = ((3.0, 9.0, "dawn 03-09"), (9.0, 15.0, "noon 09-15"), (15.0, 21.0, "dusk 15-21"))


def _by_satellite(config: ExperimentConfig) -> bool:
    return config.cv.satellite_models == "separate"


def _sector(hours: pd.Series) -> np.ndarray:
    out = np.full(len(hours), "night 21-03", dtype=object)
    values = hours.to_numpy(dtype=np.float64)
    for low, high, name in _LOCAL_TIME:
        out[(values >= low) & (values < high)] = name
    out[~np.isfinite(values)] = ""
    return out


def _season(design: pd.DataFrame) -> np.ndarray:
    """Season of the hemisphere of the issuing pass."""
    day = pd.DatetimeIndex(design["t0_utc"]).dayofyear.to_numpy()
    northern = np.where(
        (day >= 127) & (day <= 218),
        "summer",
        np.where((day <= 36) | (day >= 310), "winter", "equinox"),
    )
    north = design["info_polar_north"].to_numpy(dtype=np.float64) > 0.5
    turned = np.where(
        northern == "summer", "winter", np.where(northern == "winter", "summer", "equinox")
    )
    return np.where(north, northern, turned)


def condition_labels(design: pd.DataFrame, storms: pd.DataFrame) -> dict[str, np.ndarray]:
    """Row labels per question; ``""`` marks a row to which the question does not apply."""
    rows = storms.reindex(design["info_storm_row"].astype(np.int64).to_numpy())
    lowest = pd.DatetimeIndex(pd.to_datetime(rows["min_symh_utc"], utc=True))
    since = np.asarray(
        (pd.DatetimeIndex(design["target_mid_utc"]) - lowest) / pd.Timedelta(1, unit="h"),
        dtype=np.float64,
    )
    clock = np.full(len(design), "", dtype=object)
    for low, high, name in (
        (-np.inf, -6.0, "more than 6 h before minimum SYM-H"),
        (-6.0, 0.0, "last 6 h before the minimum"),
        (0.0, 12.0, "first 12 h after the minimum"),
        (12.0, np.inf, "later recovery"),
    ):
        clock[(since >= low) & (since < high)] = name
    cusp = design["info_polar_cusp"].to_numpy(dtype=np.float64)
    flux = design["drv_f107_prev_day_sfu"] if "drv_f107_prev_day_sfu" in design else None
    labels: dict[str, np.ndarray] = {
        "storm clock": clock,
        "phase of Wang et al. 2026": storm_phases(design, storms),
        "storm class": design[INTENSITY].astype(str).to_numpy(dtype=object),
        "local time of the target": _sector(design["info_target_lst_h"]),
        "hemisphere of the pass": np.where(
            design["info_polar_north"].to_numpy(dtype=np.float64) > 0.5, "north", "south"
        ).astype(object),
        "season at the pass": _season(design).astype(object),
        "magnetic local time of the pass": _sector(design["info_polar_mlt_h"]),
        "pass through the cusp (10-14 MLT)": np.where(
            np.isfinite(cusp), np.where(cusp > 0.0, "yes", "no"), ""
        ).astype(object),
        "satellite": design["satellite"].astype(str).to_numpy(dtype=object),
        "orbit direction of the target": design["target_direction"].astype(str).to_numpy(object),
    }
    if "drv_em_valid_6h" in design:
        share = design["drv_em_valid_6h"].to_numpy(dtype=np.float64)
        labels["L1 coverage of the last 6 h"] = np.where(
            share >= 0.95, "complete", "with gaps"
        ).astype(object)
    if flux is not None:
        values = flux.to_numpy(dtype=np.float64)
        labels["solar flux F10.7"] = np.where(
            values < 100.0, "below 100", np.where(values < 150.0, "100-150", "above 150")
        ).astype(object)
    if "geo_altitude_km" in design:
        height = design["geo_altitude_km"].to_numpy(dtype=np.float64)
        labels["altitude"] = np.where(
            height < 400.0, "below 400 km", np.where(height < 450.0, "400-450 km", "above 450 km")
        ).astype(object)
    return labels


def breakdown(
    design: pd.DataFrame,
    predictions: pd.DataFrame,
    storms: pd.DataFrame,
    config: ExperimentConfig,
    *,
    pairs: Sequence[tuple[str, str]] = (("B3", "M"), ("B3c", "Mc")),
    min_storms: int = 8,
    min_rows: int = 200,
) -> pd.DataFrame:
    """Gain per subset with interval; Holm correction within each question and pair."""
    rows: list[dict[str, object]] = []
    for question, label in condition_labels(design, storms).items():
        for reference, candidate in pairs:
            block: list[dict[str, object]] = []
            for level in sorted(set(label) - {""}):
                member = label == level
                subset = design[member].reset_index(drop=True)
                losses = per_storm_losses(
                    subset,
                    predictions.loc[member, [reference, candidate]].reset_index(drop=True),
                    by_satellite=_by_satellite(config),
                )
                if len(losses) < min_storms or len(subset) < min_rows:
                    continue
                boot = cluster_bootstrap(
                    losses,
                    reference=reference,
                    candidate=candidate,
                    n_resamples=min(config.test.bootstrap_resamples, 4_000),
                    seed=config.test.bootstrap_seed,
                    confidence_level=config.test.confidence_level,
                )
                block.append(
                    {
                        "question": question,
                        "level": level,
                        "baseline": reference,
                        "with_polar": candidate,
                        "rows": len(subset),
                        "n_storms": boot.n_storms,
                        "rmse_baseline": float(np.sqrt(losses[reference].mean())),
                        "relative_rmse_reduction": boot.relative_rmse_reduction,
                        "ci_low": boot.ci_low,
                        "ci_high": boot.ci_high,
                        "p_raw": boot.p_one_sided,
                    }
                )
            if len(block) < 2 and question != "satellite":
                continue
            for row, p in zip(
                block, holm_adjust([float(str(b["p_raw"])) for b in block]), strict=True
            ):
                rows.append({**row, "p_holm": float(p)})
    return pd.DataFrame(rows)


def _gain_rows(
    design: pd.DataFrame,
    specs: Sequence[ModelSpec],
    pairs: Sequence[tuple[str, str]],
    config: ExperimentConfig,
    only: Collection[int] | None = None,
    /,
    **facts: object,
) -> list[dict[str, object]]:
    predictions = fast_cross_validate(design, specs, config).predictions
    losses = per_storm_losses(design, predictions, by_satellite=_by_satellite(config))
    if only is not None:
        losses = losses[losses.index.isin(list(only))]
        if len(losses) < 2:
            return []
    rows: list[dict[str, object]] = []
    for reference, candidate in pairs:
        boot = cluster_bootstrap(
            losses,
            reference=reference,
            candidate=candidate,
            n_resamples=min(config.test.bootstrap_resamples, 4_000),
            seed=config.test.bootstrap_seed,
            confidence_level=config.test.confidence_level,
        )
        rows.append(
            {
                **facts,
                "baseline": reference,
                "candidate": candidate,
                "rows": len(design),
                "n_storms": boot.n_storms,
                "rmse_baseline": float(np.sqrt(losses[reference].mean())),
                "rmse_candidate": float(np.sqrt(losses[candidate].mean())),
                "relative_rmse_reduction": boot.relative_rmse_reduction,
                "ci_low": boot.ci_low,
                "ci_high": boot.ci_high,
            }
        )
    return rows


HEIGHT, FLUX = "geo_altitude_km", "drv_f107_prev_day_sfu"
#: One unit of each condition in ``altitude_or_sun``.
_UNITS = {HEIGHT: ("100 km higher", 100.0), FLUX: ("50 sfu more", 50.0)}


def height_and_flux(design: pd.DataFrame) -> pd.DataFrame:
    """Mean height and solar flux per satellite and storm; empty if the design has neither."""
    if not {HEIGHT, FLUX} <= set(design.columns):
        return pd.DataFrame()
    keys = [design["satellite"].astype(str).rename("satellite"), design[GROUP]]
    return design[[HEIGHT, FLUX]].groupby(keys).mean()


def altitude_or_sun(
    design: pd.DataFrame,
    predictions: pd.DataFrame,
    config: ExperimentConfig,
    *,
    pairs: Sequence[tuple[str, str]] = (("B3", "M"), ("B3c", "Mc")),
    min_storms: int = 10,
) -> pd.DataFrame:
    """Does the gain go with the height of the orbit or with the activity of the sun?

    CHAMP sank while the solar cycle ran down, so on one satellite the two can hardly be told
    apart. Two satellites help twice. In a storm that both saw they flew under the same sun at
    different heights: ``same storms`` compares the two gains there. And over all storms the gain
    may depend on both conditions at once (``statistics.slopes``): ``100 km higher`` is then its
    change at the same solar flux, ``50 sfu more`` that at the same height. The satellites also
    differ in their instrument and local time; the rows ``same satellite`` leave that out.
    """
    where = height_and_flux(design)
    if where.empty:
        return pd.DataFrame()
    names = list(dict.fromkeys(name for pair in pairs for name in pair))
    losses = satellite_losses(design, predictions, names)[names].join(where)
    rows: list[dict[str, object]] = []
    for reference, candidate in pairs:
        found = _same_storms(losses, reference, candidate, config, min_storms)
        found += _slopes(losses, reference, candidate, config, min_storms)
        rows += [{"baseline": reference, "with_polar": candidate, **row} for row in found]
    return pd.DataFrame(rows)


def _same_storms(
    losses: pd.DataFrame, reference: str, candidate: str, config: ExperimentConfig, fewest: int
) -> list[dict[str, object]]:
    satellites = sorted(set(losses.index.get_level_values("satellite")))
    if len(satellites) != 2:
        return []
    first, second = (losses.loc[name] for name in satellites)
    both = first.index.intersection(second.index)
    if len(both) < fewest:
        return []
    gains = [
        (side.loc[both, reference].to_numpy(), side.loc[both, candidate].to_numpy())
        for side in (first, second)
    ]
    test = config.test
    found = contrast(*gains, n_resamples=test.bootstrap_resamples, seed=test.bootstrap_seed)
    return [
        {
            "measure": f"{satellites[0]} minus {satellites[1]}, same storms",
            "n_storms": len(both),
            "change": found["difference"],
            "ci_low": found["ci_low"],
            "ci_high": found["ci_high"],
        }
    ]


def _slopes(
    losses: pd.DataFrame, reference: str, candidate: str, config: ExperimentConfig, fewest: int
) -> list[dict[str, object]]:
    table = losses.reset_index()
    satellites = sorted(table["satellite"].unique())
    if table[GROUP].nunique() < fewest:
        return []
    table = table.assign(**{c: table[c] / unit for c, (_, unit) in _UNITS.items()})
    table["second"] = (table["satellite"] == satellites[-1]).astype(np.float64)
    also: dict[str, list[str]] = {"": []}
    if len(satellites) == 2:
        also[", same satellite"] = ["second"]
    rows: list[dict[str, object]] = []
    for label, held in also.items():
        found = gain_slopes(
            table,
            reference=reference,
            candidate=candidate,
            conditions=[*_UNITS, *held],
            cluster=GROUP,
            n_resamples=config.test.bootstrap_resamples,
            seed=config.test.bootstrap_seed,
        ).set_index("condition")
        for condition, (text, _) in _UNITS.items():
            other = "solar flux" if condition == HEIGHT else "height"
            rows.append({"measure": f"{text}, same {other}{label}", **_facts(found, condition)})
    return rows


def _facts(table: pd.DataFrame, row: str) -> dict[str, object]:
    return {str(name): table.at[row, name] for name in table.columns}


def latency_curve(
    design: pd.DataFrame,
    passes: pd.DataFrame,
    config: ExperimentConfig,
    *,
    latencies_min: Sequence[float] = LATENCIES_MIN,
) -> pd.DataFrame:
    """Gain against the age of the data at t0, for two situations.

    ``all density data``   the satellite's own low latitudes arrive late as well: what a real
                           service would have. The baseline gets worse with the latency too.
    ``polar passes only``  low latitudes in time, polar passes late. At a day the polar block says
                           what the polar cap was like the day before; a gain that survives this
                           is not about the timing of the storm.
    """
    design = with_needed_terms(design, ["Mc"])
    specs = [step(name) for name in ("D", "B3", "M", "B3c", "Mc")]
    pairs = [("B3", "M"), ("B3c", "Mc"), ("D", "M")]
    rows: list[dict[str, object]] = []
    for late in latencies_min:
        for situation in ("all density data", "polar passes only"):
            if late == 0.0 and situation != "all density data":
                continue
            wait: Mapping[str, float] = (
                {"low": late, "polar": late}
                if situation == "all density data"
                else {"low": 0.0, "polar": late}
            )
            blocks = lagged_blocks(
                design,
                passes,
                latency_min=wait,
                inputs_low=config.samples.inputs_low,
                inputs_polar=config.samples.inputs_polar,
            )
            facts = {
                "situation": situation,
                "latency_min": late,
                "median_age_of_polar_pass_h": float(np.nanmedian(blocks["info_newest_polar_h"])),
            }
            rows += _gain_rows(with_blocks(design, blocks), specs, pairs, config, **facts)
    out = pd.DataFrame(rows)
    start = out[out["latency_min"] == 0.0].assign(situation="polar passes only")
    return pd.concat([out, start], ignore_index=True).sort_values(
        ["situation", "baseline", "candidate", "latency_min"], ignore_index=True
    )


def cross_satellite(
    design: pd.DataFrame,
    passes: pd.DataFrame,
    config: ExperimentConfig,
    *,
    max_age_h: float = 3.0,
    only: Collection[int] | None = None,
) -> pd.DataFrame:
    """Own, foreign and both polar blocks on the rows where both satellites delivered.

    A calibration drift of one accelerometer cannot help the forecast for the other. ``Mo`` adds
    the foreign polar passes to the full control ``B3c``, ``Mb`` both; ``Mb`` over ``Mc`` says what
    a second satellite in another local-time plane adds. ``only`` counts these clusters alone.
    """
    design = with_needed_terms(design, ["Mc"])
    satellites = sorted(design["satellite"].astype(str).unique())
    if len(satellites) != 2:
        return pd.DataFrame()
    parts = []
    for satellite in satellites:
        other = next(s for s in satellites if s != satellite)
        part = design[design["satellite"].astype(str) == satellite].reset_index(drop=True)
        blocks = lagged_blocks(
            part,
            passes,
            polar_from=other,
            inputs_low=config.samples.inputs_low,
            inputs_polar=config.samples.inputs_polar,
        )
        names = {
            c: c.replace("polar_", "other_", 1)
            for c in blocks.columns
            if c.startswith("polar_") and "_lag" in c
        }
        part = pd.concat([part, blocks[list(names)].rename(columns=names)], axis=1)
        parts.append(part[(blocks["info_newest_polar_h"] <= max_age_h).to_numpy()])
    both = pd.concat(parts, ignore_index=True)
    if both.empty or both[GROUP].nunique() < config.cv.outer_folds:
        return pd.DataFrame()
    specs = [step(name) for name in ("B3c", "Mc", "Mo", "Mb")]
    pairs = [("B3c", "Mc"), ("B3c", "Mo"), ("B3c", "Mb"), ("Mc", "Mb")]
    rows = _gain_rows(both, specs, pairs, config, only, target_satellite="both")
    for satellite in satellites:
        part = both[both["satellite"].astype(str) == satellite].reset_index(drop=True)
        if part[GROUP].nunique() >= config.cv.outer_folds:
            rows += _gain_rows(part, specs, pairs, config, only, target_satellite=satellite)
    return pd.DataFrame(rows)


# --------------------------------------------------- travel time of a surprise


def _innovation(
    frame: pd.DataFrame, value: str, prefix: str, config: ExperimentConfig
) -> np.ndarray:
    """Out-of-fold residual of ``value`` after the drivers known at that time and geometry."""
    columns = [str(c) for c in frame.columns if str(c).startswith(prefix)]
    if prefix == "drv_":
        columns = [c for c in columns if not c.startswith("drv_oracle_")]
    table = frame[[GROUP, INTENSITY, "satellite", "t0_utc", *columns]].copy()
    table = table.rename(columns={c: "drv_" + c.removeprefix(prefix) for c in columns})
    geometry = [str(c) for c in frame.columns if str(c).startswith("geo_")]
    table[geometry] = frame[geometry]
    table[TARGET] = frame[value].to_numpy(dtype=np.float64)
    ok = np.isfinite(table[TARGET].to_numpy())
    spec = ModelSpec("D", (Family.DRIVERS, Family.GEOMETRY))
    fitted = fast_cross_validate(table[ok].reset_index(drop=True), [spec], config).predictions["D"]
    out = np.full(len(frame), np.nan)
    out[ok] = table.loc[ok, TARGET].to_numpy() - fitted.to_numpy()
    return out


def innovation_lags(
    design: pd.DataFrame,
    config: ExperimentConfig,
    *,
    edges_h: Sequence[float] = tuple(np.arange(-6.0, 12.01, 0.75)),
    n_resamples: int = 1_000,
) -> pd.DataFrame:
    """Correlation of polar and low-latitude surprises against their time difference.

    A surprise is what is left of a pass mean after the drivers known at the time of *that* pass,
    fitted out of fold, minus the storm mean of what is left (so a calibration offset does not
    count). Pairs are formed within a storm and satellite. Positive lags: the polar pass came
    first. If the polar cap leads, the curve peaks at a positive lag; a curve symmetric about zero
    would mean a common cause that the drivers do not carry.

    One satellite meets its two local-time sectors in turn, every half orbit (0.77 h), and that
    alone gives neighbouring bins different values. ``correlation_orbit`` pools a bin with the next
    one, so every value covers a whole orbit; its peak, with a storm-bootstrap interval, is in
    ``attrs`` (``peak_h``, ``peak_low_h``, ``peak_high_h``).
    """
    keys = ["satellite", "info_storm_row"]
    polar = design.drop_duplicates([*keys, "info_polar_segment"]).reset_index(drop=True)
    north = polar["info_polar_north"].to_numpy(dtype=np.float64) > 0.5
    polar["_value"] = np.where(north, polar["polar_north_lag1"], polar["polar_south_lag1"])
    low = design.drop_duplicates([*keys, "info_target_segment"]).reset_index(drop=True)
    low["_value"] = low[TARGET]
    known_later = any(str(c).startswith("drv_oracle_") for c in design.columns)
    prefix = "drv_oracle_" if known_later else "drv_"
    sides = {
        "polar": (polar, _innovation(polar, "_value", "drv_", config), "t0_utc"),
        "low": (low, _innovation(low, "_value", prefix, config), "target_mid_utc"),
    }
    series: dict[str, dict[tuple[int, str, float], tuple[np.ndarray, np.ndarray]]] = {}
    for name, (frame, surprise, clock) in sides.items():
        hours = np.asarray(
            (pd.DatetimeIndex(frame[clock]) - pd.Timestamp("2000-01-01", tz="UTC"))
            / pd.Timedelta(1, unit="h"),
            dtype=np.float64,
        )
        series[name] = {}
        for rows in frame.groupby([GROUP, *keys]).indices.values():
            index = np.asarray(rows, dtype=np.int64)
            keep = index[np.isfinite(surprise[index])]
            if len(keep) > 4:
                first = frame.iloc[index[0]]
                window = (int(first[GROUP]), str(first[keys[0]]), float(first[keys[1]]))
                series[name][window] = (hours[keep], surprise[keep] - surprise[keep].mean())
    edges = np.asarray(edges_h, dtype=np.float64)
    n_bins = len(edges) - 1
    storms = sorted({key[0] for key in series["polar"]} & {key[0] for key in series["low"]})
    where = {storm: i for i, storm in enumerate(storms)}
    sums = np.zeros((len(storms), n_bins, 4))  # xy, xx, yy, n
    for key, (when_p, value_p) in series["polar"].items():
        if key not in series["low"]:
            continue
        when_l, value_l = series["low"][key]
        lag = when_l[None, :] - when_p[:, None]
        cell = np.digitize(lag, edges) - 1
        inside = (cell >= 0) & (cell < n_bins)
        x = np.broadcast_to(value_p[:, None], lag.shape)[inside]
        y = np.broadcast_to(value_l[None, :], lag.shape)[inside]
        for column, values in enumerate((x * y, x * x, y * y, np.ones_like(x))):
            sums[where[key[0]], :, column] += np.bincount(
                cell[inside], weights=values, minlength=n_bins
            )

    def correlation(total: np.ndarray) -> np.ndarray:
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.asarray(total[..., 0] / np.sqrt(total[..., 1] * total[..., 2]))

    rng = np.random.default_rng(config.test.bootstrap_seed)
    draws = rng.integers(0, len(storms), size=(n_resamples, len(storms)))
    totals = sums[draws].sum(axis=1)
    low_ci, high_ci = np.nanquantile(correlation(totals), [0.025, 0.975], axis=0)
    whole = sums.sum(axis=0)
    orbit = correlation(whole[:-1] + whole[1:])
    turns = edges[1:-1]  # a pooled pair of bins is centred on the edge between them
    table = pd.DataFrame(
        {
            "lag_h": 0.5 * (edges[:-1] + edges[1:]),
            "correlation": correlation(whole),
            "ci_low": low_ci,
            "ci_high": high_ci,
            "orbit_lag_h": np.append(turns, np.nan),
            "correlation_orbit": np.append(orbit, np.nan),
            "pairs": whole[..., 3].astype(np.int64),
            "n_storms": len(storms),
        }
    )
    if np.isfinite(orbit).all():
        peaks = turns[np.argmax(correlation(totals[:, :-1] + totals[:, 1:]), axis=1)]
        low, high = np.quantile(peaks, [0.025, 0.975])
        table.attrs |= {
            "peak_h": float(turns[int(np.argmax(orbit))]),
            "peak_low_h": float(low),
            "peak_high_h": float(high),
        }
    return table


def travel_time(lags: pd.DataFrame, *, distance_km: float = 5_300.0) -> dict[str, float]:
    """Lag at which the two surprises agree best, with its interval, and the speeds it allows.

    ``distance_km`` is the arc from 63 to 15 degrees latitude. Published speeds of travelling
    disturbances: 460 to 730 m/s (Bruinsma and Forbes 2007, one event), i.e. two to three hours.
    A speed is given only for a lag above zero; the slowest and the fastest follow from the ends
    of the interval, and are missing when an end is not above zero.
    """

    def speed(hours: float) -> float:
        return distance_km * 1000.0 / (hours * 3600.0) if hours > 0.0 else np.nan

    peak = float(lags.attrs.get("peak_h", np.nan))
    low, high = (float(lags.attrs.get(f"peak_{end}_h", np.nan)) for end in ("low", "high"))
    if not np.isfinite(peak):
        return {"lag_h": np.nan, "lag_ci_low": np.nan, "lag_ci_high": np.nan}
    at = lags.dropna(subset=["orbit_lag_h", "correlation_orbit"])

    def agreement(hours: float) -> float:
        return float(np.interp(hours, at["orbit_lag_h"], at["correlation_orbit"]))

    return {
        "lag_h": peak,
        "lag_ci_low": low,
        "lag_ci_high": high,
        "speed_m_s": speed(peak),
        "slowest_m_s": speed(high),
        "fastest_m_s": speed(low),
        "correlation": agreement(peak),
        "correlation_at_minus_lag": agreement(-peak),
    }


__all__ = [
    "FLUX",
    "HEIGHT",
    "LATENCIES_MIN",
    "altitude_or_sun",
    "breakdown",
    "condition_labels",
    "cross_satellite",
    "height_and_flux",
    "innovation_lags",
    "latency_curve",
    "travel_time",
]
