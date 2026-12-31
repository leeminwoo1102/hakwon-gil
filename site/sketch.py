"""경로 하나를 그림이나 문장으로 바꾸는 함수들입니다(render.py가 경로마다 호출).

mini(place, route, longest)  학교 페이지 목록의 경로 막대. 정문에서 학원까지를 한 줄로 펴고 위험 구간을 색으로 칠합니다(상위 3% 빨강, 7% 주황, 20% 노랑).
                      세로선은 정문에서 직선거리 300m(어린이보호구역 지정 기준)를 넘는 지점입니다. 한 학교의 막대는 모두 같은 눈금을 사용합니다.
fan(rows, spot)       학교 페이지 맨 위의 그림. 정문에서 각 학원까지 가는 최단경로 전체와 위험 상위 3% 구간, 300m 원,
                      경로가 가장 많이 겹치는 격자를 함께 그립니다. 동그라미를 누르면 아래 목록의 학원으로 이동합니다.
sketch(place, route)  약도 SVG. 위험 격자(상위 3% 빨간 빗금, 7% 주황 빗금), 최단경로(검은 선), 상위 3% 구간(굵은 빨간 선),
                      안전경로(점선), 학교 정문(노란 네모), 학원(동그라미), 정문에서 300m 원, 100m 축척을 그립니다.
hots(place, route)    최단경로의 위험 상위 3% 구간 목록. 정문에서 몇 m 지점부터 몇 m인지와 가운데 좌표(로드뷰 링크에 사용)를 돌려줍니다.
inquiry(route)        학원에 그대로 보낼 수 있는 문의 글. 거리와 위험 구간, 횡단보도 수에 맞춰 만들고, 끝에 붙는 주소는 app.js가 더합니다.
advice(route)         ‘보내기 전에 확인할 점’ 문장. 위험 구간 길이, 신호등 없는 횡단보도 수, 보도 없는 구간, 안전경로로 갈 때 줄어드는 양으로 만듭니다.
"""
import math
from roadpaint import fit

ZONE_M = 300.0     # 어린이보호구역 지정 기준 거리


def _runs(line, kx, ky):
    """경로의 점 [경도, 위도, 등급] → ([등급, m] 목록, 전체 m, 정문에서 직선거리 300m를 처음 넘는 지점까지 걸은 거리 또는 None)."""
    pts = [(q[0] * kx, q[1] * ky, q[2]) for q in line]
    gx, gy = pts[0][0], pts[0][1]
    runs, cum, far = [], 0.0, None
    for a, b in zip(pts, pts[1:]):
        d = math.hypot(b[0] - a[0], b[1] - a[1]); lv = max(a[2], b[2])
        if far is None:
            da = math.hypot(a[0] - gx, a[1] - gy); db = math.hypot(b[0] - gx, b[1] - gy)
            if db >= ZONE_M:
                far = cum + d * (min(1.0, max(0.0, (ZONE_M - da) / (db - da))) if db > da else 0.0)
        if runs and runs[-1][0] == lv:
            runs[-1][1] += d
        else:
            runs.append([lv, d])
        cum += d
    return runs, cum, far


def mini(place, route, longest):
    """HTML of the shortest walk as one thin band for a list row. Every row of a school shares the scale (longest = the longest walk in the list),
    so the eye can compare distance and where the risky stretches fall without reading numbers."""
    kx = 111320.0 * math.cos(math.radians(place["lat"])); ky = 110540.0
    runs, total, far = _runs(route["shortLine"], kx, ky)
    segs = "".join(f'<i class="l{lv}" style="flex-grow:{max(1, round(d))}"></i>' for lv, d in runs)
    mark = f'<u style="left:{100 * far / total:.1f}%"></u>' if far is not None and total > 0 and far < total - 1 else ""
    return (f'<span class="road mini" style="--w:{min(1.0, total / max(1.0, longest)):.3f}" role="img" '
            f'aria-label="최단경로 {route["short"]["len"]:,}m 중 사고 위험 상위 3% 구간 {route["short"]["l3"]}m">{segs}{mark}</span>')


def sketch(place, route, w=340, h=210):
    """Inline SVG of one walk: risk cells, the shortest walk, the safer walk, the two ends."""
    lat0, lon0 = place["lat"], place["lon"]
    kx = 111320.0 * math.cos(math.radians(lat0)); ky = 110540.0

    def m(p):
        return ((p[0] - lon0) * kx, (p[1] - lat0) * ky)
    lines = [[m(p) + (p[2],) for p in route["shortLine"]]]
    if "safeLine" in route:
        lines.append([m(p) + (p[2],) for p in route["safeLine"]])
    xs = [p[0] for ln in lines for p in ln]; ys = [p[1] for ln in lines for p in ln]
    pad = 45
    x0, x1, y0, y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    s = min((w - 8) / (x1 - x0), (h - 8) / (y1 - y0))
    ox = (w - (x1 - x0) * s) / 2; oy = (h - (y1 - y0) * s) / 2

    def X(x): return round(ox + (x - x0) * s, 1)
    def Y(y): return round(h - oy - (y - y0) * s, 1)
    out = [f'<svg class="sketch" viewBox="0 0 {w} {h}" role="img" aria-label="{route["schoolName"]} 정문에서 {place["name"]}까지 가는 길 약도">']
    cx0 = place["x"] - math.floor(place["x"] / 50) * 50; cy0 = place["y"] - math.floor(place["y"] / 50) * 50
    for dx, dy, lv in place.get("cells", []):
        if lv < 2:
            continue
        ax, ay = dx * 50 - cx0, dy * 50 - cy0
        if ax + 50 < x0 or ax > x1 or ay + 50 < y0 or ay > y1:
            continue
        out.append(f'<rect class="c{lv}" x="{X(ax)}" y="{Y(ay + 50)}" width="{round(50 * s, 1)}" height="{round(50 * s, 1)}"/>')
    if len(lines) > 1:
        out.append('<polyline class="safe" points="' + " ".join(f"{X(p[0])},{Y(p[1])}" for p in lines[1]) + '"/>')
    out.append('<polyline class="short" points="' + " ".join(f"{X(p[0])},{Y(p[1])}" for p in lines[0]) + '"/>')
    seg = []
    for a, b in zip(lines[0], lines[0][1:]):
        if max(a[2], b[2]) == 3:
            seg.append(f'M{X(a[0])},{Y(a[1])}L{X(b[0])},{Y(b[1])}')
    if seg:
        out.append(f'<path class="hot" d="{"".join(seg)}"/>')
    sx, sy = lines[0][0][0], lines[0][0][1]; ex, ey = lines[0][-1][0], lines[0][-1][1]
    if math.hypot(ex - sx, ey - sy) > ZONE_M - 60:          # 정문에서 300m 원: 경로가 그 근처까지 갈 때만 표시
        out.insert(1, f'<circle class="zone" cx="{X(sx)}" cy="{Y(sy)}" r="{round(ZONE_M * s, 1)}"/>')
    # 이름 위치: 표시의 오른쪽, 왼쪽, 위, 아래 중 그림 안에 모두 들어가고 경로를 가장 적게 가리는 곳
    dots = []                                               # 경로 위의 점(약 5px마다): 이름이 가리지 않아야 할 위치
    for ln in lines:
        for a, b in zip(ln, ln[1:]):
            ax, ay, bx, by = X(a[0]), Y(a[1]), X(b[0]), Y(b[1]); n = max(1, int(math.hypot(bx - ax, by - ay) / 5))
            dots += [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(n + 1)]

    def name(x, y, t, wide, other):
        mid = min(max(x, 2 + wide / 2), w - 2 - wide / 2)
        spots = [("start", x + 9, y + 4, x + 9, y - 7), ("end", x - 9, y + 4, x - 9 - wide, y - 7),
                 ("middle", mid, y - 11, mid - wide / 2, y - 21), ("middle", mid, y + 20, mid - wide / 2, y + 10)]
        best = None
        for k, (anchor, tx, ty, left, top) in enumerate(spots):
            if left < 2 or left + wide > w - 2 or top < 2 or top + 13 > h - 2: continue
            hit = sum(1 for dx, dy in dots + [other] * 40 if left - 3 <= dx <= left + wide + 3 and top - 3 <= dy <= top + 16 and math.hypot(dx - x, dy - y) > 8)
            if best is None or hit < best[0]: best = (hit, anchor, tx, ty)
        _, anchor, tx, ty = best or (0, "end", x - 9, y + 4)
        return f'<text x="{round(tx, 1)}" y="{round(ty, 1)}"' + ("" if anchor == "start" else f' text-anchor="{anchor}"') + f'>{t}</text>'
    out.append(f'<rect class="gate" x="{X(sx) - 5}" y="{Y(sy) - 5}" width="10" height="10"/>' + name(X(sx), Y(sy), "학교 정문", 50, (X(ex), Y(ey))))
    out.append(f'<circle class="door" cx="{X(ex)}" cy="{Y(ey)}" r="6"/>' + name(X(ex), Y(ey), "학원", 23, (X(sx), Y(sy))))
    bar = 100 * s
    out.append(f'<path class="scale" d="M10,{h - 10}h{round(bar, 1)}"/><text class="sc" x="10" y="{h - 14}">100m</text></svg>')
    return "".join(out)


def fan(rows, spot=None, w=340, h=236):
    """Inline SVG of every shortest walk from one school gate: the gate, each academy as a dot that links to its row in the list below,
    the top-3 % stretches in red, the 300 m circle, and the 50 m cell where most walks overlap. rows = [(place, route)], nearest first."""
    lon0, lat0 = rows[0][1]["shortLine"][0][0], rows[0][1]["shortLine"][0][1]          # 정문: 경로의 첫 점
    kx = 111320.0 * math.cos(math.radians(lat0)); ky = 110540.0
    lines = [[((q[0] - lon0) * kx, (q[1] - lat0) * ky, q[2]) for q in r["shortLine"]] for _, r in rows]
    xs = [q[0] for ln in lines for q in ln] + [0.0]; ys = [q[1] for ln in lines for q in ln] + [0.0]
    pad = 60
    x0, x1, y0, y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    if (x1 - x0) / w < (y1 - y0) / h:                       # 그림 비율에 맞춰 좁은 쪽을 넓힘
        mid = (x0 + x1) / 2; half = (y1 - y0) / h * w / 2; x0, x1 = mid - half, mid + half
    else:
        mid = (y0 + y1) / 2; half = (x1 - x0) / w * h / 2; y0, y1 = mid - half, mid + half
    s = w / (x1 - x0)

    def X(x): return round((x - x0) * s, 1)
    def Y(y): return round(h - (y - y0) * s, 1)
    n3 = sum(1 for _, r in rows if r["short"]["l3"] > 0)
    out = [f'<svg class="sketch fan" viewBox="0 0 {w} {h}" role="img" aria-label="{rows[0][1]["schoolName"]} 정문에서 학원 {len(rows)}곳까지 가는 최단경로. '
           f'{n3}곳은 가는 길에 사고 위험 상위 3% 구간이 있습니다">',
           f'<circle class="zone" cx="{X(0)}" cy="{Y(0)}" r="{round(ZONE_M * s, 1)}"/>']
    hot = []
    for ln in lines:
        out.append('<polyline class="way" points="' + " ".join(f"{X(q[0])},{Y(q[1])}" for q in ln) + '"/>')
        hot += [f"M{X(a[0])},{Y(a[1])}L{X(b[0])},{Y(b[1])}" for a, b in zip(ln, ln[1:]) if max(a[2], b[2]) == 3]
    if hot:
        out.append(f'<path class="hot" d="{"".join(sorted(set(hot)))}"/>')
    if spot:                                               # 경로가 가장 많이 겹치는 위험 격자(50m): 안전시설이 가장 먼저 필요한 곳
        cx, cy = (spot["lon"] - lon0) * kx, (spot["lat"] - lat0) * ky; side = round(max(11.0, 50 * s), 1)   # 작은 그림에서도 보이도록 최소 11px
        out.append(f'<rect class="spot" x="{round(X(cx) - side / 2, 1)}" y="{round(Y(cy) - side / 2, 1)}" width="{side}" height="{side}"><title>경로 {spot["n"]}개가 겹치는 사고 위험 상위 3% 지점</title></rect>')
    for (p, r), ln in zip(rows, lines):
        ex, ey = ln[-1][0], ln[-1][1]
        out.append(f'<a href="#p-{p["pid"]}"><circle class="door" cx="{X(ex)}" cy="{Y(ey)}" r="4"><title>{p["name"]} · {r["short"]["len"]:,}m</title></circle></a>')
    out.append(f'<rect class="gate" x="{X(0) - 5}" y="{Y(0) - 5}" width="10" height="10"/><text x="{X(0) + 9}" y="{Y(0) - 7}">정문</text>')
    unit = 200 if 200 * s <= w * 0.45 else 100
    out.append(f'<path class="scale" d="M10,{h - 10}h{round(unit * s, 1)}"/><text class="sc" x="10" y="{h - 14}">{unit}m</text></svg>')
    return "".join(out)


def knot(spot, lines, gates, w=720, h=540, pad=36):
    """경로가 가장 많이 겹치는 위험 격자(50m)와 그곳을 지나는 모든 경로를 그립니다. 같은 구간을 지나는 경로가 많을수록 굵게 그립니다.
    spot = {lat, lon, walks}, lines = 경로별 [경도, 위도, 등급] 목록, gates = [[경도, 위도, 이름]]. 이름은 그림에 넣지 않고 위치(%)와 방향(t, b 위아래, l, c, r 좌우)만 돌려줍니다. 화면 폭이 달라도 글자 크기가 같도록 하기 위해서입니다."""
    lon0, lat0 = spot["lon"], spot["lat"]
    kx = 111320.0 * math.cos(math.radians(lat0)); ky = 110540.0
    pt = lambda q: ((q[0] - lon0) * kx, (q[1] - lat0) * ky)
    seg = {}                                                  # 선분 → [지나는 경로 수, 위험 상위 3%인지]
    for ln in lines:
        for a, b in {tuple(sorted((tuple(a), tuple(b)))) for a, b in zip(ln, ln[1:])}:
            s = seg.setdefault((a, b), [0, max(a[2], b[2]) == 3]); s[0] += 1
    xs, ys = zip(*(pt(q) for k in seg for q in k))
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    k = min((w - 2 * pad) / (x1 - x0), (h - 2 * pad) / (y1 - y0)); mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    X = lambda x: round(w / 2 + (x - mx) * k, 1)
    Y = lambda y: round(h / 2 - (y - my) * k, 1)
    by = {}
    for (a, b), (n, hot) in seg.items():
        (ax, ay), (bx, by_) = pt(a), pt(b)
        by.setdefault((n, hot), []).append(f"M{X(ax)},{Y(ay)}L{X(bx)},{Y(by_)}")
    out = [f'<svg viewBox="0 0 {w} {h}" aria-hidden="true">']
    side = round(50 * k, 1); cx, cy = X(0), Y(0)
    out.append(f'<rect class="kn-cell" x="{round(cx - side / 2, 1)}" y="{round(cy - side / 2, 1)}" width="{side}" height="{side}"/>')
    for (n, hot), d in sorted(by.items(), key=lambda t: t[0][0]):
        out.append(f'<path class="kn-way{" hot" if hot else ""}" stroke-width="{round(1.6 + 0.3 * (n - 1), 1)}" d="{"".join(sorted(d))}"/>')
    ends = {}                                                 # 학원 위치: 한 건물에 여러 곳이 있으면 점을 크게 표시
    for q in {(tuple(ln[-1][:2]), tuple(ln[0][:2]), i) for i, ln in enumerate(lines)}:
        ends.setdefault(q[0], {}).setdefault(q[1], []).append(1)
    out += [f'<circle class="kn-door" cx="{X(pt(q)[0])}" cy="{Y(pt(q)[1])}" r="{round(4 + 2 * max(map(len, g.values())) ** 0.5, 1)}"/>' for q, g in sorted(ends.items())]
    out += [f'<rect class="kn-gate" x="{round(X(pt(g)[0]) - 8, 1)}" y="{round(Y(pt(g)[1]) - 8, 1)}" width="16" height="16"/>' for g in gates]
    out.append(f'<rect class="kn-edge" x="{round(cx - side / 2, 1)}" y="{round(cy - side / 2, 1)}" width="{side}" height="{side}"/></svg>')
    # 이름은 여섯 방향 중 경로와 가장 적게 겹치고 그림 밖으로 나가지 않는 쪽에 배치. 글자 크기는 폭 360 휴대폰(그림 폭 330) 기준
    ink = [(X(ax + (bx - ax) * i / 8), Y(ay + (by_ - ay) * i / 8), n) for (a, b), (n, _) in seg.items() for (ax, ay), (bx, by_) in [(pt(a), pt(b))] for i in range(9)]
    px = w / 330; taken = []

    def place(x, y, text_w, text_h, gap):
        def box(v, s):
            return ({"r": x + gap, "c": x - text_w * px / 2, "l": x - gap - text_w * px}[s], y - gap - text_h * px if v == "t" else y + gap, text_w * px, text_h * px)

        def cost(at):
            bx, by0, bw, bh = box(*at)
            over = max(0, 4 - bx) + max(0, bx + bw - w + 4) + max(0, 4 - by0) + max(0, by0 + bh - h + 4)
            clash = sum(bx < tx + tw and tx < bx + bw and by0 < ty + th and ty < by0 + bh for tx, ty, tw, th in taken)
            return over * 50 + clash * 1000 + sum(n for ix, iy, n in ink if bx - 4 <= ix <= bx + bw + 4 and by0 - 4 <= iy <= by0 + bh + 4)
        at = min(("tr", "tl", "br", "bl", "tc", "bc"), key=cost); taken.append(box(*at))
        return {"x": round(100 * x / w, 2), "y": round(100 * y / h, 2), "at": at}
    cell = place(cx, cy, 88, 46, side / 2 + 6)
    return {"svg": "".join(out), "cell": cell, "bar": round(100 * 200 * k / w, 2),
            "gates": [dict(place(X(pt(g)[0]), Y(pt(g)[1]), 12 + 14 * len(g[2]), 28, 10), name=g[2]) for g in gates]}


def hots(place, route, most=3):
    """최단경로의 위험 상위 3% 구간을 정문에서 가까운 순서로 돌려줍니다: [{at: 정문에서 구간 시작까지 m, len: 구간 길이 m, lat, lon: 구간의 가운데}].
    10m 미만은 제외하고, 많으면 긴 것부터 most개만 남깁니다. 좌표는 로드뷰 링크에 사용합니다."""
    line = route["shortLine"]
    kx = 111320.0 * math.cos(math.radians(place["lat"])); ky = 110540.0
    runs, cum, cur = [], 0.0, None
    for a, b in zip(line, line[1:]):
        d = math.hypot((b[0] - a[0]) * kx, (b[1] - a[1]) * ky)
        if max(a[2], b[2]) == 3:
            if cur is None:
                cur = {"at": cum, "len": 0.0, "parts": []}
            cur["parts"].append((cur["len"], d, a, b)); cur["len"] += d
        elif cur is not None:
            runs.append(cur); cur = None
        cum += d
    if cur is not None:
        runs.append(cur)
    # 표시하는 길이는 경로 전체의 위험 구간(route["short"]["l3"])에 맞춰 나눈 값: 그림의 글자(roadpaint.paint)와 같음
    for r, m in zip(runs, fit([r["len"] for r in runs], route["short"]["l3"])):
        r["m"] = m
    out = []
    for r in runs:
        if r["len"] < 10:
            continue
        half = r["len"] / 2
        for start, d, a, b in r["parts"]:                 # 구간의 가운데가 있는 조각을 찾아 좌표를 계산
            if start + d >= half:
                t = (half - start) / d if d else 0.0
                lon, lat = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                break
        out.append({"at": int(round(r["at"])), "len": r["m"], "lat": round(lat, 6), "lon": round(lon, 6)})
    out = sorted(sorted(out, key=lambda h: -h["len"])[:most], key=lambda h: h["at"])
    return out


def inquiry(r):
    s = r["short"]
    why = (f"가는 길에 사고 위험 구간이 {s['l3']}m 있어 문의드립니다." if s["l3"] else
           f"가는 길에 신호등 없는 횡단보도가 {s['unsig']}곳 있어 문의드립니다." if s["unsig"] else "아이가 혼자 다닐 예정이라 문의드립니다.")
    asks = ["셔틀버스가 학교 앞까지 오나요?", "셔틀버스에서 내린 뒤 길을 건너야 하나요?",
            "하원할 때 선생님이 횡단보도까지 함께 가 주시나요?" if s["cross"] else "하원할 때 선생님이 건물 앞까지 함께 나와 주시나요?",
            "아이가 도착하거나 하원하면 문자로 알려 주시나요?"]
    return (f"안녕하세요. {r['schoolName']}에 다니는 아이를 보내려고 합니다.\n학교에서 걸어서 {s['min']}분({s['len']:,}m) 거리입니다. {why}\n\n"
            + "\n".join(f"{i}. {q}" for i, q in enumerate(asks, 1)))


def advice(r):
    s, tips = r["short"], []
    if r.get("round"):
        tips.append(f"지도상으로는 이 경로가 직선거리({r['crow']}m)의 {s['len'] / max(1, r['crow']):.1f}배입니다. 지도에 없는 샛길이나 횡단보도가 있다면 실제로는 더 가까울 수 있으니 직접 걸어서 확인해 보세요.")
    if s["l3"] >= 50:
        tips.append(f"최단경로에 사고 위험 구간이 {s['l3']}m 있습니다. 셔틀이 학교 앞까지 오는지, 학원 쪽 보도에서 내려 주는지 학원에 문의해 보세요.")
    elif s["l3"] > 0:
        tips.append(f"최단경로에 사고 위험 구간이 {s['l3']}m 있습니다. 짧은 구간이지만 그곳에서 길을 건너야 하는지 아이와 함께 걸으며 확인해 보세요.")
    if s["unsig"]:
        tips.append(f"신호등 없는 횡단보도가 {s['unsig']}곳 있습니다. 바로 앞에 주차된 차가 있으면 오는 차가 아이에게 보이지 않습니다. 한 걸음 나와서 멈추는 연습을 해 보고, 하원할 때 횡단보도까지 인솔해 주는지 학원에 문의해 보세요.")
    if s["nosw"] >= 30:
        tips.append(f"보도가 없는 큰길이 {s['nosw']}m 있습니다. 미리 함께 걸어 보고 어디에서 길을 건널지 정해 두세요.")
    if "safe" in r:
        f = r["safe"]; extra = max(0, f["len"] - s["len"]); gain = []
        if f["l3"] < s["l3"]:
            gain.append(f"사고 위험 구간이 {s['l3']}m에서 {f['l3']}m로")
        if f["unsig"] < s["unsig"]:
            gain.append(f"신호등 없는 횡단보도가 {s['unsig']}곳에서 {f['unsig']}곳으로")
        if not gain:
            gain.append(f"주의 구간이 {s['l2']}m에서 {f['l2']}m로")
        cost = f" (주의 구간은 {s['l2']}m에서 {f['l2']}m로 늘어납니다.)" if f["l3"] < s["l3"] and f["l2"] > s["l2"] else ""
        lead = f"안전경로로 가면 {extra}m 더 걷는 대신" if extra >= 1 else "안전경로로 가면 같은 거리로"
        tips.append(f"{lead} {', '.join(gain)} 줄어듭니다.{cost} 이번 주말에 아이와 함께 걸어 보세요.")
    elif s["l3"] > 0:
        tips.append(f"다른 길로 가도 위험 구간 {s['l3']}m를 피할 수 없습니다. 처음 며칠은 꼭 함께 걸으면서 어디에서 길을 건널지 정해 두세요.")
    if not tips:
        tips.append("최단경로에 사고 위험 구간도, 신호등 없는 횡단보도도 없습니다. 그래도 첫 주에는 함께 걸어 보세요.")
    return tips
