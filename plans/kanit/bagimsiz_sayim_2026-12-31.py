"""102 küme ve satır sayısı, projenin kodu olmadan: ana havuz ham dosyalardan ikinci kez sayılır.

    python plans/kanit/bagimsiz_sayim_2026-12-31.py <data/raw klasörü> [projenin havuz tablosu]

`polar_precursor` ve `space_environment` kullanılmaz. Fırtına listesi, geçişler ve örnekler
`bagimsiz_hesap_2026-12-30.py`den; havuzun altı kuralı burada, plan 15 (madde 1, 3, 14, D) ile plan
17 ve 23'teki metinden yeniden yazıldı. Kördür: yoğunluğun yalnız dolu, bayraksız ve artı olup
olmadığına bakılır, değerleri hiçbir şeyle karşılaştırılmaz, hiçbir model kurulmaz.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE, RAW = Path(__file__).resolve().parent, Path(sys.argv[1])
YEARS = range(2001, 2016)
FLOWN = {"CHAMP": range(2001, 2011), "GRACE-A": range(2002, 2016)}
PREFIX = {"CHAMP": "CH_OPER_DNS_ACC_2__", "GRACE-A": "GR_OPER_DNS1ACC_2__"}
H, MIN, DAY = pd.Timedelta("1h"), pd.Timedelta("1min"), pd.Timedelta("1D")


def the_other_calculation():
    """İşlevleri kullanılır; komut satırındaki klasörlerini burada biz veririz."""
    path = HERE / "bagimsiz_hesap_2026-12-30.py"
    spec = importlib.util.spec_from_file_location("bagimsiz_hesap", path)
    module = importlib.util.module_from_spec(spec)
    kept, sys.argv = sys.argv, [str(path), str(RAW), "."]
    try:
        spec.loader.exec_module(module)
    finally:
        sys.argv = kept
    module.YEARS = YEARS
    return module


def wind() -> pd.DataFrame:
    """SYM-H ve birleşme alanının var olup olmadığı; sütunlar OMNIWeb'in biçim sayfasından."""
    parts = []
    for year in YEARS:
        file = RAW / f"omni/yearly_min/omni_min{year}.asc"
        t = pd.read_csv(file, sep=r"\s+", header=None, usecols=[0, 1, 2, 3, 17, 18, 21, 41])
        day = pd.to_datetime(t[0].astype(str) + t[1].astype(str).str.zfill(3), format="%Y%j")
        when = day.dt.tz_localize("UTC") + pd.to_timedelta(t[2] * 60 + t[3], unit="min")
        there = (t[17].abs() < 9999) & (t[18].abs() < 9999) & (t[21] < 99999)
        symh = t[41].where(t[41].abs() < 99999).to_numpy(float)
        parts.append(pd.DataFrame({"symh": symh, "em": there.to_numpy(float)}, index=when))
    return pd.concat(parts).asfreq("min")


def positions(satellite: str, day: pd.Timestamp) -> pd.DataFrame | None:
    """Manyetik enlem, yerel saat, irtifa ve kaydın kullanılabilir olup olmadığı (y: 0 ya da boş)."""
    import cdflib
    from apexpy import Apex

    folder = RAW / "density" / satellite
    found = sorted(folder.rglob(f"{PREFIX[satellite]}{day:%Y%m%d}T*.cdf"))
    if not found:
        return None
    file = cdflib.CDF(found[-1])
    names = {"density": "rho", "latitude": "lat", "longitude": "lon", "altitude": "alt"}
    names |= {"local_solar_time": "lst", "validity_flag": "flag"}
    when = pd.DatetimeIndex(cdflib.cdfepoch.to_datetime(file.varget("time")))
    columns = {short: np.asarray(file.varget(name)) for name, short in names.items()}
    t = pd.DataFrame(columns, index=when.tz_localize("UTC").round("s"))
    t = t[(t.lat.abs() <= 90) & (t.lon.abs() <= 360) & (t.alt < 2e6)].copy()
    t["alt"] /= 1e3
    apex = Apex(date=day.year + (day.dayofyear - 0.5) / 365.25)
    t["qd"], _ = apex.geo2qd(t.lat.to_numpy(), t.lon.to_numpy(), t.alt.to_numpy())
    good = (t.flag == 0) & (t.rho > 0) & (t.rho < 1e-6)
    t["y"] = np.where(good, 0.0, np.nan)
    return t[["y", "qd", "lat", "lst", "alt"]]


def main() -> None:
    other, o = the_other_calculation(), wind()
    storms = other.storm_list(o)
    storms = storms[storms.deepest < -50]  # madde 1: kümenin sınıfı en az orta
    # Öngörüden önce bitmiş 360 dakikanın kaçında birleşme alanı ölçülmüş (madde 14; plan 23).
    share = o.em.rolling(360, min_periods=1).sum().shift(1) / 360
    parts, days = [], []
    for satellite, years in FLOWN.items():
        for number, storm in storms[storms.begin.dt.year.isin(years)].iterrows():
            rest = storms[(storms.cluster == storm.cluster) & (storms.begin > storm.begin)]
            reach = 300 * MIN if (rest.begin <= storm.end + 6 * H).any() else 0 * MIN
            first, last = storm.begin - 12 * H, storm.end + reach
            read = {
                d: positions(satellite, d) for d in pd.date_range(first.normalize(), last.normalize())
            }
            needed = pd.date_range((storm.begin - 6 * H).normalize(), storm.end.normalize())
            found = sum(read.get(d) is not None for d in needed)
            facts = {"satellite": satellite, "cluster": storm.cluster}
            days.append(facts | {"begin": storm.begin, "needed": len(needed), "found": found})
            there = [t for t in read.values() if t is not None]
            track = pd.concat(there).loc[first:last] if there else pd.DataFrame()
            if len(track) < 100:
                continue
            made = other.samples(other.passes(track), storm.begin, storm.end)
            if len(made):
                parts.append(made[["t0", "target_mid"]].assign(**facts, storm=number))
        print(f"{satellite} okundu", flush=True)
    rows, day = pd.concat(parts, ignore_index=True), pd.DataFrame(days)
    pair = ["satellite", "cluster"]
    day = day.groupby(pair).agg(begin=("begin", "min"), needed=("needed", "sum"), found=("found", "sum"))
    rows = rows.join(day, on=pair)
    rows["l1"] = share.reindex(pd.DatetimeIndex(rows.t0).floor("min")).to_numpy()

    counted = []

    def count(rule: str, t: pd.DataFrame) -> pd.DataFrame:
        both = int((t.groupby("cluster").satellite.nunique() == 2).sum())
        counted.append((rule, t.cluster.nunique(), both, len(t)))
        return t

    rows = count("örneği olan, en az orta", rows)
    rows = count("2001-05-01'den sonra", rows[rows.begin >= pd.Timestamp("2001-05-01", tz="UTC")])
    lull = (rows.satellite == "GRACE-A") & rows.begin.dt.year.between(2007, 2009)
    rows = count("GRACE-A 2007-2009 dışarıda", rows[~lull])
    rows = count("günlerin en az %70'i", rows[rows.found >= 0.7 * rows.needed])
    rows = count("son 6 saatin yarısında L1", rows[rows.l1 >= 0.5])
    size = rows.groupby(pair).t0.transform("size")
    rows = count("uydu başına en az 100 satır", rows[size >= 100])
    table = pd.DataFrame(counted, columns=["kural", "küme", "iki uydulu", "satır"])
    if len(sys.argv) > 2:
        theirs = pd.read_csv(sys.argv[2]).iloc[1:]
        for mine, name in (("küme", "clusters"), ("iki uydulu", "two_satellites"), ("satır", "rows")):
            table[f"projede {mine}"] = theirs[name].to_numpy()
    print("\n" + table.to_string(index=False))


if __name__ == "__main__":
    main()
