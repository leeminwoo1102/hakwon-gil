#!/usr/bin/env python3
"""work/routes.json -> work/spots.json : 안전시설이 먼저 필요한 곳을 찾습니다 (python pipeline/spots.py)

학교 정문에서 AI 추천 학원까지 가는 최단경로들이 위험 상위 3% 격자(가로세로 50m) 중 어디에서 가장 많이 겹치는지 계산합니다.
한 곳을 개선했을 때 가장 많은 경로가 안전해지는 격자부터 고릅니다(최대 커버 문제, 탐욕 알고리즘).

  학교별   1. 아직 포함되지 않은 경로가 가장 많이 지나는 상위 3% 격자를 고릅니다(같으면 전체 경로가 많은 격자, 그래도 같으면 좌표순).
          2. 그 격자를 지나는 경로를 포함된 것으로 처리하고, 고른 격자에서 두 칸(100m) 이내는 같은 지점으로 보고 건너뜁니다.
          3. 새로 포함되는 경로가 2개보다 적거나 3곳을 고르면 멈춥니다.
  전국     격자를 지나는 경로 수(학교와 학원의 조합)가 많은 순서로 고르되, 고른 격자에서 세 칸(150m) 이내는 건너뛰어 30곳을 정합니다.

여기서 경로는 계산한 최단경로이며 실제 통행량이 아닙니다. 보행로 데이터가 끊겨 직선거리보다 지나치게 길게 나온 경로(round)는 제외합니다.
경로가 지나는 격자는 pipeline/routes.py와 같은 기준(12.5m 이하 조각, 조각 양 끝 중 높은 등급)으로 다시 구합니다.
"""
import collections, gzip, json, math, pathlib
import numpy as np
from pyproj import Transformer

ROOT = pathlib.Path(__file__).resolve().parent.parent
TO5179 = Transformer.from_crs(4326, 5179, always_xy=True)
TO4326 = Transformer.from_crs(5179, 4326, always_xy=True)
STEP = 6.0            # 경로를 이 간격(m)으로 나눠 지나는 격자를 찾음
PER_SCHOOL = 3
MIN_GAIN = 2
TOP = 30


def hot_cells(line, top3):
    """경로의 점 [경도, 위도, 등급] → 이 경로가 지나는 상위 3% 격자의 집합. 등급이 3인 구간만 확인합니다."""
    xs, ys = TO5179.transform([p[0] for p in line], [p[1] for p in line])
    out = set()
    for i in range(len(xs) - 1):
        if max(line[i][2], line[i + 1][2]) != 3:
            continue
        dx, dy = xs[i + 1] - xs[i], ys[i + 1] - ys[i]
        k = max(1, math.ceil(math.hypot(dx, dy) / STEP))
        for j in range(k + 1):
            c = (int((xs[i] + dx * j / k) // 50), int((ys[i] + dy * j / k) // 50))
            if c in top3:
                out.add(c)
    return out


def centre(c):
    lon, lat = TO4326.transform(c[0] * 50 + 25, c[1] * 50 + 25)
    return round(lat, 5), round(lon, 5)


def main():
    R = json.load(open(ROOT / "work/routes.json", encoding="utf-8"))
    z = np.load(ROOT / "inputs/cells.npz")
    top3 = {(int(a), int(b)) for a, b, g in zip(z["gx"], z["gy"], z["grade"]) if g == 1}
    meta = {v["id"]: v for v in json.load(gzip.open(ROOT / "inputs/schools.json.gz", "rt", encoding="utf-8")).values()}

    by_school = collections.defaultdict(list)       # 학교 → [(학원 key, 학원 이름, 지나는 격자, 정문 xy)]
    cell_walks = collections.defaultdict(set)       # 격자 → {(학교, 학원)}
    cell_dong = collections.defaultdict(collections.Counter)
    skipped = 0
    for p in R["places"]:
        v0 = p["venues"][0]
        for r in p["routes"]:
            if r.get("round"):
                skipped += 1
                continue
            cs = hot_cells(r["shortLine"], top3)
            gate = TO5179.transform(r["shortLine"][0][0], r["shortLine"][0][1])
            by_school[r["school"]].append((p["key"], v0["name"], cs, gate))
            for c in cs:
                cell_walks[c].add((r["school"], p["key"]))
                cell_dong[c][(v0.get("sigungu") or "", v0.get("dong") or "")] += 1

    schools, cover = {}, []
    for sid, walks in sorted(by_school.items()):
        left = {k: cs for k, _, cs, _ in walks if cs}
        names = {k: n for k, n, _, _ in walks}
        gx0, gy0 = walks[0][3]
        picks, covered = [], set()
        while len(picks) < PER_SCHOOL:
            gain = collections.Counter(c for k, cs in left.items() if k not in covered for c in cs
                                       if all(max(abs(c[0] - q["gx"]), abs(c[1] - q["gy"])) > 2 for q in picks))
            if not gain:
                break
            total = collections.Counter(c for cs in left.values() for c in cs)
            c, g = max(gain.items(), key=lambda t: (t[1], total[t[0]], -t[0][0], -t[0][1]))
            if g < MIN_GAIN:
                break
            through = sorted(k for k, cs in left.items() if c in cs)
            covered |= set(through)
            lat, lon = centre(c)
            picks.append({"gx": c[0], "gy": c[1], "lat": lat, "lon": lon, "n": len(through), "new": g, "cum": len(covered),
                          "gate": int(round(math.hypot(c[0] * 50 + 25 - gx0, c[1] * 50 + 25 - gy0))),
                          "names": [names[k] for k in through][:6], "keys": through})
        if picks:
            schools[sid] = {"walks": len(walks), "spots": picks}
        if len(walks) >= 4:
            cover.append(picks[0]["n"] / len(walks) if picks else 0.0)

    # 전국: 격자마다 지나는 경로 수
    top, used = [], []
    for c, w in sorted(cell_walks.items(), key=lambda t: (-len(t[1]), t[0])):
        if any(max(abs(c[0] - u[0]), abs(c[1] - u[1])) <= 3 for u in used):
            continue
        used.append(c)
        sch = collections.Counter(s for s, _ in w)
        lat, lon = centre(c)
        (sgg, dong), _ = cell_dong[c].most_common(1)[0]
        top.append({"gx": c[0], "gy": c[1], "lat": lat, "lon": lon, "walks": len(w), "places": len({k for _, k in w}),
                    "where": " ".join(t for t in (sgg, dong) if t),
                    "schools": [[s, meta[s]["name"], n] for s, n in sorted(sch.items(), key=lambda t: (-t[1], t[0]))[:4] if s in meta],   # 수가 같으면 학교 번호 순서: 실행할 때마다 같은 결과
                    "through": sorted([s, k] for s, k in w)})      # 이 격자를 지나는 경로(학교, 학원): 화면의 지도에 표시
        if len(top) >= TOP:
            break

    n4 = len(cover)
    out = {"week": R["week"],
           "stats": {"walks": sum(len(w) for w in by_school.values()), "skippedRound": skipped,
                     "hotCells": len(cell_walks), "schoolsWithSpot": len(schools),
                     "schools4": n4, "half": sum(1 for a in cover if a >= 0.5), "threeQuarter": sum(1 for a in cover if a >= 0.75)},
           "schools": schools, "top": top}
    json.dump(out, open(ROOT / "work/spots.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(out["stats"], "top", [(t["where"], t["walks"]) for t in top[:5]])


if __name__ == "__main__":
    main()
