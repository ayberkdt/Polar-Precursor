"""Hat doğrulaması: üst üste bindirilmiş epok (plans/07, "Hat doğrulaması (kapıdan önce)").

    PYTHONPATH=src .venv/Scripts/python.exe scripts/epok_dogrulama.py [CHAMP|GRACE-A]
        [--siddet strong]

Önce `scripts/ana_analiz.py hazirla` (fırtına tablosu oradan okunur). Her fırtınanın
ln(yoğunluk/referans) izi 3° QD enlem × 1,5 saat kutulara dağıtılır, epok öncesi ortalaması
çıkarılır, fırtınalar eşit ağırlıkla ortalanır. Epok: ana evre başlangıcı (kural 2, plans/05).
İz ve referans aynı irtifada olduğundan oran, aynı modelle 410 km'ye indirgenmiş oranla aynıdır.

Beklenen (plans/07; bildiriden): yüksek enlem ilk kutuda (1,5 sa), ekvator 3 sa içinde, yüksek
enlem tepe ~6. saatte. Bu sıra çıkmıyorsa istatistikten önceki bir adımda hata vardır. Kutbun
ekvatordan önce gelmesi beklenen bir şeydir, öngörü katkısının kanıtı DEĞİLDİR: katkıyı yalnız
M ile B3 farkı gösterir.

Çıktı: results/epok_<uydu>_<tarih>/ (ozet.md, bantlar.csv, kutular.csv).
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from polar_precursor.config import load_config
from polar_precursor.design.matrix import INTENSITY_ORDER
from polar_precursor.experiment.dataset import daily_file, load_storm_track, storm_days
from polar_precursor.experiment.inputs import SATELLITE_YEARS, Paths, missing_inputs
from polar_precursor.experiment.report import markdown_table, utf8_output
from space_environment.analysis.reference_density import REFERENCE_COLUMN, QuietNrlmsisReference
from space_environment.analysis.superposed_epoch import (
    BandCurve,
    EpochGrid,
    band_curves,
    composite,
    storm_grid,
)
from space_environment.physics.space_weather import GfzIndexProvider

ROOT = Path(__file__).resolve().parents[1]
PATHS = Paths(ROOT)
BANDS = {
    "yüksek (63-90°)": (63.0, 90.0),
    "orta (42-54°)": (42.0, 54.0),
    "alçak (0-30°)": (0.0, 30.0),
}
EXPECTED = {"yüksek (63-90°)": "en geç 1,5", "orta (42-54°)": "-", "alçak (0-30°)": "en geç 3"}


def one_storm(
    epoch: pd.Timestamp,
    folder: Path,
    satellite: str,
    reference: QuietNrlmsisReference,
    grid: EpochGrid,
) -> np.ndarray | None:
    """Tek fırtınanın kutuları; günlük dosyaların %70'inden azı varsa None."""
    start = epoch + pd.Timedelta(grid.first_h, unit="h")
    end = epoch + pd.Timedelta(grid.last_h, unit="h")
    days = storm_days(start, end)
    files = [path for day in days if (path := daily_file(folder, satellite, day)) is not None]
    if len(files) < 0.7 * len(days):
        return None
    track, latitude, _, _ = load_storm_track(files, start, end, reference_model=reference)
    if track.empty:
        return None
    good = track[track["validity_flag"] == 0]
    with np.errstate(invalid="ignore", divide="ignore"):
        value = np.log(good["density_kg_m3"] / good[REFERENCE_COLUMN])
    return storm_grid(
        good.assign(_value=value), epoch, value="_value", latitude=latitude, grid=grid
    )


def summary(curves: dict[str, BandCurve], n_storms: int, title: str) -> str:
    rows = [
        {
            "bant": name,
            "ilk yükselme (sa)": curve.arrival_h(),
            "beklenen": EXPECTED[name],
            "tepe (sa)": curve.peak_h(),
            "tepedeki ln oranı": float(np.nanmax(curve.mean[curve.hour >= 0.0])),
        }
        for name, curve in curves.items()
    ]
    high, _, low = (curve.arrival_h() for curve in curves.values())
    verdict = "SIRA TUTUYOR" if high <= 1.5 and low <= 3.0 else "SIRA BEKLENDİĞİ GİBİ DEĞİL"
    return "\n".join(
        [
            f"# {title}",
            "",
            f"{n_storms} fırtına, kutu 3° × 1,5 sa; %95 aralık fırtınaları yeniden örnekleyerek.",
            "İlk yükselme: alt sınırı iki kutu üst üste sıfırın üstünde olan ilk kutunun sonu.",
            "",
            markdown_table(pd.DataFrame(rows), floats="{:.2f}"),
            "",
            f"{verdict} (yüksek enlem en geç 1,5 saatte, alçak enlem en geç 3 saatte).",
            "",
        ]
    )


def main(argv: list[str]) -> int:
    utf8_output()
    names = [a for a in argv if a in SATELLITE_YEARS]
    satellite = names[0] if names else "CHAMP"
    weakest = argv[argv.index("--siddet") + 1] if "--siddet" in argv else "moderate"
    if not PATHS.prepared("storms.csv").exists():
        print("önce: scripts/ana_analiz.py hazirla")
        return 1
    if absent := missing_inputs(PATHS, load_config(ROOT / "configs/main.toml")):
        print("eksik:\n  " + "\n  ".join(absent))
        return 1
    storms = pd.read_csv(PATHS.prepared("storms.csv"))
    storms["onset_utc"] = pd.to_datetime(storms["onset_utc"], utc=True, format="ISO8601")
    first, last = SATELLITE_YEARS[satellite]
    wanted = INTENSITY_ORDER[INTENSITY_ORDER.index(weakest) :]
    storms = storms[storms["intensity"].isin(wanted) & storms["onset_utc"].notna()]
    storms = storms[storms["onset_utc"].dt.year.between(first, last)]
    reference = QuietNrlmsisReference(GfzIndexProvider.from_file(PATHS.gfz, geomagnetic="measured"))
    folder = PATHS.density(satellite)
    grid = EpochGrid()
    grids = []
    for epoch in storms["onset_utc"]:
        cells = one_storm(epoch, folder, satellite, reference, grid)
        if cells is not None:
            grids.append(cells)
    print(f"{satellite}: {len(grids)} / {len(storms)} fırtına", flush=True)
    if len(grids) < 5:
        print("beşten az fırtına; özet yazılmadı")
        return 1
    curves = band_curves(grids, BANDS, grid=grid)
    out = ROOT / "results" / f"epok_{satellite}_{datetime.now():%Y%m%d_%H%M}"
    out.mkdir(parents=True, exist_ok=True)
    title = f"Üst üste bindirilmiş epok: {satellite}, {weakest} ve üstü"
    text = summary(curves, len(grids), title)
    (out / "ozet.md").write_text(text, encoding="utf-8")
    pd.concat(
        [
            pd.DataFrame(
                {
                    "bant": name,
                    "saat": c.hour,
                    "ortalama": c.mean,
                    "alt": c.low,
                    "ust": c.high,
                    "firtina": c.n_storms,
                }
            )
            for name, c in curves.items()
        ]
    ).to_csv(out / "bantlar.csv", index=False)
    pd.DataFrame(
        composite(grids),
        index=pd.Index(grid.latitude_edges[:-1], name="enlem_alt_kenar"),
        columns=[f"{h:g}" for h in grid.hour_edges[:-1]],
    ).to_csv(out / "kutular.csv")
    print(f"\n{text}\nyazıldı: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
