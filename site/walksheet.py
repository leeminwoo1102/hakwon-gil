"""이번 주에 걸어 본 길 전부를 그림 한 장에 겹칠 자료: dist/data/walks.json

첫 화면의 ‘길 N개를 걸어 보았습니다’ 그림(site/assets/app.js 의 8)이 읽는다. 학교마다 다른 정문을 한 점에 겹쳐 놓고,
길마다 실제 방향과 거리 그대로 뻗어 나가게 그린다. 위험 상위 3% 구간인지는 토막마다 들어 있다.

길 하나 = 정문(0, 0)에서 시작하는 걸음의 줄. 걸음 하나 = 글자 두 개.
  첫 글자: 동쪽으로 간 칸 수 + 21 (위험 구간이면 43 을 더한다)     둘째 글자: 북쪽으로 간 칸 수 + 21     한 칸 = 3m, 한 걸음은 -21~21칸
  길과 길 사이는 빈칸. 글자는 ABC 의 자리로 읽는다.
길 4,581개가 130KB 쯤(받을 때는 100KB)이다. 만들고 나서 다시 풀어, 길의 수와 위험 구간을 지나는 길의 수가 계산 결과(work/facts.json)와 같은지 본다."""
import math

UNIT, REACH = 3, 21
ABC = "".join(chr(c) for c in range(35, 123) if c != 92)[:2 * (2 * REACH + 1)]      # 큰따옴표와 역슬래시는 쓰지 않는다


def _thin(pts, tol):
    """곧은 데의 점을 덜어 낸다(Douglas-Peucker). 두 끝은 남긴다"""
    if len(pts) < 3:
        return pts
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    L = math.hypot(x1 - x0, y1 - y0)
    far, at = -1, 0
    for i in range(1, len(pts) - 1):
        x, y = pts[i]
        d = abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / L if L else math.hypot(x - x0, y - y0)
        if d > far:
            far, at = d, i
    return _thin(pts[:at + 1], tol)[:-1] + _thin(pts[at:], tol) if far > tol else [pts[0], pts[-1]]


def _one(line):
    """길 하나 → 글자. line = [[경도, 위도, 단계], …] 정문부터"""
    lon, lat = line[0][0], line[0][1]
    kx, ky = 111320 * math.cos(math.radians(lat)), 110540
    P = [((q[0] - lon) * kx, (q[1] - lat) * ky) for q in line]
    runs = []                                                     # 위험 구간과 아닌 구간으로 끊는다: 끊긴 자리는 점을 남긴다
    for i in range(len(P) - 1):
        hot = max(line[i][2], line[i + 1][2]) == 3
        if not runs or runs[-1][0] != hot:
            runs.append((hot, [P[i]]))
        runs[-1][1].append(P[i + 1])
    out, cx, cy = [], 0, 0
    for hot, pts in runs:
        wrote = False
        for x, y in _thin(pts, 2.5)[1:]:
            tx, ty = round(x / UNIT), round(y / UNIT)
            n = max(1, math.ceil(max(abs(tx - cx), abs(ty - cy)) / REACH))
            sx, sy = cx, cy
            for k in range(1, n + 1):
                nx, ny = sx + round((tx - sx) * k / n), sy + round((ty - sy) * k / n)
                if nx == cx and ny == cy:
                    continue
                out.append(ABC[nx - cx + REACH + (43 if hot else 0)] + ABC[ny - cy + REACH]); cx, cy = nx, ny; wrote = True
        if hot and not wrote:                                     # 한 칸보다 짧은 위험 구간도 지난 것은 지난 것이다
            out.append(ABC[REACH + 43] + ABC[REACH])
    return "".join(out)


def read(text):
    """풀기: 길마다 [(동쪽 m, 북쪽 m, 위험 구간인가), …]"""
    at = {c: i for i, c in enumerate(ABC)}
    for w in text.split(" "):
        x = y = 0; o = []
        for i in range(0, len(w), 2):
            a, b = at[w[i]], at[w[i + 1]]
            x += a % 43 - REACH; y += b - REACH
            o.append((x * UNIT, y * UNIT, a >= 43))
        yield o


def build(places, walks, through, week):
    lines = [r["shortLine"] for p in places for r in p.get("routes", [])]
    text = " ".join(_one(l) for l in lines)
    back = list(read(text))
    hot = sum(any(s[2] for s in w) for w in back)
    if len(back) != walks or hot != through:
        raise SystemExit("walksheet: 길 %d개(계산 %d), 위험 구간을 지나는 길 %d개(계산 %d)가 맞지 않습니다" % (len(back), walks, hot, through))
    return {"week": week, "unit": UNIT, "abc": ABC, "walks": text}
