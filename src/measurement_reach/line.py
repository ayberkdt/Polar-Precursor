"""The questions of the line "the reach of a measurement" (``research/03_measurement_reach``).

1. How much of a surprise is the same over the whole globe, and for how long does that last?
2. Within how many hours and degrees does the rest fade?
3. Is either different in strong storms?
4. Does the fitted covariance predict what a satellite is really worth to another one? Only when it
   does may the chart of orbital planes be used.

With a single satellite the two halves of its orbit, twelve hours of local time apart, take the
place of two satellites. Errors of the instrument that both halves share then count as weather.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from measurement_reach.covariance import NAMES, Reach
from measurement_reach.fit import Fitted, fit_reach, ratio
from measurement_reach.places import Event
from measurement_reach.value import forecast_ahead
from measurement_value._scimeta import infrastructure, scientific_method

#: Two kinds of event differ when the ratio is outside this band; inside, they are alike.
ALIKE = (0.8, 1.25)
#: The chart may be used when the error that was met is this close to the error that was promised.
CLOSE = (0.9, 1.1)
LEADS_H = (0.0, 3.0, 6.0, 12.0)


@infrastructure("places an interval against a band")
def against(low: float, high: float, band: tuple[float, float], words: tuple[str, str, str]) -> str:
    """``words`` for: wholly below the band, wholly inside, wholly above; else "not decided"."""
    if high < band[0]:
        return words[0]
    if low > band[1]:
        return words[2]
    return words[1] if band[0] <= low and high <= band[1] else "not decided"


@scientific_method(
    "measurement_reach.line.held_out",
    operation="forecast.verification.held_out_satellite",
    summary="Errors met and promised when a satellite is forecast from the others alone",
)
def held_out(
    events: Sequence[Event],
    leads_h: Sequence[float] = LEADS_H,
    *,
    folds: int = 5,
    start: Reach | None = None,
    free: Sequence[str] = NAMES,
) -> pd.DataFrame:
    """One row per event, satellite and lead time: squared errors met, promised, without forecast.

    The reach is fitted to the other folds of events, and the satellite's own measurements are not
    shown to its forecast. Forecast is what it measures, so the promise includes its own error and
    its noise.
    """
    fold = np.arange(len(events)) % folds
    rows = []
    for k in range(folds):
        others = [e for e, f in zip(events, fold, strict=True) if f != k]
        reach = fit_reach(others, start, free=free).reach
        for number in np.flatnonzero(fold == k).tolist():
            one = events[number]
            for satellite in np.unique(one.places.satellite).tolist():
                mine = one.places.satellite == satellite
                seen, target = one.places.pick(~mine), one.places.pick(mine)
                value = one.value[mine]
                for lead in leads_h:
                    ahead = forecast_ahead(reach, seen, one.value[~mine], target, lead)
                    late = target.hours >= lead + 6.0  # the others have begun to measure
                    error = (value - ahead.mean)[late]
                    promised = float(np.mean(ahead.variance[late])) + reach.own + reach.noise
                    rows.append(
                        {
                            "event": number,
                            "satellite": satellite,
                            "lead_h": lead,
                            "met": float(np.mean(error**2)),
                            "promised": promised,
                            "without": float(np.mean(value[late] ** 2)),
                            "rows": int(late.sum()),
                        }
                    )
    return pd.DataFrame(rows)


@infrastructure("sums the check up, with an interval over events")
def check(table: pd.DataFrame, *, resamples: int = 2000, seed: int = 20270102) -> dict[str, object]:
    """Error met over error promised, and how much smaller the error is than without a forecast."""
    by_event = table.groupby("event")[["met", "promised", "without"]].mean().to_numpy()
    rng = np.random.default_rng(seed)
    n = len(by_event)
    draws = by_event[rng.integers(0, n, (resamples, n))].mean(axis=1)
    mean = by_event.mean(axis=0)
    low, high = np.quantile(np.sqrt(draws[:, 0] / draws[:, 1]), [0.025, 0.975])
    gain_low, gain_high = np.quantile(1.0 - np.sqrt(draws[:, 0] / draws[:, 2]), [0.025, 0.975])
    words = ("smaller than promised", "the chart may be used", "larger than promised")
    return {
        "lead_h": float(table["lead_h"].iloc[0]),
        "met_over_promised": float(np.sqrt(mean[0] / mean[1])),
        "ci_low": float(low),
        "ci_high": float(high),
        "answer": against(low, high, CLOSE, words),
        "gain": float(1.0 - np.sqrt(mean[0] / mean[2])),
        "gain_low": float(gain_low),
        "gain_high": float(gain_high),
        "events": n,
        "rows": int(table["rows"].sum()),
    }


@infrastructure("everything that one run returns")
@dataclass(frozen=True, slots=True)
class Result:
    fits: dict[str, Fitted]
    numbers: pd.DataFrame  # the reach of every kind of event, with intervals
    compared: pd.DataFrame  # the first kind over the second
    checks: pd.DataFrame  # forecasts of a satellite held out, over all events


@infrastructure("runs the questions")
def run_line(
    kinds: Mapping[str, Sequence[Event]],
    *,
    leads_h: Sequence[float] = LEADS_H,
    start: Reach | None = None,
    free: Sequence[str] = NAMES,
) -> Result:
    """Fit all events together and each kind alone; compare the first two kinds; test the fit."""
    every = [event for events in kinds.values() for event in events]
    together = fit_reach(every, start, free=free)
    fits = {"all": together}
    for name, events in kinds.items():
        fits[name] = fit_reach(events, together.reach, free=together.free)
    numbers = pd.concat([f.table().assign(kind=name) for name, f in fits.items()])
    compared = []
    first, second = list(kinds)[:2]
    for name in ("hours_everywhere", "hours", "degrees"):
        if name not in fits[first].free or name not in fits[second].free:
            continue
        value, low, high = ratio(fits[first], fits[second], name)
        words = (f"smaller in {first}", "alike", f"larger in {first}")
        compared.append(
            {
                "name": name,
                "over": f"{first} / {second}",
                "ratio": value,
                "ci_low": low,
                "ci_high": high,
                "answer": against(low, high, ALIKE, words),
            }
        )
    table = held_out(every, leads_h, start=together.reach, free=together.free)
    checks = [check(part) for _, part in table.groupby("lead_h")]
    return Result(
        fits,
        numbers.reset_index(drop=True)[["kind", "name", "value", "ci_low", "ci_high"]],
        pd.DataFrame(compared),
        pd.DataFrame(checks),
    )


__all__ = [
    "ALIKE",
    "CLOSE",
    "LEADS_H",
    "Result",
    "against",
    "check",
    "held_out",
    "run_line",
]
