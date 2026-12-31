"""Column convention and the model ladder B0 … M (main plan, "Model merdiveni").

A design frame has one row per forecast sample and these column families:

``target_value``            log density ratio of the target low-latitude pass
``persistence``             last low-latitude pass of the target's sector (B1)
``low_lag1 … low_lagN``     last N low-latitude passes, most recent first
``low_same_lag1 …``         last passes of the target's own sector (lag1 = persistence)
``low_other_lag1 …``        last passes of the other sector
``polar_north_lag1 … N``    last N northern polar passes, most recent first
``polar_south_lag1 … N``    last N southern polar passes
``mid_same``                mid-latitude (40-55°) mean from the pass ending at t0 (B3t)
``mid_after``, ``mid_after_lead_h``  first mid-latitude segment after the polar pass, ending
                            before the target: fresher than the polar pass (B3t2)
``mid_north_lag1 … N``, ``mid_south_lag1 … N``  the mid-latitude segment each polar pass of
                            the polar block came through on its way in: same passes, same
                            hemispheres, same count as the polar block (B3m, Mm, B3c, Mc)
``mid_out_north_lag1 … N``, ``mid_out_south_lag1 … N``  the latest mid-latitude segments flown
                            away from each pole, which the matched block leaves out (B3c, Mc)
``older_same_lag3 …``, ``older_other_lag3 …``  own low-latitude passes before the last N, back to
                            where the polar block begins (B3c, Mc)
``base_same_sector``, ``base_other_sector``  low-latitude level before the storm, per sector
                            (Db: what a driver-only model gets from a routine calibration)
``drv_*``                   driver features known at t0 (layer A, causal)
``drv_oracle_*``            driver features up to the target time (B3k only)
``nl_*``                    nonlinear terms of the drivers, ``design.expansion`` (B3c, Mc)
``aur_*``                   auroral indices AE, AL, PC(N) known at t0 (B3a, Ma)
``heat_*``                  W05 heating and its integrated temperature change at t0 (B3h, Mh)
``emp_known_*``, ``emp_last_*``  published models with the indices known at t0, on the target
                            pass and on the latest pass of its sector (B3e, Me)
``emp_oracle_*``            the same models with measured indices; never a feature
``other_*``                 polar passes of the other satellite (Mo, Mb)
``l1_*``                    the solar wind that L1 had measured by t0, arrived or not; no step uses
                            it, ``design.expansion.knowing_ahead`` puts it in the place of ``drv_*``
``geo_*``                   geometry: lead time, target local time, day of year, altitude
``info_*``                  facts for breakdowns and links; never a feature
``group``                   storm cluster id (the independent unit)
``intensity``               storm class label; ``lead_bin`` lead-time bin label
``t0_utc``, ``target_mid_utc``, ``satellite``, ``target_direction``  bookkeeping

Each ladder step is a set of column families; the builder resolves them to the
columns present in a frame. B0 and B1 are not fitted: B0 predicts 0, B1 returns
the ``persistence`` column.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum

import pandas as pd

TARGET = "target_value"
PERSISTENCE = "persistence"
GROUP = "group"
INTENSITY = "intensity"
LEAD_BIN = "lead_bin"
META_COLUMNS: tuple[str, ...] = (
    GROUP,
    INTENSITY,
    LEAD_BIN,
    "t0_utc",
    "target_mid_utc",
    "satellite",
    "lead_time_min",
    "target_direction",
)


class Family(str, Enum):
    LOW = "low"
    POLAR = "polar"
    MID = "mid"
    MID_AFTER = "mid_after"
    MID_MATCHED = "mid_matched"
    MID_OUT = "mid_out"
    OLDER = "older"
    BASELINE = "baseline"
    NONLINEAR = "nonlinear"
    AURORAL = "auroral"
    HEATING = "heating"
    EMPIRICAL = "empirical"
    POLAR_OTHER = "polar_other"
    DRIVERS = "drivers"
    ORACLE = "oracle"
    GEOMETRY = "geometry"


_PREFIX: dict[Family, tuple[str, ...]] = {
    Family.LOW: ("low_",),  # low_lag*, low_same_lag*, low_other_lag*
    Family.POLAR: ("polar_north_lag", "polar_south_lag"),
    Family.MID: ("mid_same",),
    Family.MID_AFTER: ("mid_after",),
    Family.MID_MATCHED: ("mid_north_lag", "mid_south_lag"),
    Family.MID_OUT: ("mid_out_",),
    Family.OLDER: ("older_",),
    Family.BASELINE: ("base_",),
    Family.NONLINEAR: ("nl_",),
    Family.AURORAL: ("aur_",),
    Family.HEATING: ("heat_",),
    Family.EMPIRICAL: ("emp_known_", "emp_last_"),
    Family.POLAR_OTHER: ("other_north_lag", "other_south_lag"),
    Family.DRIVERS: ("drv_",),
    Family.ORACLE: ("drv_oracle_",),
    Family.GEOMETRY: ("geo_",),
}


@dataclass(frozen=True, slots=True)
class ModelSpec:
    name: str
    families: tuple[Family, ...]
    fitted: bool = True
    question: str = ""

    def columns(self, frame: pd.DataFrame, *, exclude: Sequence[str] = ()) -> list[str]:
        """Feature columns of this step present in ``frame``, in frame order.

        ``exclude`` names driver features the pre-registered layer leaves out
        (``config.DriverLayer``); it applies to the oracle copies as well.
        """
        absent = [f.value for f in self.families if not any(_belongs(c, f) for c in frame.columns)]
        if self.fitted and absent:
            raise ValueError(
                f"{self.name}: the design has no {', '.join(absent)} columns, so this step would "
                "silently answer another question"
                + (" (nonlinear terms: add_driver_terms)." if "nonlinear" in absent else ".")
            )
        wanted: list[str] = []
        for column in frame.columns:
            if is_excluded_driver(column, exclude):
                continue
            for family in self.families:
                if _belongs(column, family):
                    wanted.append(column)
                    break
        if self.fitted and not wanted:
            raise ValueError(f"{self.name}: none of {self.families} present in the frame.")
        return wanted

    def missing(self, frame: pd.DataFrame) -> list[str]:
        """Families without a single value in ``frame``; such a step answers another question."""
        return [
            family.value
            for family in self.families
            if not any(_belongs(c, family) and frame[c].notna().any() for c in frame.columns)
        ]


def is_excluded_driver(column: str, exclude: Sequence[str]) -> bool:
    """Whether a driver column is named by ``exclude`` (``*`` = family).

    Holds for ``drv_``, ``drv_oracle_`` and the nonlinear terms ``nl_<driver>__<term>``.
    """
    if not exclude or not column.startswith(("drv_", "nl_")):
        return False
    if column.startswith("nl_"):
        name = column.removeprefix("nl_").split("__", 1)[0]
    else:
        name = column.removeprefix("drv_").removeprefix("oracle_")
    return any(
        name.startswith(pattern[:-1]) if pattern.endswith("*") else name == pattern
        for pattern in exclude
    )


def _belongs(column: str, family: Family) -> bool:
    if family == Family.DRIVERS:
        return column.startswith("drv_") and not column.startswith("drv_oracle_")
    return any(column.startswith(prefix) for prefix in _PREFIX[family])


#: Every pass of the low (< 30) and middle (40-55 degrees) latitudes in the hours that the polar
#: block spans, and drivers that may bend. Until design version 7 the control knew half of the
#: middle latitudes and three of the six hours of low latitudes: polar passes then also won by
#: being old. The belts between the bands stay out; ``experiment/latitudes.py`` says what they hold.
_CONTROL = (
    Family.LOW,
    Family.OLDER,
    Family.DRIVERS,
    Family.NONLINEAR,
    Family.MID_MATCHED,
    Family.MID_OUT,
    Family.GEOMETRY,
)

LADDER: dict[str, ModelSpec] = {
    "B0": ModelSpec("B0", (), fitted=False, question="reference model only, y = 0"),
    "B1": ModelSpec("B1", (), fitted=False, question="persistence of the target sector"),
    "B2": ModelSpec("B2", (Family.LOW, Family.GEOMETRY), question="own low-latitude history"),
    "D": ModelSpec("D", (Family.DRIVERS, Family.GEOMETRY), question="drivers only"),
    "B3": ModelSpec("B3", (Family.LOW, Family.DRIVERS, Family.GEOMETRY), question="main baseline"),
    "B3k": ModelSpec(
        "B3k",
        (Family.LOW, Family.DRIVERS, Family.ORACLE, Family.GEOMETRY),
        question="oracle drivers up to the target time",
    ),
    "B3t": ModelSpec(
        "B3t",
        (Family.LOW, Family.DRIVERS, Family.MID, Family.GEOMETRY),
        question="freshness control: mid-latitude from the same pass",
    ),
    "B3t2": ModelSpec(
        "B3t2",
        (Family.LOW, Family.DRIVERS, Family.MID_AFTER, Family.GEOMETRY),
        question="freshness control, second definition: mid-latitude after the polar pass",
    ),
    "M": ModelSpec(
        "M",
        (Family.LOW, Family.DRIVERS, Family.POLAR, Family.GEOMETRY),
        question="main hypothesis: polar passes added",
    ),
    "Db": ModelSpec(
        "Db",
        (Family.DRIVERS, Family.BASELINE, Family.GEOMETRY),
        question="drivers plus the pre-storm level: the fair opponent of own history (H4)",
    ),
    "B3m": ModelSpec(
        "B3m",
        (Family.LOW, Family.DRIVERS, Family.MID_MATCHED, Family.GEOMETRY),
        question="matched control: as many mid-latitude values as M has polar ones",
    ),
    "Mm": ModelSpec(
        "Mm",
        (Family.LOW, Family.DRIVERS, Family.MID_MATCHED, Family.POLAR, Family.GEOMETRY),
        question="polar passes on top of the matched mid-latitude values",
    ),
    "B3c": ModelSpec(
        "B3c",
        _CONTROL,
        question="full control: six hours of low and middle latitudes, and drivers that may bend",
    ),
    "Mc": ModelSpec(
        "Mc",
        (*_CONTROL, Family.POLAR),
        question="polar passes on top of the full control (H1b, nested)",
    ),
}


_BASE = (Family.LOW, Family.DRIVERS, Family.GEOMETRY)
_ENERGY = (*_CONTROL, Family.AURORAL, Family.HEATING)
_ALL = (*_ENERGY, Family.EMPIRICAL)

#: Steps beyond the registered ladder. Each pair asks whether polar passes still add something
#: when the baseline already has another view of the high latitudes, or everything at once.
EXTENDED: dict[str, ModelSpec] = {
    spec.name: spec
    for spec in (
        ModelSpec(
            "B2p",
            (Family.LOW, Family.POLAR, Family.GEOMETRY),
            question="density only: what is left when L1 is lost",
        ),
        ModelSpec(
            "B3n", (*_BASE, Family.NONLINEAR), question="nonlinear drivers, nothing else added"
        ),
        ModelSpec(
            "Mn",
            (*_BASE, Family.NONLINEAR, Family.POLAR),
            question="polar beyond nonlinear drivers",
        ),
        ModelSpec("B3a", (*_BASE, Family.AURORAL), question="auroral indices added"),
        ModelSpec(
            "Ma", (*_BASE, Family.AURORAL, Family.POLAR), question="polar beyond auroral indices"
        ),
        ModelSpec("B3h", (*_BASE, Family.HEATING), question="modelled polar heating added"),
        ModelSpec(
            "Mh", (*_BASE, Family.HEATING, Family.POLAR), question="polar beyond modelled heating"
        ),
        ModelSpec("B3e", (*_BASE, Family.EMPIRICAL), question="published models added"),
        ModelSpec(
            "Me", (*_BASE, Family.EMPIRICAL, Family.POLAR), question="polar beyond published models"
        ),
        ModelSpec("B3g", _ENERGY, question="full control plus every measure of the energy put in"),
        ModelSpec(
            "Mg", (*_ENERGY, Family.POLAR), question="polar beyond measures of the energy input"
        ),
        ModelSpec("B3x", _ALL, question="the strongest baseline without polar passes"),
        ModelSpec("Mx", (*_ALL, Family.POLAR), question="polar beyond everything else"),
        ModelSpec(
            "Mo",
            (*_CONTROL, Family.POLAR_OTHER),
            question="full control plus the polar passes of the other satellite only",
        ),
        ModelSpec(
            "Mb",
            (*_CONTROL, Family.POLAR, Family.POLAR_OTHER),
            question="full control plus the polar passes of both satellites",
        ),
    )
}


def step(name: str) -> ModelSpec:
    """A step of the registered or the extended ladder."""
    found = LADDER.get(name) or EXTENDED.get(name)
    if found is None:
        raise ValueError(f"unknown step {name!r}; known: {[*LADDER, *EXTENDED]}.")
    return found


def ladder(names: tuple[str, ...] | list[str]) -> list[ModelSpec]:
    unknown = [name for name in names if name not in LADDER]
    if unknown:
        raise ValueError(f"unknown ladder steps {unknown}; known: {list(LADDER)}.")
    return [LADDER[name] for name in names]


def polar_columns(frame: pd.DataFrame) -> list[str]:
    return [column for column in frame.columns if _belongs(column, Family.POLAR)]


def measured_columns(frame: pd.DataFrame) -> list[str]:
    """Columns that hold the mean of one pass, the target among them: ln of density over
    reference, as this satellite measured it."""
    single = (TARGET, PERSISTENCE, "mid_same", "mid_after")
    blocks = (Family.LOW, Family.POLAR, Family.MID_MATCHED, Family.MID_OUT, Family.OLDER)
    return [c for c in frame.columns if c in single or any(_belongs(c, f) for f in blocks)]


__all__ = [
    "EXTENDED",
    "GROUP",
    "INTENSITY",
    "LADDER",
    "LEAD_BIN",
    "META_COLUMNS",
    "PERSISTENCE",
    "TARGET",
    "Family",
    "ModelSpec",
    "is_excluded_driver",
    "ladder",
    "measured_columns",
    "polar_columns",
    "step",
]
