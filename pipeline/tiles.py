"""지도 타일을 라이브러리 없이 읽습니다. 화면의 지도와 시뮬레이션이 쓰는 것과 같은 OpenFreeMap의 벡터 타일(확대 14, 프로토버프)입니다.
  layer(x, y, "transportation")   타일 하나에서 레이어 하나의 도형을 차례로 돌려줌: (1 점 2 선 3 면, 속성, [[(가로, 세로), …], …]). 좌표는 타일 안의 0~1
  at(lon, lat), lonlat(x, y)      경위도와 타일 좌표의 변환
© OpenMapTiles © OpenStreetMap contributors"""
import functools, gzip, json, math, struct, urllib.request

Z = 14
API = "https://tiles.openfreemap.org/planet"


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


def _value(b):
    for f, v in _fields(b):
        if f == 1: return v.decode()
        if f in (2, 3): return struct.unpack("<f" if f == 2 else "<d", v)[0]
        if f == 6: return (v >> 1) ^ -(v & 1)
        return v
    return None


def _shape(g, size):
    """그리기 명령을 좌표 목록으로 바꿉니다."""
    x = y = i = 0; out = []
    while i < len(g):
        op, n = g[i] & 7, g[i] >> 3; i += 1
        if op == 7: continue
        for _ in range(n):
            x += (g[i] >> 1) ^ -(g[i] & 1); y += (g[i + 1] >> 1) ^ -(g[i + 1] & 1); i += 2
            if op == 1: out.append([])
            out[-1].append((x / size, y / size))
    return out


def get(url, wait=20):
    b = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "hakwon-gil (github.com/leeminwoo1102/hakwon-gil)"}), timeout=wait).read()
    return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b


@functools.lru_cache(maxsize=1)
def address():
    """이번 주 타일의 주소. 지도는 매주 새로 만들어지고 주소에 날짜가 들어 있습니다."""
    return json.loads(get(API))["tiles"][0]


def layer(x, y, name):
    for f, b in _fields(get(address().format(z=Z, x=x, y=y))):
        L = list(_fields(b)) if f == 3 else []
        if not any(a == 1 and v == name.encode() for a, v in L): continue
        keys = [v.decode() for a, v in L if a == 3]; vals = [v for a, v in L if a == 4]; size = next((v for a, v in L if a == 5), 4096)
        for a, v in L:
            if a != 2: continue
            F = dict(_fields(v)); t = _ints(F.get(2, b""))
            yield F.get(3), {keys[t[i]]: _value(vals[t[i + 1]]) for i in range(0, len(t), 2)}, _shape(_ints(F.get(4, b"")), size)


def at(lon, lat):
    return (lon + 180) / 360 * 2 ** Z, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * 2 ** Z


def lonlat(x, y):
    return x / 2 ** Z * 360 - 180, math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / 2 ** Z))))
