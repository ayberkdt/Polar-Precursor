"""What a model knows: kinds of information, the columns that hold them, models built from them."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import pandas as pd

from measurement_value._scimeta import infrastructure


@infrastructure("names a kind of information and its columns")
@dataclass(frozen=True, slots=True)
class Source:
    """One kind of information that a forecast may use."""

    name: str
    prefixes: tuple[str, ...]  # a column of the design belongs to it when it starts with one
    known: str  # when it is known, in words; printed in every report

    def __post_init__(self) -> None:
        if not self.prefixes or not all(self.prefixes):
            raise ValueError(f"{self.name}: a source needs the prefixes of its columns.")
        if not self.known.strip():
            raise ValueError(f"{self.name}: say when this is known to the forecaster.")

    def holds(self, column: str) -> bool:
        return column.startswith(self.prefixes)


@infrastructure("a list of sources under one name")
@dataclass(frozen=True, slots=True)
class Step:
    """One model: everything that it may look at. It has the face of ``ladder.ModelSpec``."""

    name: str
    sources: tuple[Source, ...]
    fitted: bool = True

    def columns(self, frame: pd.DataFrame, *, exclude: Sequence[str] = ()) -> list[str]:
        """Columns of ``frame`` that this model may use; a source without any is an error."""
        absent = [s.name for s in self.sources if not any(s.holds(str(c)) for c in frame.columns)]
        if absent:
            raise ValueError(
                f"{self.name}: the design has no column for {', '.join(absent)}, so this model "
                "would answer another question than the one asked."
            )
        return [
            str(c)
            for c in frame.columns
            if str(c) not in exclude and any(s.holds(str(c)) for s in self.sources)
        ]

    def knows(self) -> tuple[str, ...]:
        return tuple(source.name for source in self.sources)


@infrastructure("the sources that separate two models")
def added(reference: Step, candidate: Step) -> tuple[str, ...]:
    """What the candidate knows and the reference does not; the candidate must know the rest too.

    Two models that differ in more than what was added answer no question about it.
    """
    missing = [s.name for s in reference.sources if s not in candidate.sources]
    if missing:
        raise ValueError(
            f"{candidate.name} does not know {', '.join(missing)}, which {reference.name} knows."
        )
    extra = tuple(s.name for s in candidate.sources if s not in reference.sources)
    if not extra:
        raise ValueError(f"{candidate.name} knows nothing that {reference.name} does not.")
    return extra


__all__ = ["Source", "Step", "added"]
