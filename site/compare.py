"""두 경로를 견주는 값과 구간 막대를 만듭니다. 첫 화면의 예시 경로, 학원 페이지, 학교 목록, 공유 이미지에서 함께 사용합니다.
  verdict(route)        결과 한 줄: “10m만 더 걸으면 위험 구간 103m → 0m”
  lanes(place, route)   최단경로와 안전경로의 구간 막대(HTML), 비교할 숫자, 시뮬레이션에서 쓰는 값(data-road)
막대의 길이는 걷는 거리입니다. 두 경로를 같은 축척으로 그려 얼마나 더 걷는지, 위험 구간이 어디에 얼마나 있는지 보여 줍니다."""
import math

STEP_M = 0.5        # 아이 한 걸음(m). 초등학교 저학년의 보폭을 어림한 값
DOOR_M = 5      # 위험 구간이 이 거리(m) 안에서 시작하면 ‘0m 지점부터’ 대신 ‘정문 앞부터’라고 적음
CROSS_MAX = 30.0    # 횡단보도 하나의 최대 길이(m). OpenStreetMap에는 긴 구간 전체가 횡단보도로 기록된 곳이 있어(전체의 5%가 60m 초과), 이런 곳은 시작 위치부터 30m까지만 사용. 횟수는 한 곳으로 계산
CROSS_MIN = 5.5     # 횡단보도 하나의 최소 길이(m)

# 지도와 공공데이터에 횡단보도나 신호등이 나와 있지 않은 큰길(pipeline/bigcross.py). 실제로는 있을 수 있으므로 ‘없다’가 아니라 ‘확인이 필요한 큰길’로 표시
BIG = "확인이 필요한 큰길"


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
      clean    안전경로가 없고, 최단경로에 위험 구간과 신호등 없는 횡단보도, 확인이 필요한 큰길(지도에 횡단보도나 신호등이 나와 있지 않은 곳)이 모두 없음
      cross    안전경로가 없고, 위험 구간은 없지만 신호등 없는 횡단보도나 확인이 필요한 큰길을 건넘
      stuck    안전경로가 없고, 위험 구간을 지남(거리와 위험을 함께 고려해도 최단경로가 가장 나음: pipeline/routes.py의 tree(safe=True))
    """
    a = route["short"]; b = route.get("safe")
    if b:
        extra = max(0, b["len"] - a["len"])
        # 줄어드는 항목은 pipeline/routes.py의 worth() 결과(route["gain"])를 따름: 1 위험 구간, 2 신호등 없는 횡단보도, 3 주의 구간, 4 확인이 필요한 큰길.
        # 위험 구간이 1~2m만 달라지면 줄었다고도 늘었다고도 표시하지 않음
        why = route["gain"]
        gain = []
        if why == 1:
            gain.append({"what": "위험 구간", "a": f'{a["l3"]}m', "b": f'{b["l3"]}m'})
        if why in (1, 2) and b["unsig"] < a["unsig"]:
            gain.append({"what": "신호등 없는 횡단보도", "a": f'{a["unsig"]}곳', "b": f'{b["unsig"]}곳'})
        if why == 4:
            gain.append({"what": BIG, "a": f'{a["big"]}곳', "b": f'{b["big"]}곳'})
        if not gain:
            gain.append({"what": "주의 구간", "a": f'{a["l2"]}m', "b": f'{b["l2"]}m'})
        # 더 걷는 거리와 그 효과가 먼저 읽히도록 배치
        lead = more(extra); zero = why == 1 and b["l3"] == 0
        head = [lead if extra >= 1 else "같은 거리인데", "위험 구간 0m" if zero else "더 안전합니다"]
        line = lead + " " + ", ".join(f'{g["what"]} {g["a"]} → {g["b"]}' for g in gain)
        # 위험 구간이 줄지 않는 경로(2, 3, 4)는 그 사실을 작은 글자로 표시
        left = f'위험 구간 {b["l3"]}m는 줄지 않습니다' if why != 1 and b["l3"] > 0 else ""
        # 길을 고른 뒤의 안내판(app.js 7의 reveal): rest는 ‘2번 안전경로는 …’, all은 ‘맞습니다. 2번이 안전경로입니다’ 다음에 이어짐
        if why == 1:
            rest = "위험 구간을 모두 피할 수 있습니다" if zero else f'위험 구간이 {b["l3"]}m로 줄어듭니다'
            whole = f'사고 위험 구간 {a["l3"]}m를 모두 피할 수 있습니다' if zero else f'사고 위험 구간이 {a["l3"]}m에서 {b["l3"]}m로 줄어듭니다'
        elif why == 2:
            rest = "신호등 없는 횡단보도를 건너지 않아도 됩니다" if b["unsig"] == 0 else f'신호등 없는 횡단보도가 {b["unsig"]}곳으로 줄어듭니다'
            whole = f'신호등 없는 횡단보도가 {a["unsig"]}곳에서 {b["unsig"]}곳으로 줄어듭니다'
        elif why == 4:
            rest = f"{BIG}을 건너지 않아도 됩니다" if b["big"] == 0 else f'{BIG}이 {b["big"]}곳으로 줄어듭니다'
            whole = f'{BIG}이 {a["big"]}곳에서 {b["big"]}곳으로 줄어듭니다'
        else:
            rest = f'주의 구간이 {b["l2"]}m로 줄어듭니다'; whole = f'주의 구간이 {a["l2"]}m에서 {b["l2"]}m로 줄어듭니다'
        return {"kind": "detour", "head": head, "lead": lead, "rest": rest, "all": whole, "gain": gain, "cost": [], "note": left, "line": line, "extra": extra, "why": why, "zero": zero}
    if a["l3"] == 0 and a["unsig"] == 0 and a["big"]:
        return {"kind": "cross", "head": ["위험 구간이", "없습니다"], "gain": [], "cost": [],
                "note": f'{BIG}을 {a["big"]}곳 건넙니다. 로드뷰에서 횡단보도와 신호등을 확인해 두세요',
                "line": f'위험 구간은 없지만 {BIG}을 {a["big"]}곳 건넙니다', "extra": 0}
    if a["l3"] == 0 and a["unsig"] == 0:
        return {"kind": "clean", "head": ["최단경로가 곧", "안전경로입니다"], "gain": [], "cost": [],
                "note": "위험 구간도, 신호등 없는 횡단보도도 없습니다" + (f'. 횡단보도 {a["cross"]}곳에는 모두 신호등이 있습니다' if a["cross"] else ""),
                "line": "최단경로에 위험 구간도, 신호등 없는 횡단보도도 없습니다", "extra": 0}
    if a["l3"] == 0:
        return {"kind": "cross", "head": ["위험 구간이", "없습니다"], "gain": [], "cost": [],
                "note": f'신호등 없는 횡단보도 {a["unsig"]}곳은 다른 길로 가도 피할 수 없습니다. 멈춰서 좌우를 살피는 연습을 해 두세요',
                "line": f'위험 구간은 없지만 신호등 없는 횡단보도 {a["unsig"]}곳을 건넙니다', "extra": 0}
    return {"kind": "stuck", "head": [f'위험 구간 {a["l3"]}m는', "함께 걸어 주세요"], "gain": [], "cost": [],
            "note": "다른 길로 가도 위험 구간이 줄지 않습니다" + (f' · 신호등 없는 횡단보도 {a["unsig"]}곳' if a["unsig"] else ""),
            "line": f'다른 길로 가도 피할 수 없는 위험 구간 {a["l3"]}m' + (f', 신호등 없는 횡단보도 {a["unsig"]}곳' if a["unsig"] else ""), "extra": 0}


def _metres(line, lat):
    kx = 111320.0 * math.cos(math.radians(lat)); ky = 110540.0
    cum = [0.0]
    for a, b in zip(line, line[1:]):
        cum.append(cum[-1] + math.hypot((b[0] - a[0]) * kx, (b[1] - a[1]) * ky))
    return cum


def _runs(line, cum):
    """[시작 m, 끝 m, 등급] 목록. 구간의 등급은 양 끝 점 중 높은 쪽입니다(app.js 6의 build와 같은 기준)."""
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


def _marks(route, key, total):
    """횡단보도와 큰길의 자리를 시뮬레이션에서 쓰는 모양으로 정리합니다: [정문에서의 거리, 길이, (큰길을 건너는 곳은 방향과 위치)]."""
    lit, plain = [], []
    for at, ln, sig, *way in route.get(key + "X", []):
        end = min(at + (ln if way else min(ln, CROSS_MAX)), total); at = max(0.0, at)
        (lit if sig else plain).append([round(at, 1), round(max(end - at, 0 if way else CROSS_MIN), 1), *way])
    return plain, lit


def _slim(v):
    """끝의 0을 없애 HTML에 짧게 넣습니다(9.0 → 9)."""
    return [_slim(x) for x in v] if isinstance(v, (list, tuple)) else {k: _slim(x) for k, x in v.items()} if isinstance(v, dict) else int(v) if isinstance(v, float) and v == int(v) else v


def _hot(a):
    """최단경로의 위험 구간을 정문에서부터 차례로 적은 문장"""
    if not a["parts"]:
        return "사고 위험 상위 3% 구간은 없습니다."
    at = ["정문 앞부터" if s < DOOR_M else f'{"" if i and a["parts"][0][0] >= DOOR_M else "정문에서 "}{s}m 지점부터' for i, (s, _) in enumerate(a["parts"][:4])]
    return ", ".join(f"{w} {n}m" for w, (_, n) in zip(at, a["parts"])) + " 구간이 사고 위험 상위 3%입니다" + (f'(모두 {a["l3"]}m).' if len(a["parts"]) > 1 else ".")


def _cross(a):
    """최단경로에서 건너는 횡단보도의 수와 신호등을 적은 문장"""
    n, dark = a["cross"], a["unsig"]
    if not n:
        return "횡단보도는 없습니다."
    return f'횡단보도 {n}곳{"에는" if n == 1 else "에는 모두"} 신호등이 있습니다.' if not dark else f"신호등 없는 횡단보도를 {n}곳 건넙니다." if dark == n else f"횡단보도 {n}곳 중 {dark}곳에는 신호등이 없습니다."


def lanes(place, route):
    """경로 하나(학교 정문 → 학원)를 견주는 데 필요한 값.
    돌려주는 값: v(결과 한 줄), rows(비교할 숫자와 막대), meta(app.js에서 사용하는 값: 위험 구간, 횡단보도의 자리), say(막대를 설명하는 문장), has(안전경로가 따로 있는지)"""
    lat, meta, rows = place["lat"], {"step": STEP_M}, []
    keys = [("short", "최단경로")] + ([("safe", "안전경로")] if "safeLine" in route else [])
    lines = {k: route[k + "Line"] for k, _ in keys}; cums = {k: _metres(v, lat) for k, v in lines.items()}; longest = max(route[k]["len"] for k, _ in keys) or 1
    for key, name in keys:
        cum, m = cums[key], route[key]; total = cum[-1] or 1.0; runs = _runs(lines[key], cum); plain, lit = _marks(route, key, total)
        hot = [(a, b) for a, b, lv in runs if lv == 3 and b - a >= 1]; wide = route.get(key + "B") or []
        meta[key] = {"len": round(total, 1), "m": m["len"], "l3": m["l3"], "hot": [[round(a, 1), round(b, 1)] for a, b in hot], "x": plain,
                     **({"s": lit} if lit else {}), **({"b": wide} if wide else {}), **({"e": route[key + "E"]} if route.get(key + "E") else {}), **({"u": route[key + "U"]} if route.get(key + "U") else {})}
        at = lambda x: f"{100 * min(1.0, max(0.0, (x[0] + x[1] / 2) / total)):.1f}%"
        seg = "".join(f'<i{f" class=l{lv}" if lv > 1 else ""} style="flex-grow:{max(1, round(b - a))}"></i>' for a, b, lv in runs)
        seg += "".join(f'<u style="left:{at(x)}"></u>' for x in plain) + "".join(f'<u class="g" style="left:{at(x)}"></u>' for x in lit) + "".join(f'<u class="b" style="left:{at(x)}"></u>' for x in wide)
        rows.append({"key": key, "name": name, **{k: m[k] for k in ("len", "min", "l3", "l2", "cross", "unsig", "big")}, "runs": len(hot),
                     "parts": list(zip((round(a) for a, _ in hot), fit([b - a for a, b in hot], m["l3"]))), "w": round(100 * m["len"] / longest, 1), "bar": seg})
    v = verdict(route); a = rows[0]; b = rows[1] if len(rows) > 1 else None
    say = f'{route.get("schoolName", "학교")} 정문에서 {place["name"]}까지 최단경로는 {a["len"]:,}m입니다. '
    say += _hot(a) + " " + _cross(a)
    if b:
        far = b["len"] - a["len"]; none = [w for w, k in (("사고 위험 구간", "l3"), ("신호등 없는 횡단보도", "unsig")) if b[k] == 0]
        say += f' 안전경로는 {b["len"]:,}m로 {f"{far}m 더 걷고" if far >= 1 else "거리가 같고"}, '
        say += ("사고 위험 구간과 신호등 없는 횡단보도가 없습니다." if len(none) == 2 else f'사고 위험 구간은 없고 신호등 없는 횡단보도는 {b["unsig"]}곳입니다.' if b["l3"] == 0 else
                f'사고 위험 구간은 {b["l3"]}m' + ("이고 신호등 없는 횡단보도는 없습니다." if none else f', 신호등 없는 횡단보도는 {b["unsig"]}곳입니다.'))
    if a["big"] or (b and b["big"]):
        say += f' {BIG}은 최단경로에 {a["big"]}곳' + (f', 안전경로에 {b["big"]}곳' if b else "") + " 있습니다."
    return {"v": v, "rows": rows, "meta": _slim(meta), "say": say, "has": b is not None}
