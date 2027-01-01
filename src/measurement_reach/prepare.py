"""From a satellite's density product to events of surprises."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

from measurement_reach.places import Event, arcs, event
from measurement_value._scimeta import infrastructure, scientific_method
from space_environment.analysis.empirical_models import EmpiricalModel


@scientific_method(
    "measurement_reach.prepare.surprise",
    operation="thermosphere.density.residual",
    summary="ln(measured / modelled) along a track, flagged and missing samples left out",
)
def surprise(track: pd.DataFrame, model: EmpiricalModel) -> pd.DataFrame:
    """Columns ``latitude_deg``, ``local_time_h``, ``value`` for ``places.arcs``.

    ``track`` is a file of ``io.toleos.read_dns_acc_cdf``. The model is driven by the indices as
    they were measured in the end, also those of the running interval: what is left is what no
    index has told, and what only a measurement can add.
    """
    density = track["density_kg_m3"].to_numpy(dtype=np.float64)
    flagged = track["validity_flag"].fillna(1).to_numpy(dtype=np.int64) != 0
    good = track[~flagged & (density > 0.0)]
    expected = model.density(
        pd.DatetimeIndex(good.index),
        good["latitude_deg"].to_numpy(dtype=np.float64),
        good["longitude_deg"].to_numpy(dtype=np.float64),
        good["altitude_m"].to_numpy(dtype=np.float64),
    )
    met = good["density_kg_m3"].to_numpy(dtype=np.float64)
    with np.errstate(invalid="ignore", divide="ignore"):
        value = np.log(met / expected)
    return pd.DataFrame(
        {
            "latitude_deg": good["latitude_deg"],
            "local_time_h": good["local_solar_time_h"],
            "value": value,
        }
    )


@infrastructure("cuts an orbit into its northward and its southward half")
def halves(track: pd.DataFrame) -> list[pd.DataFrame]:
    """Twelve hours of local time apart, away from the poles."""
    north = np.gradient(track["latitude_deg"].to_numpy(dtype=np.float64)) > 0.0
    return [track[north], track[~north]]


@infrastructure("makes one event of the tracks of one or more satellites")
def event_of(
    tracks: Sequence[pd.DataFrame], start: pd.Timestamp, *, below_deg: float = 90.0
) -> Event:
    """Arcs of every track in the order of time, those poleward of ``below_deg`` left out."""
    tables = [arcs(track) for track in tracks]
    limit = np.sin(np.radians(below_deg)) + 1e-9
    return event([t[t["z"].abs() <= limit].reset_index(drop=True) for t in tables], start)


@infrastructure("takes the mean of all events out of every event")
def centred(events: Sequence[Event]) -> tuple[list[Event], float]:
    """(events, mean that was taken out). Events count equally, whatever their length."""
    mean = float(np.mean([e.value.mean() for e in events]))
    return [Event(e.places, e.value - mean) for e in events], mean


__all__ = ["centred", "event_of", "halves", "surprise"]
