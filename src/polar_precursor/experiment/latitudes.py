"""Which latitude tells the future of the low latitudes, and how far ahead?

The research questions ask what polar passes add once the forecast knows everything that the
satellite saw in the low and middle latitudes. This part asks the plainer question behind them:
if the forecast may have eight more measurements, from which latitude should they come? Every
latitude gets the same terms. The base is the same; so is the number of added segments, four per
hemisphere, from the same passes, flown towards the pole; and every lead time has its own model.

*Base.* The drivers, which may bend, the geometry, and six hours of the target band's own passes:
the full control (B3c) without its middle latitudes, which are a candidate here.

*Candidates.* The belts 30-40, 40-55 and 55-63 degrees and the polar cap above 63. No model of the
ladder sees the first and the third; in a storm the aurora comes down into the third. The reversed
experiment forecasts the polar cap: the same belts, flown towards the equator, and the low
latitudes below 30 degrees.

*What to look for.* Low latitudes that hear from higher ones hours later leave two marks. The
latitude that says most lies closer to the pole the further ahead the forecast, and the reversed
experiment shows nothing of the kind. The table of shifts puts a number on the first mark: how much
more the farthest band says than the middle latitudes do, at 150-195 minutes minus 60-105 minutes.

As with question 3 this is order in time and not travel: a high latitude that answers hidden energy
at once and a low one that answers it hours later leave the same two marks. Nothing here enters a
decision.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.history import lagged_blocks
from polar_precursor.design.ladder import LEAD_BIN
from polar_precursor.experiment.mechanism import EARLY, LATE, OneWay, Storms, exchanged_roles
from polar_precursor.experiment.pipeline import with_needed_terms

#: Belt -> name of its segments in the table of passes.
BELTS: dict[str, str] = {"30-40": "30-40", "40-55": "mid", "55-63": "55-63"}
CAP, LOW = "> 63", "< 30"
#: Candidates in each direction, from the target band outwards; the last is the farthest.
CANDIDATES: dict[str, tuple[str, ...]] = {
    "pole to equator": ("30-40", "40-55", "55-63", CAP),
    "equator to pole": ("55-63", "40-55", "30-40", LOW),
}
MIDDLE = "40-55"
_BLANK = ("mid_north_lag", "mid_south_lag", "mid_out_")


def has_belts(passes: pd.DataFrame) -> bool:
    return set(BELTS.values()) <= set(passes["band"].astype(str).unique())


def _in_the_middle(passes: pd.DataFrame, belt: str) -> pd.DataFrame:
    """The table of passes with ``belt`` in the place of the mid-latitude band."""
    band = passes["band"].astype(str)
    kept = passes[band.isin(("low", "polar", BELTS[belt]))]
    return kept.assign(band=kept["band"].astype(str).replace({BELTS[belt]: "mid"}))


def added_block(rows: pd.DataFrame, passes: pd.DataFrame, belt: str, *, back: bool) -> pd.DataFrame:
    """The segments of ``belt`` that lead into the passes of the polar block, under its names."""
    table = _in_the_middle(passes, belt)
    blocks = lagged_blocks(rows, exchanged_roles(table) if back else table)
    names = {str(c): str(c).replace("mid_", "polar_", 1) for c in blocks}
    names = {c: name for c, name in names.items() if c.startswith(_BLANK[:2])}
    return blocks[list(names)].rename(columns=names).set_axis(rows.index)


def scan(
    design: pd.DataFrame,
    turned: pd.DataFrame,
    passes: pd.DataFrame,
    config: ExperimentConfig,
    *,
    n_resamples: int = 10_000,
    learn: Storms | None = None,
    view: Callable[[pd.DataFrame], pd.DataFrame] | None = None,
) -> dict[str, pd.DataFrame]:
    """``latitudes``: gain over the base per direction, candidate and lead-time bin.

    ``latitudes_shift``: gain of the farthest candidate minus that of the middle latitudes per
    bin, and the late bin minus the early one. Intervals resample storm clusters, the same draws
    for every candidate. With ``learn`` the models are fitted on those storms and only tried on
    these. ``view`` is applied to every design, the added block included, before a model sees it.
    """
    bins = sorted(design[LEAD_BIN].astype(str).unique(), key=lambda b: float(b.split("-")[0]))
    gains: list[dict[str, object]] = []
    shifts: list[dict[str, object]] = []
    for way, candidates in CANDIDATES.items():
        back = way == "equator to pole"
        here = _designs(turned if back else design, passes, candidates, back=back, view=view)
        known = None
        if learn is not None:
            seen = learn.turned if back else learn.design
            known = _designs(seen, learn.passes, candidates, back=back, view=view)
        losses = _losses(here, known, bins, config)
        storms = losses[bins[0]].index
        for table in losses.values():
            storms = storms.intersection(table.index)
        draws = np.random.default_rng(config.test.bootstrap_seed).integers(
            0, len(storms), size=(n_resamples, len(storms))
        )
        apart = {}
        for span, table in losses.items():
            mine = table.loc[storms]
            found = {name: _gains(mine["base"], mine[name], draws) for name in candidates}
            apart[span] = found[candidates[-1]] - found[MIDDLE]
            for name, values in found.items():
                row: dict[str, object] = {"direction": way, "source_deg": name, LEAD_BIN: span}
                row |= {"n_storms": len(storms), "rmse_base": float(np.sqrt(mine["base"].mean()))}
                gains.append(row | _summary(values, "relative_rmse_reduction"))
        late, early = (np.mean([apart[span] for span in names], axis=0) for names in (LATE, EARLY))
        for span, values in [*apart.items(), (f"{LATE[0]} minus {EARLY[0]}", late - early)]:
            row = {"direction": way, "measure": f"{candidates[-1]} minus {MIDDLE}", LEAD_BIN: span}
            row |= {"n_storms": len(storms)}
            shifts.append(row | _summary(values, "difference"))
    return {"latitudes": pd.DataFrame(gains), "latitudes_shift": pd.DataFrame(shifts)}


def _designs(
    rows: pd.DataFrame,
    passes: pd.DataFrame,
    candidates: Sequence[str],
    *,
    back: bool,
    view: Callable[[pd.DataFrame], pd.DataFrame] | None = None,
) -> Iterator[tuple[str, pd.DataFrame]]:
    """The rows with the base alone, then with each candidate in the place of the polar block.

    One design at a time: with the storms of the main run, five at once take gigabytes.
    """
    rows = with_needed_terms(rows, ("B3c", "Mc")).reset_index(drop=True)
    polar = [c for c in rows.columns if c.startswith("polar_")]

    def ready(table: pd.DataFrame) -> pd.DataFrame:
        seen = table if view is None else view(table)
        # A constant column adds nothing to a standardised fit: B3c without its middle latitudes.
        return seen.assign(**{c: 0.0 for c in seen.columns if c.startswith(_BLANK)})

    yield "base", ready(rows)
    for name in candidates:
        farthest = name in (CAP, LOW)
        block = rows[polar] if farthest else added_block(rows, passes, name, back=back)
        yield name, ready(pd.concat([rows.drop(columns=polar), block], axis=1))


def _losses(
    here: Iterator[tuple[str, pd.DataFrame]],
    known: Iterator[tuple[str, pd.DataFrame]] | None,
    bins: Sequence[str],
    config: ExperimentConfig,
) -> dict[str, pd.DataFrame]:
    """Per lead-time bin the losses per storm: the base, and the base with each candidate."""
    losses: dict[str, dict[str, pd.Series]] = {span: {} for span in bins}
    for name, table in here:
        learned = None if known is None else next(known)[1]
        model = "B3c" if name == "base" else "Mc"
        way = OneWay(table, config, (model,), learned)
        for span in bins:
            losses[span][name] = way.losses([span])[model]
    return {span: pd.DataFrame(columns) for span, columns in losses.items()}


def _gains(before: pd.Series, after: pd.Series, draws: np.ndarray) -> np.ndarray:
    """The gain on the storms as they are, then on every resample of them."""
    x, y = before.to_numpy(dtype=np.float64), after.to_numpy(dtype=np.float64)
    top, bottom = (np.r_[z.mean(), z[draws].mean(axis=1)] for z in (y, x))
    return np.asarray(1.0 - np.sqrt(top / bottom))


def _summary(values: np.ndarray, name: str) -> dict[str, float]:
    low, high = np.quantile(values[1:], [0.025, 0.975])
    return {name: float(values[0]), "ci_low": float(low), "ci_high": float(high)}


__all__ = ["CANDIDATES", "added_block", "has_belts", "scan"]
