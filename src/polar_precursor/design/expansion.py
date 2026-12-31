"""Nonlinear driver terms: a baseline that is not wrong merely because it is a straight line.

A linear model of the drivers leaves a pattern in its errors when the thermosphere answers them
along a curve. Polar density has gone through a curve of the same kind, so a linear model uses it
to repair the baseline, and the repair looks like information from the polar cap. The curvature
need not come from saturation: Liu et al. (2010) find density itself linear in the merging field,
without saturation; its logarithm, which is the target here, is then concave.

Four drivers get such terms: the 3 h and 6 h memories of the merging field, ap30 of the last three
hours and the last hourly Dst. Each gives

- one bent copy: ``4 tanh(x / 4)`` for a field in mV/m, the signed square root for an index;
- its products with the target's local time (sine, cosine) and the lead time, because the size and
  the delay of the answer depend on both. The field enters them as ``8 tanh(x / 8)``, so that no
  storm is extrapolated without bound; 8 mV/m is the level in Eq. 4 of Liu et al. (2010), a form
  they tried and dropped.

Sixteen terms, constants fixed beforehand, nothing fitted to the data. More terms are worse: with
86 (every driver, three levels) the baseline overfits some thirty storms and the polar block again
seems to help. The choice was made on synthetic storms without any polar information
(plans/kanit/terim_sayisi_*). Column names are ``nl_<driver>__<term>``, so excluding a driver also
excludes its terms.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from polar_precursor.design.drivers import MINUTES_AHEAD

PREFIX = "nl_"
AHEAD = "l1_"
FIELDS: tuple[str, ...] = ("em_mem_3h", "em_mem_6h")
INDICES: tuple[str, ...] = ("ap30_lag_0_3h", "dst_latest_hour_nt")
BEND_MV_M = 4.0
CAP_MV_M = 8.0
_GEOMETRY = {
    "lst_sin": "geo_target_lst_sin",
    "lst_cos": "geo_target_lst_cos",
    "lead": "geo_lead_time_h",
}


def driver_of_term(column: str) -> str:
    """``em_mem_3h`` for ``nl_em_mem_3h__lead``."""
    return column.removeprefix(PREFIX).split("__", 1)[0]


def add_driver_terms(design: pd.DataFrame) -> pd.DataFrame:
    """The design with its ``nl_*`` columns (unchanged when it has them already)."""
    if any(c.startswith(PREFIX) for c in design.columns):
        return design
    geometry = {
        label: design[column].to_numpy(dtype=np.float64)
        for label, column in _GEOMETRY.items()
        if column in design.columns
    }
    out: dict[str, np.ndarray] = {}
    for name in (*FIELDS, *INDICES):
        if f"drv_{name}" not in design.columns:
            continue
        x = design[f"drv_{name}"].to_numpy(dtype=np.float64)
        if name in FIELDS:
            out[f"{PREFIX}{name}__bent"] = BEND_MV_M * np.tanh(x / BEND_MV_M)
            factor = CAP_MV_M * np.tanh(x / CAP_MV_M)
        else:
            factor = np.sign(x) * np.sqrt(np.abs(x))
            out[f"{PREFIX}{name}__bent"] = factor
        for label, values in geometry.items():
            out[f"{PREFIX}{name}__{label}"] = factor * values
    if not out:
        return design
    return pd.concat([design, pd.DataFrame(out, index=design.index)], axis=1)


def knowing_ahead(table: pd.DataFrame) -> pd.DataFrame:
    """The design, or its table of passes, for a forecaster at L1: every ``l1_*`` in the place of
    the ``drv_*`` it stands for (``design.drivers.SolarWindAhead``).

    The nonlinear terms go: ``add_driver_terms`` makes them again from the new values.
    """
    ahead = [c for c in table.columns if c.startswith(AHEAD) and c != f"{AHEAD}{MINUTES_AHEAD}"]
    if not ahead:
        raise ValueError(
            "the table does not say what L1 had measured by the time of a forecast; prepare the "
            "data again (ana_analiz.py hazirla)."
        )
    gone = [c for c in table.columns if c.startswith((AHEAD, PREFIX))]
    arrived = {f"drv_{c.removeprefix(AHEAD)}": table[c] for c in ahead}
    return table.drop(columns=gone).assign(**arrived)


__all__ = [
    "AHEAD",
    "BEND_MV_M",
    "CAP_MV_M",
    "FIELDS",
    "INDICES",
    "PREFIX",
    "add_driver_terms",
    "driver_of_term",
    "knowing_ahead",
]
