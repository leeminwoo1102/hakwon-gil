#!/usr/bin/env python3
"""같이 걷기(/go/)와 첫 화면의 ‘미리 걸어 보기’ 자동 점검 — 만든 화면을 휴대폰 크기 브라우저에 띄우고, 가짜 위치를 길 위에 놓아 가며 알림이 바뀌는지 본다.
결과는 docs/go-report.md 에 적는다.

  python tests/go_check.py --base /hakwon-gil          (site/render.py 다음에. 배포 전에 GitHub Actions 에서도 돈다)

보는 것 (하나라도 어기면 종료 코드 1)
  - 길을 불러와 띠를 그린다                  제목에 학교와 학원 이름, 띠의 전체 길이 = data/p/{학원}.json 의 값
  - 정문에 서면                              ‘다음 위험 구간까지 …m’ (또는 30m 앞 알림)
  - 사고 위험 구간 30m 앞에 서면              노란 판 ‘…m 앞부터 사고 위험 구간’
  - 그 구간 안에 서면                        빨간 판 ‘여기는 사고 위험 구간입니다’, 띠 위의 내 자리가 그 구간 안
  - 길에서 80m 벗어나면                      ‘길에서 …m 벗어났습니다’
  - 길에서 3km 떨어져 있으면                 ‘지금은 이 길 근처가 아닙니다’ 와 미리 보기 안내
  - 위치 오차가 80m 이면                     ‘위치가 정확하지 않습니다’
  - 위치 권한이 없으면                       ‘위치 권한이 꺼져 있습니다’ 와 미리 보기 안내
  - 말로 알림                                시작할 때, 30m 앞, 구간에 들어설 때, 도착할 때 읽는 문장(브라우저의 말하기 기능을 가로채 받아 적는다). 끄면 말하지 않는다
  - 걷지 않고 미리 보기                      끝까지 가서 ‘도착했습니다’, 도중에 빨간 판이 위험 구간 수만큼 켜진다
  - 끝까지 걸으면                            그 길의 ‘아이와 같이 걸어 봤다’에 표시되고(학원 화면의 체크), 걷던 길을 기기에 기억한다
  - 다시 온 사람의 첫 화면                    저장한 학교의 이번 주 변화와 걷던 길(‘다시 걷기’)이 학교 찾기보다 위에 나온다
  - 이번 주 자료에서 빠진 학원                걷기 시작할 때 그 길을 기기에 기억한다 → 그 학원이 AI 답에서 빠져 자료가 없어도 기억해 둔 길로 안내한다
  - 첫 화면의 길바닥 그림                     길의 좌표가 HTML 안에 있어 따로 받지 않는다 · 화면을 내리면 아이가 그 자리로 걷고 붉은 구간에서 판이 빨개지며 진동한다
                                             · 먼저 ‘어느 길로 보낼까요?’를 묻고(390×844 첫 화면에 물음이 보인다), 고르면 최단경로의 위험 구간이 드러난다 · 이름표를 누르면 안전경로로 옮겨 간다
  - 첫 화면의 ‘미리 걷기’                     누르면 정문에서 학원까지 화면이 따라 내려가며 같은 알림과 말이 나온다 · 말하는 동안에는 걸음을 멈춘다
  - 집에서 먼저 걸어 보기                     사람이 제자리에서 걷는 것 같은 움직임 센서 값을 넣으면 아이가 그 걸음 수만큼 나아간다(제자리 한 걸음 = 길 위의 5m) · 가만히 들고 있는 흔들림은 세지 않는다 ·
                                             신호 없는 횡단보도 앞에서는 걸어도 나아가지 않고, 왼쪽을 본 다음 오른쪽을 봐야(방향 센서) 건너간다 · 오른쪽부터 보면 넘어가지 않는다 · ‘저절로 걷기’로 끝까지 가면 그 길의 숫자와
                                             ‘안전경로로 걸어 보기’가 나온다 · 지도를 받지 못해도 길만 그려 똑같이 걷는다 · 센서가 없으면 스페이스바와 화살표 글쇠로 한다
  - 학원 화면의 길바닥 그림                   학교마다 그림이 있고 가장 가까운 학교의 길만 펼쳐져 있다 · 주소의 #s-학교 로 들어오면 그 길이 펼쳐진다 · 펼친 그림에서 화면을 내리면 아이가 걷는다
  - 신호 없는 횡단보도 앞 알림                붉은 구간 밖에 신호 없는 횡단보도가 있는 길을 골라 미리 보기로 따라가면, 그 앞에서 노란 판 ‘신호 없는 횡단보도’와 읽는 문장이 나온다
  - 휴대폰 화면                              390px·360px 에서 가로 넘침 없음, 누르는 것 44px 이상
  - 스크립트 오류 0건                         같이 걷기 화면과, 같은 app.js 를 쓰는 첫 화면·계산 방법·학교·학원 화면에서
브라우저가 없으면 건너뛴다(종료 코드 0).
"""
import argparse, hashlib, datetime, functools, http.server, json, math, os, pathlib, re, sys, tempfile, threading, time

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
    ap = argparse.ArgumentParser(); ap.add_argument("--base", default="/hakwon-gil")
    ap.add_argument("--shot", default="")      # 첫 화면의 길바닥 그림 윗부분을 이 파일로 찍어 둔다: 첫 화면의 공유 그림(site/share_image.py --home)에 넣는 그림
    a = ap.parse_args()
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
    # 이번 주의 모든 길(work/routes.json)과 그 학원의 화면 번호: 학원 화면의 그림과 신호 없는 횡단보도 알림을 볼 길을 여기서 고른다
    routes_all = json.load(open(ROOT / "work/routes.json", encoding="utf-8"))["places"]
    for q in routes_all:      # 학원 번호는 site/render.py 와 같은 식(상호 | 위도 | 경도 의 해시 앞 10자)
        q["pid"] = hashlib.sha1(f"{q['venues'][0]['store']}|{q['lat']}|{q['lon']}".encode()).hexdigest()[:10]; q["name"] = q["venues"][0]["name"]
        q["pid"] = q["pid"] if (dist / f"data/p/{q['pid']}.json").exists() else ""
    routes_all = [q for q in routes_all if q["pid"]]
    assert routes_all, "work/routes.json 의 학원 번호와 dist/data/p/ 의 파일 이름이 하나도 맞지 않습니다 (번호를 만드는 식이 site/render.py 와 다름)"      # 조용히 두 가지를 건너뛰지 않게

    def lv3(r, a, b):
        """최단경로의 a~b m 사이에 위험 상위 3% 구간이 걸치는가(선분마다 True/False)."""
        line = r["shortLine"]; kx = 111320 * math.cos(math.radians(line[0][1])); cum = 0.0; out = []
        for p0, p1 in zip(line, line[1:]):
            d = math.hypot((p1[0] - p0[0]) * kx, (p1[1] - p0[1]) * 110540)
            out.append(max(p0[2], p1[2]) == 3 and cum < b and cum + d > a); cum += d
        return out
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
            check("위험 구간 30m 앞에 서면", g["kind"] == "near" and "앞부터 사고 위험 구간" in g["now"], f"{g['now']} · {g['sub']}")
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
        # ---- 3-2. 첫 화면의 길바닥 그림(app.js 7): 그림을 움직이는 값이 HTML 안에 있어 따로 받지 않는다. 화면을 내리면 아이가 걷고, ‘미리 걷기’를 누르면 끝까지 따라간다
        SCENE = """(sel) => { const s = document.querySelector(sel), k = s.querySelector('.kid'), b = s.querySelector('.board'), st = s.nextElementSibling;
          return {kind: b.className.replace('board ', ''), now: b.querySelector('b').innerText, sub: b.querySelector('span').innerText, state: st ? st.innerText : '',
                  top: parseFloat(k.style.top), left: parseFloat(k.style.left), tag: k.querySelector('b').innerText}; }"""
        TO = """([sel, m]) => { const s = document.querySelector(sel + ' .sheet'), r = s.getBoundingClientRect(), R = JSON.parse(document.querySelector(sel).dataset.road), k = r.width / R.w;
          window.scrollTo(0, r.top + scrollY + (R.y0 + (R.y1 - R.y0) * m / R.short.len) * k - innerHeight * 0.46); }"""      # 최단경로의 m 지점을 화면 가운데쯤(46%)에 놓는다
        ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True); ctx.add_init_script(SPEECH)
        ctx.add_init_script("window.__buzz = []; navigator.vibrate = function (p) { window.__buzz.push(p); return true; };")
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        got = []; pg.on("request", lambda r: got.append(r.url) if "/data/" in r.url else None)
        pg.goto(f"{base}/", wait_until="load"); pg.wait_for_timeout(600)
        road = json.loads(pg.get_attribute("#scene", "data-road")); hots = road["short"]["hot"]
        first = pg.evaluate("""() => { const hot = [...document.querySelectorAll('#scene .rp-hot')].map(e => e.getBoundingClientRect().top), b = document.querySelector('#scene .board').getBoundingClientRect();
          const q = document.querySelector('#scene .verdict.q'), qb = q ? q.getBoundingClientRect().bottom : 0;
          return {hot: hot.length, qBottom: Math.round(qb), boardTop: Math.round(b.top), desc: (document.querySelector('#scene desc') || {textContent: ''}).textContent,
                  verdict: (document.querySelector('.trip .verdict:not(.q)') || {textContent: ''}).textContent.replace(/\\s+/g, " ").trim()}; }""")
        # 먼저 묻는다: 안전경로가 따로 그려진 주에는 붉은 포장을 가리고 ‘어느 길로 보낼까요?’부터. 답의 글은 HTML 에 그대로 있다
        ASK = """() => { const s = document.getElementById('scene'), shown = e => !!e && getComputedStyle(e).display !== 'none', hot = s.querySelector('.rp-hot');
          return {ask: s.classList.contains('ask'), told: s.classList.contains('told'), q: shown(s.querySelector('.say .q')), qText: (s.querySelector('.say .q') || {innerText: ''}).innerText.replace(/\\s+/g, ' '),
                  answer: shown(s.querySelector('.say .verdict:not(.q)')), answerText: (s.querySelector('.say .verdict:not(.q)') || {textContent: ''}).textContent, paint: hot ? +getComputedStyle(hot).opacity : 1,
                  pressed: [...s.querySelectorAll('.plate[aria-pressed=true]')].map(e => e.dataset.r), fork: s.dataset.ask, kept: sessionStorage.getItem('hg.told')}; }"""
        asks = pg.get_attribute("#scene", "data-ask") is not None
        if asks:
            a0 = pg.evaluate(ASK); b0 = pg.evaluate(SCENE, "#scene")
            check("첫 화면: 먼저 묻는다", a0["ask"] and a0["q"] and not a0["answer"] and a0["paint"] == 0 and not a0["pressed"] and "보낼까요" in a0["qText"] and bool(a0["answerText"].strip())
                  and ("보낼까요" in b0["now"] or ("내리면 아이가 걷습니다" in b0["now"] and "갈림길" in b0["sub"])) and "위험 구간" not in b0["sub"] and not got,      # 갈림길이 먼 주에는 번호 표지가 첫 화면 아래에 있어, 안내판이 내리라는 말부터 한다
                  f"큰 글자 ‘{a0['qText']}’ · 붉은 포장 가림(불투명도 {a0['paint']}) · 안내판 ‘{b0['now']}’ · 답의 글 ‘{a0['answerText'].strip()}’은 HTML 에 그대로 · 자료 요청 {len(got)}건")
            fork = float(a0["fork"])
            pg.evaluate(TO, ["#scene", max(0, fork - 25)]); pg.wait_for_timeout(300); a1 = pg.evaluate(ASK); b1 = pg.evaluate(SCENE, "#scene")
            pg.evaluate(TO, ["#scene", fork + 30]); pg.wait_for_timeout(300); aw = pg.evaluate(ASK); bw = pg.evaluate(SCENE, "#scene")      # 갈림길을 조금 지나게 내려도 아이는 갈림길에서 기다린다
            pg.evaluate("document.querySelector('#scene .plate').scrollIntoView({block: 'start'}); window.scrollBy(0, -80)"); pg.wait_for_timeout(900); a2 = pg.evaluate(ASK); b2 = pg.evaluate(SCENE, "#scene")   # 표지가 화면 맨 위쪽으로 지나가면
            check("첫 화면: 내려가면 갈림길에서 기다리고, 더 내리면 답이 나온다", a1["ask"] and "위험" not in b1["now"] and b1["tag"].endswith("걸음") and aw["ask"] and "보낼까요" in bw["now"] and bw["top"] > b1["top"]
                  and a2["told"] and not a2["ask"] and a2["answer"] and not a2["q"] and a2["paint"] == 1
                  and b2["now"].startswith("1번 길에는") and b2["sub"].startswith("2번 안전경로는") and "비교" in b2["state"] and a2["kept"] == "1",
                  f"갈림길 앞: 아이 뒤 ‘{b1['tag']}’, 안내판 ‘{b1['now']}’ → 갈림길: ‘{bw['now']}’(아이 뒤 ‘{bw['tag']}’) → 표지가 위로 지나가면: ‘{b2['now']}’ / ‘{b2['sub']}’, 붉은 포장 불투명도 {a2['paint']}")
            pg.wait_for_timeout(3300)      # 답을 적은 안내판은 3.2초 동안 그대로 둔다
            pg.evaluate("window.scrollTo(0, 0)"); pg.wait_for_timeout(300)
        before = pg.evaluate(SCENE, "#scene")
        # 화면을 내려 첫 붉은 구간 한가운데를 화면 가운데쯤에 놓는다 → 아이가 그 자리에 서고 안내판이 빨갛게, 진동 한 번
        pg.evaluate(TO, ["#scene", sum(hots[0]) / 2 if hots else 0]); pg.wait_for_timeout(400)
        hot = pg.evaluate(SCENE, "#scene"); buzz = pg.evaluate("window.__buzz.length")
        check("첫 화면: 화면을 내리면 아이가 걷는다", len(hots) == len(W["runs"]) and first["hot"] >= len(hots) and W["school"] in first["desc"] and W["name"] in first["desc"]
              and "아이가 걷습니다" in before["now"] and before["tag"] == "" and bool(first["verdict"])
              and (not hots or (hot["kind"] == "hot" and hot["tag"] == "위험 구간" and hot["top"] > before["top"] + 5 and buzz >= 1)) and not got,
              f"자료 요청 {len(got)}건(그림과 값이 HTML 안에 있음) · 큰 글자 ‘{first['verdict']}’ · 그림의 붉은 구간 {first['hot']}곳 · 처음 ‘{before['now']}’ → 첫 붉은 구간에 서면 ‘{hot['now']}’, 아이 뒤 ‘{hot['tag']}’, 진동 {buzz}번")
        if asks: check("첫 화면: 390×844 에서 내리지 않아도 물음이 다 보인다", 0 < first["qBottom"] < first["boardTop"], f"물음의 아래 끝 {first['qBottom']}px · 아래 안내판 위 {first['boardTop']}px")
        if road.get("safe"):      # 갈림길의 이름표를 누르면 아이가 그 길로 옮겨 간다
            pg.click("#scene .plate[data-r=safe]"); pg.wait_for_timeout(300); k2 = pg.evaluate(SCENE, "#scene")
            pg.evaluate("window.scrollTo(0, 0)"); pg.wait_for_timeout(300); idle2 = pg.evaluate(SCENE, "#scene")["sub"]
            pg.click("#scene .plate[data-r=short]"); pg.wait_for_timeout(300)
            check("첫 화면: 안전경로 고르기", k2["left"] > hot["left"] + 10 and "안전경로" in idle2 and pg.get_attribute("#scene .plate[data-r=short]", "aria-pressed") == "true",
                  f"아이의 자리(왼쪽에서) {hot['left']}% → {k2['left']}% · 안내판 ‘{idle2}’")
        pg.evaluate("window.scrollTo(0, 0); window.__said.length = 0"); pg.wait_for_timeout(300)
        pg.click("#scene [data-walk]"); seen = []; y0 = pg.evaluate("scrollY")
        limit = time.time() + max(120, 4 * W["total"] / 9.6)
        while time.time() < limit:
            g = pg.evaluate(SCENE, "#scene")
            if not seen or seen[-1] != g["kind"]:
                seen.append(g["kind"])
            if g["kind"] == "done":
                break
            pg.wait_for_timeout(120)
        said = pg.evaluate("window.__said"); state = pg.evaluate(SCENE, "#scene")["state"]; y1 = pg.evaluate("scrollY")
        check("첫 화면의 ‘미리 걷기’", not got and seen[-1] == "done" and seen.count("hot") == len(hots) and (not hots or "near" in seen)
              and (not hots or any("미터 앞부터 사고 위험 구간입니다" in t for t in said)) and any("도착했습니다" in t for t in said) and "도착했습니다" in state and y1 > y0 + 300
              and (not road.get("safe") or "안전경로로 다시 걷기" in state),
              f"자료 요청 {len(got)}건 · {' → '.join(seen)} · 화면이 따라 내려감 {y0}px → {y1}px · 읽은 문장 {len(said)}개, 첫 알림 ‘{next((t for t in said if '앞부터' in t), '')}’ · {state}")
        ctx.close()
        if asks:      # ---- 3-2b. 물음에 답하는 다른 길: 표지를 누른다 · 미리 걷기로 갈림길에 닿는다 · 스크립트가 없으면 처음부터 답이 보인다
            picks = {}
            for r in ("short", "safe"):
                ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(f"{base}/", wait_until="load"); pg.wait_for_timeout(500)
                pg.evaluate("(r) => document.querySelector('#scene .plate[data-r=' + r + ']').scrollIntoView({block: 'center'})", r); pg.wait_for_timeout(250)
                still = pg.evaluate(ASK)["ask"]; pg.click(f"#scene .plate[data-r={r}]"); pg.wait_for_timeout(900)
                picks[r] = dict(pg.evaluate(ASK), still=still, **pg.evaluate(SCENE, "#scene")); ctx.close()
            ps, pf = picks["short"], picks["safe"]
            check("첫 화면: 표지를 눌러 고른다", ps["still"] and pf["still"] and ps["told"] and pf["told"] and ps["paint"] == 1 and pf["paint"] == 1 and ps["pressed"] == ["short"] and pf["pressed"] == ["safe"]
                  and ps["now"].startswith("1번 길에는") and ps["sub"].startswith("2번 안전경로는") and pf["now"].startswith("맞습니다") and "더 걸으면" in pf["sub"] + "더 걸으면" * ("같은 거리로" in pf["sub"]),
                  f"1번을 누름: ‘{ps['now']}’ / ‘{ps['sub']}’ · 2번을 누름: ‘{pf['now']}’ / ‘{pf['sub']}’ · 그림 아래 ‘{ps['state'][:44]}…’")
            # 낮은 화면(주소 줄이 보이는 휴대폰 브라우저, 390×664): 번호 표지가 아직 안내판 아래에 있으면 안내판은 내리라는 말부터 하고, 표지가 보이면 고르라는 말로 바뀐다
            ctx = b.new_context(viewport={"width": 390, "height": 664}, has_touch=True, is_mobile=True); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"{base}/", wait_until="load"); pg.wait_for_timeout(500)
            VIS = "() => { const p = document.querySelector('#scene .plate').getBoundingClientRect(), bd = document.querySelector('#scene .board').getBoundingClientRect(); return p.top >= 0 && p.bottom <= bd.top; }"
            v0 = pg.evaluate(VIS); l0 = pg.evaluate(SCENE, "#scene"); hint = pg.locator("#scene .say .gain.q").inner_text().replace("\n", " ")
            pg.evaluate("(() => { const p = document.querySelector('#scene .plate').getBoundingClientRect(), bd = document.querySelector('#scene .board').getBoundingClientRect(); scrollBy(0, Math.max(0, p.bottom - bd.top + 24)); })()"); pg.wait_for_timeout(300)   # 표지가 안내판 바로 위에 다 보일 만큼만
            v1 = pg.evaluate(VIS); l1 = pg.evaluate(SCENE, "#scene"); al = pg.evaluate(ASK); ctx.close()
            check("첫 화면: 번호 표지가 아직 안 보이는 낮은 화면에서는 내리라는 말부터", (v0 or ("내리면 아이가 걷습니다" in l0["now"] and "갈림길" in l0["sub"])) and "골라 보세요" in hint and v1 and al["ask"] and "보낼까요" in l1["now"],
                  f"390×664 맨 위: 표지 {'보임' if v0 else '안내판 아래'}, 안내판 ‘{l0['now']}’ / ‘{l0['sub']}’, 그림의 말 ‘{hint}’ → 표지가 보이게 내리면 ‘{l1['now']}’")
            # 눌러 고른 때: 깔리는 첫 붉은 구간이 안내판 아래에 가려 있으면 보일 만큼만 화면이 내려간다(답을 적은 큰 글자는 화면에 남는다). 움직임을 줄여 달라는 기기에서는 내려가지 않는다
            HOT = """() => { const s = document.getElementById('scene'), tops = [...s.querySelectorAll('.rp-hot')].map(e => e.getBoundingClientRect()).filter(r => r.height > 0).sort((a, b) => a.top - b.top), r = tops[0],
              floor = innerHeight - s.querySelector('.board').offsetHeight - 12; return {y: Math.round(scrollY), need: r ? Math.round(Math.min(r.bottom, r.top + 150) - floor) : 0, say: Math.round(s.querySelector('.say').getBoundingClientRect().top)}; }"""
            lifts = {}
            for name, opts in (("보통", {}), ("움직임 줄이기", {"reduced_motion": "reduce"})):
                ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, **opts); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(f"{base}/", wait_until="load"); pg.wait_for_timeout(500); h0 = pg.evaluate(HOT)
                pg.evaluate("document.querySelector('#scene .plate[data-r=short]').click()"); pg.wait_for_timeout(1500)      # 화면을 건드리지 않고 그 자리에서 누른다
                lifts[name] = dict(before=h0, after=pg.evaluate(HOT), told=pg.evaluate(ASK)["told"]); ctx.close()
            ln, lr = lifts["보통"], lifts["움직임 줄이기"]
            check("첫 화면: 맨 위에서 눌러 고르면 깔린 붉은 포장이 보이게 화면이 조금 내려간다",
                  ln["told"] and lr["told"] and lr["after"]["y"] == lr["before"]["y"]
                  and ((ln["before"]["need"] <= 24 and ln["after"]["y"] == ln["before"]["y"]) or (ln["after"]["y"] > ln["before"]["y"] and (ln["after"]["need"] <= 2 or ln["after"]["say"] <= 14) and ln["after"]["say"] >= 0)),
                  f"390×844 맨 위에서 1번을 누름: 첫 붉은 구간이 안내판 아래로 {ln['before']['need']}px 가려 있다가 화면이 {ln['after']['y'] - ln['before']['y']}px 내려가 {('다 보임' if ln['after']['need'] <= 2 else str(ln['after']['need']) + 'px 남음')} · 답의 큰 글자는 화면 위에서 {ln['after']['say']}px 자리 · 움직임 줄이기 설정이면 {lr['after']['y'] - lr['before']['y']}px")
            ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True); ctx.add_init_script(SPEECH); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"{base}/", wait_until="load"); pg.wait_for_timeout(500); pg.click("#scene [data-walk]"); t0 = time.time(); w = {"ask": True}
            while time.time() - t0 < 20 and w["ask"]:
                pg.wait_for_timeout(150); w = pg.evaluate(ASK)
            pg.wait_for_timeout(700); w = dict(pg.evaluate(ASK), said=pg.evaluate("window.__said"), **pg.evaluate(SCENE, "#scene")); pg.click("#scene [data-walk]"); ctx.close()
            check("첫 화면: 미리 걷기로도 갈림길에서 답이 나온다", w["told"] and w["paint"] == 1 and any("안전경로가 더 안전합니다" in t for t in w["said"]) and "비교" in w["state"],
                  f"갈림길까지 {time.time() - t0:.1f}초 · 읽은 문장 ‘{next((t for t in w['said'] if '안전합니다' in t), '')}’ · 그림 아래 ‘{w['state'][:50]}…’")
            ctx = b.new_context(viewport={"width": 390, "height": 844}, java_script_enabled=False); pg = ctx.new_page(); pg.goto(f"{base}/", wait_until="load"); pg.wait_for_timeout(300)
            n = {"cls": pg.get_attribute("#scene", "class"), "q": pg.locator("#scene .say .q").first.is_visible(), "answer": pg.locator("#scene .say .verdict:not(.q)").first.is_visible(),
                 "text": pg.locator("#scene .say .verdict:not(.q)").first.inner_text().replace("\n", " "), "board": pg.locator("#scene .board span").inner_text()}; ctx.close()
            check("첫 화면: 스크립트가 없으면 처음부터 답이 보인다", n["cls"] == "scene" and not n["q"] and n["answer"] and "위험 구간" in n["board"],
                  f"큰 글자 ‘{n['text']}’ · 안내판 ‘{n['board']}’ · 물음은 스크립트가 켠다")
        if asks:      # ---- 3-2c. 어느 길이 좋을지 물어보기: 보내는 글에는 답이 없고, 그 주소(?ask=1#s-학교)로 온 사람에게는 그 길이 물음으로 열린다
            ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
            ctx.add_init_script("window.__sent = []; navigator.share = function (d) { window.__sent.push(d); return Promise.resolve(); };")
            pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"{base}/", wait_until="load"); pg.wait_for_timeout(500)
            pg.evaluate("document.querySelector('#example [data-quiz]').scrollIntoView({block: 'center'})"); pg.click("#example [data-quiz]"); pg.wait_for_timeout(200)
            sent = (pg.evaluate("window.__sent") or [{}])[0]; link = sent.get("url", ""); text = sent.get("text", "")
            LINKED = """() => { const w = document.getElementById(decodeURIComponent(location.hash.slice(1))), s = w.querySelector('.scene'), shown = e => !!e && getComputedStyle(e).display !== 'none';
              return {open: w.open, ask: s.classList.contains('ask'), told: s.classList.contains('told'), q: shown(s.querySelector('.say .q')), paint: +getComputedStyle(s.querySelector('.rp-hot')).opacity,
                      info: getComputedStyle(w.querySelector('.info')).visibility, line: getComputedStyle(w.querySelector('.vl')).visibility, state: s.nextElementSibling.innerText, now: s.querySelector('.board b').innerText,
                      more: (s.nextElementSibling.querySelector('a') || {getAttribute: () => ''}).getAttribute('href'), others: [...document.querySelectorAll('.scene.ask')].length}; }"""
            l0 = l1 = None
            if "?ask=1#s-" in link:
                pg.goto(link, wait_until="load"); pg.wait_for_timeout(700); l0 = pg.evaluate(LINKED)
                pg.evaluate("document.getElementById(decodeURIComponent(location.hash.slice(1))).querySelector('.plate[data-r=safe]').scrollIntoView({block: 'center'})"); pg.wait_for_timeout(250)
                pg.click(f"#{link.split('#')[1]} .plate[data-r=safe]"); pg.wait_for_timeout(900); l1 = pg.evaluate(LINKED)
            ctx.close()
            check("어느 길이 좋을지 물어보기", bool(l0) and "어느 길로 보낼까요" in text and "→" not in text and "걸음" not in text and W["school"] in text and W["name"] in text
                  and l0["open"] and l0["ask"] and l0["q"] and l0["paint"] == 0 and l0["info"] == "hidden" and l0["line"] == "hidden" and l0["others"] == 1
                  and l1["told"] and l1["paint"] == 1 and l1["info"] == "visible" and l1["now"].startswith("맞습니다") and (l1["more"] or "").endswith("/#find"),
                  f"보내는 글 ‘{text}’ · 주소 끝 ‘{link[link.find('?'):] if '?' in link else link[-30:]}’ · 받은 화면: 그 학교의 길만 물음({'붉은 포장·옆의 숫자 가림' if l0 and l0['info'] == 'hidden' else '가리지 못함'}) → 고르면 ‘{(l1 or {}).get('now', '')}’")
        # ---- 3-3. 알림을 말하는 동안에는 미리 걷기의 걸음이 멈춘다 (빠르게 따라가도 문장이 다음 알림에 잘리지 않게)
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        ctx.add_init_script("""window.__said = []; window.__talk = false; window.SpeechSynthesisUtterance = function (t) { this.text = t; };
          Object.defineProperty(window, 'speechSynthesis', { value: { speak: u => window.__said.push(u.text), cancel() {}, get speaking() { return window.__talk; } }, configurable: true });""")
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"{base}/", wait_until="load"); pg.wait_for_timeout(600)
        at = lambda: pg.evaluate("parseFloat(document.querySelector('#scene .kid').style.top)")
        a0 = at(); pg.click("#scene [data-walk]"); pg.wait_for_function(f"parseFloat(document.querySelector('#scene .kid').style.top) > {a0} + 0.5", timeout=15000)
        pg.evaluate("window.__talk = true"); pg.wait_for_timeout(250); a1 = at(); pg.wait_for_timeout(700); a2 = at()
        pg.evaluate("window.__talk = false"); pg.wait_for_timeout(700); a3 = at()
        check("말하는 동안에는 걸음을 멈춤", a1 == a2 and a3 > a2, f"말하는 0.7초 동안 그림 위의 자리 {a1}% → {a2}% (그대로), 말이 끝난 뒤 0.7초 {a3}%")
        ctx.close()
        # ---- 3-3b. 집에서 먼저 걸어 보기(app.js 9): 제자리에서 걷는 것 같은 센서 값(위아래 흔들림 + 두 배 빠른 떨림 + 잡음)과 휴대폰이 보는 쪽을 넣어 걷고, 멈추고, 살피고, 건넌다.
        #      브라우저의 시계를 손으로 밀어(Playwright clock) 실제 시간보다 빠르게 본다. 지도 타일은 일부러 막아, 모형을 받지 못한 때에도 똑같이 되는지 함께 본다
        STEPS = """([n, hz, amp, bare]) => { const T = n / hz, k = Math.SQRT1_2, t0 = (window.__t = (window.__t || 1e6) + 20000);
          for (let i = 0; i < T * 60; i++) { const t = i / 60, w = 2 * Math.PI * hz * t, v = amp * (Math.sin(w) + .45 * Math.sin(2 * w + .6)) + (Math.random() - .5) * .5, s = .8 * Math.sin(w / 2);
            const e = new DeviceMotionEvent('devicemotion', { acceleration: bare ? {} : { x: s, y: v * k, z: v * k }, accelerationIncludingGravity: { x: s, y: 6.93 + v * k, z: 6.93 + v * k }, interval: 16 });
            Object.defineProperty(e, 'timeStamp', { value: t0 + t * 1000 }); window.dispatchEvent(e); } }"""
        FACE = "a => window.dispatchEvent(new DeviceOrientationEvent('deviceorientation', { alpha: a, beta: 55, gamma: 0 }))"
        REH = """() => { const d = document.querySelector('.reh'), end = d.querySelector('.rh-end'); return { open: d.open, model: d.classList.contains('on') ? '모형' : d.classList.contains('off') ? '길만' : '', k: d.dataset.k, now: d.querySelector('#rhNow').innerText,
          sub: d.querySelector('.board span').innerText, steps: +(d.querySelector('.rh-kid b').textContent.replace(/[^0-9]/g, '') || 0), look: !d.querySelector('.rh-look').hidden, end: end.hidden ? '' : end.innerText.replace(/\\s+/g, ' ') }; }"""
        def reh_open(size, touch, block):
            ctx = b.new_context(viewport=size, has_touch=touch, is_mobile=touch); ctx.add_init_script(SPEECH)
            ctx.add_init_script("window.__sent = []; navigator.share = function (d) { window.__sent.push(d); return Promise.resolve(); };")
            pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.clock.install()
            if block: pg.route(re.compile(r"openfreemap\.org"), lambda r: r.abort())
            pg.goto(f"{base}/", wait_until="load"); pg.clock.run_for(700)
            hidden = not asks or not pg.locator("#scene .feel").is_visible()
            pg.evaluate("document.querySelector('#scene .plate[data-r=short]') && document.querySelector('#scene .plate[data-r=short]').click()"); pg.clock.run_for(4000)
            pg.evaluate("[...document.querySelectorAll('.feel')].find(e => e.offsetParent).click()"); t0 = time.time()
            while time.time() - t0 < 25 and not pg.evaluate(REH)["model"]:
                pg.clock.run_for(100); time.sleep(0.05)
            return ctx, pg, hidden
        go_ = lambda pg, ms: [pg.clock.run_for(100) for _ in range(max(1, round(ms / 100)))]
        ctx, pg, hidden = reh_open({"width": 390, "height": 844}, True, True); start = pg.evaluate(REH); got = {}
        for name, arg in (("보통", [9, 1.9, 2.6, False]), ("느리게", [9, 1.4, 1.6, False]), ("빠르게", [9, 2.4, 3.5, False]), ("중력이 섞인 값만 주는 기기", [9, 1.8, 2.2, True]), ("가만히 들고 있기", [9, 1.8, 0.2, False])):
            pg.evaluate("document.querySelector('.rh-pick [data-r=short]').click()"); go_(pg, 200); pg.evaluate(STEPS, arg); go_(pg, 2500); got[name] = pg.evaluate(REH)["steps"]
        idle_n = got.pop("가만히 들고 있기"); one = 5 / road["step"]      # 제자리 한 걸음 = 길 위의 5m
        check("집에서 먼저 걸어 보기: 제자리 걸음을 센다", hidden and start["open"] and start["model"] == "길만" and "길만 그립니다" in start["sub"] and all(abs(v - 9 * one) <= one for v in got.values()) and idle_n == 0,
              f"묻는 동안에는 단추가 없음 · 지도를 막으면 ‘{start['sub']}’ · 제자리에서 9걸음: " + ", ".join(f"{k} {v}걸음" for k, v in got.items()) + f" · 가만히 들고 있으면 {idle_n}걸음")
        # 신호 없는 횡단보도 앞: 더 걸어도 그 자리. 오른쪽부터 보면 넘어가지 않고, 왼쪽 → (차가 멈춤) → 오른쪽을 봐야 건넌다
        if road["short"]["x"]:
            pg.evaluate("document.querySelector('.rh-pick [data-r=short]').click()"); pg.evaluate(FACE, 0); go_(pg, 200)
            for _ in range(12):
                pg.evaluate(STEPS, [9, 1.9, 2.6, False]); go_(pg, 1500)
                if pg.evaluate(REH)["look"]: break
            h0 = pg.evaluate(REH); pg.evaluate(STEPS, [9, 1.9, 2.6, False]); go_(pg, 1500); h1 = pg.evaluate(REH)
            pg.evaluate(FACE, -45); go_(pg, 3000); wrong = pg.evaluate(REH); pg.evaluate(FACE, 0); go_(pg, 600)
            pg.evaluate(FACE, 45); go_(pg, 400); coming = pg.evaluate(REH); go_(pg, 3200); left = pg.evaluate(REH); pg.evaluate(FACE, -45); go_(pg, 3200); right = pg.evaluate(REH)
            pg.evaluate(FACE, 0); go_(pg, 400); pg.evaluate(STEPS, [9, 1.9, 2.6, False]); go_(pg, 2500); over = pg.evaluate(REH)
            check("집에서 먼저 걸어 보기: 횡단보도에서 멈추고 살핀다", h0["look"] and h0["now"].startswith("멈춤") and h1["look"] and h1["now"] == h0["now"] and wrong["now"] == h0["now"] and "오른쪽을 보세요" in left["now"]
                  and "손을 들고 건너세요" in right["now"] and not right["look"] and over["steps"] > one,
                  f"횡단보도 앞 ‘{h0['now']}’ → 더 걸어도 ‘{h1['now']}’ → 오른쪽부터 보면 ‘{wrong['now']}’ 그대로 → 왼쪽을 보면 ‘{coming['now']}’, ‘{left['now']}’ → 오른쪽을 보면 ‘{right['now']}’ → 걸으면 {over['steps']}걸음 자리로")
        pg.evaluate("document.querySelector('.reh [data-auto]').click()"); t = 0
        while t < 400 and not pg.evaluate(REH)["end"]:
            go_(pg, 1000); t += 1
        fin = pg.evaluate(REH); sent = ""
        if pg.locator(".rh-end [data-send]").count(): pg.evaluate("document.querySelector('.rh-end [data-send]').click()"); sent = (pg.evaluate("window.__sent") or [{}])[0].get("text", "")
        pg.evaluate("(document.querySelector('.rh-end [data-r]') || document.querySelector('.rh-pick [data-r]')).click()"); go_(pg, 300); again = pg.evaluate(REH); pg.evaluate("document.querySelector('.rh-x').click()"); go_(pg, 100)
        shut = pg.evaluate("!document.querySelector('.reh').open && document.activeElement.classList.contains('feel')"); ctx.close()
        check("집에서 먼저 걸어 보기: 끝까지 걸으면", "최단경로" in fin["end"] and f"{road['short']['l3']}m" in fin["end"] and (not road.get("safe") or ("안전경로로 걸어 보기" in fin["end"] and "안전경로입니다" in again["sub"])) and W["school"] in sent and shut,
              f"저절로 걷기 {t}초(화면의 시계) → ‘{fin['end']}’ · 보내는 글 ‘{sent}’ · 닫으면 누른 단추로 돌아감")
        ctx, pg, _ = reh_open({"width": 1440, "height": 900}, False, False); w0 = pg.evaluate(REH)
        for _ in range(5): pg.keyboard.press("Space"); go_(pg, 300)
        go_(pg, 2000); w1 = pg.evaluate(REH)
        for _ in range(60):
            if pg.evaluate(REH)["look"]: break
            pg.keyboard.press("Space"); go_(pg, 300)
        w2 = pg.evaluate(REH); pg.keyboard.press("ArrowLeft"); go_(pg, 3500); w3 = pg.evaluate(REH); pg.keyboard.press("ArrowRight"); go_(pg, 3500); w4 = pg.evaluate(REH); ctx.close()
        check("집에서 먼저 걸어 보기: 넓은 화면에서는 글쇠로", "스페이스바" in w0["now"] and abs(w1["steps"] - 5 * one) <= 1 and (not road["short"]["x"] or (w2["look"] and "오른쪽을 보세요" in w3["now"] and "손을 들고" in w4["now"])),
              f"‘{w0['now']}’ · 스페이스바 5번 {w1['steps']}걸음 · 횡단보도 앞 ‘{w2['now']}’ → ← ‘{w3['now']}’ → → ‘{w4['now']}’ · 지도: {w0['model']}")
        # ---- 3-4. 학원 화면: 학교마다 같은 그림이 있다. 가장 가까운 학교의 길만 펼쳐져 있고, 주소의 #s-학교 로 들어오면 그 길이 펼쳐지며, 펼친 그림에서 화면을 내리면 아이가 걷는다
        many = next(((q, len(q["routes"])) for q in routes_all if len(q["routes"]) >= 2 and any("safe" in r for r in q["routes"][1:])), None)
        if many:
            q, n = many; far = next(r for r in q["routes"][1:] if "safe" in r)["school"]
            slug = json.load(open(dist / f"data/p/{q['pid']}.json", encoding="utf-8"))["url"].rstrip("/").rsplit("/", 1)[1]
            ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True); ctx.add_init_script(SPEECH)
            pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"{base}/e/{slug}/", wait_until="load"); pg.wait_for_timeout(500)
            opened = pg.evaluate("[...document.querySelectorAll('details.walk')].map(d => d.open)")
            pg.goto(f"{base}/e/{slug}/#s-{far}", wait_until="load"); pg.wait_for_timeout(600)
            sel = f"#s-{far} .scene"
            unfolded = pg.evaluate(f"document.getElementById('s-{far}').open"); k0 = pg.evaluate(SCENE, sel)
            R2 = json.loads(pg.get_attribute(sel, "data-road"))
            pg.evaluate(TO, [sel, R2["short"]["len"] * 0.6]); pg.wait_for_timeout(400); k1 = pg.evaluate(SCENE, sel)
            line = pg.inner_text(f"#s-{far} summary .vl")
            check("학원 화면의 길바닥 그림", len(opened) == n and opened[0] and not any(opened[1:]) and unfolded and k1["top"] > k0["top"] + 5 and k1["kind"] != "idle" and ("더 걸으면" in line or "같은 거리로" in line),
                  f"학교 {n}곳의 길 가운데 처음에는 첫 길만 펼침 → 주소 #s-{far} 로 열면 그 길이 펼쳐짐: ‘{line}’ · 화면을 내리면 아이 자리 {k0['top']}% → {k1['top']}%, 안내판 ‘{k1['now']}’")
            ctx.close()
        # ---- 3-5. 신호 없는 횡단보도 앞 알림: 붉은 구간 밖에 신호 없는 횡단보도가 있는 길을 골라, 같이 걷기 화면의 미리 보기로 끝까지 따라간다
        xr = next(((q, r) for q in routes_all for r in q["routes"] if 150 <= r["short"]["len"] <= 450 and not r.get("round")
                   and any(not x[2] and x[1] <= 30 and x[0] > 40 and not any(lv3(r, x[0] - 20, x[0] + x[1])) for x in r.get("shortX", []))), None)
        if xr:
            q, r = xr
            ctx = b.new_context(viewport={"width": 390, "height": 844}); ctx.add_init_script(SPEECH)
            pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"{base}/go/?p={q['pid']}&s={r['school']}"); pg.wait_for_selector("#goDemo:not([disabled])", timeout=20000)
            pg.click("#goDemo"); seen = []
            limit = time.time() + max(120, 4 * r["short"]["len"] / 9.6)
            while time.time() < limit:
                g = pg.evaluate(BOARD)
                if not seen or seen[-1][0] != g["kind"]:
                    seen.append((g["kind"], g["now"]))
                if g["kind"] == "done":
                    break
                pg.wait_for_timeout(100)
            said = pg.evaluate("window.__said")
            check("신호 없는 횡단보도 앞 알림", any(k == "cross" for k, _ in seen) and any("신호 없는 횡단보도입니다" in t for t in said) and seen[-1][0] == "done",
                  f"{r['schoolName']} → {q['name']}({r['short']['len']}m, 신호 없는 횡단보도 {r['short']['unsig']}번): {' → '.join(k for k, _ in seen)} · 안내판 ‘{next((t for k, t in seen if k == 'cross'), '')}’ · 읽은 문장 ‘{next((t for t in said if '횡단보도' in t), '')}’")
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
        others = ["/", "/about/", "/spots/", "/r/", "/c/"] + [u[len(a.base):] for u in re.findall(r'href="([^"#]*/s/[^"#]+/)"', home)[:1]] \
            + [u[len(a.base):].split("#")[0] for u in re.findall(r'data-url="([^"]+)"', home)[:1]]
        for u in others:
            pg.goto(base + u, wait_until="load"); pg.wait_for_timeout(500)
        ctx.close()
        check("스크립트 오류", not errs, f"{len(errs)}건 (같이 걷기와 다른 화면 {len(others)}곳)")
        if a.shot:      # 첫 화면의 길바닥 그림 윗부분(정문, 길바닥 글자, 갈림길, 첫 붉은 구간): 화면에 그려진 그대로 두 배 크기로
            ctx = b.new_context(viewport={"width": 390, "height": 1500}, device_scale_factor=2, locale="ko-KR"); pg = ctx.new_page()
            pg.goto(f"{base}/", wait_until="load"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(600)
            if pg.evaluate("document.getElementById('scene').classList.contains('ask')"):      # 먼저 묻는 주: 물음은 공유 그림에 크게 따로 적으므로(site/share_image.py) 길바닥 글자는 빼고 찍는다
                pg.add_style_tag(content="#scene .say{visibility:hidden}")
            box = pg.locator("#scene .sheet").bounding_box()
            pathlib.Path(a.shot).parent.mkdir(parents=True, exist_ok=True)
            pg.screenshot(path=a.shot, clip={"x": box["x"] - 14, "y": box["y"], "width": box["width"] + 14, "height": min(box["height"], 540)})      # 왼쪽 14px: 눈금의 걸음 수가 그림 밖으로 조금 나온다
            ctx.close()
            # 모형 위의 두 길: 넓은 화면의 왼쪽 지도(1200×630)를 글과 단추 없이 찍는다. 바깥에서 지도 타일을 받지 못하면 찍지 않고, 공유 그림은 길바닥 그림으로 만든다
            stage = pathlib.Path(a.shot).with_name("_stage.png"); stage.unlink(missing_ok=True)
            try:
                b3 = p.chromium.launch(executable_path=chrome, args=["--no-sandbox", "--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--enable-webgl"])
                ctx = b3.new_context(viewport={"width": 1700, "height": 700}, locale="ko-KR", reduced_motion="reduce"); pg = ctx.new_page()
                pg.goto(f"{base}/", wait_until="load"); pg.wait_for_selector(".loc.on:not(.opening)", timeout=45000)
                pg.add_style_tag(content=".lead>.pitch,.lead>.find,.lead .why,.lead .lgd,.lead .loc .src,.maplibregl-ctrl,.band{visibility:hidden!important}")
                pg.evaluate("window.scrollTo(0, document.querySelector('.lead').getBoundingClientRect().top + scrollY)"); pg.wait_for_timeout(1500)
                # 글이 놓일 왼쪽을 비우고 두 길을 오른쪽에 크게 담는다
                pg.evaluate("""() => { const d = JSON.parse(document.querySelector('#locdata').textContent), b = new maplibregl.LngLatBounds(); d.short.concat(d.safe || []).forEach(p => b.extend([p[0], p[1]]));
                  HG.map.fitBounds(b, { padding: { left: 640, right: 110, top: 150, bottom: 110 }, pitch: 54, bearing: HG.map.getBearing(), animate: false }); }"""); pg.wait_for_timeout(6000)
                top = pg.locator(".lead").bounding_box()["y"]
                pg.screenshot(path=str(stage), clip={"x": 0, "y": max(0, top) + 30, "width": 1200, "height": 630}); b3.close()
            except Exception as e:
                print("go_check: 모형을 찍지 못했습니다 —", str(e).splitlines()[0])
        b.close()

    out = ["# 같이 걷기(/go/)와 첫 화면의 길바닥 그림 자동 점검", "",
           f"`python tests/go_check.py` 가 {datetime.date.today()} 에 만든 화면(dist/go/)을 Chrome 390×844 에 띄우고, 가짜 위치를 길 위에 놓아 가며 본 결과입니다. 배포 전에 GitHub Actions 에서도 같은 점검이 돕니다(어기면 배포하지 않음). "
           f"본 길: {W['school']} 정문 → {W['name']} (`/go/?p={pid}&s={sid}`), {W['len']}m, 위험 상위 3% 구간 {len(W['runs'])}곳.", "",
           "| 본 것 | 결과 | 값 |", "|---|---|---|"] + rows
    (ROOT / "docs/go-report.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"go_check: {len(rows) - bad}/{len(rows)} 통과 → docs/go-report.md")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
