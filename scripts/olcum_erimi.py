"""Ölçümün erimi hattı (research/03_measurement_reach): bir ölçüm ne kadar sonrasına, ne kadar
uzağa söz söyler?

    P=".venv/Scripts/python.exe scripts/olcum_erimi.py"       # Git Bash; PYTHONPATH=src
    $P dunyalar --tekrar 40                # ağ ve veri gerekmez: yanıtı bilinen dünyalar
    $P kesif                               # CHAMP, yalnız pilotun gördüğü 30 fırtına
    $P kesif --model jb2008                # aynısı, beklenen yoğunluk JB2008'den
    $P kesif --enlem 60                    # kutup yayları olmadan (rüzgâr ivmeye karışır)
    $P kesif --cerceve yer                 # uzaklık yerel saatle değil coğrafi boylamla

Keşif yalnız research/03_measurement_reach/acik_firtinalar.csv içindeki zamanları ve yalnız CHAMP'i
okur. GRACE-A, GRACE-FO ve 2006'dan sonrası ana analizin kapalı kümesidir; bu betikte onları okuyan
bir komut yoktur.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from indirme import ROOT, utf8_output

from measurement_reach.covariance import Reach
from measurement_reach.figure import draw, likeness
from measurement_reach.fit import fit_reach
from measurement_reach.line import check, held_out, run_line
from measurement_reach.places import Event
from measurement_reach.prepare import centred, event_of, halves, surprise
from measurement_reach.value import delay_worth, plane_chart
from measurement_reach.worlds import made_events
from polar_precursor.experiment.dataset import daily_files
from polar_precursor.experiment.inputs import Paths
from polar_precursor.experiment.report import markdown_table
from space_environment.analysis.empirical_models import EmpiricalModel, Jb2008Model, StormNrlmsis
from space_environment.io.set_jb2008 import read_dtcfile, read_solfsmy
from space_environment.io.toleos import read_dns_acc_cdf
from space_environment.physics.space_weather import GfzIndexProvider

OPEN = ROOT / "research/03_measurement_reach/acik_firtinalar.csv"
EVENT_H = 60.0
#: Uydurma olaylar daha kısa: bir dünya yarım dakikada biter.
WORLD_H = 24.0
STRONG = ("strong", "severe", "extreme")
START = Reach(0.03, 100.0, 0.009, 2.5, 35.0, 0.004, 0.001, 0.002)
#: Uydurma dünyaların yasası: keşifte bulunana benzer, yuvarlak sayılar.
LAW = Reach(0.03, 100.0, 0.01, 2.5, 35.0, 0.004, 0.001, 0.002)


def model_of(name: str, paths: Paths) -> EmpiricalModel:
    """Beklenen yoğunluğun modeli; ikisi de sonradan kesinleşmiş indekslerle sürülür."""
    if name == "msis":
        return StormNrlmsis(GfzIndexProvider.from_file(paths.gfz))
    return Jb2008Model(read_solfsmy(paths.solfsmy), read_dtcfile(paths.dtcfile))


def open_events(
    paths: Paths, model: EmpiricalModel, below_deg: float, frame: str
) -> tuple[dict[str, list[Event]], float, pd.DataFrame]:
    """Açık fırtınaların olayları: güçlüler ve ötekiler, ortak ortalama çıkarılmış.

    ``frame`` "yer" ise yerin yerel saati değil coğrafi boylamı tutulur: aynı yer, 24 saat sonra
    yine aynı yerdir.
    """
    table = pd.read_csv(OPEN, comment="#")
    files = daily_files(paths.raw / "density", "CHAMP")
    made, used = [], []
    for row in table.itertuples():
        start = pd.Timestamp(str(row.first_disturbance_utc))
        stop = start + pd.Timedelta(EVENT_H, unit="h")
        days = pd.date_range(start.normalize(), stop.normalize())
        found = [files[f"{d:%Y%m%d}"] for d in days if f"{d:%Y%m%d}" in files]
        if not found:
            print(f"{start:%Y-%m-%d}: dosya yok, atlandı")
            continue
        track = pd.concat([read_dns_acc_cdf(path) for path in found]).sort_index()
        track = track[(track.index >= start) & (track.index < stop)]
        if frame == "yer":
            track = track.assign(local_solar_time_h=(track["longitude_deg"] % 360.0) / 15.0)
        track = surprise(track, model)
        event = event_of(halves(track), start, below_deg=below_deg)
        made.append((str(row.storm_class) in STRONG, event))
        used.append({"start": str(start), "class": row.storm_class, "arcs": len(event.value)})
    events, mean = centred([event for _, event in made])
    strong = [flag for flag, _ in made]
    kinds = {
        "strong": [e for e, s in zip(events, strong, strict=True) if s],
        "weaker": [e for e, s in zip(events, strong, strict=True) if not s],
    }
    return kinds, mean, pd.DataFrame(used)


def explore(args: argparse.Namespace) -> int:
    paths = Paths(args.kok)
    model = model_of(args.model, paths)
    kinds, mean, used = open_events(paths, model, args.enlem, args.cerceve)
    every = [e for events in kinds.values() for e in events]
    result = run_line(kinds, start=START)
    reach = result.fits["all"].reach
    chart = plane_chart(reach)
    worth = delay_worth(chart)
    folder = args.kok / f"results/erim_kesif_{datetime.now():%Y%m%d_%H%M}_{args.model}"
    folder.mkdir(parents=True)
    tables = {
        "sayilar": result.numbers,
        "guclu_zayif": result.compared,
        "sinama": result.checks,
        "cizelge": chart,
        "gecikme": worth,
        "olaylar": used,
        "benzerlik": likeness(every),
    }
    for name, table in tables.items():
        table.to_csv(folder / f"{name}.csv", index=False)
    place = "" if args.cerceve == "gunes" else ", places fixed to the ground"
    title = f"CHAMP over {model.label}, {len(every)} storms of 2001-2005{place}, exploratory"
    draw(tables["benzerlik"], reach, chart, folder / "erim.png", title=title)
    wide = chart.pivot(index="planes", columns="age_h", values="error").reset_index()
    text = [
        f"# EXPLORATORY. {title}",
        "",
        "Surprise: ln(measured / modelled), arcs of thirty degrees, the two halves of the orbit in "
        "the place of two satellites. Variances in ln density; intervals from the storms.",
        "",
        f"Mean surprise taken out: {mean:+.3f}. Of what is shared, "
        f"{reach.everywhere / reach.shared():.0%} is the same everywhere. Log likelihood of the "
        f"fit to all storms: {result.fits['all'].log_likelihood:.1f}.",
        "",
        "## Reach",
        "",
        markdown_table(result.numbers, floats="{:.4g}"),
        "",
        "## Strong storms over the others",
        "",
        markdown_table(result.compared, floats="{:.2f}"),
        "",
        "## One half of the orbit forecast from the other, in storms that the fit did not see",
        "",
        markdown_table(result.checks, floats="{:.3f}"),
        "",
        "## Density error anywhere (ln), by planes and by the age of the newest data in hours",
        "",
        "Holds as far as the covariance holds. 0 planes: no measurement. inf: everything known.",
        "",
        markdown_table(wide, floats="{:.3f}"),
        "",
        markdown_table(worth, floats="{:.2f}"),
        "",
    ]
    (folder / "rapor.md").write_text("\n".join(text), encoding="utf-8")
    manifest = {
        "command": "kesif",
        "satellite": "CHAMP",
        "model": model.label,
        "below_deg": args.enlem,
        "frame": args.cerceve,
        "event_hours": EVENT_H,
        "storms": len(every),
        "arcs": int(sum(len(e.value) for e in every)),
        "reach": asdict(reach),
    }
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print("\n".join(text))
    print(folder)
    return 0


def worlds(args: argparse.Namespace) -> int:
    """Aralıkların gerçek değeri kapsama payı ve sınamanın doğru ve yanlış dünyada verdiği yanıt."""

    def stronger_later(hours: np.ndarray) -> np.ndarray:
        """Yasaya uymayan dünya: sapmalar olayın ikinci yarısında iki katı."""
        return np.where(hours > WORLD_H / 2.0, 2.0, 1.0)

    true = asdict(LAW)
    for name, strength in (("dogru", None), ("yanlis", stronger_later)):
        if args.yasa not in (name, "ikisi"):
            continue
        fits, answers = [], []
        for seed in range(1, args.tekrar + 1):
            events = made_events(seed, LAW, n_events=30, hours=WORLD_H, strength=strength)
            fitted = fit_reach(events, LAW)
            fits.append(fitted.table().assign(world=seed))
            table = held_out(events, (3.0,), start=fitted.reach, free=fitted.free)
            answers.append({"world": seed, **check(table, resamples=500)})
        found = pd.concat(fits)
        rows = []
        for number, part in found.groupby("name", sort=False):
            inside = (part["ci_low"] <= true[number]) & (part["ci_high"] >= true[number])
            rows.append(
                {
                    "number": number,
                    "true": true[number],
                    "median": part["value"].median(),
                    "covered": inside.mean(),
                    "worlds": len(part),
                }
            )
        given = pd.DataFrame(answers)
        print(f"\nyasa {name}: {args.tekrar} dünya, 30 olay, {WORLD_H:g} saat, iki uydu\n")
        print(markdown_table(pd.DataFrame(rows), floats="{:.3g}"))
        print(f"\nsöz verilen hataya oran, ortanca: {given['met_over_promised'].median():.3f}")
        print(given["answer"].value_counts().to_string(), flush=True)
    return 0


def main(argv: list[str] | None = None) -> int:
    utf8_output()
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--kok", type=Path, default=ROOT, help="data/ ve results/ klasörlerinin yeri"
    )
    commands = parser.add_subparsers(dest="komut", required=True)
    made = commands.add_parser("dunyalar")
    made.add_argument("--tekrar", type=int, default=40)
    made.add_argument("--yasa", choices=("dogru", "yanlis", "ikisi"), default="ikisi")
    real = commands.add_parser("kesif")
    real.add_argument("--model", choices=("msis", "jb2008"), default="msis")
    real.add_argument("--enlem", type=float, default=90.0)
    real.add_argument("--cerceve", choices=("gunes", "yer"), default="gunes")
    args = parser.parse_args(argv)
    return worlds(args) if args.komut == "dunyalar" else explore(args)


if __name__ == "__main__":
    sys.exit(main())
