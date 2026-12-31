"""이번 주에 계산한 모든 경로를 그림 한 장에 겹쳐 그리기 위한 데이터를 만듭니다: dist/data/walks.json

첫 화면의 ‘최단경로 3개 중 2개는 사고 위험 구간을 지납니다’ 그림(site/assets/app.js 8)에서 사용합니다.
학교마다 다른 정문을 한 점에 모으고, 경로마다 실제 방향과 거리대로 그립니다. 위험 상위 3% 구간인지는 조각마다 표시합니다.

경로 하나는 정문(0, 0)에서 시작하는 조각의 목록이고, 조각 하나는 글자 두 개입니다.
  첫 글자: 동쪽으로 이동한 칸 수 + 21(위험 구간이면 43을 더함)     둘째 글자: 북쪽으로 이동한 칸 수 + 21     한 칸은 3m, 조각 하나는 -21~21칸
  경로 사이는 빈칸으로 구분하고, 글자는 ABC에서의 위치로 읽습니다.
경로 4,581개가 130KB 정도입니다(전송할 때는 100KB). 만든 뒤 다시 풀어 전체 경로 수와 위험 구간을 지나는 경로 수가 계산 결과(work/facts.json)와 같은지 확인합니다."""
import math

UNIT, REACH = 3, 21
ABC = "".join(chr(c) for c in range(35, 123) if c != 92)[:2 * (2 * REACH + 1)]      # 큰따옴표와 역슬래시는 사용하지 않음


def _thin(pts, tol):
    """곧은 부분의 점을 줄입니다(Douglas-Peucker). 양 끝은 남깁니다."""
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
    """경로 하나를 글자로 바꿉니다. line = [[경도, 위도, 등급], …], 정문부터"""
    lon, lat = line[0][0], line[0][1]
    kx, ky = 111320 * math.cos(math.radians(lat)), 110540
    P = [((q[0] - lon) * kx, (q[1] - lat) * ky) for q in line]
    runs = []                                                     # 위험 구간과 아닌 구간으로 나누고, 나뉜 지점의 점은 유지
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
        if hot and not wrote:                                     # 한 칸보다 짧은 위험 구간도 지난 것으로 처리
            out.append(ABC[REACH + 43] + ABC[REACH])
    return "".join(out)


def read(text):
    """글자를 다시 경로로 풉니다: 경로마다 [(동쪽 m, 북쪽 m, 위험 구간 여부), …]"""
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
