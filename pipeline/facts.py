#!/usr/bin/env python3
"""work/routes.json + inputs -> work/facts.json : 데이터를 연결해 확인한 사실과 그 분모를 계산합니다.

 - AI 추천 학원과, 같은 지역·같은 과목의 상가 정보에 있는 모든 학원의 학원 앞 위험도 비교(전체, 과목별, 지역별, 질문별).
   학원은 장소 기준으로 셉니다. 한 질문의 답변에 여러 이름으로 나온 같은 학원은 한 번만 셉니다(located). 이름 기준 값은 locatedNames에 따로 저장합니다.
 - 함께 추천한 AI 수(1개, 2개, 3개, 4개 이상)와 추천한 AI에 따른 학원 앞 위험도.
   (여러 이름을 하나로 합친 학원을 제외해도 같은 경향인지 따로 확인합니다: byCountOne)
 - 학교 정문에서 출발하는 경로 중 위험 상위 3% 구간을 지나는 비율과, 안전경로로 갈 때 줄어드는 길이.
 - 정문에서의 직선거리별 분석(zone): AI 추천 학원이 정문에서 얼마나 떨어져 있고, 위험 상위 3% 구간이 300m 안팎에 얼마나 있는지.
   거리 구간은 GROV 연구의 학교 주변 위험 곡선(inputs/research.json)과 같습니다.
"""
import json, gzip, csv, pathlib, collections, unicodedata, sys, os
import numpy as np
from pyproj import Transformer
sys.path.insert(0, os.path.dirname(__file__))
from routes import Cells
from geocode import SUB

ROOT = pathlib.Path(__file__).resolve().parent.parent
T = Transformer.from_crs(4326, 5179, always_xy=True)


ZONE_M = 300.0                                   # 어린이보호구역 지정 기준 거리(정문에서 300m)
ZONE_BINS = [(0, 75), (75, 160), (160, 250), (250, 400), (400, 600), (600, 800), (800, 1300)]


def zone(R, schools=None):
    """최단경로를 정문에서의 직선거리별로 나눠 분석합니다. 경로의 점은 [경도, 위도, 등급]이고, 이웃한 두 점 중 높은 등급이 그 구간의 등급입니다.
    schools를 지정하면 학교별 값도 저장합니다: [300m 이내 경로 m, 그중 상위 3% m, 300m 밖 경로 m, 그중 상위 3% m]."""
    tot = [0.0] * len(ZONE_BINS); hot = [0.0] * len(ZONE_BINS); at = [0] * len(ZONE_BINS)
    m_in = h_in = m_out = h_out = 0.0; crow = []
    for p in R["places"]:
        for r in p["routes"]:
            if r.get("round"):
                continue
            xs, ys = T.transform([q[0] for q in r["shortLine"]], [q[1] for q in r["shortLine"]])
            lv = [q[2] for q in r["shortLine"]]
            g = 0 if np.hypot(xs[0] - p["x"], ys[0] - p["y"]) > np.hypot(xs[-1] - p["x"], ys[-1] - p["y"]) else len(xs) - 1
            crow.append(r["crow"])
            one = schools.setdefault(r["school"], [0.0, 0.0, 0.0, 0.0]) if schools is not None else None
            for i, (lo, hi) in enumerate(ZONE_BINS):
                if lo <= r["crow"] < hi:
                    at[i] += 1
            for i in range(len(xs) - 1):
                d = float(np.hypot(xs[i + 1] - xs[i], ys[i + 1] - ys[i]))
                far = float(np.hypot((xs[i] + xs[i + 1]) / 2 - xs[g], (ys[i] + ys[i + 1]) / 2 - ys[g]))
                h = d if max(lv[i], lv[i + 1]) == 3 else 0.0
                if far < ZONE_M:
                    m_in += d; h_in += h
                else:
                    m_out += d; h_out += h
                if one is not None:
                    k0 = 0 if far < ZONE_M else 2
                    one[k0] += d; one[k0 + 1] += h
                for k, (lo, hi) in enumerate(ZONE_BINS):
                    if lo <= far < hi:
                        tot[k] += d; hot[k] += h
    n = max(1, len(crow))
    return {"m": int(ZONE_M), "walks": len(crow), "crowMedian": int(np.median(crow)) if crow else 0,
            "beyond": round(100 * sum(1 for c in crow if c >= ZONE_M) / n, 1),
            "inShare": round(100 * h_in / max(1.0, m_in), 1), "outShare": round(100 * h_out / max(1.0, m_out), 1),
            "inKm": round(m_in / 1000, 1), "outKm": round(m_out / 1000, 1),
            "hotBeyond": round(100 * h_out / max(1.0, h_in + h_out), 1),
            "bins": [{"lo": lo, "hi": hi, "km": round(tot[k] / 1000, 1), "hotShare": round(100 * hot[k] / max(1.0, tot[k]), 1),
                      "places": round(100 * at[k] / n, 1)} for k, (lo, hi) in enumerate(ZONE_BINS)]}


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

    # 질문 slug -> 위치가 확인된 학원의 학원 앞 등급. 한 질문의 답변에 여러 이름으로 나온 같은 학원은 한 번만 계산(학원 수 = 장소 수).
    # names는 위치를 확인한 ‘이름’의 수: 추천된 이름 중 위치를 확인한 비율에만 사용.
    named = collections.defaultdict(list); names = collections.Counter()
    for p in R["places"]:
        for v in p["venues"]:
            names[v["question"]] += 1
        for qslug in dict.fromkeys(v["question"] for v in p["venues"]):
            named[qslug].append(p["door"])
    per_q = {}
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
        rec = {"named": asked, "locatedNames": names[q["slug"]], "located": len(nm), "top3": sum(1 for d in nm if d == 3),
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
         # 모든 경로를 한 번씩 걸을 때 신호등 없는 횡단보도를 건너는 횟수: 최단경로로만 갈 때, 안전경로가 있으면 안전경로로 갈 때
         "unsigTimes": sum(r["short"]["unsig"] for r in walks),
         "unsigTimesSafe": sum((r.get("safe") or r["short"])["unsig"] for r in walks),
         # 확인이 필요한 큰길(지도와 공공데이터 어디에도 횡단보도나 신호등이 나와 있지 않은 곳, bigcross.py): 이런 곳을 건너는 최단경로 수와, 모든 경로를 한 번씩 걸을 때 건너는 횟수
         "bigRoutes": sum(1 for r in walks if r["short"]["big"] > 0),
         "bigTimes": sum(r["short"]["big"] for r in walks),
         "bigTimesSafe": sum((r.get("safe") or r["short"])["big"] for r in walks),
         "hasSafer": sum(1 for r in walks if "safe" in r),
         # 보행로가 끊겨 지나치게 길게 나온 경로(직선거리의 2.5배 초과, 150m 넘게 더 걸음): 참고용으로만 표시
         "round": sum(1 for r in walks if r.get("round")),
         "medianLen": int(np.median([r["short"]["len"] for r in walks])) if walks else 0,
         "saferExtraMedian": int(np.median([r["safe"]["len"] - r["short"]["len"] for r in walks if "safe" in r])) if walks else 0,
         "saferCutsL3Median": int(np.median([r["short"]["l3"] - r["safe"]["l3"] for r in walks if "safe" in r])) if walks else 0}
    # 안전경로로 가면 위험 상위 3% 구간이 줄어드는 경로(routes.py의 gain 1): 개수, 더 걷는 거리와 줄어드는 길이의 중앙값, 완전히 없어지는 경로 수
    cut = [r for r in walks if r.get("gain") == 1]
    zero = [r for r in cut if r["safe"]["l3"] == 0]
    w.update(cutHot=len(cut), cutHotExtraMedian=int(np.median([max(0, r["safe"]["len"] - r["short"]["len"]) for r in cut])) if cut else 0,
             cutHotMedian=int(np.median([r["short"]["l3"] - r["safe"]["l3"] for r in cut])) if cut else 0,
             cutHotZero=len(zero), cutHotZeroExtraMedian=int(np.median([max(0, r["safe"]["len"] - r["short"]["len"]) for r in zero])) if zero else 0,
             lessUnsig=sum(1 for r in walks if r.get("gain") == 2), lessWarm=sum(1 for r in walks if r.get("gain") == 3),
             lessBig=sum(1 for r in walks if r.get("gain") == 4))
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
    # 함께 추천한 AI 수와 추천한 AI별 → 학원 앞이 위험 상위 3%인 비율
    cnt = collections.defaultdict(lambda: [0, 0]); mod = collections.defaultdict(lambda: [0, 0])
    for p in R["places"]:
        ms = {m for v in p["venues"] for m in v["models"]}
        k = min(len(ms), 4)
        cnt[k][0] += 1; cnt[k][1] += int(p["door"] == 3)
        for m in ms:
            mod[m][0] += 1; mod[m][1] += int(p["door"] == 3)
    by_count = [{"ais": k, "n": cnt[k][0], "top3": cnt[k][1], "share": share(cnt[k][1], cnt[k][0])} for k in sorted(cnt)]
    by_model = sorted(({"model": m, "n": v[0], "top3": v[1], "share": share(v[1], v[0])} for m, v in mod.items()), key=lambda t: -t["share"])

    def trend(rows):
        """Cochran-Armitage 추세 검정의 z값: 함께 추천한 AI 수가 많을수록 비율이 높아지는지 확인합니다."""
        N = sum(c["n"] for c in rows); X = sum(c["top3"] for c in rows); pb = X / max(1, N)
        num = sum(c["ais"] * (c["top3"] - c["n"] * pb) for c in rows)
        den = (pb * (1 - pb) * (sum(c["n"] * c["ais"] ** 2 for c in rows) - sum(c["n"] * c["ais"] for c in rows) ** 2 / max(1, N))) ** 0.5
        return round(num / max(1e-9, den), 2)
    # 여러 이름을 하나로 합쳤기 때문에 생긴 경향이 아닌지 확인: GenRank.com 이름이 하나뿐인 학원만으로 다시 계산
    one = collections.defaultdict(lambda: [0, 0])
    for p in R["places"]:
        if len(p["venues"]) == 1:
            k = min(len(p["venues"][0]["models"]), 4)
            one[k][0] += 1; one[k][1] += int(p["door"] == 3)
    by_count_one = [{"ais": k, "n": one[k][0], "top3": one[k][1], "share": share(one[k][1], one[k][0])} for k in sorted(one)]
    # AI 답변이 주마다 얼마나 바뀌는지: 이번 주 (학원, AI) 조합 중 4주 연속 나온 것과 이번 주에만 나온 것(4주를 모두 측정한 AI만)
    pairs = [e["w4"][m][0] for q in snap["questions"] for e in q["entities"] for m in e["models"]
             if m in e.get("w4", {}) and e["w4"][m][1] == 4]
    churn = {"pairs": len(pairs), "every": sum(1 for k in pairs if k == 4), "onlyNow": sum(1 for k in pairs if k == 1)}
    ZS = {}
    out = {"week": snap["week"], "z": round(z, 2), "gaps": gaps, "byCount": by_count, "byModel": by_model, "countTrendZ": trend(by_count),
           "byCountOne": by_count_one, "countTrendZOne": trend(by_count_one), "merged": sum(1 for p in R["places"] if len(p["venues"]) > 1), "churn": churn, "perQuestion": per_q, "groups": {k: dict(v) for k, v in agg.items()}, "walks": w, "zone": zone(R, ZS), "zoneSchools": {k: [int(round(x)) for x in v] for k, v in ZS.items()},
           "places": len(R["places"]), "placesWithSchool": sum(1 for p in R["places"] if p["routes"]),
           # 보행로 지도와 전국횡단보도표준데이터가 모두 있는 횡단보도에서 신호등 유무를 비교한 결과(tools/crossings.py): 비교한 곳, 같은 곳, 지도에만 신호등이 빠져 있어 고친 곳
           "signals": dict(zip(("both", "same", "fixed"), np.load(ROOT / "inputs/crossings.npz")["check"].tolist()))}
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
    print("zone", {k: v for k, v in out["zone"].items() if k != "bins"}, [(b["lo"], b["hotShare"], b["places"]) for b in out["zone"]["bins"]])
    print("byCount", [(c["ais"], c["n"], c["share"]) for c in by_count], "trend z", out["countTrendZ"])
    print("byModel", [(m["model"], m["n"], m["share"]) for m in by_model])


if __name__ == "__main__":
    main()
