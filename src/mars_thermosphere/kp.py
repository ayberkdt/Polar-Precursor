"""MAVEN's in-situ key parameters, as NASA's CDAWeb serves them over HAPI.

Dataset ``MVN_INSITU_KP-4SEC``: one line every four seconds below 500 km (every eight above), with
the number densities of NGIMS, the ultraviolet light of EUVM and the place of the spacecraft,
from October 2014 to December 2025. The server's ``info`` document names the columns; they are
looked up there by pattern, so a name that changes stops the reader instead of shifting a column.

What is not a measurement is removed here, by the rules in the description of the archive: a
density with precision -1 is an upper limit, quality ``UR`` is unreliable, ``OV`` and ``OU`` are
outbound; light counts only with quality 0.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from urllib.parse import urlencode

import numpy as np
import pandas as pd

from mars_thermosphere.passes import GASES
from measurement_value._scimeta import infrastructure, source
from space_environment.io.hapi import HapiInfo, read_hapi_csv, read_hapi_info

SERVER = "https://cdaweb.gsfc.nasa.gov/hapi"
DATASET = "MVN_INSITU_KP-4SEC"

#: Our name -> patterns of the archive's name, the first that fits exactly one column wins.
_NEEDED: dict[str, tuple[str, ...]] = {
    "altitude_km": (r"spacecraft_altitude.*a[er]r?e?oid", r"spacecraft_altitude", r"altitude"),
    "latitude_deg": (r"spacecraft_latitude_geo$", r"latitude.*geo|geo.*latitude"),
    "longitude_deg": (r"spacecraft_longitude_geo$", r"longitude.*geo|geo.*longitude"),
    **{gas: (rf"ngims_{gas}_density$",) for gas in GASES},
}
_WELCOME: dict[str, tuple[str, ...]] = {
    **{f"{gas}_precision": (rf"ngims_{gas}_density_precision$",) for gas in GASES},
    **{f"{gas}_quality": (rf"ngims_{gas}_density_data_quality$",) for gas in GASES},
    "euv_01_7": (r"euv_irradiance_pt1_7$",),
    "euv_17_22": (r"euv_irradiance_17_22$",),
    "euv_lyman": (r"euv_irradiance_lyman_alpha$",),
    "euv_01_7_quality": (r"euv_irradiance_pt1_7_data_quality$",),
    "euv_17_22_quality": (r"euv_irradiance_17_22_data_quality$",),
    "euv_lyman_quality": (r"euv_irradiance_lyman_alpha_data_quality$",),
}
LIGHT = ("euv_01_7", "euv_17_22", "euv_lyman")


@infrastructure("finds columns by name")
def find_columns(names: Sequence[str]) -> dict[str, str]:
    """Our name -> the archive's name. A column that is needed and not found is an error."""
    found: dict[str, str] = {}
    for wanted, needed in (*((k, True) for k in _NEEDED), *((k, False) for k in _WELCOME)):
        for pattern in (_NEEDED if needed else _WELCOME)[wanted]:
            fits = [name for name in names if re.search(pattern, name, flags=re.IGNORECASE)]
            if len(fits) == 1:
                found[wanted] = fits[0]
                break
        else:
            if needed:
                raise ValueError(f"no single column of the archive is the {wanted}: {list(names)}")
    return found


@infrastructure("writes the address of a request")
def request_url(columns: Mapping[str, str], info: HapiInfo, start: str, stop: str) -> str:
    """Address of the CSV with these columns, in the order of the archive as HAPI demands."""
    order = [parameter.name for parameter in info.parameters]
    asked = sorted(set(columns.values()), key=order.index)
    query = {
        "id": DATASET,
        "parameters": ",".join(asked),
        "time.min": start,
        "time.max": stop,
    }
    return f"{SERVER}/data?{urlencode(query, safe=',:')}"


@infrastructure("keeps the parameters that were asked for")
def narrowed(info: HapiInfo, columns: Mapping[str, str]) -> HapiInfo:
    """The ``info`` of a request that named its parameters: time and those, in order."""
    keep = set(columns.values())
    parameters = (info.parameters[0], *(p for p in info.parameters[1:] if p.name in keep))
    return HapiInfo(
        parameters, info.cadence, info.time_stamp_location, info.dataset_id, info.source
    )


@source(
    "REF-MAVEN-KP-ARCHIVE",
    where="meaning of precision -1 and of the quality marks, header of the v26_r01 tables",
    review="locator_checked",
    relation="background",
    note="read in extracts of the header; the full interface document was not opened",
)
def read_kp(csv_path: str | Path, info: HapiInfo | str | Path) -> pd.DataFrame:
    """Records under our column names, without values that are no measurements."""
    if not isinstance(info, HapiInfo):
        info = read_hapi_info(info)
    columns = find_columns(info.column_names)
    frame = read_hapi_csv(csv_path, info, rename={theirs: ours for ours, theirs in columns.items()})
    out = frame[[name for name in frame.columns if name in columns]].copy()
    for name in out.columns:
        if not name.endswith("_quality"):
            values = pd.to_numeric(out[name], errors="coerce").astype(np.float64)
            out[name] = values.mask(values <= -1e30)
    for gas in GASES:
        bad = np.zeros(len(out), dtype=bool)
        if f"{gas}_precision" in out:
            bad |= (out[f"{gas}_precision"] == -1.0).to_numpy()
        if f"{gas}_quality" in out:
            mark = out[f"{gas}_quality"].astype(str).str.strip().str.upper()
            bad |= mark.isin(["UR", "OV", "OU", "NOV", "NOU"]).to_numpy()
        out[gas] = out[gas].mask(bad | (out[gas] <= 0.0).to_numpy())
    for light in LIGHT:
        if light in out and f"{light}_quality" in out:
            good = pd.to_numeric(out[f"{light}_quality"], errors="coerce") == 0.0
            out[light] = out[light].where(good)
    out["longitude_deg"] = out["longitude_deg"] % 360.0
    drop = [c for c in out.columns if c.endswith(("_precision", "_quality"))]
    return out.drop(columns=drop)


__all__ = ["DATASET", "LIGHT", "SERVER", "find_columns", "narrowed", "read_kp", "request_url"]
