"""What a smaller error is worth to somebody who must not exceed a limit.

Whoever flies through an atmosphere on purpose aims at a density below the one that the vehicle
survives. How far below depends on the surprises: with forecast errors ``e = ln(met / forecast)``
the forecast has to be held at ``limit * exp(-q)``, where ``q`` is the error that only a share
``risk`` of the passes exceeds. What is then flown, on average, is ``exp(-q) * mean(exp(e))`` of the
limit, and the energy that drag takes per pass is proportional to it. A better forecast lowers
``q``, so the same braking needs fewer passes at the same risk.

Assumed, and to be said with every number: the altitude can be trimmed before each pass and at no
cost, the limit is a density (for heating it is density times the cube of the speed, which hardly
changes from pass to pass), and the errors of the future are like those of the past.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from measurement_value._scimeta import infrastructure, scientific_method
from polar_precursor.design.ladder import GROUP, TARGET


@infrastructure("three numbers with their names")
@dataclass(frozen=True, slots=True)
class Margin:
    surprise: float  # met / forecast that only a share ``risk`` of the passes exceeds
    flown: float  # mean density flown as a share of the limit
    exceeded: float  # share of passes above the limit when aiming with this margin


@infrastructure("checks the two arrays")
def _errors(error: np.ndarray, weight: np.ndarray | None) -> tuple[np.ndarray, np.ndarray]:
    e = np.asarray(error, dtype=np.float64)
    w = np.ones_like(e) if weight is None else np.asarray(weight, dtype=np.float64)
    ok = np.isfinite(e) & (w > 0.0)
    if ok.sum() < 2:
        raise ValueError("at least two errors are needed.")
    return e[ok], w[ok] / w[ok].sum()


@scientific_method(
    "measurement_value.margins.margin",
    operation="risk.margin.density",
    summary="Density that may be aimed at when the limit may be exceeded with a given probability",
    conditions=[
        {
            "id": "A.free_trim",
            "kind": "intended_use",
            "description": "The altitude can be trimmed before every pass and at no cost.",
            "checker": None,
        },
        {
            "id": "A.stationary_errors",
            "kind": "empirical",
            "description": "Errors to come are distributed like the errors that were seen.",
            "checker": None,
        },
    ],
)
def margin(error: np.ndarray, risk: float, weight: np.ndarray | None = None) -> Margin:
    """Margin and flown density, from errors ``ln(met / forecast)`` and the accepted ``risk``.

    The quantile is the smallest error that at most a share ``risk`` of the weight exceeds.
    """
    if not 0.0 < risk < 1.0:
        raise ValueError("risk must lie between 0 and 1.")
    e, w = _errors(error, weight)
    order = np.argsort(e, kind="stable")
    above = 1.0 - np.cumsum(w[order])  # weight strictly above each error
    q = float(e[order][np.argmax(above <= risk + 1e-12)])
    flown = float(np.exp(-q) * np.sum(w * np.exp(e)))
    return Margin(float(np.exp(q)), flown, float(w[e > q].sum()))


@scientific_method(
    "measurement_value.margins.passes_saved",
    operation="risk.margin.passes",
    summary="Share of braking passes that a better forecast saves at equal risk",
)
def passes_saved(
    design: pd.DataFrame,
    predictions: pd.DataFrame,
    reference: str,
    candidate: str,
    *,
    risk: float,
    resamples: int = 2000,
    seed: int = 20270101,
    confidence_level: float = 0.95,
) -> dict[str, float]:
    """``1 - flown(reference) / flown(candidate)``, blocks weighted equally.

    Both models have the same passes. Positive: the candidate brakes with fewer passes.
    """
    both = predictions[[reference, candidate]].notna().all(axis=1).to_numpy()
    y = design[TARGET].to_numpy(dtype=np.float64)[both]
    block = design[GROUP].to_numpy()[both]
    labels, member, count = np.unique(block, return_inverse=True, return_counts=True)
    errors = {name: y - predictions[name].to_numpy()[both] for name in (reference, candidate)}

    def saved(times_drawn: np.ndarray) -> float:
        weight = (times_drawn / count)[member]
        flown = [margin(errors[name], risk, weight).flown for name in (reference, candidate)]
        return 1.0 - flown[0] / flown[1]

    rng = np.random.default_rng(seed)
    n = len(labels)
    draws = [saved(np.bincount(rng.integers(0, n, n), minlength=n)) for _ in range(resamples)]
    tail = (1.0 - confidence_level) / 2.0
    low, high = np.quantile(draws, [tail, 1.0 - tail])
    return {
        "risk": risk,
        "passes_saved": saved(np.ones(n)),
        "ci_low": float(low),
        "ci_high": float(high),
        "surprise_reference": margin(errors[reference], risk, (1.0 / count)[member]).surprise,
        "surprise_candidate": margin(errors[candidate], risk, (1.0 / count)[member]).surprise,
        "rows": float(both.sum()),
        "blocks": float(n),
    }


__all__ = ["Margin", "margin", "passes_saved"]
