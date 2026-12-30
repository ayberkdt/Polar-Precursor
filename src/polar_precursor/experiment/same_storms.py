"""Many invented densities on the same storms, without building the storms every time.

The orbit, the flags and the gaps of the density files decide which passes there are and which of
them stands in which cell of a design row; the solar wind and the indices fill the other columns.
An invented density (``experiment.blind``) changes one thing only: the mean of each pass. So the
ordinary chain runs once, and every further world costs an evaluation of its law along the tracks.
On the pilot's storms that is one second instead of half a minute, and a thousand worlds become
affordable: enough to ask how often a rule errs, not only whether it can.

Which pass a cell holds is read off the first world, where all pass means are different numbers.
``tests/test_chain.py`` compares a second world with the one that the ordinary chain builds.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.ladder import PERSISTENCE, TARGET
from polar_precursor.experiment.blind import InventedDensity, grid, invent, merging_field
from polar_precursor.experiment.inputs import Paths, prepare
from polar_precursor.experiment.mechanism import reversed_design
from polar_precursor.experiment.memory import DriverMemory
from polar_precursor.experiment.pipeline import with_needed_terms
from polar_precursor.experiment.pool import select_pool
from polar_precursor.twin import TwinConfig
from space_environment.analysis.passes import DEFAULT_BANDS, Band

_ONE_PASS = (TARGET, PERSISTENCE, "mid_same", "mid_after")
_LAGS = (
    *("low_lag", "low_same_lag", "low_other_lag"),
    *(f"{band}_{side}_lag" for band in ("polar", "mid", "mid_out") for side in ("north", "south")),
    *("older_same_lag", "older_other_lag"),
)
#: Columns that depend on the density in another way. No step of the research questions uses them.
_LEFT_OUT = ("base_", "emp_", "info_target_density")
_PLACE = ["qd_latitude_deg", "mlt_h", "local_solar_time_h"]


class _Watched:
    """An invented density that keeps the tracks on which it was asked."""

    def __init__(self, density: InventedDensity) -> None:
        self._density = density
        self.tracks: list[pd.DataFrame] = []

    @property
    def label(self) -> str:
        return self._density.label

    def __call__(self, positions: pd.DataFrame, satellite: str) -> np.ndarray:
        self.tracks.append(positions)
        return self._density(positions, satellite)


@dataclass(frozen=True, slots=True)
class _Rows:
    """Design rows whose density columns point to passes."""

    table: pd.DataFrame
    names: list[str]
    of_pass: np.ndarray  # (row, name): position in the table of passes, -1 where the cell is empty

    @classmethod
    def read(cls, design: pd.DataFrame, passes: pd.DataFrame) -> _Rows:
        names = [c for c in design.columns if c in _ONE_PASS or c.rstrip("0123456789") in _LAGS]
        of_pass = np.full((len(design), len(names)), -1, dtype=np.int64)
        keys = ["satellite", "storm_row"]
        rows = design.assign(storm_row=design["info_storm_row"].astype(np.int64)).groupby(keys)
        members = passes.groupby(keys).indices
        means = passes["target_mean"].to_numpy(dtype=np.float64)
        for key, mine in rows.indices.items():
            seen = np.asarray(members[key], dtype=np.int64)
            seen = seen[np.isfinite(means[seen])]
            there = seen[np.argsort(means[seen], kind="stable")]
            cells = design.iloc[mine][names].to_numpy(dtype=np.float64)
            at = np.minimum(np.searchsorted(means[there], cells), len(there) - 1)
            filled = np.isfinite(cells)
            if np.any(np.diff(means[there]) == 0.0) or np.any(
                means[there][at][filled] != cells[filled]
            ):
                raise RuntimeError("a cell of the design does not hold the mean of one pass.")
            of_pass[mine] = np.where(filled, there[at], -1)
        gone = [c for c in design.columns if c.startswith(_LEFT_OUT)]
        return cls(design.drop(columns=gone), names, of_pass)

    def with_means(self, means: np.ndarray) -> pd.DataFrame:
        cells = np.where(self.of_pass >= 0, means[self.of_pass], np.nan)
        return self.table.assign(**dict(zip(self.names, cells.T, strict=True)))


class SameStorms:
    """The passes and design rows of the storms of ``config``, ready for any invented density.

    ``every`` thins the records inside a pass; the first one always stays. Pass means change by
    less than the noise of the product. ``only`` keeps the rows of some storms, by the time of
    their disturbance: those of a finished run, when its numbers are the ones to compare with.
    """

    def __init__(
        self,
        paths: Paths,
        config: ExperimentConfig,
        folder: Path,
        *,
        magnetic: str = "quasi-dipole",
        bands: tuple[Band, ...] = DEFAULT_BANDS,
        every: int = 1,
        only: Collection[pd.Timestamp] | None = None,
    ) -> None:
        self.paths, self.config, self.times = paths, config, grid(config)
        self.measured = merging_field(paths, config, self.times)
        first = _Watched(invent(paths, config, TwinConfig(seed=1), merging=self.measured))
        data = prepare(
            paths.with_tables_in(folder),
            config,
            magnetic=magnetic,
            bands=bands,
            with_models=False,
            suffix="_kor",
            stand_in=first,
            memory=DriverMemory(),  # a storm from the cache would not ask for its density
            log=lambda text: None,
        )
        design = with_needed_terms(data.design, config.ladder)
        pool = select_pool(design, data.coverage, config).design
        if only is not None:
            begin = data.storms["disturbance_utc"].reindex(pool["info_storm_row"].astype(np.int64))
            pool = pool[begin.isin(list(only)).to_numpy()].reset_index(drop=True)
        turned = reversed_design(pool, data.passes, data.storms, config)
        self.passes, self.storms = data.passes.reset_index(drop=True), data.storms
        self._forward = _Rows.read(pool, self.passes)
        self._reversed = _Rows.read(turned, self.passes)
        self._tracks = self._records(first.tracks, every)

    def _records(
        self, tracks: list[pd.DataFrame], every: int
    ) -> dict[str, tuple[pd.DataFrame, np.ndarray]]:
        """Per satellite the records inside passes and the pass that each belongs to."""
        parts: dict[str, list[tuple[pd.DataFrame, np.ndarray]]] = {}
        windows = self.passes.groupby(["satellite", "storm_row"], sort=False)
        for ((satellite, _), mine), track in zip(windows, tracks, strict=True):
            owner = np.full(len(track), -1, dtype=np.int64)
            begin = track.index.searchsorted(mine["start_utc"])
            stop = track.index.searchsorted(mine["end_utc"], side="right")
            for number, a, b in zip(mine.index, begin, stop, strict=True):
                owner[a:b] = number
            owner[track["validity_flag"].to_numpy() != 0] = -1
            inside = np.flatnonzero(owner >= 0)
            place = pd.Series(owner[inside]).groupby(owner[inside]).cumcount().to_numpy()
            kept = inside[place % every == 0]
            columns = [c for c in _PLACE if c in track.columns]
            parts.setdefault(str(satellite), []).append((track.iloc[kept][columns], owner[kept]))
        return {
            satellite: (pd.concat([t for t, _ in some]), np.concatenate([o for _, o in some]))
            for satellite, some in parts.items()
        }

    @property
    def windows(self) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
        """Begin and end of the storms that the rows come from."""
        used = sorted(self._forward.table["info_storm_row"].astype(np.int64).unique())
        columns = ["disturbance_utc", "window_end_utc"]
        return list(self.storms.loc[used, columns].itertuples(index=False, name=None))

    def means_of(self, passes: pd.DataFrame) -> np.ndarray:
        """The pass means of another table of the same passes, in the order of ``passes``."""
        key = ["satellite", "storm_row", "segment_id"]
        both = self.passes[[*key, "start_utc"]].merge(
            passes[[*key, "start_utc", "target_mean"]], on=key, how="left", suffixes=("", "_there")
        )
        found = both["start_utc_there"].notna()
        if not found.any() or (both["start_utc"] != both["start_utc_there"])[found].any():
            raise ValueError("these are the passes of other storms.")
        return both["target_mean"].to_numpy(dtype=np.float64)

    def density(self, truth: TwinConfig, merging: np.ndarray | None = None) -> InventedDensity:
        """The invented density of a world. ``merging`` is the field that it answers, on
        ``blind.grid``; the measured one if left out."""
        field = self.measured if merging is None else merging
        return invent(self.paths, self.config, truth, merging=field)

    def pass_means(self, density: InventedDensity) -> np.ndarray:
        """What the satellites would have measured, one mean per row of ``passes``."""
        total, count = np.zeros(len(self.passes)), np.zeros(len(self.passes))
        for satellite, (track, owner) in self._tracks.items():
            y = density.log_ratio(track, satellite)
            total += np.bincount(owner, weights=y, minlength=len(total))
            count += np.bincount(owner, minlength=len(total))
        with np.errstate(invalid="ignore"):
            return np.asarray(total / count)

    def designs(self, means: np.ndarray) -> tuple[pd.DataFrame, pd.DataFrame]:
        """The rows of the pool with these pass means, and the rows with the roles exchanged."""
        return self._forward.with_means(means), self._reversed.with_means(means)


__all__ = ["SameStorms"]
