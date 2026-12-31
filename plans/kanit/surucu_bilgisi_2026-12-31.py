"""Taban, güneş rüzgarını hangi ana kadar biliyor? Öngörünün kendi dakikası ve L1'in öncülüğü.

    PYTHONPATH=src python plans/kanit/surucu_bilgisi_2026-12-31.py <kök> <results/kesif_…> [csv]

OMNI'nin zaman damgası, rüzgarın Dünya'nın yay şokuna vardığı andır; ölçüldüğü an değil. Taban, t0'a
kadar VARMIŞ rüzgarı bilir. İki yönden eleştirilebilir:

* t0 dakikanın ortasındaysa, o dakikanın ortalaması en çok 59 saniye sonrasını görür (`-1 dk`).
* L1'deki bir öngörücü, yarım saat ile bir saat sonra VARACAK rüzgarı çoktan ölçmüştür. Taban bunu
  bilmiyorsa kutup geçişinin kazancı, L1'in zaten bildiği bir şey olabilir (`+30`, `+45`, `+60 dk`;
  `L1'de ölçülen`: her dakika için OMNI'nin yazdığı kaydırma süresi, rüzgarı Dünya'ya yakın bir uydu
  ölçtüyse L1'den yolun süresi; telemetri gecikmesi sıfır. Koşuların `l1_lead.csv` tablosu bu).

Aynı satırlar, aynı katlar; değişen yalnız güneş rüzgarı sütunlarının okunduğu an. AE, AL, PC, ap30
ve Dst t0'da kalır. `eklendi`: önden bilinen sütunlar kayıtlıların yerine değil, yanına konur.
Yalnız pilotun gördüğü 24 CHAMP kümesi; keşiftir, hiçbir karara girmez.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig, load_config
from polar_precursor.design.drivers import delay_from_l1, measured_until
from polar_precursor.design.ladder import step
from polar_precursor.experiment.inputs import Paths, blocks_of, omni_block, read_storms
from polar_precursor.experiment.mechanism import reversed_design
from polar_precursor.experiment.pipeline import with_needed_terms
from polar_precursor.experiment.questions import quick_answers
from polar_precursor.metrics.scores import per_storm_losses
from polar_precursor.validation.moments import fast_cross_validate
from space_environment.analysis.features import DriverFeatureBuilder
from space_environment.physics.shock import detect_shocks

ROOT = Path(__file__).resolve().parents[2]
MINUTE = pd.Timedelta(1, unit="min")
Known = Callable[[pd.Timestamp], pd.Timestamp]


def as_seen_at_l1(omni: pd.DataFrame) -> Known:
    """t anında L1'de ölçülmüş, arada boşluk bırakmadan bilinen son varış dakikası."""
    until, first = measured_until(delay_from_l1(omni)), omni.index[0]

    def known(when: pd.Timestamp) -> pd.Timestamp:
        return first + int(until[int((when - first) / MINUTE)]) * MINUTE

    return known


def solar_wind_at(
    moments: pd.DatetimeIndex, config: ExperimentConfig, paths: Paths
) -> dict[str, pd.DataFrame]:
    """Her seçenek için, istenen anlarda güneş rüzgarı sütunları."""
    ways: dict[str, list[pd.DataFrame]] = {}
    for first, last in blocks_of(config):
        mine = moments[(moments.year >= first) & (moments.year <= last)]
        if not len(mine):
            continue
        omni = omni_block(paths, config, first, last)
        builder = DriverFeatureBuilder(omni, shocks=detect_shocks(omni))
        own = as_seen_at_l1(omni)
        reads: dict[str, Known] = {
            "t0'ın dakikası": lambda t: t,
            "-1 dk": lambda t: t - MINUTE,
            "+30 dk": lambda t: t + 30 * MINUTE,
            "+45 dk": lambda t: t + 45 * MINUTE,
            "+60 dk": lambda t: t + 60 * MINUTE,
            "L1'de ölçülen": own,
        }
        for name, read in reads.items():
            rows = [builder.features_at(read(t)) for t in mine]
            ways.setdefault(name, []).append(pd.DataFrame(rows, index=mine).add_prefix("drv_"))
        ahead = pd.Series([(own(t) - t) / MINUTE for t in mine], index=mine)
        ways.setdefault("öne", []).append(ahead.to_frame("öne"))
    return {name: pd.concat(parts) for name, parts in ways.items()}


def swapped(frame: pd.DataFrame, when: pd.Series, table: pd.DataFrame, add: bool) -> pd.DataFrame:
    """Güneş rüzgarı sütunları yeni okunuşlarıyla; ``add`` ise eskilerin yanına."""
    asked = when.notna()
    values = table.reindex(pd.DatetimeIndex(when[asked]).floor("min"))
    if values.empty:
        raise ValueError("hiç an yok")
    out = frame.copy()
    for column in table.columns:
        if add and ("sym" in column):
            continue
        name = column.replace("drv_", "drv_ahead_", 1) if add else column
        new = np.full(len(frame), np.nan)
        new[asked.to_numpy()] = values[column].to_numpy()
        out[name] = new
    return out


def errors(design: pd.DataFrame, config: ExperimentConfig) -> dict[str, float]:
    models = ("B3", "M", "B3c", "Mc")
    rows = with_needed_terms(design, models).reset_index(drop=True)
    result = fast_cross_validate(rows, [step(m) for m in models], config)
    losses = per_storm_losses(rows, result.predictions, by_satellite=True)
    return {m: 100 * float(np.sqrt(losses[m].mean())) for m in models}


def interval(value: float, low: float, high: float) -> str:
    return f"{100 * value:+.1f} [{100 * low:+.1f}, {100 * high:+.1f}]"


def main(root: Path, run: Path, out: Path | None) -> None:
    config = load_config(ROOT / "configs/main.toml")
    storms = replace(config.storms, satellites=("CHAMP",), period_end="2005-12-31")
    config, paths = replace(config, storms=storms), Paths(root)
    catalog = read_storms(run / "storms.csv")
    design = pd.read_parquet(run / "design.parquet")
    passes = pd.read_parquet(run / "passes.parquet")
    low_ends = passes["end_utc"].where(
        passes["drv_em_mv_m"].notna() | passes["drv_ap30_latest"].notna()
    )
    asked = pd.DatetimeIndex(pd.concat([design["t0_utc"], low_ends.dropna()])).floor("min")
    tables = solar_wind_at(asked.unique().sort_values(), config, paths)
    ahead = tables.pop("öne").loc[pd.DatetimeIndex(design["t0_utc"]).floor("min").unique(), "öne"]
    print(
        f"{len(design)} satır, {design['group'].nunique()} küme, {design['t0_utc'].nunique()} an. "
        "L1'de ölçülmüş, t0'dan sonra varacak rüzgar, dakika: ortanca "
        f"{ahead.median():.0f}, %10-%90 {ahead.quantile(0.1):.0f}-{ahead.quantile(0.9):.0f}"
    )
    same = tables["t0'ın dakikası"].reindex(pd.DatetimeIndex(design["t0_utc"]).floor("min"))
    worst = max(
        float(np.nanmax(np.abs(same[c].to_numpy() - design[c].to_numpy())))
        for c in same.columns
        if c in design.columns
    )
    print(f"kayıtlı sütunlar yeniden kurulunca en büyük fark: {worst:.2g}\n")
    options = [(name, name, False) for name in tables]
    options += [("kayıtlı + L1'de ölçülen (eklendi)", "L1'de ölçülen", True)]
    found = []
    for label, name, add in options:
        rows = swapped(design, design["t0_utc"], tables[name], add)
        there = swapped(passes, low_ends, tables[name], add)
        turned = reversed_design(rows, there, catalog, config)
        answers, parts = quick_answers(rows, turned, config)
        error = errors(rows, config)
        lead = parts["direction_lead"]
        lead = lead[lead["direction"] == "pole to equator"]
        found.append(
            {"taban ne biliyor": label}
            | {f"hata {m}": v for m, v in error.items()}
            | {
                f"{q}{end}": float(answers.iloc[k][column])
                for k, q in ((0, "1"), (1, "2"), (2, "3"), (4, "5"))
                for column, end in (("value", ""), ("ci_low", " alt"), ("ci_high", " üst"))
            }
            | {
                f"2, {b} dk": float(v)
                for b, v in zip(lead["lead_bin"], lead["relative_rmse_reduction"], strict=True)
            }
        )
        one = found[-1]
        print(
            f"{label:34s} hata B3 {error['B3']:.2f} M {error['M']:.2f} B3c {error['B3c']:.2f} "
            f"Mc {error['Mc']:.2f} | "
            + " | ".join(
                f"{q}: {interval(one[q], one[q + ' alt'], one[q + ' üst'])}"
                for q in ("1", "2", "3", "5")
            )
            + " | süreyle "
            + " ".join(f"{100 * v:+.1f}" for k, v in one.items() if k.startswith("2, ")),
            flush=True,
        )
    dropped = tables["-1 dk"].reindex(pd.DatetimeIndex(design["t0_utc"]).floor("min"))
    fewer = (dropped["drv_em_valid_6h"] < config.pool.min_driver_fraction).to_numpy()
    print(f"\nKendi dakikası sayılmayınca havuz kuralından düşen satır: {int(fewer.sum())}")
    if fewer.any():
        kept = design[~fewer].reset_index(drop=True)
        rows = swapped(kept, kept["t0_utc"], tables["-1 dk"], False)
        turned = reversed_design(
            rows, swapped(passes, low_ends, tables["-1 dk"], False), catalog, config
        )
        answers, _ = quick_answers(rows, turned, config)
        for k in (0, 1, 2, 4):
            a = answers.iloc[k]
            print(f"  {a['question'][:2]} {interval(a['value'], a['ci_low'], a['ci_high'])}")
    if out is not None:
        pd.DataFrame(found).to_csv(out, index=False)


if __name__ == "__main__":
    argv = sys.argv[1:]
    main(Path(argv[0]), Path(argv[1]), Path(argv[2]) if len(argv) > 2 else None)
