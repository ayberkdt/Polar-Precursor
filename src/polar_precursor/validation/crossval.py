"""Nested, storm-grouped cross-validation producing out-of-fold predictions.

Outer loop: ``cv.outer_folds`` grouped folds. Inner loop (fitted steps only):
``cv.inner_folds`` grouped folds inside the training part, used solely to pick
the ridge penalty from ``ridge.alphas`` by pooled inner MSE. Scaling and
imputation are fitted on the training rows of each (outer or inner) fold. The
result holds one prediction per row and model, the outer fold id of each row,
and the penalty chosen in each outer fold, so a later refit (permutation test)
can reuse the penalties instead of re-tuning.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.ladder import GROUP, PERSISTENCE, TARGET, ModelSpec
from polar_precursor.models.ridge import fit_ridge, fit_ridge_path
from polar_precursor.validation.folds import grouped_folds


@dataclass(frozen=True, slots=True)
class CvResult:
    predictions: pd.DataFrame  # row-aligned with the design; one column per model
    fold: np.ndarray  # outer fold id per row
    #: Per model and outer fold; keyed ``"<satellite>/<model>"`` when satellites have own models.
    alphas: dict[str, tuple[float, ...]] = field(default_factory=dict)


def _select_alpha(train: pd.DataFrame, columns: list[str], config: ExperimentConfig) -> float:
    groups = train[GROUP].to_numpy()
    n_groups = len(np.unique(groups))
    inner_folds = min(config.cv.inner_folds, n_groups)
    if inner_folds < 2 or len(config.ridge.alphas) == 1:
        return config.ridge.alphas[0]
    fold = grouped_folds(groups, train["t0_utc"].to_numpy(), inner_folds)
    y = train[TARGET].to_numpy(dtype=np.float64)
    errors = np.zeros(len(config.ridge.alphas))
    for k in range(inner_folds):
        fit_rows = fold != k
        models = fit_ridge_path(
            train[fit_rows],
            columns,
            y[fit_rows],
            alphas=config.ridge.alphas,
            standardise=config.ridge.standardise,
        )
        held_out = models[0].preprocessor.transform(train[~fit_rows])  # common to all penalties
        for position, model in enumerate(models):
            residual = y[~fit_rows] - (model.intercept + held_out @ model.coefficients)
            errors[position] += float(np.sum(residual**2))
    return config.ridge.alphas[int(np.argmin(errors))]


def predict_step(
    spec: ModelSpec,
    train: pd.DataFrame,
    test: pd.DataFrame,
    *,
    alpha: float | None,
    config: ExperimentConfig,
) -> tuple[np.ndarray, float]:
    """Fit ``spec`` on ``train`` (tuning alpha when None) and predict ``test``."""
    if spec.name == "B0":
        return np.zeros(len(test)), float("nan")
    if spec.name == "B1":
        return test[PERSISTENCE].to_numpy(dtype=np.float64), float("nan")
    if not spec.fitted:
        raise ValueError(f"{spec.name}: unfitted step without a prediction rule.")
    columns = spec.columns(train, exclude=config.drivers.exclude)
    chosen = _select_alpha(train, columns, config) if alpha is None else alpha
    model = fit_ridge(
        train,
        columns,
        train[TARGET].to_numpy(dtype=np.float64),
        alpha=chosen,
        standardise=config.ridge.standardise,
    )
    return model.predict(test), chosen


def cross_validate(
    design: pd.DataFrame,
    specs: list[ModelSpec],
    config: ExperimentConfig,
    *,
    fold: np.ndarray | None = None,
    fixed_alphas: dict[str, tuple[float, ...]] | None = None,
) -> CvResult:
    """Out-of-fold predictions for every ladder step.

    ``fold`` overrides the fold assignment (so a permuted design can be scored
    on the same folds); ``fixed_alphas`` skips the inner loop for the named
    models and uses the given penalty per outer fold.
    """
    if design.empty:
        raise ValueError("design is empty.")
    if fold is None:
        fold = grouped_folds(
            design[GROUP].to_numpy(), design["t0_utc"].to_numpy(), config.cv.outer_folds
        )
    n_folds = int(fold.max()) + 1
    # Every fold copies its rows: carry only the columns that some step reads.
    read = {c for s in specs if s.fitted for c in s.columns(design, exclude=config.drivers.exclude)}
    read |= {GROUP, TARGET, PERSISTENCE, "t0_utc"}
    design = design[[c for c in design.columns if c in read]]
    predictions = pd.DataFrame(
        np.full((len(design), len(specs)), np.nan), columns=[s.name for s in specs]
    )
    alphas: dict[str, list[float]] = {s.name: [] for s in specs}
    for k in range(n_folds):
        test_rows = fold == k
        train = design[~test_rows]
        test = design[test_rows]
        for spec in specs:
            alpha = None
            if fixed_alphas is not None and spec.name in fixed_alphas:
                alpha = fixed_alphas[spec.name][k]
            prediction, chosen = predict_step(spec, train, test, alpha=alpha, config=config)
            predictions.loc[test_rows, spec.name] = prediction
            alphas[spec.name].append(chosen)
    return CvResult(predictions, fold, {name: tuple(v) for name, v in alphas.items()})


def forecast_elsewhere(
    learn: pd.DataFrame, new: pd.DataFrame, specs: Sequence[ModelSpec], config: ExperimentConfig
) -> CvResult:
    """Predictions for ``new`` by models that only ever saw ``learn``, penalties included.

    Nothing of ``new`` enters a fit: not its means, not its scales, not the choice of a penalty.
    """
    same_columns(learn, new, specs, config)
    predictions: dict[str, np.ndarray] = {}
    alphas: dict[str, tuple[float, ...]] = {}
    for spec in specs:
        predictions[spec.name], chosen = predict_step(spec, learn, new, alpha=None, config=config)
        alphas[spec.name] = (chosen,)
    return CvResult(pd.DataFrame(predictions), np.zeros(len(new), dtype=np.int64), alphas)


def same_columns(
    learn: pd.DataFrame, new: pd.DataFrame, specs: Sequence[ModelSpec], config: ExperimentConfig
) -> None:
    """Refuse two designs in which a model would not find the same features."""
    for spec in specs:
        if not spec.fitted:
            continue
        here, there = (
            set(spec.columns(design, exclude=config.drivers.exclude)) for design in (learn, new)
        )
        if here != there:
            raise ValueError(f"{spec.name}: only one design has {sorted(here ^ there)}.")


def alpha_key(model: str, satellite: str | None) -> str:
    return model if satellite is None else f"{satellite}/{model}"


def cross_validate_by_satellite(
    design: pd.DataFrame,
    specs: list[ModelSpec],
    config: ExperimentConfig,
    *,
    fold: np.ndarray | None = None,
    fixed_alphas: dict[str, tuple[float, ...]] | None = None,
) -> CvResult:
    """Own models per satellite on common cluster folds (pre-registration item 18).

    Folds are dealt over all clusters before the split, so both satellites of a cluster are
    held out together: neither model has seen the storm that the other is scored on.
    ``fold`` and ``fixed_alphas`` (keys of :func:`alpha_key`) work as in ``cross_validate``.
    """
    if design.empty:
        raise ValueError("design is empty.")
    if fold is None:
        fold = grouped_folds(
            design[GROUP].to_numpy(), design["t0_utc"].to_numpy(), config.cv.outer_folds
        )
    satellites = design["satellite"].astype(str).to_numpy()
    predictions = pd.DataFrame(
        np.full((len(design), len(specs)), np.nan), columns=[s.name for s in specs]
    )
    alphas: dict[str, tuple[float, ...]] = {}
    for satellite in np.unique(satellites):
        rows = np.where(satellites == satellite)[0]
        part = design.take(rows).reset_index(drop=True)
        fixed = None
        if fixed_alphas is not None:
            keys = {spec.name: alpha_key(spec.name, str(satellite)) for spec in specs}
            fixed = {name: fixed_alphas[key] for name, key in keys.items() if key in fixed_alphas}
        result = cross_validate(part, specs, config, fold=fold[rows], fixed_alphas=fixed)
        predictions.iloc[rows] = result.predictions.to_numpy()
        for model, values in result.alphas.items():
            alphas[alpha_key(model, str(satellite))] = values
    return CvResult(predictions, fold, alphas)


__all__ = [
    "CvResult",
    "alpha_key",
    "cross_validate",
    "cross_validate_by_satellite",
    "forecast_elsewhere",
    "predict_step",
    "same_columns",
]
