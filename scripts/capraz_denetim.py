"""Başlıktaki sayıları ikinci bir uygulamayla (Uncertis) yeniden hesapla.

    PYTHONPATH=src .venv/Scripts/python.exe scripts/capraz_denetim.py results/ana_<tarih>

Bildiriye giren sayılar numpy ile hesaplanır; Uncertis (github.com/ayberkdt/uncertis, yalnız
standart kitaplık, Python 3.11+) aynı sayıları kendi koduyla üretir. Girdi: koşu klasöründeki
per_storm.csv, lead.csv ve numbers.json. Çıktı: aynı klasöre capraz_denetim.md.

Karşılaştırılan: göreli RMSE azalması, yüzdelik bootstrap aralığı, öngörü kutularının Holm
düzeltmesi. Eklenen: Wilcoxon işaretli sıra ve işaret testi; ikisi de büyük fırtınaların
ağırlığına bağlı değildir ve karar kuralına girmez. BCa aralığı bilerek yok: bu istatistikte
gerçek değeri yüzdelikten daha seyrek içeriyor (plans/kanit/aralik_kapsama_kaniti_cikti_*.txt).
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
from uncertis.stats.inference.testing.rank_tests import wilcoxon_signed_rank_test
from uncertis.stats.inference.testing.resampling import bootstrap_confidence_interval

from polar_precursor.experiment.report import markdown_table

RESAMPLES = 10_000
SEED = 20270412
#: İki bağımsız 10 000'lik çekimin %2,5'lik uçları birbirinden bu kadar ayrılabilir (yüzde puan).
TOLERANCE_POINTS = 0.25


def reduction(pairs: Sequence[tuple[float, float]]) -> float:
    """1 - RMSE_aday / RMSE_başvuru, fırtınalar eşit ağırlıklı."""
    return 1.0 - math.sqrt(math.fsum(c for _, c in pairs) / math.fsum(r for r, _ in pairs))


def cross_check(
    per_storm: pd.DataFrame, lead: pd.DataFrame, numbers: dict[str, float]
) -> tuple[pd.DataFrame, bool]:
    pairs = [
        (float(r), float(c))
        for r, c in zip(per_storm["B3"], per_storm["M"], strict=True)
        if math.isfinite(r) and math.isfinite(c)
    ]
    interval = bootstrap_confidence_interval(
        reduction, pairs, method="percentile", replicates=RESAMPLES, seed=SEED
    ).interval
    rows: list[dict[str, object]] = []

    def compared(name: str, ours: float, theirs: float, tolerance: float) -> None:
        rows.append(
            {
                "sayı": name,
                "polar_precursor": ours,
                "uncertis": theirs,
                "sonuç": "uyuşuyor" if abs(ours - theirs) <= tolerance else "UYUŞMUYOR",
            }
        )

    compared("azalma (%)", numbers["h1_rmse_reduction_percent"], 100.0 * reduction(pairs), 0.0051)
    for name, ours, theirs in (
        ("aralık altı (%)", numbers["h1_ci_low_percent"], interval.lower),
        ("aralık üstü (%)", numbers["h1_ci_high_percent"], interval.upper),
    ):
        compared(name, ours, 100.0 * theirs, TOLERANCE_POINTS)
    adjusted = adjust_p_values([float(p) for p in lead["p_raw"]], method="holm")
    for level, ours, theirs in zip(
        lead["lead_bin"], lead["p_holm"], adjusted.adjusted_p_values, strict=True
    ):
        compared(f"Holm p, {level} dk", float(ours), float(theirs), 1e-9)
    agree = all(row["sonuç"] == "uyuşuyor" for row in rows)
    gains = [r - c for r, c in pairs]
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
    if len(argv) != 1:
        print(__doc__)
        return 2
    folder = Path(argv[0])
    table, agree = cross_check(
        pd.read_csv(folder / "per_storm.csv"),
        pd.read_csv(folder / "lead.csv"),
        json.loads((folder / "numbers.json").read_text(encoding="utf-8")),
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
