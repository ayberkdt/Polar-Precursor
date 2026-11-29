"""Birincil havuz büyüklüğü, ön kayıt seçeneklerine göre (kapsam CSVlerinden; 30 Kas 2026).

.venv/Scripts/python.exe scripts/havuz_senaryolari.py
"""

import pandas as pd

D = str(__import__("pathlib").Path(__file__).resolve().parents[1] / "results/kapsam_20261006")
parts = [pd.read_csv(f"{D}\\coverage_{s}.csv", parse_dates=["start"]) for s in ("CHAMP", "GRACE-A")]
t = pd.concat(parts, ignore_index=True)
pc = (
    t.groupby(["satellite", "block", "group"])
    .agg(
        cls=("cluster_intensity", "first"),
        start=("start", "min"),
        found=("days_found", "sum"),
        need=("days_needed", "sum"),
        rows=("design_rows", "sum"),
    )
    .reset_index()
)
pc["frac"] = pc["found"] / pc["need"]
pc["year"] = pc["start"].dt.year
ORDER = ["weak", "moderate", "strong", "severe", "extreme"]


def pool(min_cls, start="2001-05-01", drop_grace_0709=True, thr=0.7):
    x = pc[pc["cls"].isin(ORDER[ORDER.index(min_cls) :])]
    x = x[x["start"] >= pd.Timestamp(start, tz="UTC")]
    x = x[x["rows"] > 0]
    if drop_grace_0709:
        x = x[~((x["satellite"] == "GRACE-A") & x["year"].between(2007, 2009))]
    x = x[x["frac"] >= thr]
    clusters = x.groupby(["block", "group"]).agg(
        cls=("cls", "first"), n_sat=("satellite", "nunique"), rows=("rows", "sum")
    )
    by_block = clusters.reset_index().groupby("block").size().to_dict()
    by_cls = clusters["cls"].value_counts().reindex(ORDER).dropna().astype(int).to_dict()
    return (
        len(clusters),
        int((clusters["n_sat"] == 2).sum()),
        int(clusters["rows"].sum()),
        by_block,
        by_cls,
    )


print("senaryo | kume | iki uydu | satir | blok | sinif")
for label, kw in [
    (
        "orta+, esik yok, GRACE 07-09 dahil, Oca 2001 dahil",
        dict(min_cls="moderate", start="2001-01-01", drop_grace_0709=False, thr=0.0),
    ),
    (
        "orta+, esik yok, GRACE 07-09 dahil",
        dict(min_cls="moderate", drop_grace_0709=False, thr=0.0),
    ),
    ("orta+, esik yok, GRACE 07-09 haric", dict(min_cls="moderate", thr=0.0)),
    ("orta+, %50, GRACE 07-09 haric", dict(min_cls="moderate", thr=0.5)),
    ("orta+, %70, GRACE 07-09 haric (oneri)", dict(min_cls="moderate", thr=0.7)),
    ("orta+, %90, GRACE 07-09 haric", dict(min_cls="moderate", thr=0.9)),
    ("guclu+, %70, GRACE 07-09 haric", dict(min_cls="strong", thr=0.7)),
    ("hepsi, %70, GRACE 07-09 haric", dict(min_cls="weak", thr=0.7)),
]:
    n, two, rows, blk, cls = pool(**kw)
    print(f"{label} | {n} | {two} | {rows} | {blk} | {cls}")
