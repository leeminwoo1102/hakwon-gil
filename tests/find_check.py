#!/usr/bin/env python3
"""첫 화면 검색창 자동 점검: 만든 화면을 휴대폰 크기의 브라우저에서 열고, 사용자가 입력할 만한 글을 직접 넣어 확인합니다.
결과는 docs/find-report.md에 기록합니다.

  python tests/find_check.py --base /hakwon-gil        (site/render.py 다음에 실행. 배포 전에 GitHub Actions에서도 실행)

검색창 하나로 학교 이름, AI가 추천한 학원 이름, AI에게 한 질문, 지역과 과목 이름을 찾고, AI에게 받은 답변을 통째로 붙여넣을 수도 있습니다.
입력할 글은 그 주의 데이터(dist/data/schools.json, places.json)에서 고릅니다. 하나라도 어긋나면 종료 코드 1입니다.

  - 처음 화면               안내 문구가 보이고, 검색창을 누르기 전에는 학교와 학원 목록을 받지 않음
  - 학교 이름               추천 학원이 가장 많은 학교의 이름 앞부분을 넣으면 그 학교가 맨 위에 표시
  - 입력하는 중인 글자       학교 이름을 한 글자씩 입력하는 동안(“둔사”, “둔산ㅊ”, “둔산초등”) 결과가 사라지거나 ‘일치하는 학교가 없습니다’가 나오지 않음
  - 학원 이름               AI 2개 이상이 추천한 학원 이름을 넣으면 그 학원 페이지로 가는 링크 표시
  - 엔터와 화살표            결과가 하나면 엔터로 바로 이동(목록을 받기 전에 눌러도 됨). 여러 개면 첫 결과로 초점을 옮기고, 화살표로 결과 사이를 이동
  - 이름이 같은 여러 지점    여러 지역에 있는 이름을 넣으면 지역별로 한 줄씩 표시
  - AI 답변 붙여넣기         한 지역의 학원 3곳이 나온 답변을 넣으면 3곳을 모두 찾고, 이름이 같은 다른 지역 지점은 제외
  - 복사한 답변 붙여넣기     클립보드에 복사한 답변을 버튼 한 번으로 입력. 복사한 글이 없으면 안내
  - 위험 구간 순서로 정리    붙여넣은 답변의 학원을 고른 학교 정문에서 최단경로의 사고 위험 구간이 짧은 순서로 표시. 학교를 바꾸면 다시 정리. 경로를 받지 못하면 ‘다시 시도’
  - 학교와 과목             “○○초 미술학원”을 넣으면 그 학교 표시
  - 지역과 학교 이름         이름이 같은 학교가 여러 지역에 있을 때 “송도 해송초”처럼 지역을 함께 넣으면 그 지역의 학교가 맨 위
  - 지역과 학교 이름 일부    “일산 오마”처럼 이름의 일부만 넣어도 그 지역의 학교가 맨 위
  - AI에게 한 질문          GenRank.com이 AI에게 한 질문(“일산 미술학원 추천해 줘”)을 그대로 넣으면 그 질문 페이지가 맨 위에 표시
  - 지역과 과목 이름         “일산”은 지역 페이지, “태권도”는 과목 페이지
  - 없는 이름               빈 결과를 안내하고 목록을 비움
  - 추천 학원이 없는 학교    누르면 추천 학원이 있는 가까운 학교를 표시
  - 내 위치                 학교 정문 좌표를 주면 그 학교가 맨 위. 독도에서는 ‘5km 이내에 없음’과 지역 목록. 위치 권한이 없으면 안내
  - 목록을 받지 못하면       ‘다시 시도’ 버튼을 누르면 이어서 검색. 학원 목록만 받지 못해도 학교 검색은 가능
  - 이번 주에 없는 학원 주소  이번 주 답변에 없다는 안내와 그 지역의 이번 주 목록 표시
  - 이번 주에 없는 학교 주소  학교 이름과 이유, 추천 학원이 있는 가까운 학교 표시. 이번 주에 측정하지 않은 질문이면 질문 전체와 그 지역 표시
  - 다시 방문한 사용자       지난 측정 주에 저장한 학교에 새로 추천된 학원 수와 이름 표시. 그 학교 페이지가 이번 주에 없으면 이유와 가까운 학교 표시(끊어진 링크 없음)
  - 첫 화면의 학교 저장하기   누르고 다시 열면 그 학교와 이번 주 결과가 검색창보다 위에 나옴. 한 번 더 누르면 취소
  - 스크립트 오류 0건
브라우저가 없으면 건너뜁니다(종료 코드 0).
"""
import argparse, collections, datetime, json, math, os, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
from go_check import CHROME, flat as plain, serve      # noqa: E402  같은 방식으로 dist/를 제공

HITS = """() => [...document.querySelectorAll('#hits li a')].map(a => ({href: a.getAttribute('href'), text: a.innerText.replace(/\\s+/g, ' ')}))"""


def typing(name):
    """두벌식 자판으로 이름을 입력할 때 검색창에 차례로 나타나는 글(두 글자째부터): 둔산초 → 둔ㅅ, 둔사, 둔산, 둔산ㅊ, 둔산초"""
    cho, out, done = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ", [], ""
    for c in name:
        n = ord(c) - 0xAC00
        if not 0 <= n < 11172: done += c; out.append(done); continue
        lead, last = cho[n // 588], ord(done[-1]) - 0xAC00 if done else -1
        out.append(done[:-1] + chr(0xAC00 + last + " ㄱㄲ  ㄴ ㄷㄹ       ㅁㅂ ㅅㅆㅇㅈㅊㅋㅌㅍㅎ".index(lead)) if 0 <= last < 11172 and last % 28 == 0 and lead not in "ㄸㅃㅉ" else done + lead)      # 받침이 없는 글자 뒤의 자음은 먼저 받침으로 붙음: 오마 + ㅊ → 오맟
        out.append(done + chr(0xAC00 + n - n % 28)); done += c
        if n % 28: out.append(done)
    return [w for i, w in enumerate(out) if len(w) > 1 and w not in out[:i]]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--base", default="/hakwon-gil"); a = ap.parse_args()
    dist = ROOT / "dist"
    chrome = next((c for c in CHROME if c and os.path.exists(c)), None)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        chrome = None
    if not chrome or not (dist / "data/places.json").exists():
        print("find_check: 브라우저나 dist/data/places.json 이 없어 건너뜁니다"); return 0
    S = json.load(open(dist / "data/schools.json", encoding="utf-8"))["schools"]      # [id, 이름, 시군구, 위도, 경도, 학원 수]
    D = json.load(open(dist / "data/places.json", encoding="utf-8")); P = D["places"]  # [이름, slug, 지역, 과목, AI 수]
    flat = lambda s: re.sub(r"[\s·\-()（）\[\]'’‘“”\".,:*#]", "", s).lower()
    dist_m = lambda s, t: math.hypot((s[4] - t[4]) * 111320 * math.cos(math.radians(s[3])), (s[3] - t[3]) * 110540)

    # ---- 이번 주 데이터에서 입력할 글을 고름
    top = max(S, key=lambda s: s[5])                                                  # 학원이 가장 많은 학교
    stem = re.sub(r"초등학교$", "", top[1])
    names = collections.Counter(flat(p[0]) for p in P)
    solo = max((p for p in P if names[flat(p[0])] == 1 and 5 <= len(flat(p[0])) <= 12), key=lambda p: (p[4], -len(p[0])))
    chain_k, chain_n = max(((k, n) for k, n in names.items() if len(k) >= 4), key=lambda t: t[1])
    chain = [p for p in P if flat(p[0]) == chain_k]
    # 붙여넣을 글: 한 지역의 학원 3곳. 화면(app.js)이 글에서 찾을 수 있는 이름만 사용(지점명을 뺀 이름이 5자 이상, 과목 단어만으로 된 이름 제외, 서로 포함하지 않는 이름).
    # 다른 지역에도 같은 이름이 있는 학원을 하나 포함(있을 때): 지역으로 구분하는지 확인하기 위함.
    common = re.compile(r"^(미술|수학|영어|음악|피아노|태권도|어)?(학원|교습소|도장|체육관)?$")
    core = lambda n: flat(re.sub(r"\s+\S*(캠퍼스|브랜치|지점|분원|센터|점|관)$", "", re.sub(r"[（(].*$", "", n)))
    usable = lambda p: len(flat(p[0])) >= 5 and not common.match(core(p[0])) and "(" not in p[0] and "（" not in p[0]
    by_region = collections.defaultdict(list)
    for p in P:
        if usable(p):
            by_region[p[2]].append(p)

    def three(reg):
        out = []
        for p in sorted(by_region[reg], key=lambda p: (-(names[flat(p[0])] > 1), -p[4], p[0])):
            if not any(flat(p[0]) in flat(o[0]) or flat(o[0]) in flat(p[0]) for o in out):
                out.append(p)
            if len(out) == 3:
                break
        return out
    reg = max(by_region, key=lambda r: (len(three(r)) == 3, any(names[flat(p[0])] > 1 for p in three(r)), len(by_region[r])))
    picks = three(reg)
    word = reg.split()[-1]
    kind = picks[0][3].split("·")[0] if picks else "학원"
    answer = (f"{word}에서 초등학생이 다니기 좋은 {kind}을 찾으신다면 아래 세 곳을 권합니다.\n" + "\n".join(
        f"{i + 1}. **{p[0]}** - {note}" for i, (p, note) in enumerate(zip(picks, ("소규모 반으로 운영합니다.", "후기가 많은 곳입니다.", "상담은 전화로 예약하시면 됩니다.")))))
    elsewhere = [p for p in P if p[2] != reg and flat(p[0]) in {flat(x[0]) for x in picks}]
    with_data = [s for s in S if s[5]]
    empty = min((s for s in S if not s[5]), key=lambda s: min(dist_m(s, t) for t in with_data[::7]))      # 추천 학원이 없는 학교 중 추천 학원이 있는 학교가 가까운 곳

    base = serve(dist, a.base); rows = []; bad = 0

    def check(name, ok, got):
        nonlocal bad
        bad += 0 if ok else 1
        rows.append(f"| {name} | {'통과' if ok else '**실패**'} | {got} |")

    with sync_playwright() as pw:
        b = plain(pw.chromium.launch(executable_path=chrome, args=["--no-sandbox"]))
        errs = []; got = []
        ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, permissions=["geolocation", "clipboard-read", "clipboard-write"],
                            geolocation={"latitude": top[3], "longitude": top[4]})
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("request", lambda r: got.append(r.url) if "/data/" in r.url else None)
        pg.goto(f"{base}/", wait_until="load"); pg.wait_for_timeout(500)
        hint = pg.inner_text("#findState")
        check("처음 화면", "그대로 붙여넣어도" in hint and not got, f"‘{hint}’ · 누르기 전 목록 요청 {len(got)}건")

        def ask(text):
            pg.fill("#q", text); pg.wait_for_function("document.querySelector('#findState').innerText.indexOf('불러오는 중') < 0", timeout=15000); pg.wait_for_timeout(250)
            return pg.inner_text("#findState"), pg.evaluate(HITS)

        st, h = ask(stem[:max(2, len(stem) - 1)] if len(stem) > 3 else stem)
        check("학교 이름", bool(h) and h[0]["href"].endswith(f"/s/{top[0]}/") and f"{top[5]}곳" in h[0]["text"], f"‘{pg.input_value('#q')}’ → {h[0]['text'] if h else '없음'} · {st}")
        # 한 글자씩 입력: 두벌식 자판에서 지나가는 모양을 차례로 넣음
        seen = []
        for w in typing(stem + "초등학교"):
            pg.evaluate("w => { const q = document.querySelector('#q'); q.value = w; q.dispatchEvent(new Event('input', { bubbles: true })); }", w); pg.wait_for_timeout(200); seen.append((w, any(x["href"].endswith(f"/s/{top[0]}/") for x in pg.evaluate(HITS)), pg.inner_text("#findState")))
        lost = [w for w, _, t in seen if "없습니다" in t] + [seen[-1][0]] * (not seen[-1][1])
        check("입력하는 중인 글자", not lost, f"{' → '.join(w for w, _, _ in seen)}: " + ("입력하는 동안 결과가 사라지지 않음" if not lost else "결과가 없는 글자 " + ", ".join(lost)))
        st, h = ask(solo[0][: max(3, len(solo[0]) - 2)])
        hit = [x for x in h if "/e/" in x["href"] and solo[0] in x["text"]]
        check("학원 이름", bool(hit) and f"AI {solo[4]}개가 추천" in hit[0]["text"] and solo[2] in hit[0]["text"], f"‘{pg.input_value('#q')}’ → {hit[0]['text'] if hit else '없음'} · {st}")
        if hit:      # 결과를 누르면 학원 페이지로 이동
            pg.click(f"#hits a[href='{hit[0]['href']}']"); pg.wait_for_load_state("load")
            h1 = pg.inner_text("h1"); check("학원을 눌렀을 때", solo[0] in h1 and "/e/" in pg.url, f"{h1}")
            pg.goto(f"{base}/", wait_until="load")
        # 엔터: 결과가 하나면 그 학교로 이동(목록을 받기 전에 눌러도 됨). 여러 개면 첫 결과로 초점 이동 → 아래 화살표 → 엔터로 열기
        pg.goto(f"{base}/", wait_until="load"); pg.fill("#q", top[1]); pg.press("#q", "Enter"); pg.wait_for_timeout(2500); went = pg.url
        pg.goto(f"{base}/", wait_until="load"); st, h = ask("중앙초"); at = "[...document.querySelectorAll('#hits a')].indexOf(document.activeElement)"
        pg.press("#q", "Enter"); first = pg.evaluate(at); pg.keyboard.press("ArrowDown"); second = pg.evaluate(at); pg.keyboard.press("Enter"); pg.wait_for_timeout(1200)
        check("엔터와 화살표", went.endswith(f"/s/{top[0]}/") and len(h) > 2 and (first, second) == (0, 1) and pg.url.endswith(h[1]["href"]),
              f"‘{top[1]}’ 입력 후 엔터 → {'그 학교 페이지로 이동' if went.endswith(f'/s/{top[0]}/') else went} · ‘중앙초’({len(h)}줄) 엔터 → {first + 1}번째 결과, 아래 화살표 → {second + 1}번째 결과, 엔터 → {h[1]['text'] if len(h) > 1 else '없음'}")
        pg.goto(f"{base}/", wait_until="load")
        st, h = ask(chain[0][0])
        regs = {x["text"].split("학원 · ")[1].split(" · ")[0] for x in h if "/e/" in x["href"] and "학원 · " in x["text"]}
        check("이름이 같은 여러 지점", len(regs) >= min(chain_n, 2), f"‘{chain[0][0]}’ → {len([x for x in h if '/e/' in x['href']])}줄, 지역 {len(regs)}곳({', '.join(sorted(regs)[:4])}) · {st}")
        st, h = ask(answer)
        found = [p for p in picks if any(p[0] in x["text"] and p[2] in x["text"] for x in h)]
        leaked = [x["text"] for x in h if "/e/" in x["href"] and reg not in x["text"]]
        check("AI 답변 붙여넣기", "입력한 글에서" in st and len(found) == len(picks) >= 1 and not leaked,
              f"{len(answer)}자 분량의 답변({word}, {' · '.join(p[0] for p in picks)}) → {st} {len(picks)}곳 중 {len(found)}곳을 찾음 · 이름이 같은 다른 지역 {len(elsewhere)}곳은 걸러 냄(섞여 나온 줄 {len(leaked)}개)")
        # ‘복사한 AI 답변 붙여넣기’: 같은 답변을 클립보드에 넣고 버튼을 누름. 복사한 글이 없으면 안내 표시
        if pg.locator("#paste").count():
            pg.fill("#q", ""); pg.evaluate("t => navigator.clipboard.writeText(t)", answer); pg.click("#paste")
            pg.wait_for_function("document.querySelectorAll('#hits li').length > 0", timeout=15000); pg.wait_for_timeout(250)
            st, h = pg.inner_text("#findState"), pg.evaluate(HITS)
            found2 = [p for p in picks if any(p[0] in x["text"] and p[2] in x["text"] for x in h)]
            pg.evaluate("() => navigator.clipboard.writeText(' ')"); pg.click("#paste"); pg.wait_for_timeout(400); no_clip = pg.inner_text("#findState")
            check("‘복사한 AI 답변 붙여넣기’", "입력한 글에서" in st and len(found2) == len(picks) and "복사한 내용이 없습니다" in no_clip,
                  f"클립보드의 {len(answer)}자 분량의 답변 → {st} · 빈 클립보드 → {no_clip}")
        else:
            check("‘복사한 AI 답변 붙여넣기’", False, "버튼이 없음")
        # ‘예시 답변으로 체험하기’: 글을 입력하지 않고 한 번 눌러 답변에서 학원을 찾는 과정을 확인
        pg.fill("#q", ""); n_btn = pg.locator("#sample").count()
        if n_btn:
            sample = pg.get_attribute("#sample", "data-text"); pg.click("#sample")
            pg.wait_for_function("document.querySelectorAll('#hits li').length > 0", timeout=15000); pg.wait_for_timeout(250)
            st, h = pg.inner_text("#findState"), pg.evaluate(HITS)
            names = [x["text"].split(" 학원 ·")[0] for x in h if "/e/" in x["href"]]
            check("‘예시 답변으로 체험하기’", "입력한 글에서" in st and len(names) >= 2 and all(n in sample for n in names) and pg.input_value("#q") == sample,
                  f"누르면 검색창에 ‘{sample}’ 입력 → {st} ({' · '.join(names)})")
        else:
            check("‘예시 답변으로 체험하기’", False, "버튼이 없음")
        # 붙여넣은 답변의 학원을 아이 학교 기준으로 정리: 예시의 학교가 선택되어 있고, 위험 구간이 짧은 순서이며, 다른 학교를 누르면 그 학교에서 가는 경로로 바뀜
        if n_btn:
            ORD = """() => ({on: (document.querySelector('#order button.on') || {}).dataset ? document.querySelector('#order button.on').dataset.sid : '',
                             chips: [...document.querySelectorAll('#order button[data-sid]')].map(b => b.dataset.sid),
                             rows: [...document.querySelectorAll('#order ol.ord li:not(.off) a')].map(a => ({href: a.getAttribute('href'), text: a.innerText.replace(/\\s+/g, ' ')})),
                             off: document.querySelectorAll('#order ol.ord li.off').length, note: (document.querySelector('#order .src') || {}).innerText || ''})"""
            pg.wait_for_function("document.querySelectorAll('#order ol.ord li').length > 0", timeout=15000)
            o = pg.evaluate(ORD); want = pg.get_attribute("#sample", "data-school")
            l3 = [0 if "구간 없음" in r["text"] else int(re.search(r"사고 위험 구간 (\d+)m", r["text"]).group(1)) for r in o["rows"]]
            ok = o["on"] == want and len(o["rows"]) >= 1 and l3 == sorted(l3) and all(r["href"].endswith("#s-" + want) for r in o["rows"]) and "출처: GenRank.com" in o["note"] and "이 사이트에서 계산" in o["note"]
            first = f"{o['rows'][0]['text']}" if o["rows"] else "없음"
            other = next((c for c in o["chips"] if c != want), None); changed = ""
            if other:
                pg.click(f"#order button[data-sid='{other}']"); pg.wait_for_timeout(200); o2 = pg.evaluate(ORD)
                ok = ok and o2["on"] == other and all(r["href"].endswith("#s-" + other) for r in o2["rows"])
                changed = f" · 다른 학교를 누르면 그 학교 정문에서 {len(o2['rows'])}곳, 걸어갈 거리 밖 {o2['off']}곳"
            check("붙여넣은 답변을 위험 구간 순서로 정리", ok, f"학원 {len(o['rows'])}곳, 사고 위험 구간 {' → '.join(str(v) + 'm' for v in l3)} 순 · 첫 줄 ‘{first}’{changed}")
            # 경로 데이터를 받지 못하면 안내하고 다시 시도
            pg.route("**/data/p/*.json", lambda r: r.abort()); pg.fill("#q", ""); pg.click("#sample")
            pg.wait_for_selector("#order .state.err", timeout=15000); msg = pg.inner_text("#order .state.err")
            pg.unroute("**/data/p/*.json"); pg.click("#orderRetry"); pg.wait_for_function("document.querySelectorAll('#order ol.ord li').length > 0", timeout=15000)
            check("경로를 받지 못했을 때", "불러오지 못했습니다" in msg and "다시 시도" in msg, f"{msg} → 다시 시도하면 {len(pg.evaluate(ORD)['rows'])}곳이 줄 서서 나옴")
        st, h = ask(f"{stem}초 미술학원")
        check("학교와 과목", any(x["href"].endswith(f"/s/{top[0]}/") for x in h), f"‘{stem}초 미술학원’ → {' / '.join(x['text'] for x in h[:2]) if h else '없음'}")
        # ---- 지역과 학교 이름을 함께 입력. 이름만 넣으면 다른 지역의 학교가 먼저 나오는 경우를 골라 확인
        nick = lambda s: re.sub(r"초등학교$", "초", s[1].replace(" ", "")); alike = collections.defaultdict(list)
        for s in S:
            alike[nick(s)].append(s)
        inside = lambda s, g: any(s[2].startswith(c) for c in g[3])
        twins = [(g, s) for g in D["regions"] for v in alike.values() if len(v) > 1 and sum(inside(s, g) for s in v) == 1
                 for s in v if " " in g[1] and inside(s, g) and not s[5] and any(t[5] for t in v)]
        if twins:
            g, s = min(twins, key=lambda t: (len(t[0][1]), t[0][1], t[1][1])); st, h = ask(f"{g[1].split()[-1]} {nick(s)}"); st0, h0 = ask(nick(s))
            check("지역과 학교 이름", bool(h) and h[0]["text"].startswith(f"{s[1]} {s[2]}") and not h0[0]["text"].startswith(f"{s[1]} {s[2]}"),
                  f"‘{g[1].split()[-1]} {nick(s)}’ → {h[0]['text'] if h else '없음'} (이름만 넣으면 {h0[0]['text']} 먼저)")
        else:
            check("지역과 학교 이름", True, "이번 주에는 이름이 같은 학교 중 확인할 곳이 없음")
        two = [(g, s) for g in D["regions"] if " " in g[1] for s in with_data if inside(s, g) and len(nick(s)) == 3 and len(alike[nick(s)]) == 1 and g[1].split()[-1] not in s[1]]
        g, s = max(two, key=lambda t: (t[1][5], t[1][1])); st, h = ask(f"{g[1].split()[-1]} {nick(s)[:-1]}")
        check("지역과 학교 이름 일부", bool(h) and h[0]["href"].endswith(f"/s/{s[0]}/"), f"‘{g[1].split()[-1]} {nick(s)[:-1]}’ → {h[0]['text'] if h else '없음'} · {st}")
        # ---- AI에게 한 질문, 지역, 과목(GenRank.com이 실제로 측정한 질문에서 선택)
        qs = D["qs"]; q0 = max(qs, key=lambda q: q[2])                               # [slug, “지역 과목”, 위치가 확인된 학원 수, 지역 이름]
        st, h = ask(q0[1] + " 추천해 줘")
        check("AI에게 한 질문", bool(h) and h[0]["href"].endswith(f"/q/{q0[0]}/") and f"학원 {q0[2]}곳" in h[0]["text"], f"‘{q0[1]} 추천해 줘’ → {h[0]['text'] if h else '없음'} · {st}")
        g0 = max(D["regions"], key=lambda g: g[2]); gw = g0[1].split()[-1]
        st, h = ask(gw)
        check("지역 이름", any(x["href"].endswith(f"/r/{g0[0]}/") and "지역" in x["text"] for x in h[:2]), f"‘{gw}’ → {h[0]['text'] if h else '없음'} · {st}")
        l0 = D["leaves"][-1]; lw = re.sub(r"(학원|장)$", "", l0[1])
        st, h = ask(lw)
        check("과목 이름", bool(h) and h[0]["href"].endswith(f"/c/{l0[0]}/") and "과목" in h[0]["text"], f"‘{lw}’ → {h[0]['text'] if h else '없음'} · {st}")
        st, h = ask("없는학교이름")
        check("없는 이름", not h and "일치하는 초등학교나 학원이 없습니다" in st, st)
        st, h = ask("오늘 저녁 반찬은 무엇으로 할지 아직 정하지 못했습니다")
        check("이름이 없는 긴 글", not h and "찾지 못했습니다" in st, st)
        # ---- 추천 학원이 없는 학교
        st, h = ask(re.sub(r"초등학교$", "초", empty[1]))
        dead = pg.locator(f"#hits a[data-empty='{empty[0]}']"); listed = dead.count()
        if listed:
            dead.first.click(); pg.wait_for_timeout(300)
            st = pg.inner_text("#findState"); h = pg.evaluate(HITS)
        check("추천 학원이 없는 학교", listed == 1 and "추천 학원이 있는 가까운 학교" in st and h and all("/s/" in x["href"] for x in h),
              f"{empty[1]} → {st.split(': ', 1)[-1]} {h[0]['text'] if h else ''}")
        # ---- 내 위치
        pg.fill("#q", ""); pg.click("#near"); pg.wait_for_function("document.querySelectorAll('#hits li').length > 0", timeout=15000)
        st = pg.inner_text("#findState"); h = pg.evaluate(HITS)
        check("내 위치에서 가까운 학교", h[0]["href"].endswith(f"/s/{top[0]}/") and "이 기기에서만" in st, f"{top[1]} 정문 좌표 → 맨 위 {h[0]['text']} · {st}")
        ctx.set_geolocation({"latitude": 37.24, "longitude": 131.866}); pg.click("#near")
        pg.wait_for_function("document.querySelector('#findState').innerText.indexOf('5km') >= 0", timeout=15000)
        st = pg.inner_text("#findState"); link = pg.get_attribute("#findState a", "href") or ""
        check("내 위치: 가까운 학교가 없는 곳", "5km 이내에 AI 추천 학원이 있는 초등학교가 없습니다" in st and link.endswith("/r/") and not pg.evaluate(HITS), f"독도 좌표 → {st} (지역 목록 {link})")
        ctx.close()
        ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"{base}/", wait_until="load"); pg.click("#near")
        pg.wait_for_function("document.querySelector('#findState').innerText.indexOf('위치를 확인하지') >= 0", timeout=15000)
        check("내 위치: 권한 없음", True, pg.inner_text("#findState"))
        # ---- 목록을 받지 못한 경우
        pg.route("**/data/schools.json", lambda r: r.abort()); pg.fill("#q", stem)
        pg.wait_for_selector("#retry", timeout=20000); st = pg.inner_text("#findState")
        pg.unroute("**/data/schools.json"); pg.click("#retry"); pg.wait_for_function("document.querySelectorAll('#hits li').length > 0", timeout=15000)
        h = pg.evaluate(HITS)
        check("학교 목록을 받지 못했을 때", "불러오지 못했습니다" in st and any(x["href"].endswith(f"/s/{top[0]}/") for x in h), f"{st} → ‘다시 시도’를 누르면 {h[0]['text']}")
        ctx.close()
        ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.route("**/data/places.json", lambda r: r.abort()); pg.goto(f"{base}/", wait_until="load"); pg.fill("#q", stem)
        pg.wait_for_function("document.querySelectorAll('#hits li').length > 0", timeout=15000); h = pg.evaluate(HITS)
        check("학원 목록만 받지 못했을 때", any(x["href"].endswith(f"/s/{top[0]}/") for x in h), f"학교 찾기는 그대로: {h[0]['text']}")
        ctx.close()
        # ---- 없는 주소: 지난주에만 추천된 학원의 주소로 들어온 경우(GitHub Pages는 없는 주소에 404.html을 표시. 여기에서는 그 주소에서 404.html이 열린 것처럼 확인)
        rslug = sorted(x.name for x in (dist / "r").iterdir() if x.is_dir())[0]
        ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        ctx.add_init_script("if (location.pathname.endsWith('/404.html')) history.replaceState(null, '', location.pathname.replace('404.html', 'e/' + encodeURIComponent('지난주에만-있던-학원-%s') + '/'))" % rslug)
        pg.goto(f"{base}/404.html", wait_until="load"); pg.wait_for_timeout(400)
        why = pg.inner_text("#lost"); first = pg.locator("#lostAct a").first
        check("이번 주에 없는 학원 주소", "‘지난주에만 있던 학원’" in why and "이번 주" in why and (first.get_attribute("href") or "").endswith(f"/r/{rslug}/") and "추천 학원 보기" in first.inner_text(),
              f"/e/지난주에만-있던-학원-{rslug}/ → {why} [{first.inner_text()}]")
        ctx.close()
        # ---- 없는 주소: 지난주에는 페이지가 있던 학교(이번 주에는 걸어갈 수 있는 추천 학원이 없음)와 이번 주에 측정하지 않은 질문
        has = {s[0] for s in with_data}
        ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        ctx.add_init_script("if (location.pathname.endsWith('/404.html')) history.replaceState(null, '', location.pathname.replace('404.html', 's/%s/'))" % empty[0])
        pg.goto(f"{base}/404.html", wait_until="load")
        pg.wait_for_function("document.querySelector('#lost').innerText.indexOf('1.2km') >= 0 && document.querySelectorAll('#lostAct a').length > 2", timeout=15000)
        why = pg.inner_text("#lost"); links = pg.evaluate("() => [...document.querySelectorAll('#lostAct a')].map(a => [a.getAttribute('href'), a.innerText, a.classList.contains('pri')])")
        near = [l for l in links if re.search(r"/s/[^/]+/$", l[0])]
        check("이번 주에 없는 학교 주소", empty[1] in why and "이번 주" in why and near and links[0] == near[0] and links[0][2] and all(l[0].rstrip("/").split("/")[-1] in has for l in near),
              f"/s/{empty[0]}/ → {why} [{' / '.join(l[1] for l in near)}]")
        ctx.close()
        ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        ctx.add_init_script("if (location.pathname.endsWith('/404.html')) history.replaceState(null, '', location.pathname.replace('404.html', 'q/services-education-art--%s/'))" % rslug)
        pg.goto(f"{base}/404.html", wait_until="load"); pg.wait_for_timeout(400)
        why = pg.inner_text("#lost"); links = pg.evaluate("() => [...document.querySelectorAll('#lostAct a')].map(a => [a.getAttribute('href'), a.innerText])")
        check("이번 주에 없는 질문 주소", "이 질문을 측정하지 않았거나" in why and links[0][0].endswith("/q/") and links[1][0].endswith(f"/r/{rslug}/"), f"/q/services-education-art--{rslug}/ (없는 주소로 열어 봄) → {why} [{links[0][1]} / {links[1][1]}]")
        ctx.close()
        # ---- 다시 방문한 경우: 지난 측정 주에 학교를 저장한 사용자가 이번 주에 첫 화면을 열 때
        mine = json.load(open(dist / f"data/s/{top[0]}.json", encoding="utf-8"))["places"]       # [학원 번호, 이름, …]
        kept = [p[0] for p in mine[: len(mine) // 2]]; fresh = len(mine) - len(kept)
        saved = lambda sid, name, pids: "try { localStorage.setItem('hg.school', JSON.stringify(%s)) } catch (e) {}" % json.dumps({"id": sid, "name": name, "week": "2026-12-13", "pids": pids, "names": []}, ensure_ascii=False)
        ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        ctx.add_init_script(saved(top[0], top[1], kept))
        pg.goto(f"{base}/", wait_until="load"); pg.wait_for_function("document.querySelector('#svState') && document.querySelector('#svState').innerText.indexOf('비교하는 중') < 0", timeout=15000)
        st = pg.inner_text("#svState")
        check("저장한 학교에 새로 추천된 학원", f"저장한 뒤 새로 추천된 학원 {fresh}곳" in st and mine[len(kept)][1] in st, f"{top[1]}를 2026-12-13 주에 {len(kept)}곳으로 저장해 둔 사람 → {st}")
        ctx.close()
        ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        ctx.add_init_script(saved(empty[0], empty[1], ["a", "b", "c"]))
        pg.goto(f"{base}/", wait_until="load")
        pg.wait_for_function("document.querySelector('#svState') && document.querySelector('#svState').innerText.indexOf('걸어갈 수 있는') >= 0 && document.querySelectorAll('#saved .act a').length > 0", timeout=15000)
        st = pg.inner_text("#svState"); links = pg.evaluate("() => [...document.querySelectorAll('#saved a')].map(a => [a.getAttribute('href'), a.innerText])")
        hint = pg.inner_text("#findState")
        check("저장한 학교의 페이지가 이번 주에 없을 때", empty[1] in st and "3곳이 있었습니다" in st and links and all(re.search(r"/s/([^/]+)/$", l[0]) and re.search(r"/s/([^/]+)/$", l[0]).group(1) in has for l in links) and "그대로 붙여넣어도" in hint,
              f"{empty[1]}를 저장해 둔 사람 → {st} [{' / '.join(l[1] for l in links)}] · 죽은 링크 {sum(1 for l in links if empty[0] in l[0])}개")
        ctx.close()
        # ---- 첫 화면의 ‘학교 저장하기’: 저장하고 다시 열면 그 학교가 검색창보다 위에 나옴. 한 번 더 누르면 저장을 취소
        if (dist / "index.html").read_text(encoding="utf-8").count("data-keep="):
            c4 = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="ko-KR"); p4 = c4.new_page(); p4.on("pageerror", lambda e: errs.append(str(e)))
            p4.goto(f"{base}/", wait_until="load"); keep = p4.locator("[data-keep]"); sid = keep.get_attribute("data-keep"); fresh4 = p4.locator(".weekly h3").inner_text()
            keep.click(); p4.wait_for_function("document.querySelector('[data-keep]').textContent.includes('저장했습니다')", timeout=10000); p4.reload(wait_until="load")
            p4.wait_for_function("/곳입니다|없습니다/.test((document.querySelector('#svState') || {}).textContent || '')", timeout=10000)
            first4 = p4.inner_text("#saved"); above = p4.evaluate("document.querySelector('#saved').getBoundingClientRect().bottom <= document.querySelector('#q').getBoundingClientRect().top"); on = keep.get_attribute("aria-pressed")
            keep.click(); gone4 = p4.evaluate("localStorage.getItem('hg.school')") is None; c4.close(); name4 = next((s[1] for s in S if s[0] == sid), "")
            check("첫 화면에서 학교 저장", name4 and name4 in first4 and above and on == "true" and gone4, f"‘{fresh4}’ 아래의 ‘학교 저장하기’ → 다시 열면 검색창보다 위에 {first4.split(chr(10))[0]} · 한 번 더 누르면 저장 취소")
        # ---- 학교 페이지의 목록: 안내한 학원의 수가 보이는 수와 같은지. 성인 대상으로 보이는 학원을 제외했으면 그 수도 안내하고, 모두 성인 대상이면 처음부터 보여 줌
        kinds = {}
        for f in sorted((dist / "s").glob("*/index.html")):
            a = re.findall(r'data-adult="(\d)"', f.read_text(encoding="utf-8")); kinds.setdefault("없음" if "1" not in a else "모두" if "0" not in a else "일부", (f.parent.name, len(a), a.count("1")))
            if len(kinds) == 3: break
        c5 = b.new_context(viewport={"width": 390, "height": 844}); p5 = c5.new_page(); p5.on("pageerror", lambda e: errs.append(str(e))); told, ok5 = [], True
        look = "() => [document.querySelector('#count').innerText, [...document.querySelectorAll('#rows li')].filter(e => e.offsetParent).length]"
        for kind, (sid, n, adult) in kinds.items():
            p5.goto(f"{base}/s/{sid}/", wait_until="load"); st, seen = p5.evaluate(look); want = n - adult if kind == "일부" else n
            ok5 &= seen == want and f"학원 {want}곳이 있습니다" in st and ((f"{adult}곳은 제외했습니다" in st) if kind == "일부" else ("모두 성인 대상" in st) == (kind == "모두")); told.append(f"{seen}곳 표시 ‘{st}’")
            if kind != "없음":
                p5.click("#adult"); st2, seen2 = p5.evaluate(look); ok5 &= (seen2 == n and "제외" not in st2) if kind == "일부" else (seen2 == 0 and "해제하면 볼 수 있습니다" in st2)
        c5.close(); check("학교 페이지의 학원 목록", ok5, " · ".join(told))
        check("스크립트 오류", not errs, f"{len(errs)}건")
        b.close()

    out = ["# 첫 화면 검색창 자동 점검", "",
           f"{datetime.date.today()}에 `python tests/find_check.py`를 실행한 결과입니다. 만든 첫 화면(dist/index.html)을 Chrome 390×844에서 열고, 사용자가 입력할 만한 내용을 직접 넣어 확인했습니다. "
           "배포 전에 GitHub Actions에서도 실행하며, 하나라도 실패하면 배포하지 않습니다. "
           f"검색창 하나에 학교 이름({len(S):,}곳), 이번 주 AI가 추천한 학원 이름({len(P):,}곳), AI에게 한 질문({len(D['qs'])}개), 지역과 과목 이름을 입력하거나 AI에게 받은 답변을 통째로 붙여넣을 수 있습니다. 입력한 글은 그 주의 데이터에서 골랐습니다.", "",
           "| 확인한 항목 | 결과 | 화면에서 읽은 값 |", "|---|---|---|"] + rows
    (ROOT / "docs/find-report.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"find_check: {len(rows) - bad}/{len(rows)} 통과 → docs/find-report.md")
    for r in rows:
        if "**실패**" in r: print("  " + r)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
