"""Synthetic years in the raw file formats, for running the real commands end to end.

``synthetic.py`` makes design frames; it cannot show that the reader of a file, the segmentation,
the cache or a path works. ``write_twin`` writes what the download scripts leave on disk: daily
density files (CDF), yearly OMNI files, the GFZ, Kyoto, Richardson-Cane and SET files and the
heating archive. The unmodified commands then run on that folder.

What is true in this world is known, and that is the point:

- the thermosphere answers the merging field with a lag that grows from the poles to the equator.
  By default ln density follows a bounded field; ``saturation=None, additive=True`` is the law of
  Liu et al. (2010), density linear in the field, and leaves ln density curved as well;
- the polar cap also carries a signal of its own that no driver shows. A share ``polar_gain`` of
  it reaches low latitudes about two and a half hours later. With ``polar_gain = 0`` polar passes
  are useless beyond the drivers, and the analysis must say so;
- with ``own_sd`` above zero low and middle latitudes vary on their own as well, unforeseeable by
  drivers and polar passes; it sets how large the errors are;
- with ``shared_sd`` above zero all latitudes vary together in a way that no driver shows, and
  nothing travels; with ``wobble_sd`` above zero the error of each instrument changes within
  hours; with ``driver_error_sd`` above zero the monitor at L1 misjudges the field that reaches
  the Earth, and every latitude answers the true one at its own pace, as do the indices that
  magnetometers on the ground measure. All three are other explanations of a gain from polar
  passes (``plans/21``);
- each satellite has a slow calibration drift that all its latitudes share;
- some storms have no L1 data in their main phase, some density records are flagged or missing.

Densities, drivers and storms are invented. Nothing computed from this folder is a finding.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd

from polar_precursor.design.drivers import L1_TO_BOW_SHOCK_KM
from space_environment.analysis.reference_density import QuietNrlmsisReference
from space_environment.io.omni import _HRO_FIELDS
from space_environment.physics.astronomy import modified_julian_date, sun_position
from space_environment.physics.coupling import merging_electric_field_mv_m
from space_environment.physics.magnetic_coordinates import add_centred_dipole
from space_environment.physics.space_weather import GfzIndexProvider

_AP = np.array(
    [0, 2, 3, 4, 5, 6, 7, 9, 12, 15, 18, 22, 27, 32, 39, 48, 56, 67, 80, 94, 111, 132, 154, 179,
     207, 236, 300, 400]
)  # fmt: skip
_FILL = -1.0e31
#: inclination (deg), altitude at the start of 2001 (km) and its loss per year, period (min), drift
#: of the local time (h/day), first LTAN (h)
_ORBITS = {
    "CHAMP": (87.25, 430.0, 12.0, 92.6, -0.0915, 14.0),
    "GRACE-A": (89.0, 506.0, 6.5, 94.3, -0.0745, 5.0),
    "GRACE-FO": (89.0, 532.0, 1.5, 94.6, -0.0745, 9.0),
}
_PRODUCT = {
    "CHAMP": ("CH_OPER_DNS_ACC_2__", "CHAMP"),
    "GRACE-A": ("GR_OPER_DNS1ACC_2__", "GRACE-A/{year}"),
    "GRACE-FO": ("GF_OPER_DNS1ACC_2__", "GRACE-FO/{year}"),
}


@dataclass(frozen=True, slots=True)
class TwinConfig:
    year: int = 2003  # the first one
    years: int = 1
    n_storms: int = 28
    #: Share of storms that follow within hours of the one before and join its cluster. In the
    #: list of Richardson and Cane 148 ejecta of 2001-2005 form 74 clusters.
    chained: float = 0.0
    polar_gain: float = 0.25
    storm_scale: float = 1.0  # field of the ejecta; smaller: more moderate storms
    response_scale: float = 1.0  # how strongly density answers the merging field
    #: polar, middle, low: strength of the answer, times ``response_scale``; how long the field is
    #: remembered; how late the answer comes (at low latitudes up to 100 min later still, by hour)
    band_scale: tuple[float, float, float] = (1.0, 1.0, 1.0)
    memory_min: tuple[float, float, float] = (120.0, 200.0, 240.0)
    lag_min: tuple[float, float, float] = (30.0, 60.0, 60.0)
    mid_share: float = 0.2
    hidden_sd: float = 0.16
    hidden_memory_min: float = 330.0
    travel_min: float = 130.0  # from the polar cap to low latitudes; up to 40 min more by hour
    own_sd: float = 0.0  # low and middle latitudes: variability that nothing else shows
    middle_own_sd: float | None = None  # middle latitudes, where they differ from the low ones
    #: polar, middle, low: what changes from one pass to the next and never travels
    rough_sd: tuple[float, float, float] = (0.0, 0.0, 0.0)
    #: low and middle latitudes: the day side goes up while the night side goes down
    side_sd: float = 0.0
    hemisphere_sd: float = 0.0  # polar cap and middle latitudes: north up, south down
    shared_sd: float = 0.0  # all latitudes at once: variability that no driver shows
    shared_memory_min: float = 330.0
    wobble_sd: float = 0.0  # one instrument at all latitudes: an error that changes within hours
    driver_error_sd: float = 0.0  # of ln(true / measured merging field), changing within hours
    driver_error_memory_min: float = 180.0
    index_error_sd: float = 0.0  # of ln AE and ln PC around what the true field makes of them
    l1_gap_share: float = 0.15  # storms that lose the solar wind for 6 to 22 hours
    drift_sd: float = 0.08  # slow calibration drift of an instrument, common to all latitudes
    saturation: float | None = 7.0  # level (mV/m) at which the response bends; None: linear
    additive: bool = False  # True: density, not its logarithm, follows the field (Liu et al. 2010)
    cadence_s: int = 30
    satellites: tuple[str, ...] = ("CHAMP", "GRACE-A")
    seed: int = 1

    @property
    def last_year(self) -> int:
        return self.year + self.years - 1


#: Errors of the size the pilot found (plans/14: B1 13.5, B2 12.9, D 26.4, B3 11.2, in 1/100 of ln
#: density; here about 13.5, 12.5, 22, 11), with the law of Liu et al. (2010).
PILOT_LIKE = TwinConfig(own_sd=0.10, drift_sd=0.22, storm_scale=0.8, saturation=None, additive=True)

#: For a density that answers the field which L1, PC and AE show together (``experiment/felt.py``).
#: CHAMP's passes in the 24 clusters of the pilot remember that field for about six hours in every
#: band, the pole at once, low latitudes about two hours later. The rest is set so that every band
#: changes from orbit to orbit, and is forecast, about as well as there
#: (``plans/kanit/dunya_ayari_2026-12-29.py``). What is hidden in the polar cap reaches the middle
#: latitudes in full; ``polar_gain`` decides whether any of it goes on to the low ones.
MEASURED_LIKE = replace(
    PILOT_LIKE,
    polar_gain=0.0,
    band_scale=(2.0, 2.4, 2.6),
    memory_min=(360.0, 360.0, 360.0),
    lag_min=(0.0, 30.0, 60.0),
    hidden_sd=0.12,
    mid_share=1.0,
    own_sd=0.03,
    rough_sd=(0.10, 0.05, 0.02),
    side_sd=0.06,
    hemisphere_sd=0.07,
)


def red_noise(rng: np.random.Generator, n: int, tau: float) -> np.ndarray:
    """Stationary first-order noise of unit variance with memory ``tau`` steps."""
    return _memory(rng.normal(size=n), tau) / np.sqrt(
        (1 - np.exp(-1 / tau)) / (1 + np.exp(-1 / tau))
    )


def _memory(x: np.ndarray, tau: float, lag: int = 0) -> np.ndarray:
    """Causal exponential mean with memory ``tau`` steps, ``lag`` steps late; zero before."""
    before = np.concatenate([[0.0], x])
    out = pd.Series(before).ewm(alpha=1.0 - np.exp(-1.0 / tau), adjust=False).mean().to_numpy()[1:]
    return out if lag == 0 else np.concatenate([np.full(lag, out[0]), out[:-lag]])


@dataclass(frozen=True, slots=True)
class States:
    """What moves the density, on a regular grid of times."""

    times: pd.DatetimeIndex
    merging: np.ndarray  # the field that reaches the Earth; the monitor may see another
    forcing: dict[str, np.ndarray]  # the true merging field as each band remembers it
    hidden: np.ndarray  # polar cap
    rough: np.ndarray  # (3, n): polar cap, middle, low; gone within half an hour
    own: np.ndarray  # (2, n): low and middle latitudes
    sides: np.ndarray  # (3, n): day against night, dawn against dusk, north against south
    shared: np.ndarray  # every latitude at once
    wobble: dict[str, np.ndarray]  # satellite: error of its instrument


def make_states(
    config: TwinConfig, times: pd.DatetimeIndex, merging: np.ndarray, rng: np.random.Generator
) -> States:
    """The states for a merging field without gaps. Signals beyond the drivers come from ``rng``
    and from generators of their own, so that switching one on leaves the others as they were."""
    n = len(times)
    per_min = pd.Timedelta(1, unit="m") / (times[1] - times[0])  # steps in a minute
    tau = 330.0 * per_min
    activity = 0.35 + np.minimum(_memory(merging, 360.0 * per_min) / 3.0, 1.3)
    hidden = config.hidden_sd * activity * red_noise(rng, n, config.hidden_memory_min * per_min)
    extra = np.random.default_rng([config.seed, 2])
    middle_sd = config.own_sd if config.middle_own_sd is None else config.middle_own_sd
    own = np.stack([red_noise(extra, n, tau) for _ in range(2)])
    own = np.array([[config.own_sd], [middle_sd]]) * activity * own
    slow = config.shared_memory_min * per_min
    shared = (
        config.shared_sd * activity * red_noise(np.random.default_rng([config.seed, 3]), n, slow)
    )

    def three(kind: int, memory: float) -> np.ndarray:
        seeds = ([config.seed, kind, k] for k in range(3))
        return np.stack([red_noise(np.random.default_rng(seed), n, memory) for seed in seeds])

    rough = np.reshape(config.rough_sd, (3, 1)) * activity * three(10, 30.0 * per_min)
    uneven = (config.side_sd, config.side_sd, config.hemisphere_sd)
    sides = np.reshape(uneven, (3, 1)) * activity * three(11, 1440.0 * per_min)
    wobble = {
        name: config.wobble_sd * red_noise(np.random.default_rng([config.seed, 4, k]), n, tau)
        for k, name in enumerate(config.satellites)
    }
    true = merging * true_over_measured(config, times)
    forcing = {}
    for band, memory in zip(("polar", "middle", "low"), config.memory_min, strict=True):
        level, field = config.saturation, _memory(true, memory * per_min)
        forcing[band] = field if level is None else level * np.tanh(field / level)
    return States(times, true, forcing, hidden, rough, own, sides, shared, wobble)


def true_over_measured(config: TwinConfig, times: pd.DatetimeIndex) -> np.ndarray:
    """What the monitor misses, as a factor of mean one that remembers some hours."""
    if config.driver_error_sd <= 0.0:
        return np.ones(len(times))
    memory = config.driver_error_memory_min * pd.Timedelta(1, unit="m") / (times[1] - times[0])
    slip = red_noise(np.random.default_rng([config.seed, 8]), len(times), memory)
    return np.asarray(np.exp(config.driver_error_sd * slip - config.driver_error_sd**2 / 2.0))


@dataclass(frozen=True, slots=True)
class World:
    """Everything that is true, on a regular minute grid."""

    config: TwinConfig
    minutes: pd.DatetimeIndex
    solar_wind: pd.DataFrame
    merging: np.ndarray  # as the monitor measures it
    symh: np.ndarray
    states: States
    storms: pd.DataFrame


def make_world(config: TwinConfig) -> World:
    rng = np.random.default_rng(config.seed)
    begin, stop = f"{config.year}-01-01", f"{config.last_year + 1}-01-01"
    minutes = pd.date_range(begin, stop, freq="min", tz="UTC", inclusive="left")
    n = len(minutes)
    speed = 410.0 + 55.0 * red_noise(rng, n, 2 * 1440.0)
    by, bz = 2.6 * red_noise(rng, n, 70.0), 2.2 * red_noise(rng, n, 60.0)
    density = np.exp(1.6 + 0.35 * red_noise(rng, n, 400.0))
    storms = _storm_times(config, rng)
    since = (minutes - minutes[0]) / pd.Timedelta(1, unit="m")
    gap = np.zeros(n, dtype=bool)
    for _, storm in storms.iterrows():
        a, b, c = (
            int((storm[k] - minutes[0]) / pd.Timedelta(1, unit="m"))
            for k in ("disturbance", "icme_start", "icme_end")
        )
        t = np.asarray(since)
        sheath, cloud = (t >= a) & (t < b), (t >= b) & (t < c)
        jump = float(rng.uniform(80.0, 380.0)) * storm["strength"] ** 0.5
        speed += np.where(t >= a, jump * np.exp(-np.clip(t - a, 0, None) / (1.6 * 1440)), 0.0)
        for field in (by, bz):
            field[sheath] *= 3.2
        density[sheath] *= 3.0
        phase = np.clip((t - b) / max(c - b, 1), 0.0, 1.0)
        turn = float(rng.uniform(0.45, 0.8))
        south = np.where(phase < turn, -np.sin(np.pi * phase / turn), 0.5 * np.sin(phase * 3.0))
        bz[cloud] = (9.0 * storm["strength"] * south + 0.6 * bz)[cloud]
        by[cloud] = (4.0 * storm["strength"] * np.cos(3.0 * phase) + 0.7 * by)[cloud]
        if rng.random() < config.l1_gap_share:
            start = a + int(rng.integers(0, 240))
            gap[start : start + int(rng.integers(360, 1300))] = True
    merging = np.asarray(merging_electric_field_mv_m(speed, by, bz))
    symh = _ring_current(speed, bz * true_over_measured(config, minutes), density)
    states = make_states(config, minutes, np.asarray(merging), rng)
    wind = pd.DataFrame(
        {
            "flow_speed_km_s": speed,
            "by_gsm_nt": by,
            "bz_gsm_nt": bz,
            "b_magnitude_nt": np.sqrt(by**2 + bz**2 + 9.0),
            "proton_density_cm3": density,
            "flow_pressure_npa": 1.6726e-6 * density * speed**2,
            "gap": gap,
        },
        index=minutes,
    )
    return World(config, minutes, wind, merging, symh, states, storms)


def _storm_times(config: TwinConfig, rng: np.random.Generator) -> pd.DataFrame:
    first = pd.Timestamp(f"{config.year}-01-14", tz="UTC")
    spacing = (346.0 + 365.25 * (config.years - 1)) / config.n_storms
    rows: list[dict[str, object]] = []
    previous_end = first
    for k in range(config.n_storms):
        begin = first + pd.Timedelta(k * spacing + rng.uniform(0.0, 0.2 * spacing), unit="D")
        if k == 1:  # one pair close enough to be merged into a cluster
            begin = previous_end + pd.Timedelta(30, unit="h")
        elif k > 1 and config.chained > 0.0 and rng.random() < config.chained:
            begin = previous_end + pd.Timedelta(float(rng.uniform(3.0, 20.0)), unit="h")
        begin = begin.floor("min")
        start = begin + pd.Timedelta(int(rng.integers(360, 840)), unit="m")
        end = start + pd.Timedelta(int(rng.integers(1080, 1980)), unit="m")
        previous_end = end
        strength = config.storm_scale * float(np.clip(rng.lognormal(0.25, 0.55), 0.55, 4.5))
        rows.append(
            {"disturbance": begin, "icme_start": start, "icme_end": end, "strength": strength}
        )
    return pd.DataFrame(rows)


def _ring_current(speed: np.ndarray, bz: np.ndarray, density: np.ndarray) -> np.ndarray:
    """SYM-H-like index: O'Brien and McPherron (2000) at five-minute steps."""
    vbs = np.maximum(-bz, 0.0) * speed * 1.0e-3
    source = np.where(vbs > 0.49, -4.4 * (vbs - 0.49), 0.0)[::5] / 12.0
    decay = 2.40 * np.exp(9.74 / (4.69 + vbs[::5]))
    out = np.empty(len(source))
    value = 0.0
    for i, (q, tau) in enumerate(zip(source, decay, strict=True)):
        value += q - value / (12.0 * tau)
        out[i] = value
    pressure = 1.6726e-6 * density * speed**2
    return np.repeat(out, 5)[: len(speed)] + 7.26 * np.sqrt(pressure) - 11.0


# --------------------------------------------------------------------- raw files


def write_twin(root: Path, config: TwinConfig | None = None) -> World:
    """Write the raw files of the world under ``root/data/raw`` and return the truth."""
    cfg = config or TwinConfig()
    raw = root / "data/raw"
    world = make_world(cfg)
    rng = np.random.default_rng(cfg.seed + 1)
    _write_omni(world, raw / "omni/yearly_min", rng)
    gfz = raw / "gfz/Kp_ap_Ap_SN_F107_since_1932.txt"
    flux = _write_gfz(world, gfz, raw / "gfz/Hp30_ap30_complete_series.txt", rng)
    _write_kyoto(world, raw / "kyoto")
    _write_catalogue(world, raw / "catalog/icmetable2.xlsx")
    _write_jb2008(world, flux, raw / "set")
    _write_heating(world, raw / "heating/Heating_DeltaT.h5")
    reference = QuietNrlmsisReference(GfzIndexProvider.from_file(gfz))
    for satellite in cfg.satellites:
        _write_density(world, satellite, reference, raw / "density", rng)
    truth = {**asdict(cfg), "note": "synthetic world; nothing computed from it is a finding"}
    (root / "data/ikiz.json").write_text(json.dumps(truth, indent=2), encoding="utf-8")
    return world


def _write_omni(world: World, folder: Path, rng: np.random.Generator) -> None:
    import pyarrow as pa
    from pyarrow import csv

    n = len(world.minutes)
    wind = world.solar_wind
    felt = world.states.merging
    ae = 70.0 + 170.0 * _memory(felt, 15.0, 25) * np.exp(0.12 * red_noise(rng, n, 30.0))
    ae = np.minimum(ae, 6000.0)  # higher than any real storm has gone
    values: dict[str, np.ndarray] = {
        "year": np.asarray(world.minutes.year),
        "day_of_year": np.asarray(world.minutes.dayofyear),
        "hour": np.asarray(world.minutes.hour),
        "minute": np.asarray(world.minutes.minute),
        "ae_nt": np.round(ae),
        "al_nt": -np.round(0.65 * ae),
        "au_nt": np.round(0.35 * ae),
        "sym_h_nt": np.round(world.symh),
        "pc_n": 0.3 + 0.8 * _memory(felt, 10.0, 20) + 0.2 * red_noise(rng, n, 20.0),
    }
    if world.config.index_error_sd > 0.0:
        sd = world.config.index_error_sd
        for number, names in enumerate((("ae_nt", "al_nt", "au_nt"), ("pc_n",))):
            slip = red_noise(np.random.default_rng([world.config.seed, 9, number]), n, 60.0)
            for name in names:
                values[name] = values[name] * np.exp(sd * slip - sd**2 / 2.0)
    for name in wind.columns.drop("gap"):
        values[name] = np.where(wind["gap"], np.nan, wind[name])
    values["timeshift_s"] = np.round(L1_TO_BOW_SHOCK_KM / values["flow_speed_km_s"])
    columns = {}
    for name, fill in _HRO_FIELDS:
        column = np.asarray(values.get(name, np.full(n, np.nan)), dtype=np.float64)
        if fill is not None:
            column = np.where(np.isnan(column), float(fill), np.round(column, 2))
        whole = fill is None or (isinstance(fill, int) and np.all(column == np.round(column)))
        columns[name] = column.astype(np.int64) if whole else column
    folder.mkdir(parents=True, exist_ok=True)
    options = csv.WriteOptions(include_header=False, delimiter=" ", quoting_style="none")
    for year in range(world.config.year, world.config.last_year + 1):
        mine = values["year"] == year
        table = pa.table({name: column[mine] for name, column in columns.items()})
        csv.write_csv(table, folder / f"omni_min{year}.asc", options)


def _kp_step(merging: np.ndarray) -> np.ndarray:
    """Position in the table of 28 Kp steps."""
    kp = np.minimum(0.7 + 1.9 * np.maximum(merging, 0.0) ** 0.75, 9.0)
    return np.asarray(np.round(3.0 * kp), dtype=np.int64)


def _write_gfz(world: World, daily: Path, half_hourly: Path, rng: np.random.Generator) -> pd.Series:
    first, last = world.config.year, world.config.last_year
    days = pd.date_range(f"{first - 1}-10-01", f"{last + 1}-03-31", freq="D", tz="UTC")
    flux = (
        125.0
        + 18.0 * np.sin(2 * np.pi * np.arange(len(days)) / 27.0)
        + 6.0 * red_noise(rng, len(days), 5.0)
    )
    lagged = _memory(world.states.merging, 40.0, 20)
    by_slot = pd.Series(lagged, index=world.minutes)
    three = (
        by_slot.resample("3h")
        .mean()
        .reindex(pd.date_range(days[0], periods=8 * len(days), freq="3h"), fill_value=0.8)
    )
    steps = _kp_step(three.to_numpy()).reshape(-1, 8)
    lines = ["# synthetic, not GFZ data"]
    for i, day in enumerate(days):
        kp = " ".join(f"{s / 3:6.3f}" for s in steps[i])
        ap = " ".join(f"{_AP[s]:4d}" for s in steps[i])
        number = (day - pd.Timestamp("1932-01-01", tz="UTC")).days
        lines.append(
            f"{day:%Y %m %d} {number} {number}.5 2300  1 {kp} {ap} "
            f"{round(float(_AP[steps[i]].mean())):5d} {40:3d} {flux[i]:8.1f} {flux[i]:8.1f} 2"
        )
    daily.parent.mkdir(parents=True, exist_ok=True)
    daily.write_text("\n".join(lines) + "\n", encoding="utf-8")
    half = (
        by_slot.resample("30min")
        .mean()
        .reindex(pd.date_range(days[0], periods=48 * len(days), freq="30min"), fill_value=0.8)
    )
    half_steps = _kp_step(half.to_numpy())
    rows = ["# synthetic, not GFZ data"]
    for when, step in zip(pd.DatetimeIndex(half.index), half_steps, strict=True):
        hour = when.hour + when.minute / 60.0
        rows.append(
            f"{when:%Y %m %d} {hour:4.1f} {hour + 0.25:5.2f} 0.0 0.0 {step / 3:6.3f} "
            f"{_AP[step]:4d} 2"
        )
    half_hourly.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return pd.Series(flux, index=days)


def _write_kyoto(world: World, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    first, last = world.config.year, world.config.last_year
    info = {
        "HAPI": "3.3.1",
        "status": {"code": 1200, "message": "OK"},
        "startDate": f"{first}-01-01T00:29:30Z",
        "stopDate": f"{last + 1}-01-01T00:29:30Z",
        "cadence": "PT1H",
        "timeStampLocation": "center",
        "parameters": [
            {"name": "Time", "type": "isotime", "units": "UTC", "fill": None, "length": 24},
            {"name": "dstValue", "type": "integer", "units": "nT", "fill": "99999"},
            {"name": "versionCode", "type": "integer", "units": None, "fill": None},
        ],
    }
    series = "hour_dst_final" if last <= 2020 else "hour_dst"  # as the server has them
    (folder / f"{series}_info.json").write_text(json.dumps(info), encoding="utf-8")
    hourly = pd.Series(world.symh, index=world.minutes).resample("h").mean()
    lines = [f"{t:%Y-%m-%dT%H}:29:30Z,{round(v)},20" for t, v in hourly.items()]
    name = f"{series}_{first}0101_{last + 1}0101.csv"
    (folder / name).write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_catalogue(world: World, path: Path) -> None:
    import openpyxl

    book = openpyxl.Workbook()
    sheet = book.active
    header = ["Disturbance Y/M/D (UT)", "ICME Start", "ICME End", *(f"c{k}" for k in range(3, 17))]
    sheet.append(header)
    for _, storm in world.storms.iterrows():
        times = [f"{storm[k]:%Y/%m/%d %H%M}" for k in ("disturbance", "icme_start", "icme_end")]
        sheet.append([*times, *(["..."] * 6), 1, 100, 500, 550, 12, 2, -100, 700])
    path.parent.mkdir(parents=True, exist_ok=True)
    book.save(path)


def _write_jb2008(world: World, flux: pd.Series, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    smooth = flux.rolling(81, center=True, min_periods=20).mean()
    lines = ["# synthetic, not SET data"]
    for day, value in flux.items():
        when = pd.Timestamp(str(day))
        mean = float(smooth.loc[when])
        pairs = " ".join(f"{k * value:5.1f} {k * mean:5.1f}" for k in (1.0, 0.95, 0.97, 0.99))
        julian = 2400000.5 + (when - pd.Timestamp("1858-11-17", tz="UTC")).days + 0.5
        lines.append(f"  {when.year} {when.dayofyear:3d}   {julian:.1f} {pairs}  1111")
    (folder / "SOLFSMY.TXT").write_text("\n".join(lines) + "\n", encoding="ascii")
    change = 45.0 + 95.0 * 5.0 * np.tanh(_memory(world.states.merging, 180.0, 60) / 5.0)
    hourly = pd.Series(change, index=world.minutes).resample("3h").mean().resample("h").ffill()
    hourly = hourly.reindex(world.minutes[::60]).ffill()
    rows = []
    for stamp, part in hourly.groupby(world.minutes[::60].floor("D")):
        when = pd.Timestamp(str(stamp))
        values = "".join(f" {round(v):4d}" for v in part)
        rows.append(f"DTC {when.year} {when.dayofyear:3d}{values}")
    (folder / "DTCFILE.TXT").write_text("\n".join(rows) + "\n", encoding="ascii")


def _write_heating(world: World, path: Path) -> None:
    import h5py

    path.parent.mkdir(parents=True, exist_ok=True)
    stamps = world.minutes[::4]
    power = 60.0 * _memory(world.merging, 10.0, 20)[::4]
    with h5py.File(path, "w") as handle:
        handle["MJTIMES"] = modified_julian_date(stamps)
        handle["JHNORTH"] = power
        handle["JHSOUTH"] = 0.8 * power
        handle["DELTAT"] = 55.0 * _memory(world.merging, 500.0, 40)[::4]
        handle["OKFLAG"] = (~world.solar_wind["gap"].to_numpy()[::4]).astype(np.int64)


def density_field(
    config: TwinConfig, states: States, track: pd.DataFrame, *, gain: float | None = None
) -> np.ndarray:
    """``ln(rho / rho_ref)`` of the thermosphere along a track, without instrument errors."""
    share = config.polar_gain if gain is None else gain

    def at(series: np.ndarray, lag: np.ndarray | float) -> np.ndarray:
        return _at(states, series, track.index, lag)

    def response(x: np.ndarray) -> np.ndarray:
        return np.log1p(np.maximum(x, 0.0)) if config.additive else x

    local = track["local_solar_time_h"].to_numpy(dtype=np.float64)
    latitude = np.abs(track["qd_latitude_deg"].to_numpy(dtype=np.float64))
    slow = 1.0 - np.exp(-(((local - 7.0 + 12.0) % 24.0 - 12.0) ** 2) / 8.0)  # dawn answers first
    cusp = 0.12 * np.exp(-(((track["mlt_h"].to_numpy(dtype=np.float64) - 12.0) / 1.5) ** 2))
    scale, forcing = config.response_scale * np.asarray(config.band_scale), states.forcing
    late = config.lag_min
    polar = response(0.15 * scale[0] * at(forcing["polar"], late[0]))
    polar = polar + at(states.hidden, 0.0) + cusp
    polar = polar + at(states.rough[0], 0.0)
    middle = response(0.13 * scale[1] * at(forcing["middle"], late[1]))
    middle = middle + config.mid_share * at(states.hidden, 45.0) + at(states.own[1], 0.0)
    middle = middle + at(states.rough[1], 0.0)
    low = response(0.11 * scale[2] * at(forcing["low"], late[2] + 100.0 * slow))
    travel = config.travel_min + 40.0 * slow
    low = low + share * at(states.hidden, travel) + at(states.own[0], 0.0)
    low = low + at(states.rough[2], 0.0)
    hour = 2.0 * np.pi * (local - 15.0) / 24.0
    side = at(states.sides[0], 0.0) * np.cos(hour) + at(states.sides[1], 0.0) * np.sin(hour)
    north = np.sign(track["qd_latitude_deg"].to_numpy(dtype=np.float64)) * at(states.sides[2], 0.0)
    polar, middle, low = polar + north, middle + north + side, low + side
    w_polar = 1.0 / (1.0 + np.exp(-(latitude - 59.0) / 2.5))
    w_low = 1.0 / (1.0 + np.exp((latitude - 36.0) / 2.5))
    shape = 0.08 * np.cos(2.0 * np.pi * (local - 15.0) / 24.0)
    bands = w_polar * polar + w_low * low + np.clip(1.0 - w_polar - w_low, 0.0, 1.0) * middle
    return np.asarray(shape + bands + at(states.shared, 0.0))


def _at(
    states: States, series: np.ndarray, times: pd.Index, lag_min: np.ndarray | float = 0.0
) -> np.ndarray:
    minute = pd.Timedelta(1, unit="m")
    grid = np.asarray((states.times - states.times[0]) / minute, dtype=np.float64)
    when = np.asarray((pd.DatetimeIndex(times) - states.times[0]) / minute, dtype=np.float64)
    return np.asarray(np.interp(when - lag_min, grid, series))


def instrument_wobble(states: States, satellite: str, times: pd.Index) -> np.ndarray:
    """Error of the instrument that changes within hours, in ln density."""
    return _at(states, states.wobble[satellite], times)


def orbit(satellite: str, times: pd.DatetimeIndex) -> pd.DataFrame:
    """Circular orbit whose local time drifts like that of the named satellite."""
    inclination, altitude, loss, period, drift, first = _ORBITS[satellite]
    mjd = modified_julian_date(times)
    start = float(modified_julian_date(pd.DatetimeIndex([pd.Timestamp("2001-01-01", tz="UTC")]))[0])
    day = mjd - start
    u = 2.0 * np.pi * day * 1440.0 / period
    i = np.radians(inclination)
    latitude = np.degrees(np.arcsin(np.sin(i) * np.sin(u)))
    along = np.degrees(np.arctan2(np.cos(i) * np.sin(u), np.cos(u)))
    local = (first + drift * day + along / 15.0) % 24.0
    hours = (mjd % 1.0) * 24.0
    longitude = ((local - hours) * 15.0 + 180.0) % 360.0 - 180.0
    height = altitude - loss * day / 365.25
    return pd.DataFrame(
        {
            "latitude_deg": latitude,
            "longitude_deg": longitude,
            "altitude_m": 1000.0 * (height + 8.0 * np.sin(u) ** 2),
            "local_solar_time_h": local,
        },
        index=times,
    )


def _write_density(
    world: World,
    satellite: str,
    reference: QuietNrlmsisReference,
    folder: Path,
    rng: np.random.Generator,
) -> None:
    cfg = world.config
    prefix, sub = _PRODUCT[satellite]
    days: set[pd.Timestamp] = set()
    for _, storm in world.storms.iterrows():
        first = (storm["disturbance"] - pd.Timedelta(6, unit="h")).floor("D")
        last = (storm["icme_end"] + pd.Timedelta(24, unit="h")).floor("D")
        days.update(pd.date_range(first, last, freq="D"))
    span = 400 + 366 * (cfg.years - 1)
    drift = cfg.drift_sd * (red_noise(rng, span, 25.0) + float(rng.normal(0.0, 1.0)))
    per_day = 86400 // cfg.cadence_s
    for day in sorted(days):
        inside = cfg.year <= day.year <= cfg.last_year
        if not inside or rng.random() < 0.01:  # the archive has holes too
            continue
        times = pd.date_range(day, periods=per_day, freq=f"{cfg.cadence_s}s")
        track = add_centred_dipole(orbit(satellite, times))
        nodes = np.unique(
            np.append(np.arange(0, per_day, max(1, 120 // cfg.cadence_s)), per_day - 1)
        )
        quiet = reference.density(
            times[nodes],
            *(track[c].to_numpy()[nodes] for c in ("latitude_deg", "longitude_deg", "altitude_m")),
        )
        log_ref = np.interp(np.arange(per_day), nodes, np.log(quiet))
        since = (day - world.minutes[0]).days + 1
        bias = float(np.interp(since, np.arange(span), drift))
        noise = 0.035 * red_noise(rng, per_day, 90.0 / cfg.cadence_s) + rng.normal(
            0, 0.008, per_day
        )
        truth = density_field(cfg, world.states, track)
        wobble = instrument_wobble(world.states, satellite, times)
        density = np.exp(log_ref + truth + bias + wobble + noise)
        flag = np.zeros(per_day, dtype=np.int8)
        if rng.random() < 0.15:
            start = int(rng.integers(0, per_day - 1))
            flag[start : start + int(rng.integers(600, 2400) // cfg.cadence_s)] = 1
        holes = rng.random(per_day) < 0.0005
        density[holes] = _FILL
        flag[holes] = 127
        out = folder / sub.format(year=day.year)
        out.mkdir(parents=True, exist_ok=True)
        stamp = f"{day:%Y%m%d}"
        _write_cdf(
            out / f"{prefix}{stamp}T000000_{stamp}T235959_0001.cdf", satellite, track, density, flag
        )


def _write_cdf(
    path: Path, satellite: str, track: pd.DataFrame, density: np.ndarray, flag: np.ndarray
) -> None:
    from cdflib import cdfepoch
    from cdflib.cdfwrite import CDF

    parts = np.array([[t.year, t.month, t.day, t.hour, t.minute, t.second, 0] for t in track.index])
    path.unlink(missing_ok=True)
    cdf = CDF(path, cdf_spec={"Compressed": False}, delete=True)
    cdf.write_globalattrs(
        {
            "TIME SYSTEM": {0: "UTC"},
            "SATELLITE": {0: satellite},
            "PROCESSING_TIME": {0: "synthetic"},
            "SOFTWARE_VERSION": {0: "polar_precursor.twin"},
        }
    )

    def put(name: str, kind: int, data: np.ndarray, fill: float) -> None:
        spec = {
            "Variable": name,
            "Data_Type": kind,
            "Num_Elements": 1,
            "Rec_Vary": True,
            "Dim_Sizes": [],
        }
        cdf.write_var(spec, var_attrs={"FILLVAL": [fill, _KINDS[kind]]}, var_data=data)

    put("time", 31, np.asarray(cdfepoch.compute_epoch(parts), dtype=np.float64), _FILL)
    for name, column in (
        ("altitude", "altitude_m"),
        ("latitude", "latitude_deg"),
        ("longitude", "longitude_deg"),
        ("local_solar_time", "local_solar_time_h"),
    ):
        put(name, 45, track[column].to_numpy(dtype=np.float64), _FILL)
    put("density", 45, density, _FILL)
    put("density_orbitmean", 45, density, _FILL)
    put("validity_flag", 41, flag, 127)
    put("validity_flag_orbitmean", 41, flag, 127)
    cdf.close()


_KINDS = {31: "CDF_EPOCH", 45: "CDF_DOUBLE", 41: "CDF_BYTE"}


def solar_declination(times: pd.DatetimeIndex) -> np.ndarray:
    return sun_position(modified_julian_date(times))[1]


__all__ = [
    "States",
    "TwinConfig",
    "World",
    "density_field",
    "instrument_wobble",
    "make_states",
    "make_world",
    "orbit",
    "red_noise",
    "write_twin",
]
