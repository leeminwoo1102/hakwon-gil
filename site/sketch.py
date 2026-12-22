"""길 하나를 그리고 말로 옮기는 두 함수 (render.py 가 길마다 부른다).

sketch(place, route)  약도 SVG: 위험 격자(상위 3% 빨강, 7% 주황), 가장 짧은 길(먹선), 그 길의 상위 3% 구간(빨간 굵은 선),
                      돌아가는 길(점선), 학교 정문(노란 네모), 학원(동그라미), 100m 자
advice(route)         ‘이 길이라면 물어볼 것’: 그 길의 숫자(위험 구간 길이, 신호 없는 횡단 수, 보도 없는 구간, 돌아가면 줄어드는 양)로 만든 문장
"""
import math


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
    out = [f'<svg class="sketch" viewBox="0 0 {w} {h}" role="img" aria-label="{route["schoolName"]} 정문에서 {place["name"]}까지 걷는 길 약도">']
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
    out.append(f'<rect class="gate" x="{X(sx) - 5}" y="{Y(sy) - 5}" width="10" height="10"/><text x="{X(sx) + 8}" y="{Y(sy) + 4}">학교 정문</text>')
    out.append(f'<circle class="door" cx="{X(ex)}" cy="{Y(ey)}" r="6"/><text x="{X(ex) + 9}" y="{Y(ey) + 4}">학원</text>')
    bar = 100 * s
    out.append(f'<path class="scale" d="M10,{h - 10}h{round(bar, 1)}"/><text class="sc" x="10" y="{h - 14}">100m</text></svg>')
    return "".join(out)


def advice(r):
    s, tips = r["short"], []
    if r.get("round"):
        tips.append(f"보행망 자료로는 이 길이 직선거리({r['crow']}m)의 {s['len'] / max(1, r['crow']):.1f}배로 돌아갑니다. 지도에 없는 통로나 건널목이 있으면 실제로는 더 짧습니다. 아래 숫자는 참고로만 보고 직접 걸어 확인해 보세요.")
    if s["l3"] >= 50:
        tips.append(f"가장 짧은 길로는 사고 위험 상위 3% 구간을 {s['l3']}m 걷습니다. 셔틀이 학교 앞에서 서는지, 내리는 곳이 학원 쪽 보도인지 물어보세요.")
    if s["unsig"]:
        tips.append(f"신호 없는 횡단보도를 {s['unsig']}번 건넙니다. 하원 때 건널목까지 인솔하는지 물어보세요.")
    if s["nosw"] >= 30:
        tips.append(f"보도가 없는 큰길 구간이 {s['nosw']}m 있습니다. 아이와 미리 걸어 보고 건너는 지점을 정해 두세요.")
    if "safe" in r:
        f = r["safe"]; gain = []
        if f["l3"] < s["l3"]:
            gain.append(f"위험 상위 3% 구간이 {s['l3']}m에서 {f['l3']}m로")
        if f["unsig"] < s["unsig"]:
            gain.append(f"신호 없는 횡단이 {s['unsig']}번에서 {f['unsig']}번으로")
        if not gain:
            gain.append(f"위험 상위 7% 구간이 {s['l2']}m에서 {f['l2']}m로")
        cost = f" 대신 상위 7% 구간은 {s['l2']}m에서 {f['l2']}m로 늘어납니다." if f["l3"] < s["l3"] and f["l2"] > s["l2"] else ""
        tips.append(f"{max(0, f['len'] - s['len'])}m 돌아가면 {', '.join(gain)} 줄어듭니다.{cost} 점선 길로 한 번 같이 걸어 보세요.")
    if not tips:
        tips.append("가장 짧은 길에 위험 상위 3% 구간과 신호 없는 횡단이 없습니다. 그래도 첫 주는 같이 걸어 보세요.")
    return tips
