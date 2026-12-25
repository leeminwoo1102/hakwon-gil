#!/usr/bin/env python3
"""같이 걷기(/go/)와 첫 화면의 ‘미리 걸어 보기’ 자동 점검 — 만든 화면을 휴대폰 크기 브라우저에 띄우고, 가짜 위치를 길 위에 놓아 가며 알림이 바뀌는지 본다.
결과는 docs/go-report.md 에 적는다.

  python tests/go_check.py --base /hakwon-gil          (site/render.py 다음에. 배포 전에 GitHub Actions 에서도 돈다)

보는 것 (하나라도 어기면 종료 코드 1)
  - 길을 불러와 띠를 그린다                  제목에 학교와 학원 이름, 띠의 전체 길이 = data/p/{학원}.json 의 값
  - 정문에 서면                              ‘다음 위험 구간까지 …m’ (또는 30m 앞 알림)
  - 위험 상위 3% 구간 30m 앞에 서면           노란 판 ‘…m 앞부터 위험 상위 3% 구간’
  - 그 구간 안에 서면                        빨간 판 ‘지금 사고 위험 상위 3% 구간’, 띠 위의 내 자리가 그 구간 안
  - 길에서 80m 벗어나면                      ‘길에서 …m 벗어났습니다’
  - 길에서 3km 떨어져 있으면                 ‘지금은 이 길 근처가 아닙니다’ 와 미리 보기 안내
  - 위치 오차가 80m 이면                     ‘위치가 정확하지 않습니다’
  - 위치 권한이 없으면                       ‘위치 권한이 꺼져 있습니다’ 와 미리 보기 안내
  - 말로 알림                                시작할 때, 30m 앞, 구간에 들어설 때, 도착할 때 읽는 문장(브라우저의 말하기 기능을 가로채 받아 적는다). 끄면 말하지 않는다
  - 걷지 않고 미리 보기                      끝까지 가서 ‘도착했습니다’, 도중에 빨간 판이 위험 구간 수만큼 켜진다
  - 끝까지 걸으면                            그 길의 ‘아이와 같이 걸어 봤다’에 표시되고(학원 화면의 체크), 걷던 길을 기기에 기억한다
  - 다시 온 사람의 첫 화면                    저장한 학교의 이번 주 변화와 걷던 길(‘다시 걷기’)이 학교 찾기보다 위에 나온다
  - 이번 주 자료에서 빠진 학원                걷기 시작할 때 그 길을 기기에 기억한다 → 그 학원이 AI 답에서 빠져 자료가 없어도 기억해 둔 길로 안내한다
  - 첫 화면의 ‘이 길 미리 걸어 보기’           누르기 전에는 길 자료를 받지 않고 미리 그린 띠만 보인다 → 누르면 그 자리에서 끝까지 따라가며 같은 알림과 말이 나온다
  - 휴대폰 화면                              390px·360px 에서 가로 넘침 없음, 누르는 것 44px 이상
  - 스크립트 오류 0건                         같이 걷기 화면과, 같은 app.js 를 쓰는 첫 화면·계산 방법·학교·학원 화면에서
브라우저가 없으면 건너뛴다(종료 코드 0).
"""
import argparse, datetime, functools, http.server, json, math, os, pathlib, re, sys, tempfile, threading, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHROME = [os.environ.get("CHROME", ""), "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"]

BOARD = """() => ({kind: document.getElementById('goBoard').className.replace('board ', ''), now: document.getElementById('goNow').innerText,
  sub: document.getElementById('goSub').innerText, state: document.getElementById('goState').innerText,
  me: parseFloat((document.querySelector('#goRoad .me') || {style: {left: '-1'}}).style.left)})"""
SPEECH = """window.__said = []; window.SpeechSynthesisUtterance = function (t) { this.text = t; };
  Object.defineProperty(window, 'speechSynthesis', { value: { speak: u => window.__said.push(u.text), cancel() {} }, configurable: true });"""   # 읽는 문장을 받아 적는다
PHONE = """() => { const taps = [...document.querySelectorAll('main button, main a.btn')].filter(e => e.offsetParent).map(e => Math.round(e.getBoundingClientRect().height));
  return {over: document.documentElement.scrollWidth - window.innerWidth, minTap: Math.min(...taps), n: taps.length}; }"""


def serve(dist, base):
    top = pathlib.Path(tempfile.mkdtemp())
    os.symlink(dist, top / base.strip("/"))
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(top)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}{base}"


def walk(dist, pid, sid):
    """화면과 같은 규칙으로 길을 편다: 정문은 학원에서 먼 쪽 끝, 구간의 단계는 양 끝 점 가운데 큰 쪽."""
    d = json.load(open(dist / f"data/p/{pid}.json", encoding="utf-8"))
    r = [x for x in d["routes"] if x["school"] == sid][0]
    kx, ky = 111320 * math.cos(math.radians(d["lat"])), 110540
    pts = [(q[0] * kx, q[1] * ky, q[2]) for q in r["short"]]
    far = lambda q: math.hypot(q[0] - d["lon"] * kx, q[1] - d["lat"] * ky)
    if far(pts[0]) < far(pts[-1]):
        pts.reverse()
    cum = [0.0]
    for a, b in zip(pts, pts[1:]):
        cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    lv = [max(a[2], b[2]) for a, b in zip(pts, pts[1:])]
    runs = [(cum[i], cum[j + 1]) for i in range(len(lv)) if lv[i] == 3 and (i == 0 or lv[i - 1] != 3)
            for j in [next(k for k in range(i, len(lv)) if k == len(lv) - 1 or lv[k + 1] != 3)]]

    def at(s, side=0.0):
        """걸어온 거리 s 의 좌표(위도, 경도). side 는 길 옆으로 벗어난 m."""
        i = max(k for k in range(len(lv)) if cum[k] <= s)
        a, b = pts[i], pts[i + 1]; L = cum[i + 1] - cum[i] or 1.0; t = (s - cum[i]) / L
        nx, ny = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
        return (a[1] + t * (b[1] - a[1]) + ny * side) / ky, (a[0] + t * (b[0] - a[0]) + nx * side) / kx

    return {"name": d["name"], "school": r["name"], "len": r["m"][0]["len"], "total": cum[-1], "runs": runs, "at": at}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--base", default="/hakwon-gil"); a = ap.parse_args()
    dist = ROOT / "dist"
    chrome = next((c for c in CHROME if c and os.path.exists(c)), None)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        chrome = None
    if not chrome or not (dist / "go/index.html").exists():
        print("go_check: 브라우저나 dist/go/ 가 없어 건너뜁니다"); return 0
    pid, sid = re.search(r'id="go" data-p="([^"]+)" data-s="([^"]*)"', (dist / "go/index.html").read_text(encoding="utf-8")).groups()
    W = walk(dist, pid, sid)
    place_slug = json.load(open(dist / f"data/p/{pid}.json", encoding="utf-8"))["url"].rstrip("/").rsplit("/", 1)[1]      # 학원 화면 주소의 마지막 마디(이미 % 로 적혀 있다)
    base = serve(dist, a.base); rows = []; bad = 0

    def check(name, ok, got):
        nonlocal bad
        bad += 0 if ok else 1
        rows.append(f"| {name} | {'통과' if ok else '**실패**'} | {got} |")

    def stand(page, ctx, s, side=0.0, acc=8):
        lat, lon = W["at"](s, side)
        ctx.set_geolocation({"latitude": lat, "longitude": lon, "accuracy": acc})
        page.wait_for_timeout(700)
        return page.evaluate(BOARD)

    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"])
        errs = []
        # ---- 1. 가짜 위치를 길 위에 놓아 가며
        ctx = b.new_context(viewport={"width": 390, "height": 844}, permissions=["geolocation"])
        lat, lon = W["at"](0.0); ctx.set_geolocation({"latitude": lat, "longitude": lon, "accuracy": 8})
        ctx.add_init_script(SPEECH)
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"{base}/go/?p={pid}&s={sid}"); pg.wait_for_selector("#goStart:not([disabled])", timeout=15000)
        title = pg.inner_text("#goWho"); end = pg.inner_text("#goEnd")
        check("길을 불러와 띠를 그린다", W["school"] in title and W["name"] in title and abs(int(end.rstrip("m")) - W["len"]) <= 3, f"{title} · {end}")
        ph = pg.evaluate(PHONE)
        check("390px: 가로 넘침 없음, 누르는 것 44px 이상", ph["over"] <= 0 and ph["minTap"] >= 44, f"넘침 {ph['over']}px · 가장 작은 버튼 {ph['minTap']}px ({ph['n']}개)")
        pg.click("#goStart"); pg.wait_for_timeout(900)
        s0, e0 = W["runs"][0]
        g = pg.evaluate(BOARD)
        check("정문에 서면", g["kind"] in ("ok", "near", "hot") and "위치 오차" in g["state"], f"{g['now']} · {g['state']}")
        if s0 > 45:
            g = stand(pg, ctx, s0 - 20)
            check("위험 구간 30m 앞에 서면", g["kind"] == "near" and "앞부터 위험 상위 3% 구간" in g["now"], f"{g['now']} · {g['sub']}")
        mid = (s0 + e0) / 2
        g = stand(pg, ctx, mid)
        inside = 100 * s0 / W["total"] - 1 <= g["me"] <= 100 * e0 / W["total"] + 1
        check("위험 구간 안에 서면", g["kind"] == "hot" and inside, f"{g['now']} · {g['sub']} · 내 자리 {g['me']}%")
        g = stand(pg, ctx, mid, side=80)
        check("길에서 80m 벗어나면", g["kind"] == "off" and "벗어났습니다" in g["now"], g["now"])
        g = stand(pg, ctx, mid, side=3000)
        check("길에서 3km 떨어져 있으면", g["kind"] == "off" and "근처가 아닙니다" in g["now"] and "미리 보기" in g["sub"], f"{g['now']} · {g['sub']}")
        g = stand(pg, ctx, mid, acc=80)
        check("위치 오차가 80m 이면", g["kind"] == "fuzzy", f"{g['now']} · {g['sub']}")
        g = stand(pg, ctx, W["total"] - 3)
        check("학원 문 앞에 서면", g["kind"] == "done", f"{g['now']} · {g['sub']}")
        said = pg.evaluate("window.__said")
        need = ["걷기 알림을 시작합니다.", "지금 사고 위험 구간입니다.", "도착했습니다."] + (["미터 앞부터 사고 위험 구간입니다."] if s0 > 45 else [])
        check("말로 알림", all(any(n in t for t in said) for n in need), " / ".join(said))
        todo = json.loads(pg.evaluate("localStorage.getItem('hg.todo')") or "{}"); last = json.loads(pg.evaluate("localStorage.getItem('hg.last')") or "{}")
        route = json.loads(pg.evaluate("localStorage.getItem('hg.route')") or "{}")      # 걷기 시작할 때 기억한 길 (아래 4-1 에서 본다)
        check("끝까지 걸으면", "walked" in todo.get(f"{pid}.{sid}", []) and last.get("p") == pid and "표시해 두었습니다" in pg.inner_text("#goState"),
              f"{pg.inner_text('#goState')} · 기억한 길: {last.get('from', '')} → {last.get('to', '')}")
        pg.goto(f"{base}/e/{place_slug}/", wait_until="load"); pg.wait_for_timeout(400)
        ticked = pg.evaluate(f"""() => {{ const b = document.querySelector('.todo[data-todo="{pid}.{sid}"] input[value=walked]'); return !!b && b.checked; }}""")
        pg.goto(f"{base}/s/{sid}/", wait_until="load"); pg.click("#save"); pg.wait_for_timeout(300)
        badge = pg.evaluate(f"""() => {{ const e = document.querySelector('li[data-key="{pid}.{sid}"] .done'); return e ? e.innerText : ''; }}""")
        pg.goto(f"{base}/", wait_until="load"); pg.wait_for_timeout(900)
        back = pg.evaluate(r"""() => { const s = document.querySelector('#saved'), f = document.querySelector('#find'), a = s.querySelector('.last a');
          return { on: document.documentElement.classList.contains('back'), above: s.getBoundingClientRect().bottom <= f.getBoundingClientRect().top + 1, shown: s.offsetHeight > 0,
                   text: s.innerText.replace(/\s+/g, ' ').trim(), href: a ? a.getAttribute('href') : '' }; }""")
        check("다시 온 사람의 첫 화면", ticked and back["on"] and back["shown"] and back["above"] and W["school"] in back["text"] and "다시 걷기" in back["text"] and pid in back["href"]
              and "측정분입니다" in back["text"] and "확인" in badge,
              f"학원 화면의 ‘아이와 같이 걸어 봤다’ {'표시됨' if ticked else '표시 안 됨'} · 학교 목록 ‘{badge}’ · 첫 화면 맨 위: {back['text'][:150]}")
        ctx.close()
        # ---- 2. 위치 권한이 없을 때
        ctx = b.new_context(viewport={"width": 360, "height": 740}); ctx.add_init_script(SPEECH)
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"{base}/go/?p={pid}&s={sid}"); pg.wait_for_selector("#goStart:not([disabled])", timeout=15000)
        ph = pg.evaluate(PHONE)
        check("360px: 가로 넘침 없음, 누르는 것 44px 이상", ph["over"] <= 0 and ph["minTap"] >= 44, f"넘침 {ph['over']}px · 가장 작은 버튼 {ph['minTap']}px")
        pg.click("#goStart"); pg.wait_for_timeout(1500)
        st = pg.inner_text("#goState")
        check("위치 권한이 없으면", "위치 권한이 꺼져 있습니다" in st and "미리 보기" in st, st)
        # ---- 3. 걷지 않고 미리 보기 (말로 알림은 끄고: 끄면 한 문장도 읽지 않아야 한다)
        pg.evaluate("window.__said.length = 0"); pg.uncheck("#goSay")
        pg.click("#goDemo"); seen = []
        limit = time.time() + max(120, 4 * W["total"] / 9.6)      # 미리 보기는 초당 9.6m. 느린 컴퓨터에서도 끝까지 기다린다
        while time.time() < limit:
            g = pg.evaluate(BOARD)
            if not seen or seen[-1] != g["kind"]:
                seen.append(g["kind"])
            if g["kind"] == "done":
                break
            pg.wait_for_timeout(150)
        check("걷지 않고 미리 보기", seen[-1] == "done" and seen.count("hot") == len(W["runs"]),
              f"{' → '.join(seen)} (위험 구간 {len(W['runs'])}곳)")
        check("말로 알림을 끄면", pg.evaluate("window.__said.length") == 0 and pg.evaluate("localStorage.getItem('hg.say')") == "false", "미리 보기 동안 읽은 문장 0개 · 끈 것을 기기에 기억")
        ctx.close()
        # ---- 3-2. 첫 화면의 ‘이 길 미리 걸어 보기’: 누를 때 길을 읽고, 그 자리에서 끝까지 따라간다
        ctx = b.new_context(viewport={"width": 390, "height": 844}); ctx.add_init_script(SPEECH)
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        got = []; pg.on("request", lambda r: got.append(r.url) if "/data/p/" in r.url else None)
        pg.goto(f"{base}/", wait_until="load"); pg.wait_for_timeout(600)
        before = {"req": len(got), "segs": pg.locator("#goRoad i").count(), "idle": pg.inner_text("#goNow")}
        pg.click("#goDemo"); seen = []
        limit = time.time() + max(120, 4 * W["total"] / 9.6)
        while time.time() < limit:
            g = pg.evaluate(BOARD)
            if not seen or seen[-1] != g["kind"]:
                seen.append(g["kind"])
            if g["kind"] == "done":
                break
            pg.wait_for_timeout(150)
        said = pg.evaluate("window.__said"); state = pg.inner_text("#goState")
        check("첫 화면의 ‘이 길 미리 걸어 보기’", before["req"] == 0 and before["segs"] >= 3 and len(got) == 1 and seen[-1] == "done" and seen.count("hot") == len(W["runs"])
              and "near" in seen and any("미터 앞부터 사고 위험 구간입니다" in t for t in said) and any("도착했습니다" in t for t in said) and "미리 보기가 끝났습니다" in state
              and pg.locator("#goRoad i").count() == before["segs"],
              f"누르기 전: 길 자료 요청 {before['req']}건, 미리 그린 띠 {before['segs']}칸, ‘{before['idle']}’ → 누른 뒤: 요청 {len(got)}건, {' → '.join(seen)} · 읽은 문장 {len(said)}개, 첫 알림 ‘{next((t for t in said if '앞부터' in t), '')}’ · {state}")
        ctx.close()
        # ---- 3-3. 알림을 말하는 동안에는 미리 보기의 걸음이 멈춘다 (빠르게 따라가도 문장이 다음 알림에 잘리지 않게)
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        ctx.add_init_script("""window.__said = []; window.__talk = false; window.SpeechSynthesisUtterance = function (t) { this.text = t; };
          Object.defineProperty(window, 'speechSynthesis', { value: { speak: u => window.__said.push(u.text), cancel() {}, get speaking() { return window.__talk; } }, configurable: true });""")
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"{base}/", wait_until="load"); pg.wait_for_timeout(600)
        pg.click("#goDemo"); pg.wait_for_function("document.querySelector('#goRoad .me') && parseFloat(document.querySelector('#goRoad .me').style.left) > 1", timeout=15000)
        at = lambda: pg.evaluate("parseFloat(document.querySelector('#goRoad .me').style.left)")
        pg.evaluate("window.__talk = true"); pg.wait_for_timeout(250); a1 = at(); pg.wait_for_timeout(700); a2 = at()
        pg.evaluate("window.__talk = false"); pg.wait_for_timeout(700); a3 = at()
        check("말하는 동안에는 걸음을 멈춤", a1 == a2 and a3 > a2, f"말하는 0.7초 동안 길 위의 자리 {a1}% → {a2}% (그대로), 말이 끝난 뒤 0.7초 {a3}%")
        ctx.close()
        # ---- 4. 없는 학원
        ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page()
        pg.goto(f"{base}/go/?p=nope&s=nope"); pg.wait_for_selector("#goRetry", timeout=20000)
        check("없는 주소", "불러오지 못했습니다" in pg.inner_text("#goNow"), pg.inner_text("#goNow") + " · 다시 시도 버튼")
        ctx.close()
        # ---- 4-1. 기억해 둔 길: AI 답은 주마다 바뀐다. 걷던 학원이 이번 주 자료에서 빠져 주소의 자료가 없어도, 기기에 기억해 둔 길로 안내한다
        d = json.load(open(dist / f"data/p/{pid}.json", encoding="utf-8")); r = [x for x in d["routes"] if x["school"] == sid][0]
        old = {"p": "gone000000", "s": sid, "d": {"name": d["name"], "lat": d["lat"], "lon": d["lon"], "week": "2026-12-13", "url": d["url"], "qs": d["qs"][:1], "routes": [r]}}
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        ctx.add_init_script("localStorage.setItem('hg.route', %s)" % json.dumps(json.dumps(old, ensure_ascii=False)))
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"{base}/go/?p=gone000000&s={sid}"); pg.wait_for_selector("#goStart:not([disabled])", timeout=20000)
        st = pg.inner_text("#goState"); end = pg.inner_text("#goEnd")
        check("이번 주 자료에서 빠진 학원", route.get("p") == pid and bool(route.get("d", {}).get("routes")) and "기억해 둔 길(2026-12-13 주 측정)로 안내합니다" in st
              and abs(int(end.rstrip("m")) - W["len"]) <= 3 and pg.locator("#goRoad i").count() >= 3,
              f"걷기 시작하면 그 길을 기기에 기억(길 {len(route.get('d', {}).get('routes', [{}])[0].get('short', []))}점) → 자료가 없는 주소(/go/?p=gone000000)를 열면: {st} 띠 {end}")
        ctx.close()
        # ---- 5. 이 화면의 스크립트가 다른 화면에서 오류를 내지 않는다 (app.js 는 모든 화면이 같이 쓴다)
        ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        home = (dist / "index.html").read_text(encoding="utf-8")
        others = ["/", "/about/", "/spots/", "/r/", "/c/"] + [u[len(a.base):] for u in re.findall(r'<h3><a href="([^"]+)">', home)[:1]] \
            + [u[len(a.base):].split("#")[0] for u in re.findall(r'data-url="([^"]+)"', home)[:1]]
        for u in others:
            pg.goto(base + u, wait_until="load"); pg.wait_for_timeout(500)
        ctx.close()
        check("스크립트 오류", not errs, f"{len(errs)}건 (같이 걷기와 다른 화면 {len(others)}곳)")
        b.close()

    out = ["# 같이 걷기(/go/)와 첫 화면의 ‘미리 걸어 보기’ 자동 점검", "",
           f"`python tests/go_check.py` 가 {datetime.date.today()} 에 만든 화면(dist/go/)을 Chrome 390×844 에 띄우고, 가짜 위치를 길 위에 놓아 가며 본 결과입니다. 배포 전에 GitHub Actions 에서도 같은 점검이 돕니다(어기면 배포하지 않음). "
           f"본 길: {W['school']} 정문 → {W['name']} (`/go/?p={pid}&s={sid}`), {W['len']}m, 위험 상위 3% 구간 {len(W['runs'])}곳.", "",
           "| 본 것 | 결과 | 값 |", "|---|---|---|"] + rows
    (ROOT / "docs/go-report.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"go_check: {len(rows) - bad}/{len(rows)} 통과 → docs/go-report.md")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
