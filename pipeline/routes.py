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
SNAP = 70.0           # metres from a point to the nearest graph node
SPEED = 1.0           # m/s, a child's walking pace
LEVEL_W = (0.0, 0.3, 1.0, 2.0)   # extra cost per metre by risk level 0..3
LIT = 10.0            # 한 번 건널 때 더하는 비용(m): 신호등 있는 횡단보도
TRIES = ((40.0, 80.0), (90.0, 150.0))   # (신호등 없는 횡단보도, 확인이 필요한 큰길). 첫 번째로 찾은 길이 worth()를 통과하지 못하면 덜 건너는 쪽으로 한 번 더 찾음
MAJOR = 7             # 보행로 그래프에서 큰길(trunk, primary, secondary)을 뜻하는 kind 값. 6은 그보다 작은 차도
ARM, WIDE = 40.0, 8.0 # 교차점에서 이 거리 안, 도로의 선에서 이 거리 안에 있는 횡단보도 지점은 그 도로를 건너는 횡단보도로 봄
TWIN = 32.0           # 나란한 큰길이 이 거리 안에 있으면 중앙분리대로 나뉜 한 길로 봄
ROUND = 28.0          # 교차점에서 이 거리 안에 차량 신호등이 있으면 신호등이 있는 교차로로 봄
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
        self.flags = g["flags"].tolist()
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
        self.kind = np.where(big, MAJOR, np.minimum(g["kind"], MAJOR - 1)).tolist(); twin = self.twins(big, src, col).tolist()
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
        best = [(abs((self.angle(n, self.col[a]) - th) % (2 * math.pi) - math.pi), self.len[a]) for a in range(self.row[n], self.row[n + 1]) if self.striped[a]]
        return min(14.0, min(best)[1]) if best and min(best)[0] < 0.8 else HALF

    def snap(self, x, y):
        bx, by = int(x // 100), int(y // 100)
        best, bd = -1, SNAP
        for i in range(bx - 1, bx + 2):
            for j in range(by - 1, by + 2):
                for n in self.box.get((i, j), ()):
                    d = math.hypot(self.xl[n] - x, self.yl[n] - y)
                    if d < bd:
                        best, bd = n, d
        return best

    def tree(self, src):
        """학원 앞 src에서 시작하는 다익스트라 탐색: 거리만 고려한 최단경로(최대 MAX_WALK)."""
        row, col, ln = self.row, self.col, self.len
        dist = {src: 0.0}; prev = {}; arc = {}
        pq = [(0.0, src)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist.get(u, 1e18):
                continue
            for a in range(row[u], row[u + 1]):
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
        row, col, ln, fl, w, walls, striped = self.row, self.col, self.len, self.flags, self.w, self.walls, self.striped
        dist, real, prev, pq = {}, {}, {}, []
        for i in range(self.parts(src)):
            if side is None or i == side:
                dist[(src, i)] = real[(src, i)] = 0.0; pq.append((0.0, src, i))
        while pq:
            d, u, i = heapq.heappop(pq); at = (u, i)
            if d > dist.get(at, 1e18):
                continue
            k = len(walls.get(u, ())); came = k and at in prev and prev[at][1] >= 0 and striped[prev[at][1]]; price = (big, unlit, unlit, LIT)
            for j, arm in (((i + 1) % k, i), ((i - 1) % k, (i - 1) % k)) if k else ():      # 큰길을 건너 옆 칸으로
                if j != i:
                    nd = d + price[self.lamps[u][arm]] * (0.5 if self.arms[u][arm][3] else 1.0)      # 중앙분리대로 나뉜 길은 두 줄을 건너므로 절반씩
                    if nd < dist.get((u, j), 1e18):
                        dist[(u, j)] = nd; real[(u, j)] = real[at]; prev[(u, j)] = (at, -1); heapq.heappush(pq, (nd, u, j))
            for a in range(row[u], row[u + 1]):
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
            src = g.snap(x, y)
            if src < 0:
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
            here = g.standing(src, x, y)
            d1, p1, a1 = g.tree(src)
            found = {}                                     # 안전경로 탐색 결과: 필요할 때 한 번만 계산
            best = {}
            for gi in near:
                n = g.snap(gx_[gi], gy_[gi])
                if n < 0 or n not in d1 or d1[n] < 30:
                    continue
                f = gf_[gi]
                if f not in best or d1[n] < best[f][0]:
                    best[f] = (d1[n], n, gi)
            for f, (rl, n, gi) in sorted(best.items(), key=lambda t: t[1][0])[:4]:
                gate = g.standing(n, gx_[gi], gy_[gi])
                n1, arcs1 = g.path(n, p1, a1)
                short = g.measure(n1, arcs1)
                spot = (gx_[gi], gy_[gi]), (x, y)
                x1, big1, side1, under1 = count(g, short, n1, arcs1, *spot)
                # 직선거리: 보행로가 끊겨 크게 우회하는 경로(길이가 직선거리의 2.5배를 넘고 150m 넘게 더 걷는 경로)를 구분하는 데 사용
                crow = int(round(math.hypot(g.xl[n1[0]] - g.xl[n1[-1]], g.yl[n1[0]] - g.yl[n1[-1]])))
                route = {"school": schools[str(f)]["id"], "schoolName": schools[str(f)]["name"],
                         "short": short, "shortLine": g.line(n1), "shortX": x1, "shortB": big1, "shortE": side1, "shortU": under1, "crow": crow,
                         "round": bool(short["len"] > 2.5 * crow and short["len"] - crow > 150)}
                for cost in TRIES:
                    if cost not in found:
                        found[cost] = g.safest(src, here, *cost)
                    way = g.trace(n, gate, *found[cost])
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
