"""Made events whose reach is known, to see what the analysis finds and how often it errs."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from measurement_reach.covariance import Reach, measured_covariance
from measurement_reach.places import Event
from measurement_reach.value import polar_track, together
from measurement_value._scimeta import infrastructure


@infrastructure("draws events from the covariance itself")
def made_events(
    seed: int,
    reach: Reach,
    *,
    n_events: int = 40,
    hours: float = 48.0,
    satellites: int = 2,
    strength: Callable[[np.ndarray], np.ndarray] | None = None,
) -> list[Event]:
    """Events of satellites over the poles in planes that differ from event to event.

    ``strength`` multiplies everything at a time in the event; a law that the fitted covariance does
    not know, for worlds in which the analysis must notice that something is wrong.
    """
    rng = np.random.default_rng([20270102, seed])
    events = []
    for _ in range(n_events):
        places = together(
            [
                polar_track(
                    float(rng.uniform(0.0, 24.0)),
                    hours,
                    period_h=float(rng.uniform(1.52, 1.58)),
                    phase_deg=float(rng.uniform(0.0, 360.0)),
                    satellite=k,
                )
                for k in range(satellites)
            ]
        )
        root = np.linalg.cholesky(measured_covariance(reach, places))
        value = root @ rng.normal(size=len(places))
        if strength is not None:
            value = value * strength(places.hours)
        events.append(Event(places, value))
    return events


__all__ = ["made_events"]
