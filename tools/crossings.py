#!/usr/bin/env python3
"""횡단보도와 신호등의 위치 → inputs/crossings.npz

보행로 그래프(inputs/ped)에는 보행로로 그려진 횡단보도(footway=crossing)만 있고, 신호등 표시가 빠진 곳도 많습니다. 그래서 세 가지 공개 자료를 모아 두고,
pipeline/routes.py가 횡단보도에 신호등이 있는지, 큰길을 건너는 곳에 횡단보도가 있는지 확인하는 데 사용합니다.

  OpenStreetMap            도로 위에 점으로 표시된 횡단보도(highway=crossing)와 교차로의 신호등(highway=traffic_signals)
  전국횡단보도표준데이터    지방자치단체가 등록한 횡단보도의 위치와 보행자 신호등 유무(63개 시군구, 57,524곳)
  전국신호등표준데이터      지방자치단체가 등록한 신호등의 위치와 종류(90개 시군구, 97,656개)

  python tools/crossings.py osm     raw/crossings에 없는 OpenStreetMap의 자료만 받음(Overpass API에 요청 최대 두 번. 자주 실행하지 않음)
  python tools/crossings.py         raw/crossings의 자료를 합쳐 inputs/crossings.npz를 만듦. 표준데이터는 공공데이터포털(data.go.kr)에서 받은 파일의 열만 추려 둔 것

저장하는 값(좌표는 EPSG:5179, 0.1m 단위)
  x, y, sig    횡단보도: sig 2 신호등 있음, 1 신호등 없음, 0 신호등 정보 없음. 노면 표시가 없는 곳(crossing=no, unmarked)은 제외
  lx, ly, walk 신호등: walk 1 보행자 신호등, 0 교차로의 차량 신호등
  check        보행로 그래프의 횡단보도와 표준데이터를 비교한 결과 [두 자료가 모두 있는 횡단보도, 신호등 유무가 같은 곳, 지도에만 신호등이 빠진 곳]
© OpenStreetMap contributors, ODbL 1.0 · 공공데이터포털 전국횡단보도표준데이터, 전국신호등표준데이터(이용허락범위 제한 없음)
"""
import collections, csv, gzip, json, math, pathlib, sys, time, urllib.parse, urllib.request
import numpy as np
from pyproj import Transformer

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "raw/crossings"
API = "https://overpass.kumi.systems/api/interpreter"
AREA = "(33.0,124.5,38.7,131.0)"
QUERY = {"osm_crossing.csv": '[out:csv(::id,::lat,::lon,"crossing","crossing:signals","crossing:markings";false;"|")][timeout:240];node["highway"="crossing"]' + AREA + ";out;",
         "osm_signal.csv": '[out:csv(::id,::lat,::lon;false;"|")][timeout:240];node["highway"="traffic_signals"]' + AREA + ";out;"}


def download():
    """아직 없는 파일만, 한 번에 하나씩 사이에 1분을 두고 받습니다. 서버가 바쁘다고 하면 다시 요청하지 않고 끝냅니다."""
    for i, (name, q) in enumerate((n, q) for n, q in QUERY.items() if not (RAW / n).exists()):
        time.sleep(60 if i else 0)
        req = urllib.request.Request(API, data=urllib.parse.urlencode({"data": q}).encode(), headers={"User-Agent": "hakwon-gil (github.com/leeminwoo1102/hakwon-gil)"})
        text = urllib.request.urlopen(req, timeout=300).read().decode("utf-8")
        if text.lstrip().startswith("<"):
            sys.exit(f"{name}: 서버가 요청을 받지 않았습니다. 시간이 지난 뒤 다시 실행하세요")
        (RAW / name).write_text(text, encoding="utf-8")


def read(name, n):
    """구분자가 |인 OSM 자료의 열 n개짜리 줄, 또는 표준데이터의 줄"""
    if not (RAW / name).exists():
        return []
    if name.endswith(".gz"):
        return [r for r in csv.DictReader(gzip.open(RAW / name, "rt", encoding="utf-8")) if r["lat"] and r["lon"]]
    return [r.split("|") for r in (RAW / name).read_text(encoding="utf-8").splitlines() if r.count("|") == n - 1]


def signal(crossing, signals):
    """OpenStreetMap의 태그에서 신호등 유무: 2 있음, 1 없음, 0 모름. marked는 노면 표시가 있다는 뜻일 뿐이라 신호등은 알 수 없음"""
    if "traffic_signals" in crossing or signals == "yes":
        return 2
    return 1 if signals == "no" or crossing in ("uncontrolled", "zebra") else 0


def compare(std):
    """보행로 그래프의 횡단보도마다 8m 안에 있는 가장 가까운 표준데이터의 횡단보도와 신호등 유무를 비교"""
    sys.path.insert(0, str(ROOT / "pipeline")); import routes
    near = collections.defaultdict(list); both = same = missed = 0
    for x, y, r in zip(*Transformer.from_crs(4326, 5179, always_xy=True).transform([float(r["lon"]) for r in std], [float(r["lat"]) for r in std]), std):
        if math.isfinite(x) and math.isfinite(y):
            near[(int(x // 50), int(y // 50))].append((x, y, r["psig"] == "Y"))
    cols = json.load(open(ROOT / "inputs/ped/columns.json"))["columns"]
    for code in sorted(set(routes.SIDO_CODE.values())):
        g = routes.read_pack(ROOT / f"inputs/ped/{code}.bin", cols); X, Y = g["x"] * 0.01, g["y"] * 0.01
        col = g["col"].astype(int); src = np.repeat(np.arange(len(X)), np.diff(g["rowPtr"].astype(int)))
        for k in np.nonzero(((g["flags"] & 2) > 0) & (src < col) & (g["len"] < 45))[0]:
            ax, ay, u, v = X[src[k]], Y[src[k]], X[col[k]] - X[src[k]], Y[col[k]] - Y[src[k]]; bx, by = int((ax + u / 2) // 50), int((ay + v / 2) // 50); best = (8.0, None)
            for px, py, lit in (p for i in range(bx - 1, bx + 2) for j in range(by - 1, by + 2) for p in near.get((i, j), ())):
                t = max(0.0, min(1.0, ((px - ax) * u + (py - ay) * v) / (u * u + v * v or 1.0))); best = min(best, (math.hypot(ax + u * t - px, ay + v * t - py), lit), key=lambda q: q[0])
            if best[1] is not None:
                drawn = bool(g["flags"][k] & 4); both += 1; same += drawn == best[1]; missed += best[1] and not drawn
    return both, same, missed


def main():
    if sys.argv[1:] == ["osm"]:
        download()
    osm = [r for r in read("osm_crossing.csv", 6) if r[3] not in ("no", "unmarked") and r[5] != "no"]
    std = read("std_crosswalk.csv.gz", 0)
    lon = [float(r[2]) for r in osm] + [float(r["lon"]) for r in std]; lat = [float(r[1]) for r in osm] + [float(r["lat"]) for r in std]
    sig = [signal(r[3], r[4]) for r in osm] + [2 if r["psig"] == "Y" else 1 for r in std]
    # 신호등 구분 2는 보행 신호등, 1은 차량 신호등. 도로 형태 2는 교차로
    std2 = [r for r in read("std_signal.csv.gz", 0) if r["sort"].lstrip("0") == "2" or r["sort"].lstrip("0") == "1" and r["shape"].lstrip("0") == "2"]
    osm2 = read("osm_signal.csv", 3)
    lon2 = [float(r["lon"]) for r in std2] + [float(r[2]) for r in osm2]; lat2 = [float(r["lat"]) for r in std2] + [float(r[1]) for r in osm2]
    walk = [int(r["sort"].lstrip("0") == "2") for r in std2] + [0] * len(osm2)
    tr = Transformer.from_crs(4326, 5179, always_xy=True); out = {}
    for names, a, b, c in ((("x", "y", "sig"), lon, lat, sig), (("lx", "ly", "walk"), lon2, lat2, walk)):
        x, y = (np.round(np.array(v) * 10) for v in tr.transform(a, b)); c = np.array(c, dtype=np.uint8)
        ok = (x > 7e6) & (x < 1.4e7) & (y > 1.4e7) & (y < 2.1e7); x, y, c = x[ok].astype(np.int32), y[ok].astype(np.int32), c[ok]      # 좌표가 잘못 적힌 줄은 제외
        o = np.lexsort((y, x)); out.update(zip(names, (x[o], y[o], c[o])))
    out["check"] = np.array(compare(std), dtype=np.int32)
    np.savez_compressed(ROOT / "inputs/crossings.npz", **out)
    n = np.bincount(out["sig"], minlength=3)
    print(f"횡단보도 {len(out['x']):,}곳(신호등 있음 {n[2]:,}, 없음 {n[1]:,}, 정보 없음 {n[0]:,}), 신호등 {len(out['lx']):,}개(보행자 {int(out['walk'].sum()):,})\n두 자료가 모두 있는 횡단보도 {out['check'][0]:,}곳, 신호등 유무가 같은 곳 {out['check'][1]:,}곳, 지도에만 신호등이 빠진 곳 {out['check'][2]:,}곳")


if __name__ == "__main__":
    main()
