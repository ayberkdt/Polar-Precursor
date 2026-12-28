"""What the storms look like before any model: band curves and one storm in detail.

``epoch_curves``   mean storm response of the polar cap, the mid latitudes and the low latitudes
                   against the hours since the storm began, from the table of passes;
``example_storm``  the forecasts of one storm beside what was measured, for a figure.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

from polar_precursor.design.ladder import GROUP, INTENSITY, TARGET

EPOCHS: dict[str, str] = {
    "onset_utc": "main phase onset",
    "min_symh_utc": "minimum SYM-H",
    "disturbance_utc": "arrival of the disturbance",
}


def epoch_curves(
    passes: pd.DataFrame,
    storms: pd.DataFrame,
    *,
    epoch: str = "onset_utc",
    edges_h: Sequence[float] = tuple(np.arange(-12.0, 48.1, 1.5)),
    n_resamples: int = 1_000,
    seed: int = 20270207,
) -> pd.DataFrame:
    """Mean ``ln(rho / rho_ref)`` above the pre-storm level per band and time bin.

    The level is the mean of the passes that ended before the disturbance arrived, whatever the
    epoch, so that curves around different epochs share their zero. Orbit directions are levelled
    separately: day and night sides differ by a constant that is not the storm. Every storm and
    satellite counts once per bin whatever its number of passes; the interval resamples clusters.
    """
    zero = pd.to_datetime(storms[epoch], utc=True)
    good = passes[passes["complete"].to_numpy(dtype=bool) & passes["target_mean"].notna()].copy()
    good["epoch"] = zero.reindex(good["storm_row"]).to_numpy()
    arrival = pd.to_datetime(storms["disturbance_utc"], utc=True)
    good["arrival"] = arrival.reindex(good["storm_row"]).to_numpy()
    good = good[good["epoch"].notna()]
    good["hour"] = np.asarray(
        (pd.DatetimeIndex(good["mid_utc"]) - pd.DatetimeIndex(good["epoch"]))
        / pd.Timedelta(1, unit="h"),
        dtype=np.float64,
    )
    side = good["hemisphere"].where(good["band"] != "low", good["direction"])
    keys = [good["satellite"].astype(str), good["storm_row"], good["band"], side.astype(str)]
    quiet = np.asarray(pd.DatetimeIndex(good["end_utc"]) <= pd.DatetimeIndex(good["arrival"]))
    good["value"] = good["target_mean"] - good["target_mean"].where(quiet).groupby(keys).transform(
        "mean"
    )
    edges = np.asarray(edges_h, dtype=np.float64)
    good = good[(good["hour"] >= edges[0]) & (good["hour"] < edges[-1])]
    good = good[good["value"].notna()]
    good["bin"] = np.digitize(good["hour"], edges) - 1
    cell = good.groupby(["band", "group", good["satellite"].astype(str), "storm_row", "bin"])[
        "value"
    ].mean()
    per_cluster = cell.groupby(level=["band", "group", "bin"]).mean()
    rng = np.random.default_rng(seed)
    rows = []
    for band in ("polar", "mid", "low"):
        if band not in per_cluster.index.get_level_values("band"):
            continue
        table = per_cluster.loc[band].unstack("bin").reindex(columns=range(len(edges) - 1))
        values = table.to_numpy(dtype=np.float64)
        draws = rng.integers(0, len(values), size=(n_resamples, len(values)))
        with np.errstate(invalid="ignore"):
            count = np.isfinite(values)
            filled = np.where(count, values, 0.0)
            means = filled[draws].sum(axis=1) / np.maximum(count[draws].sum(axis=1), 1)
        low, high = np.quantile(means, [0.025, 0.975], axis=0)
        n = count.sum(axis=0)
        for k in range(len(edges) - 1):
            if n[k] < 3:
                continue
            rows.append(
                {
                    "epoch": EPOCHS[epoch],
                    "band": band,
                    "hour": 0.5 * (edges[k] + edges[k + 1]),
                    "mean": float(filled[:, k].sum() / n[k]),
                    "ci_low": float(low[k]),
                    "ci_high": float(high[k]),
                    "n_storms": int(n[k]),
                }
            )
    return pd.DataFrame(rows)


def arrival_hours(curves: pd.DataFrame) -> pd.DataFrame:
    """Per band: the first bin whose interval lies above zero for two bins, and the peak."""
    rows = []
    for band, part in curves.groupby("band", sort=False):
        after = part[part["hour"] >= 0.0].reset_index(drop=True)
        above = (after["ci_low"] > 0.0).to_numpy()
        two = np.where(above[:-1] & above[1:])[0]
        hour = after["hour"].to_numpy(dtype=np.float64)
        mean = after["mean"].to_numpy(dtype=np.float64)
        rows.append(
            {
                "band": band,
                "arrival_h": float(hour[two[0]]) if len(two) else np.nan,
                "peak_h": float(hour[int(np.argmax(mean))]) if len(mean) else np.nan,
                "peak": float(mean.max()) if len(mean) else np.nan,
            }
        )
    return pd.DataFrame(rows)


def pick_example(design: pd.DataFrame, per_storm: pd.DataFrame) -> tuple[int, str]:
    """The cluster and satellite to show: a severe or extreme storm with the most rows whose gain
    is the one closest to the median of such storms. The rule is fixed so that the figure cannot
    be the storm that looks best."""
    strong = per_storm[per_storm[INTENSITY].isin(["severe", "extreme"])]
    pool = strong if len(strong) >= 3 else per_storm
    gain = 1.0 - (pool["M"] / pool["B3"]) ** 0.5
    distance = np.abs(gain - gain.median()).to_numpy(dtype=np.float64)
    cluster = int(np.asarray(pool.index)[np.nanargmin(distance)])
    counts = design[design[GROUP] == cluster]["satellite"].astype(str).value_counts()
    return cluster, str(counts.index[0])


def example_storm(
    design: pd.DataFrame,
    predictions: pd.DataFrame,
    per_storm: pd.DataFrame,
    *,
    lead_min: tuple[float, float] = (105.0, 195.0),
    models: Sequence[str] = ("B1", "B3", "M"),
) -> pd.DataFrame:
    """One line per target pass: measured value and the forecast issued 1.75 to 3.25 h before."""
    cluster, satellite = pick_example(design, per_storm)
    member = (
        (design[GROUP] == cluster)
        & (design["satellite"].astype(str) == satellite)
        & design["lead_time_min"].between(*lead_min)
    ).to_numpy()
    names = [m for m in models if m in predictions.columns]
    part = design.loc[member, ["target_mid_utc", "target_direction", "lead_time_min", TARGET]]
    part = pd.concat([part, predictions.loc[member, names]], axis=1)
    middle = 0.5 * (lead_min[0] + lead_min[1])
    part = part.assign(far=(part["lead_time_min"] - middle).abs()).sort_values(
        ["target_mid_utc", "far"]
    )
    part = part.drop_duplicates("target_mid_utc").drop(columns="far")
    extra = [c for c in ("info_target_reference", "drv_em_mv_m") if c in design.columns]
    part = part.join(design.loc[member, extra])
    return part.assign(cluster=cluster, satellite=satellite).reset_index(drop=True)


__all__ = ["EPOCHS", "arrival_hours", "epoch_curves", "example_storm", "pick_example"]
