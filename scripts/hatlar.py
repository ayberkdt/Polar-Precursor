"""Araştırma hatları: research/*/line.toml dosyalarını okur, kapıları denetler, tabloyu yazar.

    python scripts/hatlar.py          # tablo ve eksikler
    python scripts/hatlar.py yaz      # research/README.md içindeki tabloyu yeniler

Kapıların sırası önemlidir: provası geçmeyen hat kaydedilemez, kaydedilmeyen hattın sonucu olmaz.
"""

from __future__ import annotations

import sys
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover
    import tomli as tomllib

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research"
GATES = {
    "prior_art": "Önceki işler",
    "data": "Veri",
    "rehearsal": "Prova",
    "registration": "Kayıt",
    "result": "Sonuç",
}
STATES = {"open": "açık", "partly": "yarım", "passed": "geçti"}
DOCUMENTS = ("README.md", "PRIOR_ART.md", "PROTOCOL.md", "RESULTS.md")
BEGIN, END = "<!-- hatlar: başı -->", "<!-- hatlar: sonu -->"


def read_lines(folder: Path = RESEARCH) -> dict[str, dict]:
    """Klasör adı -> hat, klasör adının sırasında."""
    found = {}
    for path in sorted(folder.glob("*/line.toml")):
        with path.open("rb") as handle:
            found[path.parent.name] = tomllib.load(handle)
    return found


def problems(lines: dict[str, dict], folder: Path = RESEARCH) -> list[str]:
    """Eksik belge, bilinmeyen kapı, sırası bozuk kapı, gerekçesiz hat."""
    found = []
    for name, line in lines.items():
        found += [f"{name}: {d} yok" for d in DOCUMENTS if not (folder / name / d).exists()]
        gates = line.get("gates", {})
        if tuple(gates) != tuple(GATES) or not set(gates.values()) <= set(STATES):
            found.append(f"{name}: kapılar {list(GATES)} ve değerleri {list(STATES)} olmalı")
            continue
        if gates["registration"] == "passed" and gates["rehearsal"] != "passed":
            found.append(f"{name}: provası geçmeden kaydedilmiş")
        if gates["result"] == "passed" and gates["registration"] != "passed":
            found.append(f"{name}: kaydedilmeden sonuç yazılmış")
        if not line.get("refutes"):
            found.append(f"{name}: hangi sonucun hattı düşüreceği yazılmamış")
        if not {"what", "until"} <= line.get("closed", {}).keys():
            found.append(f"{name}: neyin ne zamana kadar kapalı olduğu yazılmamış")
        found += [
            f"{name}: {p} paketi yok"
            for p in line["packages"]
            if not (folder.parent / "src" / p / "__init__.py").exists()
        ]
        if not (folder.parent / line["script"]).exists():
            found.append(f"{name}: {line['script']} yok")
    return found


def table(lines: dict[str, dict]) -> str:
    """Her hat bir satır, her kapı bir sütun."""
    rows = [
        "| Hat | Soru | " + " | ".join(GATES.values()) + " | Sıradaki adım |",
        "| --- | --- |" + " --- |" * (len(GATES) + 1),
    ]
    for name, line in lines.items():
        states = [STATES[line["gates"][g]] for g in GATES]
        link = f"[{line['title']}]({name}/README.md)"
        rows.append(f"| {link} | {line['question']} | {' | '.join(states)} | {line['next']} |")
    return "\n".join(rows)


def written(text: str, lines: dict[str, dict]) -> str:
    """README metni, iki işaretin arası yenilenmiş."""
    head, rest = text.split(BEGIN, 1)
    _, tail = rest.split(END, 1)
    return f"{head}{BEGIN}\n{table(lines)}\n{END}{tail}"


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    arguments = sys.argv[1:] if argv is None else argv
    lines = read_lines()
    if arguments[:1] == ["yaz"]:
        path = RESEARCH / "README.md"
        path.write_text(written(path.read_text(encoding="utf-8"), lines), encoding="utf-8")
    print(table(lines))
    found = problems(lines)
    print("\n" + ("\n".join(found) or "eksik yok"))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
