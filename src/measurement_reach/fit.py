"""The reach that explains a set of events best, and how well it is known.

Maximum likelihood by Fisher scoring. Events are independent of each other, so the interval comes
from how differently single events pull at the answer, not from the formula that would hold if the
covariance were exactly right.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict, dataclass
from statistics import NormalDist

import numpy as np
import pandas as pd

from measurement_reach.covariance import NAMES, VARIANCES, Reach, score
from measurement_reach.places import Event
from measurement_value._scimeta import infrastructure, scientific_method, source

#: A variance below this share of the mean square of the values is as good as zero.
NEGLIGIBLE = 1e-4


@infrastructure("an estimate with its covariance")
@dataclass(frozen=True, slots=True)
class Fitted:
    reach: Reach
    free: tuple[str, ...]  # the numbers that were fitted; the others stayed at the start
    covariance: np.ndarray  # of the logarithms, in the order of ``free``
    log_likelihood: float
    steps: int
    events: int

    def logs(self) -> np.ndarray:
        return np.log([getattr(self.reach, name) for name in self.free])

    def table(self, confidence_level: float = 0.95) -> pd.DataFrame:
        """One row per fitted number, with an interval that is symmetric in the logarithm."""
        z = NormalDist().inv_cdf(0.5 + confidence_level / 2.0)
        logs, error = self.logs(), np.sqrt(np.diag(self.covariance))
        return pd.DataFrame(
            {
                "name": self.free,
                "value": np.exp(logs),
                "ci_low": np.exp(logs - z * error),
                "ci_high": np.exp(logs + z * error),
            }
        )


@source(
    "REF-MARDIA-MARSHALL-1984",
    where=None,
    relation="background",
    note="maximum likelihood by scoring for the covariance of a spatial process; not opened",
)
@source(
    "REF-WHITE-1982",
    where=None,
    relation="background",
    note="information inverse times spread of the gradients times information inverse; not opened",
)
@scientific_method(
    "measurement_reach.fit.fit_reach",
    operation="statistics.estimation.maximum_likelihood",
    summary="Maximum-likelihood reach over independent events, interval from the events",
    conditions=[
        {
            "id": "A.events_independent",
            "kind": "empirical",
            "description": "Different events say nothing about each other.",
            "checker": None,
        }
    ],
)
def fit_reach(
    events: Sequence[Event],
    start: Reach | None = None,
    *,
    free: Sequence[str] = NAMES,
    max_steps: int = 200,
    tolerance: float = 1e-3,
) -> Fitted:
    """Fit the numbers in ``free`` to the events together; the others keep the values of ``start``.

    A step is halved until the likelihood does not fall, and no logarithm moves by more than one in
    a step. A variance that falls below ``NEGLIGIBLE`` of the mean square is set to zero and no
    longer fitted; the noise stays at that value, because a covariance needs some. Raises when the
    numbers have not settled after ``max_steps``.
    """
    if len(events) < 3:
        raise ValueError("at least three events are needed for an interval.")
    reach, names = start or Reach(), list(free)
    if any(getattr(reach, name) <= 0.0 for name in names):
        raise ValueError("a number that is fitted cannot start at zero.")
    squares = sum(float(event.value @ event.value) for event in events)
    least = NEGLIGIBLE * squares / sum(len(event.value) for event in events)

    def total(at: Reach) -> tuple[float, np.ndarray, np.ndarray]:
        parts = [score(at, event, names) for event in events]
        return (
            sum(p[0] for p in parts),
            np.array([p[1] for p in parts]),
            np.sum([p[2] for p in parts], axis=0),
        )

    value, pulls, information = total(reach)
    taken = 0
    while True:
        if taken == max_steps:
            raise RuntimeError(f"the reach has not settled after {max_steps} steps: {reach}.")
        move = np.linalg.solve(information, pulls.sum(axis=0))
        move /= max(1.0, float(np.abs(move).max()))
        logs = np.log([getattr(reach, name) for name in names])
        while True:
            try:
                there = reach.changed(names, logs + move)
                found = total(there)
                if found[0] >= value - 1e-9 * abs(value):
                    break
            except (np.linalg.LinAlgError, ValueError):
                pass
            move = move / 2.0
            if float(np.abs(move).max()) < 1e-10:
                raise RuntimeError("the likelihood does not rise in any direction; check the data.")
        reach, (value, pulls, information) = there, found
        taken += 1
        gone = [n for n in names if n in VARIANCES and getattr(reach, n) < least]
        if gone:
            smallest = {n: least if n == "noise" else 0.0 for n in gone}
            reach = Reach(**{**asdict(reach), **smallest})
            names = [n for n in names if n not in gone]
            value, pulls, information = total(reach)
        elif float(np.abs(move).max()) < tolerance:
            break
    inverse = np.linalg.inv(information)
    n = len(events)
    covariance = inverse @ (pulls.T @ pulls) @ inverse * n / (n - 1.0)
    return Fitted(reach, tuple(names), covariance, value, taken, n)


@scientific_method(
    "measurement_reach.fit.ratio",
    operation="statistics.comparison.ratio",
    summary="Ratio of one number between two independent sets of events, with an interval",
)
def ratio(
    above: Fitted, below: Fitted, name: str, confidence_level: float = 0.95
) -> tuple[float, float, float]:
    """(ratio, low, high) of ``name``; the two fits must not share events."""
    i, k = above.free.index(name), below.free.index(name)
    z = NormalDist().inv_cdf(0.5 + confidence_level / 2.0)
    middle = above.logs()[i] - below.logs()[k]
    error = float(np.sqrt(above.covariance[i, i] + below.covariance[k, k]))
    low, mid, high = np.exp([middle - z * error, middle, middle + z * error])
    return float(mid), float(low), float(high)


__all__ = ["Fitted", "fit_reach", "ratio"]
