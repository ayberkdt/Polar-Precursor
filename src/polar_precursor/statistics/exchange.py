"""Fast refits for the exchange of whole polar series.

``permutation.refit_losses`` refits the candidate on the rows for every rearrangement. Only one
thing changes between rearrangements: which donor's polar series a storm gets. The sums of
products of a storm's own columns with a donor's series can be taken once per admissible pair of
storms; a rearrangement then adds up stored sums, and the ridge solution follows from a small
Schur complement in the polar columns. The numbers are those of the row-wise refit (the tests and
the unpermuted case of every run check that); a thousand rearrangements take seconds.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.ladder import TARGET, ModelSpec, polar_columns
from polar_precursor.validation.crossval import CvResult, alpha_key


class StormExchange:
    """Losses of a refitted candidate for any assignment of donor series to storm clusters."""

    def __init__(
        self,
        design: pd.DataFrame,
        *,
        spec: ModelSpec,
        cluster: np.ndarray,
        satellite: np.ndarray,
        step: np.ndarray,
        values: np.ndarray,
        strata: np.ndarray,
        cv_result: CvResult,
        config: ExperimentConfig,
        stays: np.ndarray | None = None,
    ) -> None:
        """``cluster``, ``satellite``, ``step``: positions per row; ``values`` the series
        (satellite, cluster, step, column); ``strata``: which clusters may exchange. ``stays``
        (row, column) is a part of the polar block that does not move with the series; it is added
        to whatever series a storm gets."""
        polar = polar_columns(design)
        columns = spec.columns(design, exclude=config.drivers.exclude)
        if not set(polar) <= set(columns):
            raise ValueError(f"{spec.name} does not use the polar block.")
        fixed = design[[c for c in columns if c not in set(polar)]].to_numpy(dtype=np.float64)
        y = design[TARGET].to_numpy(dtype=np.float64)
        self._standardise = config.ridge.standardise
        self._n_clusters = len(strata)
        self._n_satellites = values.shape[0]
        self.count = np.zeros((self._n_satellites, self._n_clusters))
        self._pairs: dict[tuple[int, int, int], tuple[np.ndarray, ...]] = {}
        cells: dict[tuple[int, int], np.ndarray] = {}
        for s in range(self._n_satellites):
            for c in range(self._n_clusters):
                rows = np.where((satellite == s) & (cluster == c))[0]
                if rows.size == 0:
                    continue
                cells[s, c] = rows
                self.count[s, c] = len(rows)
                v = np.isfinite(fixed[rows]).astype(np.float64)
                x = np.where(v > 0.0, fixed[rows], 0.0)
                own = 0.0 if stays is None else stays[rows]
                for d in np.where(strata == strata[c])[0]:
                    block = values[s, d][step[rows]] + own
                    present = np.isfinite(block).astype(np.float64)
                    p = np.where(present > 0.0, block, 0.0)
                    self._pairs[s, c, int(d)] = (
                        x.T @ p,
                        x.T @ present,
                        v.T @ p,
                        v.T @ present,
                        p.T @ p,
                        p.T @ present,
                        present.T @ present,
                        p.T @ y[rows],
                        present.T @ y[rows],
                        p.sum(axis=0),
                        present.sum(axis=0),
                    )
        self._folds = self._prepare(fixed, y, cells, cluster, satellite, cv_result, spec, config)

    def _prepare(
        self,
        fixed: np.ndarray,
        y: np.ndarray,
        cells: dict[tuple[int, int], np.ndarray],
        cluster: np.ndarray,
        satellite: np.ndarray,
        cv_result: CvResult,
        spec: ModelSpec,
        config: ExperimentConfig,
    ) -> list[dict[str, object]]:
        """Everything of a fold that does not depend on the rearrangement."""
        separate = config.cv.satellite_models == "separate"
        labels = cv_result.alphas
        names = [k.split("/")[0] for k in labels if "/" in k and k.endswith(f"/{spec.name}")]
        parts: list[tuple[str | None, list[int]]] = (
            [(name, [i]) for i, name in enumerate(sorted(names))]
            if separate
            else [(None, list(range(self._n_satellites)))]
        )
        fold_of = np.full((self._n_satellites, self._n_clusters), -1)
        for (s, c), rows in cells.items():
            fold_of[s, c] = cv_result.fold[rows[0]]
        out: list[dict[str, object]] = []
        for name, members in parts:
            for k, alpha in enumerate(labels[alpha_key(spec.name, name)]):
                test = [(s, c) for s, c in cells if s in members and fold_of[s, c] == k]
                train = [(s, c) for s, c in cells if s in members and fold_of[s, c] != k]
                if not test:
                    continue
                rows = np.concatenate([cells[cell] for cell in train])
                raw = fixed[rows]
                here = np.isfinite(raw)
                seen = here.sum(axis=0)
                filled = np.where(here, raw, 0.0)
                mean = np.where(seen > 0, filled.sum(axis=0) / np.maximum(seen, 1), 0.0)
                spread = np.where(here, raw - mean, 0.0)
                scale = np.sqrt((spread**2).sum(axis=0) / np.maximum(seen, 1))
                scale = np.where((scale > 0.0) & (seen > 0), scale, 1.0)
                if not self._standardise:
                    scale = np.ones_like(scale)
                z = spread / scale
                centre = float(y[rows].mean())
                right = z.T @ (y[rows] - centre)
                gram = z.T @ z + alpha * np.eye(z.shape[1])
                factor = np.linalg.inv(gram)
                tests = []
                for cell in test:
                    mine = cells[cell]
                    zt = np.where(np.isfinite(fixed[mine]), (fixed[mine] - mean) / scale, 0.0)
                    residual = y[mine] - centre
                    tests.append((cell, zt.T @ zt, zt.T @ residual, float(residual @ residual)))
                out.append(
                    {
                        "alpha": float(alpha),
                        "train": train,
                        "mean": mean,
                        "scale": scale,
                        "centre": centre,
                        "right": right,
                        "inverse": factor,
                        "half": factor @ right,
                        "tests": tests,
                    }
                )
        return out

    def losses(self, donors: np.ndarray) -> np.ndarray:
        """MSE per (satellite, cluster) when cluster ``c`` carries the series of ``donors[c]``."""
        out = np.full((self._n_satellites, self._n_clusters), np.nan)
        for fold in self._folds:
            train: Sequence[tuple[int, int]] = fold["train"]  # type: ignore[assignment]
            mean, scale = np.asarray(fold["mean"]), np.asarray(fold["scale"])
            centre, alpha = float(str(fold["centre"])), float(str(fold["alpha"]))
            total = [
                np.sum(part, axis=0)
                for part in zip(*(self._pairs[s, c, int(donors[c])] for s, c in train), strict=True)
            ]
            p_sum, p_seen = total[9], total[10]
            p_mean = np.where(p_seen > 0, p_sum / np.maximum(p_seen, 1.0), 0.0)
            second = np.where(p_seen > 0, np.diagonal(total[4]) / np.maximum(p_seen, 1.0), 0.0)
            variance = np.maximum(second - p_mean**2, 0.0)
            variance = np.where(variance > 1e-13 * np.maximum(second, p_mean**2), variance, 0.0)
            p_scale = np.sqrt(variance) if self._standardise else np.ones_like(variance)
            p_scale = np.where(p_scale > 0.0, p_scale, 1.0)

            def blocks(
                m: Sequence[np.ndarray],
                mean: np.ndarray = mean,
                scale: np.ndarray = scale,
                p_mean: np.ndarray = p_mean,
                p_scale: np.ndarray = p_scale,
                centre: float = centre,
            ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
                cross = (
                    m[0] - m[1] * p_mean - mean[:, None] * m[2] + mean[:, None] * m[3] * p_mean
                ) / np.outer(scale, p_scale)
                mixed = m[5] * p_mean
                own = (m[4] - mixed - mixed.T + np.outer(p_mean, p_mean) * m[6]) / np.outer(
                    p_scale, p_scale
                )
                right = (m[7] - p_mean * m[8] - centre * (m[9] - p_mean * m[10])) / p_scale
                return cross, own, right

            cross, own, right = blocks(total)
            inverse, half = np.asarray(fold["inverse"]), np.asarray(fold["half"])
            back = inverse @ cross
            schur = own + alpha * np.eye(len(right)) - cross.T @ back
            b_polar = np.linalg.solve(schur, right - cross.T @ half)
            b_fixed = half - back @ b_polar
            for (s, c), gram, own_right, squares in fold["tests"]:  # type: ignore[attr-defined]
                t_cross, t_own, t_right = blocks(self._pairs[s, c, int(donors[c])])
                sse = (
                    squares
                    - 2.0 * (b_fixed @ own_right + b_polar @ t_right)
                    + b_fixed @ gram @ b_fixed
                    + 2.0 * b_fixed @ t_cross @ b_polar
                    + b_polar @ t_own @ b_polar
                )
                out[s, c] = sse / self.count[s, c]
        return out


__all__ = ["StormExchange"]
