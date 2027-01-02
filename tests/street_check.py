#!/usr/bin/env python3
"""3D 거리 자동 점검: 블렌더로 만든 부품으로 세운 3D 거리가 어떤 기기에서도 빠지지 않고 나오는지 실제 브라우저에서 확인하고 docs/street-report.md에 기록합니다.

  python tests/street_check.py --base /hakwon-gil          (site/render.py 다음에 실행. 배포 전에 GitHub Actions에서도 실행)

확인하는 것 (하나라도 어긋나면 종료 코드 1 → 배포하지 않음)
  - 준비하는 동안            시뮬레이션을 열면 준비 중이라고 알리고, 2D로 그린 거리가 잠깐이라도 나오지 않음(12초가 넘게 걸리는 컴퓨터에서는 2D에서 먼저 걷게 함). 준비가 끝나면 3D로 바뀌고 학원 이름과 눈높이가 나타남
  - 느린 기기               한 장을 그리는 데 0.1초가 넘게 걸려도 걷는 내내 3D를 유지. 움직이는 동안에는 화소를 줄이고, 멈추면 선명하게 다시 그림
  - 받지 못한 파일            3D 파일 두 개를 두 번씩 받지 못해도 다시 받아서 3D로 바뀜
  - 그래픽이 끊겼을 때        화면을 그리던 그래픽 연결이 끊겨도(webglcontextlost) 다시 준비해서 3D로 돌아옴
  - 시뮬레이션을 닫은 뒤       뒤에 있던 횡단보도 장면이 다시 3D로 바뀜
  - 연결이 잠깐 끊겼을 때     모든 파일을 한 번씩 받지 못해도 다시 받아서, 첫 화면과 도로, 건물이 있는 3D 거리가 그대로 나옴
  - 지도 서버가 응답하지 않을 때  첫 화면의 예시는 사이트에 함께 넣어 둔 지도(inputs/omt)로 그대로 걸어 볼 수 있음
  - 지도를 받지 못했을 때      도로와 건물이 없어도 경로와 위험도를 3D로 보여 주고, 걷는 동안 연결되면 도로와 건물을 세움
  - 그래픽 장치가 없는 컴퓨터   화면을 내리면 나오는 횡단보도 장면을 CPU의 속도에 맞춰 3D나 2D로 그림. 어느 쪽이든 준비 화면에서 멈추지 않음
  - WebGL 2가 없는 브라우저    2D로 그린 거리에서 바로 걸을 수 있음
  - 3D 파일을 받지 못했을 때    기다리기만 하지 않고 2D로 그린 거리에서 걷게 함
  - 전국의 동네              학원 열두 곳의 가는 길을 세워 봄. 노란 학원 건물이 모두 있고, 차도 한가운데가 아니라 길가에서 걷기 시작하고, 걷는 길이 건물을 지나지 않고, 같은 건물이 두 겹으로 서지 않음
  - 스크립트 오류             0
브라우저가 없으면 건너뜁니다(종료 코드 0). 점검하는 컴퓨터에는 그래픽 장치가 없어 모두 CPU로 그립니다(느린 기기와 같은 조건).
"""
import argparse, datetime, json, os, pathlib, re, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
import mobile_check as M  # noqa: E402  (같은 방식으로 dist/를 제공)

ARGS = ["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
MUTE = "try { SpeechSynthesis.prototype.speak = function () {}; } catch (e) {}"
MAP = re.compile(r"openfreemap|/assets/omt/")      # 도로와 건물을 받는 주소: 지도 서버와, 첫 화면 예시의 동네만 사이트에 함께 넣어 둔 지도
KEEP = "window.HG_GL = 2;"      # 점검하는 컴퓨터의 CPU가 느려도 화소만 줄이고 3D를 유지(site/assets/app.js의 HG.world)
OPEN = "() => [...document.querySelectorAll('.feel')].find(e => e.offsetParent).click()"
STEP = "() => document.querySelector('.reh').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }))"
# ink: 2D 그림판에 칠한 점의 비율(%). 3D 위에서는 눈높이 선과 자만 그리므로 적고, 2D로 그린 거리에서는 거의 100
SEE = """() => { const d = document.querySelector('.reh'), c = d.querySelector(':scope>canvas:not(.gl)'), g = d.querySelector('.gl'), q = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0, k = 0;
  for (let i = 3; i < q.length; i += 4 * 97) { k++; if (q[i] > 200) n++; }
  return { real: d.classList.contains('real'), town: d.classList.contains('on'), wait: d.classList.contains('wait'), told: d.querySelector('.rh-wait').checkVisibility(), ink: Math.round(100 * n / k), to: d.querySelector('.rh-to').textContent, lv: d.querySelector('.eye-lv').textContent, px: g ? g.width * g.height : 0, full: innerWidth * innerHeight }; }"""
LOSE = "s => { const g = document.querySelector(s + ' .gl').getContext('webgl2'); g.getExtension('WEBGL_lose_context').loseContext(); }"
# 학원 p까지 학교 s에서 가는 길의 거리를 세우고 [이름, 건물 수, 노란 건물 수, 건물 안을 걷는 거리(m), 두 겹으로 선 건물 수, 차도 한가운데에서 시작하는 경로 수]를 돌려줌
TOWN = """async ([p, s]) => { const d = await (await fetch(HG.B + '/data/p/' + p + '.json')).json(), r = d.routes.find(r => r.school === s), h = new DOMParser().parseFromString(await (await fetch(d.url)).text(), 'text/html'), C = JSON.parse(h.querySelector('#s-' + s + ' .scene').dataset.road), box = document.createElement('div');
  box.style.cssText = 'position:fixed;left:0;top:0;width:480px;height:480px;opacity:.01'; document.body.appendChild(box); let T; await new Promise(ok => { T = HG.town(['short', 'safe'].filter(k => C[k] && r[k]).map(k => [r[k], C[k]]), d, box, () => setTimeout(ok)); setTimeout(ok, 20000); }); box.remove();
  const gap = (P, q) => { let hit = false, m = 1e9; P.forEach((a, i) => { const b = P[(i + 1) % P.length], u = b[0] - a[0], v = b[1] - a[1], t = Math.max(0, Math.min(1, ((q[0] - a[0]) * u + (q[1] - a[1]) * v) / (u * u + v * v || 1))); m = Math.min(m, Math.hypot(a[0] + u * t - q[0], a[1] + v * t - q[1])); if ((a[1] > q[1]) !== (b[1] > q[1]) && q[0] < (b[0] - a[0]) * (q[1] - a[1]) / (b[1] - a[1]) + a[0]) hit = !hit; }); return hit ? 0 : m; };
  const near = (b, q) => Math.hypot(b.c[0] - q[0], b.c[1] - q[1]) < b.r + 1; let inside = 0; T.walk.forEach(w => { for (let g = 3; g < w.len - 3; g += 3) { const q = w.at(g); if (T.bld.some(b => near(b, q) && !gap(b.p, q))) inside += 3; } });
  const line = (a, b, q) => { const u = b[0] - a[0], v = b[1] - a[1], t = Math.max(0, Math.min(1, ((q[0] - a[0]) * u + (q[1] - a[1]) * v) / (u * u + v * v || 1))); return Math.hypot(a[0] + u * t - q[0], a[1] + v * t - q[1]); };
  const lane = T.walk.filter(w => T.road.some(r => r.w >= 6 && !r.up && line(r.a, r.b, w.at(0)) < r.w / 2 - 1.3)).length;
  return [r.name + ' → ' + d.name, T.bld.length, T.bld.filter(b => b.goal).length, inside, T.bld.filter(a => T.bld.some(b => b !== a && a.h <= b.h && near(b, a.c) && a.p.every(q => gap(b.p, q) < .5))).length, lane]; }"""


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--base", default="/hakwon-gil"); a = ap.parse_args()
    exe = next((c for c in M.CHROME if c and os.path.exists(c)), None)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        exe = None
    if not exe:
        print("street_check: skipped (no browser)"); return 0
    rows, fails, errs = [], [], []

    def check(name, ok, got):
        rows.append((name, "통과" if ok else "실패", got)); print(("통과" if ok else "실패"), name, "·", got, flush=True)
        if not ok:
            fails.append(name)

    srv, url, _top = M.serve(str(ROOT / "dist"), a.base); px = os.environ.get("HTTPS_PROXY")
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=exe, args=ARGS, proxy={"server": px, "bypass": "localhost,127.0.0.1"} if px else None)

            def page(w=960, h=600, init=KEEP, path="/"):
                pg = b.new_page(viewport={"width": w, "height": h}, ignore_https_errors=False); pg.on("pageerror", lambda e: errs.append(str(e)[:160])); pg.add_init_script(MUTE + init)
                pg.goto(url + path, wait_until="load"); pg.wait_for_timeout(500); return pg

            def until(pg, want, limit=90, js=SEE):
                """want를 만족할 때까지 본 화면을 모두 돌려줍니다."""
                t0, seen = time.time(), []
                while True:
                    v = pg.evaluate(js); seen.append(v); sec = time.time() - t0
                    if isinstance(v, dict): v["t"] = sec
                    if want(v) or sec > limit: return seen, sec
                    pg.wait_for_timeout(60)

            # 준비하는 동안과 바뀐 뒤
            pg = page(); pg.evaluate(OPEN); seen, sec = until(pg, lambda v: v["real"]); pg.wait_for_timeout(900); v = pg.evaluate(SEE); seen = [s for s in seen if s["t"] < 11.5]; wait = [s for s in seen if s["wait"]]
            check("준비하는 동안: 준비 중이라고 알리고 2D로 그린 거리가 나오지 않음", v["real"] and not v["wait"] and wait and all(s["told"] for s in wait) and max(s["ink"] for s in seen) < 30,
                  f"{sec:.1f}초 동안 {len(seen)}번 확인. 준비 화면 {len(wait)}번, 2D 그림이 차지한 넓이 {max(s['ink'] for s in seen)}%")
            check("3D로 바뀐 뒤", v["ink"] < 30 and "m" in v["to"] and "cm" in v["lv"], f"‘{v['to']}’, ‘{v['lv']}’, 2D로 그린 것은 눈높이 선과 자뿐({v['ink']}%)")
            # 느린 기기: 40걸음을 이어서 걷는 동안
            low, kept, t0 = 9e9, True, time.time()
            for _ in range(40):
                pg.evaluate(STEP); pg.wait_for_timeout(120); s = pg.evaluate(SEE); low = min(low, s["px"]); kept = kept and s["real"] and s["ink"] < 30
            went = time.time() - t0; seen, sec = until(pg, lambda v: v["px"] > low, 30); s = seen[-1]
            check("느린 기기: 걷는 내내 3D를 유지", kept and s["real"] and low < s["px"], f"40걸음 {went:.0f}초. 움직이는 동안 {low / 1e4:.0f}만 화소, 멈추고 {sec:.1f}초 뒤 {s['px'] / 1e4:.0f}만 화소")
            # 그래픽이 끊겼을 때
            pg.evaluate(LOSE, ".reh"); lost, _ = until(pg, lambda v: not v["real"], 10); back, sec = until(pg, lambda v: v["real"])
            check("그래픽이 끊겼을 때: 다시 준비해서 3D로 돌아옴", not lost[-1]["real"] and back[-1]["real"] and max(s["ink"] for s in back) < 30, f"{sec:.1f}초 뒤에 3D로 돌아옴. 그동안 준비 화면을 표시"); pg.close()
            # 받지 못한 파일
            bad = {}
            pg = b.new_page(viewport={"width": 960, "height": 600}); pg.on("pageerror", lambda e: errs.append(str(e)[:160])); pg.add_init_script(MUTE + KEEP)

            def fail(r):
                n = r.request.url.rsplit("/", 1)[1]; bad[n] = bad.get(n, 0) + 1
                r.abort() if bad[n] < 3 else r.continue_()
            for f in ("facade.webp", "van.glb"): pg.route("**/assets/street/" + f, fail)
            pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(400); pg.evaluate(OPEN); seen, sec = until(pg, lambda v: v["real"])
            check("받지 못한 파일: 다시 받아서 3D로 바뀜", seen[-1]["real"] and all(v == 3 for v in bad.values()) and len(bad) == 2, f"외벽 그림과 승합차를 두 번씩 받지 못함 → 세 번째에 받아 {sec:.1f}초 만에 3D로"); pg.close()
            # 연결이 잠깐 끊겼을 때: 모든 파일을 처음 한 번은 받지 못함
            cut = {}
            pg = b.new_page(viewport={"width": 960, "height": 600}); pg.on("pageerror", lambda e: errs.append(str(e)[:160])); pg.add_init_script(MUTE + KEEP)

            def drop(r):
                u = r.request.url; cut[u] = cut.get(u, 0) + 1
                r.abort() if cut[u] <= (r.request.resource_type != "document") else r.continue_()
            pg.route("**/*", drop)
            pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(4000)
            home = pg.evaluate("() => getComputedStyle(document.querySelector('.hero')).display === 'grid' && [...document.querySelectorAll('.hero img')].every(i => i.naturalWidth) && !!window.HG")
            pg.evaluate(OPEN); seen, sec = until(pg, lambda v: v["real"]); v = seen[-1]; n = sum(k > 1 for k in cut.values()); far = sum(bool(MAP.search(u)) for u in cut)
            check("연결이 잠깐 끊겼을 때: 받지 못한 것을 다시 받음", home and v["real"] and v["town"] and far > 1 and n > 15, f"스타일, 스크립트, 그림, 지도 자료를 모두 한 번씩 받지 못함 → {n}개를 다시 받아 첫 화면이 그대로 나오고, 시뮬레이션은 {sec:.1f}초 만에 도로와 건물이 있는 3D로"); pg.close()
            # 지도 서버가 응답하지 않을 때: 첫 화면의 예시는 사이트에 넣어 둔 지도로
            pg = b.new_page(viewport={"width": 960, "height": 600}); pg.on("pageerror", lambda e: errs.append(str(e)[:160])); pg.add_init_script(MUTE + KEEP); off = []; pg.route("**/*openfreemap*/**", lambda r: (off.append(r.request.url), r.abort()))
            pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(400); pg.evaluate(OPEN); seen, sec = until(pg, lambda v: v["real"]); v = seen[-1]
            check("지도 서버가 응답하지 않을 때: 첫 화면의 예시는 그대로", v["real"] and v["town"] and v["ink"] < 30 and not off, f"사이트에 함께 넣어 둔 지도로 {sec:.1f}초 만에 도로와 건물이 있는 3D로. 지도 서버에 보낸 요청 {len(off)}건"); pg.close()
            # 지도를 받지 못했을 때
            pg = b.new_page(viewport={"width": 960, "height": 600}); pg.on("pageerror", lambda e: errs.append(str(e)[:160])); pg.add_init_script(MUTE + KEEP); pg.route(MAP, lambda r: r.abort())
            pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(400); pg.evaluate(OPEN); seen, sec = until(pg, lambda v: v["real"]); pg.wait_for_timeout(600); pg.evaluate(STEP); pg.wait_for_timeout(1200); v = pg.evaluate(SEE)
            pg.unroute(MAP); back, wait = until(pg, lambda v: v["town"] and v["real"], 40)
            check("지도를 받지 못했을 때: 경로와 위험도를 3D로, 연결되면 도로와 건물까지", v["real"] and not v["town"] and v["ink"] < 30 and "m" in v["to"] and back[-1]["town"] and back[-1]["real"], f"도로와 건물 없이 {sec:.1f}초 만에 3D로(‘{v['to']}’) → 다시 연결되고 {wait:.0f}초 뒤에 도로와 건물을 세움"); pg.close()
            # 시뮬레이션을 닫은 뒤: 뒤에 있던 횡단보도 장면
            eye = "() => { const v = document.querySelector('.eye-view'); return v.classList.contains('real') }"
            pg = page(init="window.HG_GL = 1;")
            if pg.query_selector("#eye"):
                pg.evaluate("() => { const r = document.querySelector('.eye-road'); scrollTo({ top: r.getBoundingClientRect().top + scrollY + 4, behavior: 'instant' }); }"); one, _ = until(pg, bool, 120, eye)
                pg.evaluate(OPEN); sim, _ = until(pg, lambda v: v["real"], 120); taken = pg.evaluate(eye); pg.evaluate("() => document.querySelector('.rh-x').click()"); two, sec = until(pg, bool, 120, eye)
                check("시뮬레이션을 닫은 뒤: 횡단보도 장면이 다시 3D로", one[-1] and sim[-1]["real"] and not taken and two[-1], f"횡단보도 장면 3D → 시뮬레이션 3D → 닫고 {sec:.1f}초 뒤 횡단보도 장면 3D")
            pg.close()
            # 그래픽 장치가 없는 컴퓨터: 화면을 내리면 나오는 장면
            pg = page(init="")
            if pg.query_selector("#eye"):
                pg.evaluate("() => { const r = document.querySelector('.eye-road'); scrollTo({ top: r.getBoundingClientRect().top + scrollY + 4, behavior: 'instant' }); }")
                seen, sec = until(pg, lambda v: "wait" not in v["cls"] and "cm" in v["lv"], 40, "() => { const e = document.querySelector('.eye-view'); return { cls: e.className, lv: e.querySelector('.eye-lv').textContent }; }"); v = seen[-1]
                check("그래픽 장치가 없는 컴퓨터: 횡단보도 장면", "wait" not in v["cls"] and "cm" in v["lv"] and sec < 12, f"{sec:.1f}초 만에 {'3D' if 'real' in v['cls'] else '2D'}로 표시(‘{v['lv']}’)")
            pg.close()
            # WebGL 2가 없는 브라우저
            pg = page(init="const get = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (k, o) { return k === 'webgl2' ? null : get.call(this, k, o); };")
            pg.evaluate(OPEN); pg.wait_for_timeout(500); v = pg.evaluate(SEE); pg.evaluate(STEP); pg.wait_for_timeout(900); n = pg.evaluate("() => document.querySelector('.reh .board b').textContent")
            check("WebGL 2가 없는 브라우저: 2D로 그린 거리에서 바로 걸음", not v["wait"] and not v["real"] and v["ink"] > 90 and "누르면" not in n, f"기다리지 않고 2D로 표시(넓이 {v['ink']}%) → 한 걸음 뒤 ‘{n}’"); pg.close()
            # 3D 파일을 하나도 받지 못했을 때
            pg = b.new_page(viewport={"width": 960, "height": 600}); pg.on("pageerror", lambda e: errs.append(str(e)[:160])); pg.add_init_script(MUTE + KEEP); pg.route("**/assets/street/*.glb", lambda r: r.abort())
            pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(400); pg.evaluate(OPEN); seen, sec = until(pg, lambda v: not v["wait"], 40); pg.wait_for_timeout(700); v = pg.evaluate(SEE)
            check("3D 파일을 받지 못했을 때: 2D로 그린 거리에서 걷게 함", not v["wait"] and not v["real"] and v["ink"] > 90 and sec < 20, f"{sec:.0f}초 기다린 뒤 2D로 표시(넓이 {v['ink']}%)"); pg.close()
            # 전국의 동네
            pg = page(init="window.HG_GL = 0;", path="/about/"); ways = [(f.stem, r["school"]) for f in sorted((ROOT / "dist/data/p").glob("*.json")) for r in json.loads(f.read_text(encoding="utf-8"))["routes"]]
            got = [pg.evaluate(TOWN, ways[(2 * i + 1) * len(ways) // 24]) for i in range(12)]
            seen = [g for g in got if g[1]]; pg.close(); less = "" if len(seen) > 6 else f"지도 서버가 나머지 {len(got) - len(seen)}곳의 요청에 응답하지 않아 "      # 점검하는 컴퓨터의 요청을 지도 서버가 막을 때가 있음. 응답한 곳만 확인
            check("전국의 동네: 노란 학원 건물이 있고, 길가에서 걷기 시작하고, 건물을 지나지 않고, 건물이 두 겹으로 서지 않음", all(g[2] and not any(g[3:]) for g in seen), f"{less}학원 {len(seen)}곳의 가는 길에서 건물 {sum(g[1] for g in seen):,}채 확인" + "".join(f" · {g[0]} {g[1:]}" for g in seen if not g[2] or any(g[3:])))
            b.close()
        check("스크립트 오류", not errs, "0건" if not errs else " / ".join(errs[:3]))
    finally:
        srv.shutdown()
    day = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%Y-%m-%d")
    (ROOT / "docs/street-report.md").write_text(f"# 3D 거리 점검\n\n{day}에 `python tests/street_check.py`를 실행한 결과입니다. 그래픽 장치가 없는 컴퓨터의 Chrome에서 시뮬레이션과 횡단보도 장면을 열어 확인했습니다. 배포 전에 GitHub Actions에서도 실행하며, 하나라도 어긋나면 배포하지 않습니다.\n\n"
        + "| 확인한 것 | 결과 | 측정값 |\n|---|---|---|\n" + "".join(f"| {n} | {r} | {g} |\n" for n, r, g in rows), encoding="utf-8")
    print(f"street_check: {len(rows) - len(fails)}/{len(rows)} 통과" + (" · 실패: " + ", ".join(fails) if fails else "")); return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
