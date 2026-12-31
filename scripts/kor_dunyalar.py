"""Aynı gerçek fırtınalarda, yanıtı bilinen çok sayıda dünya: ölçüler şansla ne kadar büyüyor?

    PYTHONPATH=src .venv/Scripts/python.exe scripts/kor_dunyalar.py [kaç dünya]
        [--dunya l1_olculen kutup_onde ...] [--ilk 0] [--klasor results/kor_dunyalar]
        [--kok KLASÖR] [--uydu CHAMP] [--son 2005] [--ozel ad:shared_sd=0.3,hidden_sd=0.1 ...]
        [--pilot KLASÖR]
    PYTHONPATH=src .venv/Scripts/python.exe scripts/kor_dunyalar.py [kaç dünya] --rastgele
        --kosu results/kesif_... [--sekil onculuk.png]
    PYTHONPATH=src .venv/Scripts/python.exe scripts/kor_dunyalar.py --ozet KLASÖR [KLASÖR ...]
        [--kosu results/kesif_...] [--sekil dunyalar.png]

`ana_analiz.py korprova` tek bir zar atışı. Burada fırtınalar, yörüngeler, veri boşlukları, güneş
rüzgarı ve indeksler her dünyada aynı ve gerçek; yalnız uydurma yoğunluğun rastgele kısmı yeniden
çekiliyor. Ölçülmüş yoğunluk hiçbir dünyaya girmez, bu yüzden etiketten önce koşulabilir.

Beş dünyada L1'deki uydu, Dünya'ya varan alanı eksik ölçüyor ve her kuşağın yanıtı ile oynaklığı
pilotun gördüğü 24 kümedeki gerçek geçişlere göre ayarlı (`twin.MEASURED_LIKE`):

l1_olculen        Hiçbir şey taşınmıyor. Yoğunluk, L1, PC ve AE'nin birlikte gösterdiği alana yanıt
                  veriyor (`experiment/felt.py`): L1 gerçekte yanıldığı kadar yanılıyor; PC, AE, Kp
                  ve Dst alanı gerçekte bildikleri kadar biliyor.
l1_hizli          Aynı rakibin en güçlü hali: kutup enerjiyi daha çabuk gösterip daha çabuk
                  unutuyor, geçişleri daha temiz, orta enleminkiler daha gürültülü.
gizli_enerji      Hiçbir şey taşınmıyor. L1'in kaçırdığını (tipik 1,6 kat) hiçbir ölçü görmüyor.
kutup_onde        `l1_olculen`in aynısı, tek farkla: kutuptaki bozulmanın onda dördü, orta enlemden
                  geçip 130-170 dakika sonra alçak enleme varıyor.
kutup_onde_zayif  Aynısı, varan pay 0,28: kutbun alçak enlemdeki izi (varyansı) yarı yarıya.

Dördünde L1 doğru ölçüyor ve kuşaklar pilotun hatalarına göre kabaca ayarlı:

bos               Hiçbir şey taşınmıyor, kutup kendi başına da değişiyor.
ortak             Hiçbir şey taşınmıyor; bütün enlemler, sürücülerin göstermediği bir durumu
                  paylaşıyor.
ortak_guclu       Aynısı iki kat güçlü; kutup kendi başına az değişiyor.
dortte_bir        Kutup değişkenliğinin dörtte biri 130-170 dakika sonra alçak enlemde.
--ozel            Kendi dünyan: `polar_precursor.twin.TwinConfig` alanları, `bos`un üstüne;
                  `felt=1` ile `l1_olculen`in üstüne. Üç kuşağa ayrı değer:
                  `rough_sd=0.07/0.08/0.03` (kutup/orta/alçak).

5. soru yalnız `l1_*` ve `kutup_onde*` dünyalarında anlamlı: ötekilerde gerçek AE ve PC, uydurma
yoğunluğun izlediği alandan habersiz.

`--rastgele` hiçbir ayarı elle seçmez: 20 ayarın her biri geniş bir aralıktan çekilir, geçişleri
`--kosu` klasöründeki gerçek geçişlere benzeyenler kalır (`experiment/random_worlds.py`). Yarısında
kutuptan alçak enleme bir şey taşınır, yarısında taşınmaz. Her dünyanın doğrusu da yazılır: kutup,
L1'in göstermediği bozulmayı alçak enlemden kaç dakika önce gösteriyor.

`--pilot` yalnız o pilotun görmediği kümelerin hatasını sayar (modeller bütün fırtınalardan
öğrenir); aynı klasöre yazılan dünyalarla karıştırma, ayrı bir --klasor ver.

`--ozet` her sorunun dağılımını yazar; `--kosu` verilirse gerçek sayıyı kaç dünyanın geçtiğini de.
`--sekil` ilk üç soruda bütün dünyaları gerçek sayının yanına çizer.
Kesilirse aynı komut kaldığı dünyadan sürer. Birkaç süreç yan yana koşabilir: ayrı --klasor, ayrı
--ilk.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from collections.abc import Sequence
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

import ana_analiz
import numpy as np
import pandas as pd
from indirme import utf8_output

from polar_precursor.config import ExperimentConfig, load_config
from polar_precursor.design.matrix import INTENSITY_ORDER
from polar_precursor.experiment.blind import grid
from polar_precursor.experiment.felt import collocate, felt_field, three_measures
from polar_precursor.experiment.figures import BLUE, GREY, INK, WIDE, plotting
from polar_precursor.experiment.inputs import (
    Paths,
    build_catalog,
    link_passes,
    missing_inputs,
    omni_year,
    years_of,
)
from polar_precursor.experiment.main_run import clusters_of
from polar_precursor.experiment.questions import SHARE_LEFT, quick_answers
from polar_precursor.experiment.random_worlds import (
    Describer,
    distance,
    random_world,
    true_lead,
)
from polar_precursor.experiment.same_storms import SameStorms
from polar_precursor.twin import MEASURED_LIKE, PILOT_LIKE, TwinConfig
from space_environment.physics.space_weather import GfzIndexProvider

FIRST_SEED = 1000
#: Rastgele ayarlı bir dünyanın geçişleri gerçektekinden tipik olarak en çok bu kadar ayrılır (ln).
UNLIKE = 0.2
#: Hangi yanıt "evet" sayılır.
YES = {
    1: ("better",),
    2: ("specific", "a small share is specific"),
    3: ("the polar cap leads",),
}
QUESTIONS = (1, 2, 3, 5)  # 4. soru iki uydu ister
#: Kutbun gerçek önceliği, dakika; bunun altındaki uyum ortak bir bozulma sayılmaz.
TOGETHER = 0.25
LEADS = (-np.inf, -1000.0, 60.0, 120.0, 180.0, np.inf)
LEAD_NAMES = ("nothing shared", "under 1 h", "1-2 h", "2-3 h", "over 3 h")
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
    "kutup_onde_zayif": replace(MEASURED_LIKE, polar_gain=0.28),
    "ortak": replace(PILOT_LIKE, polar_gain=0.0, shared_sd=0.10),
    "ortak_guclu": replace(PILOT_LIKE, polar_gain=0.0, shared_sd=0.20, hidden_sd=0.05),
}
#: Yoğunluğun L1'in ölçtüğüne değil, üç ölçünün birlikte gösterdiği alana yanıt verdiği dünyalar.
FELT = {"l1_olculen", "l1_hizli", "kutup_onde", "kutup_onde_zayif"}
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
    "kutup_onde_zayif": (
        "L1 as it really is; 0.28 of the polar\ndisturbance reaches low latitudes",
        BLUE,
    ),
    "kutup_onde": ("The same with 0.4 of it", BLUE),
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
    pilot: Path | None = None,
) -> pd.DataFrame:
    """Araştırma sorularının yanıtları, her dünya için; ``folder/dunyalar.csv``ye eklenir.

    ``pilot`` verilirse modeller yine bütün fırtınalardan öğrenir, ama yalnız pilotun görmediği
    kümelerin hatası sayılır: ana koşunun ``genis/unseen.csv`` tablosu ne kadarını ayırt eder?
    """
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / "dunyalar.csv"
    done = pd.read_csv(out) if out.exists() else pd.DataFrame(columns=["world", "seed"])
    ran = set(zip(done["world"], done["seed"], strict=True))
    asked = [(n, k) for n in numbers for k in kinds if (k, FIRST_SEED + n) not in ran]
    if not asked:
        return done
    begin = time.monotonic()
    storms = SameStorms(paths, config, folder / "calisma", magnetic=magnetic)
    felt, unsure = what_the_ground_felt(paths, config) if FELT & set(kinds) else (None, 0.0)
    print(f"fırtınalar hazır ({time.monotonic() - begin:.0f} s)", flush=True)
    only = None
    if pilot is not None:
        seen = clusters_of(storms.storms, ana_analiz.pilot_disturbances(pilot))
        only = set(storms.storms["cluster"].astype(int)) - set(seen)
    for number, kind in asked:
        begin = time.monotonic()
        truth, field = replace(WORLDS[kind], seed=FIRST_SEED + number), None
        if kind in FELT:
            truth, field = replace(truth, driver_error_sd=unsure), felt
        means = storms.pass_means(storms.density(truth, field))
        design, turned = storms.designs(means)
        passes = link_passes(storms.passes.assign(target_mean=means), design)
        found, parts = quick_answers(design, turned, config, passes=passes, only=only)
        for name in PARTS:
            if name in parts:
                part = parts[name].assign(world=kind, seed=truth.seed)
                file = folder / f"{name}.csv"
                part.to_csv(file, mode="a", header=not file.exists(), index=False)
        rows = found.assign(world=kind, seed=truth.seed, number=range(1, len(found) + 1))
        done = pd.concat([done, rows], ignore_index=True) if len(done) else rows
        done.to_csv(out, index=False)
        print(f"{kind} {number}: {_line(found)} ({time.monotonic() - begin:.0f} s)", flush=True)
    shutil.rmtree(folder / "calisma", ignore_errors=True)
    return done


def run_random(
    paths: Paths,
    config: ExperimentConfig,
    folder: Path,
    run: Path,
    numbers: Sequence[int],
    *,
    magnetic: str = "quasi-dipole",
    unlike: float = UNLIKE,
) -> pd.DataFrame:
    """Rastgele ayarlı dünyalar; geçişleri gerçektekine benzeyenlerin yanıtları ve doğrusu.

    ``numbers``: denenecek ayarların numaraları. Sonuç ``folder/rastgele.csv``ye eklenir; benzemeyen
    dünya yalnız uzaklığıyla yazılır.
    """
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / "rastgele.csv"
    done = pd.read_csv(out) if out.exists() else pd.DataFrame(columns=["number"])
    asked = [number for number in numbers if number not in set(done["number"])]
    if not asked:
        return done
    catalog = pd.read_csv(run / "storms.csv", index_col=0)
    used = pd.read_parquet(run / "design.parquet", columns=["info_storm_row"])["info_storm_row"]
    only = pd.to_datetime(catalog["disturbance_utc"], utc=True).loc[used.astype(int).unique()]
    begin = time.monotonic()
    storms = SameStorms(
        paths, config, folder / "calisma", magnetic=magnetic, every=3, only=list(only)
    )
    felt, _ = what_the_ground_felt(paths, config)
    look = Describer(storms, felt)
    real = look(storms.means_of(pd.read_parquet(run / "passes.parquet")))
    print(f"fırtınalar hazır ({time.monotonic() - begin:.0f} s)", flush=True)
    rows = done.to_dict("records")
    for count, number in enumerate(asked, start=1):
        truth, answers_felt = random_world(np.random.default_rng([FIRST_SEED, number]))
        density = storms.density(truth, felt if answers_felt else None)
        means = storms.pass_means(density)
        row = {"number": number, "unlike": distance(look(means), real)}
        if row["unlike"] <= unlike:
            found, _ = quick_answers(*storms.designs(means), config)
            lead = true_lead(storms, truth, density.states)
            row |= {"lead_min": lead.minutes, "agreement": lead.agreement, "felt": answers_felt}
            for question, one in enumerate(found.itertuples(), start=1):
                if one.answer != "not run":
                    row |= {f"value_{question}": one.value, f"low_{question}": one.ci_low}
                    row |= {f"answer_{question}": one.answer}
            row |= {"travels": truth.polar_gain, "world": json.dumps(asdict(truth))}
        rows.append(row)
        if count % 25 == 0 or count == len(asked):
            pd.DataFrame(rows).to_csv(out, index=False)
            alike = sum("lead_min" in r and r["lead_min"] == r["lead_min"] for r in rows)
            spent = time.monotonic() - begin
            print(f"{count}/{len(asked)} ayar, {alike} benzer dünya ({spent:.0f} s)", flush=True)
    shutil.rmtree(folder / "calisma", ignore_errors=True)
    return pd.DataFrame(rows)


def judged(table: pd.DataFrame) -> pd.DataFrame:
    """Benzeyen dünyalar; her soruya "evet" mi, okuma kuralı "evet" mi, kutup kaç dakika önde.

    2. soruda "küçük bir pay" da evettir. ``agreement`` düşükse kutup ile alçak enlemin paylaştığı
    gizli bir bozulma yok demektir; öyle dünyada öncelikten söz edilemez.
    """
    table = table[table["lead_min"].notna()].copy()
    for question, words in YES.items():
        table[f"yes_{question}"] = table[f"answer_{question}"].isin(words)
    table["yes_5"] = table["low_5"] > SHARE_LEFT  # the number, whatever limit wrote the answer
    table["rule"] = table[["yes_2", "yes_3", "yes_5"]].all(axis=1)
    lead = table["lead_min"].where(table["agreement"] >= TOGETHER, -np.inf)
    table["group"] = pd.cut(lead, LEADS, right=False, labels=list(LEAD_NAMES))
    return table


def by_lead(table: pd.DataFrame) -> pd.DataFrame:
    """Kutbun gerçek önceliğine göre "evet" diyen dünyaların payı."""
    worlds = judged(table)
    columns = [f"yes_{question}" for question in QUESTIONS] + ["rule"]
    out = worlds.groupby("group", observed=False)[columns].mean()
    out.insert(0, "worlds", worlds.groupby("group", observed=False).size())
    return out


def draw_leads(table: pd.DataFrame, file: Path) -> None:
    """ "Evet" diyen dünyaların payı, kutbun gerçek önceliğine göre: üç soru ve üçü birlikte."""
    shares = by_lead(table)
    panels = {
        "yes_2": "2 Specificity",
        "yes_3": "3 Lead",
        "yes_5": "5 Missed energy",
        "rule": "2, 3 and 5 together",
    }
    plt = plotting()
    size = (WIDE, 0.7 + 0.3 * len(shares))
    figure, axes = plt.subplots(1, len(panels), figsize=size, sharey=True, layout="constrained")
    rows = np.arange(len(shares))
    for ax, (column, title) in zip(axes, panels.items(), strict=True):
        colour = BLUE if column == "rule" else GREY
        bars = ax.barh(rows, 100 * shares[column], height=0.62, color=colour)
        ax.bar_label(bars, fmt="%.0f", padding=2, fontsize=7, color=INK)
        ax.set(title=title, xlim=(0, 100), xticks=(0, 50, 100), ylim=(len(shares) - 0.5, -0.5))
        ax.grid(axis="y", visible=False)
        ax.tick_params(axis="y", length=0)
    counts = zip(shares.index, shares["worlds"], strict=True)
    axes[0].set_yticks(rows, [f"{name} ({number})" for name, number in counts])
    what = "Worlds that say yes, %. Rows: by how long the pole truly runs ahead (number of worlds)."
    figure.supxlabel(what, fontsize=7.5, color=INK)
    figure.savefig(file)
    plt.close(figure)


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


def say_random(table: pd.DataFrame, picture: Path | None) -> int:
    shares = by_lead(table)
    print(
        "\nKutup gerçekte kaç dakika önde | dünya | evet, %: 1. 2. 3. 5. soru | 2, 3 ve 5 birlikte"
    )
    for name, row in shares.iterrows():
        cells = [f"{100 * row[column]:.0f}" for column in shares.columns[1:]]
        print(f"| {name} | {row['worlds']:.0f} | " + " | ".join(cells) + " |")
    if picture:
        draw_leads(table, picture)
    return 0


def main(argv: list[str] | None = None) -> int:
    utf8_output()
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("sayi", type=int, nargs="?", default=20, help="her türden kaç dünya")
    parser.add_argument("--ilk", type=int, default=0, help="ilk dünyanın numarası")
    standard = ["l1_olculen", "l1_hizli", "gizli_enerji", "kutup_onde_zayif", "kutup_onde"]
    parser.add_argument("--dunya", nargs="+", default=standard, choices=list(WORLDS))
    parser.add_argument("--ozel", nargs="+", default=[], help="kendi dünyaların; --dunya yerine")
    parser.add_argument("--kok", type=Path, default=ana_analiz.REPO, help="data/ klasörünün kökü")
    parser.add_argument("--klasor", type=Path, help="çıktı; yoksa <kök>/results/kor_dunyalar")
    parser.add_argument("--uydu", nargs="+", help="yalnız bu uydular")
    parser.add_argument("--son", type=int, help="dönem bu yılın sonunda bitsin")
    parser.add_argument("--ozet", type=Path, nargs="+", help="koşma, bu klasörleri özetle")
    parser.add_argument("--pilot", type=Path, help="yalnız bu pilotun görmediği kümeleri say")
    parser.add_argument("--rastgele", action="store_true", help="elle seçilmemiş ayarlar")
    parser.add_argument("--kosu", type=Path, help="gerçek sayıların ve geçişlerin koşu klasörü")
    parser.add_argument("--sekil", type=Path, help="--kosu ile: şeklin yazılacağı dosya")
    args = parser.parse_args(argv)
    if args.rastgele and not args.kosu:
        parser.error("--rastgele, gerçek geçişler için --kosu ister")
    if args.ozet and args.rastgele:
        tables = [pd.read_csv(folder / "rastgele.csv") for folder in args.ozet]
        return say_random(pd.concat(tables).drop_duplicates("number"), args.sekil)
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
    numbers = range(args.ilk, args.ilk + args.sayi)
    if args.rastgele:
        return say_random(run_random(paths, config, folder, args.kosu, numbers), args.sekil)
    WORLDS.update(own := dict(own_world(text) for text in args.ozel))
    kinds = list(own) or args.dunya
    run_worlds(paths, config, folder, kinds, numbers, pilot=args.pilot)
    print("\n" + as_text(summary([folder])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
