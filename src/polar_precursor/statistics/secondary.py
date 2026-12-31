"""Secondary and exploratory comparisons (main plan "Çoklu test", "Ayrıştırmalar").

The primary test is one number (M vs B3, lead times pooled). Everything here
is secondary: the same cluster bootstrap applied per lead-time bin with Holm
correction, the other hypotheses (H4: B3 vs D) and the two controls (M vs B3t,
M vs B3k), and the per-class distribution of the paired loss difference that
the gate report asks for. One-sided bootstrap p-values are the fraction of
resamples in which the candidate does not beat the reference.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from polar_precursor.design.ladder import GROUP, INTENSITY, LEAD_BIN, TARGET
from polar_precursor.metrics.scores import per_storm_losses
from polar_precursor.statistics.bootstrap import (
    BootstrapResult,
    cluster_bootstrap,
    relative_rmse_reduction,
)

PAIRS_SECONDARY: tuple[tuple[str, str, str], ...] = (
    ("B3", "M", "H1 primary: polar passes added"),
    ("D", "B3", "H4: own history added to drivers"),
    ("B3t", "M", "control: polar vs mid-latitude freshness (before the pass)"),
    ("B3t2", "M", "control: polar vs mid-latitude freshness (after the pass)"),
    ("B3k", "M", "control: polar vs oracle drivers"),
    ("B3m", "M", "control: polar block vs as many mid-latitude values"),
    ("B3m", "Mm", "control: polar block on top of the mid-latitude values"),
    ("B3c", "Mc", "control: polar block on top of six hours of low and middle latitudes (H1b)"),
    ("Db", "B3", "H4 with a fair opponent: drivers that know the pre-storm level"),
    ("B1", "B2", "ladder: autoregression over persistence"),
    ("B2", "B3", "ladder: drivers over own history"),
)


@dataclass(frozen=True, slots=True)
class PairResult:
    reference: str
    candidate: str
    label: str
    subset: str
    bootstrap: BootstrapResult

    def row(self) -> dict[str, object]:
        b = self.bootstrap
        return {
            "reference": self.reference,
            "candidate": self.candidate,
            "label": self.label,
            "subset": self.subset,
            "rows": b.rows,
            "n_storms": b.n_storms,
            "relative_rmse_reduction": b.relative_rmse_reduction,
            "ci_low": b.ci_low,
            "ci_high": b.ci_high,
            "mean_loss_difference": b.mean_loss_difference,
            "fraction_storms_improved": b.fraction_storms_improved,
            "p_one_sided": b.p_one_sided,
        }


def compare_pair(
    per_storm: pd.DataFrame,
    reference: str,
    candidate: str,
    *,
    label: str = "",
    subset: str = "all",
    n_resamples: int,
    seed: int,
    confidence_level: float = 0.95,
    weight: str = "equal",
) -> PairResult:
    bootstrap = cluster_bootstrap(
        per_storm,
        reference=reference,
        candidate=candidate,
        n_resamples=n_resamples,
        seed=seed,
        confidence_level=confidence_level,
        weight=weight,
    )
    return PairResult(reference, candidate, label, subset, bootstrap)


def comparison_table(
    per_storm: pd.DataFrame,
    *,
    pairs: Sequence[tuple[str, str, str]] = PAIRS_SECONDARY,
    n_resamples: int,
    seed: int,
    confidence_level: float = 0.95,
    weight: str = "equal",
) -> pd.DataFrame:
    """One row per (reference, candidate) pair present in ``per_storm``."""
    rows = []
    for reference, candidate, label in pairs:
        if reference not in per_storm.columns or candidate not in per_storm.columns:
            continue
        rows.append(
            compare_pair(
                per_storm,
                reference,
                candidate,
                label=label,
                n_resamples=n_resamples,
                seed=seed,
                confidence_level=confidence_level,
                weight=weight,
            ).row()
        )
    return pd.DataFrame(rows)


def holm_adjust(p_values: Sequence[float] | np.ndarray) -> np.ndarray:
    """Holm step-down adjusted p-values (monotone, capped at 1)."""
    p = np.asarray(p_values, dtype=np.float64)
    m = len(p)
    if m == 0:
        return p
    order = np.argsort(p)
    adjusted = np.empty(m)
    running = 0.0
    for rank, index in enumerate(order):
        value = min(1.0, (m - rank) * p[index])
        running = max(running, value)
        adjusted[index] = running
    return adjusted


def _by_time(level: str) -> tuple[float, str]:
    """Sorts bins such as ``60-105`` by their lower edge and any other label by its letters."""
    try:
        return float(level.split("-")[0]), level
    except ValueError:
        return float("inf"), level


def per_storm_losses_by(
    design: pd.DataFrame,
    predictions: pd.DataFrame,
    models: Sequence[str],
    *,
    by: str = LEAD_BIN,
    by_satellite: bool = False,
) -> dict[str, pd.DataFrame]:
    """Per-storm loss tables restricted to each level of ``by`` (e.g. lead-time bin)."""
    tables: dict[str, pd.DataFrame] = {}
    for level in sorted(design[by].astype(str).unique(), key=_by_time):
        member = (design[by].astype(str) == level).to_numpy()
        subset = design[member].reset_index(drop=True)
        subset_predictions = predictions[member].reset_index(drop=True)
        tables[level] = per_storm_losses(
            subset, subset_predictions, models, by_satellite=by_satellite
        )
    return tables


def lead_bin_tests(
    design: pd.DataFrame,
    predictions: pd.DataFrame,
    *,
    reference: str,
    candidate: str,
    n_resamples: int,
    seed: int,
    confidence_level: float = 0.95,
    weight: str = "equal",
    alpha: float = 0.05,
    by_satellite: bool = False,
) -> pd.DataFrame:
    """Primary comparison per lead-time bin with Holm-adjusted one-sided p-values."""
    rows = []
    for level, table in per_storm_losses_by(
        design, predictions, [reference, candidate], by=LEAD_BIN, by_satellite=by_satellite
    ).items():
        ok = np.isfinite(table[reference]) & np.isfinite(table[candidate])
        if ok.sum() < 2:
            continue
        result = compare_pair(
            table[ok],
            reference,
            candidate,
            subset=level,
            n_resamples=n_resamples,
            seed=seed,
            confidence_level=confidence_level,
            weight=weight,
        )
        rows.append(result.row())
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    out = out.rename(columns={"subset": LEAD_BIN, "p_one_sided": "p_raw"})
    out["p_holm"] = holm_adjust(out["p_raw"].to_numpy())
    out["significant_holm"] = out["p_holm"] <= alpha
    return out.drop(columns=["label"])


def satellite_tests(
    losses: pd.DataFrame,
    *,
    reference: str,
    candidate: str,
    n_resamples: int,
    seed: int,
    confidence_level: float = 0.95,
) -> pd.DataFrame:
    """The primary comparison on each satellite alone (``metrics.satellite_losses``).

    Two satellites at different heights with models of their own: the second is the nearest
    thing to a replication that the data offer.
    """
    rows = []
    for satellite, table in losses.groupby(level="satellite"):
        ok = np.isfinite(table[reference]) & np.isfinite(table[candidate])
        if ok.sum() < 2:
            continue
        rows.append(
            compare_pair(
                table[ok],
                reference,
                candidate,
                subset=str(satellite),
                n_resamples=n_resamples,
                seed=seed,
                confidence_level=confidence_level,
            ).row()
        )
    return pd.DataFrame(rows).rename(columns={"subset": "satellite"})


def leave_one_out(
    per_storm: pd.DataFrame, *, reference: str, candidate: str, weight: str = "equal"
) -> pd.Series:
    """The headline number without each storm in turn, indexed by the storm left out.

    Squared errors of a few strong storms can carry a sum over a hundred; the range of this
    series says whether one of them does.
    """
    ok = np.isfinite(per_storm[reference]) & np.isfinite(per_storm[candidate])
    table = per_storm[ok]
    ref = table[reference].to_numpy(dtype=np.float64)
    cand = table[candidate].to_numpy(dtype=np.float64)
    w = np.ones(len(table)) if weight == "equal" else table["n_samples"].to_numpy(dtype=np.float64)
    stays = ~np.eye(len(table), dtype=bool)
    values = [relative_rmse_reduction(ref[row], cand[row], w[row]) for row in stays]
    return pd.Series(values, index=table.index, name="relative_rmse_reduction")


def single_instants(
    design: pd.DataFrame,
    predictions: pd.DataFrame,
    *,
    reference: str,
    candidate: str,
    by_satellite: bool = False,
) -> pd.DataFrame:
    """The headline number without each forecast instant in turn, the largest change first.

    All passes forecast at one instant share their inputs: one odd input spoils them together, and
    a single instant can weigh more than most storms. The models and all other forecasts stay as
    they are; storms have equal weight.
    """
    names, count = [reference, candidate], "rows"
    y = design[TARGET].to_numpy(dtype=np.float64)
    errors = predictions[names].reset_index(drop=True).sub(y, axis=0) ** 2
    table = design[[GROUP, "satellite", "t0_utc"]].reset_index(drop=True).assign(rows=1)
    table = pd.concat([table.astype({"satellite": str}), errors], axis=1)
    table = table[np.isfinite(errors.to_numpy()).all(axis=1)]
    instants = table.groupby([GROUP, "satellite", "t0_utc"], as_index=False).sum()
    # A storm's loss is the mean over its satellites of their mean over rows.
    cell = [GROUP, "satellite"] if by_satellite else [GROUP]
    whole = instants.groupby(cell)[[count, *names]].transform("sum")
    left = whole - instants[[count, *names]]
    before = whole[names].div(whole[count], axis=0)
    after = (
        left[names].div(left[count], axis=0).where(left[count] > 0, before)
    )  # the only one stays
    first = ~instants.duplicated(cell)
    cells = instants[GROUP].map(instants[first].groupby(GROUP).size())
    total = before.div(cells, axis=0)[first].sum()
    moved = (after - before).div(cells, axis=0) + total
    gain = 1.0 - np.sqrt(total[candidate] / total[reference])
    out = instants[[GROUP, "satellite", "t0_utc", count]].copy()
    out["relative_rmse_reduction"] = 1.0 - np.sqrt(moved[candidate] / moved[reference])
    out["change"] = out["relative_rmse_reduction"] - gain
    order = out["change"].abs().sort_values(ascending=False, kind="stable").index
    return out.loc[order].reset_index(drop=True)


def h2_gain_peaks_mid_lead(
    lead_table: pd.DataFrame, *, mid_bins: Sequence[str] = ("105-150", "150-195")
) -> bool:
    """H2: the gain is highest in the 105-195 minute bins (descriptive, not a test)."""
    if lead_table.empty or "relative_rmse_reduction" not in lead_table.columns:
        return False
    values = lead_table["relative_rmse_reduction"].to_numpy(dtype=np.float64)
    best = lead_table[LEAD_BIN].to_numpy()[int(np.argmax(values))]
    return str(best) in set(mid_bins)


def severity_trend(
    per_storm: pd.DataFrame,
    severity: pd.Series,
    *,
    reference: str,
    candidate: str,
    n_permutations: int,
    seed: int,
) -> pd.DataFrame:
    """H3: does the gain change with storm strength? Rank correlation, two-sided permutation p.

    The difference of squared errors d_s grows with the errors themselves, and a strong storm has
    larger errors of every model. The *relative* gain ``1 - sqrt(MSE_cand / MSE_ref)`` of a storm
    has no such scale; it is the one that answers H3. Both are listed.
    """
    minimum = severity.reindex(per_storm.index).to_numpy(dtype=np.float64)
    ref = per_storm[reference].to_numpy(dtype=np.float64)
    cand = per_storm[candidate].to_numpy(dtype=np.float64)
    with np.errstate(invalid="ignore", divide="ignore"):
        gains = {
            "relative gain of the storm": 1.0 - np.sqrt(cand / ref),
            "difference of squared errors": ref - cand,
        }
    rng = np.random.default_rng(seed)
    rows = []
    for name, gain in gains.items():
        ok = np.isfinite(gain) & np.isfinite(minimum)
        x = pd.Series(-minimum[ok]).rank().to_numpy()
        y = pd.Series(gain[ok]).rank().to_numpy()
        if len(x) < 3 or np.ptp(x) == 0.0 or np.ptp(y) == 0.0:
            continue
        x, y = x - x.mean(), y - y.mean()
        scale = np.sqrt((x @ x) * (y @ y))
        observed = float(x @ y / scale)
        null = np.array([rng.permutation(x) @ y / scale for _ in range(n_permutations)])
        p = (1 + int(np.sum(np.abs(null) >= abs(observed) - 1e-12))) / (n_permutations + 1)
        rows.append(
            {
                "quantity": name,
                "n_storms": len(x),
                "spearman_with_strength": observed,
                "p_two_sided": p,
            }
        )
    return pd.DataFrame(rows)


def loss_difference_by_class(
    per_storm: pd.DataFrame, reference: str, candidate: str
) -> pd.DataFrame:
    """Distribution of d_s = MSE_ref − MSE_cand per storm class (gate report item)."""
    d = (per_storm[reference] - per_storm[candidate]).rename("d")
    frame = pd.DataFrame({"d": d, INTENSITY: per_storm[INTENSITY]})
    frame = frame[np.isfinite(frame["d"])]
    grouped = frame.groupby(INTENSITY)["d"]
    out = pd.DataFrame(
        {
            "n_storms": grouped.size(),
            "mean_d": grouped.mean(),
            "sd_d": grouped.std(ddof=1),
            "median_d": grouped.median(),
            "fraction_improved": grouped.apply(lambda s: float(np.mean(s > 0.0))),
        }
    )
    out.index.name = INTENSITY
    return out.reset_index()


__all__ = [
    "GROUP",
    "PAIRS_SECONDARY",
    "PairResult",
    "compare_pair",
    "comparison_table",
    "h2_gain_peaks_mid_lead",
    "holm_adjust",
    "lead_bin_tests",
    "leave_one_out",
    "loss_difference_by_class",
    "per_storm_losses_by",
    "satellite_tests",
    "severity_trend",
    "single_instants",
]
