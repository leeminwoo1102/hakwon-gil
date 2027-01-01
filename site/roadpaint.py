"""경로 그림: 학교 정문에서 학원까지 가는 길을 위에서 아래로 곧게 펼쳐 그립니다(render.py에서 호출).

화면을 내리면 아이가 이 길을 따라 걸어가므로(app.js 7), 길은 세로 방향으로 실제 거리에 맞춰 그립니다.
첫 화면의 예시 경로와 학원 페이지의 학교별 경로(_walk.html의 scene)에 같은 그림을 사용합니다.

그림의 요소
  밝은 포장               보도. 5m마다 가는 줄눈, 25m와 100m마다 조금 진한 줄눈(왼쪽 눈금과 같은 기준)
  붉은 포장               사고 위험 상위 3% 구간(어린이보호구역의 붉은 미끄럼 방지 포장에서 가져온 색)
  가장자리의 주황색 선     상위 7% 구간
  흰 줄무늬               횡단보도. 데이터의 길이대로 그리되 최소 12px, 최대 30m. 신호등이 있으면 옆에 신호등을 그림
  노란 발자국             신호등 없는 횡단보도 앞에서 멈출 자리(학교 앞 횡단보도의 노란 발자국에서 가져온 모양)
  왼쪽의 곧은 길           최단경로
  오른쪽으로 갈라지는 길    안전경로. 두 경로가 실제로 갈라지는 지점에서 갈라지고, 다시 만나는 지점에서 만남

숫자는 모두 work/routes.json의 경로 데이터(pipeline/routes.py)를 사용합니다: 경로의 좌표와 등급, 횡단보도 위치(shortX, safeX).
거리 눈금은 최단경로 기준입니다. 안전경로는 갈라지는 지점과 만나는 지점 사이를 같은 높이에 맞춰 그립니다(더 긴 만큼 줄눈이 촘촘해집니다).
"""
import re
import math

W = 358.0           # 그림 폭(휴대폰 390px 화면에서 좌우 여백 16px을 뺀 값). 넓은 화면에서는 같은 비율로 확대
GUT = 46.0          # 왼쪽 눈금 위치
LANE = 88.0         # 보도 폭(style.css의 .rp-walk와 같은 값)
GAP = 46.0          # 두 경로 사이의 간격
CA = GUT + 8 + LANE / 2             # 최단경로의 중심
CB = CA + LANE + GAP                # 안전경로의 중심
TOP = 90.0          # 정문 영역(표지판과 문기둥, 아래에 아이가 설 자리)
FOOT = 136.0        # 학원 영역(건물과 간판)
TRANS = 34.0        # 갈라지고 만나는 데 필요한 길이(m)
STEP_M = 0.5        # 아이 한 걸음(m). 초등학교 저학년의 보폭을 어림한 값이며 화면에도 표시
CROSS_MAX = 30.0    # 횡단보도 하나를 그리는 최대 길이(m). OpenStreetMap에는 긴 구간 전체가 횡단보도로 기록된 곳이 있음(전체의 5%가 60m 초과).
                    # 이런 곳은 시작 위치부터 30m까지만 그리고 ‘멈춤’ 안내도 그만큼만 표시. 횟수는 한 곳으로 계산

# 발자국 한 쌍(26×30): 발끝이 진행 방향(아래)을 향함
_SOLE = ('<ellipse cx="6.4" cy="4.6" rx="3.9" ry="4.4"/>'
         '<path d="M2.2,13.6c0,-2.6 1.6,-3.6 4.2,-3.6s4.4,1 4.6,3.6c.3,3.4 1.4,5.6 1.4,8.8c0,4.2 -2.4,7.2 -6,7.2s-5.8,-3 -5.8,-7.2c0,-3.2 1.6,-5.4 1.6,-8.8z"/>')
FOOTPRINT = (f'<g id="UID-foot" class="rp-foot"><g id="UID-sole" class="rp-sole" transform="rotate(8 6 15)">{_SOLE}</g><use href="#UID-sole" transform="translate(34,0) scale(-1,1)"/></g>')   # UID: 그림마다 다른 id(paint에서 채움)


def steps(m):
    """거리(m)를 아이 걸음 수로 바꿉니다."""
    return int(round(m / STEP_M))


def more(extra):
    """얼마나 더 걷는지 표현합니다: “10m만 더 걸으면”. 100m가 넘으면 ‘만’을 빼고, 거리가 같으면 그렇게 적습니다."""
    return "같은 거리로" if extra < 1 else f"{extra:,}m{'만' if extra <= 100 else ''} 더 걸으면"


def verdict(route):
    """경로의 결과를 한 줄로 만듭니다: 얼마나 더 걸으면 무엇을 피할 수 있는지. 첫 화면의 큰 글자, 학원 페이지의 경로 제목, 학교 목록에서 모두 사용합니다.
    돌려주는 값: kind(아래 네 가지), head(큰 글자 두 줄), gain(줄어드는 항목 [{what, a, b}]), cost(대신 늘어나는 항목), note(작은 글자 한 줄), line(한 문장)
      detour   안전경로가 있고, 줄어드는 항목이 있음
      clean    안전경로가 없고, 최단경로에 위험 구간과 신호등 없는 횡단보도가 모두 없음
      cross    안전경로가 없고, 위험 구간은 없지만 신호등 없는 횡단보도를 건넘
      stuck    안전경로가 없고, 위험 구간을 지남(거리와 위험을 함께 고려해도 최단경로가 가장 나음: pipeline/routes.py의 tree(safe=True))
    """
    a = route["short"]; b = route.get("safe")
    if b:
        extra = max(0, b["len"] - a["len"])
        # 줄어드는 항목은 pipeline/routes.py의 worth() 결과(route["gain"])를 따름: 1 위험 구간, 2 신호등 없는 횡단보도, 3 주의 구간.
        # 위험 구간이 1~2m만 달라지면 줄었다고도 늘었다고도 표시하지 않음
        why = route.get("gain") or (1 if (a["l3"] - b["l3"] >= 10 or (a["l3"] > 0 and b["l3"] == 0)) and b["unsig"] <= a["unsig"] else 2 if b["unsig"] < a["unsig"] else 3)
        gain = []
        if why == 1:
            gain.append({"what": "위험 구간", "a": f'{a["l3"]}m', "b": f'{b["l3"]}m'})
        if why in (1, 2) and b["unsig"] < a["unsig"]:
            gain.append({"what": "신호등 없는 횡단보도", "a": f'{a["unsig"]}곳', "b": f'{b["unsig"]}곳'})
        if not gain:
            gain.append({"what": "주의 구간", "a": f'{a["l2"]}m', "b": f'{b["l2"]}m'})
        # 더 걷는 거리와 그 효과가 먼저 읽히도록 배치
        lead = more(extra); zero = why == 1 and b["l3"] == 0
        head = [lead if extra >= 1 else "같은 거리인데", "위험 구간 0m" if zero else "더 안전합니다"]
        line = lead + " " + ", ".join(f'{g["what"]} {g["a"]} → {g["b"]}' for g in gain)
        # 위험 구간이 줄지 않는 경로(2, 3)는 그 사실을 작은 글자로 표시
        left = f'위험 구간 {b["l3"]}m는 줄지 않습니다' if why != 1 and b["l3"] > 0 else ""
        # 길을 고른 뒤의 안내판(app.js 7의 reveal): rest는 ‘2번 안전경로는 …’, all은 ‘맞습니다. 2번이 안전경로입니다’ 다음에 이어짐
        if why == 1:
            rest = "위험 구간을 모두 피할 수 있습니다" if zero else f'위험 구간이 {b["l3"]}m로 줄어듭니다'
            whole = f'사고 위험 구간 {a["l3"]}m를 모두 피할 수 있습니다' if zero else f'사고 위험 구간이 {a["l3"]}m에서 {b["l3"]}m로 줄어듭니다'
        elif why == 2:
            rest = "신호등 없는 횡단보도를 건너지 않아도 됩니다" if b["unsig"] == 0 else f'신호등 없는 횡단보도가 {b["unsig"]}곳으로 줄어듭니다'
            whole = f'신호등 없는 횡단보도가 {a["unsig"]}곳에서 {b["unsig"]}곳으로 줄어듭니다'
        else:
            rest = f'주의 구간이 {b["l2"]}m로 줄어듭니다'; whole = f'주의 구간이 {a["l2"]}m에서 {b["l2"]}m로 줄어듭니다'
        return {"kind": "detour", "head": head, "lead": lead, "rest": rest, "all": whole, "gain": gain, "cost": [], "note": left, "line": line, "extra": extra, "why": why, "zero": zero}
    if a["l3"] == 0 and a["unsig"] == 0:
        return {"kind": "clean", "head": ["최단경로가 곧", "안전경로입니다"], "gain": [], "cost": [],
                "note": "위험 구간도, 신호등 없는 횡단보도도 없습니다" + (f'. 횡단보도 {a["cross"]}곳에는 모두 신호등이 있습니다' if a["cross"] else ""),
                "line": "최단경로에 위험 구간도, 신호등 없는 횡단보도도 없습니다", "extra": 0}
    if a["l3"] == 0:
        return {"kind": "cross", "head": ["위험 구간이", "없습니다"], "gain": [], "cost": [],
                "note": f'신호등 없는 횡단보도 {a["unsig"]}곳은 다른 길로 가도 피할 수 없습니다. 멈춰서 좌우를 살피는 연습을 해 두세요',
                "line": f'위험 구간은 없지만 신호등 없는 횡단보도 {a["unsig"]}곳을 건넙니다', "extra": 0}
    return {"kind": "stuck", "head": [f'위험 구간 {a["l3"]}m', "함께 걸어 주세요"], "gain": [], "cost": [],
            "note": "다른 길로 가도 위험 구간이 줄지 않습니다" + (f' · 신호등 없는 횡단보도 {a["unsig"]}곳' if a["unsig"] else ""),
            "line": f'다른 길로 가도 피할 수 없는 위험 구간 {a["l3"]}m' + (f', 신호등 없는 횡단보도 {a["unsig"]}곳' if a["unsig"] else ""), "extra": 0}


def _metres(line, lat):
    kx = 111320.0 * math.cos(math.radians(lat)); ky = 110540.0
    cum = [0.0]
    for a, b in zip(line, line[1:]):
        cum.append(cum[-1] + math.hypot((b[0] - a[0]) * kx, (b[1] - a[1]) * ky))
    return cum


def _runs(line, cum):
    """[시작 m, 끝 m, 등급] 목록. 구간의 등급은 양 끝 점 중 높은 쪽입니다(site/sketch.py의 _runs, app.js 6의 build와 같은 기준)."""
    out = []
    for i in range(len(line) - 1):
        lv = max(line[i][2], line[i + 1][2]); a, b = cum[i], cum[i + 1]
        if b - a <= 0:
            continue
        if out and out[-1][2] == lv:
            out[-1][1] = b
        else:
            out.append([a, b, lv])
    return out


def fit(lengths, total):
    """위험 구간마다 표시할 길이(m, 정수). 그림의 선은 모서리를 단순화해 실제보다 조금 짧으므로, 선에서 잰 길이를 그대로 반올림하면
    경로 전체의 위험 구간(total: pipeline/routes.py에서 계산한 값)과 1~2m씩 어긋납니다. 그래서 total을 구간 길이에 비례해 나누고,
    반올림하고 남은 값은 나머지가 큰 구간부터 1m씩 더합니다. 합은 항상 total과 같습니다(그림의 글자, 설명 문장, 로드뷰 목록에서 함께 사용)."""
    s = sum(lengths)
    if not lengths or s <= 0 or total <= 0:
        return [int(round(x)) for x in lengths]
    raw = [x * total / s for x in lengths]
    out = [int(x) for x in raw]
    for i in sorted(range(len(raw)), key=lambda i: (out[i] - raw[i], i))[:total - sum(out)]:
        out[i] += 1
    return out


def shared(short, safe, cs):
    """두 경로가 정문에서 함께 가는 길이(m)와 학원 앞에서 다시 함께 가는 길이(m)를 돌려줍니다."""
    a = [tuple(q[:2]) for q in short]; b = [tuple(q[:2]) for q in safe]
    i = 0
    while i < min(len(a), len(b)) - 1 and a[i + 1] == b[i + 1]:
        i += 1
    j = 0
    while j < min(len(a), len(b)) - 1 - i and a[-2 - j] == b[-2 - j]:
        j += 1
    return cs[i], cs[-1] - cs[-1 - j]


def _smooth(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


class _Lane:
    """경로 하나: 정문에서 m만큼 걸어간 지점의 화면 좌표를 계산합니다.
    최단경로는 곧게 내려갑니다(y = 정문 + m × 축척). 안전경로는 함께 가는 앞뒤 구간에서는 최단경로와 같은 위치에 있고,
    그 사이는 갈라지는 지점과 만나는 지점의 높이에 맞춰 고르게 배치합니다. 갈라질 때와 만날 때는 TRANS m에 걸쳐 옆으로 이동합니다."""
    def __init__(self, key, total, side, pre, suf, y0, s, ref):
        # ref: 최단경로의 길이(거리 기준). pre, suf: 정문과 학원 앞에서 함께 가는 길이
        self.key = key; self.total = total; self.side = side; self.pre = pre; self.suf = suf; self.y0 = y0; self.s = s
        self.ya = y0 + pre * s; self.yb = y0 + (ref - suf) * s; self.mid = max(1e-6, total - pre - suf)

    def y(self, m):
        if self.side == CA or m <= self.pre:
            return self.y0 + m * self.s
        if m >= self.total - self.suf:
            return self.yb + (m - (self.total - self.suf)) * self.s
        return self.ya + (m - self.pre) / self.mid * (self.yb - self.ya)

    def x(self, m):
        if self.side == CA:
            return CA
        return CA + (self.side - CA) * min(_smooth((m - self.pre) / TRANS), _smooth((self.total - self.suf - m) / TRANS))

    def at(self, m):
        """(x, y, 그 지점에서 길이 기울어진 각도)를 돌려줍니다."""
        m = max(0.0, min(self.total, m))
        e = 0.5; a, b = max(0.0, m - e), min(self.total, m + e)
        return self.x(m), self.y(m), math.atan2(self.x(b) - self.x(a), self.y(b) - self.y(a))

    def bends(self, a, b):
        """a~b m 사이에서 길이 옆으로 이동하는 부분의 점(4m마다). 곧은 부분은 점이 필요 없습니다."""
        if self.side == CA:
            return []
        out = []
        for lo, hi in ((self.pre, self.pre + TRANS), (self.total - self.suf - TRANS, self.total - self.suf)):
            m = max(a, lo)
            while m < min(b, hi):
                if m > a: out.append(m)
                m = math.floor(m / 4 + 1) * 4
            if a < hi < b: out.append(hi)
        return sorted(set(out))

    def d(self, a, b):
        pts = [a] + self.bends(a, b) + [b]
        return "M" + "L".join(f"{self.x(m):.1f},{self.y(m):.1f}".replace(".0,", ",") for m in pts)

    def part(self, a, b, cls):
        """경로의 a~b m 구간을 정해진 폭의 선으로 그립니다. 폭(LANE)은 style.css의 .rp-walk, .rp-hot, .rp-j, .rp-cut에 있습니다."""
        a = max(0.0, a); b = min(self.total, b)
        if b <= a:
            return ""
        return f'<path class="{cls}" d="{self.d(a, b)}"/>'

    def samples(self):
        """스크롤할 때 아이를 세울 위치: [x, y, 정문에서 m]. 곧은 부분은 양 끝만 있으면 됩니다(app.js가 사이를 계산)."""
        ms = [0.0] + self.bends(0.0, self.total) + [self.total]
        if self.side != CA:
            ms += [self.pre, self.total - self.suf]
        return [[round(self.x(m), 1), round(self.y(m), 1), round(m, 1)] for m in sorted(set(ms))]


def paint(place, route, school_url="", place_url="", ai=0, uid="rp"):
    """경로 하나의 그림과, 그림을 움직이는 데 필요한 값을 만듭니다.
    돌려주는 값: svg(문자열), h(그림 높이), meta(app.js에서 사용하는 값: 경로별 아이의 위치와 위험 구간), say(그림을 설명하는 문장),
    fork(갈림길까지의 거리 m 또는 None), room(갈림길 위쪽에 글을 넣을 자리가 있는지)"""
    lat = place["lat"]
    a_line = route["shortLine"]; ca = _metres(a_line, lat); la = ca[-1] or 1.0
    has = "safeLine" in route
    pre = suf = 0.0
    if has:
        b_line = route["safeLine"]; cb = _metres(b_line, lat); lb = cb[-1] or 1.0
        pre, suf = shared(a_line, b_line, ca)
        apart = lb - pre - suf                              # 두 경로가 서로 다른 구간의 길이
        if apart <= TRANS * 2:                              # 갈라졌다가 바로 만나는 경로: 그릴 자리가 없으면 하나로 그림
            has = False; pre = suf = 0.0
    s = max(1.1, min(2.0, 1000.0 / la)); s = min(4.0, max(s, 300.0 / la))     # 1m를 몇 px로 그릴지: 경로가 길면 줄이고 아주 짧으면 늘림
    y0 = TOP; y1 = TOP + la * s; h = y1 + FOOT
    A = _Lane("a", la, CA, 0, 0, y0, s, la)
    lanes = [("short", A, _runs(a_line, ca), route.get("shortX", []), 0.0, la)]
    if has:
        B = _Lane("b", lb, CB, pre, suf, y0, s, la)
        lanes.append(("safe", B, _runs(b_line, cb), route.get("safeX", []), pre, lb - suf))
    # 위험 구간마다 표시할 길이: 경로 전체의 위험 구간(short.l3, safe.l3)에 맞춰 나눈 값. {경로: {구간 시작 m: 표시할 m}}
    fitted = {}
    for key, L, rr, xs, lo, hi in lanes:
        hr = [(a, b) for a, b, lv in rr if lv == 3 and b > a]
        fitted[key] = dict(zip((a for a, b in hr), fit([b - a for a, b in hr], route[key]["l3"])))
    body = []
    for key, L, rr, xs, lo, hi in reversed(lanes):         # 안전경로를 먼저 그리고 그 위에 최단경로를 그림
        xs = [[x[0], max(min(x[1], CROSS_MAX), 12.0 / s), x[2]] for x in xs if lo - 1 <= x[0] <= hi + 1]      # 그리는 길이: 최소 12px, 최대 30m
        for at, ln, sig in xs:                              # 횡단보도가 지나는 찻길의 가장자리
            xa, ya, _ = L.at(at); xb, yb, _ = L.at(at + ln)
            body += [f'<path class="rp-kerb" d="M{xa - LANE / 2 - 16:.1f},{yy:.1f}h{LANE + 32:.0f}"/>' for yy in (ya, yb)]
        body.append(L.part(lo, hi, "rp-walk"))
        nth = 0
        for a, b, lv in rr:
            a, b = max(a, lo), min(b, hi)
            if b <= a:
                continue
            if lv == 3:
                # pathLength 1, --i: 길을 고르면 위험 구간이 정문 쪽부터 차례로 나타남(style.css의 .told .rp-hot)
                body.append(L.part(a, b, "rp-hot").replace('<path ', f'<path pathLength="1" style="--i:{nth}" ', 1)); nth += 1
            elif lv == 2:
                edge = (lo + TRANS, hi - TRANS) if key == "safe" else (lo, hi)      # 휘어지는 부분에는 가장자리 선을 그리지 않음
                ea, eb = max(a, edge[0]), min(b, edge[1])
                if eb - ea >= 3:
                    (xa, ya, _), (xb, yb, _) = L.at(ea), L.at(eb)
                    body += [f'<path class="rp-edge" d="M{xa + d:.1f},{ya:.1f}V{yb:.1f}"/>' for d in (-(LANE / 2 - 5.5), LANE / 2 - 5.5)]
        # 줄눈: 같은 길을 1px 선과 5m 간격의 점선으로 한 번 더 그려, 5m마다 길을 가로지르는 선을 만듦.
        # 최단경로에는 25m와 100m마다 조금 진한 선을 추가(왼쪽 눈금과 같은 기준). 첫 선이 정문과 겹치지 않도록 한 칸 뒤에서 시작
        for cls, every, thick in (("", 5, 1), (" rp-j25", 25, 1), (" rp-j100", 100, 1.5)) if key == "short" else (("", 5, 1),):
            if hi - lo > every:
                body.append(f'<path class="rp-j{cls}" d="{L.d(lo, hi)}" stroke-dasharray="{thick:g} {every * s - thick:.2f}" stroke-dashoffset="{-(every * s - thick / 2):.2f}"/>')
        for at, ln, sig in xs:                              # 횡단보도: 보도가 끊기고 흰 줄무늬
            body.append(L.part(at, at + ln, "rp-cut"))
            xa, ya, _ = L.at(at); xb, yb, _ = L.at(at + ln)
            n = max(2, int((yb - ya) / 6.5)); gap = (yb - ya) / n
            body += [f'<rect class="rp-zebra" x="{xa - LANE / 2 + 5:.1f}" y="{ya + gap * i + gap * 0.24:.1f}" width="{LANE - 10:.0f}" height="{gap * 0.52:.1f}"/>' for i in range(n)]
            if sig:
                body.append(f'<g class="rp-lamp" transform="translate({xa + LANE / 2 + 6:.1f},{ya - 5:.1f})"><rect width="11" height="27"/><circle cx="5.5" cy="5.5" r="3" fill="#de2016"/><circle cx="5.5" cy="13.5" r="3" fill="#ffd400"/><circle cx="5.5" cy="21.5" r="3" fill="#2aa84a"/></g>')
            else:
                body.append(f'<use href="#{uid}-foot" x="{xa - 17:.1f}" y="{ya - 35:.1f}"/>')
    o = [f'<svg class="rp" id="{uid}" viewBox="0 0 {W:.0f} {h:.0f}" width="{W:.0f}" height="{h:.0f}" role="img" aria-labelledby="{uid}-d">', '<desc id="{uid}-d"></desc>',
         "<defs>" + FOOTPRINT.replace("UID", uid) + "</defs>"] + body
    k = 100                                                 # 눈금: 100m마다 거리와 걸음 수
    while k < la - 20:
        _, y, _ = A.at(k)
        o.append(f'<path class="rp-tick" d="M{GUT - 6:.0f},{y:.1f}h12"/><text class="rp-tm" x="{GUT - 10:.0f}" y="{y + 4:.1f}">{k}m</text><text class="rp-ts" x="{GUT - 10:.0f}" y="{y + 18:.1f}">{steps(k):,}걸음</text>')
        k += 100
    for key, L, rr, xs, lo, hi in lanes:                    # 위험 구간의 길이를 횡단보도를 피해 가장 넓은 자리에 표시
        for a0, b0, lv in rr:
            a, b = max(a0, lo), min(b0, hi)
            if lv != 3 or b - a < 20:
                continue
            # 표시할 길이: 갈림길 때문에 일부만 그려진 구간은 그려진 만큼만
            metres = fitted[key][a0] if (a, b) == (a0, b0) else int(round(fitted[key][a0] * (b - a) / (b0 - a0)))
            cuts = sorted((max(a, at - 14), min(b, at + ln + 2)) for at, ln, sig in xs if at + ln > a and at < b)
            free, cur = [], a
            for c0, c1 in cuts:
                if c0 > cur: free.append((cur, c0))
                cur = max(cur, c1)
            if b > cur: free.append((cur, b))
            if not free:
                continue
            f0, f1 = max(free, key=lambda t: t[1] - t[0])
            if (f1 - f0) * s < 36:
                continue
            x, y, _ = L.at((f0 + f1) / 2)
            # rp-zl: 아이가 글자 위에 있는 동안 흐리게 표시(app.js 7의 clear)
            o.append(f'<g class="rp-zl"><text class="rp-zn" x="{x:.1f}" y="{y + 1:.1f}">{metres}m</text><text class="rp-zt" x="{x:.1f}" y="{y + 17:.1f}">위험 구간</text></g>')
    o.append(f'<rect class="rp-mask" x="{CA - LANE / 2 - 20:.0f}" y="{y0 - 46:.0f}" width="{W - (CA - LANE / 2 - 20):.0f}" height="46"/>')      # 정문에서 바로 갈라지는 길이 정문 위로 나오지 않도록 덮음
    # 정문: 표지판과 문기둥. 학원: 건물과 간판
    gate = route["schoolName"].replace("초등학교", "초") + " 정문"
    gw = max(LANE + 20, 15.5 * len(gate) + 14); gx = CA - LANE / 2 - 8
    plate = f'<rect x="{gx:.0f}" y="4" width="{gw:.0f}" height="36"/><text x="{gx + gw / 2:.0f}" y="28">{gate}</text>'
    o.append(f'<g class="rp-gate">{f"<a href={chr(34)}{school_url}{chr(34)}>{plate}</a>" if school_url else plate}'
             f'<rect class="rp-post" x="{CA - LANE / 2 - 9:.0f}" y="{TOP - 20:.0f}" width="8" height="20"/><rect class="rp-post" x="{CA + LANE / 2 + 1:.0f}" y="{TOP - 20:.0f}" width="8" height="20"/></g>')
    name = place["name"]; bw = W - gx - 2
    fs = 17 if len(name) <= 14 else 15 if len(name) <= 17 else 13
    sign = f'<rect class="rp-sgn" x="{gx + 12:.0f}" y="{y1 + 28:.0f}" width="{bw - 24:.0f}" height="34"/><text class="rp-dn" x="{gx + bw / 2:.0f}" y="{y1 + 51:.0f}" font-size="{fs}">{name}</text>'
    o.append(f'<g class="rp-door"><rect class="rp-roof" x="{gx:.0f}" y="{y1:.0f}" width="{bw:.0f}" height="{FOOT - 36:.0f}"/><rect class="rp-mat" x="{CA - 22:.0f}" y="{y1 - 3:.0f}" width="44" height="8"/>'
             f'{f"<a href={chr(34)}{place_url}{chr(34)}>{sign}</a>" if place_url else sign}'
             + (f'<text class="rp-da" x="{gx + bw / 2:.0f}" y="{y1 + 83:.0f}">이번 주 AI {ai}개가 추천했습니다</text>' if ai else "") + "</g>")
    o.append("</svg>")
    # 그림 설명: 화면 낭독기로 듣거나 HTML만 읽는 경우에도 같은 내용을 알 수 있도록 함
    m1 = route["short"]
    hot = [(round(a), fitted["short"][a]) for a, b, lv in lanes[0][2] if lv == 3 and b - a >= 1]
    say = f'{route["schoolName"]} 정문에서 {name}까지 최단경로는 {m1["len"]:,}m입니다. '
    if hot:
        say += "정문에서 " + ", ".join(f"{a}m 지점부터 {n}m" for a, n in hot[:4]) + ("가" if len(hot) == 1 else " 구간이") + (f' 사고 위험 상위 3% 구간이고(총 {m1["l3"]}m), ' if len(hot) > 1 else " 사고 위험 상위 3% 구간이고, ")
    else:
        say += "사고 위험 상위 3% 구간은 없고, "
    say += f'횡단보도는 {m1["cross"]}곳입니다' + (f'(신호등 없는 곳 {m1["unsig"]}곳). ' if m1["cross"] else ". ")
    if has:
        m2 = route["safe"]
        far = m2["len"] - m1["len"]
        say += (f'안전경로는 정문에서 {round(pre)}m 지점에서 갈라지며 {m2["len"]:,}m입니다({f"{far}m 더 걷습니다" if far >= 1 else "거리는 같습니다"}). '
                f'사고 위험 구간은 {m2["l3"]}m, 횡단보도는 {m2["cross"]}곳' + (f'(신호등 없는 곳 {m2["unsig"]}곳)' if m2["cross"] else "") + "입니다.")
    svg = re.sub(r"(\d)\.0+(?=[^\d])|(\.\d*[1-9])0+(?=[^\d])", lambda m: m[1] or m[2], "".join(o))      # 좌표 끝의 0을 제거(98.0 → 98)
    svg = re.sub(r'(?:<path class="rp-edge" d="[^"]+"/>){2,}', lambda m: '<path class="rp-edge" d="' + "".join(re.findall(r' d="([^"]+)"', m[0])) + '"/>', svg)      # 이어지는 보도 경계선은 path 하나로 합침
    svg = svg.replace('<desc id="{uid}-d"></desc>', f'<desc id="{uid}-d">{say}</desc>')
    # app.js 7에서 사용하는 값. 경로별 len(그림에 그린 선의 길이 m), m(화면에 표시하는 실제 거리 m), l3(위험 구간 m)
    #   at(아이의 위치 [x, y, 선에서의 m]), hot(위험 구간 [시작, 끝]), x(신호등 없는 횡단보도 [시작, 길이]), s(신호등 있는 횡단보도. 있을 때만)
    def lane_meta(key, L, rr, xs, lo, hi, m):
        return {"len": round(L.total, 1), "m": m["len"], "l3": m["l3"], "at": L.samples(),
                "hot": [[round(a, 1), round(b, 1)] for a, b, lv in rr if lv == 3 and b - a >= 1],
                "x": [[at, round(min(ln, CROSS_MAX), 1)] for at, ln, sig in xs if not sig and lo - 1 <= at <= hi + 1],
                **({"s": lit} if (lit := [[at, round(min(ln, CROSS_MAX), 1)] for at, ln, sig in xs if sig and lo - 1 <= at <= hi + 1]) else {})}
    meta = {"w": W, "h": round(h, 1), "y0": y0, "y1": round(y1, 1), "step": STEP_M, "short": lane_meta(*lanes[0][:4], 0.0, la, m1)}
    if has:
        meta["safe"] = lane_meta(*lanes[1][:4], 0.0, lb, route["safe"])      # 안전경로는 정문부터 학원까지 전체(함께 가는 구간의 횡단보도와 위험 구간도 포함)
    # 갈림길 위 오른쪽의 빈 곳에 결과 한 줄(10m만 더 걸으면 …)을 표시(room). 그 아래에 ‘집에서 미리 걸어 보기’ 버튼을 넣을 자리도 있으면 roomy. 표지판이 넓으면 그 아래부터, 갈림길이 너무 가까우면 그림 위에 따로 표시.
    # 경로가 하나뿐이면 오른쪽이 비어 있으므로 항상 그 자리에 표시
    v = verdict(route)
    if v["kind"] == "detour" and not has:                   # 안전경로가 있지만 최단경로와 다른 구간이 짧아 하나로 그린 경우
        v["note"] = (v["note"] + ". " if v["note"] else "") + f'두 경로가 {round(apart)}m만 달라 그림에는 하나로 그렸습니다. 안전경로는 ‘실제 경로 모양 보기’에 점선으로 표시됩니다'
    need = (108 if v["kind"] == "detour" else 86) + 26 * (len(v["gain"]) + len(v["cost"])) + (48 if v["note"] else 0)
    say_top = 4 if gx + gw <= CA + LANE / 2 + 16 else 48
    fork_y = y0 + pre * s if has else None
    def slim(v):                                             # HTML에 넣는 값도 끝의 0을 제거하고 짧게 저장
        return [slim(x) for x in v] if isinstance(v, (list, tuple)) else {k: slim(x) for k, x in v.items()} if isinstance(v, dict) else int(v) if isinstance(v, float) and v == int(v) else v
    meta = slim(meta)
    rows = [{"name": "최단경로", **{k: m1[k] for k in ("len", "min", "l3", "l2", "cross", "unsig")}, "runs": len(hot)}]
    if "safe" in route:
        m2 = route["safe"]
        rows.append({"name": "안전경로", **{k: m2[k] for k in ("len", "min", "l3", "l2", "cross", "unsig")}})
    return {"svg": svg, "h": round(h), "meta": meta, "say": say, "has": has, "fork": round(pre) if has else None,
            "forkY": round(y0 + (pre + TRANS + 16) * s) if has else None,          # 두 경로의 표지판 높이
            "sayTop": say_top, "room": bool(not has or fork_y + 10 - say_top >= need), "roomy": bool(not has or fork_y + 10 - say_top >= need + 56), "scale": round(s, 2), "v": v, "rows": rows,
            "sayH": need}
