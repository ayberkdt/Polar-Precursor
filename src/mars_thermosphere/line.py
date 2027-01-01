"""The questions of the line "the next pass" (``research/02_mars_next_pass``).

What does an orbiter of Mars know about the density of its next low pass, and for how long does
each piece of knowledge last? Five models, each of which knows one thing more than the one before
it or beside it; the questions compare them on blocks of weather that none of them has seen.
"""

from __future__ import annotations

from collections.abc import Sequence

import pandas as pd

from measurement_value._scimeta import infrastructure
from measurement_value.bench import Outcome, Question, Settings, evaluate
from measurement_value.margins import passes_saved
from measurement_value.steps import Source, Step
from polar_precursor.design.ladder import LEAD_BIN

PLACE = Source("season, place and hour", ("place_",), "beforehand, from the orbit")
OWN = Source("its own last passes", ("own_",), "when the last pass is over")
WAVES = Source("waves over the ground", ("wave_",), "when the last pass is over")
SUN = Source("ultraviolet light at Mars", ("sun_",), "when the last pass is over")
DUST = Source("dust below", ("dust_",), "the last day that was over")

LAST = Step("last pass", (Source("the last pass", ("last_density",), OWN.known),), fitted=False)
CLIMATE = Step("climate", (PLACE,))
MEMORY = Step("memory", (PLACE, OWN))
TIDES = Step("memory and waves", (PLACE, OWN, WAVES))
LIGHT = Step("memory and Sun", (PLACE, OWN, SUN))
DUSTY = Step("memory and dust", (PLACE, OWN, DUST))

NEAR = ("next pass", "1 sol", "3 sols")
#: Dust can only be news when it comes before the change that the passes will show.
AHEAD = ("3 sols", "10 sols")


@infrastructure("the questions, those left out that the design cannot answer")
def questions(design: pd.DataFrame, *, minimum_effect: float = 0.03) -> tuple[Question, ...]:
    """Four questions about single sources, and one about everything against common practice."""
    sources = [PLACE, OWN, WAVES]
    asked = [
        Question(
            "1 memory",
            "For how long do its own last passes say more than season, place and hour?",
            CLIMATE,
            MEMORY,
            minimum_effect,
        ),
        Question(
            "2 waves",
            "Do waves that stand over the ground tell the next passes apart?",
            MEMORY,
            TIDES,
            minimum_effect,
            leads=NEAR,
        ),
    ]
    if any(str(c).startswith("sun_") for c in design.columns):
        sources.append(SUN)
        asked.append(
            Question(
                "3 Sun",
                "Does the ultraviolet light of the day add to the passes that it heated?",
                MEMORY,
                LIGHT,
                minimum_effect,
            )
        )
    if any(str(c).startswith("dust_") for c in design.columns):
        sources.append(DUST)
        asked.append(
            Question(
                "4 dust",
                "Does dust in the lower atmosphere announce a change before the passes show it?",
                MEMORY,
                DUSTY,
                minimum_effect,
                leads=AHEAD,
            )
        )
    asked.append(
        Question(
            "5 practice",
            "How much better is all of it together than repeating the last pass?",
            LAST,
            Step("everything", tuple(sources)),
            minimum_effect,
            leads=("next pass",),
        )
    )
    return tuple(asked)


@infrastructure("runs the questions and the margins on one design")
def run_line(
    design: pd.DataFrame,
    settings: Settings | None = None,
    *,
    risks: Sequence[float] = (0.01, 0.05),
    resamples: int = 2000,
) -> tuple[Outcome, pd.DataFrame]:
    """(answers and tables, braking passes saved at the next pass for each accepted risk)."""
    outcome = evaluate(design, questions(design), settings)
    near = (outcome.design[LEAD_BIN] == "next pass").to_numpy()
    rows = []
    for model in ("climate", "memory", "memory and waves", "everything"):
        for risk in risks:
            found = passes_saved(
                outcome.design[near],
                outcome.predictions[near],
                "last pass",
                model,
                risk=risk,
                resamples=resamples,
            )
            rows.append({"model": model, "over": "last pass", **found})
    return outcome, pd.DataFrame(rows)


__all__ = [
    "AHEAD",
    "CLIMATE",
    "DUSTY",
    "LAST",
    "LIGHT",
    "MEMORY",
    "NEAR",
    "TIDES",
    "questions",
    "run_line",
]
