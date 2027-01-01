"""How often the bench errs: the same evaluation in many worlds whose answer is known."""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np
import pandas as pd

from measurement_value._scimeta import scientific_method
from measurement_value.bench import Question, Settings, evaluate


@scientific_method(
    "measurement_value.rates.answer_rates",
    operation="forecast.comparison.error_rate",
    summary="Share of made worlds in which each answer is given, with the gain that was built in",
)
def answer_rates(
    world: Callable[[int], pd.DataFrame],
    questions: Sequence[Question],
    settings: Settings,
    *,
    n_worlds: int,
    first_seed: int = 1,
) -> pd.DataFrame:
    """One row per question: how often each answer came out of ``n_worlds`` worlds.

    ``world(seed)`` makes one design. ``covered_zero`` is the share of intervals that hold zero.
    """
    if n_worlds < 1:
        raise ValueError("at least one world is needed.")
    found = []
    for seed in range(first_seed, first_seed + n_worlds):
        answers = evaluate(world(seed), questions, settings).answers
        found.append(answers.assign(world=seed))
    table = pd.concat(found, ignore_index=True)
    rows = []
    for question in questions:
        mine = table[table["question"] == question.key]
        said = mine["answer"].to_numpy()
        below = f"less than {question.minimum_effect:.0%}"
        zero = (mine["ci_low"] <= 0.0) & (mine["ci_high"] >= 0.0)
        rows.append(
            {
                "question": question.key,
                "worlds": n_worlds,
                "yes": float(np.mean(said == question.yes)),
                "less": float(np.mean(said == below)),
                "open": float(np.mean(said == "not decided")),
                "median_gain": float(mine["value"].median()),
                "sd_gain": float(mine["value"].std(ddof=1)) if n_worlds > 1 else float("nan"),
                "covered_zero": float(zero.mean()),
            }
        )
    return pd.DataFrame(rows)


__all__ = ["answer_rates"]
