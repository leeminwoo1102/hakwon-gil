"""페이지마다 다른 제목(title) · 설명(meta description) · 공유 그림(og:image) 글귀.

render.py 가 페이지 한 장을 쓸 때마다 아래 함수 하나를 불러 (title, description, og_lines) 를 받는다.
- title, description → site/templates/base.html 의 <title>, <meta name="description">, og:title, og:description
- og_lines(세 줄)    → share_image.py 가 페이지마다 1200×630 PNG 한 장으로 그려 og:image 로 단다
글귀는 전부 그 페이지의 데이터(학원 이름, 학교 이름, 분, 위험 구간 길이, 곳 수)로 만들어서 쪽마다 서로 다르다.
render.py 끝에서 제목과 설명이 겹치는 페이지가 없는지 세어 site/pages-report.md 에 적는다.
"""
SITE_NAME = "학원 가는 길"
LEVEL = {3: "상위 3%", 2: "상위 7%", 1: "상위 20%", 0: "상위 20% 밖"}


def _t(s):
    return f"{s} | {SITE_NAME}"


def place(p, best):
    """/e/{학원}/ — 학원(브랜드) 한 곳. best = 가장 가까운 학교에서 오는 길(없으면 None)."""
    kind = "·".join(p["leaves"])
    where = f"{p['regionLabel']} {p['dong']}".strip()
    title = _t(f"{p['name']} 가는 길 - {where} {kind}")
    if best:
        s = best["short"]
        v = (best.get("road") or {}).get("v")      # 이 길의 한 줄(site/roadpaint.py 의 verdict): 몇 걸음 돌아가면 무엇이 얼마나 줄어드는가
        desc = (f"{p['name']}: 이번 주 AI {len(p['models'])}곳이 추천한 {where} {kind}. {best['schoolName']} 정문에서 {s['min']}분({s['len']}m), "
                f"사고 위험 상위 3% 구간 {s['l3']}m, 신호 없는 횡단보도 {s['unsig']}번." + (f" {v['line']}." if v and v["kind"] == "detour" else ""))
        # 공유 그림: 둘째 줄에 어느 학교에서 몇 분인지, 셋째 줄에 그 길의 한 줄(돌아가는 길이 있으면 가장 크게 줄어드는 것 하나만: 두 줄 안에 들어가게)
        line2 = f"{best['schoolName']} 정문에서 {s['min']}분 · {where} {kind}"
        if v and v["kind"] == "detour":
            g = v["gain"][0]; lead = f"{v['head'][0]} 돌아가면" if v["extra"] >= 1 else "같은 걸음 수로 길만 바꾸면"
            line3 = f"{lead} {g['what']} {g['a']} → {g['b']}"
        elif v:
            line3 = "돌아갈 필요 없는 길입니다" if v["kind"] == "clean" else v["line"]
        else:
            line3 = f"위험 상위 3% 구간 {s['l3']}m"
        return title, desc, [p["name"], line2, line3]
    else:
        desc = (f"{p['name']}: 이번 주 AI {len(p['models'])}곳이 추천한 {where} {kind}. 문 앞 75m는 사고 위험 {LEVEL[p['door']]}. "
                f"걸어갈 거리의 초등학교 정문은 찾지 못했습니다. ({p['addr']})")
        line3 = f"문 앞이 사고 위험 {LEVEL[p['door']]}입니다"
    return title, desc, [p["name"], f"{where} · {kind}", line3]


def cut_words(n, hot, cut):
    """위험 구간을 지나는 길(hot개) 가운데 돌아가면 그 구간이 줄어드는 길(cut개)을 한 문장으로. [굵은 글씨가 든 것, 글만 있는 것]"""
    if not hot:
        return "", ""
    if not cut:
        t = "돌아가서 그 구간을 줄일 길은 찾지 못했습니다."
    elif hot == 1:
        t = "돌아가면 그 구간이 줄어듭니다." if n == 1 else "그 길은 돌아가면 그 구간이 줄어듭니다."
    elif cut == hot:
        t = f"<b>{cut}곳 모두</b> 돌아가면 그 구간이 줄어듭니다."
    else:
        t = f"그 가운데 <b>{cut}곳</b>은 돌아가면 그 구간이 줄어듭니다."
    return t, t.replace("<b>", "").replace("</b>", "")


def school_words(n, hot, beyond, zone=300, cut=0):
    """학교 한 곳의 숫자를 문장으로. 0곳·전부·1곳뿐일 때 ‘1곳 중 0곳은’ 같은 말이 나오지 않게 여기서 한 번만 정한다.
    (학교 화면의 큰 숫자와 설명, 보내는 문장, 제목 아래 설명, 공유 그림이 모두 이 값을 쓴다)
    cut = 위험 구간을 지나는 길 가운데 돌아가면 그 구간이 줄어드는 길의 수(pipeline/routes.py 의 gain 1)."""
    w = {}
    w["cutLede"], w["cutSay"] = cut_words(n, hot, cut)
    if n == 1:                      # 걸어갈 학원이 한 곳뿐인 학교
        side = "밖" if beyond else "안"
        w["zoneNum"] = f"{zone}m {side}"
        w["zoneText"] = f"이 학원은 정문에서 직선 {zone}m {side}에 있습니다."
        w["zoneSay"] = f"AI 추천 학원 1곳이 정문 {zone}m {side}에 있습니다."
        w["zoneCard"] = "정문에서 걸어갈 수 있는\nAI 추천 학원 1곳"
        w["hotLede"] = "이 학원으로 가는 가장 짧은 길은 사고 위험 상위 3% 구간을 " + ("<b>지납니다</b>." if hot else "지나지 않습니다.")
        w["hotSay"] = "가는 길에 사고 위험 상위 3% 구간이 " + ("있습니다." if hot else "없습니다.")
        w["hotCard"] = "가는 길에\n위험 구간이 " + ("있습니다" if hot else "없습니다")
        return w
    if beyond in (0, n):
        side = "밖" if beyond else "안"
        w["zoneNum"] = f"{n}곳 모두"
        w["zoneText"] = f"정문에서 직선 {zone}m {side}에 있습니다."
        w["zoneSay"] = f"AI 추천 학원 {n}곳이 모두 정문 {zone}m {side}에 있습니다."
        w["zoneCard"] = f"정문에서 걸어갈 수 있는\nAI 추천 학원 {n}곳"
    else:
        w["zoneNum"] = f"{n}곳 중 {beyond}곳"
        w["zoneText"] = f"정문에서 직선 {zone}m 밖에 있는 학원."
        w["zoneSay"] = f"AI 추천 학원 {n}곳 중 {beyond}곳이 정문 {zone}m 밖에 있습니다."
        w["zoneCard"] = f"정문에서 걸어갈 수 있는\nAI 추천 학원 {n}곳"
    if hot == 0:
        w["hotLede"] = "가장 짧은 길이 사고 위험 상위 3% 구간을 지나는 곳은 없습니다."
        w["hotSay"] = "가는 길에 사고 위험 상위 3% 구간이 있는 곳은 없습니다."
        w["hotCard"] = "가는 길에 위험 구간이\n있는 곳은 없습니다"
    elif hot == n:
        w["hotLede"] = f"<b>{n}곳 모두</b> 가장 짧은 길이 사고 위험 상위 3% 구간을 지납니다."
        w["hotSay"] = f"{n}곳 모두 가는 길에 사고 위험 상위 3% 구간이 있습니다."
        w["hotCard"] = f"{n}곳 모두 가는 길에\n위험 구간이 있습니다"
    else:
        w["hotLede"] = f"이 가운데 <b>{hot}곳</b>은 가장 짧은 길이 사고 위험 상위 3% 구간을 지납니다."
        w["hotSay"] = f"{hot}곳은 가는 길에 사고 위험 상위 3% 구간이 있습니다."
        w["hotCard"] = f"{hot}곳은 가는 길에\n위험 구간이 있습니다"
    return w


def churn_words(n, new, steady):
    """학교 화면: 이 학교의 학원 가운데 4주 만에 처음 나온 곳과 같은 AI가 4주 내내 추천한 곳."""
    if n == 1:
        return "이 1곳은 " + ("최근 4주 만에 처음 나왔습니다." if new else "같은 AI가 4주 내내 추천했습니다." if steady
                           else "최근 4주 동안 나온 주도 있고 나오지 않은 주도 있습니다.")
    if not new and not steady:
        return f"이 {n}곳은 최근 4주 동안 나온 주도 있고 나오지 않은 주도 있습니다."
    a = f"{new}곳은 최근 4주 만에 처음 나왔고" if new else "최근 4주 만에 처음 나온 곳은 없고"
    b = f"{steady}곳은 같은 AI가 4주 내내 추천했습니다." if steady else "같은 AI가 4주 내내 추천한 곳은 없습니다."
    return f"이 {n}곳 중 {a}, {b}"


def school(name, where, n, hot, nearest, beyond, cut=0):
    """/s/{학교}/ — 학교 한 곳에서 걸어갈 수 있는 학원 목록."""
    w = school_words(n, hot, beyond, cut=cut)
    title = _t(f"{name}({where})에서 걸어가는 AI 추천 학원 {n}곳" if where else f"{name}에서 걸어가는 AI 추천 학원 {n}곳")      # 주소가 비어 있는 학교도 있다
    desc = (f"{where} {name} 정문에서 1.2km 안, 이번 주 AI가 추천한 {w['zoneSay'].replace('AI 추천 ', '')} "
            f"{w['hotSay']}{' ' + w['cutSay'] if w['cutSay'] else ''} 가장 가까운 곳은 {nearest}.").lstrip()
    return title, desc, [name, w["zoneCard"], w["hotCard"]]


def go():
    """/go/ — 길 하나를 실제로 걸을 때 쓰는 화면(걸으면서 알림)."""
    title = _t("같이 걷기 - 걸으면서 위험 구간 알림")
    desc = ("학교 정문에서 AI가 추천한 학원까지 걷는 동안, 사고 위험 상위 3% 구간 30m 앞과 들어설 때 진동과 소리, 말로 알립니다. "
            "위치는 기기 안에서만 쓰고, 걷지 않고 미리 볼 수도 있습니다.")
    return title, desc, ["같이 걷기", "걸으면서 위험 구간 알림 받기", "위험 구간 30m 앞에서 진동과 말로 알려 줍니다"]


def question(q, label, named, f):
    """/q/{질문}/ — AI에게 한 질문 하나."""
    title = _t(f"“{q['text']}” AI가 추천한 {q['leafKo']} {f['located']}곳의 가는 길" if f["located"] else f"“{q['text']}” AI가 추천한 {q['leafKo']} 이름 {named}개")
    desc = (f"{label} {q['leafKo']}: AI {q['answers']}곳의 답에 나온 이름 {named}개 중 위치를 찾은 {f['located']}곳. "
            f"문 앞 75m 안에 사고 위험 상위 3% 격자가 있는 곳은 {f['top3']}곳입니다.")
    if not f["located"]:
        return title, desc, [f"“{q['text']}”", f"AI가 추천한 {q['leafKo']} 이름 {named}개", ""]
    return title, desc, [f"“{q['text']}”", f"AI가 추천한 {q['leafKo']} 가운데 위치를 찾은 {f['located']}곳",
                         f"{f['top3']}곳은 문 앞이 사고 위험 상위 3%입니다" if f["top3"] else "문 앞이 사고 위험 상위 3%인 곳은 없습니다"]


def region(label, g, n_schools, top3, base_top3):
    """/r/{지역}/ — 측정 지역 하나."""
    title = _t(f"{label} AI 추천 학원 가는 길 - 초등학교 {n_schools}곳 기준")
    desc = (f"{label}에서 이번 주 AI가 추천한 학원 이름 {g.get('named', 0)}개 중 위치를 찾은 {g.get('located', 0)}곳의 문 앞 보행 위험과, "
            f"초등학교 {n_schools}곳 정문에서 걷는 길.")
    return title, desc, [label, f"초등학교 {n_schools}곳에서 AI가 추천한 학원 {g.get('located', 0)}곳까지 걷는 길", f"문 앞이 사고 위험 상위 3%인 곳 {top3}%, 전체 학원은 {base_top3}%"]


def category(lr):
    """/c/{종목}/ — 종목(카테고리) 하나."""
    title = _t(f"AI가 추천한 {lr['ko']} {lr['located']}곳의 문 앞 보행 위험")
    desc = (f"AI가 추천한 {lr['ko']} 중 위치를 찾은 {lr['located']}곳. 문 앞 75m 안에 사고 위험 상위 3% 격자가 있는 비율은 {lr['top3']}%, "
            f"같은 지역 전체 {lr['ko']} {lr['base']}곳은 {lr['baseTop3']}%입니다.")
    return title, desc, [lr["ko"], f"이번 주 AI가 추천한 {lr['located']}곳 가운데 문 앞이 사고 위험 상위 3%인 곳", f"{lr['top3']}%, 전체 {lr['ko']}은 {lr['baseTop3']}%" if lr["ko"].endswith("원") or lr["ko"].endswith("장") else f"{lr['top3']}%, 전체는 {lr['baseTop3']}%"]


def home(head, n_models, said=None):
    """첫 화면. said = AI 답 글에서 센 값(pipeline/said.py): 있으면 설명과 공유 그림의 셋째 줄에 쓴다."""
    title = f"{SITE_NAME} - AI가 추천한 학원까지, 아이가 몇 걸음 돌아가면 덜 위험한지"
    walks = f"길 {head['walks']:,}개 중 {head['through']}%가 사고 위험 상위 3% 구간을 지납니다"
    if said:
        n, spot = said["answers"], said["all"]["spot"]
        told = f"이번 주 AI 답 {n:,}편 가운데 횡단보도나 신호등을 말한 답은 " + ("한 편도 없습니다" if not spot else f"{spot}편입니다")
        desc = (f"아이 학교를 고르면 이번 주 AI {n_models}곳이 추천한 학원까지, 정문에서 걷는 길을 그림으로 보여 주고 몇 걸음 돌아가면 위험 구간이 얼마나 줄어드는지 알려 줍니다. "
                f"{told}. {walks}.")
        line3 = f"AI 답 {n:,}편에 ‘횡단보도’는 " + ("한 번도 없습니다" if not spot else f"{spot}편에만 나옵니다")
    else:
        desc = (f"아이 학교를 고르면 이번 주 AI {n_models}곳이 추천한 학원까지, 정문에서 걷는 길을 그림으로 보여 주고 몇 걸음 돌아가면 위험 구간이 얼마나 줄어드는지 알려 줍니다. {walks}.")
        line3 = walks.replace("사고 위험", "위험")
    return title, desc, [SITE_NAME, "AI가 추천한 학원까지, 아이가 몇 걸음 돌아가면 덜 위험한지 찾아 줍니다", line3]


def regions_index(n):
    return (_t("지역별 AI 추천 학원 가는 길"),
            f"측정 지역 {n}곳에서 AI가 추천한 학원의 문 앞 보행 위험을 같은 지역의 학원 전체와 나란히 보여 줍니다.",
            ["지역으로 찾기", f"이번 주 AI의 답이 있는 지역 {n}곳", "동네 초등학교에서 걸어갈 수 있는 AI 추천 학원"])


def questions_index(n, n_models):
    return (_t(f"AI에게 물은 학원 추천 질문 {n}개"),
            f"“○○ 학원 추천해 줘” 질문 {n}개마다 이번 주 AI {n_models}곳이 추천한 학원 수와, 그 답이 가는 길을 어떻게 말했는지(셔틀·차량, ‘동선’, 길의 안전)를 표 하나로 보여 줍니다.",
            ["AI에게 한 질문", f"학원 추천 질문 {n}개", "질문마다 AI가 추천한 학원과 가는 길"])


def categories_index():
    return (_t("종목별 AI 추천 학원 문 앞 보행 위험"),
            "영어·수학·미술·음악학원과 태권도장: AI가 추천한 곳과 같은 지역 전체 학원의 문 앞 보행 위험을 비교합니다.",
            ["종목으로 찾기", "영어 · 수학 · 미술 · 음악 · 태권도", "AI가 추천한 학원과 전체 학원의 문 앞 위험"])


def spots(st, top):
    """/spots/ — 전국에서 길이 가장 많이 겹치는 위험 칸."""
    t = top[0]
    return (_t(f"먼저 고칠 자리: AI 추천 학원 가는 길이 겹치는 위험 구간 {len(top)}곳"),
            f"학교 정문에서 AI가 추천한 학원까지 가는 길 {st['walks']:,}개가 위험 상위 3% 칸 가운데 어디에서 겹치는지 셌습니다. "
            f"가장 많이 겹치는 곳은 {t['where']}, 길 {t['walks']}개가 50m 한 칸을 지납니다.",
            ["먼저 고칠 자리", f"길 {st['walks']:,}개가 겹치는 위험 구간 {len(top)}곳", f"가장 많이 겹치는 곳: {t['where']} · 길 {t['walks']}개"])


def about():
    return (_t("계산 방법과 데이터 출처"),
            "GenRank.com API의 AI 답변, GROV 보행 위험 격자, OpenStreetMap 보행망, 공공 상가 정보로 학원 가는 길을 계산한 방법과 한계.",
            ["계산 방법과 데이터 출처", "AI의 답은 GenRank.com API, 길의 위험은 GROV 보행 위험 격자", "어떻게 계산했고 무엇을 알 수 없는지"])
