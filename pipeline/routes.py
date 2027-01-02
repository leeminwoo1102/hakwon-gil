#!/usr/bin/env python3
"""work/venues.json x 위험 격자 x 학교 정문 x 보행로 -> work/routes.json

위치를 확인한 학원마다 학원 앞 50m 격자의 위험 등급을 확인하고, 걸어갈 수 있는 거리의 초등학교 정문에서 학원까지
두 가지 경로를 찾습니다. 하나는 거리가 가장 짧은 최단경로, 다른 하나는 거리와 사고 위험(위험 격자, 신호등 없는 횡단보도,
확인이 필요한 큰길)을 함께 고려한 경로입니다. 위험 등급은 GROV 모델의 격자 등급입니다(1: 상위 3%, 2: 상위 7%, 3: 상위 20%).

두 번째 경로는 최단경로보다 확실히 나을 때만 안전경로로 안내합니다(worth()). 확인이 필요한 큰길을 더 건너야 하는 경로는 제외하고,
다음 네 가지 중 하나에 해당하는 경우입니다.
  gain 1  위험 상위 3% 구간이 10m 넘게 줄거나 완전히 없어지고, 신호등 없는 횡단보도가 늘지 않는 경우
  gain 2  신호등 없는 횡단보도가 줄고, 위험 상위 3% 구간이 10m 넘게 늘지 않는 경우
  gain 4  확인이 필요한 큰길을 덜 건너고, 위의 두 가지가 나빠지지 않는 경우
  gain 3  세 가지는 그대로이면서 위험 상위 7% 구간이 30m 넘게 줄어드는 경우
위험 구간이 1~2m만 줄거나, 한쪽이 줄어드는 대신 다른 쪽이 늘어나는 경로는 안내하지 않습니다.

큰길(OpenStreetMap의 trunk, primary, secondary)은 화면에 그리는 지도와 같은 자료를 씁니다(pipeline/bigroads.py). 경로를 찾을 때 길의 어느 쪽을 걷는지까지
나누어 탐색하고(Graph.safest), 찾은 경로가 큰길을 어디에서 건너는지는 pipeline/bigcross.py에서 정합니다. 횡단보도와 신호등은 보행로 그래프,
OpenStreetMap의 횡단보도 지점, 공공데이터(전국횡단보도표준데이터, 전국신호등표준데이터)를 함께 확인합니다(inputs/crossings.npz). 어느 자료에도 횡단보도나 신호등이
나와 있지 않은 큰길은 ‘확인이 필요한 큰길’로 세어 위치를 저장합니다(shortB, safeB).

위험 구간의 길이는 보행로를 12.5m 이하 조각으로 나누어 계산합니다. 조각의 양 끝이 속한 격자 중 높은 등급을 그 조각의 등급으로 정하고,
경로 탐색 비용과 표의 숫자, 그림의 붉은 구간에 모두 이 등급을 사용합니다(교차점 사이의 양 끝만 보면 중간에 지나는 격자를 놓칠 수 있습니다).
"""
import json, heapq, math, pathlib, gzip, collections, struct
import numpy as np
from pyproj import Transformer
import bigcross, bigroads
from bigcross import NONE, SEEN, UNLIT, LAMP, HALF

ROOT = pathlib.Path(__file__).resolve().parent.parent
SIDO_CODE = {"서울특별시": 11, "부산광역시": 26, "대구광역시": 27, "인천광역시": 28, "광주광역시": 29, "대전광역시": 30,
             "울산광역시": 31, "세종특별자치시": 36, "경기도": 41, "충청북도": 43, "충청남도": 44, "전라남도": 46,
             "경상북도": 47, "경상남도": 48, "제주특별자치도": 50, "강원특별자치도": 51, "전북특별자치도": 52}
MAX_WALK = 1200.0     # metres on foot from a school gate
SNAP = 70.0           # 학원이나 정문에서 이 거리 안에 길이 없으면 경로를 만들지 않음(m)
# 경로의 양 끝(doors). 학원 건물이나 학교의 어느 쪽으로 드나드는지는 자료에 없어, 가까운 길을 몇 곳까지 후보로 두고 경로가 가장 짧은 곳을 고름
DOORS = 3             # 후보로 두는 길의 수
ASIDE = 10.0          # 가장 가까운 길보다 이만큼(m) 안에 있는 길까지 후보
APART = 12.0          # 후보끼리 떨어져 있어야 하는 거리(m)
NEARER = 15.0         # 가장 가까운 교차점은 가장 가까운 길보다 이만큼(m) 안에 있을 때 후보에 넣음
MORE = 10.0           # 교차점 사이의 점은 교차점보다 이만큼(m) 넘게 짧을 때 고름
LAST = 1000.0         # 더 먼 교차점은 다른 후보에서 갈 수 없을 때만 고름(비교할 때 더하는 거리, m)
BEND = 8.0            # 두 교차점을 곧게 이은 선과 실제 길이 이만큼(m) 넘게 벌어지는 굽은 길에는 점을 추가하지 않음(교차점 사이를 곧게 그리므로 자리가 어긋남)
ALONE = 50            # 이어진 교차점이 이보다 적은 길(단지 안의 끊어진 길 등)은 후보에서 제외
PAST = 5.0            # 학원이나 정문을 이만큼(m) 넘게 지나치는 경로는 가장 가까운 자리에서 자름
WIDTH = {7: 9.0, 6: 3.5, 5: 2.0}   # 길의 종류별 폭의 절반(m, 어림값). 가까운 길을 찾을 때 길 가운데가 아니라 가장자리까지의 거리로 비교
SPEED = 1.0           # m/s, a child's walking pace
LEVEL_W = (0.0, 0.3, 1.0, 2.0)   # extra cost per metre by risk level 0..3
LIT = 10.0            # 한 번 건널 때 더하는 비용(m): 신호등 있는 횡단보도
TRIES = ((40.0, 80.0), (90.0, 150.0))   # (신호등 없는 횡단보도, 확인이 필요한 큰길). 첫 번째로 찾은 길이 worth()를 통과하지 못하면 덜 건너는 쪽으로 한 번 더 찾음
MAJOR = 7             # 보행로 그래프에서 큰길(trunk, primary, secondary)을 뜻하는 kind 값. 6은 그보다 작은 차도
ARM, WIDE = 40.0, 8.0 # 교차점에서 이 거리 안, 도로의 선에서 이 거리 안에 있는 횡단보도 지점은 그 도로를 건너는 횡단보도로 봄
TWIN = 32.0           # 나란한 큰길이 이 거리 안에 있으면 중앙분리대로 나뉜 한 길로 봄
ROUND = 28.0          # 교차점에서 이 거리 안에 차량 신호등이 있으면 신호등이 있는 교차로로 봄
CLOSED = 4            # 횡단보도가 없어 건너지 못하는 자리(split()이 큰길 중간에 추가한 점)
STEP = 12.5           # metres between the points a segment is sampled at
MAX_PIECES = 96
TO5179 = Transformer.from_crs(4326, 5179, always_xy=True)
TO4326 = Transformer.from_crs(5179, 4326, always_xy=True)


def worth(short, safe):
    """안전경로로 안내할 만한지 판단합니다: 0 아님, 1 위험 상위 3% 구간 감소, 2 신호등 없는 횡단보도 감소, 3 위험 상위 7% 구간 감소,
    4 확인이 필요한 큰길 감소."""
    d3, du, d2, db = (short[k] - safe[k] for k in ("l3", "unsig", "l2", "big"))
    if db < 0:
        return 0
    if (d3 >= 10 or (short["l3"] > 0 and safe["l3"] == 0)) and du >= 0:
        return 1
    if du >= 1 and d3 > -10:
        return 2
    if db >= 1 and du == 0 and d3 > -10:
        return 4
    if abs(d3) < 10 and du == 0 and d2 >= 30:
        return 3
    return 0


DT = {"u8": "<u1", "u16": "<u2", "u32": "<u4", "i16": "<i2", "i32": "<i4", "f32": "<f4", "f64": "<f8"}


def read_pack(path, columns):
    """보행로 그래프 파일(inputs/ped/*.bin)을 읽습니다: 헤더 16B, 열마다 (위치, 길이) 8B, 그다음 열 데이터."""
    buf = open(path, "rb").read()
    out = {}
    for i, col in enumerate(columns):
        off, ln = struct.unpack_from("<II", buf, 16 + 8 * i)
        a = np.frombuffer(buf, dtype=DT[col["dtype"]], count=ln // np.dtype(DT[col["dtype"]]).itemsize, offset=off)
        out[col["key"]] = a.reshape(-1, col["components"]) if col.get("components", 1) > 1 else a
    return out


class Cells:
    def __init__(self):
        z = np.load(ROOT / "inputs/cells.npz")
        key = z["gx"].astype(np.int64) * 1_000_000 + z["gy"].astype(np.int64)
        o = np.argsort(key)
        self.key = key[o]
        self.level = (4 - z["grade"][o]).astype(np.uint8)   # grade 1 -> level 3

    def level_at(self, x, y):
        k = (np.floor(np.asarray(x) / 50).astype(np.int64) * 1_000_000 + np.floor(np.asarray(y) / 50).astype(np.int64))
        i = np.searchsorted(self.key, k)
        i = np.clip(i, 0, len(self.key) - 1)
        return np.where(self.key[i] == k, self.level[i], 0).astype(np.uint8)

    def around(self, x, y, r):
        """(dx, dy, level) of graded cells whose centre lies within r metres of (x, y)."""
        gx0, gy0 = int(x // 50), int(y // 50)
        n = int(r // 50) + 1
        out = []
        for dx in range(-n, n + 1):
            for dy in range(-n, n + 1):
                cx, cy = (gx0 + dx) * 50 + 25, (gy0 + dy) * 50 + 25
                if math.hypot(cx - x, cy - y) <= r:
                    lv = int(self.level_at(cx, cy))
                    if lv:
                        out.append((dx, dy, lv))
        return out


class Points:
    """횡단보도와 신호등의 위치(inputs/crossings.npz. OpenStreetMap과 공공데이터를 합친 것으로 tools/crossings.py에서 생성)."""
    marks = lamps = None

    def __init__(self):
        if Points.marks is None:
            z = np.load(ROOT / "inputs/crossings.npz"); Points.marks, Points.lamps = collections.defaultdict(list), collections.defaultdict(list)
            for x, y, v in zip((z["x"] * 0.1).tolist(), (z["y"] * 0.1).tolist(), z["sig"].tolist()):
                Points.marks[(int(x // 50), int(y // 50))].append((x, y, v))
            for x, y, v in zip((z["lx"] * 0.1).tolist(), (z["ly"] * 0.1).tolist(), z["walk"].tolist()):
                Points.lamps[(int(x // 50), int(y // 50))].append((x, y, v))

    @staticmethod
    def near(box, x, y):
        bx, by = int(x // 50), int(y // 50)
        return [p for i in range(bx - 1, bx + 2) for j in range(by - 1, by + 2) for p in box.get((i, j), ())]

    def junction(self, x, y):
        """(x, y)의 교차로에 차량 신호등이 있는지"""
        return any(not walk and math.hypot(px - x, py - y) <= ROUND for px, py, walk in self.near(self.lamps, x, y))

    def on(self, x, y, th, reach):
        """(x, y)에서 각도 th로 뻗은 도로의 reach(m) 안에 있는 횡단보도: NONE, SEEN, UNLIT, LAMP 중 하나"""
        c, s = math.cos(th), math.sin(th); found = [v for px, py, v in self.near(self.marks, x, y)
                                                    if -2 <= (px - x) * c + (py - y) * s <= reach and abs((py - y) * c - (px - x) * s) <= WIDE]
        if not found:
            return NONE
        if 2 in found or self.junction(x, y) or any(walk and -6 <= (px - x) * c + (py - y) * s <= reach + 4 and abs((py - y) * c - (px - x) * s) <= 2 * WIDE
                                                    for px, py, walk in self.near(self.lamps, x, y)):
            return LAMP
        return UNLIT if 1 in found else SEEN

    def lit(self, a, b):
        """보행로로 그려진 횡단보도 a-b에 신호등이 있는지. 가장 가까운 횡단보도(8m)에 신호등이 있다고 적혀 있거나, 횡단보도의 양 끝(7m)에 보행 신호등이 있는 경우"""
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); u, v = b[0] - a[0], b[1] - a[1]; l2 = u * u + v * v or 1.0
        def off(p):
            t = max(0.0, min(1.0, ((p[0] - a[0]) * u + (p[1] - a[1]) * v) / l2)); return math.hypot(a[0] + u * t - p[0], a[1] + v * t - p[1])
        known = min(((off(p), p[2]) for p in self.near(self.marks, *m) if p[2]), default=(99, 0))
        return known[0] <= 8 and known[1] == 2 or all(any(walk and math.hypot(px - e[0], py - e[1]) <= 7 for px, py, walk in self.near(self.lamps, *e)) for e in (a, b))


class Graph:
    roads = None                            # 지금 지도의 큰길(pipeline/bigroads.py). 모든 시도에서 함께 사용

    def __init__(self, code, cells):
        cols = json.load(open(ROOT / "inputs/ped/columns.json"))["columns"]
        g = read_pack(ROOT / f"inputs/ped/{code}.bin", cols)
        self.x = g["x"].astype(np.float64) * 0.01
        self.y = g["y"].astype(np.float64) * 0.01
        self.row = g["rowPtr"].tolist(); self.col = g["col"].tolist(); self.len = g["len"].tolist()
        self.flags = g["flags"].tolist(); self.n0 = len(self.x)      # 지도에 있는 교차점의 수. 그 뒤의 번호는 split()이 추가한 점
        self.cells = cells; points = self.points = Points()
        # 선분마다 12.5m 이하 조각으로 나눠 등급별 길이 비율 f1(상위 20%), f2(상위 7%), f3(상위 3%)과 비용 가중치 w를 계산
        row, col = g["rowPtr"].astype(np.int64), g["col"].astype(np.int64)
        src = np.repeat(np.arange(len(self.x)), np.diff(row))
        dx, dy = self.x[col] - self.x[src], self.y[col] - self.y[src]
        k = np.clip(np.ceil(np.hypot(dx, dy) / STEP).astype(np.int64), 1, MAX_PIECES)
        off = np.concatenate(([0], np.cumsum(k + 1)))
        arc = np.repeat(np.arange(len(col)), k + 1)
        t = (np.arange(off[-1]) - off[arc]) / k[arc]
        lv = cells.level_at(self.x[src][arc] + dx[arc] * t, self.y[src][arc] + dy[arc] * t)
        same = arc[:-1] == arc[1:]
        piece_arc, piece_lv = arc[:-1][same], np.maximum(lv[:-1], lv[1:])[same]
        f = [np.bincount(piece_arc[piece_lv == L], minlength=len(col)) / k for L in (1, 2, 3)]
        self.f1, self.f2, self.f3 = (a.tolist() for a in f)
        self.w = (f[0] * LEVEL_W[1] + f[1] * LEVEL_W[2] + f[2] * LEVEL_W[3]).tolist()
        self.xl = self.x.tolist(); self.yl = self.y.tolist()
        self.box = collections.defaultdict(list)
        for i, (a, b) in enumerate(zip((self.x // 100).astype(int).tolist(), (self.y // 100).astype(int).tolist())):
            self.box[(a, b)].append(i)
        # 큰길이 두 갈래 이상 만나는 교차점: 큰길이 나가는 각도(오름차순)와, 그 도로를 건너는 횡단보도. 이 각도들이 교차점을 칸으로 나눔
        big = self.big(g["kind"], src, col)
        self.kind = np.where(big, MAJOR, np.minimum(g["kind"], MAJOR - 1)).tolist(); twin = self.twin = self.twins(big, src, col).tolist()
        zebra = (g["kind"] == 1) | ((g["flags"] & 2) > 0); self.striped = zebra.tolist()      # 횡단보도를 이루는 선분
        self.zebra = set(src[zebra].tolist()) | set(col[zebra].tolist())      # 횡단보도가 보행로로 그려진 교차점
        # 신호등 표시가 없는 횡단보도를 다른 자료(OpenStreetMap의 횡단보도 지점, 공공데이터)에서 한 번 더 확인
        for a in np.nonzero((g["flags"] & 6) == 2)[0].tolist():
            n, m = int(src[a]), int(col[a])
            if points.lit((self.xl[n], self.yl[n]), (self.xl[m], self.yl[m])):
                self.flags[a] |= 4
        self.walls, self.lamps, self.arms = {}, {}, {}
        for n in sorted(set(src[big].tolist())):
            arms = sorted((self.angle(n, self.col[a]), self.len[a], a) for a in range(self.row[n], self.row[n + 1]) if self.kind[a] == MAJOR)
            lamps = [points.on(self.xl[n], self.yl[n], t, min(ARM, d)) for t, d, _ in arms]
            if n in self.zebra:             # 횡단보도가 보행로로 그려진 곳: 그 선분의 신호등 표시와 교차로의 차량 신호등도 함께 확인
                lit = any(self.flags[a] & 6 == 6 for a in range(self.row[n], self.row[n + 1])) or points.junction(self.xl[n], self.yl[n])
                lamps = [max(lamps + [LAMP if lit else SEEN])] * len(arms)
            self.arms[n] = [(t, self.col[a], k, twin[a]) for (t, _, a), k in zip(arms, lamps)]      # 팔마다 (각도, 이웃 교차점, 횡단보도의 종류, 건너편 선까지의 거리)
            if len(arms) > 1:
                self.walls[n], self.lamps[n] = [t for t, _, _ in arms], lamps
        # 학원과 정문을 이을 수 있는 선분. 계단과 횡단보도, 굽은 길(활꼴로 보았을 때의 높이가 BEND를 넘는 길), 다른 길과 끊어진 길은 제외
        chord = np.hypot(dx, dy); bow = chord * np.sqrt(0.375 * np.maximum(g["len"] / np.maximum(chord, 0.1) - 1, 0)); self.lone = self.pieces(src, col) < ALONE
        e = np.nonzero((src < col) & (g["kind"] != 1) & ((g["flags"] & 3) == 0) & (chord > 8) & (bow < BEND) & ~self.lone[src])[0]
        m = np.ceil(chord[e] / 40).astype(np.int64); off = np.concatenate(([0], np.cumsum(m + 1))); at = np.repeat(np.arange(len(e)), m + 1); t = (np.arange(off[-1]) - off[at]) / m[at]; a = e[at]
        key = ((self.x[src[a]] + dx[a] * t) // 80).astype(np.int64) * 1000000 + ((self.y[src[a]] + dy[a] * t) // 80).astype(np.int64); order = np.argsort(key, kind="stable")
        self.ekey, self.earc, self.src, self.dst = key[order], a[order], src, col; self.half = np.array([WIDTH.get(k, 1.0) for k in range(MAJOR + 1)])[np.array(self.kind)]
        self.extra, self.alias, self.on, self.spots, self.between = {}, {}, {}, {}, {}

    def doors(self, x, y):
        """학원이나 정문의 실제 위치 (x, y)에서 걷기 시작할 수 있는 후보: {교차점이나 split()이 추가한 점: 비교할 때 더하는 거리}.
        main()에서 경로의 길이와 더해 가장 짧은 후보를 고릅니다. SNAP 안에 길이 없으면 빈 사전"""
        at = (round(x, 1), round(y, 1))
        if at not in self.spots:
            bx, by = int(x // 80), int(y // 80); out, seen, found = {}, [], []; n = self.snap(x, y); near = SNAP
            for i in range(bx - 1, bx + 2):
                lo, hi = np.searchsorted(self.ekey, (i * 1000000 + by - 1, i * 1000000 + by + 2)); found.append(self.earc[lo:hi])
            a = np.unique(np.concatenate(found))
            if len(a):
                x0, y0 = self.x[self.src[a]], self.y[self.src[a]]; dx, dy = self.x[self.dst[a]] - x0, self.y[self.dst[a]] - y0
                t = np.clip(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy), 0, 1); px, py = x0 + dx * t, y0 + dy * t; d = np.hypot(px - x, py - y); edge = np.maximum(d - self.half[a], 0) + d * 0.01
                for j in np.argsort(edge, kind="stable").tolist():
                    if d[j] > SNAP or edge[j] > edge.min() + ASIDE or len(seen) == DOORS:
                        break
                    if all(math.hypot(px[j] - u, py[j] - v) > APART for u, v in seen):
                        seen.append((px[j], py[j])); near = min(near, float(d[j])); p = self.split(int(a[j]), float(t[j])); out[p] = min(out.get(p, LAST), float(d[j]) + (MORE if p >= self.n0 else 0))
            if n >= 0:
                d = math.hypot(self.xl[n] - x, self.yl[n] - y); out[n] = min(out.get(n, 2 * LAST), d if d <= near + NEARER else d + LAST)
            self.spots[at] = out
        return self.spots[at]

    def pieces(self, src, col):
        """교차점마다, 길로 이어진 교차점이 모두 몇 개인지"""
        top = np.arange(len(self.x))
        while True:                                                   # 이어진 것끼리 가장 작은 번호로 맞춤
            low = top.copy(); np.minimum.at(low, src, top[col]); np.minimum.at(low, top, low.copy()); low = low[low]
            if (low == top).all():
                return np.bincount(top, minlength=len(top))[top]
            top = low

    def split(self, a, t):
        """선분 a(u → v)를 t : 1 - t로 나누는 점을 추가합니다. 지도의 선분은 그대로 두고 이 점을 드나드는 선분만 더하므로 다른 경로는 달라지지 않습니다."""
        u, v = int(self.src[a]), int(self.dst[a]); l = math.hypot(self.xl[v] - self.xl[u], self.yl[v] - self.yl[u]); t = round(t, 3)
        if min(t, 1 - t) * l < 4:
            return u if t < 0.5 else v                                # 교차점 바로 옆이면 교차점
        for z, q in self.on.get((u, v, a), ()):
            if z == t:
                return q
        b = min((c for c in range(self.row[v], self.row[v + 1]) if self.col[c] == u), key=lambda c: (self.kind[c] != self.kind[a], abs(self.len[c] - self.len[a])))
        p = len(self.xl); self.xl.append(self.xl[u] + (self.xl[v] - self.xl[u]) * t); self.yl.append(self.yl[u] + (self.yl[v] - self.yl[u]) * t)
        def link(n, m, base, part):
            k = max(1, min(MAX_PIECES, math.ceil(math.hypot(self.xl[m] - self.xl[n], self.yl[m] - self.yl[n]) / STEP))); xs, ys = (np.linspace(q[n], q[m], k + 1) for q in (self.xl, self.yl))
            lv = self.cells.level_at(xs, ys); lv = np.maximum(lv[:-1], lv[1:]); f = [float((lv == i).mean()) for i in (1, 2, 3)]
            self.between[(n, m)] = len(self.len); self.extra.setdefault(n, []).append(len(self.len)); self.col.append(m); self.len.append(self.len[base] * part); self.flags.append(self.flags[base]); self.kind.append(self.kind[base]); self.twin.append(self.twin[base]); self.striped.append(False)
            for q, z in zip((self.f1, self.f2, self.f3), f): q.append(z)
            self.w.append(sum(z * w for z, w in zip(f, LEVEL_W[1:])))
        link(u, p, a, t); link(p, v, a, 1 - t); link(v, p, b, 1 - t); link(p, u, b, t); self.alias[(u, p)], self.alias[(v, p)] = v, u      # alias: u에서 p로 가는 것은 v 쪽으로 가는 것
        for s, q in self.on.setdefault((u, v, a), []):                # 같은 선분 위에 이미 있는 점과는 곧바로 이음
            back, fore = (a, b) if s > t else (b, a); link(p, q, back, abs(s - t)); link(q, p, fore, abs(s - t)); self.alias[(p, q)], self.alias[(q, p)] = (v, u) if s > t else (u, v)
        self.on[(u, v, a)].append((t, p))
        if self.kind[a] == MAJOR:                                     # 큰길 위의 점: 두 방향과, 15m 안에 횡단보도가 있으면 그 종류. 없으면 이 자리에서는 건너지 못함(CLOSED)
            arms = sorted((self.angle(p, m), m, c) for m, c in ((u, b), (v, a))); seen = [self.points.on(self.xl[p], self.yl[p], th, min(15.0, math.hypot(self.xl[m] - self.xl[p], self.yl[m] - self.yl[p]))) for th, m, _ in arms]
            self.arms[p] = [(th, m, k, self.twin[c]) for (th, m, c), k in zip(arms, seen)]; self.walls[p], self.lamps[p] = [th for th, _, _ in arms], [CLOSED if k == NONE else k for k in seen]
        return p

    def cut(self, nodes, arcs, x, y):
        """경로의 끝이 목적지 (x, y)를 지나쳐 다음 교차점까지 이어지면, 마지막 160m 가운데 목적지에서 가장 가까운 자리에서 자릅니다."""
        past, best = 0.0, (math.hypot(self.xl[nodes[-1]] - x, self.yl[nodes[-1]] - y) - 3, 0.0, None, 0.0)
        for k in range(len(arcs) - 1, -1, -1):
            n, m = nodes[k], nodes[k + 1]; x0, y0 = self.xl[n], self.yl[n]; dx, dy = self.xl[m] - x0, self.yl[m] - y0; l = math.hypot(dx, dy)
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / (l * l))) if l else 0.0; d = math.hypot(x0 + dx * t - x, y0 + dy * t - y)
            if d < best[0]:
                best = (d, past + l * (1 - t), k, t)
            past += l
            if past > 160:
                break
        _, past, k, t = best
        if k is None or past < PAST:
            return nodes, arcs
        a = arcs[k]
        if a >= len(self.src) or self.flags[a] & 3 or self.striped[a]:      # 횡단보도나 계단 위에서는 자르지 않고 그 선분의 끝에서
            p = nodes[k + 1] if t > 0 else nodes[k]
        else:
            p = self.split(a, t if int(self.src[a]) == nodes[k] else 1 - t)      # path()와 trace()의 선분은 학원에서 정문 쪽으로 향함
        if p == nodes[k]:
            return nodes[:k + 1], arcs[:k]
        return (nodes[:k + 2], arcs[:k + 1]) if p == nodes[k + 1] else (nodes[:k + 1] + [p], arcs[:k] + [self.between[(nodes[k], p)]])

    def fit(self, nodes, arcs, gate, door):
        """경로의 양 끝을 학원과 정문에서 가장 가까운 자리에 맞춥니다. 거꾸로 걷는 선분은 pair()로 찾습니다."""
        n, a = self.cut(nodes, arcs, *door)
        r, b = self.cut(n[::-1], [self.pair(n[i], n[i + 1], z) for i, z in enumerate(a)][::-1], *gate)
        if sum(self.len[z] for z in b) < 30:
            return nodes, arcs
        return r[::-1], [self.pair(r[i], r[i + 1], z) for i, z in enumerate(b)][::-1]

    def pair(self, n, m, a):
        """n에서 m으로 가는 선분 a를 반대로 걷는 선분"""
        if (m, n) in self.between:
            return self.between[(m, n)]
        return min((c for c in range(self.row[m], self.row[m + 1]) if self.col[c] == n), key=lambda c: (self.kind[c] != self.kind[a], abs(self.len[c] - self.len[a])))

    def out(self, u, src):
        """교차점 u에서 나가는 선분. split()이 추가한 점은 경로가 시작하거나 끝나는 곳일 뿐이므로, 시작점 src가 아니면 지나가지 않습니다."""
        if u >= self.n0:
            return self.extra[u] if u == src else ()
        arcs = range(self.row[u], self.row[u + 1]); return [*arcs, *self.extra[u]] if u in self.extra else arcs

    def big(self, kind, src, col):
        """선분마다 큰길인지. 지금의 지도에서 큰길과 겹치는 차도를 큰길로 봅니다. 그래프에서도 큰길이던 선분(kind 7)은 그사이 한 줄이 두 줄로 나뉘어 그려졌거나
        굽은 길을 곧은 선분으로 이은 곳이 많아 24m 안에 큰길이 있으면 그대로 두고, 아니던 차도(kind 6)는 9m 안에서 나란한 것만 큰길로 바꿉니다.
        지도를 받지 못한 곳은 그래프의 등급을 그대로 씁니다."""
        Graph.roads = Graph.roads or bigroads.BigRoads(); out = kind == MAJOR
        for k, at, side, turn in ((MAJOR, (0, 0.2, 0.5, 0.8, 1), 24.0, math.pi), (MAJOR - 1, (0.2, 0.5, 0.8), 9.0, bigroads.TURN)):
            e = np.nonzero(kind == k)[0]; x, y = self.x[src[e]], self.y[src[e]]; dx, dy = self.x[col[e]] - x, self.y[col[e]] - y
            m = Graph.roads.covers(x + dx / 2, y + dy / 2); e, x, y, dx, dy = (a[m] for a in (e, x, y, dx, dy))
            hits = lambda lines, side, turn: sum(np.isfinite(lines.along(x + dx * t, y + dy * t, np.arctan2(dy, dx), side, turn)).astype(int) for t in at)
            out[e] = (hits(Graph.roads, side, turn) >= 2) & ~((hits(Graph.roads.links, 9.0, bigroads.TURN) >= 2) & (hits(Graph.roads, 9.0, bigroads.TURN) < 2))      # 연결로는 제외
        return out

    def twins(self, big, src, col):
        """큰길 선분마다 중앙분리대 건너편 선까지의 거리(m). 왼쪽이면 양수, 오른쪽이면 음수, 선이 한 줄인 길이면 0"""
        e = np.nonzero(big)[0]; x, y = self.x[src[e]], self.y[src[e]]; dx, dy = self.x[col[e]] - x, self.y[col[e]] - y; out = np.zeros(len(big))
        lines = bigroads.Lines(np.stack([x, y, x + dx, y + dy], 1)); found = np.stack([lines.along(x + dx * t, y + dy * t, np.arctan2(dy, dx), TWIN, least=4.0) for t in (0.25, 0.5, 0.75)])
        sure = np.isfinite(found).sum(0) >= 2; out[e[sure]] = np.nanmedian(found[:, sure], axis=0)
        return out

    def is_big(self, a):
        return self.kind[a] == MAJOR

    def beyond(self, n, th):
        """횡단보도의 반대쪽 절반의 길이: 교차점 n에서 각도 th의 맞은편으로 뻗은 횡단보도 선분. 없으면 HALF"""
        best = [(abs((self.angle(n, self.col[a]) - th) % (2 * math.pi) - math.pi), self.len[a]) for a in range(self.row[n], self.row[n + 1]) if self.striped[a]] if n < self.n0 else []
        return min(14.0, min(best)[1]) if best and min(best)[0] < 0.8 else HALF

    def snap(self, x, y):
        """SNAP 안에서 (x, y)에 가장 가까운 교차점. 다른 길과 끊어진 곳은 그것밖에 없을 때만 고릅니다. 없으면 -1"""
        bx, by = int(x // 100), int(y // 100)
        best = (True, SNAP, -1)
        for i in range(bx - 1, bx + 2):
            for j in range(by - 1, by + 2):
                for n in self.box.get((i, j), ()):
                    d = math.hypot(self.xl[n] - x, self.yl[n] - y)
                    if d < SNAP and (bool(self.lone[n]), d, n) < best:
                        best = (bool(self.lone[n]), d, n)
        return best[2]

    def tree(self, src):
        """학원 앞 src에서 시작하는 다익스트라 탐색: 거리만 고려한 최단경로(최대 MAX_WALK)."""
        col, ln = self.col, self.len
        dist = {src: 0.0}; prev = {}; arc = {}
        pq = [(0.0, src)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist.get(u, 1e18):
                continue
            for a in self.out(u, src):
                v = col[a]; nd = d + ln[a]
                if nd <= MAX_WALK and nd < dist.get(v, 1e18):
                    dist[v] = nd; prev[v] = u; arc[v] = a
                    heapq.heappush(pq, (nd, v))
        return dist, prev, arc

    # ---- 큰길의 어느 쪽을 걷는지: 교차점을 큰길 사이의 칸으로 나눔 ----
    def angle(self, n, m):
        return math.atan2(self.yl[m] - self.yl[n], self.xl[m] - self.xl[n])

    def part(self, n, th):
        """교차점 n에서 각도 th 쪽이 몇 번째 칸인지. 큰길이 지나지 않는 교차점은 칸이 하나(0)입니다."""
        w = self.walls.get(n)
        return sum(1 for t in w if th > t) % len(w) if w else 0

    def parts(self, n):
        return len(self.walls.get(n, ())) or 1

    def ends(self, a, n, m):
        """선분 a(n → m)를 걸을 때 (n에서 떠나는 칸, m에 닿는 칸). 큰길을 따라 걸으면 왼쪽과 오른쪽 두 가지입니다."""
        if self.kind[a] != MAJOR:
            return ((self.part(n, self.angle(n, m)), self.part(m, self.angle(m, n))),)
        def sides(u, v):                       # u에서 v를 볼 때의 왼쪽 칸과 오른쪽 칸
            w = self.walls.get(u)
            if not w:
                return 0, 0
            th = self.angle(u, v); j = min(range(len(w)), key=lambda i: abs(w[i] - th))
            return (j + 1) % len(w), j
        (l1, r1), (l2, r2) = sides(n, m), sides(m, n)
        return (l1, r2), (r1, l2)

    def standing(self, n, x, y):
        """실제 위치 (x, y)가 교차점 n의 어느 칸에 있는지. 교차점에서 4m 안이면 정하지 않습니다(None)."""
        if n not in self.walls or math.hypot(x - self.xl[n], y - self.yl[n]) < 4:
            return None
        return self.part(n, math.atan2(y - self.yl[n], x - self.xl[n]))

    def safest(self, src, side, unlit, big):
        """학원 앞 src의 side 칸에서 시작하는 탐색: 거리, 위험 격자, 횡단보도, 큰길을 함께 고려합니다.
        큰길을 건너 옆 칸으로 갈 때는 그 도로의 횡단보도에 따라 LIT, unlit, big을 더합니다."""
        col, ln, fl, w, walls, striped = self.col, self.len, self.flags, self.w, self.walls, self.striped
        dist, real, prev, pq = {}, {}, {}, []
        for i in range(self.parts(src)):
            if side is None or i == side:
                dist[(src, i)] = real[(src, i)] = 0.0; pq.append((0.0, src, i))
        while pq:
            d, u, i = heapq.heappop(pq); at = (u, i)
            if d > dist.get(at, 1e18):
                continue
            k = len(walls.get(u, ())); came = k and at in prev and prev[at][1] >= 0 and striped[prev[at][1]]; price = (big, unlit, unlit, LIT, math.inf)
            for j, arm in (((i + 1) % k, i), ((i - 1) % k, (i - 1) % k)) if k else ():      # 큰길을 건너 옆 칸으로
                if j != i:
                    nd = d + price[self.lamps[u][arm]] * (0.5 if self.arms[u][arm][3] else 1.0)      # 중앙분리대로 나뉜 길은 두 줄을 건너므로 절반씩
                    if nd < dist.get((u, j), 1e18):
                        dist[(u, j)] = nd; real[(u, j)] = real[at]; prev[(u, j)] = (at, -1); heapq.heappush(pq, (nd, u, j))
            for a in self.out(u, src):
                v = col[a]; r = real[at] + ln[a]; f = fl[a]
                if r > MAX_WALK * 1.6:
                    continue
                base = d + ln[a] * (1.0 + w[a]) * (2.0 if f & 32 else 1.0) + ((LIT if f & 4 else unlit) if f & 2 and not k and v not in walls else 0.0)
                for here, there in (self.ends(a, u, v) if k or v in walls else ((0, 0),)):
                    nd = base
                    if k and striped[a]:                       # 큰길 위의 횡단보도로 나감: 횡단보도로 들어왔거나 건너편으로 나가면 큰길을 건넌 것
                        nd += price[max(self.lamps[u])] * (0.5 if self.arms[u][0][3] else 1.0) if came or here != i else 0.0
                    elif here != i:
                        continue
                    if nd < dist.get((v, there), 1e18):
                        dist[(v, there)] = nd; real[(v, there)] = r; prev[(v, there)] = (at, a); heapq.heappush(pq, (nd, v, there))
        return dist, prev

    def trace(self, dst, side, dist, prev):
        """safest()의 결과에서 학교 정문 dst(side 칸)까지의 경로. 닿지 못하면 None"""
        ends = [(dist[(dst, i)], i) for i in range(self.parts(dst)) if (dst, i) in dist and (side is None or i == side)]
        if not ends:
            return None
        at = (dst, min(ends)[1]); nodes, arcs = [dst], []
        while at in prev:
            at, a = prev[at]
            if a >= 0:
                nodes.append(at[0]); arcs.append(a)
        return nodes, arcs

    def path(self, dst, prev, arc):
        nodes, arcs = [dst], []
        while nodes[-1] in prev:
            arcs.append(arc[nodes[-1]]); nodes.append(prev[nodes[-1]])
        return nodes, arcs          # from the school gate back to the academy door

    def small(self, nodes, k, a):
        """작은 길을 건너는 횡단보도인지. 큰길을 건너는 횡단보도는 bigcross.py에서 셈"""
        return self.flags[a] & 2 and nodes[k] not in self.walls and nodes[k + 1] not in self.walls

    def measure(self, nodes, arcs):
        m = {"len": 0.0, "l3": 0.0, "l2": 0.0, "l1": 0.0, "cross": 0, "unsig": 0, "nosw": 0.0}
        for k, a in enumerate(arcs):
            L = self.len[a]; f = self.flags[a]
            m["len"] += L
            m["l3"] += L * self.f3[a]; m["l2"] += L * self.f2[a]; m["l1"] += L * self.f1[a]
            if self.small(nodes, k, a):
                m["cross"] += 1
                if not f & 4:
                    m["unsig"] += 1
            if f & 32:
                m["nosw"] += L
        out = {k: (int(round(v)) if isinstance(v, float) else v) for k, v in m.items()}
        out["min"] = max(1, int(round(m["len"] / SPEED / 60)))
        return out

    def crossings(self, nodes, arcs):
        """횡단보도마다 [정문에서 횡단보도 시작까지 m, 횡단 길이 m, 신호등이 있으면 1 없으면 0]. 정문에서 가까운 순서입니다.
    거리는 line()과 같은 기준(교차점 사이 직선거리)이고, 개수는 measure()의 cross와 같습니다(횡단보도 선분 하나가 한 곳)."""
        out, cum = [], 0.0
        for k, a in enumerate(arcs):
            d = math.hypot(self.xl[nodes[k + 1]] - self.xl[nodes[k]], self.yl[nodes[k + 1]] - self.yl[nodes[k]])
            if self.small(nodes, k, a):
                out.append([int(round(cum)), max(1, int(round(d))), 1 if self.flags[a] & 4 else 0])
            cum += d
        return out

    def line(self, nodes):
        """경로의 점 [경도, 위도, 등급]. 선분을 measure와 같은 조각으로 나눈 점 중 교차점과 등급이 바뀌는 앞뒤 점만 남깁니다.
    이웃한 두 점 중 높은 등급이 그 사이 구간의 등급입니다(그림과 표에서 같은 값을 사용)."""
        xs, ys, node = [], [], []
        for a, b in zip(nodes, nodes[1:]):
            dx, dy = self.xl[b] - self.xl[a], self.yl[b] - self.yl[a]
            k = max(1, min(MAX_PIECES, math.ceil(math.hypot(dx, dy) / STEP)))
            for i in range(k):
                xs.append(self.xl[a] + dx * i / k); ys.append(self.yl[a] + dy * i / k); node.append(i == 0)
        xs.append(self.xl[nodes[-1]]); ys.append(self.yl[nodes[-1]]); node.append(True)
        lv = self.cells.level_at(xs, ys).tolist()
        keep = [i for i in range(len(xs)) if node[i] or lv[i] != lv[i - 1] or (i + 1 < len(xs) and lv[i] != lv[i + 1])]
        lon, lat = TO4326.transform([xs[i] for i in keep], [ys[i] for i in keep])
        return [[round(a, 5), round(b, 5), lv[i]] for a, b, i in zip(lon, lat, keep)]


def count(g, m, nodes, arcs, gate, door):
    """큰길을 건너는 곳을 measure()의 결과 m에 더합니다: 횡단보도는 cross와 unsig에, 확인할 곳은 big에. 횡단보도, 큰길, 걷는 쪽, 육교나 지하보도의 위치를 돌려줍니다."""
    known, big, sides, under = bigcross.Walk(g, nodes, arcs, gate, door).result()
    m["cross"] += len(known); m["unsig"] += sum(1 for x in known if not x[2]); m["big"] = len(big)
    return sorted(g.crossings(nodes, arcs) + known), big, sides, under


def main():
    cells = Cells()
    V = json.load(open(ROOT / "work/venues.json", encoding="utf-8"))
    venues = V["venues"]
    bigroads.update({(v["lon"], v["lat"]) for v in venues}, limit=240)      # 새로 추천된 학원 근처의 지도만 추가로 받음
    gates = np.load(ROOT / "inputs/school_gates.npz")
    schools = json.load(gzip.open(ROOT / "inputs/schools.json.gz", "rt", encoding="utf-8"))
    gbox = collections.defaultdict(list)
    for i, (x, y) in enumerate(zip(gates["x"].tolist(), gates["y"].tolist())):
        gbox[(int(x // 1000), int(y // 1000))].append(i)
    gx_, gy_, gf_ = gates["x"].tolist(), gates["y"].tolist(), gates["facility"].tolist()

    # one place = one record, even when several questions named it
    places = {}
    for v in venues:
        places.setdefault((round(v["lat"], 5), round(v["lon"], 5), v["store"]), []).append(v)
    by_sido = collections.defaultdict(list)
    for k, lst in places.items():
        by_sido[lst[0]["sido"]].append((k, lst))

    out, stat = [], collections.Counter()
    for sido, items in sorted(by_sido.items()):
        code = SIDO_CODE.get(sido)
        if not code:
            continue
        g = Graph(code, cells)
        for (lat, lon, store), lst in items:
            x, y = TO5179.transform(lon, lat)
            door = cells.around(x, y, 75.0)
            rec = {"key": lst[0]["slug"], "x": round(x, 1), "y": round(y, 1), "lat": lat, "lon": lon,
                   "door": max([c[2] for c in door], default=0), "here": int(cells.level_at(x, y)), "routes": []}
            stat["places"] += 1
            doors = g.doors(x, y)
            if not doors:
                stat["no_node"] += 1
                out.append((lst, rec)); continue
            near = []
            bx, by = int(x // 1000), int(y // 1000)
            for i in range(bx - 1, bx + 2):
                for j in range(by - 1, by + 2):
                    for gi in gbox.get((i, j), ()):
                        if math.hypot(gx_[gi] - x, gy_[gi] - y) <= 950:
                            near.append(gi)
            if not near:
                stat["no_school_near"] += 1
                out.append((lst, rec)); continue
            # 학교마다 정문 앞의 후보와 학원 앞의 후보를 모두 이어 보고 가장 짧은 것을 고름. LAST를 더한 후보는 다른 후보로 갈 수 없는 학교에만 사용
            gates_ = {gi: g.doors(gx_[gi], gy_[gi]) for gi in near}
            trees, found, best = {}, {}, {}                # found: 안전경로 탐색 결과. 필요할 때 한 번만 계산
            for last in (False, True):
                left = [gi for gi in near if gf_[gi] not in best]
                for src, o1 in doors.items() if left else ():
                    if o1 >= LAST and not last:
                        continue
                    trees[src] = trees.get(src) or g.tree(src)
                    for gi in left:
                        for n, o2 in gates_[gi].items():
                            d = trees[src][0].get(n, 0); f = gf_[gi]
                            if d >= 30 and (o2 < LAST or last) and d + o1 + o2 < best.get(f, (math.inf,))[0]:
                                best[f] = (d + o1 + o2, d, src, n, gi)
            for f, (_, _, src, n, gi) in sorted(best.items(), key=lambda t: t[1][1])[:4]:
                _, p1, a1 = trees[src]; spot = (gx_[gi], gy_[gi]), (x, y)
                n1, arcs1 = g.fit(*g.path(n, p1, a1), *spot)
                n, src = n1[0], n1[-1]; gate, here = g.standing(n, *spot[0]), g.standing(src, *spot[1])      # 안전경로도 최단경로와 같은 곳에서 시작하고 끝남
                short = g.measure(n1, arcs1)
                x1, big1, side1, under1 = count(g, short, n1, arcs1, *spot)
                # 직선거리: 보행로가 끊겨 크게 우회하는 경로(길이가 직선거리의 2.5배를 넘고 150m 넘게 더 걷는 경로)를 구분하는 데 사용
                crow = int(round(math.hypot(g.xl[n1[0]] - g.xl[n1[-1]], g.yl[n1[0]] - g.yl[n1[-1]])))
                route = {"school": schools[str(f)]["id"], "schoolName": schools[str(f)]["name"],
                         "short": short, "shortLine": g.line(n1), "shortX": x1, "shortB": big1, "shortE": side1, "shortU": under1, "crow": crow,
                         "round": bool(short["len"] > 2.5 * crow and short["len"] - crow > 150)}
                for cost in TRIES:
                    if (src, cost) not in found or not any((n, i) in found[src, cost][0] for i in range(g.parts(n))):      # n이 지난번 탐색 뒤에 추가한 점이면 다시 탐색
                        found[src, cost] = g.safest(src, here, *cost)
                    way = g.trace(n, gate, *found[src, cost])
                    if not way or way[0] == n1:
                        continue
                    safe = g.measure(*way)
                    x2, big2, side2, under2 = count(g, safe, *way, *spot)
                    gain = worth(short, safe)
                    if gain:
                        route.update(safe=safe, safeLine=g.line(way[0]), safeX=x2, safeB=big2, safeE=side2, safeU=under2, gain=gain)
                        break
                rec["routes"].append(route)
                stat["routes"] += 1
            if rec["routes"]:
                stat["with_school"] += 1
                seen = {}
                for r in rec["routes"]:
                    for ln in (r["shortLine"], r.get("safeLine", [])):
                        for lo, la, _ in ln[::2]:
                            px, py = TO5179.transform(lo, la)
                            for dx, dy, lv in cells.around(px, py, 60.0):
                                seen[(int(px // 50) + dx, int(py // 50) + dy)] = lv
                ox, oy = int(x // 50), int(y // 50)
                rec["cells"] = [[cx - ox, cy - oy, lv] for (cx, cy), lv in sorted(seen.items())]
            out.append((lst, rec))
    res = []
    for lst, rec in out:
        res.append({"venues": lst, **rec})
    json.dump({"week": V["week"], "places": res}, open(ROOT / "work/routes.json", "w", encoding="utf-8"), ensure_ascii=False)
    print(dict(stat))


if __name__ == "__main__":
    main()
