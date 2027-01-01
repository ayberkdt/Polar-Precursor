"""Ana analizin bütün adımları: denetim, veri seti, havuz, koşular, ikincil analizler, şekiller.

    PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py <komut> [seçenekler]

durum      Ne kurulu, hangi dosya eksik, hangi adım bitmiş. Hiçbir şeyi değiştirmez.
prova      Kayıtlı analiz sentetik tasarım tablosuyla (2 dakika; --tam ile gerçek boyutta).
ikiz       Bütün zincir, sentetik ham dosyalarla: CDF, OMNI, GFZ, Kyoto ... yazılır ve aşağıdaki
           komutlar onların üstünde sırayla çalışır. Veri gerekmez; bilgisayarda ilk bunu dene.
           --sinyal 0: kutuptan hiçbir şey taşınmaz; --yil 5: gerçek boyutta.
hazirla    2001-2015 için katalog, tasarım ve geçiş tablosu. Hiçbir puan hesaplanmaz. Fırtına
           başına önbellek vardır; kesilirse aynı komut kaldığı yerden sürer.
           --bantlar: başka enlem bantlarıyla da (dayanıklılık için; iz önbelleğinden, hızlı).
havuz      Hangi kural kaç küme götürüyor. Puan yok: koşudan önce danışmana gönderilebilir.
korprova   Ana analizin tamamı, GERÇEK fırtına, yörünge ve sürücülerle ama UYDURMA yoğunlukla.
           Ölçülmüş yoğunluk okunur okunmaz atılır; etiketten önce koşulabilir ve sonuç hakkında
           hiçbir şey söylemez. Gösterdikleri: her dosya okunuyor mu, her adım gerçek boşluklarla
           çalışıyor mu, ne kadar sürüyor, aralıklar gerçek fırtına sayısıyla ne kadar geniş.
           --sinyal 0: kutuptan hiçbir şey taşınmaz (varsayılan 0,25).
onkontrol  Ana koşudan önce ne eksik: veri, tablolar, keşif, kör prova, temiz ağaç, etiket.
kesif      Kayıtlı analiz, yalnız pilotun zaten baktığı kümelerde ve yalnız CHAMP ile
           (--pilot results/pilot_...). Etiket istemez; sonucu keşiftir.
kos        Doğrulayıcı koşu. Yalnız `required_tag` etiketli, değişikliksiz bir çalışma ağacında.
dis        Dış sınama (plans/22): biten ana koşunun fırtınalarından öğrenen modeller yeni güneş
           çevriminin fırtınalarında (GRACE-FO, 2021-2026). Ana koşudan sonra, bir kez, kendi
           etiketiyle. Klasör verilmezse son ana koşu: ana_analiz.py dis [results/ana_...]
disprova   Aynısının provası: GRACE-FO'nun gerçek yörüngesi ve sürücüleri, UYDURMA yoğunluk;
           modeller son kör provadan (korprova). Etiket istemez, sonuç hakkında bir şey söylemez.
genislet   Biten bir koşunun ikincil analizleri: ana_analiz.py genislet results/<koşu>
           Karşılaştırmalar, gecikme, çapraz uydu, yörünge, dayanıklılık ... Kesilirse sürer.
           --yalniz models,latency   --agacsiz (gradient boosting yok)   --hizli   --yeniden
sekiller   Koşunun şekilleri ve makale tabloları: ana_analiz.py sekiller results/<koşu>
paket      Koşunun küçük dosyaları tek zip'te (parquet yok): ana_analiz.py paket results/<koşu>
hepsi      durum, hazirla, havuz, kesif, genislet, sekiller, paket, korprova, onkontrol; bitmiş
           adım atlanır, ham dosya eklendiyse ya da ayar değiştiyse yeniden yapılır. Yeni hiçbir
           fırtınanın puanına bakmaz (--pilot gerekir).

Ortak seçenekler: --kok <klasör> (data/ ve results/ başka yerdeyse); --dtm (DTM2020, swami varsa).
Çıktı: results/ana/ (tablolar, gunluk.txt) ve results/<koşu>_<YYYYMMDD_HHMM>/.
"""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import platform
import shutil
import subprocess
import sys
import time
import traceback
import zipfile
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from polar_precursor.config import ExperimentConfig, load_config
from polar_precursor.design.expansion import PREFIX
from polar_precursor.design.matrix import INTENSITY_ORDER
from polar_precursor.experiment.dataset import UnreadableDay, write_parquet
from polar_precursor.experiment.extended import PARTS, is_done, load_material, run_extended
from polar_precursor.experiment.external import (
    AS_IS_FOLDER,
    AS_IS_NAME,
    Outside,
    answers_outside,
    baseline_holds,
    carried_over,
    found_in,
    found_in_run,
    level_free,
    load_outside,
    outside_report,
    storms_of,
)
from polar_precursor.experiment.inputs import (
    Paths,
    Prepared,
    inputs_fingerprint,
    is_current,
    link_passes,
    load_prepared,
    missing_inputs,
    optional_inputs,
    prepare,
    read_storms,
)
from polar_precursor.experiment.main_run import (
    MainResult,
    NotRegistered,
    analyse,
    check_layer_a,
    cluster_severity,
    clusters_of,
    confirm_registration,
    headline_numbers,
    main_report,
)
from polar_precursor.experiment.manifest import build_manifest, write_manifest
from polar_precursor.experiment.pool import driver_coverage_table, select_pool
from polar_precursor.experiment.rawcheck import years_with_copied_dst
from polar_precursor.experiment.report import markdown_table, utf8_output
from polar_precursor.synthetic import DenseConfig, dense_coverage, dense_design
from space_environment.analysis.passes import Band
from space_environment.common.provenance import sha256_file

REPO = Path(__file__).resolve().parents[1]
CONFIG = REPO / "configs/main.toml"
OUTSIDE = REPO / "configs/dis_sinama.toml"
#: Sentetik dünyanın işareti; bu dosyanın olduğu kökte etiket aranmaz, çıktı "sentetik" der.
MARK = "data/ikiz.json"
#: Dayanıklılık: kayıtlı 63° ve 30° yerine başka kenarlar.
OTHER_BANDS: dict[str, tuple[Band, ...]] = {
    "_kutup55": (Band("polar", 55.0, 90.0), Band("mid", 38.0, 52.0), Band("low", 0.0, 30.0, False)),
    "_kutup70": (Band("polar", 70.0, 90.0), Band("mid", 40.0, 55.0), Band("low", 0.0, 30.0, False)),
    "_alcak20": (Band("polar", 63.0, 90.0), Band("mid", 40.0, 55.0), Band("low", 0.0, 20.0, False)),
}
#: Kör prova: tabloların eki ve uydurma alanın tohumu (sentetik yıllarınkinden başka).
BLIND, BLIND_SEED = "_kor", 20270112
_started = time.perf_counter()


class Log:
    """Ekrana ve results/ana/gunluk.txt dosyasına yazar."""

    def __init__(self, paths: Paths) -> None:
        self._file = paths.prepared("gunluk.txt")

    def __call__(self, text: str) -> None:
        line = f"[{time.perf_counter() - _started:7.0f} s] {text}"
        print(line, flush=True)
        self._file.parent.mkdir(parents=True, exist_ok=True)
        with self._file.open("a", encoding="utf-8") as handle:
            handle.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {text}\n")


def is_twin(paths: Paths) -> bool:
    return (paths.root / MARK).exists()


# ------------------------------------------------------------------------ durum


def version_of(package: str) -> str:
    try:
        return importlib.metadata.version(package)
    except importlib.metadata.PackageNotFoundError:
        return "yok"


def tag_state(config: ExperimentConfig) -> str:
    try:
        return f"etiketli: {confirm_registration(REPO, config)[:7]}"
    except NotRegistered as problem:
        return f"doğrulayıcı koşu şimdi yapılamaz: {str(problem).splitlines()[0]}"
    except (OSError, subprocess.CalledProcessError):
        return "git bulunamadı"


def status(paths: Paths, config: ExperimentConfig, magnetic: str) -> int:
    names = ("numpy", "pandas", "pymsis", "apexpy", "cdflib", "pyarrow", "scikit-learn", "h5py")
    print(
        f"Python {platform.python_version()}; " + ", ".join(f"{n} {version_of(n)}" for n in names)
    )
    print(f"kök: {paths.root}" + ("  (SENTETİK)" if is_twin(paths) else ""))
    print(f"yapılandırma: {config.name} {config.digest()[:12]}; {tag_state(config)}")
    absent = missing_inputs(paths, config, magnetic=magnetic)
    print("\nzorunlu girdiler: " + ("tam" if not absent else f"{len(absent)} eksik"))
    for line in absent:
        print(f"  - {line}")
    print("\nisteğe bağlı girdiler (yoksa o karşılaştırma atlanır):")
    for name, there in optional_inputs(paths).items():
        print(f"  {'var' if there else 'yok'}  {name}")
    if not is_twin(paths):
        outside = missing_inputs(paths, load_outside(OUTSIDE, config).config, magnetic=magnetic)
        state = "tam" if not outside else f"{len(outside)} eksik (ana analiz bunlarsız koşar)"
        print(f"\ndış sınamanın girdileri (dis): {state}")
    notes = paths.prepared("hazirlik.json")
    if notes.exists():
        found = json.loads(notes.read_text(encoding="utf-8"))
        print(
            f"\nhazırlanmış veri: {found['rows']} satır, {found['clusters']} küme, "
            f"{found['created_utc']} (tasarım sürümü {found['design_version']})"
            + ("" if is_current(paths, config) else "; ESKİ: dosyalar ya da ayarlar değişti")
        )
    else:
        print("\nhazırlanmış veri: yok (hazirla)")
    for folder in run_folders(paths):
        state = folder / "genis/durum.json"
        done = json.loads(state.read_text(encoding="utf-8")) if state.exists() else {}
        finished = [name for name in PARTS if is_done(name, done.get(name))]
        failed = [name for name, record in done.items() if not record.get("done")]
        print(
            f"koşu {folder.name}: ikincil {len(finished)}/{len(PARTS)}"
            + (f", hatalı: {', '.join(failed)}" if failed else "")
            + (", şekiller var" if (folder / "sekiller").exists() else "")
        )
    return 1 if absent else 0


def preflight(paths: Paths, config: ExperimentConfig, magnetic: str, pilot: Path | None) -> int:
    """Ana koşudan önceki denetim listesi. Hiçbir şeyi değiştirmez, hiçbir puana bakmaz."""
    me = "PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py"
    pilot_arg = f"--pilot {pilot.as_posix()}" if pilot is not None else "--pilot <klasör>"
    rows: list[tuple[bool, str, str]] = []
    absent = missing_inputs(paths, config, magnetic=magnetic)
    rows.append((not absent, "zorunlu girdiler", f"{me} durum  ({len(absent)} eksik)"))
    current = not absent and is_current(paths, config)
    rows.append((current, "tablolar bugünkü dosya ve ayarlarla", f"{me} hazirla"))
    copied = [] if absent or is_twin(paths) else years_with_copied_dst(paths, config)
    span = f"{copied[0]}-{copied[-1]}" if copied else ""
    remedy = f"{span} SYM-H'den yapılmış vekil; indir_dst.py ile Kyoto'nunkini indir"
    rows.append((not absent and not copied, "Dst Kyoto'nun kendi serisi", remedy))
    given = pilot is not None and all(
        (pilot / name).exists() for name in ("storms.csv", "clusters.csv")
    )
    rows.append((given, "pilot klasörü verildi ve okunuyor", "--pilot results/pilot_20261006"))
    runs = run_folders(paths)
    explored = current and any(
        run.name.startswith("kesif") and finished(run) and made_from(run, paths, config)
        for run in runs
    )
    rows.append((explored, "keşif bu tablolardan ve eksiksiz", f"{me} hepsi {pilot_arg}"))
    fresh = not absent and blind_is_fresh(paths, config)
    rows.append((fresh, "kör prova bu kodla ve eksiksiz", f"{me} korprova {pilot_arg}"))
    before = confirmatory_runs(paths)
    rows.append((not before, "ana koşu daha önce yapılmamış", ", ".join(r.name for r in before)))
    free = shutil.disk_usage(paths.root).free / 1e9
    rows.append((free > 5.0, f"diskte yer: {free:.0f} GB", "en az 5 GB aç"))
    state = "sentetik kök, etiket aranmaz" if is_twin(paths) else tag_state(config)
    tagged = is_twin(paths) or state.startswith("etiketli")
    rows.append((tagged, f"etiket: {state}", "danışman onayından sonra: git tag on-kayit-v2"))
    for good, what, remedy in rows:
        print(f"[{'x' if good else ' '}] {what}" + ("" if good else f"\n      -> {remedy}"))
    if blind := blind_runs(paths):
        answers = pd.read_csv(blind[-1] / "genis/sorular.csv")
        print(f"\nkör provanın yanıtları ({blind[-1].name}, uydurma yoğunluk):")
        for _, row in answers.iterrows():
            print(f"  {row['question']}: {row['answer']}")
    left = sum(not good for good, _, _ in rows)
    print("\nana koşu için hazır" if left == 0 else f"\n{left} madde eksik; kos başlatma")
    return 0 if left == 0 else 1


def blind_runs(paths: Paths) -> list[Path]:
    return [run for run in run_folders(paths) if run.name.startswith("kor_") and finished(run)]


def blind_is_fresh(paths: Paths, config: ExperimentConfig) -> bool:
    """Son kör prova bugünkü tablolar, ayarlar ve kodla mı koştu?"""
    runs = blind_runs(paths)
    if not runs or not code_unchanged(runs[-1]):
        return False
    notes = paths.prepared(f"hazirlik{BLIND}.json")
    made_with = json.loads(notes.read_text(encoding="utf-8")).get("inputs")
    return bool(
        made_with == inputs_fingerprint(paths, config)
        and made_from(runs[-1], paths, config, table=f"design{BLIND}.parquet")
    )


def finished(run_dir: Path) -> bool:
    """İkincil analizlerin hepsi bitmiş, hatalı parça yok, şekiller çizilmiş."""
    state = run_dir / "genis/durum.json"
    if not state.exists() or not (run_dir / "sekiller").exists():
        return False
    done = json.loads(state.read_text(encoding="utf-8"))
    return all(is_done(name, done.get(name)) for name in PARTS)


#: Ana analizin sayılarını değiştirebilecek her şey. Öteki hatların kodu burada yoktur ve ana analiz
#: onları içe aktaramaz (pyproject.toml, lint-imports): orada çalışmak kör koşuyu eskitmez.
CODE = ("src/polar_precursor", "src/space_environment", "scripts/ana_analiz.py", "configs")


def code_commit() -> str:
    """Kod ve ayarlar commit edildiği gibiyse HEAD, değilse boş. İndirme kaydı ya da belgeler
    gibi başka değişiklikler sayılmaz."""

    def git(*args: str) -> str:
        done = subprocess.run(
            ["git", "-C", str(REPO), *args], capture_output=True, text=True, check=True
        )
        return done.stdout.strip()

    try:
        return "" if git("status", "--porcelain", "--", *CODE) else git("rev-parse", "HEAD")
    except (OSError, subprocess.CalledProcessError):
        return ""


def code_unchanged(run_dir: Path) -> bool:
    """Koşudan bu yana kod ve ayarlar aynı mı? Belgeler değişmiş olabilir."""
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    then = str(manifest.get("code_commit") or "")
    if not then or not code_commit():
        return False
    done = subprocess.run(
        ["git", "-C", str(REPO), "diff", "--quiet", then, "HEAD", "--", *CODE],
        capture_output=True,
    )
    return done.returncode == 0


def confirmatory_runs(paths: Paths) -> list[Path]:
    """Gerçek veride biten ana koşular. Ön kayıt tek koşu diyor."""
    if is_twin(paths):
        return []
    return [run for run in run_folders(paths) if run.name.startswith("ana_")]


def run_folders(paths: Paths) -> list[Path]:
    """Biten koşular, eskiden yeniye."""
    if not paths.results.exists():
        return []
    return sorted(
        (f.parent for f in paths.results.glob("*/predictions.parquet")),
        key=lambda f: f.stat().st_mtime,
    )


def new_run(paths: Paths, kind: str) -> Path:
    """Yeni koşunun klasörü. Aynı dakikada biten iki koşu birbirinin üstüne yazmaz."""
    name, number = f"{kind}_{datetime.now():%Y%m%d_%H%M}", 1
    out = paths.results / name
    while out.exists():
        number += 1
        out = paths.results / f"{name}_{number}"
    return out


# --------------------------------------------------------------------- veri seti


def prepare_all(
    paths: Paths,
    config: ExperimentConfig,
    log: Log,
    *,
    magnetic: str,
    with_dtm: bool = False,
    other_bands: bool = False,
) -> int:
    if absent := missing_inputs(paths, config, magnetic=magnetic):
        print("eksik:\n  " + "\n  ".join(absent))
        return 1
    if other_bands:
        for suffix, bands in OTHER_BANDS.items():
            if paths.prepared(f"design{suffix}.parquet").exists():
                log(f"{suffix[1:]}: var")
                continue
            log(f"bantlar {suffix[1:]}: " + ", ".join(f"{b.name} {b.lower_deg:g}" for b in bands))
            prepare(paths, config, magnetic=magnetic, bands=bands, suffix=suffix, log=log)
        return 0
    prepare(paths, config, magnetic=magnetic, with_dtm=with_dtm, log=log)
    log(f"hazır: {paths.work}")
    return 0


def show_pool(paths: Paths, config: ExperimentConfig) -> int:
    data = load_prepared(paths)
    check_layer_a(data.design, config)
    pool = select_pool(data.design, data.coverage, config)
    above = data.design[data.design["intensity"].isin(INTENSITY_ORDER[1:])]
    text = "\n".join(
        [
            f"# Birincil havuz, {datetime.now():%Y-%m-%d %H:%M} (puan hesaplanmadı)",
            "",
            f"Yapılandırma `{config.name}` ({config.digest()[:12]}).",
            "",
            markdown_table(pool.funnel),
            "",
            "Madde 14 eşiği başka olsaydı (kural 1'den sonraki satırlar):",
            "",
            markdown_table(driver_coverage_table(above), floats="{:.2f}"),
            "",
        ]
    )
    paths.prepared("havuz.md").write_text(text, encoding="utf-8")
    print(text)
    return 0


# ----------------------------------------------------------------------- koşular


def pilot_disturbances(folder: Path) -> pd.Series:
    """Pilotun baktığı fırtınaların zamanları (küme numaraları o kataloğa özgü)."""
    storms = pd.read_csv(folder / "storms.csv")
    times = pd.to_datetime(storms["disturbance_utc"], utc=True, format="ISO8601")
    chosen = pd.read_csv(folder / "clusters.csv")["cluster"]
    return times[storms["cluster"].isin(chosen)]


def write_result(
    out: Path,
    result: MainResult,
    config: ExperimentConfig,
    *,
    title: str,
    extra: dict,
    data: Prepared | None = None,
) -> None:
    """Koşunun klasörü. ``data`` verilirse geçişler ve fırtına tablosu da yazılır: hazırlık sonradan
    yenilense bile ikincil analizler bu koşunun kendi tablolarını okur."""
    out.mkdir(parents=True, exist_ok=True)
    if data is not None:
        data.storms.to_csv(out / "storms.csv")
        if len(data.passes):
            write_parquet(link_passes(data.passes, result.pool.design), out / "passes.parquet")
    (out / "report.md").write_text(main_report(result, title=title), encoding="utf-8")
    numbers = headline_numbers(result)
    (out / "numbers.json").write_text(json.dumps(numbers, indent=2), encoding="utf-8")
    result.run.per_storm.to_csv(out / "per_storm.csv")
    result.run.scores.to_csv(out / "scores.csv", index=False)
    result.pool.funnel.to_csv(out / "pool.csv", index=False)
    result.decision.table().to_csv(out / "decision.csv", index=False)
    for name, table in result.tables.items():
        table.to_csv(out / f"{name}.csv", index=False)
    if result.run.permutation is not None:
        np.savetxt(out / "null.csv", result.run.permutation.null, header="relative_rmse_reduction")
    # Doğrusal olmayan terimler sürücülerden yeniden üretilir; dosyayı iki katına çıkarmasınlar.
    kept = [c for c in result.pool.design.columns if not c.startswith(PREFIX)]
    result.pool.design[kept].assign(fold=result.run.cv.fold).to_parquet(
        out / "design.parquet", index=False
    )
    write_manifest(out / "manifest.json", build_manifest(config, root=REPO, **extra))
    result.run.cv.predictions.to_parquet(out / "predictions.parquet", index=False)


def explore(paths: Paths, config: ExperimentConfig, pilot: Path, log: Log) -> Path:
    """Pilotun kümeleri, bugünkü kurallarla. Görülmemiş hiçbir fırtınanın puanına bakılmaz."""
    data = load_prepared(paths)
    seen = clusters_of(data.storms, pilot_disturbances(pilot))
    rows = data.design["group"].isin(seen) & (data.design["satellite"] == "CHAMP")
    days = data.coverage["group"].isin(seen) & (data.coverage["satellite"] == "CHAMP")
    log(f"keşif: pilotun gördüğü {len(seen)} küme")
    result = analyse(
        data.design[rows].reset_index(drop=True),
        data.coverage[days].reset_index(drop=True),
        config,
        severity=cluster_severity(data.storms),
    )
    out = new_run(paths, "kesif")
    title = "EXPLORATORY: the pilot's clusters under the current rules, CHAMP only"
    write_result(
        out,
        result,
        config,
        title=("SYNTHETIC. " if is_twin(paths) else "") + title,
        extra={
            "data_files": [CONFIG, paths.prepared("design.parquet")],
            "extra": {"clusters": seen, "synthetic": is_twin(paths)},
        },
        data=data,
    )
    log(f"KEŞİF, doğrulama değil. {result.run.primary_line()}")
    log(f"rapor: {out / 'report.md'}")
    return out


def confirmatory(paths: Paths, config: ExperimentConfig, pilot: Path | None, log: Log) -> Path:
    """Doğrulayıcı koşu; sentetik kökte etiket aranmaz çünkü bakılacak gerçek fırtına yoktur."""
    twin = is_twin(paths)
    commit = "sentetik" if twin else confirm_registration(REPO, config)
    if before := confirmatory_runs(paths):
        raise NotRegistered(
            f"{before[0].name} zaten bitmiş bir ana koşu; ön kayıt tek koşu diyor. Gerekçesi "
            "plans/15'e yazılmadan ikincisi yapılmaz; yazıldıysa eski klasörü yeniden adlandır."
        )
    if not twin and (copied := years_with_copied_dst(paths, config)):
        raise NotRegistered(
            f"{copied[0]}-{copied[-1]} Dst'si SYM-H'den yapılmış bir vekil. Ana koşu kesin seriyi "
            "ister: scripts/indir_dst.py."
        )
    data = load_prepared(paths)
    seen = clusters_of(data.storms, pilot_disturbances(pilot)) if pilot is not None else []
    log(f"kayıtlı sürüm {commit[:8]}; pilotun gördüğü küme: {len(seen)}")
    result = analyse(
        data.design,
        data.coverage,
        config,
        severity=cluster_severity(data.storms),
        pilot_clusters=seen,
    )
    out = new_run(paths, "ana")
    names = ("design.parquet", "passes.parquet", "coverage.csv", "storms.csv")
    write_result(
        out,
        result,
        config,
        title="SYNTHETIC files: these numbers are not findings" if twin else "Main analysis",
        extra={
            "data_files": [CONFIG, *(paths.prepared(n) for n in names)],
            "extra": {"pilot_clusters": seen, "synthetic": twin},
        },
        data=data,
    )
    log(result.decision.reading())
    log(result.run.primary_line())
    log(f"rapor: {out / 'report.md'}")
    return out


def blind_rehearsal(
    paths: Paths,
    config: ExperimentConfig,
    pilot: Path | None,
    log: Log,
    *,
    magnetic: str,
    trees: bool,
    quick: bool,
    gain: float = 0.25,
) -> int:
    """Ana analizin bütün yolu, ölçülmüş yoğunluk yerine yanıtı bilinen bir alanla."""
    from polar_precursor.experiment.blind import invent
    from polar_precursor.twin import PILOT_LIKE

    if absent := missing_inputs(paths, config, magnetic=magnetic):
        print("eksik:\n  " + "\n  ".join(absent))
        return 1
    truth = replace(PILOT_LIKE, polar_gain=gain, seed=BLIND_SEED)
    density = invent(paths, config, truth)
    if is_current(paths, config, suffix=BLIND, density=density.label):
        log("kör prova tabloları: var")
        data = load_prepared(paths, suffix=BLIND)
    else:
        log(f"kör prova: gerçek dosyalar, uydurma yoğunluk ({density.label})")
        data = prepare(paths, config, magnetic=magnetic, suffix=BLIND, stand_in=density, log=log)
    seen = clusters_of(data.storms, pilot_disturbances(pilot)) if pilot is not None else []
    result = analyse(
        data.design,
        data.coverage,
        config,
        severity=cluster_severity(data.storms),
        pilot_clusters=seen,
    )
    run_dir = new_run(paths, "kor")
    names = (f"design{BLIND}.parquet", f"passes{BLIND}.parquet", f"coverage{BLIND}.csv")
    write_result(
        run_dir,
        result,
        config,
        title="BLIND REHEARSAL. Real storms, orbits and drivers, INVENTED density: no findings",
        extra={
            "data_files": [CONFIG, *(paths.prepared(n) for n in names)],
            "extra": {
                "pilot_clusters": seen,
                "synthetic": True,
                "invented": {"polar_gain": gain, "label": density.label},
                "code_commit": code_commit(),
            },
        },
        data=data,
    )
    log(f"KÖR PROVA, bulgu değil. {result.run.primary_line()}")
    code = extend(paths, config, run_dir, log, trees=trees, quick=quick)
    code = draw(run_dir, paths, log) or code
    pack(run_dir, paths, log)
    log(f"konan yanıt: kutup değişkenliğinin {gain:g} kadarı 130-170 dk sonra alçak enlemde")
    log(f"araştırma sorularının yanıtları: {run_dir / 'genis/sorular.csv'}")
    return code


def last_run(paths: Paths, kind: str) -> Path | None:
    """Bu türden son biten koşu."""
    runs = [run for run in run_folders(paths) if run.name.startswith(f"{kind}_")]
    return runs[-1] if runs else None


def outside_of(paths: Paths, config: ExperimentConfig) -> Outside:
    """Dış sınamanın ayarları; sentetik kökte dönem ve uydu, oradaki dosyalarınkidir."""
    outside = load_outside(OUTSIDE, config)
    if not is_twin(paths):
        return outside
    truth = json.loads((paths.root / MARK).read_text(encoding="utf-8"))
    there = twin_period(outside.config, truth["year"], truth.get("years", 1))
    storms = replace(there.storms, satellites=tuple(truth["satellites"]))
    return replace(outside, config=replace(there, storms=storms))


def outside_test(
    paths: Paths,
    outside: Outside,
    learned: Path,
    log: Log,
    *,
    magnetic: str,
    gain: float | None = None,
) -> int:
    """``learned`` koşusunun modelleri başka fırtınalarda. ``gain`` verilirse yoğunluk uydurma."""
    from polar_precursor.experiment.blind import invent
    from polar_precursor.twin import PILOT_LIKE

    config, blind = outside.config, gain is not None
    there = paths.with_tables_in(paths.results / "dis")
    if absent := missing_inputs(there, config, magnetic=magnetic):
        years = f"{config.storms.period_start[:4]} {config.storms.period_end[:4]}"
        print("eksik:\n  " + "\n  ".join(absent))
        print(
            f"\nsırayla:\n  scripts/indir_omni_yillik.py {years}\n  scripts/indir_dst.py {years}"
            f"\n  scripts/indir_champ_pencereleri.py {years} --satellite GRACE-FO"
        )
        return 1
    density, suffix = None, ""
    if blind:
        satellites = config.storms.satellites
        truth = replace(PILOT_LIKE, polar_gain=gain, seed=BLIND_SEED + 1, satellites=satellites)
        density, suffix = invent(there, config, truth), BLIND
    label = "files" if density is None else density.label
    if is_current(there, config, suffix=suffix, density=label):
        log("dış sınamanın tabloları: var")
        data = load_prepared(there, suffix=suffix)
    else:
        settings = {"magnetic": magnetic, "suffix": suffix, "stand_in": density}
        data = prepare(there, config, with_models=False, log=log, **settings)
    log(f"modeller: {learned.name}; yeni fırtınalar: {data.design['group'].nunique()} küme")
    severity = cluster_severity(data.storms)
    result = analyse(data.design, data.coverage, config, severity=severity)
    out = new_run(paths, "disprova" if blind else "dis")
    invented = is_twin(paths) or blind
    names = (f"design{suffix}.parquet", f"passes{suffix}.parquet", f"coverage{suffix}.csv")
    write_result(
        out,
        result,
        config,
        title=("INVENTED density, no findings. " if invented else "")
        + "The registered analysis on the new storms alone, with models of their own",
        extra={
            "data_files": [CONFIG, OUTSIDE, *(there.prepared(n) for n in names)],
            "extra": {
                "synthetic": invented,
                "learned_from_run": learned.name,
                "learn_from": list(outside.learn_from),
                "code_commit": code_commit(),
            },
        },
        data=data,
    )
    code = extend(paths, config, out, log, parts=["mechanism", "latitudes"], trees=False)
    known = [
        pd.read_parquet(learned / "design.parquet").drop(columns="fold", errors="ignore"),
        pd.read_parquet(learned / "passes.parquet"),
        read_storms(learned / "storms.csv"),
    ]
    new = storms_of(result.pool.design, data.passes, data.storms, config)
    sides, first = {}, f"models from {outside.learn_from[0]}"  # yanıtı ilk uydunun modelleri verir
    for satellite in outside.learn_from:
        teachers = storms_of(*known, config, satellite=satellite)
        versions = {f"models from {satellite}": (satellite, level_free)}
        if satellite == outside.learn_from[0]:
            versions[f"{first}{AS_IS_NAME}"] = (f"{satellite}{AS_IS_FOLDER}", None)
        for name, (place, view) in versions.items():
            sides[name] = carried_over(teachers, new, config, view=view, severity=severity)
            folder = out / "dis" / place
            folder.mkdir(parents=True, exist_ok=True)
            for table_name, table in sides[name].items():
                table.to_csv(folder / f"{table_name}.csv", index=False)
            log(f"{name}: denendi")
    numbers = {"main run": found_in_run(learned)}
    numbers |= {name: found_in(tables) for name, tables in sides.items()}
    numbers["new storms alone"] = found_in_run(out)
    holds = baseline_holds(sides[first])
    answers = answers_outside(numbers, config, decides=first, holds=holds)
    answers.to_csv(out / "dis/sorular.csv", index=False)
    title = ("INVENTED density, no findings. " if invented else "") + "Outside test"
    text = outside_report(answers, sides, title=title)
    (out / "dis/rapor.md").write_text(text, encoding="utf-8")
    for _, row in answers.iterrows():
        log(f"{row['question']} {row['answer']}")
    code = draw(out, paths, log) or code
    pack(out, there, log)
    log(f"rapor: {out / 'dis/rapor.md'}")
    return code


def outside_command(
    args: argparse.Namespace, paths: Paths, config: ExperimentConfig, log: Log, magnetic: str
) -> int:
    """``dis`` ve ``disprova``: hangi koşudan öğrenilecek, şimdi yapılabilir mi?"""
    outside, blind = outside_of(paths, config), args.komut == "disprova"
    learned = args.kosu or last_run(paths, "kor" if blind else "ana")
    if learned is None or not (learned / "predictions.parquet").exists():
        print("önce korprova koşulmalı" if blind else "önce ana koşu (kos) bitmeli; plans/22")
        return 2
    if not blind and not is_twin(paths):
        confirm_registration(REPO, outside.config)
        if not learned.name.startswith("ana_"):
            raise NotRegistered(f"{learned.name} bir ana koşu değil; modeller oradan alınmaz.")
        if before := last_run(paths, "dis"):
            raise NotRegistered(
                f"{before.name} zaten bitmiş bir dış sınama; plans/22 tek koşu diyor."
            )
    gain = args.sinyal if blind else None
    return outside_test(paths, outside, learned, log, magnetic=magnetic, gain=gain)


def rehearsal(paths: Paths, config: ExperimentConfig, *, full: bool, log: Log) -> Path:
    """Kayıtlı analizi sentetik tasarım tablosuyla dener. Sayıları bulgu değildir."""
    world = DenseConfig(
        n_storms=140 if full else 40,
        polar_gain=0.4,
        satellites=("CHAMP", "GRACE-A"),
        gap_share=0.25,
        spacing_days=5400 / (140 if full else 40),
    )
    design = dense_design(world, seed=1)
    coverage = dense_coverage(design, seed=1)
    log(f"sentetik: {len(design)} satır, {design['group'].nunique()} küme")
    if not full:
        test = replace(config.test, bootstrap_resamples=1_000, permutation_resamples=99)
        config = replace(config, test=test)
    result = analyse(
        design,
        coverage,
        config,
        severity=-design.groupby("group")["target_value"].max(),
        pilot_clusters=range(0, 30, 2),
    )
    out = new_run(paths, "prova")
    write_result(
        out,
        result,
        config,
        title="REHEARSAL on synthetic storms: these numbers are not findings",
        extra={"extra": {"synthetic": str(world)}},
    )
    log(result.decision.reading())
    log(f"{result.run.primary_line()}; rapor: {out / 'report.md'}")
    return out


# --------------------------------------------------------------- koşudan sonrası


def extend(
    paths: Paths,
    config: ExperimentConfig,
    run_dir: Path,
    log: Log,
    *,
    parts: list[str] | None = None,
    trees: bool = True,
    quick: bool = False,
    again: bool = False,
) -> int:
    material = load_material(
        run_dir,
        pd.read_parquet(run_dir / "passes.parquet"),
        read_storms(run_dir / "storms.csv"),
        config,
        trees=trees,
        null_resamples=99 if quick else 999,
        refits=19 if quick else 99,
        simulations=100 if quick else 1_000,
        crossed=not quick,
        log=log,
    )
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    title = f"Secondary analyses of {run_dir.name}"
    if manifest.get("synthetic"):
        title = f"SYNTHETIC. {title}"
    elif run_dir.name.startswith("kesif"):
        title = f"EXPLORATORY. {title}"
    state = run_extended(run_dir, material, parts=parts or list(PARTS), again=again, title=title)
    failed = [name for name, record in state.items() if not record.get("done")]
    log(f"ikincil rapor: {run_dir / 'genis/rapor.md'}")
    if failed:
        log(f"HATALI PARÇA: {', '.join(failed)} (genis/hata_*.txt)")
    return 1 if failed else 0


def draw(run_dir: Path, paths: Paths, log: Log) -> int:
    from polar_precursor.experiment.assets import write_assets
    from polar_precursor.experiment.figures import draw_all

    drawn, failed = draw_all(run_dir)
    written = write_assets(run_dir)
    log(f"{len(drawn)} şekil: {run_dir / 'sekiller'}; {len(written)} tablo: {run_dir / 'makale'}")
    if failed:
        log(f"HATALI ŞEKİL: {', '.join(failed)} (sekiller/hata_*.txt)")
    return 1 if failed else 0


def pack(run_dir: Path, paths: Paths, log: Log) -> Path:
    """Küçük dosyalar: raporlar, tablolar, şekiller, hazırlık notları ve günlük."""
    target = run_dir.parent / f"{run_dir.name}_paket.zip"
    small = {".csv", ".json", ".md", ".txt", ".png", ".pdf", ".tex"}
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(run_dir.rglob("*")):
            if path.is_file() and path.suffix in small:
                archive.write(path, f"{run_dir.name}/{path.relative_to(run_dir).as_posix()}")
        for path in sorted(paths.work.glob("*")):
            if path.is_file() and path.suffix in small:
                archive.write(path, f"ana/{path.name}")
    log(f"paket: {target} ({target.stat().st_size / 1e6:.1f} MB)")
    return target


def made_from(
    run_dir: Path, paths: Paths, config: ExperimentConfig, *, table: str = "design.parquet"
) -> bool:
    """Koşu bugünkü tasarım tablosundan ve bugünkü ayarlarla mı çıkmış?"""
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    if not paths.prepared(table).exists():
        return False
    design = sha256_file(paths.prepared(table))
    return (
        manifest["config_digest"] == config.digest()
        and design in manifest["data_files_sha256"].values()
    )


def everything(
    paths: Paths,
    config: ExperimentConfig,
    pilot: Path,
    log: Log,
    *,
    magnetic: str,
    with_dtm: bool,
    trees: bool,
    quick: bool,
) -> int:
    """Etiket istemeyen bütün adımlar; bitmiş ve girdisi değişmemiş olan atlanır."""
    status(paths, config, magnetic)
    if not is_current(paths, config):
        code = prepare_all(paths, config, log, magnetic=magnetic, with_dtm=with_dtm)
        if code:
            return code
    show_pool(paths, config)
    done = [
        folder
        for folder in run_folders(paths)
        if folder.name.startswith("kesif") and made_from(folder, paths, config)
    ]
    run_dir = done[-1] if done else explore(paths, config, pilot, log)
    code = extend(paths, config, run_dir, log, trees=trees, quick=quick)
    code = draw(run_dir, paths, log) or code
    pack(run_dir, paths, log)
    if not blind_is_fresh(paths, config):
        settings = {"trees": trees, "quick": quick}
        code = blind_rehearsal(paths, config, pilot, log, magnetic=magnetic, **settings) or code
    print()
    preflight(paths, config, magnetic, pilot)
    return code


def twin_period(config: ExperimentConfig, first: int, years: int) -> ExperimentConfig:
    period = replace(
        config.storms, period_start=f"{first}-01-01", period_end=f"{first + years - 1}-12-31"
    )
    return replace(config, name="ikiz", storms=period)


def twin(
    root: Path,
    config: ExperimentConfig,
    *,
    gain: float,
    storms: int,
    trees: bool,
    years: int = 1,
    quick: bool = True,
) -> int:
    """Sentetik ham dosyalar yazar ve komutları gerçek veri gibi onların üstünde çalıştırır."""
    from polar_precursor.twin import PILOT_LIKE, write_twin

    paths = Paths(root)
    if paths.raw.exists() and not is_twin(paths):
        print(f"durdu: {paths.raw} var ama sentetik işareti yok; gerçek verinin üstüne yazılmaz.")
        return 1
    log = Log(paths)
    first = 2003 if years == 1 else 2002  # both satellites flew from 2002 to 2010
    world = replace(
        PILOT_LIKE,
        year=first,
        years=years,
        polar_gain=gain,
        n_storms=storms * years,
        chained=0.4,
    )
    config = twin_period(config, first, years)
    if not is_twin(paths):
        log(f"sentetik ham dosyalar yazılıyor: {root}")
        write_twin(root, world)
    if prepare_all(paths, config, log, magnetic="dipole"):
        return 1
    data = load_prepared(paths)
    pilot = paths.results / "pilot_sentetik"
    pilot.mkdir(parents=True, exist_ok=True)
    data.storms.to_csv(pilot / "storms.csv")
    clusters = sorted(data.design["group"].unique())[: max(12, len(data.storms) // 2)]
    pd.DataFrame({"cluster": clusters}).to_csv(pilot / "clusters.csv", index=False)
    show_pool(paths, config)
    explore(paths, config, pilot, log)
    run_dir = confirmatory(paths, config, pilot, log)
    code = extend(paths, config, run_dir, log, trees=trees, quick=quick)
    code = draw(run_dir, paths, log) or code
    pack(run_dir, paths, log)
    log(f"doğru yanıt: kutuptan ekvatora aktarım {gain:g} (0 ise H1b desteklenmemeli)")
    return code


# ------------------------------------------------------------------------- giriş


def parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = (
        "durum", "prova", "ikiz", "hazirla", "havuz", "korprova", "onkontrol", "kesif", "kos",
        "dis", "disprova", "genislet", "sekiller", "paket", "hepsi",
    )  # fmt: skip
    parser.add_argument("komut", choices=commands)
    parser.add_argument("kosu", nargs="?", type=Path, help="koşu klasörü (genislet/sekiller/paket)")
    parser.add_argument("--kok", type=Path, default=REPO, help="data/ ve results/ klasörünün kökü")
    parser.add_argument("--pilot", type=Path, help="pilotun sonuç klasörü")
    parser.add_argument("--tam", action="store_true", help="prova: gerçek boyutta")
    parser.add_argument("--bantlar", action="store_true", help="hazirla: başka enlem bantları")
    parser.add_argument("--dtm", action="store_true", help="hazirla: DTM2020 (swami paketi)")
    parser.add_argument("--yalniz", help=f"genislet: {','.join(PARTS)}")
    parser.add_argument("--agacsiz", action="store_true", help="genislet: gradient boosting yok")
    parser.add_argument("--hizli", action="store_true", help="genislet: az yineleme")
    parser.add_argument("--yeniden", action="store_true", help="genislet: biten parçaları da")
    parser.add_argument(
        "--sinyal", type=float, default=0.25, help="ikiz, kör provalar: kutuptan aktarılan pay"
    )
    parser.add_argument("--firtina", type=int, default=40, help="ikiz: yılda kaç fırtına")
    parser.add_argument("--yil", type=int, default=1, help="ikiz: kaç yıl (5: gerçek boyut)")
    return parser.parse_args(argv)


def run_command(args: argparse.Namespace, paths: Paths, config: ExperimentConfig) -> int:
    if args.komut == "ikiz":
        return twin(
            paths.root,
            config,
            gain=args.sinyal,
            storms=args.firtina,
            trees=not args.agacsiz,
            years=args.yil,
            quick=args.yil == 1 or args.hizli,
        )
    if is_twin(paths):
        truth = json.loads((paths.root / MARK).read_text(encoding="utf-8"))
        config = twin_period(config, truth["year"], truth.get("years", 1))
    magnetic = "dipole" if is_twin(paths) else "quasi-dipole"
    if args.komut == "durum":
        return status(paths, config, magnetic)
    if args.komut == "onkontrol":
        return preflight(paths, config, magnetic, args.pilot)
    log = Log(paths)
    log(f"{args.komut}: yapılandırma {config.name} {config.digest()[:12]}")
    needs_run = args.komut in ("genislet", "sekiller", "paket")
    if needs_run and (args.kosu is None or not (args.kosu / "predictions.parquet").exists()):
        found = "\n  ".join(str(f) for f in run_folders(paths)) or "(yok)"
        print(f"{args.komut} için bir koşu klasörü ver. Var olanlar:\n  {found}")
        return 2
    if args.komut in ("kesif", "hepsi") and args.pilot is None:
        print(f"{args.komut} için --pilot <pilot klasörü> gerekli")
        return 2
    trees = not args.agacsiz
    if args.komut in ("dis", "disprova"):
        return outside_command(args, paths, config, log, magnetic)
    if args.komut == "prova":
        rehearsal(paths, config, full=args.tam, log=log)
    elif args.komut == "hazirla":
        return prepare_all(
            paths,
            config,
            log,
            magnetic=magnetic,
            with_dtm=args.dtm,
            other_bands=args.bantlar,
        )
    elif args.komut == "havuz":
        return show_pool(paths, config)
    elif args.komut == "korprova":
        return blind_rehearsal(
            paths,
            config,
            args.pilot,
            log,
            magnetic=magnetic,
            gain=args.sinyal,
            trees=trees,
            quick=args.hizli,
        )
    elif args.komut == "kesif":
        explore(paths, config, args.pilot, log)
    elif args.komut == "kos":
        confirmatory(paths, config, args.pilot, log)
    elif args.komut == "genislet":
        parts = args.yalniz.split(",") if args.yalniz else None
        return extend(
            paths,
            config,
            args.kosu,
            log,
            parts=parts,
            trees=trees,
            quick=args.hizli,
            again=args.yeniden,
        )
    elif args.komut == "sekiller":
        return draw(args.kosu, paths, log)
    elif args.komut == "paket":
        pack(args.kosu, paths, log)
    else:
        return everything(
            paths,
            config,
            args.pilot,
            log,
            magnetic=magnetic,
            with_dtm=args.dtm,
            trees=trees,
            quick=args.hizli,
        )
    return 0


def main(argv: list[str]) -> int:
    """Beklenen bir engel tek satırla biter; beklenmeyen hata, izi günlüğe de yazılarak."""
    utf8_output()
    args = parse(argv)
    root = args.kok.resolve()
    paths = Paths(REPO / "results/ikiz" if args.komut == "ikiz" and root == REPO else root)
    try:
        return run_command(args, paths, load_config(CONFIG))
    except (NotRegistered, FileNotFoundError, UnreadableDay) as problem:
        Log(paths)(f"durdu: {problem}")
    except Exception:  # noqa: BLE001 - the trace belongs in the file that a user can send
        Log(paths)(f"HATA, {args.komut} yarım kaldı:\n{traceback.format_exc()}")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
