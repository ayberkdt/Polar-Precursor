"""How alike two surprises are, as a function of hours and of degrees between them.

The surprise of a satellite, ``ln(met / expected)``, is taken as the sum of parts that do not
depend on each other:

    everywhere   the whole globe is wrong by the same amount, and that fades with time
    weather      one region is wrong, and that fades with time and distance
    pattern      one region is wrong for longer than the event
    own          error of one satellite, constant in the event
    noise        what is left from arc to arc

    cov(i, j) = everywhere exp(-|dt| / hours_everywhere)
              + (weather exp(-|dt| / hours) + pattern) exp(-angle / degrees)
              + own [same satellite] + noise [same arc]

Exponentials of a time lag and of a great-circle angle are covariances, and so are their products
and sums. The first three parts are what two satellites share; only they can be forecast for
somebody else. Which parts are needed was decided on storms that were open to exploration
(``research/03_measurement_reach/RESULTS.md``), before anything else was looked at.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict, dataclass, fields

import numpy as np

from measurement_reach.places import Event, Places, angle_between
from measurement_value._scimeta import infrastructure, scientific_method, source


@infrastructure("the numbers of the covariance with their names")
@dataclass(frozen=True, slots=True)
class Reach:
    """Variances, and the lengths at which the likeness falls to 1/e. A variance may be zero."""

    everywhere: float = 0.5
    hours_everywhere: float = 50.0
    weather: float = 0.3
    hours: float = 5.0
    degrees: float = 50.0
    pattern: float = 0.1
    own: float = 0.05
    noise: float = 0.05

    def __post_init__(self) -> None:
        for name, value in asdict(self).items():
            least = 0.0 if name in VARIANCES and name != "noise" else np.finfo(float).tiny
            if not (np.isfinite(value) and value >= least):
                raise ValueError(f"{name} cannot be {value}.")

    def shared(self) -> float:
        """Variance of what two satellites share, and a third one wants to know."""
        return self.everywhere + self.weather + self.pattern

    def changed(self, names: Sequence[str], logs: np.ndarray) -> Reach:
        """The same numbers, those in ``names`` replaced by ``exp(logs)``."""
        new = dict(zip(names, (float(v) for v in np.exp(logs)), strict=True))
        return Reach(**{**asdict(self), **new})


VARIANCES = ("everywhere", "weather", "pattern", "own", "noise")
NAMES = tuple(f.name for f in fields(Reach))


@source(
    "REF-GNEITING-2013",
    where="Abstract",
    review="locator_checked",
    relation="background",
    note="completely monotone functions of the great-circle angle, the exponential among them, are "
    "positive definite on spheres of any dimension; only the abstract was read",
)
@scientific_method(
    "measurement_reach.covariance.shared_covariance",
    operation="statistics.covariance.separable",
    summary="What two satellites share: globe, weather and pattern, by lag and angle",
)
def shared_covariance(reach: Reach, a: Places, b: Places) -> np.ndarray:
    """``everywhere e^(-|dt|/Te) + (weather e^(-|dt|/T) + pattern) e^(-angle/L)``."""
    lag = np.abs(a.hours[:, None] - b.hours[None, :])
    near = np.exp(-angle_between(a.direction, b.direction) / reach.degrees)
    local = (reach.weather * np.exp(-lag / reach.hours) + reach.pattern) * near
    return reach.everywhere * np.exp(-lag / reach.hours_everywhere) + local


@infrastructure("adds what belongs to the satellite and to the arc")
def measured_covariance(reach: Reach, places: Places) -> np.ndarray:
    """Covariance of the measurements themselves."""
    same = places.satellite[:, None] == places.satellite[None, :]
    total = shared_covariance(reach, places, places) + reach.own * same
    return total + reach.noise * np.eye(len(places))


@source(
    "REF-RASMUSSEN-WILLIAMS-2006",
    where=None,
    relation="implements",
    note="likelihood of a Gaussian process and its gradient; derived here, the book was not opened",
)
@scientific_method(
    "measurement_reach.covariance.score",
    operation="statistics.likelihood.gaussian",
    summary="Log likelihood of one event, its gradient and the expected information",
    required_claims=[
        {
            "claim_id": "measurement_reach.covariance.score#gradient",
            "proposition": "the gradient is the slope of the log likelihood for each number",
            "scope": {
                "number": {
                    "set": [
                        "everywhere",
                        "hours_everywhere",
                        "weather",
                        "hours",
                        "degrees",
                        "pattern",
                        "own",
                        "noise",
                    ]
                }
            },
            "requirement": {"kind": "code_test"},
        }
    ],
)
def score(
    reach: Reach, event: Event, free: Sequence[str] = NAMES
) -> tuple[float, np.ndarray, np.ndarray]:
    """(log likelihood, gradient, information) for the logarithms of the numbers in ``free``.

    With ``K`` the covariance, ``K_i`` its derivatives and ``a = K^-1 y``: gradient
    ``(a' K_i a - tr(K^-1 K_i)) / 2`` and information ``tr(K^-1 K_i K^-1 K_j) / 2``.
    """
    places, y = event.places, event.value
    n = len(places)
    lag = np.abs(places.hours[:, None] - places.hours[None, :])
    angle = angle_between(places.direction, places.direction)
    near = np.exp(-angle / reach.degrees)
    globe = reach.everywhere * np.exp(-lag / reach.hours_everywhere)
    weather = reach.weather * np.exp(-lag / reach.hours) * near
    pattern = reach.pattern * near
    member = (places.satellite[:, None] == np.unique(places.satellite)[None, :]).astype(np.float64)
    total = globe + weather + pattern + reach.own * (member @ member.T)
    total[np.diag_indices(n)] += reach.noise
    root = np.linalg.cholesky(total)
    inverse = np.linalg.inv(total)
    a = inverse @ y
    value = -0.5 * float(y @ a) - float(np.log(np.diag(root)).sum())
    value -= 0.5 * n * float(np.log(2.0 * np.pi))
    dense = {
        "everywhere": lambda: globe,
        "hours_everywhere": lambda: globe * lag / reach.hours_everywhere,
        "weather": lambda: weather,
        "hours": lambda: weather * lag / reach.hours,
        "degrees": lambda: (weather + pattern) * angle / reach.degrees,
        "pattern": lambda: pattern,
    }
    carried, pulls = [], []  # K^-1 K_i and a' K_i a
    for name in free:
        if name in dense:
            derivative = dense[name]()
            carried.append(inverse @ derivative)
            pulls.append(float(a @ derivative @ a))
        elif name == "own":
            carried.append(reach.own * (inverse @ member) @ member.T)
            pulls.append(reach.own * float(((a @ member) ** 2).sum()))
        elif name == "noise":
            carried.append(reach.noise * inverse)
            pulls.append(reach.noise * float(a @ a))
        else:
            raise ValueError(f"no number of a reach is called {name}.")
    gradient = np.array([0.5 * (p - np.trace(c)) for p, c in zip(pulls, carried, strict=True)])
    information = np.empty((len(free), len(free)))
    for i in range(len(free)):
        for j in range(i, len(free)):
            information[i, j] = information[j, i] = 0.5 * float(np.sum(carried[i] * carried[j].T))
    return value, gradient, information


__all__ = [
    "NAMES",
    "VARIANCES",
    "Reach",
    "measured_covariance",
    "score",
    "shared_covariance",
]
