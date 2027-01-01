"""페이지마다 다른 제목(title), 설명(meta description), 공유 이미지(og:image) 문구를 만듭니다.

render.py가 페이지를 만들 때마다 아래 함수 하나를 호출해 (title, description, og_lines)를 받습니다.
- title, description → site/templates/base.html의 <title>, <meta name="description">, og:title, og:description
- og_lines(세 줄)    → share_image.py가 페이지마다 1200×630 PNG로 그려 og:image로 사용
문구는 모두 그 페이지의 데이터(학원 이름, 학교 이름, 걸리는 시간, 위험 구간 길이, 학원 수)로 만들기 때문에 페이지마다 다릅니다.
render.py가 마지막에 제목이나 설명이 겹치는 페이지가 없는지 확인해 site/pages-report.md에 기록합니다.
"""
import roadpaint

SITE_NAME = "학원 가는 길"
LEVEL = {3: "상위 3%", 2: "상위 7%", 1: "상위 20%", 0: "하위 80%"}


def _t(s):
    return f"{s} | {SITE_NAME}"


def place(p, best):
    """/e/{학원}/: 학원(브랜드) 한 곳. best = 가장 가까운 학교에서 가는 경로(없으면 None)."""
    kind = "·".join(p["leaves"])
    where = f"{p['regionLabel']} {p['dong']}".strip()
    title = _t(f"{p['name']} 가는 길 - {where} {kind}")
    if best:
        s = best["short"]
        v = (best.get("road") or {}).get("v")      # 결과 한 줄(site/roadpaint.py의 verdict): 얼마나 더 걸으면 위험 구간을 피할 수 있는지
        desc = (f"{p['name']}: 이번 주 AI {len(p['models'])}개가 추천한 {where} {kind}. {best['schoolName']} 정문에서 걸어서 {s['min']}분({s['len']:,}m). "
                f"최단경로의 사고 위험 구간은 {s['l3']}m, 신호등 없는 횡단보도는 {s['unsig']}곳입니다." + (f" 안전경로: {v['line']}." if v and v["kind"] == "detour" else ""))
        # 공유 이미지: 둘째 줄에 출발 학교와 걸리는 시간, 셋째 줄에 결과 한 줄(안전경로가 있으면 가장 크게 줄어드는 항목 하나만. 두 줄에 들어가도록)
        line2 = f"{best['schoolName']} 정문에서 {s['min']}분 · {where} {kind}"
        if v and v["kind"] == "detour":
            g = v["gain"][0]; line3 = f"{roadpaint.more(v['extra'])} {g['what']} {g['a']} → {g['b']}"
        elif v:
            line3 = "최단경로가 곧 안전경로입니다" if v["kind"] == "clean" else v["line"]
        else:
            line3 = f"사고 위험 구간 {s['l3']}m"
        return title, desc, [p["name"], line2, line3]
    else:
        desc = (f"{p['name']}: 이번 주 AI {len(p['models'])}개가 추천한 {where} {kind}. 학원 앞의 사고 위험은 {LEVEL[p['door']]}입니다. "
                f"걸어갈 수 있는 거리에서 초등학교를 찾지 못했습니다. ({p['addr']})")
        line3 = f"학원 앞 사고 위험 {LEVEL[p['door']]}"
    return title, desc, [p["name"], f"{where} · {kind}", line3]


def cut_words(n, hot, cut):
    """위험 구간을 지나는 경로(hot개) 중 안전경로로 가면 위험 구간이 줄어드는 경로(cut개)를 한 문장으로 만듭니다. [굵은 글씨가 있는 문장, 글만 있는 문장]"""
    if not hot:
        return "", ""
    if not cut:
        t = "다른 길로 가도 위험 구간을 피할 수 없으니, 처음 며칠은 함께 걸어 주세요."
    elif hot == 1:
        t = "안전경로로 가면 위험 구간이 줄어듭니다." if n == 1 else "이곳은 안전경로로 가면 위험 구간이 줄어듭니다."
    elif cut == hot:
        t = f"<b>{cut}곳 모두</b> 안전경로로 가면 위험 구간이 줄어듭니다."
    else:
        t = f"그중 <b>{cut}곳</b>은 안전경로로 가면 위험 구간이 줄어듭니다."
    return t, t.replace("<b>", "").replace("</b>", "")


def school_words(n, hot, beyond, zone=300, cut=0):
    """학교 한 곳의 숫자를 문장으로 만듭니다. 0곳, 전부, 1곳일 때도 자연스러운 문장이 되도록 여기에서 한 번만 정합니다.
    (학교 페이지의 큰 숫자와 설명, 공유 문장, 페이지 설명, 공유 이미지에서 함께 사용)
    cut = 위험 구간을 지나는 경로 중 안전경로로 가면 위험 구간이 줄어드는 경로 수(pipeline/routes.py의 gain 1)."""
    w = {}
    w["cutLede"], w["cutSay"] = cut_words(n, hot, cut)
    if n == 1:                      # 걸어갈 수 있는 학원이 한 곳뿐인 학교
        side = "밖" if beyond else "이내"
        w["zoneNum"] = f"{zone}m {side}"
        w["zoneText"] = f"이 학원은 정문에서 직선거리로 {zone}m {side}에 있습니다."
        w["zoneSay"] = f"AI 추천 학원 1곳이 정문에서 {zone}m {side}에 있습니다."
        w["zoneCard"] = "정문에서 걸어갈 수 있는\nAI 추천 학원 1곳"
        w["hotLede"] = "이 학원까지의 최단경로는 사고 위험 구간을 " + ("<b>지납니다</b>." if hot else "지나지 않습니다.")
        w["hotSay"] = "가는 길에 사고 위험 구간이 " + ("있습니다." if hot else "없습니다.")
        w["hotCard"] = "가는 길에\n위험 구간이 " + ("있습니다" if hot else "없습니다")
        return w
    if beyond in (0, n):
        side = "밖" if beyond else "이내"
        w["zoneNum"] = f"{n}곳 모두"
        w["zoneText"] = f"정문에서 직선거리로 {zone}m {side}에 있습니다."
        w["zoneSay"] = f"AI 추천 학원 {n}곳이 모두 정문에서 {zone}m {side}에 있습니다."
        w["zoneCard"] = f"정문에서 걸어갈 수 있는\nAI 추천 학원 {n}곳"
    else:
        w["zoneNum"] = f"{n}곳 중 {beyond}곳"
        w["zoneText"] = f"정문에서 직선거리로 {zone}m 밖에 있습니다."
        w["zoneSay"] = f"AI 추천 학원 {n}곳 중 {beyond}곳이 정문에서 {zone}m 밖에 있습니다."
        w["zoneCard"] = f"정문에서 걸어갈 수 있는\nAI 추천 학원 {n}곳"
    if hot == 0:
        w["hotLede"] = "최단경로가 사고 위험 구간을 지나는 학원은 없습니다."
        w["hotSay"] = "가는 길에 사고 위험 구간이 있는 학원은 없습니다."
        w["hotCard"] = "가는 길에 위험 구간이\n있는 학원은 없습니다"
    elif hot == n:
        w["hotLede"] = f"<b>{n}곳 모두</b> 최단경로가 사고 위험 구간을 지납니다."
        w["hotSay"] = f"{n}곳 모두 가는 길에 사고 위험 구간이 있습니다."
        w["hotCard"] = f"{n}곳 모두 가는 길에\n위험 구간이 있습니다"
    else:
        w["hotLede"] = f"이 중 <b>{hot}곳</b>은 최단경로가 사고 위험 구간을 지납니다."
        w["hotSay"] = f"{hot}곳은 가는 길에 사고 위험 구간이 있습니다."
        w["hotCard"] = f"{hot}곳은 가는 길에\n위험 구간이 있습니다"
    return w


def churn_words(n, new, steady):
    """학교 페이지: 이 학교의 학원 중 최근 4주에서 이번 주에 처음 추천된 곳과, 같은 AI가 4주 연속 추천한 곳."""
    if n == 1:
        return "이 학원은 " + ("최근 4주 중 이번 주에 처음 추천되었습니다." if new else "같은 AI가 4주 연속 추천했습니다." if steady
                           else "최근 4주 동안 추천된 주도 있고 추천되지 않은 주도 있습니다.")
    if not new and not steady:
        return f"이 {n}곳은 최근 4주 동안 추천된 주도 있고 추천되지 않은 주도 있습니다."
    a = f"{new}곳은 최근 4주 중 이번 주에 처음 추천되었고" if new else "이번 주에 처음 추천된 곳은 없고"
    b = f"{steady}곳은 같은 AI가 4주 연속 추천했습니다." if steady else "같은 AI가 4주 연속 추천한 곳은 없습니다."
    return f"이 {n}곳 중 {a}, {b}"


def school(name, where, n, hot, nearest, beyond, cut=0):
    """/s/{학교}/: 학교 한 곳에서 걸어갈 수 있는 학원 목록."""
    w = school_words(n, hot, beyond, cut=cut)
    title = _t(f"{name}({where})에서 걸어갈 수 있는 AI 추천 학원 {n}곳" if where else f"{name}에서 걸어갈 수 있는 AI 추천 학원 {n}곳")      # 주소가 비어 있는 학교도 있음
    desc = (f"{where} {name} 정문에서 걸어서 1.2km 이내, 이번 주 AI가 추천한 {w['zoneSay'].replace('AI 추천 ', '')} "
            f"{w['hotSay']}{' ' + w['cutSay'] if w['cutSay'] else ''} 가장 가까운 곳은 {nearest}.").lstrip()
    return title, desc, [name, w["zoneCard"], w["hotCard"]]


def eye():
    """/eye/: 아이 눈높이에서 본 횡단보도. ‘결과 공유하기’로 보낸 링크가 열리는 페이지. 공유 이미지는 화면을 촬영한 site/eye-share.png(tools/shots.py)."""
    return (_t("차가 보이면 누르세요: 어른은 7초 전, 1학년은 1.2초 전"),
            "주차된 차 뒤에서 차가 시속 30km로 달려옵니다. 차가 보이는 순간 화면을 눌러, 어른 눈높이와 우리 아이 눈높이에서 몇 초나 차이 나는지 확인해 보세요.",
            ["차가 보이면 누르세요", "어른 눈높이와 우리 아이 눈높이에서 한 번씩", "어른은 7초 전, 1학년은 1.2초 전"])


def go():
    """/go/: 실제로 걸을 때 사용하는 화면(걸으면서 알림 받기)."""
    title = _t("아이와 함께 걷기 - 걸으면서 위험 구간 알림 받기")
    desc = ("학교 정문에서 AI가 추천한 학원까지 아이와 함께 걷는 동안, 사고 위험 구간 30m 전과 구간에 들어설 때 진동과 음성으로 알려 줍니다. "
            "위치 정보는 기기에서만 사용하며, 걷지 않고 미리 볼 수도 있습니다.")
    return title, desc, ["아이와 함께 걷기", "걸으면서 위험 구간 알림 받기", "위험 구간 30m 전에 진동과 음성으로 알려 줍니다"]


def question(q, label, named, f):
    """/q/{질문}/: AI에게 한 질문 하나."""
    title = _t(f"“{q['text']}” AI가 추천한 {q['leafKo']} {f['located']}곳 가는 길" if f["located"] else f"“{q['text']}” AI가 추천한 {q['leafKo']} {named}곳")
    desc = (f"{label} {q['leafKo']}: AI {q['answers']}개가 추천한 이름 {named}개 중 위치가 확인된 학원은 {f['located']}곳입니다. "
            + (f"그중 {f['top3']}곳은 학원 앞 75m 이내에 사고 위험 상위 3% 지점이 있습니다." if f["top3"] else "학원 앞 75m 이내에 사고 위험 상위 3% 지점이 있는 곳은 없습니다."))
    if not f["located"]:
        return title, desc, [f"“{q['text']}”", f"AI가 추천한 {q['leafKo']} {named}곳", ""]
    return title, desc, [f"“{q['text']}”", f"AI가 추천한 {q['leafKo']} 중 위치가 확인된 {f['located']}곳",
                         f"{f['top3']}곳은 학원 앞이 사고 위험 상위 3%입니다" if f["top3"] else "학원 앞이 사고 위험 상위 3%인 곳은 없습니다"]


def region(label, g, n_schools, top3, base_top3):
    """/r/{지역}/: 측정 지역 하나."""
    title = _t(f"{label} AI 추천 학원, 초등학교 {n_schools}곳에서 가는 길")
    desc = (f"이번 주 AI가 {label}에서 추천한 학원 이름 {g.get('named', 0)}개 중 위치가 확인된 {g.get('located', 0)}곳의 학원 앞 위험도와, "
            f"초등학교 {n_schools}곳에서 걸어가는 길을 보여 줍니다.")
    return title, desc, [label, f"초등학교 {n_schools}곳에서 AI 추천 학원 {g.get('located', 0)}곳까지 가는 길", f"학원 앞이 사고 위험 상위 3%인 비율 {top3}%, 전체 학원은 {base_top3}%"]


def category(lr):
    """/c/{과목}/: 과목(카테고리) 하나."""
    title = _t(f"AI 추천 {lr['ko']} {lr['located']}곳의 보행 위험도")
    desc = (f"AI가 추천한 {lr['ko']} 중 위치가 확인된 {lr['located']}곳을 조사했습니다. 학원 앞 75m 이내에 사고 위험 상위 3% 지점이 있는 비율은 {lr['top3']}%이고, "
            f"같은 지역의 {lr['ko']} 전체 {lr['base']:,}곳은 {lr['baseTop3']}%입니다.")
    return title, desc, [lr["ko"], f"이번 주 AI 추천 {lr['located']}곳 중 학원 앞이 사고 위험 상위 3%인 비율", f"{lr['top3']}%, {lr['ko']} 전체는 {lr['baseTop3']}%"]


def home(head, n_models, said=None):
    """첫 화면. said = AI 답변에서 집계한 값(pipeline/said.py). 있으면 페이지 설명과 공유 이미지에 사용합니다."""
    title = f"{SITE_NAME} - AI가 추천한 학원까지 안전경로를 미리 걸어 보는 자녀 보행로 체험 시뮬레이션"
    walks = f"학원까지의 최단경로 {head['walks']:,}개 중 {head['through']}%가 사고 위험 구간을 지납니다"
    lead = ("AI가 추천한 학원까지 안전경로를 찾고, 실제 도로와 건물을 옮긴 3D 가상 공간에서 아이 눈높이로 미리 걸어 봅니다. "      # 첫 문장은 공유할 때의 설명으로도 사용(base.html)
            f"아이 학교를 검색하면 이번 주 AI 서비스 {n_models}개가 추천한 학원까지 최단경로와 안전경로를 비교해, 사고 위험 구간을 피해 걸어갈 수 있는 길을 찾아 드립니다.")
    if said:
        n, spot = said["answers"], said["all"]["spot"]
        told = f"이번 주 AI 답변 {n:,}건 중 횡단보도나 신호등을 언급한 답변은 " + ("한 건도 없습니다" if not spot else f"{spot}건뿐입니다")
        desc = f"{lead} {told}. {walks}."
        line3 = f"AI 답변 {n:,}건 중 횡단보도를 언급한 답변은 " + ("한 건도 없습니다" if not spot else f"{spot}건뿐입니다")
    else:
        desc = f"{lead} {walks}."
        line3 = walks
    return title, desc, [SITE_NAME, "데려다줄 수 없어도 안심하고 보낼 수 있는 길", line3]


def regions_index(n):
    return (_t("지역별 AI 추천 학원 가는 길"),
            f"측정 지역 {n}곳에서 AI가 추천한 학원의 학원 앞 위험도를 같은 지역의 전체 학원과 비교해 보여 줍니다.",
            ["지역으로 찾기", f"이번 주 AI 답변이 있는 지역 {n}곳", "동네 초등학교에서 걸어갈 수 있는 AI 추천 학원"])


def questions_index(n, n_models):
    return (_t(f"AI에게 한 학원 추천 질문 {n}개"),
            f"“○○ 학원 추천해 줘”라는 질문 {n}개에 이번 주 AI {n_models}개가 추천한 학원 수와, 답변에서 가는 길을 언급한 방식(셔틀·차량, ‘동선’, 길의 안전)을 표로 정리했습니다.",
            ["AI에게 한 질문", f"학원 추천 질문 {n}개", "질문마다 AI가 추천한 학원과 가는 길"])


def categories_index():
    return (_t("과목별 AI 추천 학원의 보행 위험도"),
            "영어·수학·미술·음악학원과 태권도장별로, AI가 추천한 학원과 같은 지역 전체 학원의 학원 앞 위험도를 비교합니다.",
            ["과목으로 찾기", "영어 · 수학 · 미술 · 음악 · 태권도", "AI 추천 학원과 전체 학원의 학원 앞 위험도 비교"])


def spots(st, top):
    """/spots/: 전국에서 경로가 가장 많이 겹치는 위험 지점."""
    t = top[0]
    return (_t(f"안전시설이 먼저 필요한 곳: AI 추천 학원 가는 길이 겹치는 위험 지점 {len(top)}곳"),
            f"학교 정문에서 AI 추천 학원까지의 경로 {st['walks']:,}개가 사고 위험 상위 3% 지점 중 어디에서 가장 많이 겹치는지 계산했습니다. "
            f"가장 많이 겹치는 곳은 {t['where']}이며, 경로 {t['walks']}개가 가로세로 50m 안에서 겹칩니다.",
            ["안전시설이 먼저 필요한 곳", f"경로 {st['walks']:,}개를 비교해 찾은 위험 지점 {len(top)}곳", f"가장 많이 겹치는 곳: {t['where']} · 경로 {t['walks']}개"])


def about():
    return (_t("계산 방법과 데이터 출처"),
            "GenRank.com API의 AI 답변, GROV 보행 위험 격자, OpenStreetMap 보행망, 공공 상가 정보로 학원 가는 길을 계산한 방법과 한계를 설명합니다.",
            ["계산 방법과 데이터 출처", "AI 답변은 GenRank.com API, 위험도는 GROV 보행 위험 격자", "어떻게 계산했고 어떤 한계가 있는지"])
