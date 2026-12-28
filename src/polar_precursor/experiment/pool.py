"""The primary pool of the main analysis, rule by rule (pre-registration items 1, 3, 14, D).

The pool is chosen from the catalogue, the coverage table and the driver coverage of the rows. No
score and no target value enters, so the counts can be looked at, and sent to the advisor, before
the confirmatory run. ``select_pool`` returns the rows that stay and a funnel that says what each
rule removed.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.ladder import GROUP, INTENSITY
from polar_precursor.design.matrix import INTENSITY_ORDER
from polar_precursor.experiment.dataset import PRE_HOURS

DRIVER_FRACTION = "drv_em_valid_6h"
PAIR = ["satellite", GROUP]


@dataclass(frozen=True, slots=True)
class Pool:
    design: pd.DataFrame  # rows of the primary test
    without_drivers: pd.DataFrame  # rows that only item 14 removed: the secondary analysis
    funnel: pd.DataFrame

    @property
    def n_clusters(self) -> int:
        return int(self.design[GROUP].nunique())


def pair_coverage(coverage: pd.DataFrame) -> pd.DataFrame:
    """Days found and needed per satellite x cluster, summed over the storms of the cluster.

    ``disturbance`` is the first one of the cluster; the coverage table holds the start of the
    window, ``PRE_HOURS`` earlier.
    """
    missing = {*PAIR, "days_found", "days_needed", "start"} - set(coverage.columns)
    if missing:
        raise ValueError(f"coverage lacks columns {sorted(missing)}.")
    table = coverage.groupby(PAIR).agg(
        start=("start", "min"),
        days_found=("days_found", "sum"),
        days_needed=("days_needed", "sum"),
    )
    table["day_fraction"] = table["days_found"] / table["days_needed"]
    first = pd.to_datetime(table["start"], utc=True) + pd.Timedelta(PRE_HOURS, unit="h")
    table["disturbance"] = first
    table["year"] = first.dt.year
    return table


def _count(rule: str, design: pd.DataFrame) -> dict[str, object]:
    satellites = design.groupby(GROUP)["satellite"].nunique()
    classes = design.groupby(GROUP)[INTENSITY].first().value_counts()
    out: dict[str, object] = {
        "rule": rule,
        "clusters": int(satellites.size),
        "two_satellites": int((satellites == 2).sum()),
        "rows": int(len(design)),
    }
    out.update({name: int(classes.get(name, 0)) for name in INTENSITY_ORDER})
    return out


def select_pool(design: pd.DataFrame, coverage: pd.DataFrame, config: ExperimentConfig) -> Pool:
    """Apply the pool rules in the order of the pre-registration."""
    rules = config.pool
    if rules.min_class not in INTENSITY_ORDER:
        raise ValueError(f"unknown storm class {rules.min_class!r}.")
    wanted = set(INTENSITY_ORDER[INTENSITY_ORDER.index(rules.min_class) :])
    pairs = pair_coverage(coverage)
    funnel = [_count("all clusters with samples", design)]

    def keep(rule: str, frame: pd.DataFrame, mask: np.ndarray) -> pd.DataFrame:
        kept = frame[mask].reset_index(drop=True)
        funnel.append(_count(rule, kept))
        return kept

    out = keep(
        f"cluster class at least {rules.min_class}",
        design,
        design[INTENSITY].isin(wanted).to_numpy(),
    )
    keys = pd.MultiIndex.from_frame(out[PAIR])
    first = pd.DatetimeIndex(pd.to_datetime(pairs["disturbance"].reindex(keys), utc=True))
    begins = pd.Timestamp(config.storms.period_start, tz="UTC")
    ends = pd.Timestamp(config.storms.period_end, tz="UTC") + pd.Timedelta(1, unit="D")
    out = keep(
        f"from {config.storms.period_start} to {config.storms.period_end}",
        out,
        np.asarray((first >= begins) & (first < ends)),
    )
    if rules.excluded_years:
        keys = pd.MultiIndex.from_frame(out[PAIR])
        year = pairs["year"].reindex(keys).to_numpy()
        satellite = out["satellite"].astype(str).to_numpy()
        drop = np.zeros(len(out), dtype=bool)
        for name, (from_year, to_year) in rules.excluded_years.items():
            drop |= (satellite == name) & (year >= from_year) & (year <= to_year)
        label = ", ".join(f"{n} {a}-{b}" for n, (a, b) in rules.excluded_years.items())
        out = keep(f"without {label}", out, ~drop)
    keys = pd.MultiIndex.from_frame(out[PAIR])
    fraction = pairs["day_fraction"].reindex(keys).to_numpy(dtype=np.float64)
    out = keep(
        f"days found at least {100 * rules.min_day_fraction:g}%",
        out,
        fraction >= rules.min_day_fraction,
    )
    if DRIVER_FRACTION not in out.columns:
        raise ValueError(f"design lacks {DRIVER_FRACTION!r}; build it with drivers.")
    share = np.nan_to_num(out[DRIVER_FRACTION].to_numpy(dtype=np.float64), nan=0.0)
    driven = share >= rules.min_driver_fraction
    without = out[~driven].reset_index(drop=True)
    out = keep(f"L1 drivers in {100 * rules.min_driver_fraction:g}% of the last 6 h", out, driven)
    if rules.min_rows > 1:
        size = out.groupby(PAIR)[GROUP].transform("size").to_numpy()
        out = keep(f"at least {rules.min_rows} rows per satellite", out, size >= rules.min_rows)
    return Pool(out, without, pd.DataFrame(funnel))


def driver_coverage_table(
    design: pd.DataFrame, thresholds: tuple[float, ...] = (0.25, 0.5, 0.75, 0.9)
) -> pd.DataFrame:
    """What item 14 would cost at other thresholds: rows and clusters that stay."""
    share = np.nan_to_num(design[DRIVER_FRACTION].to_numpy(dtype=np.float64), nan=0.0)
    rows = []
    for threshold in thresholds:
        kept = design[share >= threshold]
        per_pair = kept.groupby(PAIR).size()
        rows.append(
            {
                "min_driver_fraction": threshold,
                "rows": int(len(kept)),
                "share_of_rows": float(len(kept) / max(len(design), 1)),
                "clusters": int(kept[GROUP].nunique()),
                "pairs_below_100_rows": int((per_pair < 100).sum()),
            }
        )
    return pd.DataFrame(rows)


__all__ = ["DRIVER_FRACTION", "Pool", "driver_coverage_table", "pair_coverage", "select_pool"]
