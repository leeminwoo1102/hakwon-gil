#!/usr/bin/env python3
"""아이 눈높이 장면 자동 점검: 첫 화면의 ‘어른 눈에 보이는 차가 아이 눈에는 보이지 않습니다’를 실제 브라우저에서 열어, 화면에 적은 숫자가 계산과 같은지 확인하고 docs/eye-report.md에 기록합니다.

  python tests/eye_check.py --base /hakwon-gil          (site/render.py 다음에 실행. 배포 전에 GitHub Actions에서도 실행)

확인하는 것 (하나라도 어긋나면 종료 코드 1 → 배포하지 않음)
  - 눈높이별로 보이는 비율        160cm부터 110cm까지 낮아질수록 오는 차가 덜 보이고, 110cm에서는 전혀 보이지 않음(site/assets/app.js 10의 HG.eye.seen)
  - 키별로 차가 보이기 시작하는 거리  키 100~150cm의 표(HG.eye.FAR)를 모두 다시 계산(HG.eye.far)해 비교. 글에 적은 10m, 1.2초, 139cm, 3.8초와 계산 방법 화면(/about/)의 표도 확인
  - 운전자의 눈                 승합차 운전석에서 1학년 아이의 머리끝(122cm)까지의 직선이 주차된 차에 막히고, 어른의 머리끝(162cm)까지는 막히지 않음
  - 화면을 내렸을 때             눈높이 표시가 150cm → 110cm, 안내판이 ‘보입니다’ → ‘보이지 않습니다’, 이름표가 ‘오는 차’ → ‘가려진 차’
  - 우리 아이 키                키를 바꾸면 눈높이와 안내가 바뀌고, 다음에 방문했을 때도 그대로임
  - 직접 확인하기               차가 시속 30km로 오고, 누른 순간의 차 위치로 계산한 시간과 화면의 숫자가 같음. 보이기 전에 누르면 기록하지 않음. 결과 공유, 다시 해 보기, 키보드, 휴대폰을 내리는 동작
  - 운전자 눈                  ‘운전자 눈’을 누르면 횡단보도 앞에 서 있는 아이가 주차된 차에 가려져 보이고, 안내의 거리가 계산(HG.eye.seat.far)과 같음. ‘직접 찾아보기’에서 아이가 보이기 전에 누르면 기록하지 않음. 주소 끝의 #driver로 바로 열림
  - 10m 비우면                 ‘10m 비우면’을 누르면 주차된 차가 10m 뒤로 옮겨 가고 가려졌던 차가 보임. 표(HG.eye.FAR10)를 다시 계산해 비교. 이 상태에서도 ‘직접 확인하기’가 동작하고, 주소 끝의 #10m로 바로 열림
  - 학원 페이지                신호등 없는 횡단보도가 있는 경로마다 ‘아이 눈높이에서 보기’ 버튼이 있고, 누르면 그 경로의 횡단보도가 전체 화면으로 열림. 정문에서의 거리가 경로와 같고, ‘다음’, ‘이 길을 미리 걸어 보기’, ‘닫기’가 동작함
  - 공유한 링크(/eye/)          ‘결과 공유하기’로 보낸 주소를 열면 저절로 아이 눈높이까지 낮아지고, 직접 확인하기와 ‘우리 아이 가는 길 확인하기’가 동작함. 공유 이미지가 있음
  - 횡단보도를 건너는 횟수        work/routes.json의 모든 경로에서 다시 더한 값과 화면의 숫자가 같음
  - 횡단보도와 건물              첫 화면 경로의 첫 번째 신호등 없는 횡단보도이고, 실제 건물이 차도를 가리지 않음
  - 스크립트가 없을 때            빈 칸 없이 제목과 글만 표시
  - 가로 넘침, 스크립트 오류       휴대폰(390, 320px)과 넓은 화면(1440px)에서 0
브라우저가 없으면 건너뜁니다(종료 코드 0).
"""
import argparse, datetime, json, os, pathlib, re, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
import mobile_check as M  # noqa: E402  (같은 방식으로 dist/를 제공)

SEE = """() => { const q = s => document.querySelector('#eye ' + s), end = q('.eye-end'); return { lv: q('.eye-lv').textContent, tag: q('.eye-tag').textContent, board: q('.board b').textContent, sub: q('.board span').textContent, hot: q('.board').classList.contains('hot'),
  set: !q('.eye-set').hidden, down: !q('.eye-down').hidden, end: end.hidden ? null : [...end.querySelectorAll('.eye-t')].map(e => parseFloat(e.querySelector('b').textContent)), over: document.documentElement.scrollWidth - innerWidth, y: scrollY }; }"""
TO = """p => { const r = document.querySelector('.eye-road'); scrollTo({ top: r.getBoundingClientRect().top + scrollY + (r.offsetHeight - innerHeight) * p, behavior: 'instant' }); }"""
SEEN = "z => Math.round(100 * HG.eye.seen({ W: 9, x: -0.35, z: z / 100, van: 8, gap: 2.6 }))"
DRIVER = "([van, z]) => HG.eye.blocked([3.9, -4.9 - van - 2, 1.55], [-0.35, 0, z / 100], 2.6)"      # 운전석: 앞에서 2m, 높이 155cm, 가운데에서 40cm
TALL = "v => { const i = document.querySelector('#eye input'); i.value = v; i.dispatchEvent(new Event('input', { bubbles: true })); }"
LOWER = """m => { const T = .9, k = Math.SQRT1_2, t0 = 1e6;      /* 휴대폰을 T초 동안 m미터 내리는 동작 */
  for (let i = 0; i < 100; i++) { const s = (i / 60 - .4) / T, v = s > 0 && s < 1 ? -m / (T * T) * (60 * s - 180 * s * s + 120 * s * s * s) : 0;
    const e = new DeviceMotionEvent('devicemotion', { acceleration: { x: 0, y: v * k, z: v * k }, accelerationIncludingGravity: { x: 0, y: 6.93 + v * k, z: 6.93 + v * k }, interval: 16 });
    Object.defineProperty(e, 'timeStamp', { value: t0 + i * 1000 / 60 }); window.dispatchEvent(e); } }"""
V = 30 / 3.6      # 시속 30km(초속 m)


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

    S = json.loads(re.search(r'id="eyedata">(.*?)</script>', home, re.S).group(1)); text = re.sub(r"<[^>]+>", "", home[home.index('class="eye-text"'):home.index("</section>", home.index('class="eye-text"'))] + home[home.index('id="eyemore"'):home.index("<script>", home.index('id="eyemore"'))])      # 글은 두 곳에 나뉘어 있고, 화면에서는 스크립트가 합침
    srv, url, _top = M.serve(str(ROOT / "dist"), a.base); errs = []
    try:
        with sync_playwright() as p:
            b = M.flat(p.chromium.launch(executable_path=exe, args=["--no-sandbox"]))
            pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2); pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
            pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(600)
            H = [160, 150, 140, 130, 120, 110]; v = [pg.evaluate(SEEN, z) for z in H]
            check("눈높이별로 보이는 비율", all(x >= y for x, y in zip(v, v[1:])) and v[1] >= 25 and v[-1] == 0, " · ".join(f"{z}cm {x}%" for z, x in zip(H, v)))
            far = pg.evaluate("() => HG.eye.FAR.map((v, i) => [100 + i, v, HG.eye.far((88 + i) / 100)])"); F = {c: d for c, d, _ in far}
            check("키별로 차가 보이기 시작하는 거리", all(abs(a - b) < 0.06 for _, a, b in far), " · ".join(f"{c}cm {F[c]:g}m" for c in (110, 122, 130, 137)) + " · 139cm부터 60m 밖")
            clear = pg.evaluate("HG.eye.far(1.1, 12.2)"); sight = [re.search(r, text) for r in (r"1학년은 차가 (\d+)m 앞까지 와야", r"1학년\(키 122cm\) ([\d.]+)초 전부터", r"키가 (\d+)cm를 넘는 4학년쯤", r"1학년도 ([\d.]+)초 전부터", r"어른 (\d+)초 전부터")]; wide = [float(x) for x in re.findall(r'class="(?:hot|safe)" style="width:([\d.]+)%"', home[home.index('class="eye-sec"'):home.index('class="eye-side"') if 'class="eye-side"' in home else None])][:2]; tip = min(c for c in F if F[c] >= 60)
            check("글에 적은 숫자", all(sight) and int(sight[0][1]) == round(F[122]) and float(sight[1][1]) == round(F[122] / V, 1) and int(sight[2][1]) == tip and float(sight[3][1]) == round(clear / V, 1) and F[150] >= 60 and int(sight[4][1]) == int(60 / V) and all(abs(w - 100 * t / int(60 / V)) < 0.5 for w, t in zip(wide, (round(F[122] / V, 1), round(clear / V, 1)))),
                  f"키 122cm {F[122]:g}m, {F[122] / V:.1f}초 · 멀리서부터(60m, {60 / V:.1f}초) 보이는 키 {tip}cm · 횡단보도에서 10m를 비우면 {clear:.1f}m, {clear / V:.1f}초 · 막대의 길이 {wide[0]}%, {wide[1]}%")
            about = (ROOT / "dist/about/index.html").read_text(encoding="utf-8"); part = about[about.index('id="view"'):about.index('id="alert"')]; told = re.findall(r'<th scope="row">키 (\d+)cm.*?</th><td>(\d+)cm</td><td[^>]*>([^<]+)</td><td[^>]*>([^<]+)</td>', part)
            want = lambda c: ("60m 밖", "7초 이상") if F.get(c, 60) >= 60 else (f"{F[c]:.1f}m", f"{F[c] / V:.1f}초")
            check("계산 방법 화면의 표", len(told) >= 5 and all(int(z) == int(c) - 12 and (m, t) == want(int(c)) for c, z, m, t in told), " · ".join(f"{c}cm {m} {t}" for c, z, m, t in told))
            kid, grown = [pg.evaluate(DRIVER, [m, 122]) for m in range(5, 15)], [pg.evaluate(DRIVER, [m, 162]) for m in range(5, 15)]
            check("운전자에게도 아이가 보이지 않음", all(kid) and not any(grown), "승합차가 정지선에서 5~14m 떨어져 있을 때, 운전석에서 키 122cm인 아이는 모두 가려지고 162cm인 어른은 모두 보임")
            pg.evaluate(TO, 0); pg.wait_for_timeout(250); top = pg.evaluate(SEE); mid = []
            for i in range(1, 20):
                pg.evaluate(TO, i / 20); pg.wait_for_timeout(40); mid.append(int(re.sub(r"\D", "", pg.evaluate(SEE)["lv"])))
            pg.evaluate(TO, 1); pg.wait_for_timeout(250); low = pg.evaluate(SEE)
            check("화면을 내리면 눈높이가 낮아짐", top["lv"] == "눈높이 150cm" and low["lv"] == "눈높이 110cm" and all(x >= y for x, y in zip(mid, mid[1:])), f"{top['lv']} → {low['lv']}")
            check("안내판과 이름표", "보입니다" in top["board"] and not top["hot"] and top["tag"] == "오는 차" and "보이지 않습니다" in low["board"] and low["hot"] and low["tag"] == "가려진 차" and low["set"] and not top["set"], f"‘{top['board']}’, ‘{top['tag']}’ → ‘{low['board']}’, ‘{low['tag']}’")
            pg.evaluate(TALL, 140); pg.wait_for_timeout(150); big = pg.evaluate(SEE); pg.evaluate(TALL, 128); pg.wait_for_timeout(150); mid = pg.evaluate(SEE); pg.reload(wait_until="load"); pg.wait_for_timeout(500); pg.evaluate(TO, 1); pg.wait_for_timeout(250); kept = pg.evaluate(SEE)
            check("우리 아이 키에 맞추기", big["lv"] == "눈높이 128cm" and "차가 보입니다" in big["board"] and not big["hot"] and mid["hot"] and "키 128cm" in mid["sub"] and f"{round(F[128])}m" in mid["sub"] and f"{F[128] / V:.1f}초" in mid["sub"] and kept["lv"] == "눈높이 116cm",
                  f"140cm ‘{big['board']}’ · 128cm ‘{mid['sub']}’ · 다시 방문해도 {kept['lv']}")
            pg.evaluate(TALL, 122)
            cost = pg.evaluate("""() => { const D = JSON.parse(document.querySelector('#eyedata').textContent), c = document.createElement('canvas'); c.width = 780; c.height = 1688; const x = c.getContext('2d'); x.scale(2, 2); const t = performance.now();
              for (let i = 0; i < 40; i++) HG.eye(x, 390, 844, { W: D.W, bld: D.bld, way: D.way, x: -.35, z: 1.5 - i / 100, yaw: -72, van: 8, gap: 2.6, mark: 1, tape: 5, fov: 40 }); x.getImageData(0, 0, 1, 1); return (performance.now() - t) / 40; }""")
            check("한 장을 그리는 시간", cost < 150, f"{cost:.1f}ms (390×844, 배율 2)")
            road = json.loads(pg.get_attribute("#scene", "data-road")); first = road["short"]["x"][0]
            clear = not any(0 < x < S["W"] and abs(y) < 45 for bld in S["bld"] for x, y in bld["p"])
            check("횡단보도와 건물", abs(first[0] - S["at"]) < 0.1 and clear, f"정문에서 {S['at']:.0f}m 지점, 횡단 길이 {S['W']}m, 주변 건물 {len(S['bld'])}동")
            R = [r for p in json.loads((ROOT / "work/routes.json").read_text(encoding="utf-8"))["places"] for r in p["routes"]]; sums = [sum(r["short"]["unsig"] for r in R), sum((r.get("safe") or r["short"])["unsig"] for r in R)]
            say = [int(x.replace(",", "")) for x in re.findall(r"최단경로 ([\d,]+)개를 모두 걸으면 ([\d,]+)번, 안전경로로 가면 ([\d,]+)번 건넙니다", text)[0]] if "안전경로로 가면" in text else None
            check("신호등 없는 횡단보도를 건너는 횟수", (say is None and sums[1] >= sums[0]) or say == [len(R)] + sums, f"경로 {len(R):,}개, 최단경로 {sums[0]:,}번, 안전경로 {sums[1]:,}번")
            # ---- 직접 확인하기: 브라우저 시계를 직접 움직여(Playwright clock) 정해진 시각에 누름
            ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True); ctx.add_init_script("window.__sent = []; navigator.share = d => { window.__sent.push(d); return Promise.resolve(); }; Math.random = () => .3;")
            q = ctx.new_page(); q.on("pageerror", lambda e: errs.append(str(e)[:160])); q.goto(url + "/", wait_until="load"); q.wait_for_timeout(500); q.evaluate(TO, 1); q.wait_for_timeout(250); q.clock.install(); q.clock.pause_at(q.evaluate("Date.now() + 100") / 1000)
            run = lambda ms: q.clock.run_for(ms); tap = lambda: q.touchscreen.tap(150, 300); press = lambda sel: q.evaluate("s => document.querySelector(s).click()", sel)
            press("#eye .eye-set [data-go]"); q.wait_for_timeout(60); run(8000); late = q.evaluate(SEE); press("#eye .eye-set [data-go]"); run(4800); far_ = q.evaluate(SEE); tap(); run(300); a1 = q.evaluate(SEE)
            q.evaluate(LOWER, 0.03); run(200); still = q.evaluate(SEE); q.evaluate(LOWER, 0.4); run(1600); gone = q.evaluate(SEE)
            check("직접 확인하기: 어른 눈높이", "차가 지나갔습니다" in late["sub"] and far_["lv"] == "" and "어른 눈높이" in far_["sub"] and a1["board"] == f"{round(64 / V - 4.8, 1)}초 전에 보았습니다" and a1["tag"] == f"오는 차 {round(64 - V * 4.8)}m" and a1["down"] and "휴대폰을 아이 눈높이까지 내려" in a1["sub"],
                  f"64m 밖에서 시속 30km로 출발한 차를 4.8초 뒤에 누름 → ‘{a1['board']}’, ‘{a1['tag']}’ · 누르지 않으면 ‘{late['sub'][:10]}’")
            check("직접 확인하기: 휴대폰을 내리면 차가 사라짐", still["lv"] == "눈높이 150cm" and gone["lv"] == "눈높이 110cm" and gone["hot"] and "방금 본 차가 보이지 않습니다" in gone["board"] and gone["tag"] == "가려진 차", f"3cm 흔들림에는 그대로 → 40cm 내리면 {gone['lv']}, ‘{gone['board']}’")
            n = 0
            while "아이 눈높이입니다" not in q.evaluate(SEE)["sub"] and n < 80: run(50); n += 1
            run(500); tap(); run(100); early = q.evaluate(SEE); run(round((39.4 - 8) / V * 1000) - 600); tap(); run(600); end = q.evaluate(SEE); press("#eye [data-told]"); run(50); sent = q.evaluate("window.__sent")
            check("직접 확인하기: 아이 눈높이", "아직 차가 보이지 않습니다" in early["sub"] and end["end"] and end["end"][0] == round(64 / V - 4.8, 1) and abs(end["end"][1] - 8 / V) < 0.11 and f"{end['end'][1]:.1f}초뿐" in end["board"], f"보이기 전에 누르면 ‘{early['sub'][:14]}’ · 8m 앞에서 누름 → ‘{end['board']}’(어른 {end['end'] and end['end'][0]}초)")
            press("#eye .eye-end [data-go]"); run(900); again = q.evaluate(SEE); press('#eye .eye-end a[href="#find"]'); where = lambda: q.evaluate("[location.hash, Math.round(document.querySelector('#find').getBoundingClientRect().top)]"); find = where()
            for _ in range(25):      # 부드럽게 올라가는 동안 기다림
                if abs(find[1]) < 120: break
                time.sleep(.2); run(100); find = where()
            q.evaluate(TO, 1); time.sleep(.2); run(300); back = q.evaluate(SEE)      # 스크롤 알림은 실제 시간에 맞춰 오므로 잠깐 기다림
            check("직접 확인하기: 결과 화면의 단추 세 개", len(sent) == 1 and sent[0]["url"].endswith(a.base + "/eye/") and f"아이 눈높이에서는 {end['end'][1]}초 전에" in sent[0]["text"] and "어른 눈높이" in again["sub"] and find[0] == "#find" and abs(find[1]) < 120 and back["set"] and back["hot"], f"‘{sent[0]['text'][:60] if sent else ''}…’ · ‘우리 아이 가는 길 확인하기’를 누르면 학교 검색으로 이동 · 돌아오면 처음 상태")
            ctx.close()
            kb = b.new_page(viewport={"width": 1440, "height": 900}); kb.on("pageerror", lambda e: errs.append(str(e)[:160])); kb.goto(url + "/", wait_until="load"); kb.wait_for_timeout(500); kb.evaluate(TO, 1); kb.wait_for_timeout(250)
            kb.click("#eye .eye-set [data-go]"); kb.wait_for_timeout(900); y0 = kb.evaluate("scrollY"); kb.keyboard.press("Space"); kb.wait_for_timeout(200); k1 = kb.evaluate(SEE); kb.click("#eye [data-down]"); kb.wait_for_timeout(1900); k2 = kb.evaluate(SEE); kb.close()
            check("직접 확인하기: 키보드", "초 전에 보았습니다" in k1["board"] and k1["y"] == y0 and "아이 눈높이로 낮춰" in k1["sub"] and "보이지 않습니다" in k2["board"], f"스페이스바로 누름(화면은 움직이지 않음) → ‘{k1['board']}’ → ‘{k2['board']}’")
            # ---- 운전자 눈
            ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True); ctx.add_init_script("window.__sent = []; navigator.share = d => { window.__sent.push(d); return Promise.resolve(); }; Math.random = () => .3;")
            q = ctx.new_page(); q.on("pageerror", lambda e: errs.append(str(e)[:160])); q.goto(url + "/", wait_until="load"); q.wait_for_timeout(500); q.evaluate(TO, 1); q.wait_for_timeout(300); press = lambda sel: q.evaluate("s => document.querySelector(s).click()", sel); name = lambda: q.inner_text("#eye h2").replace("\n", " ")
            n0 = name(); press('#eye [data-who="1"]'); q.wait_for_timeout(1200); d1 = q.evaluate(SEE); n1 = name(); spot = q.evaluate("HG.eye.seat.far(1.18, 9)"); q.evaluate(TALL, 150); q.wait_for_timeout(200); d2 = q.evaluate(SEE); q.evaluate(TALL, 122)
            grown = q.evaluate("HG.eye.seat.far(1.58, 9)"); say = [int(re.search(r, t)[1]) for r, t in ((r"운전자에게도 (\d+)m 앞에서야", text), (r"운전석에서 (\d+)m 앞에 와서야", about))]
            check("운전자 눈: 주차된 차에 가려진 아이", "운전자에게도 보이지 않습니다" in d1["board"] and d1["hot"] and d1["tag"] == "가려진 아이" and f"{round(spot)}m 앞에 와서야" in d1["sub"] and "운전자 눈에도" in n1 and say == [round(spot)] * 2 and "아이가 보입니다" in d2["board"] and d2["tag"] == "아이" and grown >= 60,
                  f"키 122cm ‘{d1['sub']}’ (계산값 {spot:.1f}m) · 키 150cm ‘{d2['board']}’")
            q.clock.install(); q.clock.pause_at(q.evaluate("Date.now() + 1000") / 1000); run = lambda ms: q.clock.run_for(ms); tap = lambda: q.touchscreen.tap(150, 300)
            press("#eye .eye-set [data-go]"); q.wait_for_timeout(60); run(1000); tap(); run(100); e1 = q.evaluate(SEE); run(round((45.6 - 8.4) / V * 1000) - 1100); tap(); run(900); e2 = q.evaluate(SEE); press("#eye [data-told]"); run(50); sent = q.evaluate("window.__sent")
            press("#eye .eye-end [data-go]"); run(7000); e3 = q.evaluate(SEE); press('#eye [data-who="0"]'); run(300); e4 = q.evaluate(SEE); got = re.search(r"지나가기 ([\d.]+)초 전에 찾았습니다", e2["board"])
            check("운전자 눈: 직접 찾아보기", "아직 아이가 보이지 않습니다" in e1["sub"] and got and abs(float(got[1]) - 8.4 / V) < 0.11 and e2["tag"] == "아이" and "찾지 못했습니다" in e3["board"] and "아이 눈에는 보이지 않습니다" in e4["board"] and name() == n0,
                  f"45.6m 밖에서 시속 30km로 다가가 8.4m 앞에서 누름 → ‘{e2['board']}’ · 보이기 전에 누르면 ‘{e1['sub'][:16]}’ · 누르지 않으면 ‘{e3['board']}’")
            for path in ("/#driver", "/eye/#driver"):
                k = b.new_page(viewport={"width": 390, "height": 844}); k.on("pageerror", lambda e: errs.append(str(e)[:160])); k.goto(url + path, wait_until="load"); k.wait_for_timeout(1500); e1[path] = k.evaluate(SEE); k.close()
            check("운전자 눈: 주소로 바로 열기", len(sent) == 1 and sent[0]["url"].endswith(a.base + "/eye/#driver") and f"{got[1]}초 전에야" in sent[0]["text"] and all("운전자에게도" in e1[x]["board"] for x in ("/#driver", "/eye/#driver")), "공유한 주소(/eye/#driver)와 첫 화면의 #driver")
            ctx.close()
            # ---- 10m 비우면
            ctx = b.new_context(viewport={"width": 320, "height": 640}, has_touch=True, is_mobile=True); ctx.add_init_script("window.__sent = []; navigator.share = d => { window.__sent.push(d); return Promise.resolve(); }; Math.random = () => .3;")
            q = ctx.new_page(); q.on("pageerror", lambda e: errs.append(str(e)[:160])); q.goto(url + "/", wait_until="load"); q.wait_for_timeout(500); q.evaluate(TO, 1); q.wait_for_timeout(300); n0 = name(); press('#eye [data-who="2"]'); q.wait_for_timeout(2400); r1 = q.evaluate(SEE); n1 = name()
            ten = q.evaluate("() => HG.eye.FAR10.map((v, i) => [v, HG.eye.far((88 + i) / 100, 12.2)])"); room = q.evaluate("innerWidth - 46 - document.querySelector('#eye .eye-who').getBoundingClientRect().right"); ten22 = ten[22][1]
            check("10m 비우면: 가려졌던 차가 보임", r1["board"] == f"{ten22 / V:.1f}초 전부터 차가 보입니다" and not r1["hot"] and r1["tag"] == "오는 차" and f"{round(ten22)}m 앞의 차" in r1["sub"] and "10m를 비우면" in n1 and all(abs(x - y) < 0.06 for x, y in ten) and room >= 0,
                  f"키 122cm {F[122]:g}m → {ten22:.0f}m, {F[122] / V:.1f}초 → {ten22 / V:.1f}초 · 폭 320px에서 버튼 세 개가 자와 겹치지 않음(여유 {room:.0f}px)")
            q.clock.install(); q.clock.pause_at(q.evaluate("Date.now() + 1000") / 1000); press("#eye .eye-set [data-go]"); q.wait_for_timeout(60); run(4800); tap(); run(300); press("#eye [data-down]"); run(1600); r2 = q.evaluate(SEE); n = 0
            while "아이 눈높이입니다" not in q.evaluate(SEE)["sub"] and n < 80: run(50); n += 1
            run(round((39.4 - 25) / V * 1000)); tap(); run(600); r3 = q.evaluate(SEE); press("#eye [data-told]"); run(50); sent = q.evaluate("window.__sent"); press('#eye [data-who="0"]'); run(2500); r4 = q.evaluate(SEE)
            check("10m 비우면: 직접 확인하기", "아이 눈에도 차가 보입니다" in r2["board"] and r3["end"] and abs(r3["end"][1] - 25 / V) < 0.11 and f"{r3['end'][1]:.1f}초가 있습니다" in r3["board"] and f"{F[122] / V:.1f}초뿐입니다" in r3["sub"] and "보이지 않습니다" in r4["board"] and r4["tag"] == "가려진 차" and name() == n0,
                  f"아이 눈높이에서 25m 앞의 차를 보고 누름 → ‘{r3['board']}’ · ‘아이 눈’을 누르면 처음 상태")
            for path in ("/#10m", "/eye/#10m"):
                k = b.new_page(viewport={"width": 390, "height": 844}); k.on("pageerror", lambda e: errs.append(str(e)[:160])); k.goto(url + path, wait_until="load"); k.wait_for_timeout(1500); e1[path] = k.evaluate(SEE); k.close()
            check("10m 비우면: 주소로 바로 열기", len(sent) == 1 and sent[0]["url"].endswith(a.base + "/eye/#10m") and "초 전에 발견했습니다" in sent[0]["text"] and all("초 전부터 차가 보입니다" in e1[x]["board"] for x in ("/#10m", "/eye/#10m")), "공유한 주소(/eye/#10m)와 첫 화면의 #10m")
            ctx.close()
            # ---- 학원 페이지: 우리 아이가 가는 길의 횡단보도
            walks, best = 0, None
            for f in sorted((ROOT / "dist/e").glob("*/index.html")):
                page = f.read_text(encoding="utf-8")
                for sid, part in re.findall(r'<details class="walk" id="(s-[^"]+)"(.*?)(?=<details class="walk"|</main>)', page, re.S):
                    r = json.loads(re.search(r"data-road='([^']+)'", part).group(1))["short"]; n = len(r["x"]); walks += (n > 0) == ("data-eye" in part)
                    if n and (best is None or len(best[2]["x"]) < 2 <= n): best = (f.parent.name, sid, r)
            check("학원 페이지: 횡단보도가 있는 경로마다 버튼", walks == len(R) and best is not None, f"경로 {len(R):,}개 중 신호등 없는 횡단보도가 있는 {sum(1 for r in R if r['short']['unsig']):,}개")
            if best:
                slug, sid, r = best; spot = lambda k: (lambda d: "정문 바로 앞" if d < 10 else f"정문에서 {d:,}m 지점")(round(r["x"][k][0] * r["m"] / r["len"])); wide, seen2 = [], []
                for w, h in ((390, 844), (320, 568), (1440, 900)):
                    ctx = b.new_context(viewport={"width": w, "height": h}, has_touch=w < 900, is_mobile=w < 900); q = ctx.new_page(); q.on("pageerror", lambda e: errs.append(str(e)[:160])); q.goto(f"{url}/e/{slug}/#{sid}", wait_until="load"); q.wait_for_timeout(500)
                    q.evaluate("s => document.querySelector(s).click()", f"#{sid} [data-eye]"); q.wait_for_timeout(400); head = lambda: q.inner_text("#eye h2"); h1, s1 = head(), q.evaluate(SEE); q.wait_for_timeout(3400); s2 = q.evaluate(SEE); h2 = h1
                    wide.append(q.evaluate("() => [...document.querySelectorAll('#eye .eye-top *, #eye .board *')].filter(e => e.offsetWidth && (e.getBoundingClientRect().right > innerWidth + 1 || e.getBoundingClientRect().bottom > innerHeight + 1)).length + Math.max(0, document.querySelector('#eye h2').scrollHeight - 62)"))
                    if len(r["x"]) > 1: q.click("#eye [data-more]"); q.wait_for_timeout(200); h2 = head()
                    if w == 390: q.click("#eye [data-shut]"); q.wait_for_timeout(200); shut = q.evaluate("() => !document.querySelector('#eye').open && 'eye' in document.activeElement.dataset")
                    seen2.append(spot(0) in h1 and s1["lv"] == "눈높이 150cm" and "보입니다" in s1["board"] and s2["lv"] == "눈높이 110cm" and s2["hot"] and s2["set"] and (len(r["x"]) < 2 or spot(1) in h2)); ctx.close()
                check("학원 페이지: 우리 아이가 가는 길의 횡단보도", all(seen2) and shut and not any(wide), f"‘{h1.replace(chr(10), ' ')}’ → ‘{h2.replace(chr(10), ' ')}’ · 열면 저절로 아이 눈높이까지 낮아짐 · 390, 320, 1440px에서 넘치는 글자 {sum(wide)}곳 · 닫으면 누른 버튼으로 돌아옴")
            # ---- 공유한 링크로 열리는 페이지
            solo = [];  page = (ROOT / "dist/eye/index.html").read_text(encoding="utf-8"); og = re.search(r'og:image" content="[^"]*(/og/[^"]+)"', page).group(1)
            for w, h in ((390, 844), (320, 568), (1440, 900)):
                ctx = b.new_context(viewport={"width": w, "height": h}, has_touch=w < 900, is_mobile=w < 900); q = ctx.new_page(); q.on("pageerror", lambda e: errs.append(str(e)[:160])); q.goto(url + "/eye/", wait_until="load"); q.wait_for_timeout(500); s1 = q.evaluate(SEE); q.wait_for_timeout(3400); s2 = q.evaluate(SEE)
                box = q.evaluate("() => { const v = document.querySelector('.eye-view').getBoundingClientRect(), b = document.querySelector('#eye .board').getBoundingClientRect(); return [Math.round(v.bottom - innerHeight), Math.round(b.bottom - innerHeight), document.querySelector('#eye .eye-end a').getAttribute('href')]; }")
                q.click("#eye .eye-set [data-go]"); q.wait_for_timeout(3000); q.keyboard.press("Space"); q.wait_for_timeout(200); s3 = q.evaluate(SEE); ctx.close()
                solo.append(s1["lv"] == "눈높이 150cm" and s2["lv"] == "눈높이 110cm" and s2["set"] and s2["over"] <= 0 and abs(box[0]) <= 2 and box[1] <= 2 and box[2] == a.base + "/#find" and "초 전에 보았습니다" in s3["board"])
            check("공유한 링크로 열리는 페이지(/eye/)", all(solo) and "1.2초" in page and "7초 전부터" in page, f"390, 320, 1440px에서 열면 저절로 아이 눈높이까지 낮아짐 · ‘{s3['board']}’ · 공유 이미지 {og}")
            over = {}
            for w, h in ((390, 844), (320, 568), (1440, 900)):
                pg.set_viewport_size({"width": w, "height": h}); pg.wait_for_timeout(250); pg.evaluate(TO, 0.5); pg.wait_for_timeout(200); over[w] = pg.evaluate(SEE)["over"]
            wb = M.flat(p.chromium.launch(executable_path=exe, args=["--no-sandbox"], ignore_default_args=["--hide-scrollbars"])); wp = wb.new_page(viewport={"width": 1440, "height": 900}); wp.goto(url + "/", wait_until="load"); wp.wait_for_timeout(500)
            bar = wp.evaluate("[innerWidth - document.documentElement.clientWidth, document.querySelector('.eye-view').getBoundingClientRect().right - document.documentElement.clientWidth]"); wb.close()      # 스크롤 막대가 보이는 컴퓨터
            order = pg.evaluate("['.hero', '#how', '#try', '#eye', '#facts'].map(q => document.querySelector(q)).filter(Boolean).map(e => e.getBoundingClientRect().top)")
            check("나오는 순서", order == sorted(order), "두 경로 비교 → 안전경로가 나오기까지 → 자녀 보행로 체험 시뮬레이션 → 아이 눈높이 → 안전경로가 필요한 이유")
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
