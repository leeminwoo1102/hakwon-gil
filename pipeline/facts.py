#!/usr/bin/env python3
"""work/routes.json + inputs -> work/facts.json : what the joined data shows, with its denominators.

Compares the door-front risk of the academies the AI services named with every academy of the same
class in the same region of the public store register, and summarises the walks from school gates.
"""
import json, gzip, csv, pathlib, collections, unicodedata, sys, os
import numpy as np
from pyproj import Transformer
sys.path.insert(0, os.path.dirname(__file__))
from routes import Cells
from geocode import SUB

ROOT = pathlib.Path(__file__).resolve().parent.parent
T = Transformer.from_crs(4326, 5179, always_xy=True)


def door_levels(cells, x, y):
    x = np.asarray(x); y = np.asarray(y)
    gx = np.floor(x / 50); gy = np.floor(y / 50)
    best = np.zeros(len(x), dtype=np.uint8)
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            cx = (gx + dx) * 50 + 25; cy = (gy + dy) * 50 + 25
            ok = np.hypot(cx - x, cy - y) <= 75
            lv = cells.level_at(cx, cy)
            best = np.maximum(best, np.where(ok, lv, 0).astype(np.uint8))
    return best


def share(a, n):
    return round(100.0 * a / n, 1) if n else None


def main():
    cells = Cells()
    snap = json.load(open(ROOT / "work/snapshot.json", encoding="utf-8"))
    R = json.load(open(ROOT / "work/routes.json", encoding="utf-8"))
    rows = []
    with gzip.open(ROOT / "inputs/stores_edu.csv.gz", "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            try:
                rows.append((unicodedata.normalize("NFC", r["sido"]), unicodedata.normalize("NFC", r["sigungu"]),
                             unicodedata.normalize("NFC", r["sub"]), float(r["lon"]), float(r["lat"])))
            except ValueError:
                pass
    lon = np.array([r[3] for r in rows]); lat = np.array([r[4] for r in rows])
    x, y = T.transform(lon, lat)
    lv = door_levels(cells, x, y)
    sido = np.array([r[0] for r in rows]); sgg = np.array([r[1] for r in rows]); sub = np.array([r[2] for r in rows])

    named = collections.defaultdict(list)      # question slug -> door levels of located academies
    for p in R["places"]:
        for v in p["venues"]:
            named[v["question"]].append(p["door"])
    per_q, tot = {}, collections.Counter()
    agg = collections.defaultdict(collections.Counter)   # by leaf / by region
    for q in snap["questions"]:
        reg = snap["regions"][q["region"]]
        s = reg["parentName"] or reg["name"]; g = reg["name"] if reg["parentName"] else ""
        m = (sido == s) & np.isin(sub, SUB[q["leaf"]])
        if g:
            m &= np.char.startswith(sgg, g)
        base = lv[m]
        nm = named.get(q["slug"], [])
        asked = sum(1 for e in q["entities"] if e["models"])
        rec = {"named": asked, "located": len(nm), "top3": sum(1 for d in nm if d == 3),
               "top7": sum(1 for d in nm if d >= 2), "base": int(len(base)), "baseTop3": int((base == 3).sum()),
               "baseTop7": int((base >= 2).sum())}
        per_q[q["slug"]] = rec
        for grp in ("all", "leaf:" + q["leaf"], "region:" + q["region"]):
            for k, val in rec.items():
                agg[grp][k] += val
    walks = [r for p in R["places"] for r in p["routes"]]
    w = {"n": len(walks),
         "through3": sum(1 for r in walks if r["short"]["l3"] > 0),
         "through3_100m": sum(1 for r in walks if r["short"]["l3"] >= 100),
         "unsig": sum(1 for r in walks if r["short"]["unsig"] > 0),
         "hasSafer": sum(1 for r in walks if "safe" in r),
         "medianLen": int(np.median([r["short"]["len"] for r in walks])) if walks else 0,
         "saferExtraMedian": int(np.median([r["safe"]["len"] - r["short"]["len"] for r in walks if "safe" in r])) if walks else 0,
         "saferCutsL3Median": int(np.median([r["short"]["l3"] - r["safe"]["l3"] for r in walks if "safe" in r])) if walks else 0}
    a = agg["all"]
    p1, n1, p2, n2 = a["top3"] / max(1, a["located"]), a["located"], a["baseTop3"] / max(1, a["base"]), a["base"]
    pp = (a["top3"] + a["baseTop3"]) / max(1, n1 + n2)
    z = (p1 - p2) / max(1e-9, (pp * (1 - pp) * (1 / max(1, n1) + 1 / max(1, n2))) ** 0.5)
    gaps = []
    for k, v in agg.items():
        if k.startswith("region:") and v["located"] >= 25 and v["base"] >= 100:
            gaps.append({"region": k[7:], "located": v["located"], "ai": share(v["top3"], v["located"]),
                         "base": share(v["baseTop3"], v["base"]), "baseN": v["base"],
                         "gap": round(share(v["top3"], v["located"]) - share(v["baseTop3"], v["base"]), 1)})
    gaps.sort(key=lambda g: -g["gap"])
    out = {"week": snap["week"], "z": round(z, 2), "gaps": gaps, "perQuestion": per_q, "groups": {k: dict(v) for k, v in agg.items()}, "walks": w,
           "places": len(R["places"]), "placesWithSchool": sum(1 for p in R["places"] if p["routes"])}
    json.dump(out, open(ROOT / "work/facts.json", "w", encoding="utf-8"), ensure_ascii=False)
    a = agg["all"]
    print("ALL named", a["named"], "located", a["located"], "top3 %", share(a["top3"], a["located"]), "top7 %", share(a["top7"], a["located"]),
          "| base", a["base"], "top3 %", share(a["baseTop3"], a["base"]), "top7 %", share(a["baseTop7"], a["base"]))
    for k in sorted(agg):
        if k.startswith("leaf:"):
            v = agg[k]; print(k, v["located"], share(v["top3"], v["located"]), "vs", v["base"], share(v["baseTop3"], v["base"]))
    for k in ("region:daejeon", "region:seoul-yangcheon", "region:seoul-gangnam", "region:busan", "region:sejong", "region:gg-bundang"):
        v = agg.get(k)
        if v: print(k, v["located"], share(v["top3"], v["located"]), "vs", v["base"], share(v["baseTop3"], v["base"]))
    print("walks", w)


if __name__ == "__main__":
    main()
