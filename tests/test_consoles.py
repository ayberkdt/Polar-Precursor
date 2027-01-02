"""Every script speaks to the consoles that Windows offers.

A pipe on a Turkish Windows takes cp1254 and on an English one cp1252, which has no dotless i. A
script that prints in the console's own encoding stops there with UnicodeEncodeError, after the
work and before the result.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("console", ["cp1254", "cp1252"])
@pytest.mark.parametrize(
    ("command", "code", "words"),
    [
        (["ana_analiz.py", "--help"], 0, "onkontrol"),
        (["ana_analiz.py", "durum", "--kok", "{tmp}"], 1, "zorunlu girdiler"),
        (["veri_denetimi.py", "--kok", "{tmp}"], 1, "EKSİK"),
        (["indir_champ_pencereleri.py", "--help"], 0, "Fırtına pencerelerini"),
        (["indir_dst.py"], 2, "Kyoto saatlik"),
        (["kor_dunyalar.py", "--help"], 0, "taşınmıyor"),
        (["mars_gecis.py", "--help"], 0, "geçişin yoğunluğu"),
        (["mars_gecis.py", "--veri", "{tmp}", "geometri"], 1, ""),
        (["olcum_erimi.py", "--help"], 0, "Ölçümün erimi"),
        (["hatlar.py"], 0, "Kutup öncüsü"),
        (["islevler.py"], 0, "defter tamam"),
        (["doi_denetimi.py", "--help"], 0, "künye"),
    ],
)
def test_a_pipe_in_the_encoding_of_the_console(tmp_path, console, command, code, words):
    environment = {
        **os.environ,
        "PYTHONPATH": str(ROOT / "src"),
        "PYTHONIOENCODING": console,
        "PYTHONUTF8": "0",
    }
    name, *options = [part.format(tmp=tmp_path) for part in command]
    done = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / name), *options],
        capture_output=True,
        env=environment,
        cwd=ROOT,
    )
    said = done.stdout.decode("utf-8")
    assert done.returncode == code, done.stderr.decode("utf-8", "replace")
    assert words in said and b"UnicodeEncodeError" not in done.stderr
