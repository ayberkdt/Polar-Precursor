"""Sıfıra yakın ya da negatif yoğunluklar geçiş ortalamalarını bozuyor mu? Kör denetim.

    PYTHONPATH=src .venv/Scripts/python.exe plans/kanit/gecis_ici_denetim_2026-12-31.py \
        results/ana/passes.parquet

Hedef, bir geçişteki log(yoğunluk / referans) değerlerinin ortalaması. Birkaç kayıt sıfıra çok
yakınsa log ortalamayı aşağı çeker; o zaman ortalama, yoğunluğun kendi ortalamasının logaritmasından
belirgin küçük çıkar. Burada yalnız bu fark bakılıyor, her geçişin kendi içinde: hiçbir enlem
ötekiyle, hiçbir yoğunluk bir öngörü ya da sürücüyle karşılaştırılmaz.
"""

import sys

import numpy as np
import pandas as pd

BANDS = {"low": "< 30", "mid": "40-55", "polar": "> 63"}
passes = pd.read_parquet(sys.argv[1])
passes = passes[passes["complete"] & passes["band"].isin(list(BANDS))]
gap = passes["target_mean"] - np.log(passes["density_mean_kg_m3"] / passes["reference_mean_kg_m3"])
passes = passes.assign(gap=gap, year=pd.DatetimeIndex(passes["start_utc"]).year)
noisy = (passes["satellite"] == "GRACE-A") & passes["year"].between(2007, 2009)
for name, part in (("ana havuz", passes[~noisy]), ("GRACE-A 2007-2009 (dışarıda)", passes[noisy])):
    print(f"\n{name}: {len(part)} tam geçiş")
    for band, label in BANDS.items():
        g = part.loc[part["band"] == band, "gap"]
        few = (g < -0.10).mean()
        print(
            f"  {label:>6}  geçiş {len(g):6d}   ortanca {g.median():+.3f}   yüzde bir "
            f"{g.quantile(0.01):+.3f}   en küçük {g.min():+.3f}   -0,10 altı {few:.2%}"
        )
table = passes.pivot_table(
    index=["satellite", "year"], columns="band", values="gap", aggfunc=lambda g: g.quantile(0.01)
)
print("\nYüzde birlik değer, yıl yıl")
print(table[list(BANDS)].rename(columns=BANDS).round(3).to_string())
