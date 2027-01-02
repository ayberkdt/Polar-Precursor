"""DOI taramasının yanıtını okur: düzeltilecek künye var mı, yoksa katalog mu yanlış?

    ykn refs verify --online --cache .refs --json > refs.json
    python scripts/doi_denetimi.py refs.json

Tarama her DOI'yi Crossref ve DataCite'ta arar. Uyuşmazlık çoğu kez bizim künyemizin hatasıdır ve
``science/references.json`` düzeltilir. Kataloğun kendisi yanlış ya da eksikse kayıt ona uydurulmaz:
``science/doi_istisnalari.json`` içine, taramanın söylediği (``says``) ve gerekçesi yazılır.

İstisna yalnız yazılı olan yanıt için geçerlidir. Aynı kayıt başka bir şey söylerse, listede
olmayan bir kayıt uyuşmazsa ya da katalog yanıt vermezse denetim 1 ile biter.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCES = ROOT / "science/references.json"
EXCEPTIONS = ROOT / "science/doi_istisnalari.json"
SETTLED = ("confirmed", "skipped")


def judged(results: list[dict], exceptions: list[dict], names: set[str]) -> tuple[list, list]:
    """(koşuyu düşürenler, yalnız bilinsin diye yazılanlar); ``names`` depodaki kayıtlardır."""
    known = {entry["reference_id"]: entry for entry in exceptions}
    missing = names - {result["reference_id"] for result in results}
    wrong = [f"{name}: taramada yok" for name in sorted(missing)]
    notes = []
    for result in results:
        name, status = result["reference_id"], result["status"]
        entry = known.pop(name, None)
        if status in SETTLED:
            if entry:
                notes.append(f"{name}: artık uyuşuyor ({status}), istisnası silinebilir")
            continue
        says = result["mismatches"] or [result["message"]]
        now = {"doi": result["doi"], "status": status, "says": says}
        if status == "unavailable":
            wrong.append(f"{name}: katalog yanıt vermedi, koşuyu yineleyin: {'; '.join(says)}")
        elif entry and now == {key: entry[key] for key in now}:
            notes.append(f"{name}: istisna. {entry['why']}")
        else:
            changed = "istisnası var ama yanıt değişmiş: " if entry else ""
            wrong.append(f"{name}: {changed}{status}: {'; '.join(says)}")
    wrong += [f"{name}: istisnası var, kaydı yok" for name in sorted(known)]
    return wrong, notes


def announce(wrong: list[str]) -> None:
    """GitHub'da her satır koşunun sayfasında görünür; günlük yalnız oturum açana açıktır."""
    if os.environ.get("GITHUB_ACTIONS") == "true":
        for line in wrong:
            text = line.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
            print(f"::error title=DOI::{text}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("yanit", type=Path, help="ykn refs verify --json çıktısı")
    answer = json.loads(parser.parse_args(argv).yanit.read_text(encoding="utf-8"))
    if "results" not in answer:
        wrong = [f"tarama koşmadı: {json.dumps(answer, ensure_ascii=False)}"]
        print(wrong[0])
        announce(wrong)
        return 1
    results = answer["results"]
    names = {r["reference_id"] for r in json.loads(REFERENCES.read_text(encoding="utf-8"))}
    wrong, notes = judged(results, json.loads(EXCEPTIONS.read_text(encoding="utf-8")), names)
    counts = {s: sum(r["status"] == s for r in results) for s in SETTLED}
    print(f"{len(results)} kayıt: {counts['confirmed']} doğrulandı, {counts['skipped']} DOI'siz")
    for title, lines in (("Düzeltilecek", wrong), ("Bilinen", notes)):
        if lines:
            print(f"\n{title} ({len(lines)}):\n" + "\n".join(f"- {line}" for line in lines))
    announce(wrong)
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
