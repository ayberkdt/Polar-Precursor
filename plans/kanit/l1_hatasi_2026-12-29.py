"""L1'deki uydu, Dünya'ya varan alanı ne kadar kaçırıyor? Üç ölçüden, gerçeği bilmeden.

    PYTHONPATH=src python plans/kanit/l1_hatasi_2026-12-29.py <kök> [ilk yıl] [son yıl]

Orta ve üstü fırtınaların pencerelerinde L1'in birleşme alanı, PC ve AE karşılaştırılır. Üçünün
hataları bağımsızsa kovaryansları her birinin hatasını verir (`experiment/felt.py`); yoğunluk
girmez. Hatalar ln birimindedir: 0,34, tipik olarak 1,4 kat demektir. PC ile AE'nin paylaştığı
başka her şey "gerçek" sayıldığı için L1'in hatası bir üst sınırdır. <kök>: data/ klasörünün
durduğu yer.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from polar_precursor.config import load_config
from polar_precursor.design.matrix import INTENSITY_ORDER
from polar_precursor.experiment.felt import collocate, three_measures
from polar_precursor.experiment.inputs import Paths, build_catalog, omni_year
from polar_precursor.twin import TwinConfig, true_over_measured
from space_environment.physics.space_weather import GfzIndexProvider

ROOT = Path(__file__).resolve().parents[2]
NAMES = ["l1", "pc", "ae"]


def main(root: Path, first: int = 2001, last: int = 2005) -> int:
    paths, config = Paths(root), load_config(ROOT / "configs/main.toml")
    wind = pd.concat([omni_year(paths, year) for year in range(first, last + 1)])
    provider = GfzIndexProvider.from_file(paths.gfz, geomagnetic="measured")
    span = replace(config.storms, period_start=f"{first}-01-01", period_end=f"{last}-12-31")
    storms = build_catalog(paths, replace(config, storms=span), provider)
    wanted = INTENSITY_ORDER[INTENSITY_ORDER.index(config.pool.min_class) :]
    storms = storms[storms["cluster_class"].isin(wanted)]

    def in_storms(table: pd.DataFrame) -> pd.DataFrame:
        cluster = pd.Series(-1, index=table.index)
        for _, storm in storms.iterrows():
            cluster[storm["disturbance_utc"] : storm["window_end_utc"]] = storm["cluster"]
        return table.assign(cluster=cluster)[cluster >= 0].dropna()

    # Uydurma dünyanın varsayımı: aynı hafızalardan sonra ne kadar hata kalıyor?
    times = pd.date_range("2001-01-01", "2006-01-01", freq="5min", tz="UTC", inclusive="left")
    slip = true_over_measured(TwinConfig(driver_error_sd=0.5), times)

    print(f"{first}-{last}, {storms['cluster'].nunique()} küme")
    print("| hafıza | L1 | PC | AE | L1, küme içinde | uydurma dünyada varsayılan |")
    print("| --- | --- | --- | --- | --- | --- |")
    for memory in (None, 60.0, 120.0, 180.0, 240.0, 360.0):
        table = in_storms(three_measures(wind, memory))
        whole = collocate(table).error_sd
        inside = table[NAMES] - table.groupby("cluster")[NAMES].transform("mean")
        series = pd.Series(slip)
        weight = 1.0 - np.exp(-5.0 / memory) if memory else None
        kept = series.rolling(4).mean() if weight is None else series.ewm(alpha=weight).mean()
        label = "20 dk ortalama" if memory is None else f"{memory:.0f} dk"
        cells = [*whole, collocate(inside).error_sd[0], float(np.log(kept).std())]
        print(f"| {label} | " + " | ".join(f"{value:.2f}" for value in cells) + " |")
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), *map(int, sys.argv[2:4])))
