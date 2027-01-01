"""What measurements are worth elsewhere and later, once their reach is known."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from measurement_reach.covariance import Reach, measured_covariance, shared_covariance
from measurement_reach.places import Places, solar_direction
from measurement_value._scimeta import infrastructure, scientific_method, source


@infrastructure("forecasts with the spread that is expected of them")
@dataclass(frozen=True, slots=True)
class Forecast:
    mean: np.ndarray
    variance: np.ndarray  # of what is shared at the target, without own error and noise


@source(
    "REF-RASMUSSEN-WILLIAMS-2006",
    where=None,
    relation="implements",
    note="mean and variance of a Gaussian process given measurements; the book was not opened",
)
@scientific_method(
    "measurement_reach.value.forecast_ahead",
    operation="statistics.forecast.best_linear",
    summary="Best linear forecast of every target from the measurements made before its issue time",
    required_claims=[
        {
            "claim_id": "measurement_reach.value.forecast_ahead#main",
            "proposition": "mean and variance are those of the direct solution with what was "
            "measured early enough, and later values change nothing",
            "scope": {"lead_h": {"set": [0, 2, 6]}},
            "requirement": {"kind": "code_test"},
        }
    ],
)
def forecast_ahead(
    reach: Reach, measured: Places, value: np.ndarray, target: Places, lead_h: float
) -> Forecast:
    """Each target is forecast from what was measured at least ``lead_h`` hours before it.

    With ``K = L L'`` in the order of time, the first ``m`` rows of ``L^-1 c`` belong to the first
    ``m`` measurements, so one decomposition serves all issue times.
    """
    root = np.linalg.cholesky(measured_covariance(reach, measured))
    carried = np.linalg.solve(root, shared_covariance(reach, measured, target))
    whitened = np.linalg.solve(root, np.asarray(value, dtype=np.float64))
    known = measured.hours[:, None] <= target.hours[None, :] - lead_h
    carried = np.where(known, carried, 0.0)
    return Forecast(carried.T @ whitened, reach.shared() - np.sum(carried**2, axis=0))


@scientific_method(
    "measurement_reach.value.one_measurement",
    operation="statistics.forecast.single_measurement",
    summary="Error left when one measurement at a given lag and angle is known",
)
def one_measurement(reach: Reach, hours: float, degrees: float) -> float:
    """``sqrt(1 - c^2 / (s (s + own + noise)))``, as a share of the spread without a measurement.

    ``c`` is the covariance at that lag and angle and ``s`` the variance of what is shared.
    """
    shared = reach.shared()
    near = float(np.exp(-degrees / reach.degrees))
    alike = reach.everywhere * float(np.exp(-hours / reach.hours_everywhere))
    alike += (reach.weather * float(np.exp(-hours / reach.hours)) + reach.pattern) * near
    return float(np.sqrt(1.0 - alike**2 / (shared * (shared + reach.own + reach.noise))))


@infrastructure("a polar circular orbit cut into arcs")
def polar_track(
    local_time_h: float,
    hours: float,
    *,
    period_h: float = 1.55,
    phase_deg: float = 0.0,
    satellite: int = 0,
) -> Places:
    """Centres of the arcs of thirty degrees that a satellite over the poles flies in ``hours``.

    Northward at ``local_time_h``, southward twelve hours away; the plane keeps its local time.
    """
    step = period_h / 12.0
    when = np.arange(0.0, hours, step)
    along = (phase_deg + 30.0 * np.arange(len(when)) + 15.0) % 360.0
    north = (along < 90.0) | (along > 270.0)
    latitude = np.degrees(np.arcsin(np.sin(np.radians(along))))
    local = np.where(north, local_time_h, local_time_h + 12.0) % 24.0
    return Places(when, solar_direction(latitude, local), np.full(len(when), satellite))


@infrastructure("puts lists of places into the order of time")
def together(parts: Sequence[Places]) -> Places:
    hours = np.concatenate([p.hours for p in parts])
    order = np.argsort(hours, kind="stable")
    return Places(
        hours[order],
        np.concatenate([p.direction for p in parts])[order],
        np.concatenate([p.satellite for p in parts])[order],
    )


@scientific_method(
    "measurement_reach.value.best_possible",
    operation="statistics.forecast.limit",
    summary="Error left when everything shared is known exactly and everywhere at the issue time",
)
def best_possible(reach: Reach, age_h: float) -> float:
    """What no number of satellites can take away, in ln density.

    Both fading parts forget exponentially, so of the variance ``v`` of a part that fades in ``T``
    hours ``v (1 - exp(-2 age / T))`` is new after ``age`` hours. The pattern does not fade.
    """
    new = reach.everywhere * (1.0 - np.exp(-2.0 * age_h / reach.hours_everywhere))
    new += reach.weather * (1.0 - np.exp(-2.0 * age_h / reach.hours))
    return float(np.sqrt(new))


@scientific_method(
    "measurement_reach.value.plane_chart",
    operation="mission.design.orbital_planes",
    summary="Forecast error anywhere on the globe against the number of planes that measure",
    conditions=[
        {
            "id": "A.covariance_holds",
            "kind": "empirical",
            "description": "The surprises have the covariance that was fitted, everywhere, always.",
            "checker": None,
        }
    ],
)
def plane_chart(
    reach: Reach,
    *,
    planes: Sequence[int] = (1, 2, 3, 4, 6),
    ages_h: Sequence[float] = (0.0, 1.5, 3.0, 6.0, 12.0, 24.0),
    history_h: float = 24.0,
) -> pd.DataFrame:
    """Errors in ln density, averaged over the globe, and as a share of the error without data.

    ``age_h`` is the lead time plus the hours that a measurement needs to reach the forecaster: to
    a forecast they are the same thing, the age of the newest measurement. Planes are spread evenly
    over twelve hours of local time, one satellite each, none of them the satellite that needs the
    forecast. The rows with 0 and with infinitely many planes are the two ends of the scale.
    """
    latitude, local = np.meshgrid(np.arange(-75.0, 76.0, 30.0), np.arange(0.5, 24.0, 2.0))
    area = np.cos(np.radians(latitude.ravel()))
    where = solar_direction(latitude.ravel(), local.ravel())
    nobody = np.full(len(where), -1)
    nothing = float(np.sqrt(reach.shared()))
    rows = [{"planes": 0.0, "age_h": age, "error": nothing} for age in ages_h]
    for count in planes:
        tracks = [
            polar_track(12.0 * k / count, history_h, phase_deg=360.0 * k / count, satellite=k)
            for k in range(count)
        ]
        measured = together(tracks)
        root = np.linalg.cholesky(measured_covariance(reach, measured))
        for age in ages_h:
            when = np.full(len(where), history_h + age)
            shared = shared_covariance(reach, measured, Places(when, where, nobody))
            explained = np.sum(np.linalg.solve(root, shared) ** 2, axis=0)
            left = float(np.sqrt(np.average(reach.shared() - explained, weights=area)))
            rows.append({"planes": float(count), "age_h": age, "error": left})
    rows += [
        {"planes": float("inf"), "age_h": age, "error": best_possible(reach, age)} for age in ages_h
    ]
    table = pd.DataFrame(rows)
    table["share"] = table["error"] / nothing
    return table


@infrastructure("reads the chart the other way round")
def delay_worth(chart: pd.DataFrame) -> pd.DataFrame:
    """Hours of age after which several planes are no better than one plane with fresh data.

    Straight lines between the ages of the chart; infinity when the chart ends before.
    """
    some = chart[(chart["planes"] >= 1.0) & np.isfinite(chart["planes"])]
    table = some.pivot(index="planes", columns="age_h", values="error").sort_index()
    ages = table.columns.to_numpy(dtype=np.float64)
    errors = table.to_numpy(dtype=np.float64)
    single = errors[0, 0]
    rows = []
    for count, left in zip(table.index.to_numpy(dtype=np.float64)[1:], errors[1:], strict=True):
        worse = np.flatnonzero(left >= single)
        if len(worse) == 0:
            hours = float("inf")
        elif worse[0] == 0:
            hours = 0.0
        else:
            k = int(worse[0])
            share = (single - left[k - 1]) / (left[k] - left[k - 1])
            hours = float(ages[k - 1] + share * (ages[k] - ages[k - 1]))
        rows.append({"planes": float(count), "as_good_as_one_after_h": hours})
    return pd.DataFrame(rows)


__all__ = [
    "Forecast",
    "best_possible",
    "delay_worth",
    "forecast_ahead",
    "one_measurement",
    "plane_chart",
    "polar_track",
    "together",
]
