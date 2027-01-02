#!/usr/bin/env python3
"""큰길을 건너는 곳 찾기(pipeline/bigcross.py)를 작은 길 몇 개로 그린 가상의 동네에서 점검합니다. 실제 데이터나 브라우저 없이 1초 안에 끝납니다.
  python tests/cross_check.py   → 모든 항목이 통과하면 0, 아니면 1로 종료"""
import math, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import bigcross
from bigcross import NONE, SEEN, UNLIT, LAMP


class Town:
    """교차점 {이름: (동쪽 m, 북쪽 m)}과 길 [(이름, 이름, 종류)]. 종류: 'big' 큰길, 'small' 작은 길, 'zebra' 보행로로 그려진 횡단보도, 'stairs' 계단
    lamps {교차점: 횡단보도의 종류}, twins {(이름, 이름): 중앙분리대 건너편 선까지의 거리. 왼쪽이면 양수}, map 지금 지도의 큰길 [((x, y), (x, y))]"""
    def __init__(self, spots, ways, lamps=None, twins=None, map=()):
        self.names = list(spots); self.xl = [spots[n][0] for n in spots]; self.yl = [spots[n][1] for n in spots]; self.lines = map
        self.kinds, self.flags, self.striped, self.arc, self.arms = [], [], [], {}, {}
        for a, b, kind in ways:
            for u, v in ((a, b), (b, a)):
                self.arc[(u, v)] = len(self.kinds); self.kinds.append(kind); self.flags.append(int(kind == "stairs")); self.striped.append(kind == "zebra")
        for (u, v), k in self.arc.items():
            if self.kinds[k] == "big":
                i, j = self.names.index(u), self.names.index(v); gap = (twins or {}).get((u, v)) or -(twins or {}).get((v, u), 0)
                self.arms.setdefault(i, []).append((math.atan2(self.yl[j] - self.yl[i], self.xl[j] - self.xl[i]), j, (lamps or {}).get(u, NONE), gap))
        for v in self.arms.values(): v.sort()
        self.points = self.roads = self; self.alias, self.n0 = {}, len(self.names)

    def is_big(self, a): return self.kinds[a] == "big"
    def beyond(self, n, th): return 6.0
    def on(self, x, y, th, reach): return NONE
    def passes(self, x, y, th): return True

    def cuts(self, a, b):
        out = []
        for (x0, y0), (x1, y1) in self.lines:
            u, v, p, q = b[0] - a[0], b[1] - a[1], x1 - x0, y1 - y0; k = u * q - v * p
            if abs(k) > 1e-9:
                t, w = ((x0 - a[0]) * q - (y0 - a[1]) * p) / k, ((x0 - a[0]) * v - (y0 - a[1]) * u) / k
                if 0 <= t < 1 and 0 <= w < 1: out.append((t, math.atan2(q, p)))
        return out

    def walk(self, *path, gate=None, door=None):
        n = [self.names.index(p) for p in path]; ends = [e or (self.xl[i], self.yl[i]) for e, i in ((gate, n[0]), (door, n[-1]))]
        return bigcross.Walk(self, n, [self.arc[z] for z in zip(path, path[1:])], *ends).result()


# 동서로 뻗은 큰길 W-A-B-C-E. 남쪽 작은 길 a, b, c, 북쪽 작은 길 n, m
ROAD = dict(W=(-200, 0), A=(0, 0), B=(100, 0), C=(200, 0), E=(400, 0), a=(0, -80), b=(100, -80), c=(200, -80), n=(0, 80), m=(200, 80))
WAYS = [("W", "A", "big"), ("A", "B", "big"), ("B", "C", "big"), ("C", "E", "big"), ("a", "A", "small"), ("b", "B", "small"), ("c", "C", "small"), ("n", "A", "small"), ("m", "C", "small")]
# 중앙분리대로 나뉜 큰길: 남쪽 줄 S, 북쪽 줄 N(12m 떨어짐)
DUAL = dict(SW=(-200, 0), S1=(0, 0), S2=(200, 0), SE=(400, 0), NW=(-200, 12), N1=(0, 12), N2=(200, 12), NE=(400, 12), a=(0, -80), c=(200, -80), n=(0, 90), m=(200, 90))
DWAYS = [("SW", "S1", "big"), ("S1", "S2", "big"), ("S2", "SE", "big"), ("NW", "N1", "big"), ("N1", "N2", "big"), ("N2", "NE", "big"),
         ("S1", "N1", "small"), ("S2", "N2", "small"), ("a", "S1", "small"), ("c", "S2", "small"), ("n", "N1", "small"), ("m", "N2", "small")]
TWINS = {(u, v): 12.0 if u[0] == "S" else -12.0 for u, v, k in DWAYS if k == "big"}
RESULT = []


def check(name, ok, seen):
    RESULT.append(ok); print(f"{'통과' if ok else '실패'}  {name}  ·  {seen}")


def main():
    t = Town(ROAD, WAYS)
    known, ask, sides, under = t.walk("a", "A", "n")
    check("작은 길에서 와서 큰길을 곧게 건너면 한 번", len(ask) == 1 and not known and ask[0][:3] == [72, 16, 0], (known, ask))
    known, ask, sides, _ = t.walk("a", "A", "B", "C", "c")
    check("들어온 쪽으로 나가면 건너지 않고 그쪽(오른쪽) 보도로만 걸음", not known and not ask and sides == [[80, 280, 1]], (known, ask, sides))
    known, ask, sides, _ = Town(ROAD, WAYS, {"B": LAMP, "A": UNLIT}).walk("a", "A", "B", "C", "m")
    check("반대쪽으로 나가면 신호등이 있는 횡단보도를 골라 한 번 건넘", len(known) == 1 and known[0][:3] == [172, 16, 1] and not ask and sides == [[80, 180, 1], [180, 280, -1]], (known, ask, sides))
    known, ask, _, _ = Town(ROAD, WAYS, {"B": SEEN}).walk("a", "A", "B", "C", "m")
    check("횡단보도는 있지만 신호등 정보가 없으면 확인이 필요한 큰길(표시 1)", not known and len(ask) == 1 and ask[0][0] == 172 and ask[0][-1] == 1, (known, ask))
    _, ask, _, _ = t.walk("A", "B", "b", gate=(0, 30))
    check("큰길에서 출발하면 정문이 있는 쪽에서 시작", len(ask) == 1, ask)
    _, ask, sides, _ = t.walk("A", "B", "b", gate=(0, -30))
    check("정문과 같은 쪽으로 나가면 건너지 않음", not ask and sides == [[0, 100, 1]], (ask, sides))

    d = Town(DUAL, DWAYS, twins=TWINS)
    known, ask, _, _ = d.walk("a", "S1", "N1", "n")
    check("중앙분리대로 나뉜 길은 두 줄을 건너도 한 번", len(known) + len(ask) == 1 and ask[0][1] == 28, (known, ask))
    known, ask, sides, _ = d.walk("a", "S1", "N1", "N2", "S2", "c")
    check("가운데로 들어갔다가 처음 쪽으로 나오면 건너지 않음", not known and not ask, (known, ask, sides))
    known, ask, sides, _ = d.walk("a", "S1", "N1", "N2", "m")
    check("건너편 줄을 따라 걷다가 건너편으로 나가면 한 번", len(known) + len(ask) == 1, (known, ask, sides))

    # 큰길을 따라 걷는데 남쪽으로 다른 큰길이 갈라짐
    T = Town({**ROAD, "Q": (100, -200)}, WAYS + [("B", "Q", "big")])
    known, ask, _, _ = T.walk("a", "A", "B", "C", "c")
    check("걷는 쪽으로 큰길이 갈라지면 그 어귀를 건넘", len(ask) == 1 and ask[0][:3] == [172, 16, 90], ask)
    known, ask, _, _ = T.walk("n", "A", "B", "C", "m")
    check("반대쪽에서 갈라지는 큰길은 건너지 않음", not ask and not known, (known, ask))

    # 보행로로 그려진 횡단보도의 가운데에서 큰길을 따라감
    z = Town({**ROAD, "s": (0, -6), "t": (0, 6)}, [w for w in WAYS if w[0] not in "an"] + [("s", "A", "zebra"), ("A", "t", "zebra"), ("a", "s", "small"), ("t", "n", "small")], {"A": LAMP})
    known, ask, _, _ = z.walk("a", "s", "A", "t", "n")
    check("보행로로 그려진 횡단보도를 끝까지 건너면 그 길이 그대로 한 번", len(known) == 1 and known[0][:4] == [74, 12, 1, 0], (known, ask))
    known, ask, _, _ = z.walk("a", "s", "A", "B", "C", "c")
    check("횡단보도 가운데에서 돌아 나오면 건너지 않음", not known and not ask, (known, ask))

    # 보행로 그래프에는 없고 지금 지도에는 있는 큰길
    spots = dict(p=(0, -100), q=(0, 100), r=(0, 130)); new = [((-300, 0), (300, 0)), ((-300, 12), (300, 12))]
    known, ask, _, under = Town(spots, [("p", "q", "small"), ("q", "r", "small")], map=new).walk("p", "q", "r")
    check("새로 생긴 큰길은 지금 지도에서 찾음(두 줄이면 한 번)", len(ask) == 1 and ask[0][:2] == [92, 28] and not under, (ask, under))
    known, ask, _, under = Town(spots, [("p", "q", "small"), ("q", "r", "stairs")], map=[((-300, 60), (300, 60))]).walk("p", "q", "r")
    check("계단이 가까우면 육교나 지하보도로 봄", not ask and under == [[152, 16]], (ask, under))
    print(f"cross_check: {sum(RESULT)}/{len(RESULT)} 통과"); sys.exit(0 if all(RESULT) else 1)


if __name__ == "__main__":
    main()
