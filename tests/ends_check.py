#!/usr/bin/env python3
"""경로의 양 끝 점검(pipeline/routes.py의 doors, split, fit): 경로가 학교 정문 앞에서 시작해 학원 앞에서 끝나는지 확인합니다.
세종시의 실제 보행로에 학원의 위치를 임의로 정해 보고, 마지막에는 이번 주 경로 전체(work/routes.json)를 확인합니다. 10초 안에 끝납니다.
  python tests/ends_check.py   → 모든 항목이 통과하면 0, 아니면 1로 종료"""
import json, math, pathlib, random, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import numpy as np
import routes as R

RESULT = []


def check(name, ok, seen):
    RESULT.append(bool(ok)); print(f"{'통과' if ok else '실패'}  {name}  ·  {seen}")


def beside(g, a, t, side):
    """선분 a를 t : 1 - t로 나눈 자리에서 side(m)만큼 옆"""
    u, v = int(g.src[a]), int(g.dst[a]); dx, dy = g.xl[v] - g.xl[u], g.yl[v] - g.yl[u]; l = math.hypot(dx, dy)
    return g.xl[u] + dx * t - dy / l * side, g.yl[u] + dy * t + dx / l * side


def gap(g, n, spot):
    return math.hypot(g.xl[n] - spot[0], g.yl[n] - spot[1])


def main():
    random.seed(7); g = R.Graph(R.SIDO_CODE["세종특별자치시"], R.Cells())
    straight = sorted({int(a) for a in g.earc.tolist() if 120 < math.hypot(g.x[g.dst[a]] - g.x[g.src[a]], g.y[g.dst[a]] - g.y[g.src[a]]) < 300 and g.len[a] < 1.005 * math.hypot(g.x[g.dst[a]] - g.x[g.src[a]], g.y[g.dst[a]] - g.y[g.src[a]])})
    start = int(g.src[straight[len(straight) // 2]]); before = g.tree(start)[0]

    some = random.sample(straight, 200); worst = total = 0.0
    for a in some:                                                    # 교차점 사이의 학원: 바로 앞까지 걷는 후보가 있고, 나뉜 두 토막의 합이 원래 길이와 같음
        spot = beside(g, a, 0.5, 6); worst = max(worst, min(gap(g, n, spot) for n in g.doors(*spot)))
        if g.on.get((int(g.src[a]), int(g.dst[a]), a)):
            p = g.on[int(g.src[a]), int(g.dst[a]), a][0][1]; total = max(total, abs(g.len[g.between[int(g.src[a]), p]] + g.len[g.between[p, int(g.dst[a])]] - g.len[a]))
    check("교차점 사이의 학원은 바로 앞까지 걸음", worst <= 6.5 + R.APART and total < 0.01, f"200곳에서 길 끝과 학원 사이 최대 {worst:.1f}m · 나눈 길이의 차이 최대 {total:.3f}m")

    after = g.tree(start)[0]; moved = max(abs(after[n] - d) for n, d in before.items())
    check("점을 추가해도 다른 경로의 거리는 그대로", moved < 1e-6 and len(before) > 100, f"교차점 {len(before):,}개까지의 거리 차이 최대 {moved:.6f}m")

    near = []
    for a in some:
        spot = beside(g, a, 5 / math.hypot(g.x[g.dst[a]] - g.x[g.src[a]], g.y[g.dst[a]] - g.y[g.src[a]]), 4); d = g.doors(*spot); near.append(min(d, key=d.get) < g.n0)
    check("교차점에서 5m 떨어진 학원은 교차점까지 걸음", all(near), f"200곳 중 {sum(near)}곳")

    alone = [a for a in np.nonzero(g.lone[g.src] & (g.src < g.dst))[0].tolist() if 20 < g.len[a] < 300][:200]; bad = 0
    for a in alone:
        d = g.doors(*beside(g, a, 0.5, 2)); bad += any(n < g.n0 and g.lone[n] and c < R.LAST for n, c in d.items()) and any(n < g.n0 and not g.lone[n] for n in d)
    check("다른 길과 끊어진 길에는 잇지 않음", alone and not bad, f"끊어진 길 {len(alone)}곳 옆에서 확인")

    cut = []
    for a in some:                                                    # 학원을 지나 다음 교차점까지 이어진 경로는 학원 앞에서 자름
        u, v = int(g.src[a]), int(g.dst[a]); spot = beside(g, a, 0.3, 5); back = [b for b in range(g.row[u], g.row[u + 1]) if g.col[b] != v and g.len[b] > 30 and not g.flags[b] & 3]
        if not back:
            continue
        w = g.col[back[0]]; into = next(b for b in range(g.row[w], g.row[w + 1]) if g.col[b] == u)
        for way in ([into, a], [back[0], g.pair(u, v, a)]):           # 선분을 정문에서 학원 쪽으로 적든 반대로 적든 결과가 같아야 함
            nodes, arcs = g.fit([w, u, v], way, (g.xl[w], g.yl[w]), spot); cut.append((gap(g, nodes[-1], spot), sum(g.len[b] for b in arcs) - g.len[way[0]] - g.len[a] * 0.3))
    check("학원을 지나치는 경로는 학원 앞에서 자름", len(cut) > 100 and max(c for c, _ in cut) < 5.5 and max(e for _, e in cut) < 1, f"{len(cut)}곳에서 길 끝과 학원 사이 최대 {max(c for c, _ in cut):.1f}m · 더 걷는 거리 최대 {max(0.0, max(e for _, e in cut)):.1f}m")

    past, far, ends, n = 0, 0, 0, 0
    for p in json.load(open(ROOT / "work/routes.json", encoding="utf-8"))["places"]:
        kx = 111320 * math.cos(math.radians(p["lat"]))
        for r in p["routes"]:
            X = [((lo - p["lon"]) * kx, (la - p["lat"]) * 110540) for lo, la, _ in r["shortLine"]]; n += 1; run = 0.0; best = (math.hypot(*X[-1]), 0.0)
            for (x1, y1), (x0, y0) in zip(X[::-1], X[-2::-1]):        # 학원에서 정문 쪽으로 거슬러 가며 학원에 가장 가까운 자리를 찾음
                l = math.hypot(x0 - x1, y0 - y1); t = max(0.0, min(1.0, (-(x1 * (x0 - x1) + y1 * (y0 - y1))) / (l * l))) if l else 0.0
                best = min(best, (math.hypot(x1 + (x0 - x1) * t, y1 + (y0 - y1) * t), run + l * t)); run += l
                if run > 200:
                    break
            past += best[1] > 15; far += math.hypot(*X[-1]) > 75; ends += "safeLine" in r and (r["safeLine"][0][:2], r["safeLine"][-1][:2]) != (r["shortLine"][0][:2], r["shortLine"][-1][:2])
    check("이번 주 경로: 학원 앞에서 끝남", n and past <= 0.01 * n and far == 0, f"경로 {n:,}개 중 학원을 15m 넘게 지나치는 것 {past}개, 학원에서 75m 넘게 떨어져 끝나는 것 {far}개")
    check("이번 주 경로: 최단경로와 안전경로의 출발점과 도착점이 같음", not ends, f"다른 것 {ends}개")

    print(f"ends_check: {sum(RESULT)}/{len(RESULT)} 통과"); sys.exit(0 if all(RESULT) else 1)


if __name__ == "__main__":
    main()
