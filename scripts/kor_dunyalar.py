"""Aynı gerçek fırtınalarda, yanıtı bilinen çok sayıda dünya: ölçüler şansla ne kadar büyüyor?

    PYTHONPATH=src .venv/Scripts/python.exe scripts/kor_dunyalar.py [kaç dünya]
        [--dunya l1_olculen kutup_onde ...] [--ilk 0] [--klasor results/kor_dunyalar]
        [--kok KLASÖR] [--uydu CHAMP] [--son 2005] [--ozel ad:shared_sd=0.3,hidden_sd=0.1 ...]
    PYTHONPATH=src .venv/Scripts/python.exe scripts/kor_dunyalar.py --ozet KLASÖR [KLASÖR ...]
        [--kosu results/kesif_...] [--sekil dunyalar.png]

`ana_analiz.py korprova` tek bir zar atışı. Burada fırtınalar, yörüngeler, veri boşlukları, güneş
rüzgarı ve indeksler her dünyada aynı ve gerçek; yalnız uydurma yoğunluğun rastgele kısmı yeniden
çekiliyor. Ölçülmüş yoğunluk hiçbir dünyaya girmez, bu yüzden etiketten önce koşulabilir.

Dört dünyada L1'deki uydu, Dünya'ya varan alanı eksik ölçüyor ve her kuşağın yanıtı ile oynaklığı
pilotun gördüğü 24 kümedeki gerçek geçişlere göre ayarlı (`twin.MEASURED_LIKE`):

l1_olculen    Hiçbir şey taşınmıyor. Yoğunluk, L1, PC ve AE'nin birlikte gösterdiği alana yanıt
              veriyor (`experiment/felt.py`): L1 gerçekte yanıldığı kadar yanılıyor; PC, AE, Kp ve
              Dst alanı gerçekte bildikleri kadar biliyor.
l1_hizli      Aynı rakibin en güçlü hali: kutup enerjiyi daha çabuk gösterip daha çabuk unutuyor,
              geçişleri daha temiz, orta enleminkiler daha gürültülü.
gizli_enerji  Hiçbir şey taşınmıyor. L1'in kaçırdığını (tipik 1,6 kat) hiçbir ölçü görmüyor.
kutup_onde    `l1_olculen`in aynısı, tek farkla: kutuptaki bozulmanın onda dördü, orta enlemden
              geçip 130-170 dakika sonra alçak enleme varıyor.

Dördünde L1 doğru ölçüyor ve kuşaklar pilotun hatalarına göre kabaca ayarlı:

bos           Hiçbir şey taşınmıyor, kutup kendi başına da değişiyor.
ortak         Hiçbir şey taşınmıyor; bütün enlemler, sürücülerin göstermediği bir durumu paylaşıyor.
ortak_guclu   Aynısı iki kat güçlü; kutup kendi başına az değişiyor.
dortte_bir    Kutup değişkenliğinin dörtte biri 130-170 dakika sonra alçak enlemde.
--ozel        Kendi dünyan: `polar_precursor.twin.TwinConfig` alanları, `bos`un üstüne; `felt=1`
              ile `l1_olculen`in üstüne. Üç kuşağa ayrı değer: `rough_sd=0.07/0.08/0.03`
              (kutup/orta/alçak).

5. soru yalnız `l1_olculen`, `l1_hizli` ve `kutup_onde` dünyalarında anlamlı: ötekilerde gerçek AE
ve PC, uydurma yoğunluğun izlediği alandan habersiz.

`--ozet` her sorunun dağılımını yazar; `--kosu` verilirse gerçek sayıyı kaç dünyanın geçtiğini de.
`--sekil` ilk üç soruda bütün dünyaları gerçek sayının yanına çizer.
Kesilirse aynı komut kaldığı dünyadan sürer. Birkaç süreç yan yana koşabilir: ayrı --klasor, ayrı
--ilk.
"""

from __future__ import annotations

import argparse
import shutil
import sys
import time
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

import ana_analiz
import numpy as np
import pandas as pd
from indirme import utf8_output

from polar_precursor.config import ExperimentConfig, load_config
from polar_precursor.design.matrix import INTENSITY_ORDER
from polar_precursor.experiment.benchmark import energy_share
from polar_precursor.experiment.blind import grid, invent, merging_field
from polar_precursor.experiment.extended import load_material, run_extended
from polar_precursor.experiment.felt import collocate, felt_field, three_measures
from polar_precursor.experiment.figures import BLUE, GREY, INK, WIDE, plotting
from polar_precursor.experiment.inputs import (
    Paths,
    build_catalog,
    missing_inputs,
    omni_year,
    prepare,
    years_of,
)
from polar_precursor.experiment.main_run import analyse, cluster_severity
from polar_precursor.experiment.memory import DriverMemory
from polar_precursor.experiment.questions import answers
from polar_precursor.twin import MEASURED_LIKE, PILOT_LIKE, TwinConfig
from space_environment.physics.space_weather import GfzIndexProvider

FIRST_SEED = 1000
WORLDS: dict[str, TwinConfig] = {
    "bos": replace(PILOT_LIKE, polar_gain=0.0),
    "dortte_bir": replace(PILOT_LIKE, polar_gain=0.25),
    "l1_olculen": MEASURED_LIKE,
    # Geçişler yine gerçekteki kadar oynak, ama kutbunki alçak enlemin işine en çok yarayacak halde.
    "l1_hizli": replace(
        MEASURED_LIKE,
        band_scale=(1.4, 1.9, 2.2),
        memory_min=(120.0, 200.0, 240.0),
        lag_min=(30.0, 60.0, 60.0),
        mid_share=0.2,
        own_sd=0.02,
        middle_own_sd=0.08,
        rough_sd=(0.07, 0.065, 0.02),
    ),
    # Yanıtın gücü burada L1'in gösterdiği alana göre: 24 kümede en iyi uyan değerler.
    "gizli_enerji": replace(MEASURED_LIKE, driver_error_sd=0.5, band_scale=(1.2, 1.4, 1.5)),
    "kutup_onde": replace(MEASURED_LIKE, polar_gain=0.4),
    "ortak": replace(PILOT_LIKE, polar_gain=0.0, shared_sd=0.10),
    "ortak_guclu": replace(PILOT_LIKE, polar_gain=0.0, shared_sd=0.20, hidden_sd=0.05),
}
#: Yoğunluğun L1'in ölçtüğüne değil, üç ölçünün birlikte gösterdiği alana yanıt verdiği dünyalar.
FELT = {"l1_olculen", "l1_hizli", "kutup_onde"}
#: Şekildeki sıra, ad ve renk; gri: kutuptan hiçbir şey taşınmıyor.
SHOWN = {
    "bos": ("Nothing travels;\nthe monitor at L1 is right", GREY),
    "ortak": ("Nothing travels; all latitudes\nshare a state no driver shows", GREY),
    "ortak_guclu": ("The same, twice as strong", GREY),
    "l1_olculen": ("Nothing travels; the monitor at L1\nmisses as much as it really does", GREY),
    "l1_hizli": ("The same at its strongest: a pole\nthat answers and forgets sooner", GREY),
    "gizli_enerji": (
        "Nothing travels; the energy is off by\n1.6 times, unseen by any instrument",
        GREY,
    ),
    "dortte_bir": ("A quarter of the polar disturbance\nreaches low latitudes", BLUE),
    "kutup_onde": ("L1 as it really is; 0.4 of the polar\ndisturbance reaches low latitudes", BLUE),
}
ASKED = (
    ("1 Value", "M over B3, %"),
    ("2 Specificity", "Mc over B3c, %"),
    ("3 Lead", "growth with lead time, points"),
)
#: 3. sorunun parçaları da saklanır: her yön, her öngörü süresi.
PARTS = ("timing", "direction_lead", "direction_storms")


def own_world(text: str) -> tuple[str, TwinConfig]:
    """``ad:alan=sayı,alan=sayı/sayı/sayı`` -> ad ve dünya."""
    name, _, fields = text.partition(":")
    values: dict[str, Any] = {}
    for key, _, value in (field.partition("=") for field in fields.split(",")):
        numbers = tuple(float(number) for number in value.split("/"))
        values[key] = numbers if len(numbers) > 1 else numbers[0]
    base = "bos"
    if values.pop("felt", 0.0):
        FELT.add(name)
        base = "l1_olculen"
    return name, replace(WORLDS[base], **values)


def what_the_ground_felt(paths: Paths, config: ExperimentConfig) -> tuple[np.ndarray, float]:
    """L1, PC ve AE'nin birlikte gösterdiği alan (mV/m) ve ondan geriye kalan belirsizlik."""
    provider = GfzIndexProvider.from_file(paths.gfz, geomagnetic="measured")
    storms = build_catalog(paths, config, provider)
    wanted = INTENSITY_ORDER[INTENSITY_ORDER.index(config.pool.min_class) :]
    wind = pd.concat([omni_year(paths, year) for year in years_of(config)])
    table = three_measures(wind).reindex(grid(config))
    in_storm = np.zeros(len(table), dtype=bool)
    for _, storm in storms[storms["cluster_class"].isin(wanted)].iterrows():
        in_storm |= (table.index >= storm["disturbance_utc"]) & (
            table.index <= storm["window_end_utc"]
        )
    return felt_field(table, collocate(table[in_storm]))


def run_worlds(
    paths: Paths,
    config: ExperimentConfig,
    folder: Path,
    kinds: Sequence[str],
    numbers: Sequence[int],
    *,
    magnetic: str = "quasi-dipole",
) -> pd.DataFrame:
    """Araştırma sorularının yanıtları, her dünya için; ``folder/dunyalar.csv``ye eklenir."""
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / "dunyalar.csv"
    done = pd.read_csv(out) if out.exists() else pd.DataFrame(columns=["world", "seed"])
    memory, merging = DriverMemory(), merging_field(paths, config, grid(config))
    felt, unsure = what_the_ground_felt(paths, config) if FELT & set(kinds) else (merging, 0.0)
    tables, run = paths.with_tables_in(folder / "calisma/ana"), folder / "calisma/kosu"
    for number in numbers:
        for kind in kinds:
            seed = FIRST_SEED + number
            if ((done["world"] == kind) & (done["seed"] == seed)).any():
                continue
            begin = time.monotonic()
            truth, field = replace(WORLDS[kind], seed=seed), merging
            if kind in FELT:
                truth, field = replace(truth, driver_error_sd=unsure), felt
            data = prepare(
                tables,
                config,
                magnetic=magnetic,
                with_models=False,
                suffix="_kor",
                stand_in=invent(paths, config, truth, merging=field),
                memory=memory,
                log=lambda text: None,
            )
            result = analyse(
                data.design, data.coverage, config, severity=cluster_severity(data.storms)
            )
            shutil.rmtree(run, ignore_errors=True)
            title = "BLIND, INVENTED density: no findings"
            ana_analiz.write_result(
                run, result, config, title=title, extra={"extra": {"synthetic": True}}, data=data
            )
            material = load_material(
                run,
                data.passes,
                data.storms,
                config,
                trees=False,
                null_resamples=99,
                log=lambda text: None,
            )
            run_extended(run, material, parts=["satellites", "mechanism"], title=title)
            energy_share(material.design, config).to_csv(run / "genis/remaining.csv", index=False)
            found = answers(run, config)
            for name in PARTS:
                if (run / f"genis/{name}.csv").exists():
                    part = pd.read_csv(run / f"genis/{name}.csv").assign(world=kind, seed=seed)
                    part.to_csv(
                        folder / f"{name}.csv",
                        mode="a",
                        header=not (folder / f"{name}.csv").exists(),
                        index=False,
                    )
            rows = found.assign(world=kind, seed=seed, number=range(1, len(found) + 1))
            done = pd.concat([done, rows], ignore_index=True) if len(done) else rows
            done.to_csv(out, index=False)
            print(f"{kind} {number}: {_line(found)} ({time.monotonic() - begin:.0f} s)", flush=True)
    shutil.rmtree(folder / "calisma", ignore_errors=True)
    return done


def _line(found: pd.DataFrame) -> str:
    return " | ".join(
        "{:+.1f} [{:+.1f}, {:+.1f}] ".format(*(100 * row[["value", "ci_low", "ci_high"]]))
        + str(row["answer"])
        for _, row in found.iterrows()
        if row["answer"] != "not run"
    )


def _stored(folders: Sequence[Path]) -> pd.DataFrame:
    files = [folder / "dunyalar.csv" for folder in folders]
    table = pd.concat([pd.read_csv(file) for file in files if file.exists()])
    return table[table["answer"] != "not run"].drop_duplicates(["world", "seed", "number"])


def draw(folders: Sequence[Path], run: Path, file: Path) -> None:
    """İlk üç sorunun sayısı, her nokta bir dünya; siyah çizgi ve bant gerçek sayı ve aralığı."""
    table, measured = _stored(folders), pd.read_csv(run / "genis/sorular.csv")
    counts = table[table["number"] == 1]["world"].value_counts()
    kinds = [kind for kind in SHOWN if kind in counts] + [k for k in counts.index if k not in SHOWN]
    plt = plotting()
    size = (WIDE, 0.75 + 0.52 * len(kinds))
    figure, axes = plt.subplots(1, 3, figsize=size, sharey=True, layout="constrained")
    for number, (ax, (title, unit)) in enumerate(zip(axes, ASKED, strict=True), start=1):
        real = 100 * measured.loc[number - 1, ["value", "ci_low", "ci_high"]].astype(float)
        ax.axvspan(real["ci_low"], real["ci_high"], color=INK, alpha=0.08, linewidth=0)
        ax.axvline(real["value"], color=INK, linewidth=1.2)
        ax.axvline(0.0, color=GREY, linewidth=0.6)
        for row, kind in enumerate(kinds):
            these = table[(table["world"] == kind) & (table["number"] == number)]
            value = 100 * these["value"].to_numpy()
            height = row + 0.28 * np.sin(2.4 * np.argsort(np.argsort(value)))
            look = {"s": 13, "color": SHOWN.get(kind, ("", GREY))[1], "zorder": 3}
            ax.scatter(value, height, edgecolor="white", linewidth=0.5, **look)
        ax.set(title=title, xlabel=unit, ylim=(len(kinds) - 0.4, -0.6))
        ax.grid(axis="y", visible=False)
        ax.tick_params(axis="y", length=0)
    names = [f"{SHOWN.get(kind, (kind, ''))[0]} ({counts[kind]})" for kind in kinds]
    axes[0].set_yticks(range(len(kinds)), names)
    what = "Dots: worlds with an invented density. Line and band: the measured density, 95 %."
    figure.supxlabel(what, fontsize=7.5, color=INK)
    figure.savefig(file)
    plt.close(figure)


def summary(folders: Sequence[Path], run: Path | None = None) -> pd.DataFrame:
    """Her tür dünyada her sorunun dağılımı; ``run`` verilirse gerçek sayı ve onu geçen dünyalar.

    5. soru bir pay. 2. sorunun kazancı sıfırdan ayrılmıyorsa payı da yok: öyle dünyalar yanıtlara
    sayılır, dağılıma girmez; ``sayı`` dağılıma girenlerin sayısı.
    """
    table = _stored(folders)
    measured = None if run is None else pd.read_csv(run / "genis/sorular.csv")["value"]
    rows = []
    for (world, number), these in table.groupby(["world", "number"], sort=False):
        value = 100 * these.loc[these["ci_low"].notna(), "value"]
        row = {
            "dünya": world,
            "soru": number,
            "sayı": len(value),
            "ortalama": value.mean(),
            "saçılım": value.std(),
            "en küçük": value.min(),
            "en büyük": value.max(),
        }
        if measured is not None and len(value):
            real = 100 * float(measured.iloc[int(str(number)) - 1])
            above = int((value >= real).sum())
            row |= {"gerçek": real, "geçen dünya": above, "p": (1 + above) / (1 + len(value))}
        answered = these["answer"].value_counts().items()
        rows.append(row | {"yanıtlar": ", ".join(f"{n} x {what}" for what, n in answered)})
    return pd.DataFrame(rows)


def as_text(table: pd.DataFrame) -> str:
    form = dict.fromkeys(("ortalama", "en küçük", "en büyük", "gerçek"), "+.1f")
    form |= {"p": ".3f", "geçen dünya": ".0f"}

    def cell(name: str, value: object) -> str:
        if not isinstance(value, float):
            return str(value)
        return "—" if np.isnan(value) else format(value, form.get(name, ".1f"))

    lines = ["| " + " | ".join(table.columns) + " |", "|" + " --- |" * len(table.columns)]
    for _, row in table.iterrows():
        lines.append("| " + " | ".join(cell(str(n), row[n]) for n in table.columns) + " |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    utf8_output()
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("sayi", type=int, nargs="?", default=20, help="her türden kaç dünya")
    parser.add_argument("--ilk", type=int, default=0, help="ilk dünyanın numarası")
    standard = ["l1_olculen", "l1_hizli", "gizli_enerji", "kutup_onde"]
    parser.add_argument("--dunya", nargs="+", default=standard, choices=list(WORLDS))
    parser.add_argument("--ozel", nargs="+", default=[], help="kendi dünyaların; --dunya yerine")
    parser.add_argument("--kok", type=Path, default=ana_analiz.REPO, help="data/ klasörünün kökü")
    parser.add_argument("--klasor", type=Path, help="çıktı; yoksa <kök>/results/kor_dunyalar")
    parser.add_argument("--uydu", nargs="+", help="yalnız bu uydular")
    parser.add_argument("--son", type=int, help="dönem bu yılın sonunda bitsin")
    parser.add_argument("--ozet", type=Path, nargs="+", help="koşma, bu klasörleri özetle")
    parser.add_argument("--kosu", type=Path, help="--ozet ile: gerçek sayıların koşu klasörü")
    parser.add_argument("--sekil", type=Path, help="--ozet ve --kosu ile: şeklin yazılacağı dosya")
    args = parser.parse_args(argv)
    if args.ozet:
        if args.sekil and not args.kosu:
            parser.error("--sekil, gerçek sayılar için --kosu ister")
        print(as_text(summary(args.ozet, args.kosu)))
        if args.sekil:
            draw(args.ozet, args.kosu, args.sekil)
        return 0
    config, paths = load_config(ana_analiz.CONFIG), Paths(args.kok)
    storms = config.storms
    if args.uydu:
        storms = replace(storms, satellites=tuple(args.uydu))
    if args.son:
        storms = replace(storms, period_end=f"{args.son}-12-31")
    config = replace(config, storms=storms)
    if absent := missing_inputs(paths, config, magnetic="quasi-dipole"):
        print("eksik:\n  " + "\n  ".join(absent))
        return 1
    folder = args.klasor or paths.results / "kor_dunyalar"
    WORLDS.update(own := dict(own_world(text) for text in args.ozel))
    kinds = list(own) or args.dunya
    run_worlds(paths, config, folder, kinds, range(args.ilk, args.ilk + args.sayi))
    print("\n" + as_text(summary([folder])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
