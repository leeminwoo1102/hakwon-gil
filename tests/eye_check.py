#!/usr/bin/env python3
"""아이 눈높이 장면 자동 점검: 첫 화면의 ‘어른 눈에 보이는 차가 아이 눈에는 보이지 않습니다’를 실제 브라우저에서 열어, 화면에 적은 숫자가 계산과 같은지 확인하고 docs/eye-report.md에 기록합니다.

  python tests/eye_check.py --base /hakwon-gil          (site/render.py 다음에 실행. 배포 전에 GitHub Actions에서도 실행)

확인하는 것 (하나라도 어긋나면 종료 코드 1 → 배포하지 않음)
  - 눈높이별로 보이는 비율        160cm부터 110cm까지 낮아질수록 오는 차가 덜 보이고, 110cm에서는 전혀 보이지 않음(site/assets/app.js 10의 HG.eye.seen)
  - 화면의 숫자                 첫 화면의 ‘앞모습의 33%’와 계산 방법 화면(/about/)의 표 = 승합차가 정지선에서 8m 떨어져 있을 때의 계산값
  - 운전자의 눈                 승합차 운전석에서 1학년 아이의 머리끝(122cm)까지의 직선이 주차된 차에 막히고, 어른의 머리끝(162cm)까지는 막히지 않음
  - 화면을 내렸을 때             눈높이 표시가 150cm → 110cm, 안내판이 ‘보입니다’ → ‘보이지 않습니다’, 이름표가 ‘오는 차’ → ‘가려진 차’
  - 횡단보도와 건물              첫 화면 경로의 첫 번째 신호등 없는 횡단보도이고, 실제 건물이 차도를 가리지 않음
  - 안전경로에서 줄어드는 횡단보도   data/p/{학원}.json의 두 경로와 같은 숫자
  - 스크립트가 없을 때            빈 칸 없이 제목과 글만 표시
  - 가로 넘침, 스크립트 오류       휴대폰(390, 320px)과 넓은 화면(1440px)에서 0
브라우저가 없으면 건너뜁니다(종료 코드 0).
"""
import argparse, datetime, json, os, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
import mobile_check as M  # noqa: E402  (같은 방식으로 dist/를 제공)

SEE = """() => { const q = s => document.querySelector('#eye ' + s); return { lv: q('.eye-lv').textContent, tag: q('.eye-tag').textContent, board: q('.board b').textContent, hot: q('.board').classList.contains('hot'), over: document.documentElement.scrollWidth - innerWidth }; }"""
TO = """p => { const r = document.querySelector('.eye-road'); scrollTo({ top: r.getBoundingClientRect().top + scrollY + (r.offsetHeight - innerHeight) * p, behavior: 'instant' }); }"""
SEEN = "z => Math.round(100 * HG.eye.seen({ W: 9, x: -0.35, z: z / 100, van: 8, gap: 2.6 }))"
DRIVER = "([van, z]) => HG.eye.blocked([3.9, -4.9 - van - 2, 1.55], [-0.35, 0, z / 100], 2.6)"      # 운전석: 앞에서 2m, 높이 155cm, 가운데에서 40cm


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--base", default="/hakwon-gil"); a = ap.parse_args()
    exe = next((c for c in M.CHROME if c and os.path.exists(c)), None)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        exe = None
    if not exe:
        print("eye_check: skipped (no browser)"); return 0
    home = (ROOT / "dist/index.html").read_text(encoding="utf-8")
    if 'id="eye"' not in home:      # 예시 경로에 신호등 없는 횡단보도가 없는 주에는 이 장면을 표시하지 않음
        print("eye_check: skipped (no crossing on the example)"); return 0
    rows, fails = [], []

    def check(name, ok, got):
        rows.append((name, "통과" if ok else "실패", got))
        if not ok:
            fails.append(name)

    S = json.loads(re.search(r'id="eyedata">(.*?)</script>', home, re.S).group(1)); text = re.sub(r"<[^>]+>", "", home[home.index('class="eye-text"'):home.index("</section>", home.index('class="eye-text"'))])
    srv, url, _top = M.serve(str(ROOT / "dist"), a.base); errs = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=exe, args=["--no-sandbox"])
            pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2); pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
            pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(600)
            H = [160, 150, 140, 130, 120, 110]; v = [pg.evaluate(SEEN, z) for z in H]
            check("눈높이별로 보이는 비율", all(x >= y for x, y in zip(v, v[1:])) and v[1] >= 25 and v[-1] == 0, " · ".join(f"{z}cm {x}%" for z, x in zip(H, v)))
            said = re.search(r"승합차 앞모습의 (\d+)%가 보이지만", text)
            check("화면에 적은 숫자", bool(said) and int(said.group(1)) == v[1], f"‘앞모습의 {said and said.group(1)}%’ = 계산값 {v[1]}%")
            about = (ROOT / "dist/about/index.html").read_text(encoding="utf-8"); told = [int(x) for x in re.findall(r"<b>(\d+)%</b>", about[about.index('id="view"'):about.index('id="alert"')])]
            check("계산 방법 화면의 표", told == v, " · ".join(f"{x}%" for x in told))
            kid, grown = [pg.evaluate(DRIVER, [m, 122]) for m in range(5, 15)], [pg.evaluate(DRIVER, [m, 162]) for m in range(5, 15)]
            check("운전자에게도 아이가 보이지 않음", all(kid) and not any(grown), "승합차가 정지선에서 5~14m 떨어져 있을 때, 운전석에서 키 122cm인 아이는 모두 가려지고 162cm인 어른은 모두 보임")
            pg.evaluate(TO, 0); pg.wait_for_timeout(250); top = pg.evaluate(SEE); mid = []
            for i in range(1, 20):
                pg.evaluate(TO, i / 20); pg.wait_for_timeout(40); mid.append(int(re.sub(r"\D", "", pg.evaluate(SEE)["lv"])))
            pg.evaluate(TO, 1); pg.wait_for_timeout(250); low = pg.evaluate(SEE)
            check("화면을 내리면 눈높이가 낮아짐", top["lv"] == "눈높이 150cm" and low["lv"] == "눈높이 110cm" and all(x >= y for x, y in zip(mid, mid[1:])), f"{top['lv']} → {low['lv']}")
            check("안내판과 이름표", "보입니다" in top["board"] and not top["hot"] and top["tag"] == "오는 차" and "보이지 않습니다" in low["board"] and low["hot"] and low["tag"] == "가려진 차", f"‘{top['board']}’, ‘{top['tag']}’ → ‘{low['board']}’, ‘{low['tag']}’")
            cost = pg.evaluate("""() => { const D = JSON.parse(document.querySelector('#eyedata').textContent), c = document.createElement('canvas'); c.width = 780; c.height = 1688; const x = c.getContext('2d'); x.scale(2, 2); const t = performance.now();
              for (let i = 0; i < 40; i++) HG.eye(x, 390, 844, { W: D.W, bld: D.bld, way: D.way, x: -.35, z: 1.5 - i / 100, yaw: -72, van: 8, gap: 2.6, mark: 1, tape: 5, fov: 40 }); x.getImageData(0, 0, 1, 1); return (performance.now() - t) / 40; }""")
            check("한 장을 그리는 시간", cost < 150, f"{cost:.1f}ms (390×844, 배율 2)")
            road = json.loads(pg.get_attribute("#scene", "data-road")); first = road["short"]["x"][0]
            clear = not any(0 < x < S["W"] and abs(y) < 45 for bld in S["bld"] for x, y in bld["p"])
            check("횡단보도와 건물", abs(first[0] - S["at"]) < 0.1 and clear, f"정문에서 {S['at']:.0f}m 지점, 횡단 길이 {S['W']}m, 주변 건물 {len(S['bld'])}동")
            route = pg.locator("#example .walk").get_attribute("data-url"); slug, sid = route.rstrip("/").split("/e/")[1].split("/#s-") if "/#s-" in route else (None, None)
            say = re.search(r"횡단보도 (\d+)곳을 건너지 않아도|(\d+)곳에서 (\d+)곳으로 줄어듭니다", text); n = [len(road["short"]["x"]), len(road["safe"]["x"]) if "safe" in road else None]
            check("안전경로에서 줄어드는 횡단보도", (say is None and (n[1] is None or n[1] >= n[0])) or bool(say) and ([int(say.group(1)), 0] if say.group(1) else [int(say.group(2)), int(say.group(3))]) == n, f"최단경로 {n[0]}곳, 안전경로 {n[1]}곳 · ‘{say.group(0) if say else '문장 없음'}’")
            over = {}
            for w, h in ((390, 844), (320, 568), (1440, 900)):
                pg.set_viewport_size({"width": w, "height": h}); pg.wait_for_timeout(250); pg.evaluate(TO, 0.5); pg.wait_for_timeout(200); over[w] = pg.evaluate(SEE)["over"]
            wb = p.chromium.launch(executable_path=exe, args=["--no-sandbox"], ignore_default_args=["--hide-scrollbars"]); wp = wb.new_page(viewport={"width": 1440, "height": 900}); wp.goto(url + "/", wait_until="load"); wp.wait_for_timeout(500)
            bar = wp.evaluate("[innerWidth - document.documentElement.clientWidth, document.querySelector('.eye-view').getBoundingClientRect().right - document.documentElement.clientWidth]"); wb.close()      # 스크롤 막대가 보이는 컴퓨터
            order = pg.evaluate("['.hero', '#eye', '#facts', '#try'].map(q => document.querySelector(q).getBoundingClientRect().top)")
            check("나오는 순서", order == sorted(order), "두 경로 비교 → 아이 눈높이 → 안전경로가 필요한 이유 → 집에서 미리 걸어 보기")
            check("가로 넘침", all(v <= 0 for v in over.values()) and bar[1] <= 0.5, " · ".join(f"{k}px {max(0, v)}px" for k, v in over.items()) + f" · 스크롤 막대({bar[0]}px)가 있을 때 {max(0, bar[1]):g}px")
            ctx = b.new_context(viewport={"width": 390, "height": 844}, java_script_enabled=False); q = ctx.new_page(); q.goto(url + "/", wait_until="load")
            h2, cv, bd = q.locator("#eye h2").is_visible(), q.locator("#eye canvas").is_visible(), q.locator("#eye .board").is_visible(); tall = q.locator("#eye").bounding_box()["height"]; ctx.close()
            check("스크립트가 없을 때", h2 and not cv and not bd and tall < 1000, f"제목과 글만 표시(높이 {tall:.0f}px)")
            check("스크립트 오류", not errs, f"{len(errs)}건" + (f": {errs[0]}" if errs else "")); b.close()
    finally:
        srv.shutdown()

    out = ["# 아이 눈높이 장면 자동 점검", "",
           f"{datetime.date.today()}에 `python tests/eye_check.py`를 실행한 결과입니다. 만든 첫 화면(dist/index.html)을 Chrome에서 열고 화면을 내리며 확인했습니다. 배포 전에 GitHub Actions에서도 실행하며, 하나라도 어긋나면 배포하지 않습니다.", "",
           "| 확인한 항목 | 결과 | 화면에서 읽은 값 |", "|---|---|---|"]
    out += [f"| {n} | {r} | {g} |" for n, r, g in rows]
    (ROOT / "docs/eye-report.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"eye_check: {len(rows) - len(fails)}/{len(rows)} 통과" + (f" · 실패: {', '.join(fails)}" if fails else ""))
    for n, r, g in rows:
        if r != "통과":
            print(" ", r, n, "·", g)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
