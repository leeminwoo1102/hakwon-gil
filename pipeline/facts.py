#!/usr/bin/env python3
"""work/routes.json + inputs -> work/facts.json : 엮은 데이터에서 나온 사실과 그 분모.

 - AI가 부른 학원의 문 앞 등급 대 같은 지역·같은 종목의 상가 등록부 전체 학원 (전체, 종목별, 지역별, 질문별)
 - AI 몇 곳이 함께 불렀는지에 따라 (1곳, 2곳, 3곳, 4곳 이상) · 어느 AI가 불렀는지에 따라
 - 학교 정문에서 걷는 길: 위험 상위 3% 구간을 지나는 비율, 돌아가면 줄어드는 길이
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
         # 보행망이 끊겨 크게 돌아가는 것으로 나온 길(길이가 직선의 2.5배 초과, 150m 넘게 더 걸음): 숫자를 참고로만 보라고 표시한다
         "round": sum(1 for r in walks if r.get("round")),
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
    # AI 몇 곳이 같은 학원을 불렀나 / 어느 AI가 불렀나 → 문 앞이 위험 상위 3%인 비율
    cnt = collections.defaultdict(lambda: [0, 0]); mod = collections.defaultdict(lambda: [0, 0])
    for p in R["places"]:
        ms = {m for v in p["venues"] for m in v["models"]}
        k = min(len(ms), 4)
        cnt[k][0] += 1; cnt[k][1] += int(p["door"] == 3)
        for m in ms:
            mod[m][0] += 1; mod[m][1] += int(p["door"] == 3)
    by_count = [{"ais": k, "n": cnt[k][0], "top3": cnt[k][1], "share": share(cnt[k][1], cnt[k][0])} for k in sorted(cnt)]
    by_model = sorted(({"model": m, "n": v[0], "top3": v[1], "share": share(v[1], v[0])} for m, v in mod.items()), key=lambda t: -t["share"])
    N = sum(c["n"] for c in by_count); X = sum(c["top3"] for c in by_count); pb = X / max(1, N)   # Cochran-Armitage 추세 검정
    num = sum(c["ais"] * (c["top3"] - c["n"] * pb) for c in by_count)
    den = (pb * (1 - pb) * (sum(c["n"] * c["ais"] ** 2 for c in by_count) - sum(c["n"] * c["ais"] for c in by_count) ** 2 / max(1, N))) ** 0.5
    # AI 답은 주마다 얼마나 바뀌나: 이번 주 (학원, AI) 쌍 가운데 4주 내내 불린 쌍과 이번 주에만 불린 쌍 (4주를 다 잰 AI만)
    pairs = [e["w4"][m][0] for q in snap["questions"] for e in q["entities"] for m in e["models"]
             if m in e.get("w4", {}) and e["w4"][m][1] == 4]
    churn = {"pairs": len(pairs), "every": sum(1 for k in pairs if k == 4), "onlyNow": sum(1 for k in pairs if k == 1)}
    out = {"week": snap["week"], "z": round(z, 2), "gaps": gaps, "byCount": by_count, "byModel": by_model, "countTrendZ": round(num / max(1e-9, den), 2), "churn": churn, "perQuestion": per_q, "groups": {k: dict(v) for k, v in agg.items()}, "walks": w,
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
    print("byCount", [(c["ais"], c["n"], c["share"]) for c in by_count], "trend z", out["countTrendZ"])
    print("byModel", [(m["model"], m["n"], m["share"]) for m in by_model])


if __name__ == "__main__":
    main()
