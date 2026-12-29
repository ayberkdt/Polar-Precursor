"""Aynı gerçek fırtınalarda, yanıtı bilinen çok sayıda dünya: ölçüler şansla ne kadar büyüyor?

    PYTHONPATH=src .venv/Scripts/python.exe scripts/kor_dunyalar.py [kaç dünya]
        [--dunya bos l1_hatasi dortte_bir] [--ilk 0] [--klasor results/kor_dunyalar] [--kok KLASÖR]
        [--uydu CHAMP] [--son 2005] [--ozel ad:shared_sd=0.3,hidden_sd=0.1 ...]
    PYTHONPATH=src .venv/Scripts/python.exe scripts/kor_dunyalar.py --ozet KLASÖR [KLASÖR ...]
        [--kosu results/kesif_...]

`ana_analiz.py korprova` tek bir zar atışı. Burada fırtınalar, yörüngeler, veri boşlukları, güneş
rüzgarı ve indeksler her dünyada aynı ve gerçek; yalnız uydurma yoğunluğun rastgele kısmı yeniden
çekiliyor. Ölçülmüş yoğunluk hiçbir dünyaya girmez, bu yüzden etiketten önce koşulabilir.

bos          Kutuptan hiçbir şey taşınmıyor, kutup kendi başına da değişiyor.
dortte_bir   Kutup değişkenliğinin dörtte biri 130-170 dakika sonra alçak enlemde.
l1_hatasi    Hiçbir şey taşınmıyor. L1'deki ölçüm Dünya'ya varan alanı kaçırıyor; her enlem gerçek
             alana kendi hızıyla yanıt veriyor, kutup daha çabuk. En zorlu rakip açıklama.
ortak        Hiçbir şey taşınmıyor; bütün enlemler, sürücülerin göstermediği bir durumu paylaşıyor.
ortak_guclu  Aynısı iki kat güçlü; kutup kendi başına az değişiyor.
--ozel       Kendi dünyan: `polar_precursor.twin.TwinConfig` alanları, hiçbir şey taşınmayan pilot
             benzeri dünyanın üstüne.

5. soru burada yanıtlanmaz: gerçek AE ve PC, uydurma alanı izlemez.

`--ozet` her sorunun dağılımını yazar; `--kosu` verilirse gerçek sayının kaç dünyayı geçtiğini de.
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

import ana_analiz
import pandas as pd
from indirme import utf8_output

from polar_precursor.config import ExperimentConfig, load_config
from polar_precursor.experiment.blind import grid, invent, merging_field
from polar_precursor.experiment.extended import load_material, run_extended
from polar_precursor.experiment.inputs import Paths, missing_inputs, prepare
from polar_precursor.experiment.main_run import analyse, cluster_severity
from polar_precursor.experiment.memory import DriverMemory
from polar_precursor.experiment.questions import answers
from polar_precursor.twin import PILOT_LIKE, TwinConfig

FIRST_SEED = 1000
WORLDS: dict[str, TwinConfig] = {
    "bos": replace(PILOT_LIKE, polar_gain=0.0),
    "dortte_bir": replace(PILOT_LIKE, polar_gain=0.25),
    # Öngörü hataları gerçek fırtınalarınki kadar: CHAMP, 24 küme, 60-105 dk, B3c %4,3'e karşı 5,3.
    "l1_hatasi": replace(
        PILOT_LIKE, polar_gain=0.0, driver_error_sd=0.5, own_sd=0.04, hidden_sd=0.10
    ),
    "ortak": replace(PILOT_LIKE, polar_gain=0.0, shared_sd=0.10),
    "ortak_guclu": replace(PILOT_LIKE, polar_gain=0.0, shared_sd=0.20, hidden_sd=0.05),
}
#: 3. sorunun parçaları da saklanır: her yön, her öngörü süresi.
PARTS = ("timing", "direction_lead", "direction_storms")


def own_world(text: str) -> tuple[str, TwinConfig]:
    """``ad:alan=sayı,alan=sayı`` -> ad ve dünya."""
    name, _, fields = text.partition(":")
    values = {key: float(value) for key, _, value in (f.partition("=") for f in fields.split(","))}
    return name, replace(WORLDS["bos"], **values)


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
    tables, run = paths.with_tables_in(folder / "calisma/ana"), folder / "calisma/kosu"
    for number in numbers:
        for kind in kinds:
            seed = FIRST_SEED + number
            if ((done["world"] == kind) & (done["seed"] == seed)).any():
                continue
            begin = time.monotonic()
            data = prepare(
                tables,
                config,
                magnetic=magnetic,
                with_models=False,
                suffix="_kor",
                stand_in=invent(paths, config, replace(WORLDS[kind], seed=seed), merging=merging),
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


def summary(folders: Sequence[Path], run: Path | None = None) -> pd.DataFrame:
    """Her tür dünyada her sorunun dağılımı; ``run`` verilirse gerçek sayı ve onu geçen dünyalar."""
    files = [folder / "dunyalar.csv" for folder in folders]
    table = pd.concat([pd.read_csv(file) for file in files if file.exists()])
    table = table[table["answer"] != "not run"].drop_duplicates(["world", "seed", "number"])
    measured = None if run is None else pd.read_csv(run / "genis/sorular.csv")["value"]
    rows = []
    for (world, number), these in table.groupby(["world", "number"], sort=False):
        value = 100 * these["value"]
        row = {
            "dünya": world,
            "soru": number,
            "sayı": len(these),
            "ortalama": value.mean(),
            "saçılım": value.std(),
            "en küçük": value.min(),
            "en büyük": value.max(),
        }
        if measured is not None:
            real = 100 * float(measured.iloc[int(str(number)) - 1])
            above = int((value >= real).sum())
            row |= {"gerçek": real, "geçen dünya": above, "p": (1 + above) / (1 + len(these))}
        answered = these["answer"].value_counts().items()
        rows.append(row | {"yanıtlar": ", ".join(f"{n} x {what}" for what, n in answered)})
    return pd.DataFrame(rows)


def as_text(table: pd.DataFrame) -> str:
    signed = {"ortalama", "en küçük", "en büyük", "gerçek"}

    def cell(name: str, value: object) -> str:
        if not isinstance(value, float):
            return str(value)
        return (
            f"{value:+.1f}" if name in signed else f"{value:.3f}" if name == "p" else f"{value:.1f}"
        )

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
    standard = ["bos", "l1_hatasi", "dortte_bir"]
    parser.add_argument("--dunya", nargs="+", default=standard, choices=list(WORLDS))
    parser.add_argument("--ozel", nargs="+", default=[], help="kendi dünyaların; --dunya yerine")
    parser.add_argument("--kok", type=Path, default=ana_analiz.REPO, help="data/ klasörünün kökü")
    parser.add_argument("--klasor", type=Path, help="çıktı; yoksa <kök>/results/kor_dunyalar")
    parser.add_argument("--uydu", nargs="+", help="yalnız bu uydular")
    parser.add_argument("--son", type=int, help="dönem bu yılın sonunda bitsin")
    parser.add_argument("--ozet", type=Path, nargs="+", help="koşma, bu klasörleri özetle")
    parser.add_argument("--kosu", type=Path, help="--ozet ile: gerçek sayıların koşu klasörü")
    args = parser.parse_args(argv)
    if args.ozet:
        print(as_text(summary(args.ozet, args.kosu)))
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
