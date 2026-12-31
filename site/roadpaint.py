"""길바닥 그림 — 학교 정문에서 학원까지의 길을 위에서 아래로 편 그림 (첫 화면의 장면, render.py 가 부른다).

화면을 내리면 아이가 이 길을 따라 걷는다(app.js 7). 그래서 길은 세로로, 거리에 맞춰 그린다.
첫 화면의 이번 주 길과 학원 페이지의 학교마다(_walk.html 의 scene) 같은 그림을 쓴다.

그리는 것과 그 뜻
  밝은 포장             보도. 5m마다 가는 줄눈, 25m·100m마다 조금 진한 줄눈(왼쪽 눈금과 같은 자)
  붉은 포장             사고 위험 상위 3% 구간 (어린이보호구역의 붉은 미끄럼방지 포장에서 가져옴)
  가장자리의 주황 선     상위 7% 구간
  보도가 끊기고 흰 줄    횡단보도(자료의 길이만큼. 12px 보다 짧으면 보이게 12px 로, 30m 보다 길면 30m 까지만). 신호가 있으면 옆에 신호등
  노란 발자국           신호 없는 횡단보도 앞, 멈춰 서는 자리 (학교 앞 횡단보도의 노란 발자국에서 가져옴)
  왼쪽의 곧은 길         최단경로
  오른쪽으로 나갔다 오는 길  안전경로: 두 길이 실제로 갈라지는 지점에서 갈라지고, 다시 만나는 지점에서 만난다

숫자는 모두 work/routes.json 의 길(pipeline/routes.py)에서 온다: 길의 점과 등급, 횡단보도 위치(shortX·safeX).
거리의 자는 최단경로이다. 안전경로는 갈림길과 만나는 곳 사이를 같은 높이에 맞춰 그린다(조금 더 긴 만큼 촘촘해진다).
"""
import re
import math

W = 358.0           # 그림 폭(휴대폰 390px 화면에서 양옆 16px 을 뺀 값). 넓은 화면에서는 이 비율 그대로 커진다
GUT = 46.0          # 왼쪽 눈금 자리
LANE = 88.0         # 보도 폭
GAP = 46.0          # 두 길 사이
CA = GUT + 8 + LANE / 2             # 최단경로의 가운데
CB = CA + LANE + GAP                # 안전경로의 가운데
TOP = 90.0          # 정문 자리(문패와 문기둥, 그 아래 아이가 설 자리)
FOOT = 136.0        # 학원 자리(건물과 간판)
TRANS = 34.0        # 갈라지고 만나는 데 쓰는 길이(m)
STEP_M = 0.5        # 아이 한 걸음(m). 초등 저학년의 보폭을 어림한 값으로, 화면에도 그렇게 적는다
CROSS_MAX = 30.0    # 횡단보도 하나를 그리는 길이의 한도(m). 보행망 자료(OpenStreetMap)에는 긴 길 전체가 횡단 구간으로 적힌 곳이 있다(횡단 구간의 5%가 60m 를 넘는다):
                    # 그런 곳은 구간이 시작하는 자리에 30m 까지만 그리고, 화면의 ‘멈춤’ 알림도 그만큼만 낸다. 건너는 횟수는 자료 그대로 한 번으로 센다

# 발자국 한 쌍(26×30): 걷는 쪽(아래)으로 발끝이 가게, 위가 뒤꿈치. 신발 바닥 모양
_SOLE = ('<ellipse cx="6.4" cy="4.6" rx="3.9" ry="4.4"/>'
         '<path d="M2.2,13.6c0,-2.6 1.6,-3.6 4.2,-3.6s4.4,1 4.6,3.6c.3,3.4 1.4,5.6 1.4,8.8c0,4.2 -2.4,7.2 -6,7.2s-5.8,-3 -5.8,-7.2c0,-3.2 1.6,-5.4 1.6,-8.8z"/>')
FOOTPRINT = (f'<g id="UID-foot" class="rp-foot"><g id="UID-sole" class="rp-sole" transform="rotate(8 6 15)">{_SOLE}</g><use href="#UID-sole" transform="translate(34,0) scale(-1,1)"/></g>')   # UID: 그림마다 다른 id (paint 가 바꿔 넣는다)


def steps(m):
    """미터를 아이 걸음 수로."""
    return int(round(m / STEP_M))


def count_ko(n):
    """걸음 수를 우리말 수로 (스무, 서른여섯). 100부터는 숫자."""
    ones = ["", "한", "두", "세", "네", "다섯", "여섯", "일곱", "여덟", "아홉"]
    tens = ["", "열", "스물", "서른", "마흔", "쉰", "예순", "일흔", "여든", "아흔"]
    if n <= 0 or n > 99:
        return f"{n:,}"
    return "스무" if n == 20 else tens[n // 10] + ones[n % 10]


def steps_ko(m):
    """“스무 걸음”, “서른여섯 걸음”, “250걸음”."""
    n = steps(m)
    return f"{count_ko(n)} 걸음" if 0 < n <= 99 else f"{n:,}걸음"


def more(extra):
    """얼마나 더 걷는가: “10m만 더 걸으면”. 100m 가 넘으면 ‘만’을 빼고, 거리가 같으면 그렇게 적는다."""
    return "같은 거리로" if extra < 1 else f"{extra:,}m{'만' if extra <= 100 else ''} 더 걸으면"


def verdict(route):
    """이 길의 한 줄: 얼마나 더 걸으면 무엇을 피할 수 있는가. 첫 화면의 큰 글자, 학원 페이지의 길 제목, 학교 목록의 한 줄이 모두 이것을 쓴다.
    돌려주는 것: kind(아래 다섯 가지) · head(큰 글자 두 줄) · gain(줄어드는 것 [{what, a, b}]) · cost(대신 늘어나는 것) · note(작은 글자 한 줄) · line(한 문장)
      detour   안전경로가 있고 무엇인가 줄어든다
      clean    안전경로가 없고, 최단경로에 위험 구간도 신호 없는 횡단보도도 없다
      cross    안전경로가 없고 위험 구간은 없지만 신호 없는 횡단보도를 건넌다
      stuck    안전경로가 없는데 위험 구간을 지난다(거리와 위험을 함께 따져도 이 길이 가장 낫다: pipeline/routes.py 의 tree(safe=True))
    """
    a = route["short"]; b = route.get("safe")
    if b:
        extra = max(0, b["len"] - a["len"])
        # 무엇이 줄어드는 길인지는 pipeline/routes.py 의 worth() 가 정한 것(route["gain"])을 따른다: 1 위험 구간 · 2 신호 없는 횡단보도 · 3 주의 구간.
        # 위험 구간이 1~2m 달라지는 것은 줄었다고도 늘었다고도 적지 않는다
        why = route.get("gain") or (1 if (a["l3"] - b["l3"] >= 10 or (a["l3"] > 0 and b["l3"] == 0)) and b["unsig"] <= a["unsig"] else 2 if b["unsig"] < a["unsig"] else 3)
        gain = []
        if why == 1:
            gain.append({"what": "위험 구간", "a": f'{a["l3"]}m', "b": f'{b["l3"]}m'})
        if why in (1, 2) and b["unsig"] < a["unsig"]:
            gain.append({"what": "신호 없는 횡단보도", "a": f'{a["unsig"]}번', "b": f'{b["unsig"]}번'})
        if not gain:
            gain.append({"what": "주의 구간", "a": f'{a["l2"]}m', "b": f'{b["l2"]}m'})
        # 왜 이 길인지가 먼저 읽히게: 조금 더 걷는 만큼과 그것으로 얻는 것
        lead = more(extra); zero = why == 1 and b["l3"] == 0
        head = [lead if extra >= 1 else "같은 거리인데", "위험 구간 0m" if zero else "더 안전합니다"]
        line = lead + " " + ", ".join(f'{g["what"]} {g["a"]} → {g["b"]}' for g in gain)
        # 위험 구간이 그대로 남는 길(2 · 3)은 그 사실을 작은 글자로 적는다
        left = f'위험 구간 {b["l3"]}m는 그대로 남습니다' if why != 1 and b["l3"] > 0 else ""
        # 물음에 답한 뒤의 안내판(app.js 7 의 reveal): rest 는 ‘2번 안전경로는 …’에, all 은 ‘맞습니다. 2번이 안전경로입니다’ 다음 줄에 이어진다
        if why == 1:
            rest = "모두 피합니다" if zero else f'{b["l3"]}m로 줄어듭니다'
            whole = f'사고 위험 구간 {a["l3"]}m를 모두 피합니다' if zero else f'사고 위험 구간이 {a["l3"]}m에서 {b["l3"]}m로 줄어듭니다'
        elif why == 2:
            rest = "한 번도 없습니다" if b["unsig"] == 0 else f'{b["unsig"]}번으로 줄어듭니다'
            whole = f'신호 없는 횡단보도가 {a["unsig"]}번에서 {b["unsig"]}번으로 줄어듭니다'
        else:
            rest = f'{b["l2"]}m로 줄어듭니다'; whole = f'주의 구간이 {a["l2"]}m에서 {b["l2"]}m로 줄어듭니다'
        return {"kind": "detour", "head": head, "lead": lead, "rest": rest, "all": whole, "gain": gain, "cost": [], "note": left, "line": line, "extra": extra, "why": why, "zero": zero}
    if a["l3"] == 0 and a["unsig"] == 0:
        return {"kind": "clean", "head": ["최단경로가", "곧 안전경로"], "gain": [], "cost": [],
                "note": "위험 구간 0m · 신호 없는 횡단보도 0번" + (f' · 횡단보도 {a["cross"]}번은 모두 신호가 있습니다' if a["cross"] else ""),
                "line": "최단경로가 곧 안전경로: 위험 구간 0m, 신호 없는 횡단보도 0번", "extra": 0}
    if a["l3"] == 0:
        return {"kind": "cross", "head": ["위험 구간이", "없습니다"], "gain": [], "cost": [],
                "note": f'신호 없는 횡단보도 {a["unsig"]}번은 다른 길로도 피할 수 없습니다. 멈춰서 살피는 연습을 해 두세요',
                "line": f'위험 구간은 없고 신호 없는 횡단보도 {a["unsig"]}번', "extra": 0}
    return {"kind": "stuck", "head": [f'위험 구간 {a["l3"]}m', "함께 걸어 주세요"], "gain": [], "cost": [],
            "note": "다른 길로 가도 줄지 않습니다" + (f' · 신호 없는 횡단보도 {a["unsig"]}번' if a["unsig"] else ""),
            "line": f'다른 길로도 피할 수 없는 위험 구간 {a["l3"]}m' + (f', 신호 없는 횡단보도 {a["unsig"]}번' if a["unsig"] else ""), "extra": 0}


def _metres(line, lat):
    kx = 111320.0 * math.cos(math.radians(lat)); ky = 110540.0
    cum = [0.0]
    for a, b in zip(line, line[1:]):
        cum.append(cum[-1] + math.hypot((b[0] - a[0]) * kx, (b[1] - a[1]) * ky))
    return cum


def _runs(line, cum):
    """[시작 m, 끝 m, 등급] 묶음. 구간의 등급은 양 끝 점 가운데 큰 쪽(site/sketch.py 의 _runs, app.js 6 의 build 와 같은 규칙)."""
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
    """붉은 구간마다 적을 길이(m, 정수). 그림의 선은 모퉁이를 줄여 실제 걷는 길보다 조금 짧아서, 선에서 잰 길이를 그대로 반올림하면
    그 길의 위험 구간 전체(total: pipeline/routes.py 가 걷는 길에서 잰 값)와 1~2m씩 어긋난다. 그래서 total 을 구간 길이에 비례해 나누고,
    반올림에서 남는 몫은 나머지가 큰 구간부터 1m씩 준다. 합은 언제나 total 이다 (그림의 글자, 그림을 옮긴 글, 로드뷰 목록이 같이 쓴다)."""
    s = sum(lengths)
    if not lengths or s <= 0 or total <= 0:
        return [int(round(x)) for x in lengths]
    raw = [x * total / s for x in lengths]
    out = [int(x) for x in raw]
    for i in sorted(range(len(raw)), key=lambda i: (out[i] - raw[i], i))[:total - sum(out)]:
        out[i] += 1
    return out


def shared(short, safe, cs):
    """두 길이 정문에서 함께 걷는 길이(m)와 학원 앞에서 다시 함께 걷는 길이(m)."""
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
    """길 하나: 정문에서 m 걸어간 자리의 화면 좌표.
    최단경로는 곧게 내려간다(y = 정문 + m × 축척). 안전경로는 함께 걷는 앞·뒤 구간에서는 최단경로와 같은 자리에 있고,
    그 사이는 갈림길과 만나는 곳의 높이에 맞춰 고르게 편다. 옆으로는 갈림길에서 TRANS m 에 걸쳐 나가고, 만나기 TRANS m 앞에서 들어온다."""
    def __init__(self, key, total, side, pre, suf, y0, s, ref):
        # ref: 최단경로의 길이(거리의 자). pre·suf: 정문과 학원 앞에서 함께 걷는 길이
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
        """(x, y, 그 자리에서 길이 기운 각)."""
        m = max(0.0, min(self.total, m))
        e = 0.5; a, b = max(0.0, m - e), min(self.total, m + e)
        return self.x(m), self.y(m), math.atan2(self.x(b) - self.x(a), self.y(b) - self.y(a))

    def bends(self, a, b):
        """a~b m 사이에서 길이 옆으로 움직이는 자리의 점(4m 마다). 곧은 자리는 점이 필요 없다."""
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

    def part(self, a, b, width, cls):
        """길의 a~b m 구간을 그 폭의 선으로."""
        a = max(0.0, a); b = min(self.total, b)
        if b <= a:
            return ""
        return f'<path class="{cls}" d="{self.d(a, b)}" stroke-width="{width:.0f}"/>'

    def samples(self):
        """화면을 내릴 때 아이를 세울 자리: [x, y, 정문에서 m]. 곧은 자리는 양 끝만 있으면 된다(app.js 가 사이를 잇는다)."""
        ms = [0.0] + self.bends(0.0, self.total) + [self.total]
        if self.side != CA:
            ms += [self.pre, self.total - self.suf]
        return [[round(self.x(m), 1), round(self.y(m), 1), round(m, 1)] for m in sorted(set(ms))]


def paint(place, route, school_url="", place_url="", ai=0, uid="rp"):
    """길 하나의 그림과 그 그림을 움직이는 데 쓰는 값.
    돌려주는 것: svg(문자열) · h(그림 높이) · meta(app.js 가 읽는 값: 길마다 아이 자리와 붉은 구간) · say(그림을 글로 옮긴 문장)
                · fork(갈림길까지 걷는 거리 m 또는 None) · room(갈림길 위쪽에 글을 적을 자리가 있는가)"""
    lat = place["lat"]
    a_line = route["shortLine"]; ca = _metres(a_line, lat); la = ca[-1] or 1.0
    has = "safeLine" in route
    pre = suf = 0.0
    if has:
        b_line = route["safeLine"]; cb = _metres(b_line, lat); lb = cb[-1] or 1.0
        pre, suf = shared(a_line, b_line, ca)
        apart = lb - pre - suf                              # 두 길이 서로 다른 구간의 길이
        if apart <= TRANS * 2:                              # 갈라졌다가 바로 만나는 길: 그릴 자리가 없으면 한 줄로
            has = False; pre = suf = 0.0
    s = max(1.1, min(2.0, 1000.0 / la)); s = min(4.0, max(s, 300.0 / la))     # 1m 를 몇 px 로: 길이 길면 줄이고, 아주 짧으면 늘린다
    y0 = TOP; y1 = TOP + la * s; h = y1 + FOOT
    A = _Lane("a", la, CA, 0, 0, y0, s, la)
    lanes = [("short", A, _runs(a_line, ca), route.get("shortX", []), 0.0, la)]
    if has:
        B = _Lane("b", lb, CB, pre, suf, y0, s, la)
        lanes.append(("safe", B, _runs(b_line, cb), route.get("safeX", []), pre, lb - suf))
    # 붉은 구간마다 적을 길이: 길 전체의 위험 구간(short.l3 · safe.l3)에 맞춰 나눈 값. {길: {구간이 시작하는 m: 적을 m}}
    fitted = {}
    for key, L, rr, xs, lo, hi in lanes:
        hr = [(a, b) for a, b, lv in rr if lv == 3 and b > a]
        fitted[key] = dict(zip((a for a, b in hr), fit([b - a for a, b in hr], route[key]["l3"])))
    body = []
    for key, L, rr, xs, lo, hi in reversed(lanes):         # 안전경로를 먼저 그리고 최단경로를 그 위에
        xs = [[x[0], max(min(x[1], CROSS_MAX), 12.0 / s), x[2]] for x in xs if lo - 1 <= x[0] <= hi + 1]      # 그리는 길이: 12px 이상, 30m 이하
        for at, ln, sig in xs:                              # 횡단보도가 지나는 찻길의 가장자리 선
            xa, ya, _ = L.at(at); xb, yb, _ = L.at(at + ln)
            body += [f'<path class="rp-kerb" d="M{xa - LANE / 2 - 16:.1f},{yy:.1f}h{LANE + 32:.0f}"/>' for yy in (ya, yb)]
        body.append(L.part(lo, hi, LANE, "rp-walk"))
        nth = 0
        for a, b, lv in rr:
            a, b = max(a, lo), min(b, hi)
            if b <= a:
                continue
            if lv == 3:
                # pathLength 1 · --i: 물음에 답하면 붉은 포장이 정문 쪽부터 차례로 깔린다(style.css 의 .told .rp-hot)
                body.append(L.part(a, b, LANE, "rp-hot").replace('<path ', f'<path pathLength="1" style="--i:{nth}" ', 1)); nth += 1
            elif lv == 2:
                edge = (lo + TRANS, hi - TRANS) if key == "safe" else (lo, hi)      # 휘는 자리에는 가장자리 선을 긋지 않는다
                ea, eb = max(a, edge[0]), min(b, edge[1])
                if eb - ea >= 3:
                    (xa, ya, _), (xb, yb, _) = L.at(ea), L.at(eb)
                    body += [f'<path class="rp-edge" d="M{xa + d:.1f},{ya:.1f}V{yb:.1f}"/>' for d in (-(LANE / 2 - 5.5), LANE / 2 - 5.5)]
        # 포장 줄눈: 같은 길을 폭 그대로 한 번 더 긋되 점선으로(1px 긋고 5m 만큼 비운다) → 길을 가로지르는 줄이 5m 마다 생긴다.
        # 최단경로에는 25m·100m 마다 조금 진한 줄을 더한다(왼쪽 눈금과 같은 자). 첫 줄이 정문 문턱에 걸리지 않게 한 칸 밀어 시작한다
        for cls, every, thick in (("", 5, 1), (" rp-j25", 25, 1), (" rp-j100", 100, 1.5)) if key == "short" else (("", 5, 1),):
            if hi - lo > every:
                body.append(f'<path class="rp-j{cls}" d="{L.d(lo, hi)}" stroke-width="{LANE:.0f}" stroke-dasharray="{thick:g} {every * s - thick:.2f}" stroke-dashoffset="{-(every * s - thick / 2):.2f}"/>')
        for at, ln, sig in xs:                              # 횡단보도: 보도가 끊기고 흰 줄
            body.append(L.part(at, at + ln, LANE + 2, "rp-cut"))
            xa, ya, _ = L.at(at); xb, yb, _ = L.at(at + ln)
            n = max(2, int((yb - ya) / 6.5)); gap = (yb - ya) / n
            body += [f'<rect class="rp-zebra" x="{xa - LANE / 2 + 5:.1f}" y="{ya + gap * i + gap * 0.24:.1f}" width="{LANE - 10:.0f}" height="{gap * 0.52:.1f}"/>' for i in range(n)]
            if sig:
                body.append(f'<g class="rp-lamp" transform="translate({xa + LANE / 2 + 6:.1f},{ya - 5:.1f})"><rect width="11" height="27"/><circle cx="5.5" cy="5.5" r="3" fill="#de2016"/><circle cx="5.5" cy="13.5" r="3" fill="#ffd400"/><circle cx="5.5" cy="21.5" r="3" fill="#2aa84a"/></g>')
            else:
                body.append(f'<use href="#{uid}-foot" x="{xa - 17:.1f}" y="{ya - 35:.1f}"/>')
    o = [f'<svg class="rp" id="{uid}" viewBox="0 0 {W:.0f} {h:.0f}" width="{W:.0f}" height="{h:.0f}" role="img" aria-labelledby="{uid}-d">', '<desc id="{uid}-d"></desc>',
         "<defs>" + FOOTPRINT.replace("UID", uid) + "</defs>"] + body
    k = 100                                                 # 눈금: 100m 마다, 걸음 수와 함께
    while k < la - 20:
        _, y, _ = A.at(k)
        o.append(f'<path class="rp-tick" d="M{GUT - 6:.0f},{y:.1f}h12"/><text class="rp-tm" x="{GUT - 10:.0f}" y="{y + 4:.1f}">{k}m</text><text class="rp-ts" x="{GUT - 10:.0f}" y="{y + 18:.1f}">{steps(k):,}걸음</text>')
        k += 100
    for key, L, rr, xs, lo, hi in lanes:                    # 붉은 구간의 길이를 그 위에 적는다: 횡단보도를 피해 가장 넓은 빈 자리에
        for a0, b0, lv in rr:
            a, b = max(a0, lo), min(b0, hi)
            if lv != 3 or b - a < 20:
                continue
            # 적을 길이: 갈림길에 걸려 일부만 이 길에 그려진 구간은 그려진 만큼만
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
            # 한 묶음(rp-zl): 아이가 그 글자 위에 서 있는 동안에는 흐리게 한다 (app.js 7 의 clear)
            o.append(f'<g class="rp-zl"><text class="rp-zn" x="{x:.1f}" y="{y + 1:.1f}">{metres}m</text><text class="rp-zt" x="{x:.1f}" y="{y + 17:.1f}">위험 구간</text></g>')
    o.append(f'<rect class="rp-mask" x="{CA - LANE / 2 - 20:.0f}" y="{y0 - 46:.0f}" width="{W - (CA - LANE / 2 - 20):.0f}" height="46"/>')      # 정문에서 바로 갈라지는 길이 정문 위로 삐져나오지 않게 덮는다
    # 정문: 문패와 문기둥. 학원: 건물과 간판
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
             + (f'<text class="rp-da" x="{gx + bw / 2:.0f}" y="{y1 + 83:.0f}">이번 주 AI {ai}곳이 추천했습니다</text>' if ai else "") + "</g>")
    o.append("</svg>")
    # 그림을 글로: 화면을 읽어 주는 기기와, 그림을 보지 않고 HTML 을 읽는 쪽이 같은 내용을 얻게
    m1 = route["short"]
    hot = [(round(a), fitted["short"][a]) for a, b, lv in lanes[0][2] if lv == 3 and b - a >= 1]
    say = f'{route["schoolName"]} 정문에서 {name}까지. 최단경로는 {m1["len"]}m입니다. '
    if hot:
        say += "정문에서 " + ", ".join(f"{a}m 지점부터 {n}m" for a, n in hot[:4]) + ("가" if len(hot) == 1 else " 구간이") + f' 사고 위험 상위 3% 구간이고(모두 {m1["l3"]}m), '
    else:
        say += "사고 위험 상위 3% 구간은 없고, "
    say += f'횡단보도를 {m1["cross"]}번 건넙니다' + (f'(신호 없는 곳 {m1["unsig"]}번). ' if m1["cross"] else ". ")
    if has:
        m2 = route["safe"]
        say += (f'안전경로는 정문에서 {round(pre)}m 지점에서 갈라져 {m2["len"]}m를 걷습니다({steps_ko(m2["len"] - m1["len"])} 더). '
                f'사고 위험 상위 3% 구간 {m2["l3"]}m, 횡단보도 {m2["cross"]}번' + (f'(신호 없는 곳 {m2["unsig"]}번)' if m2["cross"] else "") + "입니다.")
    svg = re.sub(r"(\d)\.0+(?=[^\d])|(\.\d*[1-9])0+(?=[^\d])", lambda m: m[1] or m[2], "".join(o))      # 좌표의 끝자리 0 을 뺀다(98.0 → 98)
    svg = svg.replace('<desc id="{uid}-d"></desc>', f'<desc id="{uid}-d">{say}</desc>')
    # app.js 7 이 읽는 값. 길마다: len(그림의 자, 선의 길이 m) · m(화면에 적는 걷는 거리 m: 모퉁이를 줄인 선보다 조금 길다) · l3(위험 구간 m)
    #   at(아이를 세울 자리 [x, y, 선에서의 m]) · hot(붉은 구간 [시작, 끝]) · x(신호 없는 횡단보도 [시작, 길이])
    def lane_meta(key, L, rr, xs, lo, hi, m):
        return {"len": round(L.total, 1), "m": m["len"], "l3": m["l3"], "at": L.samples(),
                "hot": [[round(a, 1), round(b, 1)] for a, b, lv in rr if lv == 3 and b - a >= 1],
                "x": [[at, round(min(ln, CROSS_MAX), 1)] for at, ln, sig in xs if not sig and lo - 1 <= at <= hi + 1]}
    meta = {"w": W, "h": round(h, 1), "y0": y0, "y1": round(y1, 1), "step": STEP_M, "short": lane_meta(*lanes[0][:4], 0.0, la, m1)}
    if has:
        meta["safe"] = lane_meta(*lanes[1][:4], 0.0, lb, route["safe"])      # 안전경로는 정문부터 학원까지 전부(함께 걷는 구간의 횡단보도와 붉은 구간도)
    # 갈림길 위 오른쪽의 빈 길바닥에 이 길의 한 줄(10m만 더 걸으면 …)을 적는다(room). 그 아래에 ‘집에서 먼저 걸어 보기’ 단추를 놓을 자리도 있으면 roomy. 문패가 넓으면 그 아래부터, 갈림길이 너무 가까우면 그림 위에 따로 적는다.
    # 한 갈래뿐인 길은 오른쪽이 끝까지 비어 있어 늘 그 자리에 적는다
    v = verdict(route)
    if v["kind"] == "detour" and not has:                   # 안전경로가 있지만 최단경로와 다른 구간이 짧아 한 길로 그린 경우
        v["note"] = (v["note"] + ". " if v["note"] else "") + f'두 길이 {round(apart)}m만 달라 그림에는 한 길로 그렸습니다(약도의 점선이 안전경로)'
    need = (108 if v["kind"] == "detour" else 86) + 26 * (len(v["gain"]) + len(v["cost"])) + (48 if v["note"] else 0)
    say_top = 4 if gx + gw <= CA + LANE / 2 + 16 else 48
    fork_y = y0 + pre * s if has else None
    def slim(v):                                             # HTML 에 넣는 값도 끝자리 0 을 빼고 붙여 적는다
        return [slim(x) for x in v] if isinstance(v, (list, tuple)) else {k: slim(x) for k, x in v.items()} if isinstance(v, dict) else int(v) if isinstance(v, float) and v == int(v) else v
    meta = slim(meta)
    rows = [{"name": "최단경로", **{k: m1[k] for k in ("len", "min", "l3", "l2", "cross", "unsig")}, "runs": len(hot)}]
    if "safe" in route:
        m2 = route["safe"]
        rows.append({"name": "안전경로", **{k: m2[k] for k in ("len", "min", "l3", "l2", "cross", "unsig")},
                     "steps": steps_ko(v["extra"]) if v["extra"] >= 1 else ""})
    return {"svg": svg, "h": round(h), "meta": meta, "say": say, "has": has, "fork": round(pre) if has else None,
            "forkY": round(y0 + (pre + TRANS + 16) * s) if has else None,          # 두 길의 이름표를 세울 높이
            "sayTop": say_top, "room": bool(not has or fork_y + 10 - say_top >= need), "roomy": bool(not has or fork_y + 10 - say_top >= need + 56), "scale": round(s, 2), "v": v, "rows": rows,
            "sayH": need}
