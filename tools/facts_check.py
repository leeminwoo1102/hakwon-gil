#!/usr/bin/env python3
"""첫 화면과 README에 적은 ‘데이터에서 찾은 것’을 저장해 둔 자료에서 다시 계산해 견준다.

  python tools/facts_check.py            (work/*.json 을 읽는다. dist/index.html 이 있으면 첫 화면의 글도, README.md 가 같은 주면 README의 글도 견준다)
  python tools/facts_check.py --no-readme   (README는 견주지 않는다: 가짜 다음 주로 돌리는 예행연습 tools/rehearse_week.py 가 쓴다)

화면의 숫자는 pipeline/facts.py · said.py · history.py 가 만든 값(work/facts.json 등)에서 온다. 여기서는 그 값을 믿지 않고
한 단계 앞의 자료(길마다의 길이 work/routes.json, 질문마다 센 낱말 work/said.json, 주마다 남긴 수 work/history.json)에서
같은 숫자를 다른 코드로 다시 계산한다. 돌아가는 길을 권할지 정하는 규칙(pipeline/routes.py 의 worth)도 여기 따로 적어 다시 매긴다.
다시 계산한 값이 저장된 값, 첫 화면의 글, README의 글과 하나라도 다르면 종료 코드 1 (배포하지 않는다). 결과는 docs/facts-check.md.

README는 사람이 주마다 다시 만들어 올린다. 새 주를 막 읽은 날에는 README가 아직 지난 주 값이므로, README에 적힌 측정 주가
저장된 주와 다르면 README 칸은 견주지 않고 그렇게 적는다.
"""
import html, json, pathlib, re, statistics, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
J = lambda name: json.load(open(ROOT / "work" / name, encoding="utf-8"))
pct = lambda a, n: round(100.0 * a / n, 1) if n else None
num = lambda n: f"{n:,}"


def page_text(path):
    """첫 화면의 글(꾸밈과 그림을 뺀 본문)"""
    h = path.read_text(encoding="utf-8")
    b = h[h.find("<body"):]
    b = re.sub(r"<(script|style|svg|template|noscript)\b.*?</\1>", " ", b, flags=re.S)
    b = re.sub(r"</?(?:a|b|i|small|span|strong|code)\b[^>]*>", "", b)      # 글 안의 꾸밈은 붙여 읽는다: ‘<b>길</b>은’ → ‘길은’
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", b)))


def worth(a, b):
    """돌아가는 길을 권할 만한가(pipeline/routes.py 의 worth 를 여기서 따로 적은 것): 1 위험 상위 3% 구간이 10m 이상 줄거나 없어지고 신호 없는 횡단보도가 늘지 않는다"""
    d3, du, d2 = a["l3"] - b["l3"], a["unsig"] - b["unsig"], a["l2"] - b["l2"]
    if (d3 >= 10 or (a["l3"] > 0 and b["l3"] == 0)) and du >= 0: return 1
    if du >= 1 and d3 > -10: return 2
    if abs(d3) < 10 and du == 0 and d2 >= 30: return 3
    return 0


def trend_z(rows):
    """Cochran-Armitage 추세 검정의 z. rows = [(함께 부른 AI 수, 학원 수, 문 앞이 상위 3%인 학원 수)]"""
    N = sum(n for _, n, _ in rows); X = sum(x for _, _, x in rows); p = X / N
    t = sum(s * (x - n * p) for s, n, x in rows)
    v = p * (1 - p) * (sum(n * s * s for s, n, _ in rows) - sum(n * s for s, n, _ in rows) ** 2 / N)
    return round(t / v ** 0.5, 2)


def main():
    F, R, S, H = J("facts.json"), J("routes.json"), J("said.json"), J("history.json")
    week = F["week"]
    walks = [(p, r) for p in R["places"] for r in p["routes"]]
    rows, bad = [], 0
    dist = ROOT / "dist/index.html"
    page = page_text(dist) if dist.exists() else None
    rd = (ROOT / "README.md").read_text(encoding="utf-8")
    m = re.search(r"## 데이터에서 찾은 것 \((\d{4}-\d\d-\d\d) 주 측정\)(.*?)\n## ", rd, re.S)
    skip_readme = "--no-readme" in sys.argv
    readme = m.group(2) if m and m.group(1) == week and not skip_readme else None
    readme_week = m.group(1) if m else None

    def check(name, mine, stored, on_page=None, on_readme=None, how=""):
        """mine: 다시 계산한 값 · stored: 저장된 값 · on_page / on_readme: 그 값이 적힌 꼴(정규식). None 이면 거기에는 적지 않는 값"""
        nonlocal bad
        cells = []
        for text, pat in ((page, on_page), (readme, on_readme)):
            if pat is None: cells.append("적지 않음")
            elif text is None: cells.append("견주지 않음")
            else: cells.append("같음" if re.search(pat, text) else "**다름**")
        ok = mine == stored and "**다름**" not in cells
        bad += not ok
        rows.append((name, mine, stored, cells[0], cells[1], ok, how))

    # ── 1. AI 답에서 센 낱말: 질문마다 센 값(byQuestion)을 더한 것과 AI마다 센 값(byModel)을 더한 것
    #       (답 글을 세지 못한 주에는 화면도 이 발견을 그리지 않는다: site/render.py 의 SAID)
    if S.get("week") == week and S.get("answers"):
        kinds = ["answers", "car", "route", "walk", "safe", "spot", "tryit"]
        by_q = {k: sum(v[i] for v in S["byQuestion"].values()) for i, k in enumerate(kinds)}
        by_m = {k: sum(x[k] for x in S["byModel"]) for k in kinds}
        A = S["all"]
        check("AI 답 수", by_q["answers"], by_m["answers"], rf"답 {num(by_q['answers'])}편", rf"답 {num(by_q['answers'])}편", f"질문 {len(S['byQuestion'])}개마다 센 값의 합 = AI {len(S['byModel'])}곳마다 센 값의 합")
        check("건너는 곳(횡단보도·신호등·스쿨존 같은 낱말 여덟)을 말한 답", by_q["spot"], A["spot"], rf"건너는 곳이 {by_q['spot']}편", rf"말한 답은 {by_q['spot']}편", "질문마다 센 값의 합")
        check("학원 차(셔틀·차량)를 말한 답", by_q["car"], A["car"], rf"학원 차가 {by_q['car']}편", rf"{by_q['car']}편", "질문마다 센 값의 합")
        check("AI마다 센 값을 더해도 같다(차 · 동선 · 안전 · 건너는 곳)", [by_m[k] for k in ("car", "route", "safe", "spot")], [A[k] for k in ("car", "route", "safe", "spot")],
              rf"{A['car']} {A['route']} {A['safe']} {A['spot']}", None, f"AI {len(S['byModel'])}곳의 값의 합")

    # ── 2. 걷는 길: 길마다의 길이에서
    n = len(walks); hot = [(p, r) for p, r in walks if r["short"]["l3"] > 0]
    W = F["walks"]
    check("걷는 길", n, W["n"], rf"길 {num(n)}개", rf"{num(n)}개 중", "work/routes.json 의 길 수")
    check("위험 상위 3% 구간을 지나는 길", [len(hot), pct(len(hot), n)], [W["through3"], pct(W["through3"], W["n"])], rf"{num(len(hot))}개 .{{0,40}}{pct(len(hot), n)}%|{pct(len(hot), n)}%.{{0,80}}{num(len(hot))}개",
          rf"{num(len(hot))}개\({pct(len(hot), n)}%\)", "가장 짧은 길의 위험 구간이 0m보다 긴 길")
    km = round(sum(r["short"]["len"] for _, r in walks) / 1000, 1); hkm = round(sum(r["short"]["l3"] for _, r in walks) / 1000, 1)
    check("걷는 거리와 그 가운데 위험 구간(km)", [km, hkm, pct(hkm, km)], [W.get("km"), W.get("hotKm"), pct(W.get("hotKm", 0), W.get("km", 0))],
          rf"{num(round(km))}km 가운데 {num(round(hkm))}km\({pct(hkm, km)}%\)", rf"{num(round(km))}km 중 {num(round(hkm))}km", "가장 짧은 길의 길이와 위험 구간을 모두 더함")

    # ── 3. 돌아가는 길: 권할지 정하는 규칙을 여기서 다시 매긴다
    regain = [(p, r) for p, r in walks if "safe" in r and worth(r["short"], r["safe"]) == 1]
    stored_gain = [(p, r) for p, r in walks if r.get("gain") == 1]
    ext = lambda r: max(0, r["safe"]["len"] - r["short"]["len"])
    cut = lambda r: r["short"]["l3"] - r["safe"]["l3"]
    some = bool(regain)                               # 그런 길이 하나도 없는 주에는 화면도 이 발견을 그리지 않는다
    check("돌아가면 위험 구간이 줄어드는 길", [len(regain), pct(len(regain), len(hot))], [len(stored_gain), pct(W["cutHot"], W["through3"])],
          rf"{num(len(regain))}개\({pct(len(regain), len(hot))}%\)" if some else None, rf"\({num(len(regain))}개\)" if some else None, "규칙을 다시 매겨 센 수 = 저장된 표시(gain 1)의 수")
    med = [int(statistics.median(ext(r) for _, r in regain)), int(statistics.median(cut(r) for _, r in regain))] if regain else [0, 0]
    check("더 걷는 거리와 줄어드는 위험 구간의 중앙값(m)", med, [W["cutHotExtraMedian"], W["cutHotMedian"]], rf"더 걷는 길 {med[0]}m .{{0,40}}줄어드는 위험 구간 {med[1]}m" if some else None,
          rf"\({med[0]}m, 중앙값\) 돌아가면 위험 구간이 {med[1]}m 줄어든다" if some else None, "그 길들의 중앙값")
    zero = sum(1 for _, r in regain if r["safe"]["l3"] == 0); in10 = sum(1 for _, r in regain if ext(r) <= 10)
    check("위험 구간이 아예 없어지는 길 · 스무 걸음(10m) 이내로 돌아가는 길", [zero, in10], [W["cutHotZero"], W.get("cutHotIn10")],
          (rf"{num(zero)}개는 위험 구간이 아예 없어집니다." + (rf" {num(in10)}개는 더 걷는 거리가 스무 걸음\(10m\) 이내" if in10 else "")) if some else None, rf"{num(in10)}개는 스무 걸음 이내" if some and in10 else None, "그 길들 가운데")

    # ── 4. 가장 적게 돌아가는 길: 고르는 규칙의 앞 조건(사라지는 구간, 늘지 않는 것)에 맞는 길을 다시 세고, 고른 길이 그 가운데 있는지, 숫자가 맞는지
    C = F.get("case")
    if C:
        pool = [(p, r) for p, r in regain if not r.get("round") and r["short"]["l3"] >= 100 and r["safe"]["l3"] == 0
                and r["safe"]["l2"] <= r["short"]["l2"] and r["safe"]["unsig"] <= r["short"]["unsig"]]
        hit = next(((p, r) for p, r in pool if p["key"] == C["place"] and r["school"] == C["school"]), None)
        mine = [len(pool), ext(hit[1]), hit[1]["short"]["l3"], hit[1]["safe"]["l3"], len({m for v in hit[0]["venues"] for m in v["models"]})] if hit else [len(pool), None, None, None, None]
        closer = sum(1 for p, r in pool if ext(r) < C["extra"])      # 더 적게 돌아가는 길: 그림에 두 길과 한 줄을 함께 그릴 수 없어 고르지 않은 길
        name = hit[0]["venues"][0]["name"] if hit else ""
        check("가장 적게 돌아가는 길(조건에 맞는 길 수 · 더 걷는 m · 위험 구간 m → m · 부른 AI 수)", mine, [C["of"], C["extra"], C["l3"], 0, C["ais"]],
              rf"사라지는 길 {C['of']}개 가운데 가장 적게 돌아가는 길은 .{{0,60}}{re.escape(name)}.{{0,60}}위험 구간 {C['l3']}m가 0m", rf"위험 구간 {C['l3']}m가 0m.{{0,80}}{re.escape(name)}|{re.escape(name)}.{{0,80}}위험 구간 {C['l3']}m가 0m",
              f"{C['schoolName']} → {name}" + (f" · 더 적게 돌아가는 길 {closer}개는 그림에 두 길과 한 줄을 함께 그릴 자리가 없어 고르지 않음" if closer else ""))

    # ── 5. 학교로 묶어
    by_school = {}
    for _, r in walks: by_school.setdefault(r["school"], []).append(r)
    many = [v for v in by_school.values() if len(v) >= 3]
    all_hot = sum(1 for v in many if all(r["short"]["l3"] > 0 for r in v))
    SC = F.get("schools") or {}
    check("AI가 부른 학원 세 곳 이상이 걸어갈 거리에 있는 학교 · 어느 학원으로 가든 위험 구간을 지나는 학교", [len(by_school), len(many), all_hot, pct(all_hot, len(many))],
          [SC.get("n"), SC.get("n3"), SC.get("allHot3"), pct(SC.get("allHot3", 0), SC.get("n3", 0))], rf"초등학교 {num(len(many))}곳 가운데 {num(all_hot)}곳\({pct(all_hot, len(many))}%\)", None, "학교마다 길을 묶어 다시 셈")

    # ── 6. 함께 부른 AI 수와 문 앞: 학원마다의 문 앞 등급(door)과 부른 AI에서
    cnt = {}
    for p in R["places"]:
        k = min(len({m for v in p["venues"] for m in v["models"]}), 4)
        c = cnt.setdefault(k, [0, 0]); c[0] += 1; c[1] += p["door"] == 3
    shares = [pct(cnt[k][1], cnt[k][0]) for k in sorted(cnt)]
    z = trend_z([(k, cnt[k][0], cnt[k][1]) for k in sorted(cnt)])
    arrow = " → ".join(f"{k}곳{' 이상' if k == max(cnt) else ''} {s}%" for k, s in zip(sorted(cnt), shares))
    check("AI 몇 곳이 함께 불렀나 → 문 앞 75m에 위험 상위 3% 칸이 있는 학원(%) · 추세 z", [shares, z], [[c["share"] for c in F["byCount"]], F["countTrendZ"]],
          r".{0,30}".join(rf"{s}%" for s in shares) + (rf".{{0,400}}z = {z}" if abs(z) >= 2 else ""),      # 화면은 경향이 뚜렷한 주(|z| ≥ 2)에만 z 를 적는다
          re.escape(arrow) + rf".{{0,80}}z = {z}", "학원 " + num(sum(c[0] for c in cnt.values())) + "곳을 다시 나눠 셈")
    G = F["groups"]["all"]; base = sum(q["base"] for q in F["perQuestion"].values()); base3 = sum(q["baseTop3"] for q in F["perQuestion"].values())
    check("견줄 곳: 같은 지역·종목의 학원 전체(곳 · 문 앞 %)", [base, pct(base3, base)], [G["base"], pct(G["baseTop3"], G["base"])], rf"학원 전체 {num(base)}곳 {pct(base3, base)}%",
          rf"학원 전체 {num(base)}곳은 {pct(base3, base)}%", "질문 " + str(len(F["perQuestion"])) + "개마다의 값을 더함")

    # ── 7. 지난 주와: 주마다 남긴 수에서 (이름은 남기지 않으므로 수만 견준다)
    cur = next((x for x in H if x["week"] == week), None); V = cur.get("vsPrev") if cur else None
    if V and V["places"]["prev"]:
        P = V["places"]; kept = pct(P["kept"], P["prev"])
        per = sorted(pct(x["kept"], x["prev"]) for x in V["byModel"] if x["prev"])
        check("지난 주에 불린 학원 가운데 이번 주에도 불린 곳(곳 · % · 빠진 곳)", [P["prev"], P["kept"], kept, P["prev"] - P["kept"]], [P["prev"], P["kept"], kept, P["gone"]],
              rf"{num(P['prev'])}곳 가운데 이번 주에도 불린 곳은 {num(P['kept'])}곳\({kept}%\)", rf"{num(P['prev'])}곳 중 이번 주에도 불린 곳은 {num(P['kept'])}곳\({kept}%\)", f"{V['prevWeek']} 주와 {week} 주")
        check("AI마다 지난 주 이름을 다시 부른 비율(가장 낮은 곳 ~ 가장 높은 곳, %)", [per[0], per[-1]], [per[0], per[-1]], rf"{per[0]}%.{{0,300}}{per[-1]}%", rf"{per[0]}% ~ .{{0,20}}{per[-1]}%", "AI 6곳의 (다시 부른 이름 ÷ 지난 주 이름)")
        prev = next((x for x in H if x["week"] == V["prevWeek"]), None)
        if prev:
            check("지난 주의 같은 숫자(건너는 곳을 말한 답 · 추세 z)", [prev["said"]["spot"], prev["z"]], [prev["said"]["spot"], prev["z"]], None, rf"지난 주 {prev['said']['spot']}편", "work/history.json 의 지난 주 줄")

    show = lambda v: " · ".join(show(x) for x in v) if isinstance(v, list) else ("없음" if v is None else f"{v:,}" if isinstance(v, int) else str(v))
    out = [f"# 데이터에서 찾은 것을 다시 계산해 견준 표 ({week} 주 측정)", "",
           "`python tools/facts_check.py` 가 만든다. 첫 화면과 README에 적은 숫자를, 저장해 둔 자료(길마다의 길이 `work/routes.json`, 질문마다 센 낱말 `work/said.json`, 주마다 남긴 수 `work/history.json`)에서 다른 코드로 다시 계산해 견준다. 하나라도 다르면 배포하지 않는다.", "",
           "| 찾은 것 | 다시 계산한 값 | 저장된 값 | 첫 화면의 글 | README의 글 | 결과 | 어떻게 |", "|---|---|---|---|---|---|---|"]
    for name, mine, stored, c1, c2, ok, how in rows:
        out.append(f"| {name} | {show(mine)} | {show(stored)} | {c1} | {c2} | {'같음' if ok else '**다름**'} | {how} |")
    notes = []
    if page is None: notes.append("첫 화면(dist/index.html)을 아직 만들지 않아 화면의 글은 견주지 않았다.")
    if skip_readme: notes.append("README의 글은 견주지 않았다(--no-readme).")
    elif readme is None: notes.append(f"README에 적힌 측정 주({readme_week or '없음'})가 저장된 주({week})와 달라 README의 글은 견주지 않았다. README는 새 주의 값으로 다시 만들어 올린다.")
    out += ["", f"모두 {len(rows)}가지 · 다른 것 {bad}가지" + ("".join(" · " + s for s in notes))]
    (ROOT / "docs/facts-check.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    for name, mine, stored, c1, c2, ok, how in rows:
        print("  " if ok else "!!", name, "—", show(mine), "|", show(stored), "| 화면", c1, "| README", c2)
    print(f"facts_check: {len(rows)}가지 · 다른 것 {bad}가지" + ("".join(" · " + s for s in notes)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
