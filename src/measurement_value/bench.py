"""Forecasts of unseen blocks, the gain of one more source, and the verdict by a rule set before.

A design has one row per forecast. Its columns follow the engine of the main analysis:

``group``         number of the block the row belongs to. Blocks are the independent pieces of the
                  record (a storm, sixty sols of weather); a block is forecast by models that were
                  fitted to the others, and intervals resample blocks.
``target_value``  what is forecast, usually the logarithm of a density
``t0_utc``        when the forecast is issued
``lead_bin``      how far ahead, as a label; every lead time has models of its own
``satellite``     whose forecast it is; one name when there is only one
``intensity``     a class of the block for the tables

All other columns are information, found by the prefixes of ``steps.Source``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from measurement_value._scimeta import infrastructure, scientific_method, source
from measurement_value.steps import Step, added
from polar_precursor.config import CrossValidation, ExperimentConfig, PrimaryTest, RidgeSettings
from polar_precursor.design.ladder import GROUP, INTENSITY, LEAD_BIN, TARGET
from polar_precursor.experiment.questions import Found, size_answer
from polar_precursor.metrics.scores import per_storm_losses
from polar_precursor.statistics.bootstrap import cluster_bootstrap
from polar_precursor.statistics.secondary import holm_adjust
from polar_precursor.validation.folds import grouped_folds
from polar_precursor.validation.moments import fast_cross_validate

REQUIRED = (GROUP, TARGET, "t0_utc", LEAD_BIN)


@infrastructure("numbers of the evaluation, kept in one place")
@dataclass(frozen=True, slots=True)
class Settings:
    """How forecasts are made and how sure one has to be; fixed before the data are looked at."""

    outer_folds: int = 10
    inner_folds: int = 5
    alphas: tuple[float, ...] = (0.01, 0.1, 1.0, 10.0, 100.0, 1000.0)
    resamples: int = 10_000
    seed: int = 20270101
    confidence_level: float = 0.95

    def engine(self, models: Sequence[str]) -> ExperimentConfig:
        """The same settings in the words of the engine."""
        return ExperimentConfig(
            name="bench",
            ladder=tuple(models),
            cv=CrossValidation(outer_folds=self.outer_folds, inner_folds=self.inner_folds),
            ridge=RidgeSettings(alphas=self.alphas),
            test=PrimaryTest(
                reference_model=models[0],
                candidate_model=models[-1],
                bootstrap_resamples=self.resamples,
                bootstrap_seed=self.seed,
                confidence_level=self.confidence_level,
            ),
        )


@infrastructure("one question: two models and the smallest gain that counts")
@dataclass(frozen=True, slots=True)
class Question:
    """Does the candidate forecast better than the reference, by an amount that matters?"""

    key: str
    text: str
    reference: Step
    candidate: Step
    minimum_effect: float
    yes: str = "it helps"
    leads: tuple[str, ...] = ()  # lead times that count; all of them when empty

    def adds(self) -> str:
        """What the candidate knows more than the reference."""
        if not self.reference.fitted:
            return " and ".join(self.candidate.knows())
        return " and ".join(added(self.reference, self.candidate))


@infrastructure("everything that one evaluation returns")
@dataclass(frozen=True, slots=True)
class Outcome:
    design: pd.DataFrame
    predictions: pd.DataFrame  # row by row, each from models that did not see the block
    answers: pd.DataFrame  # one row per question
    leads: pd.DataFrame  # one row per question and lead time
    scores: pd.DataFrame  # one row per model and lead time
    settings: Settings = field(default_factory=Settings)


@infrastructure("checks a table and fills labels that carry no information")
def checked(design: pd.DataFrame) -> pd.DataFrame:
    """The design with its labels complete; refuses what the engine would misread."""
    missing = [name for name in REQUIRED if name not in design.columns]
    if missing:
        raise ValueError(f"the design lacks {missing}.")
    if design[list(REQUIRED)].isna().any().any():
        raise ValueError("block, target, issue time and lead time must be known in every row.")
    out = design.reset_index(drop=True)
    if "satellite" not in out.columns:
        out["satellite"] = "one"
    if INTENSITY not in out.columns:
        out[INTENSITY] = "all"
    return out


@infrastructure("deals blocks to folds with the rule of the engine, once for all lead times")
def block_folds(design: pd.DataFrame, n_folds: int) -> pd.Series:
    """Fold of every block: blocks in the order of time, dealt in turn."""
    first = design.groupby(GROUP)["t0_utc"].min()
    folds = grouped_folds(first.index.to_numpy(), first.to_numpy(), n_folds)
    return pd.Series(folds, index=first.index, name="fold")


@source(
    "REF-HOERL-KENNARD-1970",
    where=None,
    relation="background",
    note="ridge regression; the solution is solved for here, the paper was not opened",
)
@scientific_method(
    "measurement_value.bench.forecast_blocks",
    operation="forecast.cross_validation.blocked",
    summary="Out-of-block forecasts of nested ridge models, the penalty chosen inside the training",
    required_claims=[
        {
            "claim_id": "measurement_value.bench.forecast_blocks#main",
            "proposition": "a block is forecast by models that never saw its targets, and a second "
            "engine gives the same numbers",
            "scope": {"case": {"set": ["own targets", "second engine"]}},
            "requirement": {"kind": "code_test"},
        }
    ],
)
def forecast_blocks(
    design: pd.DataFrame, steps: Sequence[Step], settings: Settings
) -> pd.DataFrame:
    """One column per model: the forecast of each row by models that never saw its block.

    Every lead time has its own models, all lead times the same folds. A step that is not fitted
    returns the single column that it names.
    """
    folds = block_folds(design, settings.outer_folds)
    out = pd.DataFrame(index=design.index, dtype=np.float64)
    for step in steps:
        if not step.fitted:
            columns = step.columns(design)
            if len(columns) != 1:
                raise ValueError(f"{step.name}: a step without a fit repeats one column.")
            out[step.name] = design[columns[0]].astype(np.float64)
    fitted = [step for step in steps if step.fitted]
    if not fitted:
        return out
    parts = []
    for _, rows in design.groupby(LEAD_BIN, sort=False):
        part = rows.reset_index(drop=True)
        found = fast_cross_validate(
            part,
            fitted,  # type: ignore[arg-type]  # a Step answers what the engine asks a ModelSpec
            settings.engine([s.name for s in fitted]),
            fold_of_cluster=folds.loc[np.unique(part[GROUP].to_numpy())].to_numpy(),
        )
        parts.append(found.predictions.set_index(rows.index))
    return out.join(pd.concat(parts)).loc[:, [step.name for step in steps]]


@source(
    "REF-EFRON-1979",
    where=None,
    relation="adapts",
    note="resampling with replacement, here of whole blocks; the paper was not opened",
)
@scientific_method(
    "measurement_value.bench.gain",
    operation="forecast.comparison.relative_rmse",
    summary="1 - RMSE(candidate)/RMSE(reference), blocks weighted equally, interval over blocks",
)
def gain(
    design: pd.DataFrame,
    predictions: pd.DataFrame,
    reference: str,
    candidate: str,
    settings: Settings,
) -> Found:
    """How much smaller the error becomes, with an interval that resamples blocks."""
    both = predictions[[reference, candidate]].notna().all(axis=1).to_numpy()
    losses = per_storm_losses(
        design[both].reset_index(drop=True), predictions[both].reset_index(drop=True)
    )
    found = cluster_bootstrap(
        losses,
        reference=reference,
        candidate=candidate,
        n_resamples=settings.resamples,
        seed=settings.seed,
        confidence_level=settings.confidence_level,
    )
    return Found(
        found.relative_rmse_reduction,
        found.ci_low,
        found.ci_high,
        found.n_storms,
        found.p_one_sided,
        found.rows,
    )


@infrastructure("tabulates errors")
def score_table(design: pd.DataFrame, predictions: pd.DataFrame) -> pd.DataFrame:
    """RMSE (blocks equal), mean error and spread of every model, per lead time and together."""
    rows = []
    groups: list[tuple[str, np.ndarray]] = [("all", np.arange(len(design)))]
    groups += [
        (str(k), np.asarray(v)) for k, v in design.groupby(LEAD_BIN, sort=False).indices.items()
    ]
    for lead, where in groups:
        part, forecast = design.iloc[where], predictions.iloc[where]
        losses = per_storm_losses(part.reset_index(drop=True), forecast.reset_index(drop=True))
        for name in predictions.columns:
            error = part[TARGET].to_numpy() - forecast[name].to_numpy()
            rows.append(
                {
                    "model": name,
                    LEAD_BIN: lead,
                    "rows": int(np.isfinite(error).sum()),
                    "blocks": int(losses[name].notna().sum()),
                    "rmse": float(np.sqrt(losses[name].mean())),
                    "mean_error": float(np.nanmean(error)),
                    "sd_error": float(np.nanstd(error)),
                }
            )
    return pd.DataFrame(rows)


@infrastructure("asks every question of one table of forecasts")
def evaluate(
    design: pd.DataFrame, questions: Sequence[Question], settings: Settings | None = None
) -> Outcome:
    """Fit what the questions need, forecast every block from the others, answer by the rule.

    A question is answered with its own name for "yes" when the gain is at least its minimum
    effect, the whole interval lies above zero and p < 0.05; "less than ..." when the interval ends
    below the minimum effect; "not decided" otherwise. ``p_holm`` corrects for asking them all.
    """
    settings = settings or Settings()
    table = checked(design)
    steps = list({s.name: s for q in questions for s in (q.reference, q.candidate)}.values())
    predictions = forecast_blocks(table, steps, settings)
    answers, per_lead = [], []
    for question in questions:
        names = (question.reference.name, question.candidate.name)
        labels = question.leads or tuple(dict.fromkeys(table[LEAD_BIN].astype(str)))
        for label, wanted in [("", labels), *[(one, (one,)) for one in labels]]:
            member = table[LEAD_BIN].astype(str).isin(wanted).to_numpy()
            if not member.any():
                raise ValueError(f"{question.key}: no forecast at lead time {wanted}.")
            found = gain(table[member], predictions[member], *names, settings)
            row = {
                "question": question.key,
                "text": question.text,
                "adds": question.adds(),
                "over": question.reference.name,
                "value": found.value,
                "ci_low": found.low,
                "ci_high": found.high,
                "p": found.p,
                "rows": found.rows,
                "blocks": found.n_storms,
            }
            if label:
                per_lead.append({LEAD_BIN: label, **row})
                continue
            verdict = size_answer(found, question.minimum_effect, question.yes, None)
            answers.append({**row, "minimum": question.minimum_effect, "answer": verdict})
    result = pd.DataFrame(answers)
    result.insert(8, "p_holm", holm_adjust(result["p"].to_numpy()))
    return Outcome(
        table,
        predictions,
        result,
        pd.DataFrame(per_lead),
        score_table(table, predictions),
        settings,
    )


__all__ = [
    "REQUIRED",
    "Outcome",
    "Question",
    "Settings",
    "block_folds",
    "checked",
    "evaluate",
    "forecast_blocks",
    "gain",
    "score_table",
]
