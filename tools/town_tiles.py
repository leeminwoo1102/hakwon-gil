#!/usr/bin/env python3
"""첫 화면 예시 동네의 도로와 건물을 받아 inputs/omt/에 저장합니다.

  python tools/town_tiles.py          OpenFreeMap에서 받음(타일 4개, 1초 간격)
  python tools/town_tiles.py 폴더      이미 받아 둔 타일({x}-{y}.pbf)을 사용

시뮬레이션은 도로와 건물을 OpenFreeMap에서 받습니다. 지도 서버가 잠시 응답하지 않아도 첫 화면의 예시는 그대로 열리도록,
예시 동네(site/town.json)의 타일만 사이트에 함께 넣습니다(site/assets/app.js 5번의 own).
화면에서 사용하지 않는 층(건물 번호, 행정 경계 등)은 빼고 gzip으로 압축합니다. 모형을 다른 동네로 바꾸면 다시 실행합니다.
자료: © OpenStreetMap contributors(ODbL), OpenMapTiles 스키마, OpenFreeMap"""
import gzip, json, math, pathlib, sys, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT, HOST, ZOOM = ROOT / "inputs/omt", "https://tiles.openfreemap.org/planet", 14
AROUND = 700      # 모형의 가운데에서 이 거리(m) 안에 있는 타일
KEEP = {"building", "transportation", "transportation_name", "landcover", "landuse", "park", "water", "poi"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "hakwon-gil-build", "Accept-Encoding": "gzip"}), timeout=30) as r:
        return r.read()


def plain(b):
    return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b


def varint(b, i):
    n = s = 0
    while True:
        c = b[i]; i += 1; n |= (c & 127) << s; s += 7
        if c < 128:
            return n, i


def name(layer):
    """벡터 타일 한 층의 이름(1번 필드)"""
    i = 0
    while i < len(layer):
        tag, i = varint(layer, i); n, i = varint(layer, i)
        if tag & 7 == 2:
            if tag >> 3 == 1:
                return layer[i:i + n].decode()
            i += n


def strip(b):
    """사용하는 층만 남깁니다. 타일은 [3번 필드, 길이, 층]이 이어진 모양입니다."""
    i, out = 0, b""
    while i < len(b):
        at = i; _, i = varint(b, i); n, i = varint(b, i)
        if name(b[i:i + n]) in KEEP:
            out += b[at:i + n]
        i += n
    return out


def main():
    T = json.loads((ROOT / "site/town.json").read_text(encoding="utf-8")); lat, lon = T["lat0"], T["lon0"]; n = 2 ** ZOOM
    dx, dy = AROUND / (111320 * math.cos(math.radians(lat))), AROUND / 110540
    col = lambda v: int((v + 180) / 360 * n); row = lambda v: int((1 - math.asinh(math.tan(math.radians(v))) / math.pi) / 2 * n)
    have = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None; url = None if have else json.loads(plain(get(HOST)))["tiles"][0]
    OUT.mkdir(exist_ok=True)
    for f in OUT.glob("*.bin"):
        f.unlink()
    for x in range(col(lon - dx), col(lon + dx) + 1):
        for y in range(row(lat + dy), row(lat - dy) + 1):
            raw = (have / f"{x}-{y}.pbf").read_bytes() if have else get(url.format(z=ZOOM, x=x, y=y)); b = gzip.compress(strip(plain(raw)), 9, mtime=0)
            (OUT / f"{ZOOM}-{x}-{y}.bin").write_bytes(b); print(f"{ZOOM}/{x}/{y}: {len(b) / 1024:.0f}KB")
            if not have:
                time.sleep(1)


if __name__ == "__main__":
    main()
