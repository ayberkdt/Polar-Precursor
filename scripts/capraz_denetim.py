"""Başlıktaki sayıları ikinci bir uygulamayla (Uncertis) yeniden hesapla.

    PYTHONPATH=src .venv/Scripts/python.exe scripts/capraz_denetim.py results/ana_<tarih>

Bildiriye giren sayılar numpy ile hesaplanır; Uncertis (github.com/ayberkdt/uncertis, yalnız
standart kitaplık, Python 3.11+) aynı sayıları kendi koduyla üretir. Girdi: koşu klasöründeki
per_storm.csv, lead.csv ve numbers.json; varsa genis/timing.csv ve genis/direction_storms.csv.
Çıktı: aynı klasöre capraz_denetim.md.

Karşılaştırılan: H1 ve H1b çiftlerinin göreli RMSE azalması ile yüzdelik bootstrap aralığı, 3.
araştırma sorusunun ölçüsü (plans/19) ve aralığı, öngörü kutularının Holm düzeltmesi, fırtına
düzeyinde t sınaması. Eklenen: Wilcoxon işaretli sıra ve işaret testi; ikisi de büyük fırtınaların
ağırlığına bağlı değildir ve karar kuralına girmez.
BCa aralığı bilerek yok: bu istatistikte gerçek değeri yüzdelikten daha seyrek içeriyor
(plans/kanit/aralik_kapsama_kaniti_cikti_*.txt).
İki uygulama aynı veriyi ve aynı tanımı kullanır: yazım hatasını yakalar, yanlış kurulmuş bir
soruyu yakalamaz.
"""

from __future__ import annotations

import json
import math
import sys
from collections.abc import Sequence
from pathlib import Path

import pandas as pd
from uncertis.stats.inference.testing.ksample import sign_test
from uncertis.stats.inference.testing.multiple_testing import adjust_p_values
from uncertis.stats.inference.testing.parametric import one_sample_t_test
from uncertis.stats.inference.testing.rank_tests import wilcoxon_signed_rank_test
from uncertis.stats.inference.testing.resampling import bootstrap_confidence_interval

from polar_precursor.experiment.mechanism import EARLY, LATE, span
from polar_precursor.experiment.questions import APART
from polar_precursor.experiment.report import markdown_table, utf8_output
from polar_precursor.statistics.nested import storm_t_test

RESAMPLES = 10_000
SEED = 20270412
#: n çekimle bulunan %2,5'lik ucun standart hatası, aralık genişliği cinsinden bunun 1/√n katıdır
#: (normal dağılım: √(0,025·0,975) / (φ(1,96)·3,92)). Dört standart hataya kadar fark uyuşma
#: sayılır; iki taraf da 10 000 çekerse bu, genişliğin %4'üdür.
END_ERROR_IN_WIDTHS = 0.68


def reduction(pairs: Sequence[tuple[float, float]]) -> float:
    """1 - RMSE_aday / RMSE_başvuru, fırtınalar eşit ağırlıklı."""
    return 1.0 - math.sqrt(math.fsum(c for _, c in pairs) / math.fsum(r for r, _ in pairs))


def growth(rows: Sequence[tuple[float, ...]]) -> float:
    """3. soru: kazancın süreyle büyümesi, kutuptan ekvatora eksi ekvatordan kutba.

    Satır başına bir fırtına; sütunlar iki yön x (geç, erken) için (başvuru, aday) kayıpları.
    """
    late, early, back_late, back_early = (
        reduction([(row[k], row[k + 1]) for row in rows]) for k in (0, 2, 4, 6)
    )
    return (late - early) - (back_late - back_early)


def growth_rows(storms: pd.DataFrame) -> list[tuple[float, ...]]:
    cells = [
        (way, lead)
        for way in ("pole to equator", "equator to pole")
        for lead in (span(LATE), span(EARLY))
    ]
    table = storms.set_index(["direction", "lead_time", "group"])[["B3c", "Mc"]]
    return [
        tuple(float(v) for way, lead in cells for v in table.loc[(way, lead, group)])
        for group in storms["group"].unique()
    ]


def losses_of(per_storm: pd.DataFrame, reference: str, candidate: str) -> list[tuple[float, float]]:
    return [
        (float(r), float(c))
        for r, c in zip(per_storm[reference], per_storm[candidate], strict=True)
        if math.isfinite(r) and math.isfinite(c)
    ]


def cross_check(
    per_storm: pd.DataFrame,
    lead: pd.DataFrame,
    numbers: dict[str, float],
    decision: pd.DataFrame | None = None,
    resamples: int = RESAMPLES,
    lead_growth: tuple[pd.DataFrame, pd.DataFrame] | None = None,
) -> tuple[pd.DataFrame, bool]:
    """``resamples``: koşunun kendi yeniden örnekleme sayısı; ``lead_growth``: timing.csv ve
    direction_storms.csv."""
    rows: list[dict[str, object]] = []
    end_error = END_ERROR_IN_WIDTHS * math.sqrt(1.0 / resamples + 1.0 / RESAMPLES)

    def compared(name: str, ours: float, theirs: float, tolerance: float) -> None:
        rows.append(
            {
                "sayı": name,
                "polar_precursor": ours,
                "uncertis": theirs,
                "sonuç": "uyuşuyor" if abs(ours - theirs) <= tolerance else "UYUŞMUYOR",
            }
        )

    def pair(reference: str, candidate: str, ours: tuple[float, float, float], label: str) -> None:
        pairs = losses_of(per_storm, reference, candidate)
        interval = bootstrap_confidence_interval(
            reduction, pairs, method="percentile", replicates=RESAMPLES, seed=SEED
        ).interval
        chance = 4.0 * end_error * (ours[2] - ours[1]) + 0.0051  # son terim yuvarlama
        compared(f"{label}azalma (%)", ours[0], 100.0 * reduction(pairs), 0.0051)
        compared(f"{label}aralık altı (%)", ours[1], 100.0 * interval.lower, chance)
        compared(f"{label}aralık üstü (%)", ours[2], 100.0 * interval.upper, chance)

    head = tuple(numbers[f"h1_{name}_percent"] for name in ("rmse_reduction", "ci_low", "ci_high"))
    pair("B3", "M", (head[0], head[1], head[2]), "")
    if decision is not None:
        for row in decision[decision["hypothesis"] == "H1b"].itertuples():
            candidate, reference = str(row.comparison).split(" vs ")
            ours = (row.relative_rmse_reduction, row.ci_low, row.ci_high)
            shown = tuple(round(100.0 * float(value), 2) for value in ours)
            pair(reference, candidate, (shown[0], shown[1], shown[2]), f"{row.comparison}: ")
    if lead_growth is not None:
        timing, storms = lead_growth
        ours_row = timing[(timing["with_polar"] == "Mc") & (timing["direction"] == APART)].iloc[0]
        rows_of_storms = growth_rows(storms)
        interval = bootstrap_confidence_interval(
            growth, rows_of_storms, method="percentile", replicates=RESAMPLES, seed=SEED
        ).interval
        found = [100.0 * float(ours_row[c]) for c in ("difference", "ci_low", "ci_high")]
        # her iki tarafta da 10 000 çekim (experiment.mechanism)
        chance = 4.0 * END_ERROR_IN_WIDTHS * math.sqrt(2.0 / RESAMPLES) * (found[2] - found[1])
        compared("3. soru: büyüme farkı (puan)", found[0], 100.0 * growth(rows_of_storms), 1e-6)
        compared("3. soru: aralık altı (puan)", found[1], 100.0 * interval.lower, chance)
        compared("3. soru: aralık üstü (puan)", found[2], 100.0 * interval.upper, chance)
    adjusted = adjust_p_values([float(p) for p in lead["p_raw"]], method="holm")
    for level, ours, theirs in zip(
        lead["lead_bin"], lead["p_holm"], adjusted.adjusted_p_values, strict=True
    ):
        compared(f"Holm p, {level} dk", float(ours), float(theirs), 1e-9)
    gains = [r - c for r, c in losses_of(per_storm, "B3", "M")]
    student = one_sample_t_test(gains, alternative="greater")
    compared("t sınaması p (tek yönlü)", storm_t_test(gains)["p_one_sided"], student.p_value, 1e-9)
    agree = all(row["sonuç"] == "uyuşuyor" for row in rows)
    extra = {
        "Wilcoxon p (tek yönlü)": wilcoxon_signed_rank_test(gains, alternative="greater").p_value,
        "işaret testi p (tek yönlü)": sign_test(gains, alternative="greater").p_value,
    }
    rows += [
        {"sayı": name, "polar_precursor": math.nan, "uncertis": value, "sonuç": "ek bilgi"}
        for name, value in extra.items()
    ]
    return pd.DataFrame(rows), agree


def main(argv: list[str]) -> int:
    utf8_output()
    if len(argv) != 1:
        print(__doc__)
        return 2
    folder = Path(argv[0])
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    parts = [folder / "genis" / f"{name}.csv" for name in ("timing", "direction_storms")]
    table, agree = cross_check(
        pd.read_csv(folder / "per_storm.csv"),
        pd.read_csv(folder / "lead.csv"),
        json.loads((folder / "numbers.json").read_text(encoding="utf-8")),
        pd.read_csv(folder / "decision.csv") if (folder / "decision.csv").exists() else None,
        int(manifest["config"]["test"]["bootstrap_resamples"]),
        tuple(pd.read_csv(path) for path in parts) if all(p.exists() for p in parts) else None,
    )
    text = "\n".join(
        [
            f"# Çapraz denetim: {folder.name}",
            "",
            f"Uncertis ile {RESAMPLES} yeniden örnekleme, tohum {SEED}.",
            "",
            markdown_table(table),
            "",
            "İki uygulama uyuşuyor." if agree else "UYUŞMAYAN SAYI VAR: metne girmeden önce bul.",
            "",
        ]
    )
    (folder / "capraz_denetim.md").write_text(text, encoding="utf-8")
    print(text)
    return 0 if agree else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
