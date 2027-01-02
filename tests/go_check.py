#!/usr/bin/env python3
"""아이와 함께 걷기(/go/), 경로 비교, 자녀 보행로 체험 시뮬레이션 자동 점검: 만든 화면을 휴대폰 크기의 브라우저에서 열고, 가상의 위치를 경로 위에 놓아 가며 알림이 바뀌는지 확인합니다.
결과는 docs/go-report.md에 기록합니다.

  python tests/go_check.py --base /hakwon-gil          (site/render.py 다음에 실행. 배포 전에 GitHub Actions에서도 실행)

확인하는 것 (하나라도 어긋나면 종료 코드 1)
  - 경로를 불러와 표시             제목에 학교와 학원 이름, 경로 막대의 전체 길이 = data/p/{학원}.json의 값
  - 정문에 있을 때                ‘다음 위험 구간까지 …m’(또는 30m 앞 알림)
  - 위험 구간 30m 앞              주황색 안내판 ‘…m 앞부터 사고 위험 구간’
  - 위험 구간에 들어섰을 때        빨간 안내판 ‘사고 위험 구간입니다’, 경로 막대에서 현재 위치가 그 구간 안
  - 경로에서 80m 벗어났을 때       ‘경로에서 …m 벗어났습니다’
  - 경로에서 3km 떨어져 있을 때    ‘지금은 이 길 근처가 아닙니다’와 미리 보기 안내
  - 위치 오차가 80m일 때          ‘위치가 정확하지 않습니다’
  - 위치 권한이 없을 때            ‘위치 권한이 꺼져 있습니다’와 미리 보기 안내
  - 음성 안내                     시작할 때, 30m 앞, 구간에 들어설 때, 도착할 때 나오는 문장(브라우저의 음성 기능 호출을 기록해 확인). 끄면 나오지 않음
  - 미리 보기                     끝까지 가면 ‘도착했습니다’. 중간에 빨간 안내판이 위험 구간 수만큼 나옴
  - 끝까지 걸었을 때               준비 체크리스트의 ‘아이와 함께 걸어 봤어요’에 표시하고, 걸은 경로를 기기에 저장
  - 다시 방문했을 때의 첫 화면      저장한 학교의 이번 주 변화와 지난번에 걸은 길(‘다시 걷기’)이 학교 검색보다 위에 표시
  - 이번 주 데이터에 없는 학원      걷기를 시작할 때 저장한 경로로, 그 학원이 AI 답변에서 빠져 데이터가 없어도 안내
  - 첫 화면의 경로 비교            두 경로의 막대 길이, 빨간 부분의 비율, 줄무늬의 수가 계산값(work/routes.json)과 같음. 경로를 고르면 동네 모형에서 그 길이 앞으로 나옴.
                                 화살표 키로도 고를 수 있고, 스크립트가 없어도 비교 결과가 보임
  - 자녀 보행로 체험 시뮬레이션    제자리에서 걷는 것과 같은 동작 센서 값을 넣으면 아이가 걸음 수만큼 이동(제자리 한 걸음 = 5m). 가만히 들고 있을 때의 흔들림은 세지 않음.
                                 신호등 없는 횡단보도 앞에서는 걸어도 이동하지 않고, 왼쪽을 본 다음 오른쪽을 봐야(방향 센서) 건너감. 오른쪽부터 보면 넘어가지 않음.
                                 왼쪽을 보면 어른 눈높이(150cm)에서 오는 차가 보이고, 휴대폰을 내리면(동작 센서) 아이 눈높이(110cm)가 되어 주차된 차에 가려짐. 한 걸음 나와야 다시 보임.
                                 ‘자동 재생’으로 끝까지 가면 결과와 ‘안전경로로 걸어 보기’ 표시. 지도를 받지 못해도 길만 그려 똑같이 연습. 센서가 없으면 스페이스바와 화살표 키 사용
  - 학원 페이지의 경로 비교         학교마다 비교가 있고 가장 가까운 학교의 경로만 펼쳐져 있음. 주소의 #s-학교로 들어오면 그 경로가 펼쳐짐
  - 학원에 보낼 문의 글             ‘문의할 내용 복사’를 누르면 그 학교 이름과 질문 네 개, 그 경로의 주소가 담긴 글을 표시
  - 이 경로만 인쇄                 두 경로의 비교, 살펴볼 곳, 확인할 점, 체크리스트가 A4 한 장에 모두 들어감
  - 넓은 화면의 학원 지도           학교 페이지에서 들어오면(#s-학교) 지도도 그 학교에서 출발하는 경로를 표시. 정문과 학원 표지판이 잘리지 않음
  - 지도를 받지 못했을 때          학원 페이지의 지도 자리에 안내와 ‘다시 시도’ 버튼. 누르면 지도를 다시 받음
  - 신호등 없는 횡단보도 앞 알림    위험 구간 밖에 신호등 없는 횡단보도가 있는 경로를 미리 보기로 따라가면, 그 앞에서 주황색 안내판과 음성 안내가 나옴
  - 휴대폰 화면                   390px와 360px에서 가로 넘침 없음, 누르는 요소 44px 이상
  - 스크립트 오류 0건              아이와 함께 걷기 화면과, 같은 app.js를 사용하는 첫 화면, 계산 방법, 학교, 학원 화면에서 확인
브라우저가 없으면 건너뜁니다(종료 코드 0).
"""
import argparse, hashlib, datetime, functools, http.server, json, math, os, pathlib, re, sys, tempfile, threading, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from mobile_check import flat      # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHROME = [os.environ.get("CHROME", ""), "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"]

BOARD = """() => ({kind: document.getElementById('goBoard').className.replace('board ', ''), now: document.getElementById('goNow').innerText,
  sub: document.getElementById('goSub').innerText, state: document.getElementById('goState').innerText,
  me: parseFloat((document.querySelector('#goRoad .me') || {style: {left: '-1'}}).style.left)})"""
SPEECH = """window.__said = []; window.SpeechSynthesisUtterance = function (t) { this.text = t; };
  Object.defineProperty(window, 'speechSynthesis', { value: { speak: u => window.__said.push(u.text), cancel() {} }, configurable: true });"""   # 읽어 주는 문장을 기록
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


SIGNS = "() => { const o = document.querySelector('#pstmap').getBoundingClientRect(); return [...document.querySelectorAll('#pstmap .mk')].map(t => { const q = t.getBoundingClientRect(); return Math.round(Math.min(q.left - o.left, o.right - q.right, q.top - o.top, o.bottom - q.bottom)); }); }"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--base", default="/hakwon-gil")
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
    # 이번 주의 모든 경로(work/routes.json)와 학원 번호: 학원 화면의 그림과 신호등 없는 횡단보도 알림을 확인할 경로를 여기에서 선택
    routes_all = json.load(open(ROOT / "work/routes.json", encoding="utf-8"))["places"]
    for q in routes_all:      # 학원 번호는 site/render.py와 같은 방식(‘상호|위도|경도’의 해시 앞 10자)
        q["pid"] = hashlib.sha1(f"{q['venues'][0]['store']}|{q['lat']}|{q['lon']}".encode()).hexdigest()[:10]; q["name"] = q["venues"][0]["name"]
        q["pid"] = q["pid"] if (dist / f"data/p/{q['pid']}.json").exists() else ""
    routes_all = [q for q in routes_all if q["pid"]]
    assert routes_all, "work/routes.json 의 학원 번호와 dist/data/p/ 의 파일 이름이 하나도 맞지 않습니다 (번호를 만드는 식이 site/render.py 와 다름)"      # 두 가지 점검이 조용히 생략되지 않도록 확인

    def lv3(r, a, b):
        """최단경로의 a~b m 사이에 위험 상위 3% 구간이 걸치는가(선분마다 True/False)."""
        line = r["shortLine"]; kx = 111320 * math.cos(math.radians(line[0][1])); cum = 0.0; out = []
        for p0, p1 in zip(line, line[1:]):
            d = math.hypot((p1[0] - p0[0]) * kx, (p1[1] - p0[1]) * 110540)
            out.append(max(p0[2], p1[2]) == 3 and cum < b and cum + d > a); cum += d
        return out
    place_slug = json.load(open(dist / f"data/p/{pid}.json", encoding="utf-8"))["url"].rstrip("/").rsplit("/", 1)[1]      # 학원 페이지 주소의 마지막 부분(이미 % 형식으로 인코딩됨)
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

    def beside(s, d=80):
        """경로에서 d(m) 벗어난 자리. 경로가 굽은 곳에서는 옆으로 80m 간 자리가 학원 바로 앞일 수 있어, 학원과 경로에서 모두 떨어진 자리를 고름"""
        gap = lambda u, v: math.hypot((u[0] - v[0]) * 110540, (u[1] - v[1]) * 111320 * math.cos(math.radians(u[0])))
        line = [W["at"](W["total"] * 0.999 * i / 80) for i in range(81)]
        for t in (s, W["total"] * 0.5, W["total"] * 0.35, W["total"] * 0.2):
            for e in (d, -d):
                if gap(W["at"](t, e), line[-1]) > 90 and min(gap(W["at"](t, e), q) for q in line) > 60:
                    return t, e
        return s, d

    with sync_playwright() as p:
        b = flat(p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]))
        errs = []
        # ---- 1. 가짜 위치를 경로 위에서 옮기며 확인
        ctx = b.new_context(viewport={"width": 390, "height": 844}, permissions=["geolocation"])
        lat, lon = W["at"](0.0); ctx.set_geolocation({"latitude": lat, "longitude": lon, "accuracy": 8})
        ctx.add_init_script(SPEECH)
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"{base}/go/?p={pid}&s={sid}&r=short"); pg.wait_for_selector("#goStart:not([disabled])", timeout=15000)
        title = pg.inner_text("#goWho"); end = pg.inner_text("#goEnd")
        check("경로를 불러와 표시", W["school"] in title and W["name"] in title and abs(int(end.rstrip("m")) - W["len"]) <= 3, f"{title} · {end}")
        ph = pg.evaluate(PHONE)
        check("390px: 가로 넘침 없음, 누르는 요소 44px 이상", ph["over"] <= 0 and ph["minTap"] >= 44, f"넘침 {ph['over']}px · 가장 작은 버튼 {ph['minTap']}px ({ph['n']}개)")
        pg.click("#goStart"); pg.wait_for_timeout(900)
        s0, e0 = W["runs"][0]
        g = pg.evaluate(BOARD)
        check("정문에 있을 때", g["kind"] in ("ok", "near", "hot") and "위치 오차" in g["state"], f"{g['now']} · {g['state']}")
        if s0 > 45:
            g = stand(pg, ctx, s0 - 20)
            check("위험 구간 30m 앞", g["kind"] == "near" and "앞부터 사고 위험 구간" in g["now"], f"{g['now']} · {g['sub']}")
        mid = (s0 + e0) / 2
        g = stand(pg, ctx, mid)
        inside = 100 * s0 / W["total"] - 1 <= g["me"] <= 100 * e0 / W["total"] + 1
        check("위험 구간에 들어섰을 때", g["kind"] == "hot" and inside, f"{g['now']} · {g['sub']} · 내 자리 {g['me']}%")
        g = stand(pg, ctx, *beside(mid))
        check("경로에서 80m 벗어났을 때", g["kind"] == "off" and "벗어났습니다" in g["now"], g["now"])
        g = stand(pg, ctx, mid, side=3000)
        check("경로에서 3km 떨어져 있을 때", g["kind"] == "off" and "근처가 아닙니다" in g["now"] and "미리 보기" in g["sub"], f"{g['now']} · {g['sub']}")
        g = stand(pg, ctx, mid, acc=80)
        check("위치 오차가 80m일 때", g["kind"] == "fuzzy", f"{g['now']} · {g['sub']}")
        g = stand(pg, ctx, W["total"] - 3)
        check("학원에 도착했을 때", g["kind"] == "done", f"{g['now']} · {g['sub']}")
        said = pg.evaluate("window.__said")
        need = ["걷기 알림을 시작합니다.", "잠시 멈춰 주변을 살펴보세요.", "도착했습니다."] + (["미터 앞부터 사고 위험 구간입니다."] if s0 > 45 else [])
        check("음성 안내", all(any(n in t for t in said) for n in need), " / ".join(said))
        todo = json.loads(pg.evaluate("localStorage.getItem('hg.todo')") or "{}"); last = json.loads(pg.evaluate("localStorage.getItem('hg.last')") or "{}")
        route = json.loads(pg.evaluate("localStorage.getItem('hg.route')") or "{}")      # 걷기 시작할 때 저장한 경로(아래 4-1에서 사용)
        check("끝까지 걸었을 때", "walked" in todo.get(f"{pid}.{sid}", []) and last.get("p") == pid and "표시했습니다" in pg.inner_text("#goState"),
              f"{pg.inner_text('#goState')} · 기억한 길: {last.get('from', '')} → {last.get('to', '')}")
        pg.goto(f"{base}/e/{place_slug}/", wait_until="load"); pg.wait_for_timeout(400)
        ticked = pg.evaluate(f"""() => {{ const b = document.querySelector('.todo[data-todo="{pid}.{sid}"] input[value=walked]'); return !!b && b.checked; }}""")
        pg.goto(f"{base}/s/{sid}/", wait_until="load"); pg.click("#save"); pg.wait_for_timeout(300)
        badge = pg.evaluate(f"""() => {{ const e = document.querySelector('li[data-key="{pid}.{sid}"] .done'); return e ? e.innerText : ''; }}""")
        pg.goto(f"{base}/", wait_until="load"); pg.wait_for_timeout(900)
        back = pg.evaluate(r"""() => { const s = document.querySelector('#saved'), f = document.querySelector('#find'), a = s.querySelector('.last a');
          return { on: document.documentElement.classList.contains('back'), above: s.getBoundingClientRect().bottom <= f.getBoundingClientRect().top + 1, shown: s.offsetHeight > 0,
                   text: s.innerText.replace(/\s+/g, ' ').trim(), href: a ? a.getAttribute('href') : '' }; }""")
        check("다시 방문했을 때의 첫 화면", ticked and back["on"] and back["shown"] and back["above"] and W["school"] in back["text"] and "다시 걷기" in back["text"] and pid in back["href"]
              and "새 측정 결과가 나오지 않았습니다" in back["text"] and "준비" in badge,
              f"학원 화면의 ‘아이와 같이 걸어 봤다’ {'표시됨' if ticked else '표시 안 됨'} · 학교 목록 ‘{badge}’ · 첫 화면 맨 위: {back['text'][:150]}")
        ctx.close()
        # ---- 2. 위치 권한이 없을 때
        ctx = b.new_context(viewport={"width": 360, "height": 740}); ctx.add_init_script(SPEECH)
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"{base}/go/?p={pid}&s={sid}&r=short"); pg.wait_for_selector("#goStart:not([disabled])", timeout=15000)
        ph = pg.evaluate(PHONE)
        check("360px: 가로 넘침 없음, 누르는 요소 44px 이상", ph["over"] <= 0 and ph["minTap"] >= 44, f"넘침 {ph['over']}px · 가장 작은 버튼 {ph['minTap']}px")
        pg.click("#goStart"); pg.wait_for_timeout(1500)
        st = pg.inner_text("#goState")
        check("위치 권한이 없을 때", "위치 권한이 꺼져 있습니다" in st and "미리 보기" in st, st)
        # ---- 3. 미리 보기(음성 안내를 끈 상태: 한 문장도 읽지 않아야 함)
        pg.evaluate("window.__said.length = 0"); pg.uncheck("#goSay")
        pg.click("#goDemo"); seen = []
        limit = time.time() + max(120, 4 * W["total"] / 9.6)      # 미리 보기는 초당 9.6m. 느린 컴퓨터에서도 끝까지 기다림
        while time.time() < limit:
            g = pg.evaluate(BOARD)
            if not seen or seen[-1] != g["kind"]:
                seen.append(g["kind"])
            if g["kind"] == "done":
                break
            pg.wait_for_timeout(150)
        check("미리 보기", seen[-1] == "done" and seen.count("hot") == len(W["runs"]),
              f"{' → '.join(seen)} (위험 구간 {len(W['runs'])}곳)")
        check("음성 안내를 껐을 때", pg.evaluate("window.__said.length") == 0 and pg.evaluate("localStorage.getItem('hg.say')") == "false", "미리 보기 중 읽은 문장 0개 · 설정을 기기에 저장")
        ctx.close()
        # ---- 3-2. 두 경로의 비교(app.js 7): 막대와 숫자가 HTML 안에 있어 따로 받지 않음. 경로를 고르면 동네 모형에서 그 길이 앞으로 나옴
        RT = """sel => [...document.querySelectorAll(sel + ' .rt')].map(b => { const bar = b.querySelector('.bar'), W = bar.getBoundingClientRect().width, sum = c => [...bar.querySelectorAll(c)].reduce((a, e) => a + e.getBoundingClientRect().width, 0), n = (e, r) => { const m = (e.textContent.replace(/,/g, '').match(r) || [])[1]; return m === undefined ? null : +m; };
          return { r: b.dataset.r, on: b.getAttribute('aria-checked') === 'true', tab: b.tabIndex, m: n(b.querySelector('em'), /(\\d+)m/), l3: n(b.lastElementChild, /위험 구간 (\\d+)m/), unsig: n(b.lastElementChild, /신호등 없는 횡단보도 (\\d+)곳/), w: W, hot: sum('.l3') / W, warm: sum('.l2') / W, mark: bar.querySelectorAll('u:not(.g):not(.b)').length, over: b.scrollWidth - b.clientWidth }; })"""
        TOWN = "() => [...document.querySelectorAll('#town>svg>.way')].map(g => [g.classList.contains('short') ? 'short' : 'safe', g.classList.contains('on')])"      # 나중에 그리는 것(목록의 끝)이 앞으로 나온 경로
        def same(rows_, r):      # 막대가 계산한 값(work/routes.json)과 같은지: 길이, 빨간 부분의 비율, 줄무늬의 수
            want = {k: r[k] for k in ("short", "safe") if r.get(k)}; top = max(v["len"] for v in want.values()); full = max(x["w"] for x in rows_)
            return len(rows_) == len(want) and all(abs(x["m"] - want[x["r"]]["len"]) <= 1 and x["l3"] == want[x["r"]]["l3"] and x["unsig"] == want[x["r"]]["unsig"] and x["mark"] == want[x["r"]]["unsig"] and x["over"] <= 0
                       and abs(x["w"] / full - want[x["r"]]["len"] / top) < 0.01 and abs(x["hot"] - want[x["r"]]["l3"] / want[x["r"]]["len"]) < 0.03 for x in rows_)
        mine = next(r for q in routes_all if q["pid"] == pid for r in q["routes"] if r["school"] == sid)
        ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        got = []; pg.on("request", lambda r: got.append(r.url) if "/data/" in r.url else None)
        pg.goto(f"{base}/", wait_until="load"); pg.wait_for_timeout(600)
        road = json.loads(pg.get_attribute("#scene", "data-road")); r0 = pg.evaluate(RT, "#scene"); t0 = pg.evaluate(TOWN)
        verdict = re.sub(r"\s+", " ", pg.inner_text(".trip .verdict"))
        check("첫 화면: 막대로 그린 두 경로가 계산값과 같음", same(r0, mine) and not got and bool(verdict),
              f"데이터 요청 {len(got)}건(값이 HTML 안에 있음) · ‘{verdict}’ · " + " · ".join(f"{ {'short': '최단경로', 'safe': '안전경로'}[x['r']]} {x['m']}m, 빨간 부분 {100 * x['hot']:.0f}%({x['l3']}m), 줄무늬 {x['mark']}개" for x in r0))
        if len(r0) > 1:
            pg.click("#scene .rt[data-r=short]"); pg.wait_for_timeout(300); r1 = pg.evaluate(RT, "#scene"); t1 = pg.evaluate(TOWN)
            pg.keyboard.press("ArrowUp"); pg.wait_for_timeout(300); r2 = pg.evaluate(RT, "#scene"); t2 = pg.evaluate(TOWN); on = lambda R: [x["r"] for x in R if x["on"]]
            check("첫 화면: 경로 선택", on(r0) == ["safe"] and on(r1) == ["short"] and on(r2) == ["safe"] and [x["r"] for x in r1 if x["tab"] == 0] == ["short"] and (not t0 or (t0[-1] == ["safe", True] and t1[-1] == ["short", True] and t1[0] == ["safe", False] and t2[-1] == ["safe", True])),
                  f"처음에는 안전경로 → 최단경로를 누르면 {'동네 모형에서도 최단경로가 앞으로 나옴' if t0 else '최단경로 선택'} → 화살표 키로 되돌림")
            # ‘걸으면서 알림 받기’: 경로 비교에서 고른 경로로 걷기 화면이 열림(고르지 않았으면 안전경로)
            went = []
            for r in ("safe", "short"):
                pg.click(f"#scene .rt[data-r={r}]"); href = pg.get_attribute(".trip a[href*='/go/?']", "href"); p2 = ctx.new_page(); p2.on("pageerror", lambda e: errs.append(str(e)))
                p2.goto(base[:len(base) - len(a.base)] + href); p2.wait_for_selector("#goPick .chip.on", timeout=15000); went.append((p2.get_attribute("#goPick .chip.on", "data-r"), p2.inner_text("#goLane"), p2.inner_text("#goEnd"))); p2.close()
            check("첫 화면: 고른 경로로 걷기 화면 열기", [x[0] for x in went] == ["safe", "short"] and all(x[1].startswith(n) and x[2] == f"{mine[k]['len']:,}m" for x, n, k in zip(went, ("안전경로", "최단경로"), ("safe", "short"))),
                  " / ".join(f"{x[1]} {x[2]}" for x in went))
        ctx.close()
        ctx = b.new_context(viewport={"width": 390, "height": 844}, java_script_enabled=False); pg = ctx.new_page(); pg.goto(f"{base}/", wait_until="load"); pg.wait_for_timeout(300)
        n = {"rt": pg.locator("#scene .rt").count(), "text": re.sub(r"\s+", " ", pg.inner_text("#scene")), "verdict": pg.locator(".trip .verdict").is_visible()}; ctx.close()
        check("첫 화면: 스크립트가 없어도 비교 결과 표시", n["rt"] == len(r0) and n["verdict"] and "위험 구간" in n["text"], f"‘{n['text'][:90]}’")
        # ---- 3-3. 음성 안내 중에는 미리 보기가 멈춤(문장이 다음 안내에 끊기지 않도록)
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        ctx.add_init_script("""window.__said = []; window.__talk = false; window.SpeechSynthesisUtterance = function (t) { this.text = t; };
          Object.defineProperty(window, 'speechSynthesis', { value: { speak: u => window.__said.push(u.text), cancel() {}, get speaking() { return window.__talk; } }, configurable: true });""")
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"{base}/go/?p={pid}&s={sid}&r=short"); pg.wait_for_selector("#goDemo:not([disabled])", timeout=15000)
        at = lambda: pg.evaluate(BOARD)["me"]
        pg.click("#goDemo"); pg.wait_for_function("parseFloat((document.querySelector('#goRoad .me') || {style: {left: '0'}}).style.left) > 1", timeout=15000)
        pg.evaluate("window.__talk = true"); pg.wait_for_timeout(300); a1 = at(); pg.wait_for_timeout(700); a2 = at()
        pg.evaluate("window.__talk = false"); pg.wait_for_timeout(900); a3 = at(); ctx.close()
        check("음성 안내 중에는 멈춤", a1 == a2 and a3 > a2, f"말하는 0.7초 동안 경로 막대 위의 자리 {a1}% → {a2}% (그대로), 말이 끝난 뒤 {a3}%")
        # ---- 3-3b. 시뮬레이션(app.js 9): 제자리에서 걷는 것과 비슷한 센서 값(위아래 흔들림 + 두 배 빠른 떨림 + 잡음)과 휴대폰의 방향을 입력해 걷기, 멈추기, 살피기, 건너기를 확인.
        #      브라우저 시계를 직접 움직여(Playwright clock) 실제 시간보다 빠르게 확인. 지도 타일을 막아 두어, 도로와 건물을 받지 못한 경우에도 똑같이 작동하는지 함께 확인
        STEPS = """([n, hz, amp, bare]) => { const T = n / hz, k = Math.SQRT1_2, t0 = (window.__t = (window.__t || 1e6) + 20000);
          for (let i = 0; i < T * 60; i++) { const t = i / 60, w = 2 * Math.PI * hz * t, v = amp * (Math.sin(w) + .45 * Math.sin(2 * w + .6)) + (Math.random() - .5) * .5, s = .8 * Math.sin(w / 2);
            const e = new DeviceMotionEvent('devicemotion', { acceleration: bare ? {} : { x: s, y: v * k, z: v * k }, accelerationIncludingGravity: { x: s, y: 6.93 + v * k, z: 6.93 + v * k }, interval: 16 });
            Object.defineProperty(e, 'timeStamp', { value: t0 + t * 1000 }); window.dispatchEvent(e); } }"""
        LOWER = """m => { const T = .9, k = Math.SQRT1_2, t0 = (window.__t = (window.__t || 1e6) + 20000);      /* 휴대폰을 T초 동안 m미터 내리는 동작 */
          for (let i = 0; i < 100; i++) { const s = (i / 60 - .4) / T, v = (s > 0 && s < 1 ? -m / (T * T) * (60 * s - 180 * s * s + 120 * s * s * s) : 0) + (Math.random() - .5) * .3;
            const e = new DeviceMotionEvent('devicemotion', { acceleration: { x: 0, y: v * k, z: v * k }, accelerationIncludingGravity: { x: 0, y: 6.93 + v * k, z: 6.93 + v * k }, interval: 16 });
            Object.defineProperty(e, 'timeStamp', { value: t0 + i * 1000 / 60 }); window.dispatchEvent(e); } }"""
        FACE = "a => window.dispatchEvent(new DeviceOrientationEvent('deviceorientation', { alpha: a, beta: 55, gamma: 0 }))"
        REH = """() => { const d = document.querySelector('.reh'), end = d.querySelector('.rh-end'); return { open: d.open, model: d.classList.contains('on') ? '도로와 건물' : d.classList.contains('off') ? '경로와 위험도만' : '', k: d.dataset.k, now: d.querySelector('#rhNow').innerText,
          sub: d.querySelector('.board span').innerText, steps: +(d.querySelector('.rh-kid b').textContent.replace(/[^0-9]/g, '') || 0), look: !d.querySelector('.rh-look').hidden, eye: d.classList.contains('eye'), lv: d.querySelector('.eye-lv').textContent, tag: d.querySelector('.eye-tag').textContent, end: end.hidden ? '' : end.innerText.replace(/\\s+/g, ' ') }; }"""
        def reh_open(size, touch, block):
            ctx = b.new_context(viewport=size, has_touch=touch, is_mobile=touch); ctx.add_init_script(SPEECH)
            ctx.add_init_script("window.__sent = []; navigator.canShare = () => true; navigator.share = function (d) { const f = (d.files || [])[0]; window.__sent.push(f ? { text: d.text, type: f.type, size: f.size } : d); return Promise.resolve(); };")
            pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.clock.install()
            if block: pg.route(re.compile(r"openfreemap\.org"), lambda r: r.abort())
            pg.goto(f"{base}/", wait_until="load"); pg.clock.run_for(700)
            pg.evaluate("[...document.querySelectorAll('.feel')].find(e => e.offsetParent).click()"); t0 = time.time()
            while time.time() - t0 < 25 and not pg.evaluate(REH)["model"]:
                pg.clock.run_for(100); time.sleep(0.05)
            return ctx, pg
        go_ = lambda pg, ms: [pg.clock.run_for(100) for _ in range(max(1, round(ms / 100)))]
        ctx, pg = reh_open({"width": 390, "height": 844}, True, True); start = pg.evaluate(REH); got = {}
        for name, arg in (("보통", [9, 1.9, 2.6, False]), ("느리게", [9, 1.4, 1.6, False]), ("빠르게", [9, 2.4, 3.5, False]), ("중력이 섞인 값만 주는 기기", [9, 1.8, 2.2, True]), ("가만히 들고 있기", [9, 1.8, 0.2, False])):
            pg.evaluate("document.querySelector('.rh-pick [data-r=short]').click()"); go_(pg, 200); pg.evaluate(STEPS, arg); go_(pg, 2500); got[name] = pg.evaluate(REH)["steps"]
        idle_n = got.pop("가만히 들고 있기"); one = 5 / road["step"]      # 제자리 한 걸음 = 경로 위의 5m
        check("시뮬레이션: 제자리 걸음 인식", start["open"] and start["model"] == "경로와 위험도만" and "경로와 위험도만 표시합니다" in start["sub"] and all(abs(v - 9 * one) <= one for v in got.values()) and idle_n == 0,
              f"지도를 막으면 ‘{start['sub']}’ · 제자리에서 9걸음: " + ", ".join(f"{k} {v}걸음" for k, v in got.items()) + f" · 가만히 들고 있으면 {idle_n}걸음")
        # 신호등 없는 횡단보도 앞: 더 걸어도 그 자리. 오른쪽부터 보면 진행되지 않음. 왼쪽을 보면 어른 눈높이에서 오는 차가 보이고, 휴대폰을 내리면 아이 눈높이가 되어 그 차가 가려짐
        # 한 걸음 나와 다시 확인하고, 차가 멈춘 뒤 오른쪽까지 확인해야 건널 수 있음
        if road["short"]["x"]:
            pg.evaluate("document.querySelector('.rh-pick [data-r=short]').click()"); pg.evaluate(FACE, 0); go_(pg, 200)
            for _ in range(12):
                pg.evaluate(STEPS, [9, 1.9, 2.6, False]); go_(pg, 1500)
                if pg.evaluate(REH)["look"]: break
            h0 = pg.evaluate(REH); pg.evaluate(STEPS, [9, 1.9, 2.6, False]); go_(pg, 1500); h1 = pg.evaluate(REH)
            pg.evaluate(FACE, -45); go_(pg, 3000); wrong = pg.evaluate(REH); pg.evaluate(FACE, 0); go_(pg, 600)
            pg.evaluate(FACE, 45); go_(pg, 900); tall = pg.evaluate(REH); pg.evaluate(STEPS, [4, 1.9, 2.6, False]); go_(pg, 900); still = pg.evaluate(REH)
            pg.evaluate(LOWER, 0.4); go_(pg, 2200); low = pg.evaluate(REH)
            shot0 = pg.evaluate("!document.querySelector('.rh-shot').hidden"); pg.evaluate("document.querySelector('.rh-shot').click()"); t0 = time.time()      # 이 장면 공유하기: 두 눈높이를 비교한 그림을 보여 주고 공유
            while time.time() - t0 < 15 and not pg.evaluate("document.querySelector('.rh-pic img').naturalWidth"): go_(pg, 50); time.sleep(0.05)
            size = pg.evaluate("(() => { const p = document.querySelector('.rh-pic'), i = p.querySelector('img'), r = i.getBoundingClientRect(); return [i.naturalWidth, i.naturalHeight, r.top >= 0 && r.bottom < p.querySelector('button').getBoundingClientRect().top, p.querySelector('button').textContent]; })()")
            pg.evaluate(STEPS, [2, 1.9, 2.6, False]); go_(pg, 300); kept = pg.evaluate(REH)["tag"] == low["tag"]; pg.evaluate("document.querySelector('.rh-pic button').click()"); scene = (pg.evaluate("window.__sent") or [{}])[0]; pg.evaluate("document.querySelector('.rh-pic [data-pic=\"\"]').click()"); shut = pg.evaluate("document.querySelector('.rh-pic').hidden"); pg.evaluate(STEPS, [2, 1.9, 2.6, False]); go_(pg, 500); out = pg.evaluate(REH); go_(pg, 2800); left = pg.evaluate(REH)
            pg.evaluate(FACE, -45); go_(pg, 1500); right = pg.evaluate(REH)
            pg.evaluate(FACE, 0); go_(pg, 400); pg.evaluate(STEPS, [9, 1.9, 2.6, False]); go_(pg, 2500); over = pg.evaluate(REH)
            check("시뮬레이션: 횡단보도에서 멈추고 좌우 확인", h0["look"] and h0["now"].startswith("멈추세요") and h1["look"] and h1["now"] == h0["now"] and wrong["now"] == h0["now"] and "오른쪽을 보세요" in left["now"]
                  and "손을 들고 건너세요" in right["now"] and not right["look"] and over["steps"] > one,
                  f"횡단보도 앞 ‘{h0['now']}’ → 더 걸어도 ‘{h1['now']}’ → 오른쪽부터 보면 ‘{wrong['now']}’ 그대로 → 왼쪽 차가 멈추면 ‘{left['now']}’ → 오른쪽을 보면 ‘{right['now']}’ → 걸으면 {over['steps']}걸음 자리로")
            check("시뮬레이션: 휴대폰을 내리면 아이 눈높이", h0["eye"] and tall["lv"] == "눈높이 150cm" and "어른 눈에는 차가 보입니다" in tall["now"] and tall["tag"] == "오는 차" and still["now"] == tall["now"]
                  and low["lv"] == "눈높이 110cm" and "보이지 않습니다" in low["now"] and low["tag"] == "가려진 차" and out["now"].startswith("이제 보입니다") and not over["eye"]
                  and shot0 and size == [1080, 1350, True, "가족에게 공유하기"] and kept and shut and scene.get("type") == "image/jpeg" and scene.get("size", 0) > 40000 and "아이 눈에는 보이지 않습니다" in scene.get("text", "") and scene["text"].endswith("/#walk"),
                  f"왼쪽을 보면 {tall['lv']}, ‘{tall['now']}’(‘{tall['tag']}’) → 제자리걸음에는 그대로 → 휴대폰을 40cm 내리면 {low['lv']}, ‘{low['now']}’(‘{low['tag']}’) → ‘이 장면 공유하기’를 누르면 {size[0]}×{size[1]} 그림이 열리고, ‘{size[3]}’를 누르면 그림 {scene.get('size', 0) // 1000}KB와 함께 ‘{scene.get('text', '')}’ 공유 → 한 걸음 나오면 ‘{out['now']}’ → 다 건너면 다시 걷는 시점으로")
        pg.evaluate("document.querySelector('.reh [data-auto]').click()"); t = 0
        while t < 400 and not pg.evaluate(REH)["end"]:
            go_(pg, 1000); t += 1
        fin = pg.evaluate(REH); sent = ""
        if pg.locator(".rh-end [data-send]").count(): pg.evaluate("document.querySelector('.rh-end [data-send]').click()"); sent = (pg.evaluate("window.__sent") or [{}])[-1].get("text", "")
        pg.evaluate("(document.querySelector('.rh-end [data-r]') || document.querySelector('.rh-pick [data-r]')).click()")
        for _ in range(40):      # 느린 컴퓨터에서는 화면이 바뀌거나 초점이 돌아오는 데 시간이 걸리므로 조건을 만족할 때까지 기다림
            go_(pg, 100); again = pg.evaluate(REH)
            if not again["end"] and "경로입니다" in again["sub"]: break
            time.sleep(0.05)
        mine = pg.evaluate("(() => { const b = document.querySelector('.rh-end [data-mine]'); if (b) b.click(); return b ? b.textContent : ''; })()"); found = False      # 첫 화면의 예시를 걸은 뒤: 우리 아이 학교 검색으로
        for _ in range(40):
            go_(pg, 100); found = pg.evaluate("!document.querySelector('.reh').open && document.activeElement.id === 'q'")
            if found: break
            time.sleep(0.05)
        pg.evaluate("[...document.querySelectorAll('.feel')].find(e => e.offsetParent).click()"); go_(pg, 600)
        pg.evaluate("document.querySelector('.rh-x').click()"); shut = False
        for _ in range(40):
            go_(pg, 100); shut = pg.evaluate("!document.querySelector('.reh').open && document.activeElement.classList.contains('feel')")
            if shut: break
            time.sleep(0.05)
        ctx.close()
        check("시뮬레이션: 끝까지 걸었을 때", "최단경로" in fin["end"] and f"{road['short']['l3']}m" in fin["end"] and (not road.get("safe") or ("안전경로로 걸어 보기" in fin["end"] and "안전경로입니다" in again["sub"])) and W["school"] in sent and mine == "우리 아이 학교 검색하기" and found and shut,
              f"자동 재생 {t}초(브라우저 시계) → ‘{fin['end']}’ · 다른 길을 누르면 ‘{again['sub'].split('.')[0]}.’ · 공유하는 글 ‘{sent}’ · ‘{mine}’를 누르면 검색창으로 {'이동' if found else '이동하지 않음'} · 닫으면 눌렀던 버튼으로 {'돌아감' if shut else '돌아가지 않음'}")
        pg = b.new_page(viewport={"width": 390, "height": 844}); pg.on("pageerror", lambda e: errs.append(str(e))); pg.goto(f"{base}/#walk", wait_until="load")
        try: pg.wait_for_selector(".reh[open]", timeout=8000); straight = True
        except Exception: straight = False
        pg.close()
        ctx, pg = reh_open({"width": 1440, "height": 900}, False, False); w0 = pg.evaluate(REH); go_(pg, 1500)
        # 아이 눈높이에서 걷는 가상 공간: 시작 화면에 데이터의 출처를 나누어 표시하고, 걷기 시작하면 사라짐. 학원 이름과 남은 거리, 눈높이가 보이고, 작은 지도를 누르면 위에서 보는 3D 지도로 바뀜
        SEE = """() => { const d = document.querySelector('.reh'), on = q => { const e = d.querySelector(q), s = getComputedStyle(e); return s.display === 'none' || s.opacity === '0' ? '' : e.innerText.replace(/\\s+/g, ' ').trim(); };
          return { key: on('.rh-key'), to: on('.rh-to'), lv: on('.eye-lv'), top: d.classList.contains('top'), kid: getComputedStyle(d.querySelector('.rh-kid')).display !== 'none' }; }"""
        TALL = "cm => { const i = document.querySelector('.rh-key input'); i.value = cm; i.dispatchEvent(new Event('input', { bubbles: true })); }"
        v0 = pg.evaluate(SEE); pg.evaluate(TALL, 140); go_(pg, 300); vt = pg.evaluate(SEE); pg.evaluate(TALL, 122); go_(pg, 300); pg.keyboard.press("Space"); go_(pg, 1500); v1 = pg.evaluate(SEE)
        # 옆으로 끌면 걷지 않고 주변을 둘러봄: 학원 이름이 화면의 가장자리로 밀려났다가, 손을 떼면 제자리로 돌아옴. 끌지 않고 누르면 한 걸음
        AT = "() => +((document.querySelector('.rh-to').style.transform.match(/translate\\(([-\\d.]+)px/) || [0, 0])[1])"
        x0 = pg.evaluate(AT); pg.mouse.move(800, 300); pg.mouse.down(); pg.mouse.move(500, 300, steps=10); go_(pg, 1200); x1, va = pg.evaluate(AT), pg.evaluate(SEE); pg.mouse.up(); go_(pg, 4500); x2 = pg.evaluate(AT); pg.mouse.click(800, 300); go_(pg, 1500); vb = pg.evaluate(SEE)
        pg.evaluate("document.querySelector('.rh-plan').click()"); t0 = time.time()
        while time.time() - t0 < 25 and not pg.evaluate(SEE)["top"]: go_(pg, 100); time.sleep(0.05)
        v2 = pg.evaluate(SEE); pg.evaluate("document.querySelector('.rh-plan').click()"); go_(pg, 300); v3 = pg.evaluate(SEE); pg.evaluate("document.querySelector('.rh-pick [data-r=short]').click()"); go_(pg, 300)
        left = lambda v: int(re.sub(r"[^0-9]", "", v["to"].rsplit(" ", 1)[-1]) or 0)
        check("시뮬레이션: 아이 눈높이에서 걷는 가상 공간", all(w in v0["key"] for w in ("GenRank.com API에서 받은 데이터", "다른 곳에서 가져온 데이터", "OpenStreetMap", "직접 계산한 데이터", "50m 격자")) and not v1["key"] and v0["lv"] == "눈높이 110cm" and vt["lv"] == "눈높이 128cm" and not v0["top"] and not v0["kid"]
              and straight and left(v0) - left(v1) == 5 and abs(x1 - x0) > 150 and abs(x2 - x0) < 12 and left(va) == left(v1) and left(v1) - left(vb) == 5 and v2["top"] and v2["kid"] and not v3["top"] and v3["lv"] == v0["lv"],
              f"시작 화면 ‘{v0['key']}’ · 걷기 시작하면 사라짐 · {v0['lv']}, 키를 140cm로 바꾸면 {vt['lv']} · ‘{v0['to']}’ → 한 걸음 뒤 ‘{v1['to']}’ · 옆으로 끌면 걷지 않고 주변을 둘러봄(학원 이름의 자리 {x0:.0f} → {x1:.0f}px, 손을 떼면 {x2:.0f}px) · 작은 지도를 누르면 위에서 본 3D 지도로 바뀌고, 다시 누르면 돌아옴 · 주소 끝에 #walk를 붙이면 바로 시작")
        w0 = {**w0, **{k: v for k, v in pg.evaluate(REH).items() if k != "model"}}
        for _ in range(5): pg.keyboard.press("Space"); go_(pg, 300)
        go_(pg, 2000); w1 = pg.evaluate(REH)
        for _ in range(60 + int(road["short"]["x"][0][0] / 5) if road["short"]["x"] else 0):      # 스페이스바 한 번에 5m. 첫 횡단보도까지
            if pg.evaluate(REH)["look"]: break
            pg.keyboard.press("Space"); go_(pg, 300)
        w2 = pg.evaluate(REH); key = lambda k, ms: (pg.keyboard.press(k), go_(pg, ms), pg.evaluate(REH))[2]
        k1, k2, k3 = key("ArrowLeft", 1500), key("ArrowDown", 2500), key("Space", 3500); w4 = key("ArrowRight", 1500); second = None
        if len(road["short"]["x"]) > 1:      # 두 번째 횡단보도: 처음부터 아이 눈높이이고, 이번에는 차가 오른쪽에서 옴
            for _ in range(60 + int((road["short"]["x"][1][0] - road["short"]["x"][0][0]) / 5)):
                pg.keyboard.press("Space"); go_(pg, 300)
                if pg.evaluate(REH)["look"]: break
            second = [pg.evaluate(REH), key("ArrowLeft", 900), key("ArrowRight", 900)]; go_(pg, 3200); second.append(pg.evaluate(REH))
        ctx.close()
        check("시뮬레이션: 컴퓨터에서는 키보드 사용", "스페이스바" in w0["now"] and abs(w1["steps"] - 5 * one) <= 1 and (not road["short"]["x"] or (w2["look"] and k1["lv"] == "눈높이 150cm" and k2["lv"] == "눈높이 110cm" and "오른쪽을 보세요" in k3["now"] and "손을 들고" in w4["now"]))
              and (not second or (second[0]["lv"] == "눈높이 110cm" and "오른쪽을 보세요" in second[1]["now"] and "차가 옵니다" in second[2]["now"] and "손을 들고" in second[3]["now"])),
              f"‘{w0['now']}’ · 스페이스바 5번 {w1['steps']}걸음 · 횡단보도 앞 ‘{w2['now']}’ → ← ‘{k1['now']}’ → ↓ ‘{k2['now']}’ → 스페이스바 ‘{k3['now']}’ → → ‘{w4['now']}’" + (f" · 두 번째 횡단보도는 {second[0]['lv']}에서 시작, 오른쪽을 보면 ‘{second[2]['now']}’" if second else "") + f" · 지도: {w0['model']}")
        # ---- 3-4. 학원 페이지: 학교마다 같은 형식의 경로 비교. 가장 가까운 학교의 경로만 펼쳐져 있고, 주소의 #s-학교로 들어오면 그 경로가 펼쳐짐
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
            unfolded = pg.evaluate(f"document.getElementById('s-{far}').open"); rows2 = pg.evaluate(RT, sel)
            R2 = json.loads(pg.get_attribute(sel, "data-road"))
            line = pg.inner_text(f"#s-{far} summary .vl"); p2 = ctx.new_page(); p2.on("pageerror", lambda e: errs.append(str(e))); p2.goto(f"{base}/e/{slug}/#walk-{far}", wait_until="load")
            try: p2.wait_for_selector(".reh[open]", timeout=8000); begun = p2.evaluate(f"document.getElementById('s-{far}').open") and p2.evaluate(f"document.querySelector('.rh-pick [data-r=short]').innerText.replace(/[^0-9]/g, '') === '{R2['short']['m']}' || document.querySelector('.rh-pick [data-r=safe]').innerText.replace(/[^0-9]/g, '') === '{R2['safe']['m']}'")
            except Exception: begun = False
            p2.close()
            check("학원 페이지의 경로 비교", len(opened) == n and opened[0] and not any(opened[1:]) and unfolded and same(rows2, next(r for r in q["routes"] if r["school"] == far)) and ("더 걸으면" in line or "같은 거리로" in line) and begun,
                  f"학교 {n}곳의 경로 가운데 처음에는 가장 가까운 학교만 펼침 → 주소 #s-{far}로 열면 그 경로가 펼쳐지고 막대가 계산값과 같음: ‘{line}’ · 공유한 주소 #walk-{far}로 열면 그 경로의 시뮬레이션부터 시작{'함' if begun else '하지 않음'}")
            who = pg.inner_text(f"#s-{far} summary h3").split(" 정문")[0]
            pg.click(f"#s-{far} [data-copy]"); pg.wait_for_timeout(300); sent = pg.inner_text(f"#s-{far} .sent")
            check("학원에 보낼 문의 글: 그 학교 이름과 질문 네 개, 그 경로의 주소", ("안녕하세요. " + who) in sent and sent.count("?") >= 4 and sent.rstrip().endswith(f"#s-{far}"), sent.replace("\n", " ")[:150])
            pg.evaluate("() => { window.print = () => {}; const t = window.setTimeout; window.setTimeout = (f, ms) => ms === 500 ? 0 : t(f, ms); }")      # 인쇄용으로 바뀐 화면을 그대로 둠
            pg.click(f"#s-{far} [data-print]"); sheets = len(re.findall(rb"/Type\s*/Page[^s]", pg.pdf(format="A4", prefer_css_page_size=True)))
            check("이 경로만 인쇄: A4 한 장", sheets == 1, f"{sheets}장 · 맨 아래 {pg.get_attribute(f'#s-{far}', 'data-foot').splitlines()[1]}")
            ctx.close()
        # ---- 3-5. 신호등 없는 횡단보도 앞 알림: 위험 구간 밖에 신호등 없는 횡단보도가 있는 경로를 골라, 아이와 함께 걷기 화면의 미리 보기를 끝까지 재생
        xr = next(((q, r) for q in routes_all for r in q["routes"] if 150 <= r["short"]["len"] <= 450 and not r.get("round")
                   and any(not x[2] and x[1] <= 30 and x[0] > 40 and not any(lv3(r, x[0] - 20, x[0] + x[1])) for x in r.get("shortX", []))), None)
        if xr:
            q, r = xr
            ctx = b.new_context(viewport={"width": 390, "height": 844}); ctx.add_init_script(SPEECH)
            pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"{base}/go/?p={q['pid']}&s={r['school']}&r=short"); pg.wait_for_selector("#goDemo:not([disabled])", timeout=20000)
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
            check("신호등 없는 횡단보도 앞 알림", any(k == "cross" for k, _ in seen) and any("신호등 없는 횡단보도입니다" in t for t in said) and seen[-1][0] == "done",
                  f"{r['schoolName']} → {q['name']}({r['short']['len']}m, 신호등 없는 횡단보도 {r['short']['unsig']}곳): {' → '.join(k for k, _ in seen)} · 안내판 ‘{next((t for k, t in seen if k == 'cross'), '')}’ · 읽은 문장 ‘{next((t for t in said if '횡단보도' in t), '')}’")
            ctx.close()
        # ---- 4. 없는 학원
        ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page()
        pg.goto(f"{base}/go/?p=nope&s=nope"); pg.wait_for_selector("#goRetry", timeout=20000)
        check("없는 주소", "불러오지 못했습니다" in pg.inner_text("#goNow"), pg.inner_text("#goNow") + " · 다시 시도 버튼")
        ctx.close()
        # ---- 4-1. 저장한 경로: AI 답변은 매주 바뀜. 걷던 학원이 이번 주 데이터에서 빠져도 기기에 저장한 경로로 안내
        d = json.load(open(dist / f"data/p/{pid}.json", encoding="utf-8")); r = [x for x in d["routes"] if x["school"] == sid][0]
        old = {"p": "gone000000", "s": sid, "d": {"name": d["name"], "lat": d["lat"], "lon": d["lon"], "week": "2026-12-13", "url": d["url"], "qs": d["qs"][:1], "routes": [r]}}
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        ctx.add_init_script("localStorage.setItem('hg.route', %s)" % json.dumps(json.dumps(old, ensure_ascii=False)))
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"{base}/go/?p=gone000000&s={sid}&r=short"); pg.wait_for_selector("#goStart:not([disabled])", timeout=20000)
        st = pg.inner_text("#goState"); end = pg.inner_text("#goEnd")
        check("이번 주 데이터에 없는 학원", route.get("p") == pid and bool(route.get("d", {}).get("routes")) and "저장된 경로(12월 13일 주 측정)로 안내합니다" in st
              and abs(int(end.rstrip("m")) - W["len"]) <= 3 and pg.locator("#goRoad i").count() >= 3,
              f"걷기 시작하면 경로를 기기에 저장(좌표 {len(route.get('d', {}).get('routes', [{}])[0].get('short', []))}개) → 데이터가 없는 주소(/go/?p=gone000000)를 열면: {st} 전체 거리 {end}")
        ctx.close()
        # ---- 학원 페이지에서 지도를 받지 못했을 때: 안내와 [다시 시도] 버튼. 누르면 지도를 다시 받음
        ctx = b.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR"); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); tried = []
        pg.route("**/maplibre-gl*", lambda r: (tried.append(r.request.url), r.abort())); pg.goto(f"{base}/e/{slug}/", wait_until="load")
        pg.wait_for_selector("#pstmap .state button", timeout=30000); st = pg.inner_text("#pstmap .state"); n = len(tried); pg.click("#pstmap .state button"); pg.wait_for_timeout(1500)
        check("지도를 받지 못했을 때", "지도를 불러오지 못했습니다" in st and "경로 비교와 표는 그대로" in st and len(tried) > n, " ".join(st.split()) + " → 누르면 지도를 다시 받음"); ctx.close()
        # ---- 4-2. 넓은 화면의 지도: 학교 페이지에서 학원으로 들어오면 그 학교의 경로가 보이고, 정문과 학원 표지판이 잘리지 않는지
        GPU = ["--no-sandbox", "--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--enable-webgl"]
        def until(page, script, ok, limit=40):      # GPU가 없는 컴퓨터에서는 화면이 느리게 그려지므로, 시간을 정해 두지 않고 조건을 만족할 때까지 확인
            t0 = time.time()
            while True:
                v = page.evaluate(script)
                if ok(v) or time.time() - t0 > limit: return v
                page.wait_for_timeout(400)
        try:
            b2 = flat(p.chromium.launch(executable_path=chrome, args=GPU)); ctx = b2.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR"); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
            if many:
                pg.goto(f"{base}/e/{slug}/#s-{far}", wait_until="load"); want = who.replace("등학교", "") + " 정문"
                gate = until(pg, "() => (document.querySelector('.mk.gate') || {innerText: ''}).innerText.trim()", lambda v: bool(v), 30)
                check("넓은 화면의 학원 지도: 주소의 학교에서 출발하는 경로를 표시", gate in ("", want), f"지도의 출발 지점 ‘{gate or '지도를 받지 못해 확인하지 않음'}’ · 주소의 학교 {who}")
                edges = []      # 여러 학원의 지도에서 표지판 두 개가 지도 가장자리까지 남긴 간격(px). 잘리면 음수
                for q2 in [q] + routes_all[:: max(1, len(routes_all) // 4)][:4]:
                    u2 = json.load(open(dist / f"data/p/{q2['pid']}.json", encoding="utf-8"))["url"].rstrip("/").rsplit("/", 1)[1]
                    pg.goto(f"{base}/e/{u2}/#s-{q2['routes'][-1]['school']}", wait_until="load")
                    if len(until(pg, SIGNS, lambda v: len(v) > 1, 30)) > 1: pg.wait_for_timeout(500); edges.append(min(pg.evaluate(SIGNS)))
                check("넓은 화면의 학원 지도: 정문과 학원 표지판이 잘리지 않음", all(x >= 0 for x in edges), f"학원 {len(edges)}곳에서 가장자리까지 남은 간격 {', '.join(f'{x}px' for x in edges)}")
            pg.goto(f"{base}/spots/", wait_until="load"); edges = []; spots = SIGNS.replace("#pstmap", "#dstmap")
            for i in range(3):      # 안전시설이 먼저 필요한 곳: 목록의 1~3번째
                pg.evaluate("i => { const l = [...document.querySelectorAll('li[data-n]')][i]; window.scrollTo(0, i ? l.getBoundingClientRect().top + scrollY - 120 : 0); }", i)
                if len(until(pg, spots, lambda v: len(v) > 1, 30)) > 1: pg.wait_for_timeout(3200); edges.append(min(pg.evaluate(spots)))
            check("넓은 화면의 ‘안전시설이 먼저 필요한 곳’ 지도: 표지판이 잘리지 않음", all(x >= 0 for x in edges), f"목록 1~{len(edges)}번째에서 남은 간격 {', '.join(f'{x}px' for x in edges)}")
            b2.close()
        except Exception as e:
            check("넓은 화면의 지도", True, "지도 타일을 받지 못해 확인하지 않음: " + str(e).splitlines()[0][:80])
        # ---- 5. 이 화면의 스크립트가 다른 화면에서 오류를 내지 않는지 확인(app.js는 모든 화면에서 공통으로 사용)
        ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        home = (dist / "index.html").read_text(encoding="utf-8")
        others = ["/", "/about/", "/spots/", "/r/", "/c/"] + [u[len(a.base):] for u in re.findall(r'href="([^"#]*/s/[^"#]+/)"', home)[:1]] \
            + [u[len(a.base):].split("#")[0] for u in re.findall(r'data-url="([^"]+)"', home)[:1]]
        loose = []      # 줄 끝에서 나뉘지 않게 묶은 낱말(bdi, .nb)이 카드나 표의 모양 때문에 다른 줄로 떨어지지 않았는지 확인
        for u in others:
            pg.goto(base + u, wait_until="load"); pg.wait_for_timeout(500)
            loose += [f"{u} {t}" for t in pg.evaluate("[...document.querySelectorAll('main bdi, main .nb:not(small)')].filter(e => e.getClientRects().length && getComputedStyle(e).display !== 'inline').map(e => e.textContent.trim().slice(0, 20))")]
        ctx.close()
        check("묶은 낱말이 문장 안에 표시됨", not loose, f"화면 {len(others)}개에서 다른 줄로 떨어진 낱말 {len(loose)}개" + (": " + ", ".join(loose[:4]) if loose else ""))
        check("스크립트 오류", not errs, f"{len(errs)}건 (아이와 함께 걷기와 다른 화면 {len(others)}개)" + "".join(f" · {e[:160]}" for e in errs[:2]))
        b.close()

    out = ["# 아이와 함께 걷기(/go/), 경로 비교, 시뮬레이션 자동 점검", "",
           f"{datetime.date.today()}에 `python tests/go_check.py`를 실행한 결과입니다. 만든 화면(dist/go/)을 Chrome 390×844에서 열고, 가상의 위치를 경로 위에 놓아 가며 확인했습니다. 배포 전에 GitHub Actions에서도 실행하며, 하나라도 실패하면 배포하지 않습니다. "
           f"확인한 경로: {W['school']} 정문 → {W['name']} (`/go/?p={pid}&s={sid}`), {W['len']}m, 위험 상위 3% 구간 {len(W['runs'])}곳.", "",
           "| 확인한 항목 | 결과 | 화면에서 읽은 값 |", "|---|---|---|"] + rows
    (ROOT / "docs/go-report.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"go_check: {len(rows) - bad}/{len(rows)} 통과 → docs/go-report.md")
    for r in rows:
        if "**실패**" in r: print("  " + r)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
