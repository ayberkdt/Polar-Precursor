"""Kovaryansın biçimi nasıl seçildi: açık 30 fırtınada üç biçim ve iki çerçeve (PROTOCOL.md).

PYTHONPATH=src:scripts python <bu dosya> <data/ klasörünü tutan kök>

Yalnız scripts/olcum_erimi.py'nin okuduğu açık fırtınaları ve yalnız CHAMP'i okur. Log
olabilirlikler aynı ölçümler içindir ve karşılaştırılabilir; bir sayı fazla bilen biçimin en az iki
puan önde olması beklenir.
"""

import sys
from dataclasses import asdict, replace
from pathlib import Path

from olcum_erimi import START, model_of, open_events

from measurement_reach.covariance import NAMES
from measurement_reach.fit import fit_reach
from polar_precursor.experiment.inputs import Paths

paths = Paths(Path(sys.argv[1]))
model = model_of("msis", paths)
constant = replace(START, hours_everywhere=1e6)  # olay boyunca değişmeyen küre
steady = tuple(n for n in NAMES if n != "hours_everywhere")
forms = {
    "sabit küre + sönen bölge": ("gunes", replace(constant, pattern=0.0), "pattern"),
    "sabit küre + sönen bölge + desen": ("gunes", constant, None),
    "sönen küre + sönen bölge + desen": ("gunes", START, None),
    "aynısı, yere bağlı çerçevede": ("yer", START, None),
}
print("biçim | sayı | log olabilirlik | bulunan")
for name, (frame, start, without) in forms.items():
    kinds, _, _ = open_events(paths, model, 90.0, frame)
    events = [e for group in kinds.values() for e in group]
    free = [n for n in (NAMES if start is START else steady) if n != without]
    fitted = fit_reach(events, start, free=free)
    found = ", ".join(f"{k} {v:.4g}" for k, v in asdict(fitted.reach).items())
    print(f"{name} | {len(free)} | {fitted.log_likelihood:.1f} | {found}", flush=True)
