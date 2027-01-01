"""İşlev defteri: her açık işlevin sınıfı, dayanağı, sınaması ve parmak izi (science/functions.csv).

    python scripts/islevler.py             # denetle; sorun varsa yazar ve 1 ile biter
    python scripts/islevler.py yaz         # yeni işlevleri "?" sınıfıyla ekler, gidenleri siler
    python scripts/islevler.py onayla AD   # formül kaynağıyla yeniden karşılaştırıldıktan sonra
    python scripts/islevler.py tablo       # science/FUNCTIONS.md dosyasını yeniler

Sınıflar
    published  yayımlanmış bir formülü, yöntemi ya da modeli izler; dayanak: REF-… numaraları
    data       yayımlanmış bir veri ürününü okur ya da onun tanımını uygular; dayanak: REF-…
    own        bu projenin kendi tanımı; dayanak: yazıldığı plan ya da protokol dosyası
    elementary kaynak gerektirmeyen matematik ya da geometri; dayanak: ne olduğu
    plumbing   kendi formülü olmayan iş: tablo, dosya, denetim, çağrı; dayanak: gerekçe

Kural: kaynak, işlevin yanında durur (yeni paketlerde @source, eskilerde science/sources/). Defter
yalnız hangi sınıfta olduğunu söyler; ikisi uyuşmazsa denetim düşer. ``published`` işlevin parmak
izi, kaynağıyla karşılaştırıldığı günkü kodunundur: kod değişince karşılaştırma düşer, ``onayla``
ile yenilenene kadar denetim geçmez.
"""

from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import io
import json
import re
import sys
import tokenize
from collections.abc import Iterator
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "science/functions.csv"
REFERENCES = ROOT / "science/references.json"
SIDECARS = ROOT / "science/sources"
COLUMNS = ("function", "class", "basis", "digest")
CLASSES = ("published", "data", "own", "elementary", "plumbing")
REF = re.compile(r"REF-[A-Z0-9]+(?:-[A-Z0-9]+)*")


@dataclass(frozen=True, slots=True)
class Function:
    """Bir açık işlev ya da yöntem, kaynağından okunduğu gibi."""

    name: str  # paket.modül[.Sınıf].ad
    path: Path
    line: int
    summary: str
    digest: str
    references: tuple[str, ...]  # @source kayıtlarındaki REF numaraları
    calls: frozenset[str]  # içinde adı geçen her şey


def _digest(source: str, node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    """Yorumlar, belge metni, süsleyiciler ve boşluklar dışında kalan kodun özeti."""
    lines = source.splitlines(keepends=True)[node.lineno - 1 : node.end_lineno]
    text = "".join(lines)
    if ast.get_docstring(node) is not None:
        first = node.body[0]
        last = first.end_lineno or first.lineno
        skip = range(first.lineno - node.lineno, last - node.lineno + 1)
        text = "".join(line for k, line in enumerate(lines) if k not in skip)
    kept = []
    try:
        for token in tokenize.generate_tokens(io.StringIO(text).readline):
            if token.type not in (
                tokenize.COMMENT,
                tokenize.NL,
                tokenize.NEWLINE,
                tokenize.INDENT,
                tokenize.DEDENT,
            ):
                kept.append(token.string)
    except (tokenize.TokenError, IndentationError):
        kept = text.split()
    return hashlib.sha256("".join("".join(kept).split()).encode()).hexdigest()[:16]


def _sources(node: ast.FunctionDef | ast.AsyncFunctionDef) -> tuple[str, ...]:
    found = []
    for decorator in node.decorator_list:
        if isinstance(decorator, ast.Call) and getattr(decorator.func, "id", "") == "source":
            found += [a.value for a in decorator.args if isinstance(a, ast.Constant)]
    return tuple(str(f) for f in found)


def _names(node: ast.AST) -> frozenset[str]:
    names = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}
    return frozenset(names | {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)})


def functions(root: Path = ROOT) -> Iterator[Function]:
    """``src`` altındaki bütün açık işlevler ve açık sınıfların açık yöntemleri, ad sırasında."""
    for path in sorted((root / "src").rglob("*.py")):
        if path.name.startswith("_") and path.name != "__init__.py":
            continue
        source = path.read_text(encoding="utf-8")
        parts = path.relative_to(root / "src").with_suffix("").parts
        module = ".".join(p for p in parts if p != "__init__")
        for top in ast.parse(source).body:
            inside = [(top, "")]
            if isinstance(top, ast.ClassDef) and not top.name.startswith("_"):
                inside = [(node, f"{top.name}.") for node in top.body]
            for node, owner in inside:
                if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                    continue
                if node.name.startswith("_"):
                    continue
                yield Function(
                    name=f"{module}.{owner}{node.name}",
                    path=path.relative_to(root),
                    line=node.lineno,
                    summary=(ast.get_docstring(node) or "").strip().split("\n")[0],
                    digest=_digest(source, node),
                    references=_sources(node),
                    calls=_names(node),
                )


def sidecar_sources(folder: Path = SIDECARS) -> dict[str, tuple[str, ...]]:
    """İşlev -> REF numaraları, kodun yanına yazılmamış kaynaklar için."""
    found: dict[str, tuple[str, ...]] = {}
    for path in sorted(folder.glob("*.method.json")):
        entry = json.loads(path.read_text(encoding="utf-8"))
        refs = tuple(c["reference_id"] for c in entry["citations"])
        for implementation in entry["implementations"]:
            found[implementation["symbol"]] = found.get(implementation["symbol"], ()) + refs
    return found


def read_ledger(path: Path = LEDGER) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return {row["function"]: row for row in csv.DictReader(handle)}


def write_ledger(rows: dict[str, dict[str, str]], path: Path = LEDGER) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows[name] for name in sorted(rows))


@lru_cache(maxsize=1)
def reached(root: Path = ROOT) -> frozenset[str]:
    """Testlerden adla varılan işlevler. Aynı adlı iki işlevi ayırmaz, bu yüzden fazla sayabilir."""
    every = list(functions(root))
    by_short: dict[str, list[Function]] = {}
    for f in every:
        by_short.setdefault(f.name.rsplit(".", 1)[-1], []).append(f)
    leads_to: dict[str, set[str]] = {}
    for path in (root / "src").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef | ast.ClassDef):
                leads_to.setdefault(node.name, set()).update(_names(node))
        for node in tree.body:  # tables of functions, such as the parts of a report
            if isinstance(node, ast.Assign | ast.AnnAssign) and node.value is not None:
                for target in node.targets if isinstance(node, ast.Assign) else [node.target]:
                    if isinstance(target, ast.Name):
                        leads_to.setdefault(target.id, set()).update(_names(node.value))
    waiting: list[str] = []
    for folder in ("tests", "scripts"):
        for path in (root / folder).glob("*.py"):
            if folder == "scripts" and path.name != "ana_analiz.py":
                continue  # tests/test_chain.py ana betiğin her komutunu koşar
            waiting += _names(ast.parse(path.read_text(encoding="utf-8")))
    seen: set[str] = set()
    while waiting:
        name = waiting.pop()
        if name in seen:
            continue
        seen.add(name)
        waiting += leads_to.get(name, ())
    return frozenset(f.name for short in seen for f in by_short.get(short, ()))


def problems(root: Path = ROOT) -> list[str]:
    """Defterin, kodun ve kaynak deposunun uyuşmadığı her yer, birer cümleyle."""
    known = {r["reference_id"] for r in json.loads(REFERENCES.read_text(encoding="utf-8"))}
    rows, beside = read_ledger(), sidecar_sources()
    now = {f.name: f for f in functions(root)}
    found = [f"{name}: defterde var, kodda yok" for name in sorted(rows.keys() - now.keys())]
    gone = sorted(beside.keys() - now.keys())
    found += [f"{name}: kaynak dosyası var, kodda yok" for name in gone]
    for name, f in now.items():
        row = rows.get(name)
        if row is None or row["class"] not in CLASSES:
            found.append(f"{name}: sınıfı yok ({f.path}:{f.line}); science/functions.csv")
            continue
        kind, basis = row["class"], row["basis"].strip()
        cited = {*f.references, *beside.get(name, ())}
        if unknown := sorted(cited - known):
            found.append(f"{name}: kaynak deposunda olmayan {', '.join(unknown)}")
        if not basis:
            found.append(f"{name}: dayanağı boş")
        if kind in ("published", "data"):
            if set(REF.findall(basis)) != cited:
                found.append(f"{name}: defterdeki kaynak yanındakiyle aynı değil ({sorted(cited)})")
            if not cited:
                found.append(f"{name}: {kind} ama kaynağı yok")
        elif kind == "own" and not (root / basis.split("#")[0].split(",")[0].strip()).exists():
            found.append(f"{name}: dayanak dosyası yok: {basis}")
        if kind == "published" and row["digest"] != f.digest:
            found.append(
                f"{name}: kodu, kaynağıyla karşılaştırıldıktan sonra değişti; yeniden "
                f"karşılaştırın, sonra `python scripts/islevler.py onayla {name}`"
            )
        if kind != "plumbing" and name not in reached(root):
            found.append(f"{name}: hiçbir test adını anmıyor")
    return found


def update() -> int:
    """Yeni işlevler "?" ile girer: sınıfı elle yazılana kadar denetim geçmez."""
    rows = read_ledger() if LEDGER.exists() else {}
    now = {f.name: f for f in functions()}
    for name in rows.keys() - now.keys():
        del rows[name]
    for name, f in now.items():
        if name not in rows:
            refs = " ".join(dict.fromkeys([*f.references, *sidecar_sources().get(name, ())]))
            rows[name] = {
                "function": name,
                "class": "published" if refs else "?",
                "basis": refs,
                "digest": f.digest if refs else "",
            }
            print(f"eklendi: {name}")
    write_ledger(rows)
    return 0


def approve(name: str) -> int:
    rows = read_ledger()
    now = {f.name: f for f in functions()}
    if name not in rows or name not in now:
        raise SystemExit(f"{name}: defterde ya da kodda yok")
    rows[name]["digest"] = now[name].digest
    write_ledger(rows)
    return 0


def table() -> str:
    """Defterin okunur hali: paketlere göre, yalnız formülü olan işlevler."""
    rows, now = read_ledger(), {f.name: f for f in functions()}
    counts = {kind: sum(r["class"] == kind for r in rows.values()) for kind in CLASSES}
    named = {"published": "yayımlanmış", "data": "veri tanımı", "own": "projenin tanımı"}
    lines = [
        "# İşlevler ve dayanakları",
        "",
        "Bu dosya `python scripts/islevler.py tablo` ile yazılır; elle değiştirilmez. Kaynakların "
        "künyesi `references.json`, her kaynağın nereye kadar okunduğu `sources/` ya da işlevin "
        "yanındaki `@source` içindedir.",
        "",
        f"{len(rows)} açık işlev: {counts['published']} yayımlanmış bir kaynağı izliyor, "
        f"{counts['data']} bir veri ürününün tanımını uyguluyor, {counts['own']} projenin kendi "
        f"tanımı, {counts['elementary']} kaynak gerektirmeyen matematik, {counts['plumbing']} "
        "formülsüz iş (aşağıda listelenmez).",
    ]
    package = ""
    for name in sorted(rows):
        row = rows[name]
        if row["class"] not in named:
            continue
        if name.split(".")[0] != package:
            package = name.split(".")[0]
            lines += ["", f"## {package}", "", "| İşlev | Ne yapar | Sınıf | Dayanak |"]
            lines += ["| --- | --- | --- | --- |"]
        f = now[name]
        link = f"[`{name.removeprefix(package + '.')}`](../{f.path.as_posix()})"
        summary = f.summary.replace("|", "\\|")
        lines.append(f"| {link} | {summary} | {named[row['class']]} | {row['basis']} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("komut", nargs="?", default="denetle")
    parser.add_argument("ad", nargs="?")
    args = parser.parse_args(argv)
    if args.komut == "yaz":
        return update()
    if args.komut == "onayla":
        return approve(args.ad or "")
    if args.komut == "tablo":
        (ROOT / "science/FUNCTIONS.md").write_text(table(), encoding="utf-8")
        return 0
    found = problems()
    print("\n".join(found) or f"defter tamam: {len(read_ledger())} işlev")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
