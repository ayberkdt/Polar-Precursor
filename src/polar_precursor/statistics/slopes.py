"""How a gain changes with the conditions of a storm, several conditions at a time.

A gain is one minus the root of a ratio of mean losses. Cut the storms by one condition and any
other that goes with it changes too. Here the ratio may depend on several conditions at once:

    expected loss of the candidate = loss of the reference * exp(b0 + b1 x1 + b2 x2 + ...)

fitted by the equations of a Poisson regression, which ask nothing of the shape of the scatter
(Gourieroux, Monfort and Trognon 1984). Without conditions they give the ratio of the two mean
losses, so the registered number comes out exactly. Intervals resample whole storms.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd


def _fit(x: np.ndarray, ref: np.ndarray, cand: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """Coefficients per row of ``weights``; Newton's method, all resamples at once."""
    beta = np.zeros((len(weights), x.shape[1]))
    for _ in range(100):
        expected = ref * np.exp(beta @ x.T)
        score = (weights * (cand - expected)) @ x
        curvature = np.einsum("rn,ni,nj->rij", weights * expected, x, x, optimize=True)
        # A resample may hold one value of a condition only: its slope then stays where it is.
        size = np.trace(curvature, axis1=1, axis2=2)[:, None, None]
        step = np.linalg.solve(curvature + 1e-10 * size * np.eye(x.shape[1]), score[..., None])
        step = np.clip(step[..., 0], -1.0, 1.0)
        beta += step
        if np.abs(step).max() < 1e-10:
            break
    return beta


def gain_slopes(
    table: pd.DataFrame,
    *,
    reference: str,
    candidate: str,
    conditions: Sequence[str],
    cluster: str,
    n_resamples: int,
    seed: int,
) -> pd.DataFrame:
    """The gain at mean conditions, then its change for one unit more of each, the others held.

    ``table`` has one row per cluster and satellite; a cluster counts once however many it has.
    """
    names, member = np.unique(table[cluster].to_numpy(), return_inverse=True)
    share = 1.0 / np.bincount(member)[member]
    given = table[list(conditions)].to_numpy(dtype=np.float64)
    x = np.column_stack([np.ones(len(given)), given - given.mean(axis=0)])
    ref, cand = (table[name].to_numpy(dtype=np.float64) for name in (reference, candidate))
    draws = np.random.default_rng(seed).integers(0, len(names), size=(n_resamples, len(names)))
    times = np.stack([np.bincount(row, minlength=len(names)) for row in draws])
    beta = _fit(x, ref, cand, np.vstack([np.ones(len(names)), times])[:, member] * share)
    at_mean = np.exp(beta[:, 0] / 2.0)
    changes = [1.0 - at_mean]
    changes += [at_mean - np.exp((beta[:, 0] + beta[:, k]) / 2.0) for k in range(1, x.shape[1])]
    rows = []
    for name, values in zip(["gain at mean conditions", *conditions], changes, strict=True):
        low, high = np.quantile(values[1:], [0.025, 0.975])
        rows.append(
            {
                "condition": name,
                "n_storms": len(names),
                "change": float(values[0]),
                "ci_low": float(low),
                "ci_high": float(high),
            }
        )
    return pd.DataFrame(rows)


__all__ = ["gain_slopes"]
