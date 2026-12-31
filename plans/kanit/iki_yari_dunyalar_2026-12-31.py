"""Keşfin iki yarısı arasındaki fark fırtınaların ve yörüngenin eseri olabilir mi?

    PYTHONPATH=src:scripts python plans/kanit/iki_yari_dunyalar_2026-12-31.py <kök>
        <kesif_ klasörü> <çıktı.csv> [kaç dünya]

Gerçek veride kazanç 2003 baharından sonraki 12 kümede öncekilerin iki katı
(`iki_yari_2026-12-31.py`). Yörünge, yerel saat, veri boşlukları ve güneş rüzgarı da iki yarıda
farklı. Burada bunların hepsi gerçek, yalnız yoğunluk uydurma; uydurma yoğunluğun yasası bütün
fırtınalarda aynı. Orada da ikinci yarı bu kadar önde çıkıyorsa fark termosferi anlatmaz.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import kor_dunyalar
import numpy as np
import pandas as pd

from polar_precursor.config import load_config
from polar_precursor.design.ladder import ladder
from polar_precursor.experiment.inputs import Paths
from polar_precursor.experiment.pipeline import with_needed_terms
from polar_precursor.experiment.same_storms import SameStorms
from polar_precursor.metrics.scores import per_storm_losses
from polar_precursor.validation.moments import fast_cross_validate

REPO = Path(__file__).resolve().parents[2]
MODELS = ("B3", "M", "B3c", "Mc")
KINDS = ("l1_olculen", "l1_hizli", "kutup_onde_zayif", "kutup_onde")


def halves(losses: pd.DataFrame, order: np.ndarray) -> dict[str, float]:
    """RMSE azalması (%), zamana göre ilk ve son yarıda."""
    out = {}
    for name, rows in (("ilk", order[: len(order) // 2]), ("son", order[len(order) // 2 :])):
        mean = losses.loc[rows, list(MODELS)].mean()
        out[f"M_{name}"] = 100 * (1 - np.sqrt(mean["M"] / mean["B3"]))
        out[f"Mc_{name}"] = 100 * (1 - np.sqrt(mean["Mc"] / mean["B3c"]))
    return out


def main() -> int:
    root, run, out = (Path(p) for p in sys.argv[1:4])
    count = int(sys.argv[4]) if len(sys.argv) > 4 else 25
    main_config = load_config(REPO / "configs/main.toml")
    storms = replace(main_config.storms, satellites=("CHAMP",), period_end="2005-12-31")
    config, paths = replace(main_config, storms=storms), Paths(root)
    catalog = pd.read_csv(run / "storms.csv", index_col=0)
    used = pd.read_parquet(run / "design.parquet", columns=["info_storm_row"])["info_storm_row"]
    only = pd.to_datetime(catalog["disturbance_utc"], utc=True).loc[used.astype(int).unique()]
    same = SameStorms(paths, config, out.parent / f"calisma_{out.stem}", only=list(only))
    felt, unsure = kor_dunyalar.what_the_ground_felt(paths, config)
    print("fırtınalar hazır", flush=True)
    rows = []
    for number in range(count):
        for kind in KINDS:
            truth = replace(kor_dunyalar.WORLDS[kind], seed=3_000 + number, driver_error_sd=unsure)
            design = same.designs(same.pass_means(same.density(truth, felt)))[0]
            design = with_needed_terms(design, MODELS).reset_index(drop=True)
            found = fast_cross_validate(design, ladder(MODELS), config).predictions
            losses = per_storm_losses(design, found, by_satellite=True)
            order = design.groupby("group")["t0_utc"].min().sort_values().index.to_numpy()
            rows.append({"dünya": kind, "no": number, "küme": len(order), **halves(losses, order)})
        pd.DataFrame(rows).to_csv(out, index=False)
    table = pd.DataFrame(rows)
    for pair in ("M", "Mc"):
        table[f"{pair}_fark"] = table[f"{pair}_son"] - table[f"{pair}_ilk"]
    print(table.groupby("dünya", sort=False)[["küme", "M_ilk", "M_son", "Mc_ilk", "Mc_son"]]
          .median().round(1).to_string())  # fmt: skip
    for pair, real in (("M", 6.9), ("Mc", 1.9)):
        part = table.groupby("dünya", sort=False)[f"{pair}_fark"]
        wide = part.quantile([0.025, 0.5, 0.975]).unstack().round(1)
        wide["gerçekten büyük %"] = part.apply(lambda d, r=real: 100 * (d >= r).mean()).round(0)
        print(f"\n{pair}: son yarı eksi ilk yarı, puan (gerçek veride +{real})")
        print(wide.to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
