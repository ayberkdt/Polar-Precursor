"""Does the polar cap run ahead of the low latitudes, or do all latitudes share a state?

A gain over the full control (B3c) says that the polar passes know something the baseline does not.
It does not say what. If the whole thermosphere rises and falls together for a reason that the
drivers miss, every pass anywhere is one more look at that common state, and polar passes help
without the pole being ahead of anything. Two comparisons tell this apart from a polar cap that
shows now what the low latitudes will do later, and one satellite is enough for both:

*Direction.* The same experiment with the roles exchanged: low-latitude passes added to a forecast
of the polar cap. A common state helps both ways. It need not help both ways alike: the band with
the noisier passes gains more from the other. So the two gains stand side by side, and the
question is decided by the second comparison.

*Growth with lead time.* Fresh knowledge of a common state is worth most at the shortest lead time
and fades. If the pole leads by some hours, the low latitudes' own history holds what the pole
showed up to that long ago; the further ahead the forecast, the less this history says and the more
the pole adds, until the lead time reaches the delay. The measure is the gain at 150-195 minutes
minus the gain at 60-105 minutes, from pole to equator, minus the same from equator to pole, which
takes away whatever fades or grows for reasons that have no direction. Published delays below 30
degrees latitude are 180 to 300 minutes (Weimer et al. 2023).

The late window is one bin and not two because the gain falls again beyond the delay. In synthetic
years with 130 to 170 minutes built in, the wider window of 150-240 minutes misses the lead or
nearly does; in years without a lead neither window finds one (``plans/21``).

The measure is one-sided evidence. Above zero, the pole leads by hours. At zero or below, it may
still lead by less, or by signals that fade within an hour or two: the gain then falls with lead
time as that of a common state does.

Every lead time gets its own model here. The registered model has one set of coefficients for all
lead times; a polar block that is right for three hours is then wrong for one, and the gain at the
shortest lead time comes out too low.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.ladder import GROUP, LEAD_BIN, step
from polar_precursor.design.matrix import DriverFunction, build_design
from polar_precursor.experiment.pipeline import with_needed_terms
from polar_precursor.metrics.scores import of_storms, per_storm_losses
from polar_precursor.statistics.bootstrap import forecasts
from polar_precursor.validation.moments import fast_cross_validate, fast_forecast_elsewhere
from space_environment.analysis.passes import SampleConfig, build_samples

PAIRS: tuple[tuple[str, str], ...] = (("B3", "M"), ("B3c", "Mc"))
#: Lead-time bins well short of the published delays, and those that come near them.
EARLY: tuple[str, ...] = ("60-105",)
LATE: tuple[str, ...] = ("150-195",)


def span(bins: Sequence[str]) -> str:
    """The minutes that neighbouring lead-time bins cover: 60-105 and 105-150 make 60-150."""
    return f"{bins[0].split('-')[0]}-{bins[-1].split('-')[1]}"


# ----------------------------------------------------------------- roles exchanged


def exchanged_roles(passes: pd.DataFrame) -> pd.DataFrame:
    """The passes with polar and low latitudes trading places.

    What was the northern and southern polar cap becomes the ascending and descending sector of the
    target band; what were the ascending and descending low-latitude passes become the two "polar"
    ones. A mid-latitude segment is named after the low-latitude pass it leads into, so the matched
    control is again the segment crossed on the way in, and its direction says whether it leads
    towards that pass or away from it, as it does for the poles.
    """
    out = passes.copy()
    band = passes["band"].astype(str).to_numpy()
    rising = passes["direction"].astype(str).to_numpy() == "ascending"
    north = passes["hemisphere"].astype(str).to_numpy() == "north"
    out["band"] = np.select([band == "polar", band == "low"], ["low", "polar"], band)
    out["hemisphere"] = np.where(band == "polar", "both", np.where(rising, "north", "south"))
    # A rising satellite enters the low latitudes from the south and a falling one from the north;
    # "ascending" towards the "north" pass and "descending" towards the "south" one is inbound.
    away = np.where(north, "descending", "ascending")
    out["direction"] = np.select(
        [band == "polar", band == "mid"],
        [np.where(north, "ascending", "descending"), away],
        passes["direction"].astype(str).to_numpy(),
    )
    return out


def reversed_design(
    design: pd.DataFrame, passes: pd.DataFrame, storms: pd.DataFrame, config: ExperimentConfig
) -> pd.DataFrame:
    """Design rows that forecast the polar cap, for the storms and satellites of ``design``.

    Forecasts are issued at the end of low-latitude passes, with the drivers known at that moment
    (``dataset.known_at_low_ends`` puts them into the table of passes).
    """
    known = [c for c in passes.columns if c.startswith("drv_")]
    if not known:
        raise ValueError(
            "the table of passes does not say what was known at the end of each low-latitude "
            "pass; prepare the data again (ana_analiz.py hazirla)."
        )
    swapped = exchanged_roles(passes)
    keys = ["satellite", "info_storm_row"]
    parts = []
    for key, rows in design.sort_values("t0_utc").groupby(keys):
        satellite, storm_row = str(key[0]), int(float(str(key[1])))
        mine = (swapped["satellite"].astype(str) == satellite) & (swapped["storm_row"] == storm_row)
        segments = swapped[mine].sort_values("start_utc").reset_index(drop=True)
        samples = build_samples(
            segments,
            config=SampleConfig(
                lead_window_min=config.samples.lead_window_min,
                inputs_low=config.samples.inputs_low,
                inputs_polar=config.samples.inputs_polar,
            ),
        )
        if samples.empty:
            continue
        built = build_design(
            samples,
            segments,
            storms=storms.loc[[storm_row]],
            satellite=satellite,
            lead_bin_edges_min=config.samples.lead_bin_edges_min,
            drivers=_known_then(segments, known),
            inputs_low=config.samples.inputs_low,
            inputs_polar=config.samples.inputs_polar,
        )
        built["info_storm_row"] = float(storm_row)
        parts.append(built[built["t0_utc"] >= rows["t0_utc"].iloc[0]])
    if not parts:
        return pd.DataFrame()
    out = pd.concat(parts, ignore_index=True)
    covered = out.get("drv_em_valid_6h")
    if covered is not None:
        out = out[covered >= config.pool.min_driver_fraction].reset_index(drop=True)
    return out


def _known_then(segments: pd.DataFrame, columns: Sequence[str]) -> DriverFunction:
    """The drivers at the end of a pass, by the minute in which it ended."""
    told = segments[segments[list(columns)].notna().any(axis=1)]
    names = [c.removeprefix("drv_") for c in columns]
    values = told[list(columns)].to_numpy(dtype=np.float64)
    row_of = {when.floor("min"): k for k, when in enumerate(told["end_utc"])}

    def drivers(when: pd.Timestamp) -> Mapping[str, float]:
        if when not in row_of:  # outside every storm window: ``build_design`` drops the row
            return dict.fromkeys(names, float("nan"))
        return dict(zip(names, values[row_of[when]].tolist(), strict=True))

    return drivers


# ------------------------------------------------------------- gains and their contrast


def _gain(reference: np.ndarray, candidate: np.ndarray, axis: int = -1) -> np.ndarray:
    return np.asarray(1.0 - np.sqrt(candidate.mean(axis=axis) / reference.mean(axis=axis)))


def contrast(
    first: tuple[np.ndarray, np.ndarray],
    second: tuple[np.ndarray, np.ndarray],
    *,
    n_resamples: int,
    seed: int,
) -> dict[str, float]:
    """Two gains on the same storms and ``first - second``, with 95 percent storm intervals.

    Each argument holds the losses of the reference and of the candidate, one value per storm.
    ``p_one_sided`` is the share of resamples in which the difference is not positive.
    """
    n = len(first[0])
    draws = np.random.default_rng(seed).integers(0, n, size=(n_resamples, n))
    found: dict[str, float] = {"n_storms": n}
    resampled = {}
    for name, (reference, candidate) in (("first", first), ("second", second)):
        resampled[name] = _gain(reference[draws], candidate[draws])
        low, high = np.quantile(resampled[name], [0.025, 0.975])
        found |= {
            f"{name}_gain": float(_gain(reference, candidate)),
            f"{name}_ci_low": float(low),
            f"{name}_ci_high": float(high),
        }
    moved = resampled["first"] - resampled["second"]
    low, high = np.quantile(moved, [0.025, 0.975])
    return found | {
        "difference": found["first_gain"] - found["second_gain"],
        "ci_low": float(low),
        "ci_high": float(high),
        "p_one_sided": float((1 + int((moved <= 0.0).sum())) / (n_resamples + 1)),
    }


def _two(losses: pd.DataFrame, reference: str, candidate: str) -> tuple[np.ndarray, np.ndarray]:
    return (
        losses[reference].to_numpy(dtype=np.float64),
        losses[candidate].to_numpy(dtype=np.float64),
    )


@dataclass(frozen=True, slots=True)
class Storms:
    """The same storms as forecast rows in both directions, and the passes behind them."""

    design: pd.DataFrame
    turned: pd.DataFrame
    passes: pd.DataFrame


@dataclass(frozen=True, slots=True)
class OneWay:
    """The forecasts of one direction.

    Every storm is forecast by models that saw the others. With ``learn`` the models see those
    rows and none of ``design``: other storms, another satellite (``experiment.external``).
    """

    design: pd.DataFrame
    config: ExperimentConfig
    models: tuple[str, ...]
    learn: pd.DataFrame | None = None

    def losses(self, bins: Sequence[str] | None = None) -> pd.DataFrame:
        """Per-storm losses of models fitted on all lead times, or on some bins only."""
        rows, steps = _in_bins(self.design, bins), [step(m) for m in self.models]
        if self.learn is None:
            result = fast_cross_validate(rows, steps, self.config)
        else:
            known = _in_bins(self.learn, bins)
            result = fast_forecast_elsewhere(known, rows, steps, self.config)
        by_satellite = self.config.cv.satellite_models == "separate"
        return per_storm_losses(rows, result.predictions, by_satellite=by_satellite)


def _in_bins(rows: pd.DataFrame, bins: Sequence[str] | None) -> pd.DataFrame:
    if bins is None:
        return rows
    return rows[rows[LEAD_BIN].astype(str).isin(bins)].reset_index(drop=True)


def mechanism(
    design: pd.DataFrame,
    passes: pd.DataFrame,
    storms: pd.DataFrame,
    config: ExperimentConfig,
    *,
    pairs: Sequence[tuple[str, str]] = PAIRS,
    n_resamples: int = 10_000,
) -> dict[str, pd.DataFrame]:
    """``two_ways`` for a design and the table of passes behind it."""
    turned = reversed_design(design, passes, storms, config)
    return two_ways(design, turned, config, pairs=pairs, n_resamples=n_resamples)


def two_ways(
    design: pd.DataFrame,
    turned: pd.DataFrame,
    config: ExperimentConfig,
    *,
    pairs: Sequence[tuple[str, str]] = PAIRS,
    n_resamples: int = 10_000,
    learn: Storms | None = None,
    only: Collection[int] | None = None,
) -> dict[str, pd.DataFrame]:
    """Both predictions on the same storms; empty when the storms are too few to turn round.

    ``direction``       the gain each way and the difference, with the registered model.
    ``timing``          late minus early gain each way, one model per lead time. The row ``pole to
                        equator minus equator to pole`` is the measure of research question 3.
    ``direction_lead``  the gain each way per lead-time bin, one model per bin.
    ``direction_storms``  the per-storm losses behind ``timing``, to compute it again elsewhere.

    With ``learn`` all models are fitted on those storms and only tried on these. With ``only`` the
    models are the same and the losses of these clusters alone are counted.
    """
    few = config.cv.outer_folds if learn is None else 2
    if turned.empty or turned[GROUP].nunique() < few:
        return {}
    models = tuple(dict.fromkeys(m for pair in pairs for m in pair))

    def ready(rows: pd.DataFrame) -> pd.DataFrame:
        return with_needed_terms(rows, models).reset_index(drop=True)

    known = (None, None) if learn is None else (ready(learn.design), ready(learn.turned))
    ways = {
        way: OneWay(ready(rows), config, models, seen)
        for way, rows, seen in zip(
            ("pole to equator", "equator to pole"), (design, turned), known, strict=True
        )
    }
    whole = {way: side.losses() for way, side in ways.items()}
    bins = sorted(design[LEAD_BIN].astype(str).unique(), key=lambda b: float(b.split("-")[0]))
    per_bin = {way: {name: side.losses([name]) for name in bins} for way, side in ways.items()}

    def behind_it(way: str) -> int:
        """Forecasts of the late and of the early bin."""
        return sum(forecasts(table[way].loc[common]) for table in (late, early))

    def over(chosen: Sequence[str]) -> dict[str, pd.DataFrame]:
        if len(chosen) == 1 and chosen[0] in bins:  # fitted already
            return {way: tables[chosen[0]] for way, tables in per_bin.items()}
        return {way: side.losses(chosen) for way, side in ways.items()}

    late, early = over(LATE), over(EARLY)
    common = whole["pole to equator"].index
    for table in (*whole.values(), *late.values(), *early.values()):
        common = common.intersection(table.index)
    if only is not None:
        common = common[common.isin(list(only))]
        if len(common) < 2:
            return {}
        per_bin = {
            way: {name: of_storms(table, only) for name, table in tables.items()}
            for way, tables in per_bin.items()
        }
    seed = config.test.bootstrap_seed
    direction: list[dict[str, object]] = []
    timing: list[dict[str, object]] = []
    by_lead: list[dict[str, object]] = []
    for reference, candidate in pairs:
        pair: dict[str, object] = {"baseline": reference, "with_polar": candidate}
        there_, back_ = (_two(whole[way].loc[common], reference, candidate) for way in ways)
        found = contrast(there_, back_, n_resamples=n_resamples, seed=seed)
        count = sum(forecasts(whole[way].loc[common]) for way in ways)
        direction.append(pair | {"rows": count} | _named(found, _DIRECTION))
        moved = {}
        for way in ways:
            arriving, before = (
                _two(table[way].loc[common], reference, candidate) for table in (late, early)
            )
            found = contrast(arriving, before, n_resamples=n_resamples, seed=seed)
            timing.append(pair | {"direction": way, "rows": behind_it(way)} | _named(found, _LEAD))
            moved[way] = _resampled_difference(arriving, before, n_resamples=n_resamples, seed=seed)
        there, back = moved["pole to equator"], moved["equator to pole"]
        apart = there[1] - back[1]
        low, high = np.quantile(apart, [0.025, 0.975])
        timing.append(
            pair
            | {
                "direction": "pole to equator minus equator to pole",
                "rows": sum(behind_it(way) for way in ways),
                "n_storms": len(common),
                "difference": there[0] - back[0],
                "ci_low": float(low),
                "ci_high": float(high),
                "p_one_sided": float((1 + int((apart <= 0.0).sum())) / (n_resamples + 1)),
            }
        )
        by_lead += [
            {"direction": way, **pair, **row}
            for way in ways
            for row in _per_bin(per_bin[way], reference, candidate, n_resamples, seed)
        ]
    behind = [
        table[way].loc[common, list(models)].reset_index().assign(direction=way, lead_time=label)
        for way in ways
        for label, table in ((span(LATE), late), (span(EARLY), early))
    ]
    return {
        "direction": pd.DataFrame(direction),
        "timing": pd.DataFrame(timing),
        "direction_lead": pd.DataFrame(by_lead),
        "direction_storms": pd.concat(behind, ignore_index=True),
    }


def _resampled_difference(
    first: tuple[np.ndarray, np.ndarray],
    second: tuple[np.ndarray, np.ndarray],
    *,
    n_resamples: int,
    seed: int,
) -> tuple[float, np.ndarray]:
    """``first - second`` as measured and in every resample. The same seed picks the same storms."""
    n = len(first[0])
    draws = np.random.default_rng(seed).integers(0, n, size=(n_resamples, n))
    resampled = _gain(first[0][draws], first[1][draws]) - _gain(second[0][draws], second[1][draws])
    return float(_gain(*first) - _gain(*second)), resampled


def _per_bin(
    tables: Mapping[str, pd.DataFrame], reference: str, candidate: str, n_resamples: int, seed: int
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for name, table in tables.items():
        ref, cand = _two(table, reference, candidate)
        n = len(ref)
        draws = np.random.default_rng(seed).integers(0, n, size=(n_resamples, n))
        low, high = np.quantile(_gain(ref[draws], cand[draws]), [0.025, 0.975])
        rows.append(
            {
                "lead_bin": name,
                "rows": forecasts(table),
                "n_storms": n,
                "relative_rmse_reduction": float(_gain(ref, cand)),
                "ci_low": float(low),
                "ci_high": float(high),
            }
        )
    return rows


_DIRECTION = {"first": "pole_to_equator", "second": "equator_to_pole"}
_LEAD = {"first": f"{span(LATE)}_min", "second": f"{span(EARLY)}_min"}


def _named(found: Mapping[str, float], names: Mapping[str, str]) -> dict[str, object]:
    out: dict[str, object] = {}
    for key, value in found.items():
        head, _, tail = key.partition("_")
        out[f"{names[head]}_{tail}" if head in names else key] = value
    return out


__all__ = [
    "EARLY",
    "LATE",
    "PAIRS",
    "OneWay",
    "Storms",
    "contrast",
    "exchanged_roles",
    "mechanism",
    "reversed_design",
    "span",
    "two_ways",
]
