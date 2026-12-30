"""1., 2., 3. ve 5. sorunun yanıtı ham dosyalardan, ikinci bir elden.

    python plans/kanit/bagimsiz_hesap_2026-12-30.py <data/raw klasörü> <keşif koşusu>

`polar_precursor` ve `space_environment` kullanılmaz; her adım planlardaki tanımlardan yeniden
yazıldı. Okuma cdflib, manyetik enlem apexpy, sakin referans pymsis (NRLMSIS 2.1, her kayıtta
doğrudan), modeller scikit-learn. Keşif klasöründen yalnız pilotun gördüğü fırtınaların zamanları
alınır; gerisi en sonda, karşılaştırmak için okunur.

Tanımlar: fırtınalar plan 05 ve 17, kuşaklar ve örnekler plan 04, tam kontrol plan 17, sürücüler
plan 06, modeller ve katlar plan 13 ve 18, sorular plan 19.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.signal import lfilter

RAW, RUN = Path(sys.argv[1]), Path(sys.argv[2])
H, MIN, DAY = pd.Timedelta("1h"), pd.Timedelta("1min"), pd.Timedelta("1D")
YEARS = range(2001, 2006)
MODELS = ("B3", "M", "B3c", "Mc", "B3g", "Mg")


# ------------------------------------------------------------------ güneş rüzgarı ve indeksler


def omni() -> pd.DataFrame:
    """Dakikalık OMNI; sütun sıraları ve boş değerler OMNIWeb'in biçim sayfasından."""
    names = {13: "b", 17: "by", 18: "bz", 21: "v", 25: "n", 27: "p"}
    names |= {37: "ae", 38: "al", 41: "symh", 44: "pc"}
    empty = {"b": 9999, "by": 9999, "bz": 9999, "v": 99999, "n": 999, "p": 99}
    empty |= {"ae": 99999, "al": 99999, "symh": 99999, "pc": 999}
    parts = []
    for year in YEARS:
        file = RAW / f"omni/yearly_min/omni_min{year}.asc"
        t = pd.read_csv(file, sep=r"\s+", header=None, usecols=[0, 1, 2, 3, *names])
        day = pd.to_datetime(t[0].astype(str) + t[1].astype(str).str.zfill(3), format="%Y%j")
        t.index = day.dt.tz_localize("UTC") + pd.to_timedelta(t[2] * 60 + t[3], unit="min")
        parts.append(t.rename(columns=names)[list(names.values())].astype(float))
    o = pd.concat(parts).asfreq("min")
    for name, value in empty.items():
        o[name] = o[name].where(o[name].abs() < value)
    across, half = np.hypot(o.by, o.bz), np.sin(np.arctan2(o.by.abs(), o.bz) / 2)
    o["em"] = 1e-3 * o.v * across * half**2
    o["em_sat"] = 8 * o.em / np.sqrt(64 + o.em**2)
    o["newell"] = o.v ** (4 / 3) * across ** (2 / 3) * half ** (8 / 3)
    o["south"] = o.bz.clip(upper=0.0)
    return o


def memory(x: pd.Series, hours: float) -> np.ndarray:
    """Üstel ağırlıklı geçmiş ortalaması (Liu ve ark. 2010, Denk. 8). Boş dakikanın ağırlığı yok;
    var olanlar tam ağırlığın yirmide birini taşımıyorsa sonuç da boş."""
    keep, good = np.exp(-1 / (60 * hours)), x.notna().to_numpy()
    top = lfilter([1.0], [1.0, -keep], np.where(good, x, 0.0))
    weight = lfilter([1.0], [1.0, -keep], good.astype(float))
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(weight * (1 - keep) >= 0.05, top / weight, np.nan)


def window(x: pd.Series, near: int, far: int) -> pd.Series:
    """far ile near dakika öncesinin ortalaması; yarısından azı doluysa boş."""
    return x.rolling(far - near, min_periods=(far - near) // 2).mean().shift(near)


def solar_wind(o: pd.DataFrame) -> pd.DataFrame:
    """O dakikaya kadar bilinenler; satırın kendi dakikası içeride değil."""
    latest = ("bz", "by", "b", "v", "n", "p", "em", "em_sat", "newell")
    d = {name: o[name].rolling(30, min_periods=1).mean() for name in latest}
    for hours in (1, 3, 6, 10, 17):
        d[f"em_{hours}h"] = memory(o.em, hours)
        d[f"south_{hours}h"] = memory(o.south, hours)
    for near, far in ((0, 60), (60, 120), (120, 180), (180, 270), (270, 360)):
        d[f"em_{near}_{far}"] = window(o.em, near, far)
        d[f"bz_{near}_{far}"] = window(o.bz, near, far)
    d["valid"] = o.em.notna().rolling(360, min_periods=1).mean()
    return pd.DataFrame(d, index=o.index).shift(1)


def ground(o: pd.DataFrame) -> pd.DataFrame:
    """5. soru: yerden ölçülen (AE, AL, PC) ve modellenen (W05) enerji."""
    import h5py

    d = {name: o[name] for name in ("ae", "al", "pc")}
    d |= {f"ae_{hours}h": memory(o.ae, hours) for hours in (1, 3, 6, 10)}
    d |= {f"{name}_3h": memory(o[name], 3) for name in ("al", "pc")}
    with h5py.File(RAW / "heating/Heating_DeltaT.h5") as f:
        since = pd.to_timedelta(np.asarray(f["MJTIMES"]).ravel(), unit="D")
        when = pd.DatetimeIndex(pd.Timestamp("1858-11-17", tz="UTC") + since).round("min")
        good = np.asarray(f["OKFLAG"]).ravel() > 0
        w = {k: np.where(good, np.asarray(f[k]).ravel(), np.nan) for k in f if k in WEIMER}
    w = pd.DataFrame(w, index=when).loc[o.index[0] - DAY : o.index[-1]]
    w = w.reindex(o.index, method="ffill", tolerance=4 * MIN).rename(columns=WEIMER)
    d |= {name: w[name] for name in w}
    d |= {"dt_1h": w.dt_now.shift(60), "dt_3h": w.dt_now.shift(180)}
    d |= {f"heat_{hours}h": memory(w.north + w.south_cap, hours) for hours in (1, 3, 6)}
    return pd.DataFrame(d, index=o.index).shift(1)


WEIMER = {"JHNORTH": "north", "JHSOUTH": "south_cap", "DELTAT": "dt_now"}


def shocks(o: pd.DataFrame) -> pd.DatetimeIndex:
    """On dakikalık ortancalar: hız +40 km/s, |B| ve yoğunluk 1,3 kat. On dakika sonra bilinir."""
    x = o[["v", "b", "n"]]
    before = x.rolling(10, min_periods=5).median().shift(1)
    after = x[::-1].rolling(10, min_periods=5).median()[::-1]
    jump = (after.v - before.v >= 40) & (after.b >= 1.3 * before.b) & (after.n >= 1.3 * before.n)
    when = o.index[jump.to_numpy()]
    return when[np.r_[True, np.diff(when) > 30 * MIN]] + 10 * MIN


def indices() -> tuple[pd.Series, pd.Series, pd.Series]:
    """Gözlenen F10.7 (patlama günleri ayıklanmış), ap30 ve Dst; son ikisi bilindikleri anla."""
    g = pd.read_csv(
        RAW / "gfz/Kp_ap_Ap_SN_F107_since_1932.txt", sep=r"\s+", comment="#", header=None
    )
    g.index = pd.to_datetime(dict(year=g[0], month=g[1], day=g[2]), utc=True)
    flux = g[25].where(g[25] > 0).loc["2000-06":"2006-06"]
    around = pd.concat([flux.shift(k) for k in (-3, -2, -1, 1, 2, 3)], axis=1).median(axis=1)
    flux = flux.where(flux <= 1.5 * around).interpolate()
    hp = pd.read_csv(
        RAW / "gfz/Hp30_ap30_complete_series.txt",
        sep=r"\s+",
        comment="#",
        header=None,
        usecols=[0, 1, 2, 3, 8],
    )
    hp = hp[hp[0].between(2000, 2006)]
    begin = pd.to_datetime(dict(year=hp[0], month=hp[1], day=hp[2]), utc=True)
    known = pd.DatetimeIndex(begin + pd.to_timedelta(hp[3] * 60 + 30, unit="min"))
    ap30 = pd.Series(hp[8].to_numpy(float), index=known).asfreq("30min")
    k = pd.read_csv(next((RAW / "kyoto").glob("*.csv")), header=None)
    known = pd.DatetimeIndex(pd.to_datetime(k[0], utc=True)).floor("h") + H
    return flux, ap30, pd.Series(k[1].to_numpy(float), index=known)


# ------------------------------------------------------------------------ fırtınalar, geçişler


def storm_list(o: pd.DataFrame) -> pd.DataFrame:
    """Pencere: rahatsızlıktan ICME bitişi + 24 saate, sonraki rahatsızlıkta kesik. Pencereler
    arası 57 saatten azsa aynı küme; kümenin sınıfı en düşük SYM-H'den."""
    import openpyxl

    sheet = openpyxl.load_workbook(RAW / "catalog/icmetable2.xlsx", read_only=True).worksheets[0]
    rows = [(str(r[0]), str(r[2])) for r in sheet.iter_rows(values_only=True, min_row=2) if r[0]]
    s = pd.DataFrame(rows, columns=["begin", "stop"]).apply(lambda c: c.str.strip().str[:15])
    s = s[s.begin.str[:4].astype(int).isin(YEARS)]
    s = s.apply(pd.to_datetime, format="%Y/%m/%d %H%M", utc=True)
    s = s.sort_values("begin", ignore_index=True)
    s["end"] = np.minimum(
        s.stop + 24 * H, s.begin.shift(-1, fill_value=pd.Timestamp.max.tz_localize("UTC"))
    )
    inside = [o.symh.loc[a:b] for a, b in zip(s.begin, s.end, strict=True)]
    s["symh"] = [x.min() if x.notna().mean() >= 0.8 else np.nan for x in inside]
    s["cluster"] = (s.begin - s.end.shift(1) >= 57 * H).cumsum()
    s["deepest"] = s.groupby("cluster").symh.transform("min")
    return s


def track(day: pd.Timestamp, flux: pd.Series) -> pd.DataFrame | None:
    """Bir gün: ln(ölçülen / sakin gün yoğunluğu), manyetik enlem, yerel saat, irtifa."""
    import cdflib
    import pymsis
    from apexpy import Apex

    found = sorted((RAW / "density/CHAMP").rglob(f"CH_OPER_DNS_ACC_2__{day:%Y%m%d}T*.cdf"))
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
    date = t.index.normalize()
    quiet = pymsis.calculate(
        t.index.tz_localize(None).to_numpy(),
        t.lon.to_numpy(),
        t.lat.to_numpy(),
        t.alt.to_numpy(),
        f107s=flux.reindex(date - DAY).to_numpy(),
        f107as=flux.rolling(81, center=True).mean().reindex(date).to_numpy(),
        aps=np.full((len(t), 7), 4.0),
        version=2.1,
    )[:, 0]
    good = (t.flag == 0) & (t.rho > 0) & (t.rho < 1e-6)
    t["y"] = np.log(t.rho.where(good) / quiet)
    return t[["y", "qd", "lat", "lst", "alt"]]


def passes(t: pd.DataFrame) -> pd.DataFrame:
    """Kesintisiz kuşak parçaları: alçak < 30, orta 40-55, kutup > 63 derece; dolu yüzdesi."""
    latitude, seconds = t.qd.to_numpy(), (t.index - t.index[0]).total_seconds().to_numpy()
    rising = np.gradient(t.lat.to_numpy()) > 0
    rows = []
    for band, low, high in (("low", 0, 30), ("mid", 40, 55), ("polar", 63, 91)):
        inside = (np.abs(latitude) >= low) & (np.abs(latitude) < high)
        side = np.where(band == "low", 0.0, np.sign(latitude))
        same = inside[1:] & inside[:-1] & (side[1:] == side[:-1]) & (np.diff(seconds) <= 60)
        first = np.flatnonzero(inside & ~np.r_[False, same])
        last = np.flatnonzero(inside & ~np.r_[same, False])
        for a, b in zip(first, last, strict=True):
            part, mid = t.iloc[a : b + 1], (a + b) // 2
            turn = np.exp(2j * np.pi * part.lst / 24).mean()
            row = {"band": band, "side": {0: "", 1: "N", -1: "S"}[int(side[a])], "up": rising[mid]}
            row |= {"start": t.index[a], "end": t.index[b], "y": part.y.mean()}
            row |= {"full": part.y.count() / (round((seconds[b] - seconds[a]) / 10) + 1)}
            rows.append(row | {"alt": part.alt.mean(), "lst": np.angle(turn) * 12 / np.pi % 24})
    p = pd.DataFrame(rows).sort_values("start", ignore_index=True)
    return p.assign(mid=p.start + (p.end - p.start) / 2)


def exchanged(p: pd.DataFrame) -> pd.DataFrame:
    """Ters deney: kutup ile alçak enlem yer değiştirir; birinin yönü ötekinin yanı olur.

    Orta enlemde `up`, parçanın yeni "kutup"a girdiğini mi ondan çıktığını mı söyler: yükselen
    uydu alçak enleme güneyden girer, kuzeyden çıkar."""
    polar, mid = p.band == "polar", p.band == "mid"
    return p.assign(
        band=p.band.map({"low": "polar", "polar": "low", "mid": "mid"}),
        side=np.where(polar, "", np.where(p.up, "N", "S")),
        up=np.select([polar, mid], [p.side == "N", p.side == "S"], p.up).astype(bool),
    )


def samples(p: pd.DataFrame, begin: pd.Timestamp, stop: pd.Timestamp) -> pd.DataFrame:
    """t0: tam bir kutup geçişinin sonu. Hedef: ortası t0 + 60-270 dakikadaki alçak geçişler.
    Girdi: son dört alçak, her yarımküreden son dört kutup, onlardan önceki orta enlem parçaları.
    Tam kontrole ayrıca: bir önceki dört alçak geçiş (`older`) ve her yarımkürede kutuptan
    uzaklaşırken geçilen son dört orta enlem parçası (`out`)."""
    p = p[(p.full >= 0.7) & p.y.notna()]
    low, polar, mid = (p[p.band == band] for band in ("low", "polar", "mid"))
    rows = []
    for t0 in polar.end[polar.end.between(begin, stop)]:
        ended = low[low.end <= t0].tail(8)
        past, older = ended.tail(4)[::-1], ended.iloc[:-4][::-1]
        known = {f"low{k}": y for k, y in enumerate(past.y, 1)}
        for side in "NS":
            crossed = polar[(polar.side == side) & (polar.end <= t0)].tail(4)[::-1]
            for k, one in enumerate(crossed.itertuples(), 1):
                known[f"polar{side}{k}"] = one.y
                way_in = mid[(mid.side == side) & (mid.end <= one.start)].tail(1)
                if len(way_in) and one.start - way_in.end.iloc[0] < 15 * MIN:
                    known[f"mid{side}{k}"] = way_in.y.iloc[0]
            left = mid[(mid.side == side) & (mid.up == (side == "S")) & (mid.end <= t0)]
            known |= {f"out{side}{k}": y for k, y in enumerate(left.y.tail(4)[::-1], 1)}
        season = 2 * np.pi * (t0.dayofyear - 1 + t0.hour / 24) / 365.25
        for goal in low[low.mid.between(t0 + 60 * MIN, t0 + 270 * MIN)].itertuples():
            same, other = past.y[past.up == goal.up], past.y[past.up != goal.up]
            row = {f"same{k}": y for k, y in enumerate(same.head(2), 1)}
            row |= {f"other{k}": y for k, y in enumerate(other.head(2), 1)}
            for name, members in (("same", older.up == goal.up), ("other", older.up != goal.up)):
                values = older.y[members].head(2)
                row |= {f"older_{name}{k}": y for k, y in enumerate(values, 3)}
            row |= {"lead": (goal.mid - t0) / H, "alt": goal.alt}
            row |= {
                "hour_s": np.sin(goal.lst * np.pi / 12),
                "hour_c": np.cos(goal.lst * np.pi / 12),
            }
            row |= {"season_s": np.sin(season), "season_c": np.cos(season)}
            rows.append({"t0": t0, "target_mid": goal.mid, "y": goal.y} | known | row)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------ modeller


def with_drivers(d: pd.DataFrame, storms: pd.DataFrame, tables: tuple) -> pd.DataFrame:
    """Sürücüler, küme, eğrilebilen terimler; son 6 saatin yarısında L1 yoksa satır düşer."""
    wind, energy, hit, flux, ap30, dst = tables
    minute = pd.DatetimeIndex(d.t0.dt.floor("min"))
    moments = minute.unique()

    def latest(series: pd.Series) -> np.ndarray:
        every = series.reindex(series.index.union(moments)).ffill()
        return every.reindex(minute).to_numpy()

    parts = [d]
    for prefix, table in (("d_", wind), ("g_", energy)):
        parts.append(table.reindex(minute).reset_index(drop=True).add_prefix(prefix))
    d = pd.concat(parts, axis=1)
    start = pd.Timestamp("2001-01-01", tz="UTC")
    hours = pd.Series((hit - 10 * MIN - start) / H, index=hit)
    since = np.asarray((minute - start) / H) - latest(hours)
    d["d_shock"] = np.minimum(np.nan_to_num(since, nan=48.0), 48.0)
    d["d_flux"] = flux.reindex(d.t0.dt.normalize() - DAY).to_numpy()
    d["d_dst"] = latest(dst)
    three = ap30.rolling(6).mean()
    for name, series in (("ap30", ap30), ("ap30_3h", three), ("ap30_6h", three.shift(6))):
        d[f"d_{name}"] = latest(series)
    d["group"] = storms.cluster.reindex(d.storm).to_numpy()
    d = d[d.d_valid >= 0.5].reset_index(drop=True)
    for name in ("em_3h", "em_6h", "ap30_3h", "dst"):
        x = d[f"d_{name}"]
        root = np.sign(x) * np.sqrt(x.abs())
        bent, factor = (
            (root, root) if name in ("ap30_3h", "dst") else (4 * np.tanh(x / 4), 8 * np.tanh(x / 8))
        )
        d[f"n_{name}"] = bent
        for g in ("hour_s", "hour_c", "lead"):
            d[f"n_{name}_{g}"] = factor * d[g]
    return d


def columns_of(d: pd.DataFrame) -> dict[str, list[str]]:
    def some(*heads: str) -> list[str]:
        return [c for c in d.columns if c.startswith(heads)]

    base = some("low", "same", "other", "d_", "hour_", "season_") + ["lead", "alt"]
    full = base + some("midN", "midS", "outN", "outS", "older_", "n_")
    sets = {"B3": base, "B3c": full, "B3g": full + some("g_")}
    return sets | {
        m: sets[b] + some("polar") for b, m in (("B3", "M"), ("B3c", "Mc"), ("B3g", "Mg"))
    }


def losses(d: pd.DataFrame, models: tuple[str, ...], fold_of: dict[int, int]) -> pd.DataFrame:
    """Küme başına kayıp. Dışta 10, içte 5 kat, kümeler bölünmez; ceza içte seçilir."""
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import Ridge
    from sklearn.model_selection import GridSearchCV, PredefinedSplit
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    fold, group = d.group.map(fold_of).to_numpy(), d.group.to_numpy()
    grid = {"ridge__alpha": [0.01, 0.1, 1, 10, 100, 1000]}
    out = {}
    for model in models:
        x, y, error = d[columns_of(d)[model]].to_numpy(float), d.y.to_numpy(), np.empty(len(d))
        for k in range(10):
            fit, test = fold != k, fold == k
            order = d.t0[fit].groupby(group[fit]).min().sort_values().index
            inner = pd.Series(np.arange(len(order)) % 5, index=order).reindex(group[fit]).to_numpy()
            ridge = make_pipeline(SimpleImputer(), StandardScaler(), Ridge())
            split = PredefinedSplit(inner)
            best = GridSearchCV(ridge, grid, cv=split, scoring="neg_mean_squared_error")
            error[test] = y[test] - best.fit(x[fit], y[fit]).predict(x[test])
        out[model] = pd.Series(error**2).groupby(group).mean()
    return pd.DataFrame(out)


def gain(t: pd.DataFrame, a: str, b: str, rows: np.ndarray) -> np.ndarray:
    x, y = t[a].to_numpy()[rows].mean(-1), t[b].to_numpy()[rows].mean(-1)
    return 100 * (1 - np.sqrt(y / x))


# ------------------------------------------------------------------------------ karşılaştırma

SIDES = (("N", "north"), ("S", "south"))
SAME = {"y": "target_value", "lead": "geo_lead_time_h", "alt": "geo_altitude_km"}
SAME |= {f"low{k}": f"low_lag{k}" for k in range(1, 5)}
SAME |= {
    f"{band}{s}{k}": f"{band}_{side}_lag{k}"
    for band in ("polar", "mid")
    for s, side in SIDES
    for k in range(1, 5)
}
SAME |= {f"older_{way}{k}": f"older_{way}_lag{k}" for way in ("same", "other") for k in (3, 4)}
SAME |= {f"out{s}{k}": f"mid_out_{side}_lag{k}" for s, side in SIDES for k in (1, 4)}
SAME |= {"d_bz": "drv_bz_gsm_nt", "d_v": "drv_flow_speed_km_s", "d_em": "drv_em_mv_m"}
SAME |= {f"d_em_{h}h": f"drv_em_mem_{h}h" for h in (1, 3, 6, 10, 17)}
SAME |= {"d_em_0_60": "drv_em_lag_0_1h", "d_bz_120_180": "drv_bz_lag_2_3h"}
SAME |= {"d_valid": "drv_em_valid_6h", "d_shock": "drv_hours_since_shock"}
SAME |= {"d_flux": "drv_f107_prev_day_sfu", "d_dst": "drv_dst_latest_hour_nt"}
SAME |= {"d_ap30": "drv_ap30_latest", "d_ap30_3h": "drv_ap30_lag_0_3h"}
SAME |= {"g_ae_3h": "aur_ae_mem_3h", "g_pc_3h": "aur_pcn_mem_3h", "g_dt_now": "heat_dt_now"}


def compare(mine: pd.DataFrame, theirs: pd.DataFrame) -> None:
    """Aynı satırlar mı, aynı değerler mi."""

    def key(t0: pd.Series, goal: pd.Series) -> pd.DataFrame:
        stamps = (pd.to_datetime(x, utc=True).dt.as_unit("ns") for x in (t0, goal))
        first, second = stamps
        return pd.DataFrame({"k0": first.dt.round("min"), "k1": second.dt.round("2min")})

    a = mine.join(key(mine.t0, mine.target_mid))
    b = theirs.join(key(theirs.t0_utc, theirs.target_mid_utc))
    both = a.merge(b, on=["k0", "k1"], suffixes=("", "_there"))
    print(f"satır: burada {len(a)}, projede {len(b)}, ortak {len(both)}\n")
    print("| sütun | projedeki adı | ortanca fark | %99 | korelasyon |")
    print("| --- | --- | --- | --- | --- |")
    for here, there in SAME.items():
        x, y = both[here].astype(float), both[there].astype(float)
        good = x.notna() & y.notna()
        off = (x - y)[good].abs()
        same = np.corrcoef(x[good], y[good])[0, 1]
        print(f"| {here} | {there} | {off.median():.4f} | {off.quantile(0.99):.4f} | {same:.4f} |")


def main() -> None:
    o = omni()
    storms = storm_list(o)
    theirs = pd.read_csv(RUN / "storms.csv", index_col=0)
    design = pd.read_parquet(RUN / "design.parquet")
    seen = theirs.loc[sorted(design.info_storm_row.astype(int).unique())]
    begin = pd.to_datetime(seen.disturbance_utc, utc=True)
    used = storms[storms.begin.isin(begin) & (storms.deepest < -50)]
    there = seen.set_index(begin).reindex(used.begin)
    end = pd.to_datetime(there.window_end_utc, utc=True).to_numpy()
    print(f"fırtına: listede {len(storms)}, burada kullanılan {len(used)}, projede {len(seen)};")
    print(
        f"penceresi farklı {int((used.end.to_numpy() != end).sum())}, en düşük SYM-H'si farklı "
        f"{int((np.abs(used.symh.to_numpy() - there.min_symh_nt.to_numpy()) > 0.5).sum())}"
    )
    flux, ap30, dst = indices()
    tables = (solar_wind(o), ground(o), shocks(o), flux, ap30, dst)
    ahead, back = [], []
    for number, storm in used.iterrows():
        # Kümenin son fırtınasında çalışma pencereyle biter; ötekilerde sonraki fırtına sürer.
        rest = storms[(storms.cluster == storm.cluster) & (storms.begin > storm.begin)]
        reach = 300 * MIN if (rest.begin <= storm.end + 6 * H).any() else 0 * MIN
        first, last = storm.begin - 12 * H, storm.end + reach
        days = [track(day, flux) for day in pd.date_range(first.normalize(), last.normalize())]
        p = passes(pd.concat([t for t in days if t is not None]).loc[first:last])
        ahead.append(samples(p, storm.begin, storm.end).assign(storm=number))
        back.append(samples(exchanged(p), storm.begin, storm.end).assign(storm=number))
    d, r = (with_drivers(pd.concat(x, ignore_index=True), used, tables) for x in (ahead, back))
    compare(d, design)

    order = d.groupby("group").t0.min().sort_values().index
    fold_of = {group: k % 10 for k, group in enumerate(order)}
    whole = losses(d, MODELS, fold_of)
    grown = {}
    for name, (low, high) in {"early": (60, 105), "late": (150, 195)}.items():
        for way, t in (("there", d), ("back", r)):
            part = t[(t.lead * 60 >= low) & (t.lead * 60 < high)].reset_index(drop=True)
            grown[way, name] = losses(part, ("B3c", "Mc"), fold_of).reindex(whole.index)
    n = len(whole)
    every, draws = np.arange(n), np.random.default_rng(1).integers(0, n, (10_000, n))

    def growth(rows: np.ndarray) -> np.ndarray:
        g = {key: gain(t, "B3c", "Mc", rows) for key, t in grown.items()}
        return g["there", "late"] - g["there", "early"] - g["back", "late"] + g["back", "early"]

    asked = {
        "1. soru, M / B3, %": lambda rows: gain(whole, "B3", "M", rows),
        "2. soru, Mc / B3c, %": lambda rows: gain(whole, "B3c", "Mc", rows),
        "3. soru, puan": growth,
        "5. soru, kalan pay, %": lambda rows: (
            100 * gain(whole, "B3g", "Mg", rows) / gain(whole, "B3c", "Mc", rows)
        ),
    }
    answers = pd.read_csv(RUN / "genis/sorular.csv").loc[[0, 1, 2, 4]]
    print(f"\n{n} küme, {len(d)} satır; ters yönde {len(r)}\n")
    print("| soru | burada | projede |\n| --- | --- | --- |")
    for (name, value), found in zip(asked.items(), answers.itertuples(), strict=True):
        low, high = np.quantile(value(draws), [0.025, 0.975])
        project = (
            f"{100 * found.value:+.1f} [{100 * found.ci_low:+.1f}, {100 * found.ci_high:+.1f}]"
        )
        print(f"| {name} | {value(every):+.1f} [{low:+.1f}, {high:+.1f}] | {project} |")
    per_storm = pd.read_csv(RUN / "per_storm.csv", index_col="group")
    print("\n| model | hata burada, 100 ln | projede |\n| --- | --- | --- |")
    for model in MODELS:
        there = f"{100 * np.sqrt(per_storm[model].mean()):.2f}" if model in per_storm else "—"
        print(f"| {model} | {100 * np.sqrt(whole[model].mean()):.2f} | {there} |")


if __name__ == "__main__":
    main()
