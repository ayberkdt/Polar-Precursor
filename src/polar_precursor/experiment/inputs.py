"""From the raw files to the prepared tables: where they lie, what is missing, how they join.

``Paths`` names every file below one root, so the same code runs on the project folder and on a
synthetic one (``polar_precursor.twin``). ``prepare`` builds the storm catalogue over the whole
period, then the design and the passes per satellite and block of two years, and scores nothing.
It can be interrupted: every storm is cached. A stored storm is built again when a day of density
arrives later or when solar wind or indices of its years change.

Some files are optional. Without the SET files there is no JB2008, without the heating archive no
layer ``heat``; what was absent is written to ``hazirlik.json`` beside the tables, so that a later
reader does not take a missing comparison for a negative one.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.design.drivers import (
    CombinedDrivers,
    SolarWindAhead,
    delay_from_l1,
    one_minute_earlier,
)
from polar_precursor.design.matrix import (
    DESIGN_VERSION,
    INTENSITY_ORDER,
    DriverFunction,
    cluster_classes,
)
from polar_precursor.experiment.dataset import (
    DensityStandIn,
    Extras,
    StormCoverage,
    build_tables,
    daily_files,
    storm_days,
    storm_window,
    write_parquet,
)
from polar_precursor.experiment.memory import DriverMemory
from space_environment.analysis.catalog import build_storm_catalog, read_richardson_cane
from space_environment.analysis.empirical_models import (
    Dtm2020Model,
    EmpiricalModel,
    Jb2008Model,
    LiuStormResponse,
    StormNrlmsis,
    ThreeHourly,
    jb2008_available,
    swami_available,
)
from space_environment.analysis.features import DriverFeatureBuilder
from space_environment.analysis.high_latitude_features import (
    AURORAL_COLUMNS,
    AuroralFeatureBuilder,
    HeatingFeatureBuilder,
)
from space_environment.analysis.index_features import IndexFeatureBuilder
from space_environment.analysis.passes import DEFAULT_BANDS, Band
from space_environment.analysis.reference_density import QuietNrlmsisReference
from space_environment.io.gfz import HpoRecord, read_gfz_hpo
from space_environment.io.kyoto import read_kyoto_dst_hapi
from space_environment.io.omni import read_omni_hro
from space_environment.io.set_jb2008 import read_dtcfile, read_solfsmy
from space_environment.io.weimer_heating import read_heating_deltat
from space_environment.physics.shock import detect_shocks
from space_environment.physics.space_weather import GfzIndexProvider
from space_environment.physics.storm_phase import threshold_window

#: First and last year with density data per satellite.
SATELLITE_YEARS: dict[str, tuple[int, int]] = {
    "CHAMP": (2001, 2010),
    "GRACE-A": (2002, 2015),
    "GRACE-FO": (2018, 2026),
}
#: The 46-column frame of one year takes 185 MB; only these are used.
OMNI_COLUMNS = [
    "bz_gsm_nt",
    "by_gsm_nt",
    "b_magnitude_nt",
    "flow_speed_km_s",
    "proton_density_cm3",
    "flow_pressure_npa",
    "sym_h_nt",
    "timeshift_s",
    *AURORAL_COLUMNS,
]
_CATALOG_COLUMNS = ["sym_h_nt", "bz_gsm_nt", "flow_speed_km_s", "proton_density_cm3"]
#: The first storm of a block sees the end of the year before: averages reach back 57 h, but the
#: last shock can lie weeks behind.
OVERLAP = pd.Timedelta(45, unit="D")
#: A storm belongs to the year it begins in; one that runs into January needs the days after.
SPILL = pd.Timedelta(20, unit="D")
YEARS_PER_BLOCK = 2  # the solar wind of a block and its features take about a gigabyte
#: Last year of the final Dst, and the share of hours that may be absent from the values after it.
DST_FINAL_UNTIL, DST_HOLES = 2020, 0.01
#: No feature of a block looks further than this beyond its solar wind (81-day mean of F10.7).
REACH = pd.Timedelta(120, unit="D")
PACKAGES = {
    "apexpy": "quasi-dipole latitudes (plans/04); without it they would silently be geographic",
    "pymsis": "reference density",
    "cdflib": "density files",
    "openpyxl": "storm list",
    "pyarrow": "parquet files",
}


@dataclass(frozen=True, slots=True)
class Paths:
    """Every input and output below one root folder."""

    root: Path
    raw: Path = field(init=False)
    derived: Path = field(init=False)
    work: Path = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "raw", self.root / "data/raw")
        object.__setattr__(self, "derived", self.root / "data/derived")
        object.__setattr__(self, "work", self.root / "results/ana")

    @property
    def gfz(self) -> Path:
        return self.raw / "gfz/Kp_ap_Ap_SN_F107_since_1932.txt"

    @property
    def hpo(self) -> Path:
        return self.raw / "gfz/Hp30_ap30_complete_series.txt"

    @property
    def dst_info(self) -> Path:
        return self.raw / "kyoto/hour_dst_final_info.json"

    @property
    def dst_best_info(self) -> Path:
        """Of the series that goes on where the final one ends: provisional, then real-time."""
        return self.raw / "kyoto/hour_dst_info.json"

    @property
    def storm_list(self) -> Path:
        return self.raw / "catalog/icmetable2.xlsx"

    @property
    def solfsmy(self) -> Path:
        return self.raw / "set/SOLFSMY.TXT"

    @property
    def dtcfile(self) -> Path:
        return self.raw / "set/DTCFILE.TXT"

    @property
    def heating(self) -> Path:
        return self.raw / "heating/Heating_DeltaT.h5"

    @property
    def results(self) -> Path:
        return self.root / "results"

    def with_tables_in(self, folder: Path) -> Paths:
        """The same raw files and caches; ``prepare`` writes its tables to ``folder``."""
        other = Paths(self.root)
        object.__setattr__(other, "work", folder)
        return other

    def omni(self, year: int) -> Path:
        return self.raw / f"omni/yearly_min/omni_min{year}.asc"

    def omni_cache(self, year: int) -> Path:
        return self.derived / f"omni_min/omni_min{year}.parquet"

    def density(self, satellite: str) -> Path:
        return self.raw / "density" / satellite

    def prepared(self, name: str) -> Path:
        return self.work / name


def years_of(config: ExperimentConfig) -> range:
    first = pd.Timestamp(config.storms.period_start).year
    return range(first, pd.Timestamp(config.storms.period_end).year + 1)


def blocks_of(config: ExperimentConfig) -> list[tuple[int, int]]:
    years = years_of(config)
    return [(y, min(y + YEARS_PER_BLOCK - 1, years[-1])) for y in years[::YEARS_PER_BLOCK]]


def missing_inputs(
    paths: Paths, config: ExperimentConfig, *, magnetic: str = "quasi-dipole"
) -> list[str]:
    """Every required package, file and Dst year that is absent, before a long run finds out."""
    absent = [
        f"package {name}: {why}"
        for name, why in PACKAGES.items()
        if importlib.util.find_spec(name) is None
        and not (name == "apexpy" and magnetic == "dipole")
    ]
    wanted = [paths.gfz, paths.hpo, paths.storm_list]
    wanted += [paths.density(name) for name in config.storms.satellites]
    wanted += [paths.omni(y) for y in years_of(config) if not paths.omni_cache(y).exists()]
    absent += [f"file {path}" for path in wanted if not path.exists()]
    try:
        dst_series(paths, config)
    except (FileNotFoundError, ValueError) as problem:
        absent.append(f"data {problem}")
    return absent


def optional_inputs(paths: Paths) -> dict[str, bool]:
    """What the comparisons can use beyond the required files."""
    return {
        "JB2008 (raw/set)": jb2008_available()
        and paths.solfsmy.exists()
        and paths.dtcfile.exists(),
        "W05 heating (raw/heating)": paths.heating.exists()
        and importlib.util.find_spec("h5py") is not None,
        "DTM2020 (package swami)": swami_available(),
        "gradient boosting (package scikit-learn)": importlib.util.find_spec("sklearn") is not None,
    }


def inputs_fingerprint(paths: Paths, config: ExperimentConfig) -> str:
    """Changes when raw files are added, removed or rewritten, or settings or packages change.

    The prepared tables carry the value they were made with, so a later step can tell whether they
    are still the ones it would get. A false alarm costs minutes: the storms are cached.
    """
    files = sorted(
        (path.relative_to(paths.raw).as_posix(), path.stat().st_size, int(path.stat().st_mtime))
        for path in paths.raw.rglob("*")
        if path.is_file()
    )
    facts = [DESIGN_VERSION, config.digest(), optional_inputs(paths), files]
    return hashlib.sha256(json.dumps(facts).encode("utf-8")).hexdigest()[:16]


def days_on_disk(paths: Paths, config: ExperimentConfig, storms: pd.DataFrame) -> pd.DataFrame:
    """Density days that the storm windows need and those present, per satellite and year."""
    rows = []
    for satellite in config.storms.satellites:
        first, last = SATELLITE_YEARS[satellite]
        present = daily_files(paths.density(satellite), satellite)
        needed = {
            day
            for _, storm in storms.iterrows()
            if first <= storm["disturbance_utc"].year <= last
            for day in storm_days(*storm_window(storm))
        }
        for year in sorted({day.year for day in needed}):
            days = [day.strftime("%Y%m%d") for day in needed if day.year == year]
            rows.append((satellite, year, len(days), sum(day in present for day in days)))
    return pd.DataFrame(rows, columns=["satellite", "year", "days_needed", "days_found"])


def _say_days(table: pd.DataFrame, log: Callable[[str], None]) -> None:
    for satellite, part in table.groupby("satellite", sort=False):
        text = (
            f"{satellite}: {part['days_found'].sum()} of {part['days_needed'].sum()} storm days "
            "on disk"
        )
        gaps = part[part["days_found"] < part["days_needed"]]
        if len(gaps):
            lost = gaps["days_needed"] - gaps["days_found"]
            text += "; absent: " + ", ".join(
                f"{year} ({n})" for year, n in zip(gaps["year"], lost, strict=True)
            )
            text += (
                f". scripts/indir_champ_pencereleri.py {gaps['year'].min()} {gaps['year'].max()} "
                f"--satellite {satellite} fetches them; a day without a product stays absent"
            )
        log(text)


def omni_year(paths: Paths, year: int) -> pd.DataFrame:
    """The used columns of one OMNI year; from parquet after the first reading."""
    cache, source = paths.omni_cache(year), paths.omni(year)
    newer = source.exists() and cache.exists() and source.stat().st_mtime > cache.stat().st_mtime
    if cache.exists() and not newer:
        frame = pd.read_parquet(cache)
        if set(OMNI_COLUMNS) <= set(frame.columns):
            return frame
    frame = read_omni_hro(source, cadence="1min")[OMNI_COLUMNS]
    cache.parent.mkdir(parents=True, exist_ok=True)
    draft = cache.with_name(cache.name + ".part")
    frame.to_parquet(draft)
    draft.replace(cache)
    return frame


def omni_block(paths: Paths, config: ExperimentConfig, first: int, last: int) -> pd.DataFrame:
    """The years of a block with a margin on both sides, so that where blocks end cannot matter."""
    years = years_of(config)
    parts = [omni_year(paths, year) for year in range(first, last + 1)]
    if first > years[0]:
        before = omni_year(paths, first - 1)
        parts.insert(0, before[before.index >= before.index[-1] - OVERLAP])
    if last < years[-1]:
        after = omni_year(paths, last + 1)
        parts.append(after[after.index < after.index[0] + SPILL])
    return pd.concat(parts)


def dst_series(paths: Paths, config: ExperimentConfig) -> pd.DataFrame:
    """Kyoto Dst from every period file in the folder; refuses a series with holes.

    The final series ends in 2020. After it stands the best that there is, provisional and then
    real-time values; where both have an hour the final one counts. Those values may lack an hour
    here and there: a forecast that wanted it finds nothing (``latest_complete_hour``), and never
    an older value.
    """
    folder = paths.raw / "kyoto"
    files = [(path, paths.dst_info) for path in sorted(folder.glob("hour_dst_final_*_*.csv"))]
    files += [(path, paths.dst_best_info) for path in sorted(folder.glob("hour_dst_[0-9]*.csv"))]
    if not files:
        raise FileNotFoundError(f"no hour_dst_final_*.csv in {folder}.")
    table = pd.concat([read_kyoto_dst_hapi(path, info) for path, info in files])
    table = table[~table.index.duplicated()].sort_index()
    begin = f"{years_of(config)[0]}-01-01"
    stop = pd.Timestamp(config.storms.period_end) + pd.Timedelta(1, unit="D")
    wanted = pd.date_range(begin, f"{stop:%Y-%m-%d}", freq="h", tz="UTC", inclusive="left")
    missing = wanted.difference(pd.DatetimeIndex(table.index))
    settled = missing.year <= DST_FINAL_UNTIL
    if settled.any() or len(missing) > DST_HOLES * (wanted.year > DST_FINAL_UNTIL).sum():
        raise ValueError(
            f"Dst lacks {len(missing)} hours ({missing[0]:%Y-%m-%d} to {missing[-1]:%Y-%m-%d}). "
            f"Download them with scripts/indir_dst.py {missing[0].year} {missing[-1].year}."
        )
    return table


def three_hourly_ap(provider: GfzIndexProvider) -> pd.Series:
    table = ThreeHourly.of(provider, "ap")
    index = pd.date_range(
        pd.Timestamp(table.first).tz_localize("UTC"), periods=len(table.values), freq="3h"
    )
    return pd.Series(table.values, index=index)


def build_catalog(
    paths: Paths, config: ExperimentConfig, provider: GfzIndexProvider
) -> pd.DataFrame:
    """One catalogue over the whole period, so that cluster numbers never restart."""
    years = years_of(config)
    omni = pd.concat([omni_year(paths, year)[_CATALOG_COLUMNS] for year in years])
    storms = build_storm_catalog(
        read_richardson_cane(paths.storm_list).between(years[0], years[-1]),
        omni,
        cluster_gap_h=config.cv.buffer_h,
        min_symh_coverage=config.storms.min_symh_coverage,
    )
    storms["cluster_class"] = storms["cluster"].map(cluster_classes(storms))
    ap = three_hourly_ap(provider)
    window = storms.groupby("cluster").agg(
        begin=("disturbance_utc", "min"), end=("window_end_utc", "max")
    )
    limits = {
        cluster: threshold_window(ap, row["begin"], row["end"])
        for cluster, row in window.iterrows()
    }
    for position, name in enumerate(("ap80_first_utc", "ap80_last_utc")):
        storms[name] = pd.to_datetime(
            storms["cluster"].map({c: pair[position] for c, pair in limits.items()}), utc=True
        )
    return storms


def index_tables(
    provider: GfzIndexProvider, hpo: Sequence[HpoRecord], dst: pd.DataFrame
) -> list[pd.DataFrame]:
    """The index files as tables over time, for ``content_digest``."""
    days, halves = provider.table.records, hpo
    return [
        pd.DataFrame(
            [(r.f107_obs_sfu, *r.ap) for r in days],
            index=pd.DatetimeIndex([r.day for r in days]),
            dtype=np.float64,
        ),
        pd.DataFrame(
            {"ap30": [r.ap30 for r in halves]},
            index=pd.DatetimeIndex([r.start for r in halves]),
            dtype=np.float64,
        ),
        dst[["dst_nt"]],
    ]


def content_digest(
    begin: pd.Timestamp, end: pd.Timestamp, tables: Sequence[pd.DataFrame | pd.Series]
) -> str:
    """Digest of the values between two moments. Files that merely grow at the end keep it."""
    digest = hashlib.sha256()
    for table in tables:
        part = table[(table.index >= begin) & (table.index <= end)]
        digest.update(pd.util.hash_pandas_object(part).to_numpy().tobytes())
    return digest.hexdigest()[:16]


def make_extras(
    paths: Paths,
    omni: pd.DataFrame,
    drivers: DriverFeatureBuilder,
    provider: GfzIndexProvider,
    *,
    magnetic: str = "quasi-dipole",
    bands: tuple[Band, ...] = DEFAULT_BANDS,
    with_dtm: bool = False,
    with_models: bool = True,
    whole_minutes: bool = False,
    tables: Sequence[pd.DataFrame] = (),
) -> Extras:
    """Layers and published models for one block of years, as far as their files are there.

    ``tables`` are the ``index_tables`` that the drivers were made from. What only the comparisons
    need (the models, the solar wind known ahead at L1) stays out with ``with_models = False``.
    """
    seen: list[pd.DataFrame | pd.Series] = [omni, *tables]
    reference = QuietNrlmsisReference(provider)
    layers: dict[str, DriverFunction] = {"aur": AuroralFeatureBuilder(omni)}
    if with_models:
        layers["l1"] = SolarWindAhead(drivers, delay_from_l1(omni))
    if whole_minutes:
        layers = {name: one_minute_earlier(layer) for name, layer in layers.items()}
    available = optional_inputs(paths)
    if available["W05 heating (raw/heating)"]:
        table = read_heating_deltat(
            paths.heating,
            start=omni.index[0].to_pydatetime(),
            stop=omni.index[-1].to_pydatetime(),
        )
        day = pd.Timedelta(1, unit="D")
        if len(table) and table.index[-1] >= omni.index[-1] - day:  # the archive ends in 2019
            layers["heat"] = HeatingFeatureBuilder(table)
            seen.append(table)
    models: list[EmpiricalModel] = [StormNrlmsis(provider)]
    if available["JB2008 (raw/set)"]:
        solar, storm_heat = read_solfsmy(paths.solfsmy), read_dtcfile(paths.dtcfile)
        models.append(Jb2008Model(solar, storm_heat))
        seen += [solar, storm_heat]
    memory = drivers.memory("em_mem_3h")
    models.append(LiuStormResponse(memory.shift(1) if whole_minutes else memory, reference))
    if with_dtm and available["DTM2020 (package swami)"]:
        models.append(Dtm2020Model(provider))
    return Extras(
        layers=layers,
        models=tuple(models) if with_models else (),
        bands=bands,
        magnetic=magnetic,
        track_cache=paths.derived / "track_cache",
        inputs=content_digest(omni.index[0] - REACH, omni.index[-1] + REACH, seen),
    )


@dataclass(frozen=True, slots=True)
class Prepared:
    design: pd.DataFrame
    coverage: pd.DataFrame
    storms: pd.DataFrame
    passes: pd.DataFrame
    notes: dict[str, object]


def prepare(
    paths: Paths,
    config: ExperimentConfig,
    *,
    magnetic: str = "quasi-dipole",
    bands: tuple[Band, ...] = DEFAULT_BANDS,
    with_dtm: bool = False,
    with_models: bool = True,
    suffix: str = "",
    stand_in: DensityStandIn | None = None,
    memory: DriverMemory | None = None,
    log: Callable[[str], None] = print,
) -> Prepared:
    """Build and store catalogue, design, coverage and passes. No score is computed.

    ``suffix`` names a variant (other latitude bands, or an invented density); its tables lie
    beside the main ones. ``with_models = False`` leaves out what the research questions do
    without: the published density models and the solar wind known ahead at L1. ``memory`` carries
    the drivers from one invented density to the next on the same storms; such storms are not
    cached.
    """
    if stand_in is not None and not suffix:
        raise ValueError("tables with an invented density need a suffix of their own.")
    fingerprint = inputs_fingerprint(paths, config)
    dst = dst_series(paths, config)
    provider = GfzIndexProvider.from_file(paths.gfz, geomagnetic="measured")
    storms = build_catalog(paths, config, provider)
    log(f"catalogue: {len(storms)} ICMEs, {storms['cluster'].nunique()} clusters")
    paths.work.mkdir(parents=True, exist_ok=True)
    storms.to_csv(paths.prepared("storms.csv"))
    # Clusters below the pool's class never enter it; their designs are not built.
    wanted = INTENSITY_ORDER[INTENSITY_ORDER.index(config.pool.min_class) :]
    chosen = storms[storms["cluster_class"].isin(wanted)]
    days = days_on_disk(paths, config, chosen)
    days.to_csv(paths.prepared("days.csv"), index=False)
    _say_days(days, log)
    hpo = read_gfz_hpo(paths.hpo)
    indices = IndexFeatureBuilder(provider, hpo=hpo, dst=dst)
    tables = index_tables(provider, hpo, dst)
    reference = QuietNrlmsisReference(provider)
    designs, coverages, passes = [], [], []
    names: dict[str, list[str]] = {}
    for first, last in blocks_of(config):

        def block(first: int = first, last: int = last) -> tuple[DriverFunction, Extras]:
            omni = omni_block(paths, config, first, last)
            solar_wind = DriverFeatureBuilder(omni, shocks=detect_shocks(omni))
            whole = config.drivers.whole_minutes
            known = CombinedDrivers(solar_wind=solar_wind, indices=indices, whole_minutes=whole)
            return known, make_extras(
                paths,
                omni,
                solar_wind,
                provider,
                magnetic=magnetic,
                bands=bands,
                with_dtm=with_dtm,
                with_models=with_models,
                whole_minutes=whole,
                tables=tables,
            )

        drivers, extras = block() if memory is None else memory.block((first, last), block)
        extras = replace(extras, stand_in=stand_in)
        names = {
            "layers": sorted(extras.layers),
            "models": [model.label for model in extras.models],
        }
        year = chosen["disturbance_utc"].dt.year
        for satellite in config.storms.satellites:
            begin, stop = SATELLITE_YEARS[satellite]
            rows = chosen.index[(year >= max(first, begin)) & (year <= min(last, stop))]
            if not len(rows):
                continue
            count = [0]

            def tick(record: StormCoverage, count: list[int] = count, n: int = len(rows)) -> None:
                count[0] += 1
                if count[0] % 10 == 0 or count[0] == n:
                    log(f"  {count[0]}/{n} storms, last {record.start:%Y-%m-%d}")

            log(f"{satellite} {first}-{last}: {len(rows)} storms")
            built = build_tables(
                storms,
                cdf_dir=paths.density(satellite),
                satellite=satellite,
                reference_model=reference,
                drivers=drivers,
                oracle_drivers=drivers,
                config=config,
                extras=extras,
                storm_rows=list(rows),
                cache_dir=paths.derived / "design_cache" / satellite if memory is None else None,
                progress=tick,
            )
            coverages.append(built.coverage.assign(satellite=satellite))
            if not built.design.empty:
                designs.append(built.design)
                passes.append(built.passes)
        if memory is not None:
            memory.forget_the_files()
    if not designs:
        raise ValueError("no storm window holds a density file; see data/README.md.")
    design = pd.concat(designs, ignore_index=True)
    coverage = pd.concat(coverages, ignore_index=True)
    passed = pd.concat(passes, ignore_index=True)
    labels = sorted(set(coverage["magnetic"]) - {"none", "?"})
    notes: dict[str, object] = {
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "design_version": DESIGN_VERSION,
        "config": config.name,
        "config_digest": config.digest()[:12],
        "inputs": fingerprint,
        "bands": [f"{b.name} {b.lower_deg:g}-{b.upper_deg:g}" for b in bands],
        "magnetic": labels,
        "density": "files" if stand_in is None else stand_in.label,
        "optional_inputs": optional_inputs(paths),
        "rows": len(design),
        "clusters": int(design["group"].nunique()),
        **names,
    }
    write_parquet(passed, paths.prepared(f"passes{suffix}.parquet"))
    coverage.to_csv(paths.prepared(f"coverage{suffix}.csv"), index=False)
    paths.prepared(f"hazirlik{suffix}.json").write_text(
        json.dumps(notes, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    write_parquet(design, paths.prepared(f"design{suffix}.parquet"))
    return Prepared(design, coverage, storms, passed, notes)


_STORM_TIMES = (
    "disturbance_utc",
    "window_end_utc",
    "min_symh_utc",
    "onset_utc",
    "ap80_first_utc",
    "ap80_last_utc",
)


def read_storms(path: Path) -> pd.DataFrame:
    """A catalogue table written by ``prepare``, with its times."""
    storms = pd.read_csv(path, index_col=0)
    for name in _STORM_TIMES:
        if name in storms.columns:
            storms[name] = pd.to_datetime(storms[name], utc=True, format="ISO8601")
    return storms


def is_current(
    paths: Paths, config: ExperimentConfig, *, suffix: str = "", density: str = "files"
) -> bool:
    """Whether the prepared tables are those that ``prepare`` would write now."""
    notes = paths.prepared(f"hazirlik{suffix}.json")
    if not notes.exists() or not paths.prepared(f"design{suffix}.parquet").exists():
        return False
    found = json.loads(notes.read_text(encoding="utf-8"))
    return bool(
        found.get("inputs") == inputs_fingerprint(paths, config)
        and found.get("density", "files") == density
    )


def load_prepared(paths: Paths, *, suffix: str = "") -> Prepared:
    if not paths.prepared(f"design{suffix}.parquet").exists():
        raise FileNotFoundError(
            f"{paths.prepared(f'design{suffix}.parquet')} is missing: run 'ana_analiz.py hazirla'."
        )
    storms = read_storms(paths.prepared("storms.csv"))
    coverage = pd.read_csv(paths.prepared(f"coverage{suffix}.csv"))
    coverage["start"] = pd.to_datetime(coverage["start"], utc=True, format="ISO8601")
    passes_file = paths.prepared(f"passes{suffix}.parquet")
    notes_file = paths.prepared(f"hazirlik{suffix}.json")
    return Prepared(
        pd.read_parquet(paths.prepared(f"design{suffix}.parquet")),
        coverage,
        storms,
        pd.read_parquet(passes_file) if passes_file.exists() else pd.DataFrame(),
        json.loads(notes_file.read_text(encoding="utf-8")) if notes_file.exists() else {},
    )


def link_passes(passes: pd.DataFrame, design: pd.DataFrame) -> pd.DataFrame:
    """The passes of the satellite-storm windows that occur in ``design``."""
    keys = pd.MultiIndex.from_arrays(
        [design["satellite"].astype(str), design["info_storm_row"].astype(np.int64)]
    ).unique()
    mine = pd.MultiIndex.from_arrays(
        [passes["satellite"].astype(str), passes["storm_row"].astype(np.int64)]
    )
    return passes[mine.isin(keys)].reset_index(drop=True)


__all__ = [
    "OMNI_COLUMNS",
    "PACKAGES",
    "SATELLITE_YEARS",
    "Paths",
    "Prepared",
    "blocks_of",
    "build_catalog",
    "days_on_disk",
    "dst_series",
    "inputs_fingerprint",
    "is_current",
    "link_passes",
    "load_prepared",
    "make_extras",
    "missing_inputs",
    "omni_block",
    "omni_year",
    "optional_inputs",
    "prepare",
    "read_storms",
    "three_hourly_ap",
    "years_of",
]
