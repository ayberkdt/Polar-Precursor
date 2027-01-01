"""Mars'ın mevsimi ve uzaklığı, ikinci yoldan: ERFA'nın gezegen kuramı ve Mars'ın dönme ekseni.

    python mars_saati_erfa_2027-01-01.py > tests/fixtures/mars_sun_erfa.csv     # pip install pyerfa

Konum erfa.plan94'ten (Simon ve ark. 1994), eksen IAU'nun doğrusal terimlerinden gelir. Mevsim,
Mars'tan Güneş'e giden yönün yörünge düzlemindeki açısıdır; sıfırı, Güneş'in ekvatoru güneyden
kuzeye geçtiği yöndür. Kitaplıktaki kod bu hesabın hiçbir parçasını kullanmaz.
"""

import erfa
import numpy as np


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


utc = np.arange("1996-01-01", "2030-01-01", 173, dtype="datetime64[D]").astype("datetime64[ms]")
utc = utc + (np.arange(len(utc)) * 7919 % 1440).astype("timedelta64[m]")
days = (utc - np.datetime64("2000-01-01T12:00")) / np.timedelta64(1, "D")
u1, u2 = np.full(len(days), 2451545.0), days
t1, t2 = erfa.taitt(*erfa.utctai(u1, u2))
pv = erfa.plan94(t1, t2, 4)
r, v = pv["p"], pv["v"]
t = ((t1 - 2451545.0) + t2) / 36525.0
ra, dec = np.radians(317.68143 - 0.1061 * t), np.radians(52.88650 - 0.0609 * t)
pole = np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], axis=-1)
orbit = unit(np.cross(r, v))
x = unit(np.cross(pole, orbit))
y = np.cross(orbit, x)
sun = unit(-r)
ls = np.degrees(np.arctan2((sun * y).sum(-1), (sun * x).sum(-1))) % 360.0
print("time_utc,ls_deg,distance_au")
for when, a, d in zip(utc, ls, np.linalg.norm(r, axis=-1), strict=True):
    print(f"{np.datetime_as_string(when, unit='m')}Z,{a:.5f},{d:.7f}")
