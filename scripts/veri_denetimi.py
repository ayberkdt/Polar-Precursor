"""Ham veriyi configs/veri_kaydi.toml ile karşılaştır: ne var, ne eksik, hangi sürüm.

    PYTHONPATH=src .venv/Scripts/python.exe scripts/veri_denetimi.py [--ozet] [--kok <klasör>]

Her kayıt için bulunan dosya sayısı, toplam boyut ve eksikse getirme komutu yazılır. --ozet ile
bütün dosyaların SHA-256 özeti results/ana/veri_ozeti.csv dosyasına yazılır; makalenin veri
bölümü ve tekrarı isteyen biri için hangi dosyalarla çalışıldığının tek kaydı budur.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from polar_precursor.experiment.inputs import Paths
from polar_precursor.experiment.report import utf8_output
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


def main(argv: list[str]) -> int:
    utf8_output()
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--ozet", action="store_true", help="SHA-256 özetlerini yaz")
    parser.add_argument("--kok", type=Path, default=REPO)
    args = parser.parse_args(argv)
    paths = Paths(args.kok.resolve())
    table, files = compare(registry(), paths.raw)
    print(table.to_string(index=False))
    if args.ozet:
        rows = [
            {
                "veri": name,
                "dosya": path.relative_to(paths.raw).as_posix(),
                "bayt": path.stat().st_size,
                "sha256": sha256_file(path),
            }
            for name, found in files.items()
            for path in found
        ]
        target = paths.prepared("veri_ozeti.csv")
        target.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(rows).to_csv(target, index=False)
        print(f"\n{len(rows)} dosyanın özeti: {target}")
    return 1 if (table["durum"] == "EKSİK").any() else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
