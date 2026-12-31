"""Is what lies on disk what the analysis takes it for? A look at every raw file, blind.

``missing_inputs`` says whether the files are there; this module opens them. It counts, and
compares with what the provider's description and the orbit allow: days, records, steps, holes,
flags, altitudes, latitudes, coverage of the years. It never relates one latitude to another, nor
density to anything else, so it can run on the storms that the pre-registration keeps closed.

Every check gives rows with ``problem``: empty when nothing is wrong.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig
from polar_precursor.experiment.dataset import FILE_PREFIX, daily_files
from polar_precursor.experiment.inputs import Paths, dst_series, omni_year, years_of
from space_environment.analysis.catalog import read_richardson_cane
from space_environment.io.gfz import read_gfz_hpo
from space_environment.io.set_jb2008 import read_dtcfile, read_solfsmy
from space_environment.io.toleos import read_dns_acc_cdf
from space_environment.io.weimer_heating import read_heating_deltat
from space_environment.physics.space_weather import GfzIndexProvider

#: Altitudes (km) that each satellite passed through in the years of the study, with a margin.
ALTITUDES_KM = {
    "CHAMP": (220.0, 500.0),
    "GRACE-A": (320.0, 540.0),
    "GRACE-B": (320.0, 540.0),
    "GRACE-FO": (380.0, 540.0),
}
#: Highest latitude of each orbit: the inclination, taken from the nearer pole.
TOP_LATITUDE = {"CHAMP": 87.3, "GRACE-A": 89.0, "GRACE-B": 89.0, "GRACE-FO": 89.0}
#: kg/m3; outside of this no thermosphere between 220 and 540 km has been seen.
DENSITIES = (1.0e-15, 1.0e-10)
#: OMNI columns with the range that a real minute can have.
SOLAR_WIND = {
    "bz_gsm_nt": (-100.0, 100.0),
    "by_gsm_nt": (-100.0, 100.0),
    "flow_speed_km_s": (150.0, 2500.0),
    "proton_density_cm3": (0.0, 200.0),
    "sym_h_nt": (-600.0, 200.0),
    "ae_nt": (0.0, 6000.0),
    "pc_n": (-100.0, 100.0),  # -64 mV/m on 29 October 2003 is real
}


def inspect_day(path: Path, satellite: str, *, cadence_s: float | None = None) -> dict[str, object]:
    """One daily density file. ``cadence_s``: the step expected; None takes the file's own."""
    prefix = FILE_PREFIX[satellite]
    day = path.name[len(prefix) : len(prefix) + 8]
    row: dict[str, object] = {"satellite": satellite, "day": day, "file": path.name}
    try:
        track = read_dns_acc_cdf(path)
    except Exception as problem:  # noqa: BLE001 - the CDF reader raises whatever the bytes lead to
        return {**row, "problem": f"unreadable: {type(problem).__name__}: {problem}"}
    times = pd.DatetimeIndex(track.index)
    problems: list[str] = []
    begin = pd.Timestamp(day, tz="UTC")
    if not (times[0] >= begin and times[-1] < begin + pd.Timedelta(1, unit="D")):
        problems.append(f"times {times[0]:%Y-%m-%d %H:%M} to {times[-1]:%Y-%m-%d %H:%M}")
    steps = np.asarray((times[1:] - times[:-1]) / pd.Timedelta(1, unit="s"), dtype=np.float64)
    step = float(np.median(steps)) if len(steps) else float("nan")
    if cadence_s is not None and not np.isclose(step, cadence_s, atol=0.01):
        problems.append(f"step {step:g} s instead of {cadence_s:g} s")
    altitude = track["altitude_m"].to_numpy(np.float64) / 1000.0
    low, high = ALTITUDES_KM[satellite]
    if not (np.nanmin(altitude) >= low and np.nanmax(altitude) <= high):
        problems.append(f"altitude {np.nanmin(altitude):.0f} to {np.nanmax(altitude):.0f} km")
    top = float(np.nanmax(np.abs(track["latitude_deg"].to_numpy(np.float64))))
    if top > TOP_LATITUDE[satellite] + 0.5:
        problems.append(f"latitude up to {top:.1f} deg")
    local = track["local_solar_time_h"].to_numpy(np.float64)
    if np.nanmin(local) < 0.0 or np.nanmax(local) > 24.0:
        problems.append("local time outside 0 to 24 h")
    flag = track["validity_flag"]
    good = (flag == 0).fillna(False).to_numpy(bool)
    density = track["density_kg_m3"].to_numpy(np.float64)
    odd = int((good & ~((density > DENSITIES[0]) & (density < DENSITIES[1]))).sum())
    if odd:
        problems.append(f"{odd} records marked good hold no possible density")
    row |= {
        "records": len(track),
        "step_s": step,
        "holes": int((steps > 1.5 * step).sum()),
        "good_share": float(good.mean()),
        "name_in_file": str(track.attrs.get("satellite", "?")),
        "version": str(track.attrs.get("software_version", "?")),
        "problem": "; ".join(problems),
    }
    return row


def density_days(
    paths: Paths, config: ExperimentConfig, *, log: Callable[[str], None] = print
) -> pd.DataFrame:
    """Every density file of the satellites in use; a file that differs from its kind is named."""
    rows: list[dict[str, object]] = []
    for satellite in config.storms.satellites:
        files = daily_files(paths.density(satellite), satellite)
        for i, path in enumerate(files.values(), start=1):
            rows.append(inspect_day(path, satellite))
            if i % 200 == 0 or i == len(files):
                log(f"{satellite}: {i}/{len(files)} files")
    table = pd.DataFrame(rows)
    if table.empty or "step_s" not in table:
        return table
    for _, part in table.groupby("satellite"):
        for column, what in (("step_s", "step"), ("name_in_file", "satellite name")):
            usual = part[column].dropna().mode()
            if len(usual):
                other = part.index[part[column].notna() & (part[column] != usual.iloc[0])]
                for row in other:
                    note = f"{what} {part.at[row, column]} where the others have {usual.iloc[0]}"
                    table.at[row, "problem"] = "; ".join(
                        filter(None, [str(table.at[row, "problem"]), note])
                    )
    return table


def by_year(days: pd.DataFrame) -> pd.DataFrame:
    """Files, records and flags per satellite and year."""
    if days.empty:
        return days
    table = days.assign(year=days["day"].str[:4].astype(int), bad=days["problem"].ne(""))
    return (
        table.groupby(["satellite", "year"])
        .agg(
            files=("file", "size"),
            records=("records", "sum"),
            holes=("holes", "sum"),
            good_share=("good_share", "mean"),
            files_with_a_problem=("bad", "sum"),
        )
        .reset_index()
    )


def _stop(config: ExperimentConfig) -> pd.Timestamp:
    """First midnight after the period; it need not lie at the end of a year."""
    return pd.Timestamp(config.storms.period_end, tz="UTC") + pd.Timedelta(1, unit="D")


def solar_wind_years(paths: Paths, config: ExperimentConfig) -> pd.DataFrame:
    """Minutes, holes and impossible values of each OMNI year, up to the end of the period.

    The file of a running year has all its minutes; those that lie ahead are empty.
    """
    rows = []
    for year in years_of(config):
        row: dict[str, object] = {"year": year, "problem": ""}
        try:
            table = omni_year(paths, year)
        except (OSError, ValueError) as problem:
            rows.append({**row, "problem": f"unreadable: {problem}"})
            continue
        problems = []
        minutes = pd.date_range(
            f"{year}-01-01", f"{year + 1}-01-01", freq="min", tz="UTC", inclusive="left"
        )
        if not table.index.equals(minutes.rename(table.index.name)):
            problems.append(f"{len(table)} minutes instead of {len(minutes)}")
        table, minutes = table[table.index < _stop(config)], minutes[minutes < _stop(config)]
        for name, (low, high) in SOLAR_WIND.items():
            values = table[name].dropna()
            row[f"{name}_missing"] = 1.0 - len(values) / len(minutes)
            odd = int(((values < low) | (values > high)).sum())
            if odd:
                problems.append(f"{name}: {odd} minutes outside {low:g} to {high:g}")
        coupling = table[["bz_gsm_nt", "by_gsm_nt", "flow_speed_km_s"]].notna().all(axis=1)
        row["longest_hole_h"] = _longest_run(~coupling.to_numpy()) / 60.0
        if (coupling.mean()) < 0.5:
            problems.append("more than half of the merging field is missing")
        rows.append({**row, "problem": "; ".join(problems)})
    return pd.DataFrame(rows)


def years_with_copied_dst(paths: Paths, config: ExperimentConfig) -> list[int]:
    """Years whose "Dst" is the hourly mean of SYM-H under another name.

    Two networks of stations and two pairs of hands: the final Dst and the rounded mean of SYM-H
    give the same number in one hour out of twenty (2001-2005). A stand-in made from SYM-H, which
    a rehearsal may use while the download from Kyoto is missing, agrees in all of them.
    """
    dst = dst_series(paths, config)["dst_nt"]
    year_of = pd.DatetimeIndex(dst.index).year
    copied = []
    for year in years_of(config):
        hourly = omni_year(paths, year)["sym_h_nt"].resample("1h").mean().round()
        both = pd.concat([hourly, dst[year_of == year]], axis=1, join="inner").dropna()
        if len(both) and float((both.iloc[:, 0] == both.iloc[:, 1]).mean()) > 0.5:
            copied.append(year)
    return copied


def _longest_run(mask: np.ndarray) -> int:
    edges = np.flatnonzero(np.diff(np.concatenate([[False], mask, [False]]).astype(np.int8)))
    return int((edges[1::2] - edges[::2]).max()) if len(edges) else 0


def storm_day_list(paths: Paths, config: ExperimentConfig) -> pd.DatetimeIndex:
    """Days that some storm window touches, from the storm list alone (no solar wind needed)."""
    years = years_of(config)
    listed = read_richardson_cane(paths.storm_list).between(years[0], years[-1])
    events = sorted(
        (event for event in listed if pd.Timestamp(event.disturbance_utc) < _stop(config)),
        key=lambda event: event.disturbance_utc,
    )
    begins = [pd.Timestamp(event.disturbance_utc) for event in events]
    days: set[pd.Timestamp] = set()
    for i, event in enumerate(events):
        end = pd.Timestamp(event.icme_end_utc) + pd.Timedelta(24, unit="h")
        if i + 1 < len(events):
            end = min(end, begins[i + 1])
        # six hours before, twice: the first forecasts look back; five hours after: their targets
        first = begins[i] - pd.Timedelta(12, unit="h")
        last = end + pd.Timedelta(5, unit="h")
        days.update(pd.date_range(first.floor("D"), last.floor("D"), freq="D"))
    return pd.DatetimeIndex(sorted(days))


def index_series(paths: Paths, config: ExperimentConfig) -> pd.DataFrame:
    """Do the indices, the storm list and the optional files cover the whole period?"""
    years = years_of(config)
    begin, stop = f"{years[0]}-01-01", f"{_stop(config):%Y-%m-%d}"
    rows: list[dict[str, object]] = []

    def add(name: str, count: int, *, problem: str = "", note: str = "") -> None:
        rows.append({"series": name, "count": count, "problem": problem, "note": note})

    def covers(name: str, times: pd.DatetimeIndex, freq: str) -> None:
        wanted = pd.date_range(begin, stop, freq=freq, tz="UTC", inclusive="left")
        gaps = wanted.difference(times.floor(freq))
        lost = ""
        if len(gaps):
            lost = f"{len(gaps)} of {len(wanted)} missing, first {gaps[0]:%Y-%m-%d %H:%M}"
        add(name, len(wanted) - len(gaps), problem=lost)

    def attempt(name: str, there: bool, read: Callable[[], None]) -> None:
        if not there:
            add(name, 0, problem="not on disk")
            return
        try:
            read()
        except Exception as problem:  # noqa: BLE001 - one broken file must not hide the others
            add(name, 0, problem=f"{type(problem).__name__}: {problem}")

    def geomagnetic() -> None:
        records = GfzIndexProvider.from_file(paths.gfz, geomagnetic="measured").table.records
        covers("Kp, ap", pd.DatetimeIndex([r.day for r in records if None not in r.ap]), "D")

    def flux() -> None:
        """NRLMSIS takes the flux of the day before; without it the preparation stops."""
        provider = GfzIndexProvider.from_file(paths.gfz, geomagnetic="measured")
        days = storm_day_list(paths, config)
        without = []
        for day in days:
            try:
                provider.get(day.to_pydatetime())
            except ValueError:
                without.append(day)
        table = provider.table.records
        until = _stop(config)
        lost = sum(
            years[0] <= r.day.year and r.day < until and r.f107_obs_sfu is None for r in table
        )
        bursts = [d for d in provider.f107_replaced_days if years[0] <= d.year <= years[-1]]
        add(
            "F10.7 on storm days",
            len(days) - len(without),
            problem=f"undefined on {', '.join(f'{d:%Y-%m-%d}' for d in without)}"
            if without
            else "",
            note=f"{lost} days of the period have no flux; {len(bursts)} radio bursts replaced",
        )

    def half_hourly() -> None:
        covers("Hp30", pd.DatetimeIndex([r.start for r in read_gfz_hpo(paths.hpo)]), "30min")

    def dst() -> None:
        table = dst_series(paths, config)["dst_nt"].dropna()  # refuses a series with holes
        wanted = pd.date_range(begin, stop, freq="h", tz="UTC", inclusive="left")
        lost = len(wanted.difference(pd.DatetimeIndex(table.index)))
        add(
            "Dst",
            len(wanted) - lost,
            note=f"{lost} hours of provisional values absent" * (lost > 0),
        )

    def solar() -> None:
        covers("JB2008 solar indices", pd.DatetimeIndex(read_solfsmy(paths.solfsmy).index), "D")

    def storm_heat() -> None:
        covers("JB2008 DTC", pd.DatetimeIndex(read_dtcfile(paths.dtcfile).index), "h")

    def heating() -> None:
        table = read_heating_deltat(
            paths.heating,
            start=pd.Timestamp(begin, tz="UTC").to_pydatetime(),
            stop=pd.Timestamp(stop, tz="UTC").to_pydatetime(),
        )
        if table.empty:
            add("W05 heating", 0, note="the archive ends before these years; no question 5")
        else:
            covers("W05 heating", pd.DatetimeIndex(table.index), "h")

    def storms() -> None:
        listed = read_richardson_cane(paths.storm_list).between(years[0], years[-1])
        found = [e for e in listed if pd.Timestamp(e.disturbance_utc) < _stop(config)]
        counts = pd.Series([event.disturbance_utc.year for event in found]).value_counts()
        empty = [year for year in years if year not in counts.index]
        add("storm list", len(found), problem=f"no ejecta in {empty}" if empty else "")

    attempt("Kp, ap", paths.gfz.exists(), geomagnetic)
    attempt("F10.7 on storm days", paths.gfz.exists() and paths.storm_list.exists(), flux)
    attempt("Hp30", paths.hpo.exists(), half_hourly)
    attempt("Dst", paths.dst_info.exists() or paths.dst_best_info.exists(), dst)
    attempt("storm list", paths.storm_list.exists(), storms)
    attempt("JB2008 solar indices", paths.solfsmy.exists(), solar)
    attempt("JB2008 DTC", paths.dtcfile.exists(), storm_heat)
    attempt("W05 heating", paths.heating.exists(), heating)
    return pd.DataFrame(rows)


__all__ = [
    "by_year",
    "density_days",
    "index_series",
    "inspect_day",
    "solar_wind_years",
    "storm_day_list",
    "years_with_copied_dst",
]
