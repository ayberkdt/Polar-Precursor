"""Ridge regression in closed form, with train-only standardisation and imputation.

No third-party ML dependency: the thesis needs interpretable coefficients and a
fit that is cheap enough to repeat thousands of times (permutation test,
skeleton test). The intercept is not penalised; features are centred and
scaled with statistics of the training rows only; missing values are replaced
by the training mean of their column (plan 07: scaling and imputation are fitted
inside each fold).
"""

from __future__ import annotations

import warnings
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd


def column_statistics(values: np.ndarray, *, standardise: bool) -> tuple[np.ndarray, np.ndarray]:
    """Mean and scale per column, gaps left out; an empty or constant column gets 0 and 1."""
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # a column of gaps
        means = np.nanmean(values, axis=0)
        scales = np.nanstd(values, axis=0) if standardise else np.ones(values.shape[1])
    means = np.where(np.isfinite(means), means, 0.0)
    scales = np.where(np.isfinite(scales) & (scales > 0.0), scales, 1.0)
    return means, scales


@dataclass(frozen=True, slots=True)
class Preprocessor:
    columns: tuple[str, ...]
    means: np.ndarray
    scales: np.ndarray

    @classmethod
    def fit(cls, frame: pd.DataFrame, columns: list[str], *, standardise: bool) -> Preprocessor:
        values = frame.loc[:, columns].to_numpy(dtype=np.float64)
        means, scales = column_statistics(values, standardise=standardise)
        return cls(tuple(columns), means, scales)

    def transform(self, frame: pd.DataFrame) -> np.ndarray:
        values = frame.loc[:, list(self.columns)].to_numpy(dtype=np.float64)
        filled = np.where(np.isnan(values), self.means, values)
        return (filled - self.means) / self.scales


@dataclass(frozen=True, slots=True)
class RidgeModel:
    preprocessor: Preprocessor
    intercept: float
    coefficients: np.ndarray  # on standardised features
    alpha: float

    def predict(self, frame: pd.DataFrame) -> np.ndarray:
        return self.intercept + self.preprocessor.transform(frame) @ self.coefficients

    def coefficient_table(self) -> pd.Series:
        """Coefficients per standardised feature (change in y per one SD of the feature)."""
        return pd.Series(self.coefficients, index=list(self.preprocessor.columns), name="beta")


def fit_ridge(
    frame: pd.DataFrame,
    columns: list[str],
    target: np.ndarray,
    *,
    alpha: float,
    standardise: bool = True,
) -> RidgeModel:
    """Minimise ||y − b0 − Zβ||² + α||β||² with Z the standardised features."""
    return fit_ridge_path(frame, columns, target, alphas=(alpha,), standardise=standardise)[0]


def fit_ridge_path(
    frame: pd.DataFrame,
    columns: list[str],
    target: np.ndarray,
    *,
    alphas: Sequence[float],
    standardise: bool = True,
) -> list[RidgeModel]:
    """One fit per penalty; preprocessing and the products of the features are shared."""
    if min(alphas) < 0.0:
        raise ValueError("alpha must be non-negative.")
    y = np.asarray(target, dtype=np.float64)
    if np.any(~np.isfinite(y)):
        raise ValueError("target contains non-finite values.")
    preprocessor = Preprocessor.fit(frame, columns, standardise=standardise)
    z = preprocessor.transform(frame)
    intercept = float(y.mean())
    centred = y - intercept
    products, moments = z.T @ z, z.T @ centred
    return [
        RidgeModel(
            preprocessor,
            intercept,
            np.linalg.solve(products + alpha * np.eye(z.shape[1]), moments),
            alpha,
        )
        for alpha in alphas
    ]


__all__ = ["Preprocessor", "RidgeModel", "column_statistics", "fit_ridge", "fit_ridge_path"]
