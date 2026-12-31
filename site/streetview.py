"""첫 화면의 ‘어른 눈에 보이는 차가 아이 눈에는 보이지 않습니다’에 쓰는 장면입니다(화면에 그리는 일은 assets/app.js 10의 HG.eye).

예시 경로에서 처음 만나는 신호등 없는 횡단보도를 골라, 그 자리에서 실제로 보이는 건물의 모양과 높이를 읽습니다.
  건물       OpenStreetMap(ODbL). OpenFreeMap의 벡터 타일(확대 14)에서 building 레이어만 직접 읽음(프로토버프, 라이브러리 없음)
  좌표       횡단보도가 시작되는 곳이 원점, 건너가는 방향이 x, 그 오른쪽이 y. 단위는 m
  저장       work/street.json. 같은 횡단보도이면 저장한 값을 사용하고, 예시가 바뀐 주에만 다시 받음. 받지 못하면 건물 없이 표시함"""
import gzip, json, math, pathlib, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
KEEP = ROOT / "work/street.json"
NEAR = 170      # 횡단보도에서 이 거리(m) 안에 있는 건물만 사용


def _varint(b, i):
    r = s = 0
    while True:
        c = b[i]; i += 1; r |= (c & 127) << s; s += 7
        if c < 128:
            return r, i


def _fields(b):
    """프로토버프의 [번호, 값]을 차례로 읽습니다."""
    i = 0
    while i < len(b):
        k, i = _varint(b, i); w = k & 7
        if w == 0: v, i = _varint(b, i)
        else:
            n = {1: 8, 5: 4}.get(w)
            if n is None: n, i = _varint(b, i)
            v = b[i:i + n]; i += n
        yield k >> 3, v


def _ints(b):
    out, i = [], 0
    while i < len(b):
        v, i = _varint(b, i); out.append(v)
    return out


def _number(b):
    import struct
    for f, v in _fields(b):
        if f in (2, 3): return struct.unpack("<f" if f == 2 else "<d", v)[0]
        if f in (4, 5): return v
        if f == 6: return (v >> 1) ^ -(v & 1)
    return None


def _rings(g):
    x = y = i = 0; out, cur = [], []
    while i < len(g):
        op, n = g[i] & 7, g[i] >> 3; i += 1
        if op == 7:
            out.append(cur); continue
        for _ in range(n):
            x += (g[i] >> 1) ^ -(g[i] & 1); y += (g[i + 1] >> 1) ^ -(g[i + 1] & 1); i += 2
            if op == 1: cur = []
            cur.append((x, y))
    return out


def _get(url):
    b = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "hakwon-gil"}), timeout=20).read()
    return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b


def buildings(lon, lat, r=NEAR):
    """(lon, lat)에서 r미터 안에 있는 건물: [([(동쪽 m, 북쪽 m), …], 높이 m), …]"""
    n = 2 ** 14; kx = 111320 * math.cos(math.radians(lat)); ky = 110540; out, had = [], set()
    url = json.loads(_get("https://tiles.openfreemap.org/planet"))["tiles"][0]
    def at(a, b): return (a + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(b))) / math.pi) / 2 * n
    (x0, y0), (x1, y1) = at(lon - r / kx, lat + r / ky), at(lon + r / kx, lat - r / ky)
    for tx in range(int(x0), int(x1) + 1):
        for ty in range(int(y0), int(y1) + 1):
            for f, layer in _fields(_get(url.format(z=14, x=tx, y=ty))):
                L = list(_fields(layer)) if f == 3 else []
                if not any(a == 1 and v == b"building" for a, v in L): continue
                keys = [v.decode() for a, v in L if a == 3]; vals = [v for a, v in L if a == 4]; ext = next((v for a, v in L if a == 5), 4096)
                for a, v in L:
                    F = dict(_fields(v)) if a == 2 else {}
                    if F.get(3) != 3: continue
                    t = _ints(F.get(2, b"")); prop = {keys[t[i]]: vals[t[i + 1]] for i in range(0, len(t), 2)}
                    h = _number(prop["render_height"]) if "render_height" in prop else None
                    for ring in _rings(_ints(F[4])):
                        if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(ring, ring[1:] + ring[:1])) <= 0: continue      # 안쪽 고리(중정)
                        P = [(((tx + px / ext) / n * 360 - 180 - lon) * kx, (math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (ty + py / ext) / n)))) - lat) * ky) for px, py in ring]
                        key = (len(P), round(P[0][0]), round(P[0][1]))      # 타일의 경계에서는 같은 건물이 두 번 나옴
                        if key in had or min(math.hypot(*p) for p in P) > r: continue
                        had.add(key); out.append((P, float(h or 9)))
    return out


def scene(line, x, length, lat):
    """line: 경로의 좌표 [[lon, lat, …], …], x: 횡단보도 [정문에서 m, 횡단 길이 m], length: 경로 길이. app.js 10의 S에 넣을 값을 돌려줍니다."""
    kx = 111320 * math.cos(math.radians(lat)); ky = 110540
    run = [0.0]
    for a, b in zip(line, line[1:]): run.append(run[-1] + math.hypot((b[0] - a[0]) * kx, (b[1] - a[1]) * ky))
    def along(s):
        s = max(0.0, min(1.0, s / length)) * run[-1]; i = next((i for i in range(1, len(run)) if run[i] >= s), len(run) - 1)
        t = (s - run[i - 1]) / ((run[i] - run[i - 1]) or 1); return tuple(line[i - 1][k] + (line[i][k] - line[i - 1][k]) * t for k in (0, 1))
    c = along(x[0]); a, b = along(x[0] + x[1] / 2 - 3), along(x[0] + x[1] / 2 + 3)
    d = ((b[0] - a[0]) * kx, (b[1] - a[1]) * ky); n = math.hypot(*d) or 1; d = (d[0] / n, d[1] / n)
    def turn(e, m): return [round(e * d[0] + m * d[1], 1), round(e * d[1] - m * d[0], 1)]
    key = f"{c[0]:.5f},{c[1]:.5f},{x[1]}"; kept = json.loads(KEEP.read_text(encoding="utf-8")) if KEEP.exists() else {}
    if kept.get("key") != key:
        try:
            near = [{"p": [turn(*p) for p in P], "h": round(h, 1)} for P, h in buildings(*c)]
            # 차도 위에 걸친 건물은 뺌: 실제 도로는 조금 굽어 있지만 장면의 차도는 곧게 그리기 때문
            near = [b for b in near if not any(-1.5 < p[0] < x[1] + 1 and abs(p[1]) < 45 for p in b["p"])]
        except Exception as e:
            print(f"street: 건물을 받지 못해 건물 없이 표시 ({type(e).__name__})"); near = []
        way = [turn((q[0] - c[0]) * kx, (q[1] - c[1]) * ky) for q in (along(s) for s in range(int(x[0] + x[1]), int(min(length, x[0] + x[1] + 60)) + 1, 3))]
        kept = {"key": key, "W": max(5.5, x[1]), "at": x[0], "bld": near, "way": way}
        if near: KEEP.write_text(json.dumps(kept, separators=(",", ":")), encoding="utf-8")
    return kept
