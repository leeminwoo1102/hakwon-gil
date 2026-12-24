#!/usr/bin/env python3
"""같이 걷기(/go/) 자동 점검 — 만든 화면을 휴대폰 크기 브라우저에 띄우고, 가짜 위치를 길 위에 놓아 가며 알림이 바뀌는지 본다.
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
        # ---- 4. 없는 학원
        ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page()
        pg.goto(f"{base}/go/?p=nope&s=nope"); pg.wait_for_selector("#goRetry", timeout=20000)
        check("없는 주소", "불러오지 못했습니다" in pg.inner_text("#goNow"), pg.inner_text("#goNow") + " · 다시 시도 버튼")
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

    out = ["# 같이 걷기(/go/) 자동 점검", "",
           f"`python tests/go_check.py` 가 {datetime.date.today()} 에 만든 화면(dist/go/)을 Chrome 390×844 에 띄우고, 가짜 위치를 길 위에 놓아 가며 본 결과입니다. 배포 전에 GitHub Actions 에서도 같은 점검이 돕니다(어기면 배포하지 않음). "
           f"본 길: {W['school']} 정문 → {W['name']} (`/go/?p={pid}&s={sid}`), {W['len']}m, 위험 상위 3% 구간 {len(W['runs'])}곳.", "",
           "| 본 것 | 결과 | 값 |", "|---|---|---|"] + rows
    (ROOT / "docs/go-report.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"go_check: {len(rows) - bad}/{len(rows)} 통과 → docs/go-report.md")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
