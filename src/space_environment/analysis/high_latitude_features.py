"""Ground-based and modelled high-latitude activity as forecast features.

The polar density block is one way to know what the high latitudes are doing at t0. Two others
exist without any satellite in the polar cap, and a gain that they give as well would not need
polar passes:

``AuroralFeatureBuilder``   AE, AL and PC(N) of the 1-minute OMNI files (magnetometers);
``HeatingFeatureBuilder``   polar Joule heating of the W05 model and the temperature change that
                            Weimer et al. (2023) integrate from it (``io.weimer_heating``).

Both follow the rule of ``analysis.features``: a value at t0 uses samples stamped at or before t0.
AE and PC of the archive are final or provisional values; a forecaster gets quick-look ones, so
these features are an upper bound of what the ground network offers in real time.
"""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np
import pandas as pd

from space_environment.physics.memory import exponential_memory

AURORAL_COLUMNS = ("ae_nt", "al_nt", "pc_n")


def _label(hours: float) -> str:
    return f"{hours:g}".replace(".", "p")


class _TableFeatures:
    """Columns of a regular table, looked up at the last stamp at or before t0."""

    def __init__(self, table: pd.DataFrame, step: pd.Timedelta) -> None:
        self._index = pd.DatetimeIndex(table.index)
        self._values = table.to_numpy(dtype=np.float64)
        self._step = step
        self.feature_names = [str(c) for c in table.columns]

    def features_at(self, t0: pd.Timestamp) -> dict[str, float]:
        at = int(self._index.searchsorted(t0, side="right")) - 1
        if at < 0 or t0 - self._index[at] >= self._step:
            return dict.fromkeys(self.feature_names, float("nan"))
        return dict(zip(self.feature_names, map(float, self._values[at]), strict=True))

    def __call__(self, t0: pd.Timestamp) -> Mapping[str, float]:
        return self.features_at(t0)


class AuroralFeatureBuilder(_TableFeatures):
    """AE, AL and PC(N): the mean of the last ten minutes and causal exponential memories."""

    def __init__(
        self, omni: pd.DataFrame, *, memory_taus_h: tuple[float, ...] = (1.0, 3.0, 6.0, 10.0)
    ) -> None:
        missing = [c for c in AURORAL_COLUMNS if c not in omni.columns]
        if missing:
            raise ValueError(f"omni lacks columns {missing}.")
        columns: dict[str, np.ndarray] = {}
        for source, short in (("ae_nt", "ae"), ("al_nt", "al"), ("pc_n", "pcn")):
            series = omni[source].astype(np.float64)
            columns[f"{short}_now"] = series.rolling(10, min_periods=5).mean().to_numpy()
            taus = memory_taus_h if short == "ae" else (3.0,)
            for tau in taus:
                columns[f"{short}_mem_{_label(tau)}h"] = exponential_memory(
                    series.to_numpy(), step_s=60.0, tau_s=tau * 3600.0
                )
        super().__init__(pd.DataFrame(columns, index=omni.index), pd.Timedelta(1, unit="m"))


class HeatingFeatureBuilder(_TableFeatures):
    """W05 heating (GW, both hemispheres) and the integrated temperature change (K).

    The archive fills IMF gaps by interpolation and flags them. A flagged stamp counts as missing
    in the heating columns; the temperature change, an integral over many hours, is dropped where
    less than half of the last six hours rests on measured IMF.
    """

    def __init__(
        self, heating: pd.DataFrame, *, memory_taus_h: tuple[float, ...] = (1.0, 3.0, 6.0)
    ) -> None:
        index = pd.DatetimeIndex(heating.index)
        step = index[1] - index[0]
        measured = heating["imf_ok"].to_numpy(dtype=bool)
        total = np.where(measured, heating["jh_north_gw"] + heating["jh_south_gw"], np.nan)
        columns: dict[str, np.ndarray] = {
            "jh_north": np.where(measured, heating["jh_north_gw"], np.nan),
            "jh_south": np.where(measured, heating["jh_south_gw"], np.nan),
        }
        for tau in memory_taus_h:
            columns[f"jh_mem_{_label(tau)}h"] = exponential_memory(
                total, step_s=step.total_seconds(), tau_s=tau * 3600.0
            )
        window = max(1, int(pd.Timedelta(6, unit="h") / step))
        share = pd.Series(measured.astype(np.float64)).rolling(window, min_periods=1).mean()
        delta = np.where(share >= 0.5, heating["delta_t_k"], np.nan)
        columns["dt_now"] = delta
        for hours in (1.0, 3.0):
            shift = int(round(pd.Timedelta(hours, unit="h") / step))
            columns[f"dt_lag_{_label(hours)}h"] = np.concatenate(
                [np.full(shift, np.nan), delta[:-shift]]
            )
        super().__init__(pd.DataFrame(columns, index=index), step)


__all__ = ["AURORAL_COLUMNS", "AuroralFeatureBuilder", "HeatingFeatureBuilder"]
