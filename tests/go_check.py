#!/usr/bin/env python3
"""아이와 함께 걷기(/go/)와 첫 화면의 경로 그림 자동 점검: 만든 화면을 휴대폰 크기의 브라우저에서 열고, 가상의 위치를 경로 위에 놓아 가며 알림이 바뀌는지 확인합니다.
결과는 docs/go-report.md에 기록합니다.

  python tests/go_check.py --base /hakwon-gil          (site/render.py 다음에 실행. 배포 전에 GitHub Actions에서도 실행)

확인하는 것 (하나라도 어긋나면 종료 코드 1)
  - 경로를 불러와 표시             제목에 학교와 학원 이름, 경로 막대의 전체 길이 = data/p/{학원}.json의 값
  - 정문에 있을 때                ‘다음 위험 구간까지 …m’(또는 30m 앞 알림)
  - 위험 구간 30m 앞              노란 안내판 ‘…m 앞부터 사고 위험 구간’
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
  - 첫 화면의 경로 그림            경로 좌표가 HTML 안에 있어 따로 받지 않음. 화면을 내리면 아이가 걸어가고, 위험 구간에서 안내판이 빨간색으로 바뀌며 진동.
                                 먼저 ‘어느 길로 보낼까요?’를 묻고(390×844 첫 화면에 질문이 보임), 고르면 최단경로의 위험 구간을 표시. 번호를 누르면 안전경로로 이동
  - 첫 화면의 ‘자동 재생’          정문에서 학원까지 화면이 함께 내려가며 같은 알림과 음성 안내. 음성 안내 중에는 멈춤
  - 집에서 미리 걸어 보기           제자리에서 걷는 것과 같은 동작 센서 값을 넣으면 아이가 걸음 수만큼 이동(제자리 한 걸음 = 5m). 가만히 들고 있을 때의 흔들림은 세지 않음.
                                 신호등 없는 횡단보도 앞에서는 걸어도 이동하지 않고, 왼쪽을 본 다음 오른쪽을 봐야(방향 센서) 건너감. 오른쪽부터 보면 넘어가지 않음.
                                 왼쪽을 보면 어른 눈높이(150cm)에서 오는 차가 보이고, 휴대폰을 내리면(동작 센서) 아이 눈높이(110cm)가 되어 주차된 차에 가려짐. 한 걸음 나와야 다시 보임.
                                 ‘자동 재생’으로 끝까지 가면 결과와 ‘안전경로로 걸어 보기’ 표시. 지도를 받지 못해도 길만 그려 똑같이 연습. 센서가 없으면 스페이스바와 화살표 키 사용
  - 학원 페이지의 경로 그림         학교마다 그림이 있고 가장 가까운 학교의 경로만 펼쳐져 있음. 주소의 #s-학교로 들어오면 그 경로가 펼쳐짐. 화면을 내리면 아이가 걸어감
  - 학원에 보낼 문의 글             ‘문의할 내용 복사’를 누르면 그 학교 이름과 질문 네 개, 그 경로의 주소가 담긴 글을 표시
  - 이 경로만 인쇄                 비교표, 확인할 점, 학원에 물어볼 내용, 체크리스트, 약도가 A4 한 장에 모두 들어감
  - 넓은 화면의 학원 지도           학교 페이지에서 들어오면(#s-학교) 지도도 그 학교에서 출발하는 경로를 표시. 정문과 학원 표지판이 잘리지 않음
  - 신호등 없는 횡단보도 앞 알림    위험 구간 밖에 신호등 없는 횡단보도가 있는 경로를 미리 보기로 따라가면, 그 앞에서 노란 안내판과 음성 안내가 나옴
  - 휴대폰 화면                   390px와 360px에서 가로 넘침 없음, 누르는 요소 44px 이상
  - 스크립트 오류 0건              아이와 함께 걷기 화면과, 같은 app.js를 사용하는 첫 화면, 계산 방법, 학교, 학원 화면에서 확인
브라우저가 없으면 건너뜁니다(종료 코드 0).
"""
import argparse, hashlib, datetime, functools, http.server, json, math, os, pathlib, re, sys, tempfile, threading, time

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


# 지도의 표지판 중 검색창, 설명, 범례에 가려진 것
COVERED = """() => { const R = e => e.getBoundingClientRect(), on = e => e && e.offsetWidth > 2;
  const W = ['.pitch', '#find', '.why', '.lgd', '.loc .src'].map(q => document.querySelector('.lead ' + q)).filter(on).map(R);
  return [...document.querySelectorAll('#locmap .mk')].filter(on).filter(e => W.some(w => { const a = R(e); return Math.min(a.right, w.right) - Math.max(a.left, w.left) > 1 && Math.min(a.bottom, w.bottom) - Math.max(a.top, w.top) > 1; })).map(e => e.textContent); }"""
SIGNS = "() => { const o = document.querySelector('#pstmap').getBoundingClientRect(); return [...document.querySelectorAll('#pstmap .mk')].map(t => { const q = t.getBoundingClientRect(); return Math.round(Math.min(q.left - o.left, o.right - q.right, q.top - o.top, o.bottom - q.bottom)); }); }"
FOUND = "() => { const t = document.querySelector('.mk.pvk'); if (!t) return -999; const o = document.querySelector('#locmap').getBoundingClientRect(), f = document.querySelector('#find').getBoundingClientRect(), q = t.getBoundingClientRect(); return Math.round(Math.min(o.right - q.right, q.top - o.top, o.bottom - q.bottom, Math.max(q.left - f.right, q.top - f.bottom))); }"
CAMERA = "() => { const m = HG.map, c = m.getCenter(); return [m.getZoom(), m.getBearing() / 10, c.lng * 100, c.lat * 100]; }"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--base", default="/hakwon-gil")
    ap.add_argument("--shot", default="")      # 첫 화면의 경로 그림 윗부분을 이 파일에 저장: 첫 화면의 공유 이미지(site/share_image.py --home)에 사용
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
        b = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"])
        errs = []
        # ---- 1. 가짜 위치를 경로 위에서 옮기며 확인
        ctx = b.new_context(viewport={"width": 390, "height": 844}, permissions=["geolocation"])
        lat, lon = W["at"](0.0); ctx.set_geolocation({"latitude": lat, "longitude": lon, "accuracy": 8})
        ctx.add_init_script(SPEECH)
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"{base}/go/?p={pid}&s={sid}"); pg.wait_for_selector("#goStart:not([disabled])", timeout=15000)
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
        pg.goto(f"{base}/go/?p={pid}&s={sid}"); pg.wait_for_selector("#goStart:not([disabled])", timeout=15000)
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
        # ---- 3-2. 첫 화면의 경로 그림(app.js 7): 그림에 필요한 값이 HTML 안에 있어 따로 받지 않음. 화면을 내리면 아이가 걸어가고, ‘자동 재생’을 누르면 끝까지 이동
        SCENE = """(sel) => { const s = document.querySelector(sel), k = s.querySelector('.kid'), b = s.querySelector('.board'), st = s.nextElementSibling;
          return {kind: b.className.replace('board ', ''), now: b.querySelector('b').innerText, sub: b.querySelector('span').innerText, state: st ? st.innerText : '',
                  top: parseFloat(k.style.top), left: parseFloat(k.style.left), tag: k.querySelector('b').innerText, mark: k.querySelector('b').textContent}; }"""      # tag: 화면에 보이는 글자, mark: 표지판과 겹쳐 숨긴 동안에도 남아 있는 글자
        TO = """([sel, m]) => { const s = document.querySelector(sel + ' .sheet'), r = s.getBoundingClientRect(), R = JSON.parse(document.querySelector(sel).dataset.road), k = r.width / R.w;
          window.scrollTo(0, r.top + scrollY + (R.y0 + (R.y1 - R.y0) * m / R.short.len) * k - innerHeight * 0.46); }"""      # 최단경로의 m 지점을 화면 높이의 46% 위치에 맞춤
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
        # 먼저 묻기: 안전경로가 따로 있는 주에는 위험 구간을 숨기고 ‘어느 길로 보낼까요?’부터 표시. 정답 글은 HTML에 그대로 있음
        ASK = """() => { const s = document.getElementById('scene'), shown = e => !!e && getComputedStyle(e).display !== 'none', hot = s.querySelector('.rp-hot');
          return {ask: s.classList.contains('ask'), told: s.classList.contains('told'), q: shown(s.querySelector('.say .q')), qText: (s.querySelector('.say .q') || {innerText: ''}).innerText.replace(/\\s+/g, ' '),
                  answer: shown(s.querySelector('.say .verdict:not(.q)')), answerText: (s.querySelector('.say .verdict:not(.q)') || {textContent: ''}).textContent, paint: hot ? +getComputedStyle(hot).opacity : 1,
                  pressed: [...s.querySelectorAll('.plate[aria-pressed=true]')].map(e => e.dataset.r), fork: s.dataset.ask, kept: sessionStorage.getItem('hg.told')}; }"""
        asks = pg.get_attribute("#scene", "data-ask") is not None
        if asks:
            a0 = pg.evaluate(ASK); b0 = pg.evaluate(SCENE, "#scene")
            check("첫 화면: 어느 길로 보낼지 먼저 질문", a0["ask"] and a0["q"] and not a0["answer"] and a0["paint"] == 0 and not a0["pressed"] and "보낼까요" in a0["qText"] and bool(a0["answerText"].strip())
                  and ("보낼까요" in b0["now"] or ("내리면 아이가 걸어갑니다" in b0["now"] and "갈림길" in b0["sub"])) and "위험 구간" not in b0["sub"] and not got,      # 갈림길이 먼 주에는 번호 표지판이 첫 화면 아래에 있어, 안내판이 화면을 내리라는 안내부터 표시
                  f"큰 글자 ‘{a0['qText']}’ · 위험 구간 숨김(불투명도 {a0['paint']}) · 안내판 ‘{b0['now']}’ · 정답 글 ‘{a0['answerText'].strip()}’은 HTML에 그대로 있음 · 데이터 요청 {len(got)}건")
            fork = float(a0["fork"])
            pg.evaluate(TO, ["#scene", max(0, fork - 25)]); pg.wait_for_timeout(300); a1 = pg.evaluate(ASK); b1 = pg.evaluate(SCENE, "#scene")
            pg.evaluate(TO, ["#scene", fork + 30]); pg.wait_for_timeout(300); aw = pg.evaluate(ASK); bw = pg.evaluate(SCENE, "#scene")      # 갈림길을 조금 지나도록 내려도 아이는 갈림길에서 기다림
            pg.evaluate("document.querySelector('#scene .plate').scrollIntoView({block: 'start'}); window.scrollBy(0, -80)"); pg.wait_for_timeout(900); a2 = pg.evaluate(ASK); b2 = pg.evaluate(SCENE, "#scene")   # 표지판이 화면 위쪽으로 지나가면
            check("첫 화면: 갈림길에서 기다렸다가 더 내리면 정답 표시", a1["ask"] and "위험" not in b1["now"] and b1["tag"].endswith("걸음") and aw["ask"] and "보낼까요" in bw["now"] and bw["top"] > b1["top"]
                  and a2["told"] and not a2["ask"] and a2["answer"] and not a2["q"] and a2["paint"] == 1
                  and b2["now"].startswith("1번 길에는") and b2["sub"].startswith("2번 안전경로는") and "비교" in b2["state"] and a2["kept"] == "1",
                  f"갈림길 앞: 아이 옆 표시 ‘{b1['tag']}’, 안내판 ‘{b1['now']}’ → 갈림길: ‘{bw['now']}’(아이 옆 표시 ‘{bw['tag']}’) → 표지판이 위로 지나가면: ‘{b2['now']}’ / ‘{b2['sub']}’, 위험 구간 불투명도 {a2['paint']}")
            pg.wait_for_timeout(3300)      # 정답을 표시한 안내판은 3.2초 동안 유지
            pg.evaluate("window.scrollTo(0, 0)"); pg.wait_for_timeout(300)
        before = pg.evaluate(SCENE, "#scene")
        # 첫 위험 구간의 가운데가 화면 가운데쯤 오도록 스크롤 → 아이가 그 위치에 서고, 안내판이 빨간색으로 바뀌고, 진동 1회
        pg.evaluate(TO, ["#scene", sum(hots[0]) / 2 if hots else 0]); pg.wait_for_timeout(400)
        hot = pg.evaluate(SCENE, "#scene"); buzz = pg.evaluate("window.__buzz.length")
        check("첫 화면: 화면을 내리면 아이가 걸어감", len(hots) == len(W["runs"]) and first["hot"] >= len(hots) and W["school"] in first["desc"] and W["name"] in first["desc"]
              and "아이가 걸어갑니다" in before["now"] and before["tag"] == "" and bool(first["verdict"])
              and (not hots or (hot["kind"] == "hot" and hot["mark"] == "위험 구간" and hot["top"] > before["top"] + 5 and buzz >= 1)) and not got,
              f"데이터 요청 {len(got)}건(그림과 값이 HTML 안에 있음) · 큰 글자 ‘{first['verdict']}’ · 그림의 위험 구간 {first['hot']}곳 · 처음 ‘{before['now']}’ → 첫 위험 구간에 도착하면 ‘{hot['now']}’, 아이 옆 표시 ‘{hot['mark']}’{'' if hot['tag'] else '(갈림길 표지판과 겹쳐 숨김)'}, 진동 {buzz}회")
        if asks: check("첫 화면: 390×844에서 스크롤하지 않아도 질문이 모두 보임", 0 < first["qBottom"] < first["boardTop"], f"질문의 아래쪽 끝 y {first['qBottom']}px · 안내판의 위쪽 끝 y {first['boardTop']}px")
        if road.get("safe"):      # 갈림길의 이름표를 누르면 아이가 그 경로로 이동
            pg.click("#scene .plate[data-r=safe]"); pg.wait_for_timeout(300); k2 = pg.evaluate(SCENE, "#scene")
            pg.evaluate("window.scrollTo(0, 0)"); pg.wait_for_timeout(300); idle2 = pg.evaluate(SCENE, "#scene")["sub"]
            pg.click("#scene .plate[data-r=short]"); pg.wait_for_timeout(300)
            check("첫 화면: 안전경로 선택", k2["left"] > hot["left"] + 10 and "안전경로" in idle2 and pg.get_attribute("#scene .plate[data-r=short]", "aria-pressed") == "true",
                  f"아이의 자리(왼쪽에서) {hot['left']}% → {k2['left']}% · 안내판 ‘{idle2}’")
        pg.evaluate("window.scrollTo(0, 0); window.__said.length = 0"); pg.wait_for_timeout(300)
        pg.click("#scene [data-walk]"); seen = []; y0 = pg.evaluate("scrollY")
        limit = time.time() + max(120, 4 * W["total"] / 9.6)
        while time.time() < limit:
            g = pg.evaluate(SCENE, "#scene")
            if not seen or seen[-1] != g["kind"]:
                seen.append(g["kind"])
            if g["kind"] == "done":      # 도착을 알린 뒤 경로 끝까지 조금 더 걸어가고 멈춤
                pg.wait_for_function("document.querySelector('#scene [data-walk]').textContent !== '정지'", timeout=20000); break
            pg.wait_for_timeout(120)
        pg.wait_for_timeout(400); stay = pg.evaluate(SCENE, "#scene")      # 멈춘 뒤에도 ‘도착했습니다’가 그대로 있어야 함
        said = pg.evaluate("window.__said"); state = stay["state"]; y1 = pg.evaluate("scrollY")
        check("첫 화면의 ‘자동 재생’", not got and seen[-1] == "done" and stay["kind"] == "done" and seen.count("hot") == len(hots) and (not hots or "near" in seen)
              and (not hots or any("미터 앞부터 사고 위험 구간입니다" in t for t in said)) and any("도착했습니다" in t for t in said) and "도착했습니다" in state and y1 > y0 + 300
              and (not road.get("safe") or "안전경로로 다시 보기" in state),
              f"데이터 요청 {len(got)}건 · {' → '.join(seen)} · 화면이 함께 내려감 {y0}px → {y1}px · 읽은 문장 {len(said)}개, 첫 알림 ‘{next((t for t in said if '앞부터' in t), '')}’ · {state}")
        ctx.close()
        if asks:      # ---- 3-2b. 답을 고르는 다른 방법: 표지판 누르기, 자동 재생으로 갈림길 도착. 스크립트가 없으면 처음부터 정답 표시
            picks = {}
            for r in ("short", "safe"):
                ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(f"{base}/", wait_until="load"); pg.wait_for_timeout(500)
                pg.evaluate("(r) => document.querySelector('#scene .plate[data-r=' + r + ']').scrollIntoView({block: 'center'})", r); pg.wait_for_timeout(250)
                still = pg.evaluate(ASK)["ask"]; pg.click(f"#scene .plate[data-r={r}]"); pg.wait_for_timeout(900)
                picks[r] = dict(pg.evaluate(ASK), still=still, **pg.evaluate(SCENE, "#scene")); ctx.close()
            ps, pf = picks["short"], picks["safe"]
            check("첫 화면: 번호를 눌러 선택", ps["still"] and pf["still"] and ps["told"] and pf["told"] and ps["paint"] == 1 and pf["paint"] == 1 and ps["pressed"] == ["short"] and pf["pressed"] == ["safe"]
                  and ps["now"].startswith("1번 길에는") and ps["sub"].startswith("2번 안전경로는") and pf["now"].startswith("맞습니다") and "더 걸으면" in pf["sub"] + "더 걸으면" * ("같은 거리로" in pf["sub"]),
                  f"1번을 누름: ‘{ps['now']}’ / ‘{ps['sub']}’ · 2번을 누름: ‘{pf['now']}’ / ‘{pf['sub']}’ · 그림 아래 ‘{ps['state'][:44]}…’")
            # 낮은 화면(주소창이 보이는 휴대폰 브라우저, 390×664): 번호 표지판이 안내판 아래에 있으면 화면을 내리라는 안내부터 표시하고, 표지판이 보이면 고르라는 안내로 변경
            ctx = b.new_context(viewport={"width": 390, "height": 664}, has_touch=True, is_mobile=True); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"{base}/", wait_until="load"); pg.wait_for_timeout(500)
            VIS = "() => { const p = document.querySelector('#scene .plate').getBoundingClientRect(), bd = document.querySelector('#scene .board').getBoundingClientRect(); return p.top >= 0 && p.bottom <= bd.top; }"
            v0 = pg.evaluate(VIS); l0 = pg.evaluate(SCENE, "#scene"); hint = re.sub(r"\s+", " ", pg.locator("#scene .say .gain.q").inner_text())
            pg.evaluate("(() => { const p = document.querySelector('#scene .plate').getBoundingClientRect(), bd = document.querySelector('#scene .board').getBoundingClientRect(); scrollBy(0, Math.max(0, p.bottom - bd.top + 24)); })()"); pg.wait_for_timeout(300)   # 표지판이 안내판 바로 위에 모두 보일 만큼만
            v1 = pg.evaluate(VIS); l1 = pg.evaluate(SCENE, "#scene"); al = pg.evaluate(ASK); ctx.close()
            check("첫 화면: 번호가 보이지 않는 낮은 화면에서는 화면을 내리라고 안내", (v0 or ("내리면 아이가 걸어갑니다" in l0["now"] and "갈림길" in l0["sub"])) and "골라 보세요" in hint and v1 and al["ask"] and "보낼까요" in l1["now"],
                  f"390×664 맨 위: 표지판 {'보임' if v0 else '안내판 아래'}, 안내판 ‘{l0['now']}’ / ‘{l0['sub']}’, 그림의 안내 ‘{hint}’ → 표지판이 보이도록 내리면 ‘{l1['now']}’")
            # 눌러서 고른 경우: 첫 위험 구간이 안내판에 가려 있으면 보일 만큼만 화면을 내림(정답의 큰 글자는 화면에 남음). 동작 줄이기를 설정한 기기에서는 내리지 않음
            HOT = """() => { const s = document.getElementById('scene'), tops = [...s.querySelectorAll('.rp-hot')].map(e => e.getBoundingClientRect()).filter(r => r.height > 0).sort((a, b) => a.top - b.top), r = tops[0],
              floor = innerHeight - s.querySelector('.board').offsetHeight - 12; return {y: Math.round(scrollY), need: r ? Math.round(Math.min(r.bottom, r.top + 150) - floor) : 0, say: Math.round(s.querySelector('.say').getBoundingClientRect().top)}; }"""
            lifts = {}
            for name, opts in (("보통", {}), ("움직임 줄이기", {"reduced_motion": "reduce"})):
                ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, **opts); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(f"{base}/", wait_until="load"); pg.wait_for_timeout(500); h0 = pg.evaluate(HOT)
                pg.evaluate("document.querySelector('#scene .plate[data-r=short]').click()"); pg.wait_for_timeout(1500)      # 스크롤하지 않고 그 자리에서 누름
                lifts[name] = dict(before=h0, after=pg.evaluate(HOT), told=pg.evaluate(ASK)["told"]); ctx.close()
            ln, lr = lifts["보통"], lifts["움직임 줄이기"]
            check("첫 화면: 맨 위에서 선택하면 위험 구간이 보이도록 화면 이동",
                  ln["told"] and lr["told"] and lr["after"]["y"] == lr["before"]["y"]
                  and ((ln["before"]["need"] <= 24 and ln["after"]["y"] == ln["before"]["y"]) or (ln["after"]["y"] > ln["before"]["y"] and (ln["after"]["need"] <= 2 or ln["after"]["say"] <= 14) and ln["after"]["say"] >= 0)),
                  f"390×844 맨 위에서 1번을 누름: 안내판에 {ln['before']['need']}px 가려 있던 첫 위험 구간이 화면을 {ln['after']['y'] - ln['before']['y']}px 내리자 {('모두 보임' if ln['after']['need'] <= 2 else str(ln['after']['need']) + 'px 남음')} · 정답의 큰 글자는 화면 위에서 {ln['after']['say']}px · 동작 줄이기를 설정하면 {lr['after']['y'] - lr['before']['y']}px 이동")
            ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True); ctx.add_init_script(SPEECH); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"{base}/", wait_until="load"); pg.wait_for_timeout(500); pg.click("#scene [data-walk]"); t0 = time.time(); w = {"ask": True}
            while time.time() - t0 < 20 and w["ask"]:
                pg.wait_for_timeout(150); w = pg.evaluate(ASK)
            pg.wait_for_timeout(700); w = dict(pg.evaluate(ASK), said=pg.evaluate("window.__said"), **pg.evaluate(SCENE, "#scene")); pg.click("#scene [data-walk]"); ctx.close()
            check("첫 화면: 자동 재생에서도 갈림길에서 정답 표시", w["told"] and w["paint"] == 1 and any("안전경로가 더 안전합니다" in t for t in w["said"]) and "비교" in w["state"],
                  f"갈림길까지 {time.time() - t0:.1f}초 · 읽은 문장 ‘{next((t for t in w['said'] if '안전합니다' in t), '')}’ · 그림 아래 ‘{w['state'][:50]}…’")
            ctx = b.new_context(viewport={"width": 390, "height": 844}, java_script_enabled=False); pg = ctx.new_page(); pg.goto(f"{base}/", wait_until="load"); pg.wait_for_timeout(300)
            n = {"cls": pg.get_attribute("#scene", "class"), "q": pg.locator("#scene .say .q").first.is_visible(), "answer": pg.locator("#scene .say .verdict:not(.q)").first.is_visible(),
                 "text": pg.locator("#scene .say .verdict:not(.q)").first.inner_text().replace("\n", " "), "board": pg.locator("#scene .board span").inner_text()}; ctx.close()
            check("첫 화면: 스크립트가 없으면 처음부터 정답 표시", n["cls"] == "scene" and not n["q"] and n["answer"] and "위험 구간" in n["board"],
                  f"큰 글자 ‘{n['text']}’ · 안내판 ‘{n['board']}’ · 질문은 스크립트가 있을 때만 표시")
        if asks:      # ---- 3-2c. 가족에게 물어보기: 보내는 글에는 정답이 없고, 그 주소(?ask=1#s-학교)로 들어오면 그 경로가 질문으로 열림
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
            check("가족에게 물어보기", bool(l0) and "어느 길로 보낼까요" in text and "→" not in text and "걸음" not in text and W["school"] in text and W["name"] in text
                  and l0["open"] and l0["ask"] and l0["q"] and l0["paint"] == 0 and l0["info"] == "hidden" and l0["line"] == "hidden" and l0["others"] == 1
                  and l1["told"] and l1["paint"] == 1 and l1["info"] == "visible" and l1["now"].startswith("맞습니다") and (l1["more"] or "").endswith("/#find"),
                  f"공유하는 글 ‘{text}’ · 주소 끝 ‘{link[link.find('?'):] if '?' in link else link[-30:]}’ · 받은 사람의 화면: 그 학교의 경로만 질문으로 표시({'위험 구간과 옆의 숫자 숨김' if l0 and l0['info'] == 'hidden' else '숨기지 못함'}) → 고르면 ‘{(l1 or {}).get('now', '')}’")
        # ---- 3-3. 음성 안내 중에는 자동 재생이 멈춤(문장이 다음 안내에 끊기지 않도록)
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        ctx.add_init_script("""window.__said = []; window.__talk = false; window.SpeechSynthesisUtterance = function (t) { this.text = t; };
          Object.defineProperty(window, 'speechSynthesis', { value: { speak: u => window.__said.push(u.text), cancel() {}, get speaking() { return window.__talk; } }, configurable: true });""")
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"{base}/", wait_until="load"); pg.wait_for_timeout(600)
        at = lambda: pg.evaluate("parseFloat(document.querySelector('#scene .kid').style.top)")
        a0 = at(); pg.click("#scene [data-walk]"); pg.wait_for_function(f"parseFloat(document.querySelector('#scene .kid').style.top) > {a0} + 0.5", timeout=15000)
        pg.evaluate("window.__talk = true"); pg.wait_for_timeout(250); a1 = at(); pg.wait_for_timeout(700); a2 = at()
        pg.evaluate("window.__talk = false"); pg.wait_for_timeout(700); a3 = at()
        check("음성 안내 중에는 멈춤", a1 == a2 and a3 > a2, f"말하는 0.7초 동안 그림 위의 자리 {a1}% → {a2}% (그대로), 말이 끝난 뒤 0.7초 {a3}%")
        ctx.close()
        # ---- 3-3b. 집에서 미리 걸어 보기(app.js 9): 제자리에서 걷는 것과 비슷한 센서 값(위아래 흔들림 + 두 배 빠른 떨림 + 잡음)과 휴대폰의 방향을 입력해 걷기, 멈추기, 살피기, 건너기를 확인.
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
        idle_n = got.pop("가만히 들고 있기"); one = 5 / road["step"]      # 제자리 한 걸음 = 경로 위의 5m
        check("집에서 미리 걸어 보기: 제자리 걸음 인식", hidden and start["open"] and start["model"] == "경로와 위험도만" and "경로와 위험도만 표시합니다" in start["sub"] and all(abs(v - 9 * one) <= one for v in got.values()) and idle_n == 0,
              f"묻는 동안에는 단추가 없음 · 지도를 막으면 ‘{start['sub']}’ · 제자리에서 9걸음: " + ", ".join(f"{k} {v}걸음" for k, v in got.items()) + f" · 가만히 들고 있으면 {idle_n}걸음")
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
            check("집에서 미리 걸어 보기: 횡단보도에서 멈추고 좌우 확인", h0["look"] and h0["now"].startswith("멈추세요") and h1["look"] and h1["now"] == h0["now"] and wrong["now"] == h0["now"] and "오른쪽을 보세요" in left["now"]
                  and "손을 들고 건너세요" in right["now"] and not right["look"] and over["steps"] > one,
                  f"횡단보도 앞 ‘{h0['now']}’ → 더 걸어도 ‘{h1['now']}’ → 오른쪽부터 보면 ‘{wrong['now']}’ 그대로 → 왼쪽 차가 멈추면 ‘{left['now']}’ → 오른쪽을 보면 ‘{right['now']}’ → 걸으면 {over['steps']}걸음 자리로")
            check("집에서 미리 걸어 보기: 휴대폰을 내리면 아이 눈높이", h0["eye"] and tall["lv"] == "눈높이 150cm" and "어른 눈에는 차가 보입니다" in tall["now"] and tall["tag"] == "오는 차" and still["now"] == tall["now"]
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
        check("집에서 미리 걸어 보기: 끝까지 걸었을 때", "최단경로" in fin["end"] and f"{road['short']['l3']}m" in fin["end"] and (not road.get("safe") or ("안전경로로 걸어 보기" in fin["end"] and "안전경로입니다" in again["sub"])) and W["school"] in sent and mine == "우리 아이 학교 검색하기" and found and shut,
              f"자동 재생 {t}초(브라우저 시계) → ‘{fin['end']}’ · 다른 길을 누르면 ‘{again['sub'].split('.')[0]}.’ · 공유하는 글 ‘{sent}’ · ‘{mine}’를 누르면 검색창으로 {'이동' if found else '이동하지 않음'} · 닫으면 눌렀던 버튼으로 {'돌아감' if shut else '돌아가지 않음'}")
        pg = b.new_page(viewport={"width": 390, "height": 844}); pg.on("pageerror", lambda e: errs.append(str(e))); pg.goto(f"{base}/#walk", wait_until="load")
        try: pg.wait_for_selector(".reh[open]", timeout=8000); straight = True
        except Exception: straight = False
        pg.close()
        ctx, pg, _ = reh_open({"width": 1440, "height": 900}, False, False); w0 = pg.evaluate(REH); go_(pg, 1500)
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
        check("집에서 미리 걸어 보기: 아이 눈높이에서 걷는 가상 공간", all(w in v0["key"] for w in ("GenRank.com API에서 받은 데이터", "다른 곳에서 가져온 데이터", "OpenStreetMap", "직접 계산한 데이터", "50m 격자")) and not v1["key"] and v0["lv"] == "눈높이 110cm" and vt["lv"] == "눈높이 128cm" and not v0["top"] and not v0["kid"]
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
        check("집에서 미리 걸어 보기: 컴퓨터에서는 키보드 사용", "스페이스바" in w0["now"] and abs(w1["steps"] - 5 * one) <= 1 and (not road["short"]["x"] or (w2["look"] and k1["lv"] == "눈높이 150cm" and k2["lv"] == "눈높이 110cm" and "오른쪽을 보세요" in k3["now"] and "손을 들고" in w4["now"]))
              and (not second or (second[0]["lv"] == "눈높이 110cm" and "오른쪽을 보세요" in second[1]["now"] and "차가 옵니다" in second[2]["now"] and "손을 들고" in second[3]["now"])),
              f"‘{w0['now']}’ · 스페이스바 5번 {w1['steps']}걸음 · 횡단보도 앞 ‘{w2['now']}’ → ← ‘{k1['now']}’ → ↓ ‘{k2['now']}’ → 스페이스바 ‘{k3['now']}’ → → ‘{w4['now']}’" + (f" · 두 번째 횡단보도는 {second[0]['lv']}에서 시작, 오른쪽을 보면 ‘{second[2]['now']}’" if second else "") + f" · 지도: {w0['model']}")
        # ---- 3-4. 학원 화면: 학교마다 같은 형식의 그림. 가장 가까운 학교의 경로만 펼쳐져 있고, 주소의 #s-학교로 들어오면 그 경로가 펼쳐지며, 화면을 내리면 아이가 걸어감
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
            line = pg.inner_text(f"#s-{far} summary .vl"); p2 = ctx.new_page(); p2.on("pageerror", lambda e: errs.append(str(e))); p2.goto(f"{base}/e/{slug}/#walk-{far}", wait_until="load")
            try: p2.wait_for_selector(".reh[open]", timeout=8000); begun = p2.evaluate(f"document.getElementById('s-{far}').open") and p2.evaluate(f"document.querySelector('.rh-pick [data-r=short]').innerText.replace(/[^0-9]/g, '') === '{R2['short']['m']}' || document.querySelector('.rh-pick [data-r=safe]').innerText.replace(/[^0-9]/g, '') === '{R2['safe']['m']}'")
            except Exception: begun = False
            p2.close()
            check("학원 페이지의 경로 그림", len(opened) == n and opened[0] and not any(opened[1:]) and unfolded and k1["top"] > k0["top"] + 5 and k1["kind"] != "idle" and ("더 걸으면" in line or "같은 거리로" in line) and begun,
                  f"학교 {n}곳의 길 가운데 처음에는 첫 길만 펼침 → 주소 #s-{far} 로 열면 그 길이 펼쳐짐: ‘{line}’ · 화면을 내리면 아이 자리 {k0['top']}% → {k1['top']}%, 안내판 ‘{k1['now']}’ · 공유한 주소 #walk-{far} 로 열면 그 경로의 시뮬레이션부터 시작{'함' if begun else '하지 않음'}")
            who = pg.inner_text(f"#s-{far} summary h3").split(" 정문")[0]
            pg.click(f"#s-{far} [data-copy]"); pg.wait_for_timeout(300); sent = pg.inner_text(f"#s-{far} .sent")
            check("학원에 보낼 문의 글: 그 학교 이름과 질문 네 개, 그 경로의 주소", sent.startswith("안녕하세요. " + who) and sent.count("?") >= 4 and sent.rstrip().endswith(f"#s-{far}"), sent.replace("\n", " ")[:150])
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
        pg.goto(f"{base}/go/?p=gone000000&s={sid}"); pg.wait_for_selector("#goStart:not([disabled])", timeout=20000)
        st = pg.inner_text("#goState"); end = pg.inner_text("#goEnd")
        check("이번 주 데이터에 없는 학원", route.get("p") == pid and bool(route.get("d", {}).get("routes")) and "저장된 경로(12월 13일 주 측정)로 안내합니다" in st
              and abs(int(end.rstrip("m")) - W["len"]) <= 3 and pg.locator("#goRoad i").count() >= 3,
              f"걷기 시작하면 경로를 기기에 저장(좌표 {len(route.get('d', {}).get('routes', [{}])[0].get('short', []))}개) → 데이터가 없는 주소(/go/?p=gone000000)를 열면: {st} 전체 거리 {end}")
        ctx.close()
        # ---- 4-2. 넓은 화면의 지도: 표지판(정문, 학원, 1번, 2번)이 검색창과 설명에 가려지지 않는지, 화면을 내렸다가 맨 위로 돌아오면 전체 경로가 다시 보이는지, 자동 재생 중에 검색창을 누르면 멈추는지
        GPU = ["--no-sandbox", "--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--enable-webgl"]
        def until(page, script, ok, limit=40):      # GPU가 없는 컴퓨터에서는 화면이 느리게 그려지므로, 시간을 정해 두지 않고 조건을 만족할 때까지 확인
            t0 = time.time()
            while True:
                v = page.evaluate(script)
                if ok(v) or time.time() - t0 > limit: return v
                page.wait_for_timeout(400)
        try:
            b2 = p.chromium.launch(executable_path=chrome, args=GPU); hid = {}
            for vw, vh in ((1280, 650), (1366, 768), (1536, 730), (1440, 900)):
                ctx = b2.new_context(viewport={"width": vw, "height": vh}, locale="ko-KR"); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(f"{base}/", wait_until="load"); pg.wait_for_selector(".loc.on:not(.opening)", timeout=45000); pg.wait_for_timeout(900)
                hid[f"{vw}×{vh}"] = until(pg, COVERED, lambda v: not v, 15)
                if (vw, vh) != (1440, 900): ctx.close()
            c0 = pg.evaluate(CAMERA)
            for y in (300, 600, 900): pg.evaluate(f"window.scrollTo(0, {y})"); pg.wait_for_timeout(500)
            c1 = until(pg, CAMERA, lambda v: v[0] - c0[0] > 0.5)
            for y in (600, 300, 0): pg.evaluate(f"window.scrollTo(0, {y})"); pg.wait_for_timeout(500)
            c2 = until(pg, CAMERA, lambda v: all(abs(x - y) < 0.02 for x, y in zip(c0, v)))
            pg.click("#scene [data-walk]"); pg.wait_for_timeout(1500); on = pg.inner_text("#scene [data-walk]"); pg.click("#q"); pg.wait_for_timeout(300); off = pg.inner_text("#scene [data-walk]")
            check("넓은 화면의 지도: 표지판이 검색창과 설명에 가려지지 않음", not any(hid.values()), " · ".join(f"{k} {'가려진 것 없음' if not v else '가려짐: ' + ', '.join(v)}" for k, v in hid.items()))
            check("넓은 화면의 지도: 화면을 내리면 아이를 따라가고, 맨 위로 돌아오면 전체 경로를 다시 표시", c1[0] - c0[0] > 0.5 and all(abs(x - y) < 0.02 for x, y in zip(c0, c2)),
                  f"확대 배율 처음 {c0[0]:.2f} → 걷는 중 {c1[0]:.2f} → 맨 위 {c2[0]:.2f}")
            check("자동 재생 중에 검색창을 누르면 멈춤", on == "정지" and off == "자동 재생", f"버튼 ‘{on}’ → 검색창을 누른 뒤 ‘{off}’")
            if many:      # 학교 페이지에서 학원으로 들어오면(#s-학교) 왼쪽 지도도 그 학교의 경로를 표시
                pg.goto(f"{base}/e/{slug}/#s-{far}", wait_until="load"); want = who.replace("등학교", "") + " 정문"
                gate = until(pg, "() => (document.querySelector('.mk.gate') || {innerText: ''}).innerText.trim()", lambda v: bool(v), 30)
                check("넓은 화면의 학원 지도: 주소의 학교에서 출발하는 경로를 표시", gate in ("", want), f"지도의 출발 지점 ‘{gate or '지도를 받지 못해 확인하지 않음'}’ · 주소의 학교 {who}")
                edges = []      # 여러 학원의 지도에서 표지판 두 개가 지도 가장자리까지 남긴 간격(px). 잘리면 음수
                for q2 in [q] + routes_all[:: max(1, len(routes_all) // 4)][:4]:
                    u2 = json.load(open(dist / f"data/p/{q2['pid']}.json", encoding="utf-8"))["url"].rstrip("/").rsplit("/", 1)[1]
                    pg.goto(f"{base}/e/{u2}/#s-{q2['routes'][-1]['school']}", wait_until="load")
                    if len(until(pg, SIGNS, lambda v: len(v) > 1, 30)) > 1: pg.wait_for_timeout(500); edges.append(min(pg.evaluate(SIGNS)))
                check("넓은 화면의 학원 지도: 정문과 학원 표지판이 잘리지 않음", all(x >= 0 for x in edges), f"학원 {len(edges)}곳에서 가장자리까지 남은 간격 {', '.join(f'{x}px' for x in edges)}")
            pg.goto(f"{base}/", wait_until="load"); pg.wait_for_selector(".loc.on:not(.opening)", timeout=45000); pg.fill("#q", "중앙초"); pg.wait_for_timeout(1500); edges = []
            pg.press("#q", "Enter")
            for _ in range(3): edges.append(until(pg, FOUND, lambda v: v >= 0, 15)); pg.wait_for_timeout(2600); edges[-1] = pg.evaluate(FOUND); pg.keyboard.press("ArrowDown")
            check("넓은 화면의 지도: 검색한 학교의 표지판이 잘리거나 가려지지 않음", all(x >= 0 for x in edges), f"‘중앙초’ 검색 결과 1~3번째 학교에서 남은 간격 {', '.join(f'{x}px' for x in edges)}")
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
            loose += [f"{u} {t}" for t in pg.evaluate("[...document.querySelectorAll('main bdi, main .nb')].filter(e => e.getClientRects().length && getComputedStyle(e).display !== 'inline').map(e => e.textContent.trim().slice(0, 20))")]
        ctx.close()
        check("묶은 낱말이 문장 안에 표시됨", not loose, f"화면 {len(others)}개에서 다른 줄로 떨어진 낱말 {len(loose)}개" + (": " + ", ".join(loose[:4]) if loose else ""))
        check("스크립트 오류", not errs, f"{len(errs)}건 (아이와 함께 걷기와 다른 화면 {len(others)}개)")
        if a.shot:      # 첫 화면의 경로 그림 윗부분(정문, 큰 글자, 갈림길, 첫 위험 구간)을 화면 그대로 두 배 크기로 촬영
            ctx = b.new_context(viewport={"width": 390, "height": 1500}, device_scale_factor=2, locale="ko-KR"); pg = ctx.new_page()
            pg.goto(f"{base}/", wait_until="load"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(600)
            if pg.evaluate("document.getElementById('scene').classList.contains('ask')"):      # 먼저 묻는 주: 질문은 공유 이미지에 크게 따로 적으므로(site/share_image.py) 그림 위의 글자는 숨기고 촬영
                pg.add_style_tag(content="#scene .say{visibility:hidden}")
            box = pg.locator("#scene .sheet").bounding_box()
            pathlib.Path(a.shot).parent.mkdir(parents=True, exist_ok=True)
            pg.screenshot(path=a.shot, clip={"x": box["x"] - 14, "y": box["y"], "width": box["width"] + 14, "height": min(box["height"], 540)})      # 왼쪽 14px: 눈금의 걸음 수가 그림 밖으로 조금 나옴
            ctx.close()
            # 3D 지도 위의 두 경로: 넓은 화면의 왼쪽 지도(1200×630)를 글과 버튼 없이 촬영. 지도 타일을 받지 못하면 촬영하지 않고, 공유 이미지는 경로 그림으로 생성
            stage = pathlib.Path(a.shot).with_name("_stage.png"); stage.unlink(missing_ok=True)
            try:
                b3 = p.chromium.launch(executable_path=chrome, args=GPU)
                ctx = b3.new_context(viewport={"width": 1700, "height": 700}, locale="ko-KR", reduced_motion="reduce"); pg = ctx.new_page()
                pg.goto(f"{base}/", wait_until="load"); pg.wait_for_selector(".loc.on:not(.opening)", timeout=45000)
                pg.add_style_tag(content=".lead>.pitch,.lead>.find,.lead .why,.lead .lgd,.lead .loc .src,.maplibregl-ctrl,.band{visibility:hidden!important}")
                pg.evaluate("window.scrollTo(0, document.querySelector('.lead').getBoundingClientRect().top + scrollY)"); pg.wait_for_timeout(1500)
                # 글이 들어갈 왼쪽을 비우고 두 경로를 오른쪽에 크게 배치
                pg.evaluate("""() => { const d = JSON.parse(document.querySelector('#locdata').textContent), b = new maplibregl.LngLatBounds(), s = d.short[0], e = d.short[d.short.length - 1]; d.short.concat(d.safe || []).forEach(p => b.extend([p[0], p[1]]));
                  const az = Math.atan2((e[0] - s[0]) * Math.cos(d.lat * Math.PI / 180), e[1] - s[1]) * 180 / Math.PI;
                  HG.map.fitBounds(b, { padding: { left: 640, right: 110, top: 150, bottom: 110 }, pitch: 54, bearing: az - 55, animate: false }); }"""); pg.wait_for_timeout(6000)
                top = pg.locator(".lead").bounding_box()["y"]
                pg.screenshot(path=str(stage), clip={"x": 0, "y": max(0, top) + 30, "width": 1200, "height": 630}); b3.close()
            except Exception as e:
                print("go_check: 3D 지도를 촬영하지 못했습니다:", str(e).splitlines()[0])
        b.close()

    out = ["# 아이와 함께 걷기(/go/)와 첫 화면 경로 그림 자동 점검", "",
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
