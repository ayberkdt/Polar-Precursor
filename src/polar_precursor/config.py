"""Experiment configuration: the pre-registration knobs, frozen in one TOML file.

Every number that plan 07 lists as a decision lives here, not in code. The
defaults below are the *proposals* of ``plans/07_istatistik_pilot_ve_kapi.md``
(section "Ön kayıt belgesinde sabitlenecek kararlar") and are marked as such;
the pre-registration document replaces them by editing ``configs/pilot.toml``.
"""

from __future__ import annotations

import hashlib
import sys
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover - exercised only on Python 3.10
    import tomli as tomllib


@dataclass(frozen=True, slots=True)
class StormSelection:
    """Which storms enter the primary test (plan 07, decisions 1 and 3)."""

    period_start: str = "2001-05-01"
    period_end: str = "2015-12-31"
    primary_max_symh_nt: float = -50.0  # primary pool: min SYM-H below this (moderate and up)
    satellites: tuple[str, ...] = ("CHAMP", "GRACE-A")
    min_symh_coverage: float = 0.8


@dataclass(frozen=True, slots=True)
class SampleSelection:
    """Lead-time pool and input depth (plan 07 decision 4; plan 04)."""

    lead_window_min: tuple[float, float] = (60.0, 270.0)
    lead_bin_edges_min: tuple[float, ...] = (60.0, 105.0, 150.0, 195.0, 240.0, 270.0)
    inputs_low: int = 4
    inputs_polar: int = 4


@dataclass(frozen=True, slots=True)
class CrossValidation:
    """Storm-grouped nested CV (plan 07, "Çapraz doğrulama iskeleti")."""

    outer_folds: int = 10
    inner_folds: int = 5
    buffer_h: float = 57.0  # longest feature memory; groups closer than this must be one cluster
    assignment: str = "round_robin"  # groups sorted by epoch, dealt to folds in turn
    #: "pooled": one model for all rows (the pilot had one satellite). "separate": every step is
    #: fitted per satellite on common cluster folds, and a cluster's loss is the equal-weight mean
    #: over its satellites (pre-registration item 18).
    satellite_models: str = "pooled"


@dataclass(frozen=True, slots=True)
class RidgeSettings:
    """Model class (plan 07 decision 10): ridge, penalty tuned in the inner loop."""

    alphas: tuple[float, ...] = (0.01, 0.1, 1.0, 10.0, 100.0, 1000.0)
    standardise: bool = True
    impute: str = "train_mean"


@dataclass(frozen=True, slots=True)
class PrimaryTest:
    """Primary metric and confirmatory test (plan 07 decisions 2, 7, 8, 11)."""

    reference_model: str = "B3"
    candidate_model: str = "M"
    storm_weight: str = "equal"  # or "samples"
    bootstrap_resamples: int = 10_000
    bootstrap_seed: int = 20270207
    confidence_level: float = 0.95
    permutation_resamples: int = 1_000
    permutation_seed: int = 20270207
    permutation_strata: tuple[str, ...] = ("intensity", "lead_bin")
    one_sided: bool = True  # H1: M better than B3
    #: What is exchanged under the null. "row": single samples (pre-registration v1, item 8).
    #: "storm": the whole polar series of a cluster, so that its autocorrelation survives.
    permutation_unit: str = "row"
    minimum_effect: float = 0.03  # smallest relative RMSE reduction that counts (item 9)
    #: (reference, candidate) pairs that must all pass for H1b, "the gain is specific to the
    #: polar cap" (item 15).
    specificity_pairs: tuple[tuple[str, str], ...] = (("B3t", "M"), ("B3t2", "M"))


@dataclass(frozen=True, slots=True)
class DriverLayer:
    """Which driver features the fitted steps may use, and until when they are read (item 5).

    ``exclude`` holds feature names without the ``drv_`` / ``drv_oracle_`` prefix; a trailing
    ``*`` matches a family. The columns stay in the design, only the ladder ignores them, so a
    change here needs no new dataset.
    """

    exclude: tuple[str, ...] = ()
    #: One-minute records carry the time their minute begins. False: a forecast reads the minute it
    #: is issued in, up to 59 seconds of which lie ahead. True: only minutes that are over.
    whole_minutes: bool = False


@dataclass(frozen=True, slots=True)
class PoolRules:
    """Which satellite x cluster pairs and samples enter the primary test (items 1, 3, 14, D)."""

    min_class: str = "moderate"  # item 1
    min_day_fraction: float = 0.7  # section D: days found / days needed
    #: Satellite -> [first, last] year left out of the primary test (item 3).
    excluded_years: Mapping[str, tuple[int, int]] = field(default_factory=dict)
    #: A sample counts as "with L1 drivers" when this share of the last six hours has a merging
    #: field (item 14). ``solar_wind_available`` cannot serve: it is 1 wherever the OMNI frame
    #: has a row, filled or not.
    min_driver_fraction: float = 0.5
    min_rows: int = 1  # rows a satellite x cluster pair must keep after the rules above


@dataclass(frozen=True, slots=True)
class ExperimentConfig:
    name: str = "pilot"
    description: str = ""
    ladder: tuple[str, ...] = ("B0", "B1", "B2", "D", "B3", "B3k", "B3t", "B3t2", "M")
    storms: StormSelection = field(default_factory=StormSelection)
    samples: SampleSelection = field(default_factory=SampleSelection)
    cv: CrossValidation = field(default_factory=CrossValidation)
    ridge: RidgeSettings = field(default_factory=RidgeSettings)
    test: PrimaryTest = field(default_factory=PrimaryTest)
    drivers: DriverLayer = field(default_factory=DriverLayer)
    pool: PoolRules = field(default_factory=PoolRules)
    required_tag: str = ""  # Git tag the confirmatory run must stand on (section E)

    def __post_init__(self) -> None:
        if (
            self.test.reference_model not in self.ladder
            or self.test.candidate_model not in self.ladder
        ):
            raise ValueError("reference and candidate models must be in the ladder.")
        if self.cv.outer_folds < 2 or self.cv.inner_folds < 2:
            raise ValueError("folds must be at least 2.")
        if not 0.0 < self.test.confidence_level < 1.0:
            raise ValueError("confidence_level must lie in (0, 1).")
        if self.test.storm_weight not in ("equal", "samples"):
            raise ValueError("storm_weight must be 'equal' or 'samples'.")
        if self.cv.satellite_models not in ("pooled", "separate"):
            raise ValueError("satellite_models must be 'pooled' or 'separate'.")
        if self.test.permutation_unit not in ("row", "storm", "conditional"):
            raise ValueError("permutation_unit must be 'row', 'storm' or 'conditional'.")
        edges = self.samples.lead_bin_edges_min
        if list(edges) != sorted(set(edges)) or len(edges) < 2:
            raise ValueError("lead_bin_edges_min must be strictly increasing.")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def digest(self) -> str:
        """SHA-256 of the canonical field dump; identifies a configuration in manifests.

        Settings that were added after the pilot count only when they differ from their
        default, so the digest in the pilot manifests (``338f28727289``) still names
        ``configs/pilot.toml``.
        """
        defaults = {
            f"{name}.{key}": value
            for name, section in _LATER_SECTIONS.items()
            for key, value in _flatten(asdict(section)).items()
        }
        defaults["required_tag"] = ""
        flat = {
            key: value
            for key, value in _flatten(self.to_dict()).items()
            if not (_is_later(key) and defaults.get(key, _ABSENT) == value)
        }
        return hashlib.sha256(repr(sorted(flat.items())).encode("utf-8")).hexdigest()

    def design_digest(self) -> str:
        """Digest of the settings that shape a design row; the dataset cache is keyed on it.

        Test, penalty and pool settings are left out: changing the number of permutations must
        not rebuild hours of designs.
        """
        text = repr(sorted(_flatten(asdict(self.samples)).items()))
        if self.drivers.whole_minutes:
            text += "|whole minutes"
        return hashlib.sha256(text.encode("utf-8")).hexdigest()


_ABSENT = object()
_LATER_SECTIONS: dict[str, Any] = {
    "cv": CrossValidation(),
    "test": PrimaryTest(),
    "drivers": DriverLayer(),
    "pool": PoolRules(),
}
_LATER_KEYS = (
    "cv.satellite_models",
    "test.permutation_unit",
    "test.minimum_effect",
    "test.specificity_pairs",
    "required_tag",
)


def _is_later(key: str) -> bool:
    """Whether a flattened setting was added after the pilot."""
    return key in _LATER_KEYS or key.startswith(("drivers.", "pool."))


def _flatten(mapping: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    flat: dict[str, Any] = {}
    for key, value in mapping.items():
        name = f"{prefix}{key}"
        if isinstance(value, dict):
            flat.update(_flatten(value, f"{name}."))
        else:
            flat[name] = tuple(value) if isinstance(value, list) else value
    return flat


def _frozen(value: Any) -> Any:
    """Lists as tuples, at any depth; tables stay mappings."""
    if isinstance(value, list):
        return tuple(_frozen(item) for item in value)
    if isinstance(value, dict):
        return {key: _frozen(item) for key, item in value.items()}
    return value


def _section(data: dict[str, Any], name: str, cls: type) -> Any:
    raw = {key: _frozen(value) for key, value in dict(data.get(name, {})).items()}
    try:
        return cls(**raw)
    except TypeError as error:
        raise ValueError(f"[{name}]: {error}") from error


def load_config(path: str | Path) -> ExperimentConfig:
    """Read an experiment TOML file (see ``configs/pilot.toml``)."""
    file_path = Path(path)
    with file_path.open("rb") as handle:
        data = tomllib.load(handle)
    top = {key: value for key, value in data.items() if not isinstance(value, dict)}
    known = {"name", "description", "ladder", "required_tag"}
    unknown = set(top) - known
    if unknown:
        raise ValueError(f"{file_path.name}: unknown top-level keys {sorted(unknown)}.")
    if "ladder" in top:
        top["ladder"] = tuple(top["ladder"])
    return ExperimentConfig(
        **top,
        storms=_section(data, "storms", StormSelection),
        samples=_section(data, "samples", SampleSelection),
        cv=_section(data, "cv", CrossValidation),
        ridge=_section(data, "ridge", RidgeSettings),
        test=_section(data, "test", PrimaryTest),
        drivers=_section(data, "drivers", DriverLayer),
        pool=_section(data, "pool", PoolRules),
    )


__all__ = [
    "CrossValidation",
    "DriverLayer",
    "ExperimentConfig",
    "PoolRules",
    "PrimaryTest",
    "RidgeSettings",
    "SampleSelection",
    "StormSelection",
    "load_config",
]
