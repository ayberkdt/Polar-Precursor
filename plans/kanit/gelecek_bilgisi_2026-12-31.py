"""Öngörü anından sonraki her şey bozulunca hangi girdi değişiyor? Ana havuzun gerçek dosyalarında.

    PYTHONPATH=src python plans/kanit/gelecek_bilgisi_2026-12-31.py <kök> <ana havuzun tasarımı> [n]

Her kümeden bir fırtına penceresi (en çok satırı olan), her pencerede bir kesme anı: bir öngörü anı,
pencerenin ortalarında. Pencere iki kez kurulur. İkincisinde kesme anından sonra biten her ölçüm
rastgele bir sayıyla değiştirilir: uydunun ölçtüğü yoğunluk, güneş rüzgarının ve AE, AL, PC'nin
dakikaları, ap30'un yarım saatleri, Kp ve ap'nin üç saatleri, Dst'nin, JB2008 sıcaklık değişiminin
ve modellenmiş kutup ısıtmasının saatleri. `l1_*` sütunları tanım gereği henüz varmamış rüzgarı da
bilir; onlar için yalnız L1'de kesme anından sonra ölçülen dakikalar bozulur. Kesme anına kadarki
öngörülerin bütün girdileri son bite kadar aynı kalmalıdır.

Bilinen iki istisna ölçülmez, burada yazılıdır: sakin başvurunun 81 günlük F10.7 ortalaması ve radyo
patlaması taraması (`15`, madde 6). Hiçbir puan hesaplanmaz; yazılan yalnız kaç hücrenin değiştiği.
"""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from polar_precursor.config import load_config
from polar_precursor.design.drivers import (
    CombinedDrivers,
    SolarWindAhead,
    delay_from_l1,
    one_minute_earlier,
)
from polar_precursor.design.expansion import add_driver_terms
from polar_precursor.design.ladder import is_excluded_driver
from polar_precursor.experiment import dataset
from polar_precursor.experiment.dataset import Extras, build_storm, daily_files
from polar_precursor.experiment.inputs import Paths, dst_series, omni_block, read_storms
from space_environment.analysis.empirical_models import (
    Jb2008Model,
    LiuStormResponse,
    StormNrlmsis,
)
from space_environment.analysis.features import DriverFeatureBuilder
from space_environment.analysis.high_latitude_features import (
    AuroralFeatureBuilder,
    HeatingFeatureBuilder,
)
from space_environment.analysis.index_features import IndexFeatureBuilder
from space_environment.analysis.reference_density import QuietNrlmsisReference
from space_environment.io.gfz import read_gfz_hpo
from space_environment.io.set_jb2008 import read_dtcfile, read_solfsmy
from space_environment.io.weimer_heating import read_heating_deltat
from space_environment.physics.shock import detect_shocks
from space_environment.physics.space_weather import GfzIndexProvider

ROOT = Path(__file__).resolve().parents[2]
MINUTE, HOUR = pd.Timedelta(1, unit="min"), pd.Timedelta(1, unit="h")
#: Tanımı gereği t0'dan sonrasını kullananlar: hedef, kahin sürücüler, 2. sorunun eski kontrolü.
NOT_INPUTS = ("target", "drv_oracle_", "emp_oracle_", "mid_after", "info_", "lead_bin", "group",
              "intensity", "t0_utc", "satellite", "storm")  # fmt: skip


@dataclasses.dataclass(frozen=True)
class Sources:
    omni: pd.DataFrame  # AE, AL, PC ve varış anıyla güneş rüzgarı
    at_l1: pd.DataFrame  # aynısı, `l1_*` için
    delay: pd.Series  # L1'den yay şokuna, s
    provider: GfzIndexProvider
    hpo: list
    dst: pd.DataFrame
    dtc: pd.Series
    heat: pd.DataFrame


def spoiled(frame: pd.DataFrame, late: np.ndarray, rng: np.random.Generator) -> pd.DataFrame:
    """Geç satırlar: her sütunda kendi değerlerinin yayılımından beş kat geniş rastgele sayılar."""
    out = frame.copy()
    for column in frame.columns:
        values = frame[column].to_numpy(dtype=np.float64, copy=True)
        spread = 5.0 * (np.nanstd(values) if np.isfinite(values).any() else 1.0) + 1.0
        values[late] = rng.normal(0.0, spread, int(late.sum()))
        out[column] = values
    return out


def after(sources: Sources, cut: pd.Timestamp, rng: np.random.Generator) -> Sources:
    index = pd.DatetimeIndex(sources.omni.index)
    late = np.asarray(index + MINUTE > cut)
    way = pd.to_timedelta(sources.delay.fillna(0.0).clip(lower=0.0).to_numpy(), unit="s")
    # Boş dakikanın ne zaman ölçüldüğü yazmaz; o yüzden `l1_*` için boş bırakılır.
    not_yet = np.asarray(index - way + MINUTE > cut) & sources.delay.notna().to_numpy()
    wind = [c for c in sources.omni.columns if c != "timeshift_s"]
    records = []
    for record in sources.provider.table.records:
        day = pd.Timestamp(record.day)
        kp, ap = list(record.kp), list(record.ap)
        if day + pd.Timedelta(1, unit="D") > cut:
            for slot in range(8):
                if day + 3 * (slot + 1) * HOUR > cut:
                    kp[slot], ap[slot] = 9.0, 400
        records.append(dataclasses.replace(record, kp=tuple(kp), ap=tuple(ap)))
    table = dataclasses.replace(sources.provider.table, records=tuple(records))
    half = pd.Timedelta(30, unit="min")
    dst, dtc = sources.dst.copy(), sources.dtc.astype(np.float64).copy()
    dst.loc[dst.index + HOUR > cut, "dst_nt"] = -400.0
    dtc[pd.DatetimeIndex(dtc.index) + HOUR > cut] = 800.0
    return Sources(
        omni=pd.concat(
            [spoiled(sources.omni[wind], late, rng), sources.omni[["timeshift_s"]]], axis=1
        ),
        at_l1=pd.concat(
            [spoiled(sources.at_l1[wind], not_yet, rng), sources.omni[["timeshift_s"]]], axis=1
        ),
        delay=sources.delay,
        provider=dataclasses.replace(sources.provider, table=table),
        hpo=[
            dataclasses.replace(r, ap30=400.0) if r.start + half > cut else r for r in sources.hpo
        ],
        dst=dst,
        dtc=dtc,
        heat=pd.concat(
            [
                spoiled(
                    sources.heat.drop(columns="imf_ok"), np.asarray(sources.heat.index > cut), rng
                ),
                sources.heat[["imf_ok"]],
            ],
            axis=1,
        ),
    )


def builders(sources: Sources, solar: pd.DataFrame, quiet: QuietNrlmsisReference, whole: bool):
    """`inputs.prepare` ile aynı parçalar; sakin başvuru bozulmamış F10.7'yi okur."""
    wind = DriverFeatureBuilder(sources.omni, shocks=detect_shocks(sources.omni))
    l1 = DriverFeatureBuilder(sources.at_l1, shocks=detect_shocks(sources.at_l1))
    indices = IndexFeatureBuilder(sources.provider, hpo=sources.hpo, dst=sources.dst)
    layers = {
        "aur": AuroralFeatureBuilder(sources.omni),
        "heat": HeatingFeatureBuilder(sources.heat),
        "l1": SolarWindAhead(l1, sources.delay),
    }
    if whole:
        layers = {name: one_minute_earlier(layer) for name, layer in layers.items()}
    memory = wind.memory("em_mem_3h")
    models = (
        StormNrlmsis(sources.provider),
        Jb2008Model(solar, sources.dtc),
        LiuStormResponse(memory.shift(1) if whole else memory, quiet),
    )
    known = CombinedDrivers(solar_wind=wind, indices=indices, whole_minutes=whole)
    return known, layers, models


def main(root: Path, prepared: Path, limit: int | None) -> None:
    config, paths = load_config(ROOT / "configs/main.toml"), Paths(root)
    whole = config.drivers.whole_minutes
    storms = read_storms(paths.prepared("storms.csv"))
    rows = pd.read_parquet(prepared, columns=["group", "satellite", "info_storm_row", "t0_utc"])
    counts = rows.groupby(["group", "satellite", "info_storm_row"])["t0_utc"].agg(
        ["size", "median"]
    )
    chosen = counts.sort_values("size").groupby(level="group").tail(1).sort_index()
    chosen = chosen if limit is None else chosen.iloc[:: max(1, len(chosen) // limit)]
    provider = GfzIndexProvider.from_file(paths.gfz, geomagnetic="measured")
    quiet = QuietNrlmsisReference(provider)
    hpo, dst = read_gfz_hpo(paths.hpo), dst_series(paths, config)
    solar, dtc = read_solfsmy(paths.solfsmy), read_dtcfile(paths.dtcfile)
    dtc = dtc if isinstance(dtc, pd.Series) else dtc.iloc[:, 0]
    # Tablolar bozulurken yalnız fırtınanın çevresi gerekir.
    near_table = provider.table.records
    original = dataset.load_storm_track
    files = {s: daily_files(paths.density(s), s) for s in config.storms.satellites}
    changed: dict[str, int] = {}
    n_rows = n_cells = n_windows = 0
    kept_years: tuple[int, pd.DataFrame] | None = None
    for group, satellite, storm_row in chosen.index:
        storm = storms.loc[int(storm_row)]
        begin, end = storm["disturbance_utc"], storm["window_end_utc"]
        year = begin.year
        if kept_years is None or kept_years[0] != year:
            kept_years = (year, omni_block(paths, config, year, year))
        omni = kept_years[1]
        omni = omni[
            (omni.index >= begin - pd.Timedelta(20, unit="D"))
            & (omni.index <= end + pd.Timedelta(4, unit="D"))
        ]
        heat = read_heating_deltat(
            paths.heating, start=omni.index[0].to_pydatetime(), stop=omni.index[-1].to_pydatetime()
        )
        around = tuple(r for r in near_table if abs((pd.Timestamp(r.day) - begin).days) <= 130)
        mine = dataclasses.replace(
            provider, table=dataclasses.replace(provider.table, records=around)
        )
        close = [r for r in hpo if abs((pd.Timestamp(r.start) - begin).days) <= 20]
        near_dtc = dtc[(dtc.index >= omni.index[0]) & (dtc.index <= omni.index[-1])]
        true = Sources(omni, omni, delay_from_l1(omni), mine, close, dst, near_dtc, heat)
        mine_rows = rows[
            (rows["group"] == group)
            & (rows["satellite"] == satellite)
            & (rows["info_storm_row"] == storm_row)
        ]
        times = np.sort(mine_rows["t0_utc"].unique())
        cut = pd.Timestamp(times[len(times) // 2])
        rng = np.random.default_rng([20270207, int(group)])
        built = []
        for sources in (true, after(true, cut, rng)):
            known, layers, models = builders(sources, solar, quiet, whole)

            def track(*arguments, _spoil=sources is not true, _cut=cut, _rng=rng, **settings):
                table, latitude, mlt, label = original(*arguments, **settings)
                if _spoil and len(table):
                    table = table.copy()
                    late = np.asarray(table.index > _cut)
                    table.loc[late, "density_kg_m3"] = 1.0e-12 * np.exp(
                        _rng.normal(0.0, 2.0, int(late.sum()))
                    )
                return table, latitude, mlt, label

            dataset.load_storm_track = track
            tracks = paths.derived / "track_cache"
            found = build_storm(
                storm,
                storms,
                cdf_dir=paths.density(satellite),
                satellite=satellite,
                reference_model=quiet,
                drivers=known,
                config=config,
                extras=Extras(layers=layers, models=models, track_cache=tracks),
                files=files[satellite],
            )
            built.append(found.design)
        dataset.load_storm_track = original
        first, second = (
            add_driver_terms(d[d["t0_utc"] <= cut].reset_index(drop=True)) for d in built
        )
        if not first[["t0_utc", "info_target_segment"]].equals(
            second[["t0_utc", "info_target_segment"]]
        ):
            changed["satırların kendisi"] = changed.get("satırların kendisi", 0) + 1
            continue
        inputs = [
            c for c in first.columns
            if not c.startswith(NOT_INPUTS) and not is_excluded_driver(c, config.drivers.exclude)
            and pd.api.types.is_numeric_dtype(first[c])
        ]  # fmt: skip
        for column in inputs:
            a, b = first[column].to_numpy(np.float64), second[column].to_numpy(np.float64)
            different = int((~((a == b) | (np.isnan(a) & np.isnan(b)))).sum())
            if different:
                changed[column] = changed.get(column, 0) + different
        n_windows, n_rows, n_cells = (
            n_windows + 1,
            n_rows + len(first),
            n_cells + len(first) * len(inputs),
        )
        # Bozmanın işe yaradığının kanıtı: kesme anından sonraki satırlar değişmiş olmalı.
        later = [d[d["t0_utc"] > cut].reset_index(drop=True) for d in built]
        if len(later[0]) == len(later[1]) and len(later[0]):
            moved = (later[0]["low_lag1"].to_numpy() != later[1]["low_lag1"].to_numpy()).mean()
            changed_later.append(float(moved))
        if n_windows % 10 == 0:
            print(
                f"  {n_windows}/{len(chosen)} pencere, değişen hücre {sum(changed.values())}",
                flush=True,
            )
    print(f"son tam dakika kuralı: {'açık' if whole else 'kapalı'}")
    print(f"{n_windows} küme, {n_rows} öngörü satırı, {len(inputs)} girdi sütunu, {n_cells} hücre")
    print(
        "t0'dan sonrası bozulunca değişen girdi: "
        + (", ".join(f"{k} ({v})" for k, v in sorted(changed.items())) or "yok")
    )
    print(
        "kesme anından sonraki satırlarda değişen ilk yoğunluk girdisi: "
        f"%{100 * np.mean(changed_later):.0f} (bozma çalışıyor)"
    )


changed_later: list[float] = []

if __name__ == "__main__":
    argv = sys.argv[1:]
    main(Path(argv[0]), Path(argv[1]), int(argv[2]) if len(argv) > 2 else None)
