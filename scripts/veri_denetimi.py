"""Ham veriyi denetle: ne var, ne eksik, hangi sürüm, içi doğru mu.

    PYTHONPATH=src .venv/Scripts/python.exe scripts/veri_denetimi.py [seçenekler]

(yalın)    Dosyaları configs/veri_kaydi.toml ile karşılaştırır; eksikse getirme komutunu yazar.
--icerik   Her dosyayı açar: gün, adım, boşluk, bayrak, yükseklik, yılların kapsanması. Kördür:
           hiçbir enlemi ötekiyle, yoğunluğu hiçbir şeyle ilişkilendirmez; ön kaydın kapalı
           tuttuğu fırtınalarda da koşulabilir. 1300 yoğunluk dosyası beş dakika kadar sürer.
--dis      --icerik ile: ana analizin değil, dış sınamanın dosyaları (configs/dis_sinama.toml).
--kayit    Dosyaların SHA-256'sını indirme kayıtlarıyla (plans/kanit/indirme_kaydi_*.txt)
           karşılaştırır: indiğinden beri değişen ya da kaybolan var mı?
--ozet     Bütün dosyaların SHA-256 özetini results/ana/veri_ozeti.csv dosyasına yazar;
           makalenin veri bölümü ve tekrarı isteyen biri için hangi dosyalarla çalışıldığının
           tek kaydı budur.
--kok      data/ ve results/ başka bir klasördeyse.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

import pandas as pd
from indirme import recorded

from polar_precursor.config import ExperimentConfig, load_config
from polar_precursor.experiment.external import load_outside
from polar_precursor.experiment.inputs import Paths
from polar_precursor.experiment.rawcheck import (
    by_year,
    density_days,
    index_series,
    solar_wind_years,
)
from polar_precursor.experiment.report import markdown_table, utf8_output
from space_environment.common.provenance import sha256_file

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover
    import tomli as tomllib

REPO = Path(__file__).resolve().parents[1]


def registry(path: Path = REPO / "configs/veri_kaydi.toml") -> list[dict]:
    with path.open("rb") as handle:
        return tomllib.load(handle)["veri"]


def compare(entries: list[dict], raw: Path) -> tuple[pd.DataFrame, dict[str, list[Path]]]:
    """Kayıt başına durum satırı ve bulunan dosyalar."""
    rows, files = [], {}
    for entry in entries:
        found = sorted(p for p in raw.glob(entry["yol"]) if p.is_file() and p.stat().st_size > 0)
        files[entry["ad"]] = found
        enough = len(found) >= entry["en_az"]
        rows.append(
            {
                "veri": entry["ad"],
                "durum": "tam"
                if enough
                else ("EKSİK" if entry["zorunlu"] else "yok (isteğe bağlı)"),
                "dosya": len(found),
                "gereken": entry["en_az"],
                "MB": round(sum(p.stat().st_size for p in found) / 1e6, 1),
                "getir": "" if enough else entry["komut"],
            }
        )
    return pd.DataFrame(rows), files


def compare_with_record(raw: Path, record: dict[str, tuple[int, str]]) -> dict[str, list[str]]:
    """Kayıttaki her dosya diskte aynı mı? ``ayni``, ``degismis``, ``yok``."""
    there: dict[str, Path] = {p.name: p for p in raw.rglob("*") if p.is_file()}
    out: dict[str, list[str]] = {"ayni": [], "degismis": [], "yok": []}
    for name, (size, digest) in sorted(record.items()):
        path = there.get(name)
        if path is None:
            out["yok"].append(name)
        elif path.stat().st_size == size and sha256_file(path) == digest:
            out["ayni"].append(name)
        else:
            out["degismis"].append(name)
    return out


def settings(first: int | None, last: int | None, *, outside: bool) -> ExperimentConfig:
    """Hangi uyduların, hangi yılların dosyaları."""
    config = load_config(REPO / "configs/main.toml")
    if outside:
        config = load_outside(REPO / "configs/dis_sinama.toml", config).config
    if first is not None and last is not None:
        period = replace(config.storms, period_start=f"{first}-01-01", period_end=f"{last}-12-31")
        config = replace(config, storms=period)
    return config


def content_report(
    paths: Paths, *, first: int | None = None, last: int | None = None, outside: bool = False
) -> int:
    """İçerik denetimi; tablo ve rapor results/ana/ altına. Sorunlu dosya varsa 1."""
    config, name = settings(first, last, outside=outside), "icerik_dis" if outside else "icerik"
    days = density_days(paths, config)
    wind, series = solar_wind_years(paths, config), index_series(paths, config)
    paths.work.mkdir(parents=True, exist_ok=True)
    days.to_csv(paths.prepared(f"{name}_yogunluk.csv"), index=False)
    wind.to_csv(paths.prepared(f"{name}_omni.csv"), index=False)
    bad = days[days["problem"].ne("")] if len(days) else days
    lines = [
        "# Ham dosyaların içeriği (kör denetim: hiçbir puan, hiçbir ilişki)",
        "",
        "## Yoğunluk",
        "",
        markdown_table(by_year(days), floats="{:.3f}") if len(days) else "Dosya yok.",
        "",
        f"Sorunlu dosya: {len(bad)}.",
        *(f"- `{row.file}`: {row.problem}" for row in bad.itertuples()),
        "",
        "## Güneş rüzgarı (OMNI; eksik dakikaların payı)",
        "",
        markdown_table(wind, floats="{:.3f}"),
        "",
        "## İndeksler, fırtına listesi, isteğe bağlı dosyalar",
        "",
        markdown_table(series, floats="{:.0f}"),
        "",
    ]
    text = "\n".join(lines)
    paths.prepared(f"{name}.md").write_text(text, encoding="utf-8")
    print(text)
    return 1 if len(bad) or wind["problem"].ne("").any() or series["problem"].ne("").any() else 0


def main(argv: list[str]) -> int:
    utf8_output()
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--icerik", action="store_true", help="dosyaları aç ve denetle (kör)")
    parser.add_argument("--dis", action="store_true", help="--icerik: dış sınamanın dosyaları")
    parser.add_argument("--yillar", type=int, nargs=2, metavar=("İLK", "SON"))
    parser.add_argument("--kayit", action="store_true", help="indirme kayıtlarıyla karşılaştır")
    parser.add_argument("--ozet", action="store_true", help="SHA-256 özetlerini yaz")
    parser.add_argument("--kok", type=Path, default=REPO)
    args = parser.parse_args(argv)
    paths = Paths(args.kok.resolve())
    table, files = compare(registry(), paths.raw)
    print(table.to_string(index=False))
    code = 1 if (table["durum"] == "EKSİK").any() else 0
    if args.kayit:
        found = compare_with_record(paths.raw, recorded())
        print(
            f"\nindirme kaydıyla: {len(found['ayni'])} dosya aynı, "
            f"{len(found['degismis'])} değişmiş, {len(found['yok'])} diskte yok"
        )
        for name in found["degismis"]:
            print(f"  değişmiş: {name}")
        code = 1 if found["degismis"] else code
    if args.icerik:
        print()
        first, last = args.yillar or (None, None)
        code = content_report(paths, first=first, last=last, outside=args.dis) or code
    if args.ozet:
        rows = [
            {
                "veri": name,
                "dosya": path.relative_to(paths.raw).as_posix(),
                "bayt": path.stat().st_size,
                "sha256": sha256_file(path),
            }
            for name, found_files in files.items()
            for path in found_files
        ]
        target = paths.prepared("veri_ozeti.csv")
        target.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(rows).to_csv(target, index=False)
        print(f"\n{len(rows)} dosyanın özeti: {target}")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
