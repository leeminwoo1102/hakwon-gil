#!/usr/bin/env python3
"""work/venues.json x 위험 격자 x 학교 정문 x 보행로 -> work/routes.json

위치를 확인한 학원마다 학원 앞 50m 격자의 위험 등급을 확인하고, 걸어갈 수 있는 거리의 초등학교 정문에서 학원까지
두 가지 경로를 찾습니다. 하나는 거리가 가장 짧은 최단경로, 다른 하나는 거리와 사고 위험(위험 격자, 신호등 없는 횡단보도)을
함께 고려한 경로입니다. 위험 등급은 GROV 모델의 격자 등급입니다(1: 상위 3%, 2: 상위 7%, 3: 상위 20%).

두 번째 경로는 최단경로보다 확실히 나을 때만 안전경로로 안내합니다(worth()). 다음 세 가지 중 하나에 해당하는 경우입니다.
  gain 1  위험 상위 3% 구간이 10m 넘게 줄거나 완전히 없어지고, 신호등 없는 횡단보도가 늘지 않는 경우
  gain 2  신호등 없는 횡단보도가 줄고, 위험 상위 3% 구간이 10m 넘게 늘지 않는 경우
  gain 3  두 가지는 그대로이면서 위험 상위 7% 구간이 30m 넘게 줄어드는 경우
위험 구간이 1~2m만 줄거나, 한쪽이 줄어드는 대신 다른 쪽이 늘어나는 경로는 안내하지 않습니다.

위험 구간의 길이는 보행로를 12.5m 이하 조각으로 나누어 계산합니다. 조각의 양 끝이 속한 격자 중 높은 등급을 그 조각의 등급으로 정하고,
경로 탐색 비용과 표의 숫자, 그림의 붉은 구간에 모두 이 등급을 사용합니다(교차점 사이의 양 끝만 보면 중간에 지나는 격자를 놓칠 수 있습니다).
"""
import json, heapq, math, pathlib, gzip, collections, struct, sys, os
import numpy as np
from pyproj import Transformer

ROOT = pathlib.Path(__file__).resolve().parent.parent
SIDO_CODE = {"서울특별시": 11, "부산광역시": 26, "대구광역시": 27, "인천광역시": 28, "광주광역시": 29, "대전광역시": 30,
             "울산광역시": 31, "세종특별자치시": 36, "경기도": 41, "충청북도": 43, "충청남도": 44, "전라남도": 46,
             "경상북도": 47, "경상남도": 48, "제주특별자치도": 50, "강원특별자치도": 51, "전북특별자치도": 52}
MAX_WALK = 1200.0     # metres on foot from a school gate
SNAP = 70.0           # metres from a point to the nearest graph node
SPEED = 1.0           # m/s, a child's walking pace
LEVEL_W = (0.0, 0.3, 1.0, 2.0)   # extra cost per metre by risk level 0..3
STEP = 12.5           # metres between the points a segment is sampled at
MAX_PIECES = 96
TO5179 = Transformer.from_crs(4326, 5179, always_xy=True)
TO4326 = Transformer.from_crs(5179, 4326, always_xy=True)


def worth(short, safe):
    """안전경로로 안내할 만한지 판단합니다: 0 아님, 1 위험 상위 3% 구간 감소, 2 신호등 없는 횡단보도 감소, 3 위험 상위 7% 구간 감소."""
    d3, du, d2 = short["l3"] - safe["l3"], short["unsig"] - safe["unsig"], short["l2"] - safe["l2"]
    if (d3 >= 10 or (short["l3"] > 0 and safe["l3"] == 0)) and du >= 0:
        return 1
    if du >= 1 and d3 > -10:
        return 2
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


class Graph:
    def __init__(self, code, cells):
        cols = json.load(open(ROOT / "inputs/ped/columns.json"))["columns"]
        g = read_pack(ROOT / f"inputs/ped/{code}.bin", cols)
        self.x = g["x"].astype(np.float64) * 0.01
        self.y = g["y"].astype(np.float64) * 0.01
        self.row = g["rowPtr"].tolist(); self.col = g["col"].tolist(); self.len = g["len"].tolist()
        self.flags = g["flags"].tolist()
        self.cells = cells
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

    def tree(self, src, safe):
        """Dijkstra from src. Returns dist (cost), prev node, prev arc - bounded by MAX_WALK of real length."""
        row, col, ln, fl, w = self.row, self.col, self.len, self.flags, self.w
        dist = {src: 0.0}; real = {src: 0.0}; prev = {}; arc = {}
        pq = [(0.0, src)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist.get(u, 1e18):
                continue
            ru = real[u]
            for a in range(row[u], row[u + 1]):
                v = col[a]; L = ln[a]
                r = ru + L
                if r > MAX_WALK * (1.6 if safe else 1.0):
                    continue
                c = L
                if safe:
                    f = fl[a]
                    c = L * (1.0 + w[a]) * (2.0 if f & 32 else 1.0)
                    if f & 2:
                        c += 10.0 if f & 4 else 40.0
                nd = d + c
                if nd < dist.get(v, 1e18):
                    dist[v] = nd; real[v] = r; prev[v] = u; arc[v] = a
                    heapq.heappush(pq, (nd, v))
        return dist, real, prev, arc

    def path(self, dst, prev, arc):
        nodes, arcs = [dst], []
        while nodes[-1] in prev:
            arcs.append(arc[nodes[-1]]); nodes.append(prev[nodes[-1]])
        return nodes, arcs          # from the school gate back to the academy door

    def measure(self, nodes, arcs):
        m = {"len": 0.0, "l3": 0.0, "l2": 0.0, "l1": 0.0, "cross": 0, "unsig": 0, "nosw": 0.0}
        for k, a in enumerate(arcs):
            L = self.len[a]; f = self.flags[a]
            m["len"] += L
            m["l3"] += L * self.f3[a]; m["l2"] += L * self.f2[a]; m["l1"] += L * self.f1[a]
            if f & 2:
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
            f = self.flags[a]
            if f & 2:
                out.append([int(round(cum)), max(1, int(round(d))), 1 if f & 4 else 0])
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


def main():
    cells = Cells()
    V = json.load(open(ROOT / "work/venues.json", encoding="utf-8"))
    venues = V["venues"]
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
            d1, r1, p1, a1 = g.tree(src, False)
            d2, r2, p2, a2 = g.tree(src, True)
            best = {}
            for gi in near:
                n = g.snap(gx_[gi], gy_[gi])
                if n < 0 or n not in d1 or r1[n] < 30:
                    continue
                f = gf_[gi]
                if f not in best or r1[n] < best[f][0]:
                    best[f] = (r1[n], n)
            for f, (rl, n) in sorted(best.items(), key=lambda t: t[1][0])[:4]:
                n1, arcs1 = g.path(n, p1, a1)
                short = g.measure(n1, arcs1)
                # 직선거리: 보행로가 끊겨 크게 우회하는 경로(길이가 직선거리의 2.5배를 넘고 150m 넘게 더 걷는 경로)를 구분하는 데 사용
                crow = int(round(math.hypot(g.xl[n1[0]] - g.xl[n1[-1]], g.yl[n1[0]] - g.yl[n1[-1]])))
                route = {"school": schools[str(f)]["id"], "schoolName": schools[str(f)]["name"],
                         "short": short, "shortLine": g.line(n1), "shortX": g.crossings(n1, arcs1), "crow": crow,
                         "round": bool(short["len"] > 2.5 * crow and short["len"] - crow > 150)}
                if n in d2:
                    n2, arcs2 = g.path(n, p2, a2)
                    safe = g.measure(n2, arcs2)
                    if n2 != n1 and worth(short, safe):
                        route["safe"] = safe; route["safeLine"] = g.line(n2); route["safeX"] = g.crossings(n2, arcs2); route["gain"] = worth(short, safe)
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
