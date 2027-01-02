"""첫 화면의 동네 모형 위에 두 경로를 겹쳐 그립니다.
모형은 예시 경로 주변의 실제 도로, 건물, 횡단보도, 녹지(OpenStreetMap)를 블렌더로 세워 렌더링한 그림입니다(blender/town/).
경로는 그림에 굽지 않고 SVG로 그립니다. 그래서 길을 고르면 바로 바뀌고, 어느 화면에서도 선명합니다.
  site/town.json   렌더링할 때 카메라로 투영한 값: 경로의 점마다 [가로 %, 세로 %, 보이면 1 · 건물에 가리면 0, 정문에서의 거리 m]
AI 추천은 매주 바뀝니다. 모형을 만든 학원이 빠진 주에는, 같은 학교에서 출발해 모형 안에 있는 다른 추천 학원의 경로를 같은 카메라로 투영해 그립니다(reach, _lay)."""
import json, math, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _thin(P, tol):
    """곧은 부분의 점을 줄입니다(더글러스-포이커)."""
    if len(P) < 3:
        return P
    (x0, y0), (x1, y1) = P[0], P[-1]; l = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** .5 or 1e-9
    d, i = max((abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / l, i) for i, (x, y) in enumerate(P[1:-1], 1))
    return _thin(P[:i + 1], tol)[:-1] + _thin(P[i:], tol) if d > tol else [P[0], P[-1]]


def _path(P):
    f = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")
    Q = _thin(P, .7); return "M" + "L".join(f"{f(x)} {f(y)}" for x, y in Q)


def _inside(q, p):
    """점 p가 네모 모형판 q의 안쪽에 있는지(가장자리에서 6m 안쪽까지)."""
    side = []
    for (ax, ay), (bx, by) in zip(q, q[1:] + q[:1]):
        l = math.hypot(bx - ax, by - ay); side.append(((bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax)) / l)
    return all(v > 6 for v in side) or all(v < -6 for v in side)


def _load():
    f = ROOT / "site/town.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def _world(T, lon, lat):
    return (lon - T["lon0"]) * 111320 * math.cos(math.radians(T["lat0"])), (lat - T["lat0"]) * 110540


def _spot(T, x, y, z=0):
    """실제 좌표(m) → 그림 위의 자리(%)"""
    A = T["affine"]; return [round(A["o"][i] + A["x"][i] * x + A["y"][i] * y + A["z"][i] * z, 3) for i in (0, 1)]


def reach(school, p, r):
    """모형을 만든 학교에서 출발하고 두 경로가 모두 모형 안에 있으면, 모형을 만든 학원과 떨어진 거리(m). 아니면 None"""
    T = _load()
    if not T or T["school"] != school or not r.get("safeLine") or any(not _inside(T["block"], _world(T, q[0], q[1])) for q in r["shortLine"] + r["safeLine"]):
        return None
    return math.dist(_spot(T, *_world(T, p["lon"], p["lat"]), 22), T["goal"][:2]) / 100 * T["size"][0] / (T["rise"] * T["size"][0] / 1000)


def _lay(T, line, p):
    """다른 경로를 같은 카메라로 투영. 모형을 만든 경로와 겹치는 점은 건물에 가리는지까지 그대로 사용하고, 나머지는 보이는 것으로 처리"""
    P = [_world(T, q[0], q[1]) for q in line]; goal = _world(T, p["lon"], p["lat"]); P = P[::-1] if math.dist(P[0], goal) < math.dist(P[-1], goal) else P; out, run = [], 0.0
    known = T["short"]["p"] + T["safe"]["p"]
    for a, b in zip(P, P[1:]):
        l = math.dist(a, b); n = max(1, round(l / 3))
        for i in range(n): out.append((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, run + l * i / n))
        run += l
    out.append((*P[-1], run)); rows = []
    for x, y, m in out:
        q = _spot(T, x, y); k = min(known, key=lambda c: math.dist(c[:2], q)); rows.append([*q, k[2] if math.dist(k[:2], q) < 0.7 else 1, round(m, 1)])
    return {"len": run, "p": rows}


def _name(P, Q, busy, w=18.5, h=9.4):
    """경로 P의 이름표를 붙일 자리: 다른 경로 Q에서 가장 멀고, 이미 있는 이름표(busy)와 다른 경로를 덮지 않는 곳 [가로 %, 세로 %, 'left' 또는 'right'].
    이름표의 크기 w, h는 가장 좁은 화면을 기준으로 한 모형 폭과 높이의 %. 자리가 없으면 None"""
    best = None
    for x, y, seen, _ in P:
        far = min(math.hypot(x - q[0], (y - q[1]) * .87) for q in Q)
        for side, x0 in (("right", x + 3), ("left", x - 3 - w)):
            hit = lambda b: x0 < b[2] + 1 and b[0] < x0 + w + 1 and y - h / 2 < b[3] + 1 and b[1] < y + h / 2 + 1
            if seen and 1 < x0 and x0 + w < 99 and not any(hit(b) for b in busy) and not any(hit((*q[:2], *q[:2])) for q in Q):
                score = far - .6 * sum(hit((*q[:2], *q[:2])) for q in P)
                best = max(best or (-1e9,), (score, x, y, side))
    return best and best[1:]


def overlay(school, p, r, road, near=()):
    """학원 p로 가는 경로 r이 모형 안에 있을 때만 그립니다. 아니면 None.
    near: 이 학교에서 걸어갈 수 있는 AI 추천 학원 [(경도, 위도, 추천한 AI의 수, 예시 학원인지)]. 모형 안에 있는 곳만 표시합니다."""
    T = _load()
    if not T or T["school"] != school:
        return None
    if T["place"] != p["slug"]:
        if reach(school, p, r) is None:
            return None
        T.update(short=_lay(T, r["shortLine"], p), safe=_lay(T, r["safeLine"], p), goal=[*_spot(T, *_world(T, p["lon"], p["lat"]), 22), 1])
    w, h = T["size"]; H = 1000 * h / w; at = lambda p: (p[0] * 10, p[1] * H / 100); ways = {}
    for key in ("short", "safe"):
        P, k = T[key]["p"], road["meta"][key]["len"] / T[key]["len"]; seen, hid, hot = [], [], []
        for a, b in zip(P, P[1:]):
            L = seen if a[2] and b[2] else hid
            if L and L[-1][-1] == at(a): L[-1].append(at(b))
            else: L.append([at(a), at(b)])
        for s0, s1 in road["meta"][key]["hot"]:
            q = [at(p) for p in P if s0 - 1 <= p[3] * k <= s1 + 1]
            if len(q) > 1: hot.append(q)
        d = "".join(_path(q) for q in seen)
        back = "".join(_path(q) for q in hid); ways[key] = (f'<path class="g" d="{back}"/><path class="d" d="{back}"/>' if hid else "") + f'<path class="e" d="{d}"/><path class="w" d="{d}"/>' + (f'<path class="h" d="{"".join(_path(q) for q in hot)}"/>' if hot else "")
    k = road["meta"]["short"]["len"] / T["short"]["len"]; risk = None
    if road["meta"]["short"]["hot"]:
        s0, s1 = max(road["meta"]["short"]["hot"], key=lambda x: x[1] - x[0]); risk = min(T["short"]["p"], key=lambda p: abs(p[3] * k - (s0 + s1) / 2))[:2]
    gx, gy, x, y = *T["gate"][:2], *T["goal"][:2]; n = len(p["name"]) * 1.62 + 3      # 다른 이름표와 ‘아이 눈높이로 걷기’, 범례가 놓이는 자리(휴대폰 화면의 %)
    busy = [(gx - 26, gy - 5, gx, gy + 5), (x - n, y - 13, x + n, y - 2), (60, 72, 97, 108), (3, 84, 42, 112)] + ([(risk[0] - 37, risk[1] - 5, risk[0], risk[1] + 5)] if risk else [])
    names = {k: _name(T[k]["p"], T[o]["p"], busy) for k, o in (("safe", "short"), ("short", "safe"))}
    pins = []
    for lon, lat, ais, me in sorted(near, key=lambda q: (-q[3], -q[2])):
        x, y = _world(T, lon, lat)
        if not _inside(T["block"], (x, y)):
            continue
        px, py = (v * k for v, k in zip(_spot(T, x, y, 22), (10, H / 100)))      # 건물 위(22m)에 표시
        if all(math.hypot(px - q[0], py - q[1]) > 21 for q in pins):
            pins.append((round(px, 1), round(py, 1), ais, me, any(math.hypot(px - q[0], py - q[1]) < 58 for q in pins if not q[4])))      # 마지막 값: 휴대폰에서는 숫자를 크게 그리므로, 가까이 붙은 곳은 하나만 표시
    order = {id(c): n for n, c in enumerate(sorted(T["cells"], key=lambda c: c[3]))}      # 정문에서 가까운 칸부터 내려앉음(style.css 1의 land)
    cells = "".join(f'<g class="l{c[0]}" style="--i:{order[id(c)]}"><path class="sd" d="{c[1]}"/><path class="tp" d="{c[2]}"/></g>' for c in T["cells"])
    pins.reverse()                                              # 예시 학원을 맨 위에 그림
    return {"H": f"{H:.0f}", "ar": f"{w}/{h}", "img": T["img"], "gate": T["gate"][:2], "goal": T["goal"][:2], "risk": risk, "names": names, "net": T["net"], "cells": cells, "short": ways["short"], "safe": ways["safe"],
            "ways": T["ways"], "zeb": T["zeb"], "pins": pins, "nCell": {v: sum(1 for c in T["cells"] if c[0] == v) for v in (3, 2)}}
