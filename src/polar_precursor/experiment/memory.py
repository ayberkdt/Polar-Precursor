"""Driver rows kept from one invented world to the next.

A blind rehearsal can be repeated on the same storms with many invented densities
(``scripts/kor_dunyalar.py``). Orbits, flags and gaps decide the forecast times, not the density,
so every world asks for the drivers at the same moments. The first world computes them, the others
look them up, and the solar wind of all years need not stay in memory.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import replace

import numpy as np
import pandas as pd

from polar_precursor.design.matrix import DriverFunction
from polar_precursor.experiment.dataset import Extras


class Remembered:
    """A driver function that is asked once per moment."""

    def __init__(self, function: DriverFunction) -> None:
        self._function: DriverFunction | None = function
        self._names: tuple[str, ...] = ()
        self._rows: dict[pd.Timestamp, np.ndarray] = {}

    def __call__(self, when: pd.Timestamp) -> Mapping[str, float]:
        if when not in self._rows:
            if self._function is None:
                raise KeyError(f"nobody asked for the drivers of {when} in the first world.")
            found = self._function(when)
            self._names = self._names or tuple(found)
            if tuple(found) != self._names:
                raise ValueError("the driver function changed its names.")
            self._rows[when] = np.fromiter(found.values(), dtype=np.float64, count=len(found))
        return dict(zip(self._names, self._rows[when].tolist(), strict=True))

    def forget_the_source(self) -> None:
        self._function = None


class DriverMemory:
    """What ``prepare`` builds from the solar wind and the indices, per block of years."""

    def __init__(self) -> None:
        self._blocks: dict[tuple[int, int], tuple[DriverFunction, Extras]] = {}
        self._kept: list[Remembered] = []

    def block(
        self, years: tuple[int, int], make: Callable[[], tuple[DriverFunction, Extras]]
    ) -> tuple[DriverFunction, Extras]:
        if years not in self._blocks:
            drivers, extras = make()
            layers = {name: self._keep(layer) for name, layer in extras.layers.items()}
            self._blocks[years] = (self._keep(drivers), replace(extras, layers=layers))
        return self._blocks[years]

    def _keep(self, function: DriverFunction) -> Remembered:
        self._kept.append(Remembered(function))
        return self._kept[-1]

    def forget_the_files(self) -> None:
        """Once the storms of a block are built: only the rows stay, and from then on a moment
        that nobody asked for is an error."""
        for one in self._kept:
            one.forget_the_source()


__all__ = ["DriverMemory", "Remembered"]
