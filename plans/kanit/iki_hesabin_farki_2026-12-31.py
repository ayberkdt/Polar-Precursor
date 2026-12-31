"""1. soruda ikinci elden hesap +%9,3, proje +%10,7: fark nereden geliyor?

    python plans/kanit/iki_hesabin_farki_2026-12-31.py <data/raw klasörü> <keşif koşusu>

`bagimsiz_hesap_2026-12-30.py` projenin kodunu kullanmadan aynı soruları yanıtlıyor. 2. soruda iki
hesap aynı sayıyı veriyor, 1. soruda 1,3 puan ayrılıyor. Burada ikisi satır satır, kat kat eşleniyor. Yalnız pilotun
gördüğü 24 küme.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.model_selection import GridSearchCV, PredefinedSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

RAW, RUN = Path(sys.argv[1]), Path(sys.argv[2])
GRID = [0.01, 0.1, 1, 10, 100, 1000]
PAIRS = (("B3", "M"), ("B3c", "Mc"))

spec = importlib.util.spec_from_file_location(
    "ikinci", Path(__file__).with_name("bagimsiz_hesap_2026-12-30.py")
)
assert spec is not None and spec.loader is not None
second = importlib.util.module_from_spec(spec)
spec.loader.exec_module(second)


def rows_of_the_second() -> tuple[pd.DataFrame, pd.DataFrame]:
    """İkinci hesabın satırları ve dakikalık güneş rüzgarı tablosu."""
    m = second
    o = m.omni()
    storms = m.storm_list(o)
    catalog = pd.read_csv(RUN / "storms.csv", index_col=0)
    design = pd.read_parquet(RUN / "design.parquet", columns=["info_storm_row"])
    seen = catalog.loc[sorted(design["info_storm_row"].astype(int).unique())]
    begin = pd.to_datetime(seen["disturbance_utc"], utc=True)
    used = storms[storms.begin.isin(begin) & (storms.deepest < -50)]
    flux, ap30, dst = m.indices()
    wind = m.solar_wind(o)
    tables = (wind, m.ground(o), m.shocks(o), flux, ap30, dst)
    parts = []
    for number, storm in used.iterrows():
        rest = storms[(storms.cluster == storm.cluster) & (storms.begin > storm.begin)]
        reach = 300 * m.MIN if (rest.begin <= storm.end + 6 * m.H).any() else 0 * m.MIN
        first, last = storm.begin - 12 * m.H, storm.end + reach
        days = [m.track(day, flux) for day in pd.date_range(first.normalize(), last.normalize())]
        p = m.passes(pd.concat([t for t in days if t is not None]).loc[first:last])
        parts.append(m.samples(p, storm.begin, storm.end).assign(storm=number))
    return m.with_drivers(pd.concat(parts, ignore_index=True), used, tables), wind


def fitted(d: pd.DataFrame, model: str, penalties: list[float] | None) -> tuple[pd.Series, list]:
    """Küme başına kayıp ve kat başına ceza; ``penalties`` verilirse seçmeden onlarla."""
    order = d.groupby("group").t0.min().sort_values().index
    fold = d["group"].map({g: k % 10 for k, g in enumerate(order)}).to_numpy()
    group = d["group"].to_numpy()
    x, y = d[second.columns_of(d)[model]].to_numpy(float), d["y"].to_numpy()
    error, chosen = np.empty(len(d)), []
    for k in range(10):
        fit, test = fold != k, fold == k
        begin = d["t0"][fit].groupby(group[fit]).min().sort_values().index
        inner = pd.Series(np.arange(len(begin)) % 5, index=begin).reindex(group[fit]).to_numpy()
        grid = GRID if penalties is None else [penalties[k]]
        ridge = make_pipeline(SimpleImputer(), StandardScaler(), Ridge())
        best = GridSearchCV(
            ridge, {"ridge__alpha": grid}, cv=PredefinedSplit(inner),
            scoring="neg_mean_squared_error",
        ).fit(x[fit], y[fit])  # fmt: skip
        chosen.append(best.best_params_["ridge__alpha"])
        error[test] = y[test] - best.predict(x[test])
    return pd.Series(error**2).groupby(group).mean(), chosen


def gain(before: pd.Series, after: pd.Series) -> float:
    return 100 * (1 - np.sqrt(after.mean() / before.mean()))


def main() -> None:
    from polar_precursor.config import load_config
    from polar_precursor.design.ladder import step
    from polar_precursor.experiment.pipeline import with_needed_terms
    from polar_precursor.statistics import single_instants
    from polar_precursor.validation.crossval import alpha_key
    from polar_precursor.validation.moments import fast_cross_validate

    d, wind = rows_of_the_second()
    d = d.reset_index(drop=True)
    design = pd.read_parquet(RUN / "design.parquet")
    forecasts = pd.read_parquet(RUN / "predictions.parquet")
    per_storm = pd.read_csv(RUN / "per_storm.csv", index_col="group")
    config = load_config(Path(__file__).resolve().parents[2] / "configs/main.toml")

    def key(t0: pd.Series, goal: pd.Series) -> pd.MultiIndex:
        first, last = (pd.to_datetime(x, utc=True).dt.as_unit("ns") for x in (t0, goal))
        return pd.MultiIndex.from_arrays([first.dt.round("min"), last.dt.round("2min")])

    mine, theirs = key(d["t0"], d["target_mid"]), key(design["t0_utc"], design["target_mid_utc"])
    print("1. Yalnız birinde olan öngörü anları\n")
    print("| an (UTC) | hangisinde | satır | son 360 dakikada dolu: proje | ikinci hesap |")
    print("| --- | --- | --- | --- | --- |")
    shares = design.groupby("t0_utc")["drv_em_valid_6h"].first()
    for where, times in (
        ("proje", design["t0_utc"][~theirs.isin(mine)]),
        ("ikinci hesap", d["t0"][~mine.isin(theirs)]),
    ):
        for t0, count in times.value_counts().sort_index().items():
            here = 360 * wind["valid"].get(t0.floor("min"), np.nan)
            there = 360 * shares.get(t0, np.nan)
            print(f"| {t0:%Y-%m-%d %H:%M:%S} | {where} | {count} | {there:.0f} | {here:.0f} |")

    print("\n2. Bir anın hatası sayılmazsa (modeller aynı), en etkili üç an\n")
    print("| karşılaştırma | an (UTC) | satır | kazanç, % | değişim, puan |")
    print("| --- | --- | --- | --- | --- |")
    without = {}
    for a, b in PAIRS:
        table = single_instants(design, forecasts, reference=a, candidate=b, by_satellite=True)
        print(f"| {b} / {a} | hepsi sayılınca | | {gain(per_storm[a], per_storm[b]):+.2f} | |")
        for row in table.head(3).itertuples():
            print(
                f"| {b} / {a} | {row.t0_utc:%Y-%m-%d %H:%M:%S} | {row.rows} | "
                f"{100 * row.relative_rmse_reduction:+.2f} | {100 * row.change:+.2f} |"
            )
        without[a] = 100 * table["relative_rmse_reduction"].iloc[0]
    worst = design["t0_utc"] == pd.Timestamp("2003-10-29 21:44:10", tz="UTC")
    print("\n29 Ekim 2003 21:44, ln(yoğunluk / sakin gün); 0,7 iki kat demek:")
    shown = pd.concat(
        [design["lead_time_min"], design["target_value"], forecasts[["B3", "M", "B3c", "Mc"]]],
        axis=1,
    )[worst.to_numpy()]
    print(shown.round(2).to_string(index=False))

    print("\n3. Cezalar ve kalan fark (1. soru, M / B3)\n")
    rows = with_needed_terms(design, ("B3", "M")).reset_index(drop=True)
    result = fast_cross_validate(rows, [step("B3"), step("M")], config)
    own = {name: fitted(d, name, None) for name in ("B3", "M")}
    same = {}
    for name in ("B3", "M"):
        found = list(result.alphas[alpha_key(name, "CHAMP")])
        print(f"{name}: projede {found}, burada {own[name][1]}")
        same[name] = fitted(d, name, found)[0]
    print("\n| hesap | M / B3, % |\n| --- | --- |")
    print(f"| proje | {gain(per_storm['B3'], per_storm['M']):+.2f} |")
    print(f"| proje, 29 Ekim 2003 21:44 sayılmadan | {without['B3']:+.2f} |")
    print(f"| ikinci hesap, projenin cezalarıyla | {gain(same['B3'], same['M']):+.2f} |")
    print(f"| ikinci hesap | {gain(own['B3'][0], own['M'][0]):+.2f} |")

    october = d.loc[d["t0"].between("2003-10-29", "2003-10-31"), "group"].mode()[0]
    there = design.loc[design["t0_utc"].between("2003-10-29", "2003-10-31"), "group"].mode()[0]
    print("\nEkim 2003 kümesinin hatası hiç sayılmazsa (modeller aynı):")
    print(
        f"proje {gain(per_storm['B3'].drop(there), per_storm['M'].drop(there)):+.2f}, ikinci ",
        end="",
    )
    print(f"hesap {gain(own['B3'][0].drop(october), own['M'][0].drop(october)):+.2f}")


if __name__ == "__main__":
    main()
