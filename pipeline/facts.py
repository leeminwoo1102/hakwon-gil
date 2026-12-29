#!/usr/bin/env python3
"""work/routes.json + inputs -> work/facts.json : 엮은 데이터에서 나온 사실과 그 분모.

 - AI가 부른 학원의 문 앞 등급 대 같은 지역·같은 종목의 상가 등록부 전체 학원 (전체, 종목별, 지역별, 질문별)
   학원은 곳으로 센다: 한 질문의 답에서 이름 여러 개로 불린 같은 곳은 한 번(located). 이름으로 센 값은 locatedNames 에 따로 둔다
 - AI 몇 곳이 함께 불렀는지에 따라 (1곳, 2곳, 3곳, 4곳 이상) · 어느 AI가 불렀는지에 따라
   (여러 이름을 한 자리로 합친 곳을 빼고도 같은 경향인지 따로 센다: byCountOne)
 - 학교 정문에서 걷는 길: 위험 상위 3% 구간을 지나는 비율, 돌아가면 줄어드는 길이
   걷는 거리로 본 값(km), 돌아가는 길이 스무 걸음(10m) 이내인 길, 학교로 묶어 본 값(schools), 가장 적게 돌아가는 길 하나(case)
 - 정문에서의 직선거리로 본 길(zone): AI가 부른 학원이 정문에서 얼마나 떨어져 있고, 길의 위험 상위 3% 구간이 300m 안팎 어디에 놓이는가.
   거리 구간은 GROV 연구의 학교 근접 위험 곡선(inputs/research.json)과 같은 구간을 쓴다.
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
    """가장 짧은 길을 정문에서의 직선거리로 나눠 본다. 길의 점은 [경도, 위도, 단계]이고 이웃한 두 점의 큰 단계가 그 구간의 단계다.
    schools 를 주면 학교마다 같은 값을 따로 담는다: [300m 안 길 m, 그중 상위 3% m, 300m 밖 길 m, 그중 상위 3% m]."""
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


CASE_M = 100                                      # 가장 적게 돌아가는 길을 고를 때: 사라지는 위험 구간이 이만큼은 되어야 한다


def extra(r):
    """돌아가는 길로 더 걷는 거리(m)."""
    return max(0, r["safe"]["len"] - r["short"]["len"])


def case(R):
    """가장 적게 돌아가는 길 하나(첫 화면이 ‘이 길에서 골라 보기’로 잇는다). 위험 상위 3% 구간이 CASE_M 이상 있다가 돌아가는 길에서는 0m가 되고,
    주황 구간(상위 7%)과 신호 없는 횡단보도가 늘지 않으며, 그 길 그림이 ‘어느 길이 덜 위험할까’를 먼저 물을 수 있는(갈림목 위에 물음을 적을 자리가 있는:
    site/roadpaint.py 의 has · room) 길 가운데 더 걷는 거리가 가장 짧은 길. 같으면 사라지는 구간이 긴 길, 그다음은 부른 AI가 많은 학원, 그다음은 이름 순.
    of 는 앞의 두 조건(사라지는 구간, 늘지 않는 것)에 맞는 길의 수. 없으면 None."""
    sys.path.insert(0, str(ROOT / "site"))
    import roadpaint
    rows = []
    for p in R["places"]:
        ais = len({m for v in p["venues"] for m in v["models"]})
        for r in p["routes"]:
            a, b = r["short"], r.get("safe")
            if r.get("gain") != 1 or r.get("round") or a["l3"] < CASE_M or b["l3"] != 0 or b["l2"] > a["l2"] or b["unsig"] > a["unsig"]:
                continue
            rows.append(((extra(r), -a["l3"], -ais, p["key"], r["school"]), p, r, ais))
    for _, p, r, ais in sorted(rows, key=lambda t: t[0]):
        road = roadpaint.paint(dict(p, name=p["venues"][0]["name"]), r)
        if road["has"] and road["room"] and road["v"]["kind"] == "detour":
            a, b = r["short"], r["safe"]
            return {"place": p["key"], "school": r["school"], "schoolName": r["schoolName"], "ais": ais, "of": len(rows),
                    "len": a["len"], "safeLen": b["len"], "extra": extra(r), "l3": a["l3"], "l2": [a["l2"], b["l2"]], "unsig": [a["unsig"], b["unsig"]]}
    return None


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

    # 질문 slug -> 위치를 찾은 학원의 문 앞 등급. 한 질문의 답에서 이름 여러 개로 불린 같은 곳은 한 번만 센다(학원 수 = 곳 수).
    # names 는 위치를 찾은 ‘이름’ 수: “부른 이름의 몇 %에 위치를 붙였나”에만 쓴다.
    named = collections.defaultdict(list); names = collections.Counter()
    for p in R["places"]:
        for v in p["venues"]:
            names[v["question"]] += 1
        for qslug in dict.fromkeys(v["question"] for v in p["venues"]):
            named[qslug].append(p["door"])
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
         "hasSafer": sum(1 for r in walks if "safe" in r),
         # 보행망이 끊겨 크게 돌아가는 것으로 나온 길(길이가 직선의 2.5배 초과, 150m 넘게 더 걸음): 숫자를 참고로만 보라고 표시한다
         "round": sum(1 for r in walks if r.get("round")),
         "medianLen": int(np.median([r["short"]["len"] for r in walks])) if walks else 0,
         "saferExtraMedian": int(np.median([r["safe"]["len"] - r["short"]["len"] for r in walks if "safe" in r])) if walks else 0,
         "saferCutsL3Median": int(np.median([r["short"]["l3"] - r["safe"]["l3"] for r in walks if "safe" in r])) if walks else 0}
    # 돌아가면 위험 상위 3% 구간이 줄어드는 길(routes.py 의 gain 1): 몇 개인지, 얼마나 더 걷고(중앙값) 얼마나 줄어드는지(중앙값), 아예 없어지는 길은 몇 개인지
    cut = [r for r in walks if r.get("gain") == 1]
    zero = [r for r in cut if r["safe"]["l3"] == 0]
    w.update(cutHot=len(cut), cutHotExtraMedian=int(np.median([max(0, r["safe"]["len"] - r["short"]["len"]) for r in cut])) if cut else 0,
             cutHotMedian=int(np.median([r["short"]["l3"] - r["safe"]["l3"] for r in cut])) if cut else 0,
             cutHotZero=len(zero), cutHotZeroExtraMedian=int(np.median([max(0, r["safe"]["len"] - r["short"]["len"]) for r in zero])) if zero else 0,
             lessUnsig=sum(1 for r in walks if r.get("gain") == 2), lessWarm=sum(1 for r in walks if r.get("gain") == 3))
    # 걷는 거리로: 가장 짧은 길을 모두 더한 길이와 그 가운데 위험 상위 3% 구간. 돌아가는 길을 모두 걸으면 더 걷는 거리와 줄어드는 구간
    w.update(km=round(sum(r["short"]["len"] for r in walks) / 1000, 1), hotKm=round(sum(r["short"]["l3"] for r in walks) / 1000, 1),
             cutHotExtraKm=round(sum(extra(r) for r in cut) / 1000, 1), cutHotKm=round(sum(r["short"]["l3"] - r["safe"]["l3"] for r in cut) / 1000, 1),
             # 돌아가는 길이 얼마나 가까운가: 스무 걸음(10m) 이내로 더 걷는 길, 그 가운데 위험 구간이 아예 없어지는 길
             cutHotIn10=sum(1 for r in cut if extra(r) <= 10), cutHotIn10Zero=sum(1 for r in zero if extra(r) <= 10))
    # 학교로 묶어: AI가 부른 학원 어디로 가든 가장 짧은 길이 위험 구간을 지나는 학교, 권하는 돌아가는 길로 가도 그런 학교 (학원이 3곳 이상인 학교만 따로)
    by_school = collections.defaultdict(list)
    for r in walks:
        by_school[r["school"]].append(r)
    left = lambda r: r["safe"]["l3"] if r.get("gain") == 1 else r["short"]["l3"]
    many = [v for v in by_school.values() if len(v) >= 3]
    sch = {"n": len(by_school), "allHot": sum(1 for v in by_school.values() if all(r["short"]["l3"] > 0 for r in v)),
           "allHotEvenSafe": sum(1 for v in by_school.values() if all(left(r) > 0 for r in v)),
           "n3": len(many), "allHot3": sum(1 for v in many if all(r["short"]["l3"] > 0 for r in v)),
           "allHotEvenSafe3": sum(1 for v in many if all(left(r) > 0 for r in v))}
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

    def trend(rows):
        """Cochran-Armitage 추세 검정의 z: 함께 부른 AI 수가 늘수록 비율이 오르는가."""
        N = sum(c["n"] for c in rows); X = sum(c["top3"] for c in rows); pb = X / max(1, N)
        num = sum(c["ais"] * (c["top3"] - c["n"] * pb) for c in rows)
        den = (pb * (1 - pb) * (sum(c["n"] * c["ais"] ** 2 for c in rows) - sum(c["n"] * c["ais"] for c in rows) ** 2 / max(1, N))) ** 0.5
        return round(num / max(1e-9, den), 2)
    # 같은 경향이 ‘이름이 조금씩 다른 답 여러 개를 한 자리로 합친 것’ 때문이 아닌지 본다: GenRank.com 이름 하나만 붙은 곳만으로 다시 센다
    one = collections.defaultdict(lambda: [0, 0])
    for p in R["places"]:
        if len(p["venues"]) == 1:
            k = min(len(p["venues"][0]["models"]), 4)
            one[k][0] += 1; one[k][1] += int(p["door"] == 3)
    by_count_one = [{"ais": k, "n": one[k][0], "top3": one[k][1], "share": share(one[k][1], one[k][0])} for k in sorted(one)]
    # AI 답은 주마다 얼마나 바뀌나: 이번 주 (학원, AI) 쌍 가운데 4주 내내 불린 쌍과 이번 주에만 불린 쌍 (4주를 다 잰 AI만)
    pairs = [e["w4"][m][0] for q in snap["questions"] for e in q["entities"] for m in e["models"]
             if m in e.get("w4", {}) and e["w4"][m][1] == 4]
    churn = {"pairs": len(pairs), "every": sum(1 for k in pairs if k == 4), "onlyNow": sum(1 for k in pairs if k == 1)}
    ZS = {}
    out = {"week": snap["week"], "z": round(z, 2), "gaps": gaps, "byCount": by_count, "byModel": by_model, "countTrendZ": trend(by_count),
           "byCountOne": by_count_one, "countTrendZOne": trend(by_count_one), "merged": sum(1 for p in R["places"] if len(p["venues"]) > 1), "churn": churn, "perQuestion": per_q, "groups": {k: dict(v) for k, v in agg.items()}, "walks": w, "schools": sch, "case": case(R), "zone": zone(R, ZS), "zoneSchools": {k: [int(round(x)) for x in v] for k, v in ZS.items()},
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
    print("zone", {k: v for k, v in out["zone"].items() if k != "bins"}, [(b["lo"], b["hotShare"], b["places"]) for b in out["zone"]["bins"]])
    print("byCount", [(c["ais"], c["n"], c["share"]) for c in by_count], "trend z", out["countTrendZ"])
    print("byModel", [(m["model"], m["n"], m["share"]) for m in by_model])


if __name__ == "__main__":
    main()
