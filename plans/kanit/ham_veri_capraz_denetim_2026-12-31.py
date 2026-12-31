"""Birimler, saatler, bayraklar: her ham dosya kendi içinde ve öteki sağlayıcıya karşı. Kör.

    PYTHONPATH=src python plans/kanit/ham_veri_capraz_denetim_2026-12-31.py <kök>

`veri_denetimi.py --icerik` dosyaların tam ve olanaklı olduğuna bakar. Bu betik üç şeyi daha sorar:

1. Yoğunluk dosyaları: birim öznitelikleri ve zaman sistemi hepsinde aynı mı; yerel saat, dosyanın
   kendi UTC'si ve boylamıyla tutuyor mu; uydu her adımda yörünge hızıyla mı ilerliyor (kaymış ya da
   atlamış bir zaman damgası burada görünür), gece yarısını geçerken de.
2. Ayrı kurumların saatleri: aynı şeyi ölçen iki seri hangi kaymada en iyi uyuşuyor? Sıfır olmalı.
3. OMNI'nin birimleri: basınç n ve V'den, elektrik alanı V ve Bz'den yeniden hesaplanınca aynı mı?

Yoğunluğun kendisi hiçbir şeyle karşılaştırılmaz; bakılan yalnız konum, saat, birim ve bayrak.

Sıfır çıkması beklenmeyen iki satır: JB2008'in sıcaklık değişimi ap'yi 6,7 saat geriden izler
(modelin tanımı), W05 sıcaklığı ısıtmanın saatler süren toplamıdır.
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import cdflib
import numpy as np
import pandas as pd

from polar_precursor.config import load_config
from polar_precursor.experiment.dataset import daily_files
from polar_precursor.experiment.inputs import Paths, three_hourly_ap
from space_environment.io.gfz import read_gfz_hpo
from space_environment.io.kyoto import read_kyoto_dst_hapi
from space_environment.io.omni import read_omni_hro
from space_environment.io.set_jb2008 import read_dtcfile, read_solfsmy
from space_environment.io.weimer_heating import read_heating_deltat
from space_environment.physics.astronomy import (
    greenwich_sidereal_angle,
    modified_julian_date,
    sun_position,
)
from space_environment.physics.space_weather import GfzIndexProvider

ROOT = Path(__file__).resolve().parents[2]
MU, EARTH_KM = 398600.4418, 6378.137
FIELDS = ("time", "altitude", "latitude", "longitude", "local_solar_time", "density")


def unit_vectors(latitude: np.ndarray, longitude: np.ndarray) -> np.ndarray:
    lat, lon = np.radians(latitude), np.radians(longitude)
    return np.column_stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)])


def inertial_step(track: dict[str, np.ndarray]) -> np.ndarray:
    """Ardışık iki kayıt arasında uydunun gittiği yol / dairesel yörünge hızıyla gideceği yol."""
    seconds = (track["time"] - track["time"][0]) / 1000.0
    # Dünya'nın dönüşü boylamdan çıkarılır; geosentrik/geodetik enlem farkı adım boyunda yüzde 1.
    longitude = track["longitude"] + 360.98564737 / 86400.0 * seconds
    where = unit_vectors(track["latitude"], longitude)
    angle = np.arccos(np.clip((where[1:] * where[:-1]).sum(axis=1), -1.0, 1.0))
    radius = EARTH_KM + 0.5 * (track["altitude"][1:] + track["altitude"][:-1]) / 1000.0
    expected = np.sqrt(MU / radius**3) * np.diff(seconds)
    return angle / expected


def density_files(paths: Paths, satellites: tuple[str, ...]) -> None:
    for satellite in satellites:
        files = daily_files(paths.density(satellite), satellite)
        units: dict[str, Counter[str]] = {name: Counter() for name in FIELDS}
        system: Counter[str] = Counter()
        flags: Counter[int] = Counter()
        good_without_density, worst_local, ratios, over_midnight = 0, 0.0, [], []
        before: tuple[pd.Timestamp, dict[str, np.ndarray]] | None = None
        for day, path in sorted(files.items()):
            cdf = cdflib.CDF(path)
            system[str(cdf.globalattsget().get("TIME SYSTEM", ["?"])[0])] += 1
            track: dict[str, np.ndarray] = {}
            for name in FIELDS:
                attributes = cdf.varattsget(name)
                units[name][str(attributes.get("UNITS", "?")).strip()] += 1
                if name == "density":
                    continue
                values = np.asarray(cdf.varget(name), dtype=np.float64)
                fill = float(attributes.get("FILLVAL", "nan"))
                track[name] = np.where(values == fill, np.nan, values)
            flag = np.asarray(cdf.varget("validity_flag")).astype(int)
            flags.update(flag.tolist())
            density = np.asarray(cdf.varget("density"), dtype=np.float64)
            empty = density == float(cdf.varattsget("density").get("FILLVAL", "nan"))
            good_without_density += int((empty & (flag == 0)).sum())
            stamps = pd.DatetimeIndex(cdflib.cdfepoch.to_datetime(track["time"]), tz="UTC")
            mjd = modified_julian_date(stamps)
            sun, _ = sun_position(mjd)
            angle = np.degrees(greenwich_sidereal_angle(mjd) - sun) + track["longitude"]
            local = (angle / 15.0 + 12.0) % 24.0
            apart = np.abs((track["local_solar_time"] - local + 12.0) % 24.0 - 12.0)
            worst_local = max(worst_local, float(np.nanmax(apart)))
            ratios.append(inertial_step(track))
            when = pd.Timestamp(day)
            if before is not None and when - before[0] == pd.Timedelta(1, unit="D"):
                joined = {k: np.array([before[1][k][-1], v[0]]) for k, v in track.items()}
                over_midnight.append(inertial_step(joined)[0])
            before = (when, track)
        steps = np.concatenate(ratios)
        steps = steps[np.isfinite(steps)]
        print(f"{satellite}: {len(files)} dosya")
        for name in FIELDS:
            print(f"  birim {name:18s} {dict(units[name])}")
        print(
            f"  zaman sistemi {dict(system)}; bayraklar {dict(sorted(flags.items()))}; "
            f"'iyi' bayraklı ama boş yoğunluk {good_without_density}"
        )
        print(
            "  dosyadaki yerel saat eksi UTC, boylam ve Güneş'in yerinden hesaplanan: en çok "
            f"{3600 * worst_local:.1f} s (GPS ile UTC karışsaydı 13-17 s çıkardı)"
        )
        print(
            f"  adım / yörünge hızı: {len(steps)} adımda en az {steps.min():.4f}, en çok "
            f"{steps.max():.4f}; gece yarısını geçerken {len(over_midnight)} kez, "
            f"{min(over_midnight):.4f} ile {max(over_midnight):.4f} arası"
        )


def best_lag(
    first: pd.Series, second: pd.Series, lags: range, step: str
) -> tuple[int, dict[int, float]]:
    """İkinci serinin kaç adım kaydırılınca birinciyle en iyi uyuştuğu."""
    size = pd.Timedelta(step)
    found = {}
    for lag in lags:
        moved = second.copy()
        moved.index = moved.index + lag * size
        both = pd.concat([first, moved], axis=1, join="inner").dropna()
        found[lag] = float(both.corr(method="spearman").iloc[0, 1])
    return max(found, key=lambda k: found[k]), found


def say(name: str, unit: str, result: tuple[int, dict[int, float]], note: str = "") -> None:
    lag, found = result
    cells = "  ".join(f"{k:+d}: {v:.3f}" for k, v in found.items())
    print(f"  {name:52s} en iyi kayma {lag:+d} {unit}  ({cells}){note}")


def clocks(paths: Paths, years: range) -> None:
    provider = GfzIndexProvider.from_file(paths.gfz, geomagnetic="measured")
    omni = []
    pressure, field = [], []
    for year in years:
        table = read_omni_hro(paths.omni(year), cadence="1min")
        n, v, bz = (table[c] for c in ("proton_density_cm3", "flow_speed_km_s", "bz_gsm_nt"))
        pressure.append((table["flow_pressure_npa"] / (2.0e-6 * n * v**2)).dropna())
        ok = (bz.abs() > 1.0) & table["electric_field_mv_m"].notna()
        field.append((table["electric_field_mv_m"] / (-1.0e-3 * v * bz))[ok].dropna())
        keep = [
            "sym_h_nt",
            "ae_nt",
            "bz_gsm_nt",
            "by_gsm_nt",
            "flow_speed_km_s",
            "timeshift_s",
            "pc_n",
        ]
        omni.append(table[keep])
    wind = pd.concat(omni)
    shift = wind["timeshift_s"].dropna() / 60.0
    p, e = pd.concat(pressure), pd.concat(field)
    early = shift[shift < 0.0]
    print(
        f"OMNI {years[0]}-{years[-1]}: basınç / (2e-6 n V²) ortanca {p.median():.3f} "
        f"(%1-%99 {p.quantile(0.01):.3f}-{p.quantile(0.99):.3f}); elektrik alanı / (-V Bz) ortanca "
        f"{e.median():.3f} (%1-%99 {e.quantile(0.01):.3f}-{e.quantile(0.99):.3f})"
    )
    print(
        f"  L1'den yay şokuna kaydırma: ortanca {shift.median():.0f} dk, %5-%95 "
        f"{shift.quantile(0.05):.0f}-{shift.quantile(0.95):.0f} dk. Dakikaların "
        f"%{100 * len(early) / len(shift):.1f}'inde eksi (ortanca {early.median():.1f} dk): bunları "
        "Dünya'ya yakın bir uydu, yay şokuna vardıktan sonra ölçmüş"
    )
    print("Aynı şeyi gören iki seri (sıra sayısı korelasyonu; + ikinci seri ileri alınmış demek):")
    hourly = wind[["sym_h_nt", "ae_nt"]].resample("1h").mean()
    for path in sorted((paths.raw / "kyoto").glob("hour_dst_final_*_*.csv")):
        dst = read_kyoto_dst_hapi(path, paths.dst_info)["dst_nt"]
        dst = dst[(dst.index.year >= years[0]) & (dst.index.year <= years[-1])]
        if len(dst) < 1000:
            continue
        both = pd.concat([hourly["sym_h_nt"].round(), dst], axis=1, join="inner").dropna()
        same = float((both.iloc[:, 0] == both.iloc[:, 1]).mean())
        result = best_lag(hourly["sym_h_nt"], dst, range(-2, 3), "1h")
        say(
            f"SYM-H (OMNI) ve Dst ({path.stem[-17:]})",
            "saat",
            result,
            f"; saatlerin %{100 * same:.0f}'inde aynı sayı"
            + (" -> VEKİL SERİ" if same > 0.9 else ""),
        )
    ap = three_hourly_ap(provider)
    ae3 = wind["ae_nt"].resample("3h").mean()
    say("AE (OMNI) ve ap (GFZ)", "x 3 saat", best_lag(ae3, ap, range(-2, 3), "3h"))
    hpo = read_gfz_hpo(paths.hpo)
    ap30 = pd.Series(
        [np.nan if r.ap30 is None else float(r.ap30) for r in hpo],
        index=pd.DatetimeIndex([r.start for r in hpo]),
    )
    ap30 = ap30[(ap30.index.year >= years[0]) & (ap30.index.year <= years[-1])]
    say(
        "ap30 ve ap (GFZ)", "x 3 saat", best_lag(ap30.resample("3h").mean(), ap, range(-2, 3), "3h")
    )
    say(
        "AE (OMNI) ve ap30 (GFZ)",
        "x 30 dk",
        best_lag(wind["ae_nt"].resample("30min").mean(), ap30, range(-2, 3), "30min"),
    )
    records = provider.table.records
    flux = pd.Series(
        [np.nan if r.f107_obs_sfu is None else r.f107_obs_sfu for r in records],
        index=pd.DatetimeIndex([r.day for r in records]),
    )
    flux = flux[(flux.index.year >= years[0]) & (flux.index.year <= years[-1])]
    solar = read_solfsmy(paths.solfsmy)
    f10 = solar.iloc[:, 0]
    both = pd.concat([flux, f10], axis=1, join="inner").dropna()
    ratio = both.iloc[:, 1] / both.iloc[:, 0]
    say(
        f"F10.7 (GFZ) ve {f10.name} (SET)",
        "gün",
        best_lag(flux, f10, range(-2, 3), "1D"),
        f"; oran ortanca {ratio.median():.3f}, %1-%99 {ratio.quantile(0.01):.3f}-"
        f"{ratio.quantile(0.99):.3f}",
    )
    dtc = read_dtcfile(paths.dtcfile)
    dtc = dtc if isinstance(dtc, pd.Series) else dtc.iloc[:, 0]
    dtc = dtc[(dtc.index.year >= years[0]) & (dtc.index.year <= years[-1])]
    ap_hourly = ap.resample("1h").ffill()
    say(
        "ap (GFZ) ve JB2008 dTc (SET)",
        "saat",
        best_lag(ap_hourly, dtc.astype(float), range(-9, 4, 3), "1h"),
    )
    heat = read_heating_deltat(
        paths.heating,
        start=pd.Timestamp(f"{years[0]}-01-01", tz="UTC").to_pydatetime(),
        stop=pd.Timestamp(f"{years[-1]}-12-31", tz="UTC").to_pydatetime(),
    )
    joule = heat.iloc[:, 0].resample("1h").mean()
    say(
        f"AE (OMNI) ve W05 {heat.columns[0]}",
        "saat",
        best_lag(hourly["ae_nt"], joule, range(-2, 3), "1h"),
    )


def main(root: Path) -> None:
    config, paths = load_config(ROOT / "configs/main.toml"), Paths(root)
    density_files(paths, config.storms.satellites)
    for first, last in ((2001, 2005), (2006, 2010), (2011, 2015)):
        clocks(paths, range(first, last + 1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
