"""Mars hattı: bir sonraki geçişin yoğunluğu (research/02_mars_next_pass).

    P=".venv/Scripts/python.exe scripts/mars_gecis.py"        # Git Bash; PYTHONPATH=src
    $P dunyalar --tekrar 40             # ağ gerekmez: yanıtı bilinen dünyalarda yanılma oranları
    $P indir 2014-10-15 2016-12-31      # MAVEN kayıtları NASA'dan; yalnız geçişler saklanır
    $P geometri                         # hangi yükseklik kaç geçişte ölçülmüş; yoğunluk yazmaz
    $P kor                              # gerçek geçişler, uydurma yoğunluklar: analizin tamamı
    $P kesif                            # gerçek yoğunluklar, yalnız açık dönem

Açık dönem research/02_mars_next_pass/line.toml içindedir. Ondan sonraki geçişlerin yoğunluğu,
protokol kaydedilene kadar hiçbir komutta okunmaz; `kos` komutu bu yüzden yok.

İndirme beşer günlük parçalarla yapılır: parça iner, geçişler beş ayrı yükseklikte kesilir, ham
parça silinir (--sakla ile kalır). Parçaların adresi, boyutu ve SHA-256'sı geçiş tablolarının
yanındaki kayda yazılır. Yarıda kalan indirme aynı komutla kaldığı yerden sürer.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from indirme import ROOT, fetch, sha256, utf8_output

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover
    import tomli as tomllib

from mars_thermosphere.design import DesignRules, build_design
from mars_thermosphere.kp import (
    DATASET,
    LIGHT,
    SERVER,
    find_columns,
    narrowed,
    read_kp,
    request_url,
)
from mars_thermosphere.line import questions, run_line
from mars_thermosphere.passes import LOW_KM, pass_table
from mars_thermosphere.worlds import Law, made_passes
from measurement_value.bench import Settings
from measurement_value.rates import answer_rates
from polar_precursor.experiment.report import markdown_table
from space_environment.io.hapi import read_hapi_info

LINE = ROOT / "research/02_mars_next_pass/line.toml"
CHUNK_DAYS = 5
#: Geçişlerin kesildiği yükseklikler. Hangisinin kullanılacağı geometriye bakılarak seçilir; hepsi
#: birden kesilir ki seçim değişince veri yeniden indirilmesin.
ALTITUDES_KM = (160, 180, 200, 220, 240)
#: Parçanın başına eklenen saatler: sınıra rastlayan geçiş, sonraki parçada bütün olarak görülür.
LEAD_IN = pd.Timedelta(8, unit="h")

#: Uydurma dünyalar: ad -> (yasa, toz seride var mı). Yanıtları yasadan bellidir.
WORLDS: dict[str, tuple[Law, bool]] = {
    "hiçbir şey yok": (Law(memory=0.0, waves=0.0, sun=0.0, dust=0.0), True),
    "yalnız hafıza": (Law(waves=0.0, sun=0.0, dust=0.0), True),
    "hafıza ve dalga": (Law(sun=0.0, dust=0.0), True),
    "toz aynı anda": (Law(), True),
    "toz 10 sol önden": (Law(dust=2.0, dust_lag_sols=10.0), True),
}


def settings_of(line: dict) -> tuple[Settings, DesignRules, float]:
    """Protokolün sayıları: değerlendirme, tasarım, yüksekliğin kendisi."""
    analysis = line["analysis"]
    rules = DesignRules(block_sols=analysis["block_sols"], gap_sols=analysis["gap_sols"])
    return Settings(resamples=analysis["resamples"]), rules, analysis["reference_altitude_km"]


def load_line() -> dict:
    with LINE.open("rb") as handle:
        return tomllib.load(handle)


def _write(folder: Path, name: str, table: pd.DataFrame) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    table.to_csv(folder / f"{name}.csv", index=False)


# ------------------------------------------------------------------ indirme


def chunks(first: str, last: str) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """[ilk, son] günlerini, son gün dahil, en çok ``CHUNK_DAYS`` günlük parçalara böler."""
    begin, stop = pd.Timestamp(first, tz="UTC"), pd.Timestamp(last, tz="UTC") + pd.Timedelta(1, "D")
    if begin >= stop:
        raise SystemExit("ilk gün son günden sonra.")
    out = []
    while begin < stop:
        end = min(begin + pd.Timedelta(CHUNK_DAYS, "D"), stop)
        out.append((begin, end))
        begin = end
    return out


def download(first: str, last: str, data: Path, *, keep: bool) -> int:
    """Kayıtları indirir, geçişleri keser. İnmiş parça yeniden istenmez."""
    raw, cut = data / "raw/maven", data / "interim/maven"
    cut.mkdir(parents=True, exist_ok=True)
    info_path = raw / f"{DATASET}_info.json"
    if not info_path.exists():
        fetch(f"{SERVER}/info?id={DATASET}", info_path, check=read_hapi_info)
    info = read_hapi_info(info_path)
    columns = find_columns(info.column_names)
    asked = narrowed(info, columns)
    ledger = cut / "parcalar.csv"
    failed = 0
    for begin, end in chunks(first, last):
        part = f"{begin:%Y%m%d}_{end:%Y%m%d}"
        targets = {z: cut / f"gecisler_{z}km_{part}.parquet" for z in ALTITUDES_KM}
        if all(target.exists() for target in targets.values()):
            continue
        start, stop = (f"{t:%Y-%m-%dT%H:%M:%SZ}" for t in (begin - LEAD_IN, end))
        url = request_url(columns, info, start, stop)
        file = raw / f"kp_{part}.csv"
        try:
            fetch(url, file, check=lambda path: read_kp(path, asked))
            records = read_kp(file, asked)
            light = [name for name in LIGHT if name in records]
            tables = {z: pass_table(records, reference_km=z, extra=light) for z in ALTITUDES_KM}
        except (OSError, ValueError) as problem:
            print(f"{begin:%Y-%m-%d}: HATA {problem}", flush=True)
            failed += 1
            continue
        row: dict[str, object] = {
            "parca": file.name,
            "bayt": file.stat().st_size,
            "sha256": sha256(file),
        }
        for z, passes in tables.items():
            mine = passes[passes["end_utc"] >= begin]
            mine.to_parquet(targets[z])
            row["gecis"] = len(mine)
            row[f"olculen_{z}km"] = int(mine["ln_density"].notna().sum())
        row["indirildi"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        row["kaynak"] = url
        line = pd.DataFrame([row])
        line.to_csv(ledger, mode="a", header=not ledger.exists(), index=False)
        print(f"{begin:%Y-%m-%d}: {row['gecis']} geçiş", flush=True)
        if not keep:
            file.unlink()
    return 1 if failed else 0


def load_passes(data: Path, reference_km: float) -> pd.DataFrame:
    """Bu yükseklikte kesilmiş bütün geçişler, tarih sırasında; iki parçada görünen bir kez."""
    files = sorted((data / "interim/maven").glob(f"gecisler_{reference_km:g}km_*.parquet"))
    if not files:
        raise SystemExit("geçiş yok: önce `indir`.")
    table = pd.concat([pd.read_parquet(f) for f in files]).sort_index()
    gap = table.index.to_series().diff() > pd.Timedelta(1, unit="h")
    gap.iloc[0] = True
    return table[gap.to_numpy()]


def open_part(passes: pd.DataFrame, line: dict) -> pd.DataFrame:
    """Keşfe açık geçişler. Ötekilerin yoğunluğu buradan sonrasına hiç geçmez."""
    until = pd.Timestamp(line["closed"]["open_until"], tz="UTC") + pd.Timedelta(1, "D")
    return passes[passes.index < until]


# ------------------------------------------------------------------ çözümleme


def report(folder: Path, title: str, design: pd.DataFrame, settings: Settings) -> None:
    """Yanıtlar, tablolar ve rapor; hepsi aynı klasörde."""
    outcome, margins = run_line(design, settings)
    for name, table in (
        ("sorular", outcome.answers),
        ("ufuk", outcome.leads),
        ("puanlar", outcome.scores),
        ("pay", margins),
    ):
        _write(folder, name, table)
    shown = ["question", "adds", "over", "value", "ci_low", "ci_high", "rows", "blocks", "answer"]
    text = [
        f"# {title}",
        "",
        "Gains are relative reductions of the RMSE of ln density on blocks of weather that the "
        "model has not seen; 0.05 means 5 percent. Intervals resample blocks.",
        "",
        "## Answers",
        "",
        markdown_table(outcome.answers[shown], floats="{:.3f}"),
        "",
        "## How far ahead",
        "",
        markdown_table(
            outcome.leads[["question", "lead_bin", "value", "ci_low", "ci_high", "rows"]],
            floats="{:.3f}",
        ),
        "",
        "## Errors",
        "",
        markdown_table(outcome.scores, floats="{:.3f}"),
        "",
        "## Braking passes saved at the same risk, next pass",
        "",
        "Assumes that the altitude can be trimmed before every pass and at no cost.",
        "",
        markdown_table(margins, floats="{:.3f}"),
        "",
    ]
    (folder / "rapor.md").write_text("\n".join(text), encoding="utf-8")
    print("\n".join(text[:9]))
    print(f"\n{folder}")


def made_worlds(repeats: int, out: Path) -> None:
    """Her dünyada her yanıtın kaç kez çıktığı."""
    parts = []
    for name, (law, with_dust) in WORLDS.items():

        def world(seed: int, law: Law = law, with_dust: bool = with_dust) -> pd.DataFrame:
            passes, dust = made_passes(seed, law)
            return build_design(passes, dust=dust if with_dust else None)

        asked = questions(world(1))
        rates = answer_rates(world, asked, Settings(resamples=500), n_worlds=repeats)
        rates.insert(0, "world", name)
        parts.append(rates)
        print(markdown_table(rates, floats="{:.3f}"), flush=True)
    _write(out, "dunyalar", pd.concat(parts, ignore_index=True))


def geometry(passes: pd.DataFrame) -> pd.DataFrame:
    """Yıllara göre geçişlerin en alçak noktası. Yoğunluğa bakmaz."""
    low = passes["periapsis_km"]
    grouped = low.groupby(passes.index.year)
    table = pd.DataFrame({"gecis": grouped.size(), "en_alcak_ortanca_km": grouped.median()})
    for altitude in ALTITUDES_KM:
        table[f"{altitude}_km_altina_inen"] = (low < altitude).groupby(passes.index.year).mean()
    return table.reset_index(names="yil")


def main(argv: list[str] | None = None) -> int:
    utf8_output()
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--veri", type=Path, default=ROOT / "data")
    parser.add_argument("--sonuc", type=Path, default=ROOT / "results")
    commands = parser.add_subparsers(dest="komut", required=True)
    worlds = commands.add_parser("dunyalar")
    worlds.add_argument("--tekrar", type=int, default=40)
    fetching = commands.add_parser("indir")
    fetching.add_argument("ilk")
    fetching.add_argument("son")
    fetching.add_argument("--sakla", action="store_true")
    for name in ("geometri", "kor", "kesif"):
        commands.add_parser(name)
    args = parser.parse_args(argv)
    stamp = f"{datetime.now():%Y%m%d_%H%M}"
    if args.komut == "dunyalar":
        made_worlds(args.tekrar, args.sonuc / f"mars_dunyalar_{stamp}")
        return 0
    if args.komut == "indir":
        return download(args.ilk, args.son, args.veri, keep=args.sakla)
    line = load_line()
    settings, rules, reference_km = settings_of(line)
    passes = load_passes(args.veri, reference_km)
    if args.komut == "geometri":
        print(f"Yoğunluk {reference_km:g} km'de, {LOW_KM:g} km altındaki geçişlerde okunuyor.")
        print(markdown_table(geometry(passes), floats="{:.2f}"))
        return 0
    if args.komut == "kor":
        seed = int(line["analysis"]["blind_seed"])
        table, _ = made_passes(seed, geometry=passes.drop(columns=["ln_density"]))
        # a pass that was not measured stays unmeasured; nothing else is taken from the densities
        table["ln_density"] = table["ln_density"].where(passes["ln_density"].notna())
        title = "BLIND REHEARSAL. Made densities on real passes; not a result"
    else:
        table = open_part(passes, line)
        title = "EXPLORATORY. Open part of the record only"
    folder = args.sonuc / f"mars_{args.komut}_{stamp}"
    report(folder, title, build_design(table, rules), settings)
    manifest = {
        "line": line["key"],
        "command": args.komut,
        "passes": len(passes),
        "first": str(passes.index[0]),
        "last": str(passes.index[-1]),
        "open_until": line["closed"]["open_until"],
        "analysis": line["analysis"],
    }
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
