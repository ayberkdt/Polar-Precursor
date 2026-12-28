"""Storm clocks: when a sample falls relative to its storm.

Two clocks are used because two literatures use them.

*Threshold phases.* Wang et al. (2026), Space Weather, doi:10.1029/2025SW004782, the CCMC
assessment of thermosphere models over 151 storms: ``t0`` is the first time ap reaches 80. Phase 1
is the quiet level, ``t0 - 30 h`` to ``t0 - 18 h``; phase 2 the onset, up to ``t0``; phase 3 the
main phase and recovery, up to 36 h after ``t0`` (with several peaks: after the last ap >= 80);
phase 4 the 12 h after that. A storm whose ap stays below 80 has no phases. These phases exist
here so that scores can be set beside the published ones.

*Ring-current clock.* Main phase until the minimum of SYM-H, recovery after it. Every storm of
the catalogue has it.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

AP_THRESHOLD = 80.0
PHASES: tuple[str, ...] = ("pre-storm", "onset", "main and recovery", "post-storm")


def threshold_window(
    ap: pd.Series, start: pd.Timestamp, end: pd.Timestamp, *, threshold: float = AP_THRESHOLD
) -> tuple[pd.Timestamp | None, pd.Timestamp | None]:
    """First time in ``[start, end]`` that ap reaches the threshold, and the end of the last
    3-hour interval that holds it. ``ap`` is indexed by the start of its intervals."""
    part = ap.loc[start.floor("3h") : end]
    high = part.index[(part >= threshold).to_numpy()]
    if len(high) == 0:
        return None, None
    first = pd.Timestamp(high[0])
    return max(first, start), pd.Timestamp(high[-1]) + pd.Timedelta(3, unit="h")


def threshold_phase(
    times: pd.DatetimeIndex, first: Sequence[pd.Timestamp], last: Sequence[pd.Timestamp]
) -> np.ndarray:
    """Phase label per time from its storm's threshold window; ``""`` outside the phases."""
    # ``utc=True`` keeps a list of missing times comparable with time-zone aware ones.
    begin, stop = (pd.DatetimeIndex(pd.to_datetime(list(x), utc=True)) for x in (first, last))
    hours = np.asarray((times - begin) / pd.Timedelta(1, unit="h"), dtype=np.float64)
    after = np.asarray((times - stop) / pd.Timedelta(1, unit="h"), dtype=np.float64)
    # A single peak ends within a 3-hour interval of t0, so 36 h after t0 bounds it from below.
    late = np.minimum(after, hours)
    label = np.full(len(times), "", dtype=object)
    label[(hours >= -30.0) & (hours < -18.0)] = PHASES[0]
    label[(hours >= -18.0) & (hours < 0.0)] = PHASES[1]
    label[(hours >= 0.0) & (late < 36.0)] = PHASES[2]
    label[(hours >= 0.0) & (late >= 36.0) & (late < 48.0)] = PHASES[3]
    return label


def ring_current_phase(times: pd.DatetimeIndex, minimum: Sequence[pd.Timestamp]) -> np.ndarray:
    """``"main phase"`` up to the SYM-H minimum of the storm, ``"recovery"`` after it."""
    lowest = pd.DatetimeIndex(pd.to_datetime(list(minimum), utc=True))
    known = ~np.asarray(lowest.isna())
    return np.where(known, np.where(np.asarray(times <= lowest), "main phase", "recovery"), "")


__all__ = ["AP_THRESHOLD", "PHASES", "ring_current_phase", "threshold_phase", "threshold_window"]
