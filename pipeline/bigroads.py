"""큰길(OpenStreetMap의 trunk, primary, secondary)이 지나는 자리 → inputs/bigroads.npz

보행로 그래프(inputs/ped)에는 만들 당시의 도로 등급이 들어 있어, 그 뒤에 등급이 바뀐 길을 놓칩니다. 그래서 시뮬레이션이 그리는 지도 타일과 같은
타일(pipeline/tiles.py)에서 큰길의 선을 읽어, 화면에 큰길로 보이는 길을 경로 계산에서도 큰길로 다룹니다. 고가도로와 지하차도는 제외합니다.
한 번 읽은 타일은 저장해 두고, 매주 새로 추천된 학원 근처의 타일만 추가로 받습니다. 받지 못한 곳에서는 그래프의 등급을 그대로 사용합니다.

저장하는 값: tile(타일 번호 x * 16384 + y), line(선분 [x0, y0, x1, y1], EPSG:5179, 0.1m 단위), link(선분마다 1이면 교차로의 우회전 차로 같은 연결로), week(타일의 날짜)
© OpenMapTiles © OpenStreetMap contributors"""
import collections, math, pathlib, time
import numpy as np
from pyproj import Transformer
import tiles

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILE = ROOT / "inputs/bigroads.npz"
BIG = ("trunk", "primary", "secondary")
REACH = 1100.0        # 학원에서 이 거리(m) 안에 걸친 타일을 받음(정문을 찾는 거리 950m보다 조금 넓게)
CELL = 10.0           # 가까운 큰길을 찾을 때 쓰는 칸(m)
TURN = math.radians(25)                # 보행로 선분과 큰길의 선이 이 각도 안에서 나란하면 같은 길로 봄


def wanted(places):
    """학원 위치 [(경도, 위도), …]의 주변을 덮는 타일 번호"""
    out = set()
    for lon, lat in places:
        kx, ky = 111320 * math.cos(math.radians(lat)), 110540
        (x0, y0), (x1, y1) = tiles.at(lon - REACH / kx, lat + REACH / ky), tiles.at(lon + REACH / kx, lat - REACH / ky)
        out |= {x * 16384 + y for x in range(int(x0), int(x1) + 1) for y in range(int(y0), int(y1) + 1)}
    return out


def read(number):
    """타일 하나에 있는 큰길의 선분 [[lon, lat, lon, lat, 연결로 1/0], …]"""
    x, y = divmod(number, 16384); out = []
    for kind, p, shape in tiles.layer(x, y, "transportation"):
        if kind != 2 or p.get("class") not in BIG or p.get("brunnel") in ("bridge", "tunnel"):
            continue
        for s in shape:
            q = [tiles.lonlat(x + a, y + b) for a, b in s]
            out += [(*a, *b, int(bool(p.get("ramp")))) for a, b in zip(q, q[1:])]
    return out


def update(places, pause=0.15, limit=1e9):
    """저장한 파일에 없는 타일만 받아 추가합니다. 두 번 연달아 실패하면 더 요청하지 않고 멈춥니다."""
    had = np.load(FILE) if FILE.exists() else {"tile": np.zeros(0, np.int32), "line": np.zeros((0, 4), np.int32), "link": np.zeros(0, np.uint8), "week": ""}
    todo = sorted(wanted(places) - set(had["tile"].tolist())); new, lines, bad, t = [], [], 0, time.time()
    for n in todo:
        if bad > 1 or time.time() - t > limit:
            break
        try:
            lines += read(n); new.append(n); bad = 0
        except Exception as e:
            bad += 1; print(f"bigroads: 타일 {divmod(n, 16384)}을 받지 못함 ({type(e).__name__})")
        time.sleep(pause)
    if new:
        q = np.array(lines, dtype=np.float64).reshape(-1, 5); tr = Transformer.from_crs(4326, 5179, always_xy=True)
        a, b = tr.transform(q[:, 0], q[:, 1]), tr.transform(q[:, 2], q[:, 3])
        add = np.round(np.stack([a[0], a[1], b[0], b[1]], 1) * 10).astype(np.int32)
        np.savez_compressed(FILE, tile=np.concatenate([had["tile"], np.array(new, np.int32)]), line=np.concatenate([had["line"], add]),
                            link=np.concatenate([had["link"], q[:, 4].astype(np.uint8)]), week=tiles.address().split("/planet/")[1][:8])
    print(f"bigroads: 필요한 타일 {len(wanted(places)):,}개 중 새로 받은 타일 {len(new):,}개, 받지 못한 타일 {len(todo) - len(new):,}개")


class Lines:
    """선분 [[x0, y0, x1, y1], …]을 5m마다 점으로 나누어 두고, 주어진 선분과 나란히 지나는 것이 있는지 찾음"""
    def __init__(self, L):
        d = np.hypot(L[:, 2] - L[:, 0], L[:, 3] - L[:, 1]); L, d = L[d > 0.2], d[d > 0.2]
        k = np.ceil(d / 5).astype(int) + 1; i = np.repeat(np.arange(len(L)), k)
        t = (np.arange(k.sum()) - np.repeat(np.cumsum(k) - k, k)) / np.maximum(1, np.repeat(k, k) - 1)
        x, y = L[i, 0] + (L[i, 2] - L[i, 0]) * t, L[i, 1] + (L[i, 3] - L[i, 1]) * t
        key = self.cell(x, y); o = np.argsort(key, kind="stable")
        self.key, self.x, self.y, self.th = key[o], x[o], y[o], np.arctan2(L[:, 3] - L[:, 1], L[:, 2] - L[:, 0])[i][o]

    @staticmethod
    def cell(x, y):
        return np.floor(np.asarray(x) / CELL).astype(np.int64) * 10_000_000 + np.floor(np.asarray(y) / CELL).astype(np.int64)

    def along(self, x, y, th, side, turn=TURN, least=0.0):
        """점 (x, y)에서 각도 th로 뻗은 선분에서 side(m) 안에 나란히 지나는 가장 가까운 선까지의 거리. 왼쪽이면 양수, 오른쪽이면 음수, 없으면 nan.
        나란한지는 turn(라디안)까지의 차이로 판단하고, 옆으로 least(m)보다 가까운 것은 같은 선으로 보아 빼놓음"""
        out, r = np.full(len(x), np.nan), math.ceil(side / CELL)
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                k = self.cell(x + dx * CELL, y + dy * CELL); a, b = np.searchsorted(self.key, k, "left"), np.searchsorted(self.key, k, "right")
                for j in range(int((b - a).max()) if len(a) else 0):
                    m = np.nonzero(a + j < b)[0]; i = a[m] + j; u, v = self.x[i] - x[m], self.y[i] - y[m]
                    off = np.abs((self.th[i] - th[m] + math.pi / 2) % math.pi - math.pi / 2); left = v * np.cos(th[m]) - u * np.sin(th[m])
                    ok = (np.hypot(u, v) < side) & (off <= turn) & (np.abs(left) >= least) & ~(np.abs(out[m]) <= np.abs(left))
                    out[m[ok]] = left[ok]
        return out


class BigRoads(Lines):
    """저장해 둔 지도 타일의 큰길. 우회전 차로 같은 연결로(links)는 차로가 하나라 큰길로 보지 않고 따로 둠"""
    def __init__(self):
        z = np.load(FILE) if FILE.exists() else None
        self.tile = np.sort(z["tile"]) if z is not None else np.zeros(0, np.int32)
        line, link = (z["line"] * 0.1, z["link"] > 0) if z is not None else (np.zeros((0, 4)), np.zeros(0, bool))
        super().__init__(line[~link]); self.links = Lines(line[link]); self.box = collections.defaultdict(list)
        for x0, y0, x1, y1 in line[~link].tolist():
            for i in range(int(min(x0, x1) // 100), int(max(x0, x1) // 100) + 1):
                for j in range(int(min(y0, y1) // 100), int(max(y0, y1) // 100) + 1):
                    self.box[(i, j)].append((x0, y0, x1, y1))

    def cuts(self, a, b):
        """선분 a-b를 가로지르는 큰길: [(a에서 몇 번째 지점인지 0~1, 큰길의 각도)…]. 40도보다 비스듬히 만나는 것은 제외"""
        out, u, v = [], b[0] - a[0], b[1] - a[1]; l = math.hypot(u, v) or 1e-9
        for c in {(int((a[0] + u * t) // 100), int((a[1] + v * t) // 100)) for t in np.linspace(0, 1, int(l // 60) + 2).tolist()}:
            for x0, y0, x1, y1 in self.box.get(c, ()):
                p, q = x1 - x0, y1 - y0; k = u * q - v * p
                if abs(k) < 0.64 * l * math.hypot(p, q):
                    continue
                t = ((x0 - a[0]) * q - (y0 - a[1]) * p) / k; w = ((x0 - a[0]) * v - (y0 - a[1]) * u) / k
                if 0 <= t < 1 and 0 <= w < 1:
                    out.append((t, math.atan2(q, p)))
        return sorted(set(out))

    def passes(self, x, y, th, reach=12.0):
        """각도 th의 큰길이 (x, y)의 양쪽으로 reach(m) 넘게 이어지는지. 그곳에서 끝나는 길의 선이 조금 넘어온 것을 가려내는 데 사용"""
        c, s = math.cos(th) * reach, math.sin(th) * reach
        return bool(np.isfinite(self.along(np.array([x + c, x - c]), np.array([y + s, y - s]), np.array([th, th]), 5.0, math.radians(35))).all())

    def covers(self, x, y):
        """받아 둔 타일 안에 있는 점인지"""
        lon, lat = Transformer.from_crs(5179, 4326, always_xy=True).transform(x, y)
        tx = np.floor((lon + 180) / 360 * 16384).astype(np.int64); ty = np.floor((1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2 * 16384).astype(np.int64)
        return np.isin(tx * 16384 + ty, self.tile)


if __name__ == "__main__":
    import json
    V = json.load(open(ROOT / "work/venues.json", encoding="utf-8"))["venues"]
    update({(v["lon"], v["lat"]) for v in V})
