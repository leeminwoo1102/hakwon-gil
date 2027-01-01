#!/usr/bin/env python3
"""README에 사용하는 화면 이미지를 촬영합니다. dist/를 실제 브라우저(Chromium)에서 열어 찍은 화면만 사용하며, 직접 그리거나 수정하지 않습니다.

  python tools/shots.py            (site/render.py, view3d/assemble.py 다음에 실행. playwright와 Pillow 필요)
  python tools/shots.py --sheets   (휴대폰 화면은 다시 찍지 않고 docs/에 있는 이미지로 묶음만 다시 생성)
  python tools/shots.py --desk     (넓은 화면 이미지만: desk.jpg, widths.jpg, map.gif, eye.gif, driver.gif, walk.gif)
  python tools/shots.py --style    (지도 스타일 예시만: model-style.jpg. tools/map_style.py 다음에 실행)
  python tools/shots.py --share    (공유 이미지와 첫 화면의 그림만: site/eye-share.png, site/walk-share.png, site/assets/walk.jpg)

만드는 이미지
  docs/mobile-1-first.jpg … mobile-14-walk.jpg   390×844(배율 2) 휴대폰 화면 14장
  docs/phone.jpg    그중 5장을 나란히 배치: 첫 화면, 1번을 고른 뒤, 자녀 보행로 체험 시뮬레이션, 안전경로가 필요한 이유, AI 답변 집계와 출처
  docs/desk.jpg     넓은 화면(1440×900) 4장: 첫 화면, 위험 구간을 걷는 화면, 이번 주 경로 전체, 지역으로 찾기
  docs/two-eyes.jpg 시뮬레이션의 ‘이 장면 공유하기’를 눌러 받은 그림: 같은 횡단보도를 어른 눈높이와 아이 눈높이로 본 모습(크기만 줄임)
  docs/school-map.jpg   넓은 화면의 학교 페이지: 정문에서 걸어갈 수 있는 AI 추천 학원과 모든 경로
  docs/widths.jpg   폭 320, 768, 1280에서 연 첫 화면(320은 한 열, 720부터 두 열)
  docs/map.gif      넓은 화면에서 첫 화면을 사용하는 모습: 건물과 두 경로가 나타나고, 번호를 골라 답을 확인한 뒤 화면을 내려 걸어감.
                    브라우저 시계를 한 장에 0.1초씩 움직이며 촬영하므로, 컴퓨터가 느려도 움직임은 실제 속도와 같음
  docs/eye.gif      첫 화면의 #eye: 화면을 내리면 눈높이가 150cm에서 110cm로 낮아지고, 보이던 차가 주차된 차에 가려지는 모습. 이어서 ‘직접 확인하기’: 차가 보이는 순간 화면을 누름
  docs/driver.gif   첫 화면의 #eye에서 ‘운전자 눈’: 주차된 차에 가려진 아이. 이어서 ‘직접 찾아보기’: 시속 30km로 다가가다가 아이가 보이는 순간 화면을 누름
  docs/walk.gif     ‘집에서 미리 걸어 보기’(자녀 보행로 체험 시뮬레이션): 정문에서 아이 눈높이로 걸어가다가, 신호등 없는 횡단보도에서 차가 주차된 차에 가려지는 모습. 이어서 안전경로로 학원에 도착
  docs/model-style.jpg   docs/asphalt-model-style.json 하나로 표시한 네 곳(일산, 서울, 맨해튼, 파리)
  docs/demo.gif     휴대폰에서 첫 화면을 사용하는 모습(390×760): 갈림길까지 걸어가 1번을 고르고, 최단경로를 끝까지 걸은 뒤 안전경로로 다시 걸어감

가로 넘침, 누르는 요소의 높이, 첫 화면 배치 같은 측정값은 tests/mobile_check.py가 docs/mobile-report.md에 기록합니다.
"""
import base64, io, json, os, pathlib, shutil, subprocess, sys, tarfile, tempfile, time

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
import mobile_check as M  # noqa: E402  (같은 방식으로 dist/를 제공)

DOCS = ROOT / "docs"
BG, INK, EDGE = (233, 234, 236), (0, 0, 0), (120, 124, 130)
WEBGL = ["--no-sandbox", "--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--enable-webgl"]      # GPU가 없는 컴퓨터에서도 지도를 표시
TO = """([sel, m, lane]) => { const s = document.querySelector(sel + ' .sheet'), r = s.getBoundingClientRect(), R = JSON.parse(document.querySelector(sel).dataset.road), k = r.width / R.w;
  window.scrollTo(0, r.top + scrollY + (R.y0 + (R.y1 - R.y0) * m / R.short.len) * k - innerHeight * 0.46); }"""


def squeeze(path):
    """gifsicle이 있으면 눈에 띄지 않을 만큼만 용량을 줄입니다(없으면 그대로 둡니다)."""
    exe = os.environ.get("GIFSICLE") or shutil.which("gifsicle")
    if exe:
        subprocess.run([exe, "-O3", "--lossy=40", str(path), "-o", str(path)], check=True)
    print("saved", path.name, os.path.getsize(path), "bytes")


def shot(pg):
    return Image.open(io.BytesIO(pg.screenshot())).convert("RGB")


def freeze(pg):
    """브라우저 시계를 멈춥니다. 이때부터는 run_for로 움직인 만큼만 시간이 흐릅니다(그냥 두면 촬영하는 동안에도 실제 시간이 흘러 움직임이 빨라짐)."""
    pg.clock.pause_at(pg.evaluate("Date.now() + 3000") / 1000)


def phones(b, url):
    """휴대폰 화면 14장을 서비스를 사용하는 순서대로 촬영합니다."""
    host = "http://" + url.split("/")[2]
    save = lambda pg, name: (shot(pg).save(DOCS / name, quality=76), print("saved", name))
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    pg = ctx.new_page()
    pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(1200); save(pg, "mobile-1-first.jpg")
    R = json.loads(pg.get_attribute("#scene", "data-road")); hot = R["short"]["hot"][0]
    place = pg.locator("#example .walk").get_attribute("data-url"); school = pg.locator("#example .fine a").first.get_attribute("href")
    asks = "ask" in (pg.get_attribute("#scene", "class") or "")
    (DOCS / ".asks").write_text("1" if asks else "")      # 묶음 이미지의 설명을 맞춤(--sheets로 따로 묶을 때도)
    if asks:      # 먼저 묻는 주: ②는 1번(최단경로)을 고른 화면(위험 구간과 정답 표시). ③은 안전경로를 누른 화면(안내판이 정답을 3.2초 보여 준 뒤 이동 안내로 돌아온 다음)
        pg.evaluate("(() => { const p = document.querySelector('#scene .say'); scrollTo(0, p.getBoundingClientRect().top + scrollY - 14); })()"); pg.wait_for_timeout(400)      # 정답의 큰 글자가 맨 위에 오는 위치
        pg.click("#scene .plate[data-r=short]"); pg.wait_for_timeout(1600); save(pg, "mobile-2-walk.jpg")
        pg.wait_for_timeout(1400); pg.click("#scene .plate[data-r=safe]"); pg.wait_for_timeout(700); save(pg, "mobile-3-detour.jpg")
    else:
        pg.evaluate(TO, ["#scene", (hot[0] + hot[1]) / 2, "short"]); pg.wait_for_timeout(500); save(pg, "mobile-2-walk.jpg")
        pg.click("#scene .plate[data-r=safe]"); pg.wait_for_timeout(500); save(pg, "mobile-3-detour.jpg")
    pg.click("#scene .plate[data-r=short]")
    try:  # 같은 경로의 3D 지도(타일은 외부에서 받음. 받지 못하면 이전 이미지를 유지)
        pg.evaluate("document.querySelector('#loc').scrollIntoView({block: 'center'})"); pg.wait_for_selector(".loc.on:not(.opening)", timeout=60000); pg.wait_for_timeout(5000); save(pg, "mobile-10-model.jpg")
    except Exception as e:
        print("skip mobile-10-model.jpg:", str(e).splitlines()[0])
    pg.evaluate("document.querySelector('#walks').scrollIntoView()"); pg.wait_for_function("document.querySelector('#walks').classList.contains('walked')", timeout=60000); pg.wait_for_timeout(500); save(pg, "mobile-11-all.jpg")
    pg.evaluate("document.querySelector('#facts h2').scrollIntoView(); scrollBy(0, -14)"); pg.wait_for_timeout(400); save(pg, "mobile-12-why.jpg")
    # AI 답변 집계표: 표와 설명 문단, 출처 줄이 함께 보이도록. 표가 없는 주에는 구역의 시작부터
    pg.evaluate("""(() => { const t = document.querySelector('#more .tbl.said'); if (!t) { document.querySelector('#more').scrollIntoView(); scrollBy(0, -8); return; }
      let s = t.nextElementSibling; while (s && !s.classList.contains('src')) s = s.nextElementSibling;
      const top = t.getBoundingClientRect().top + scrollY - 8, need = s ? s.getBoundingClientRect().bottom + scrollY - innerHeight + 16 : top;
      scrollTo(0, Math.max(top, need)); })()""")      # 표의 마지막 줄(전체)과 그 아래 출처 줄이 화면 안에 들어오도록
    pg.wait_for_timeout(400); save(pg, "mobile-4-facts.jpg")
    pg.goto(host + school, wait_until="load"); pg.wait_for_timeout(900)
    pg.evaluate("document.querySelector('#rows').scrollIntoView(); window.scrollBy(0,-150)"); pg.wait_for_timeout(300); save(pg, "mobile-5-school.jpg")
    pg.goto(host + place, wait_until="load"); pg.wait_for_timeout(900)
    sid = place[place.index("#") + 1:]
    pg.evaluate(f"document.getElementById('{sid}').scrollIntoView(); window.scrollBy(0,-12)"); pg.wait_for_timeout(500); save(pg, "mobile-6-place.jpg")
    art = pg.locator(f"#{sid}")
    art.locator(".sub", has_text="이렇게 준비해 보세요").scroll_into_view_if_needed(); pg.evaluate("window.scrollBy(0,250)"); pg.wait_for_timeout(300); save(pg, "mobile-7-next.jpg")
    home_walk(b, url, save); eye_phone(b, url, save)
    pg.goto(url + "/go/", wait_until="load"); pg.wait_for_selector("#goDemo:not([disabled])"); pg.click("#goDemo")
    pg.wait_for_function("document.getElementById('goBoard').className.includes('hot')", timeout=60000); pg.wait_for_timeout(600); save(pg, "mobile-9-go.jpg")
    ctx.close()


def home_walk(b, url, save):
    """집에서 미리 걸어 보기: 아이 눈높이로 걸어가 사고 위험 구간에 들어선 화면과, 첫 신호등 없는 횡단보도에서 왼쪽을 보고 아이 눈높이로 내려 차가 가려진 화면."""
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    ctx.add_init_script("navigator.canShare = () => true; navigator.share = d => { const f = new FileReader(); f.onload = () => { window.__pic = f.result.split(',')[1]; }; f.readAsDataURL(d.files[0]); return Promise.resolve(); };"); pg = ctx.new_page()      # 공유하는 그림을 파일로 받음
    try:  # 지도 타일은 외부에서 받음. 받지 못하면 이전 이미지를 유지
        pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(900)
        pg.evaluate("document.querySelector('#scene .plate[data-r=short]') && document.querySelector('#scene .plate[data-r=short]').click()"); pg.wait_for_timeout(700)
        pg.evaluate("[...document.querySelectorAll('.feel')].find(e => e.offsetParent).click()"); pg.wait_for_selector(".reh.on", timeout=60000); pg.wait_for_timeout(1500)
        face = lambda a: pg.evaluate("a => window.dispatchEvent(new DeviceOrientationEvent('deviceorientation', { alpha: a, beta: 55, gamma: 0 }))", a); face(0)
        tap = lambda: (pg.evaluate("document.querySelector('.reh').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }))"), pg.wait_for_timeout(120))
        for _ in range(int((json.loads(pg.get_attribute("#scene", "data-road"))["short"]["x"][0][0] - 9) // 5)): tap()      # 첫 횡단보도 10m 앞: 사고 위험 구간에 들어선 화면
        pg.wait_for_timeout(2500); save(pg, "mobile-14-walk.jpg")
        for _ in range(120):
            if not pg.evaluate("document.querySelector('.rh-look').hidden"): break
            tap()
        pg.wait_for_timeout(1200)
        for a in (14, 30, 48, 62, 72): face(a); pg.wait_for_timeout(120)
        pg.wait_for_timeout(1500); pg.click(".rh-do"); pg.wait_for_timeout(2600); save(pg, "mobile-8-home.jpg")
        pg.click(".rh-shot"); pg.wait_for_selector(".rh-pic button"); pg.click(".rh-pic button"); pg.wait_for_function("window.__pic", timeout=20000); im = Image.open(io.BytesIO(base64.b64decode(pg.evaluate("window.__pic")))).convert("RGB")
        im.resize((560, 700), Image.LANCZOS).save(DOCS / "two-eyes.jpg", quality=92, optimize=True); print("saved docs/two-eyes.jpg")
    except Exception as e:
        print("skip mobile-8-home.jpg:", str(e).splitlines()[0])
    ctx.close()


def desk(b, url):
    """넓은 화면 4장. 지도 타일은 외부에서 받습니다."""
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR"); pg = ctx.new_page(); out = []
    pg.goto(url + "/", wait_until="load")
    pg.wait_for_selector(".loc.on:not(.opening)", timeout=60000); pg.wait_for_timeout(2500)
    out.append((shot(pg), "① 첫 화면: 실제 동네 지도에서 두 경로를 비교하고, 어느 길로 보낼지 묻습니다"))
    R = json.loads(pg.get_attribute("#scene", "data-road")); hot = R["short"]["hot"][0]
    pg.click("#scene .plate[data-r=short]"); pg.wait_for_timeout(1500)
    pg.evaluate(TO, ["#scene", hot[0] + (hot[1] - hot[0]) * 0.35, "short"]); pg.wait_for_timeout(5000)
    out.append((shot(pg), "② 화면을 내리면 아이가 걸어가고 지도도 함께 움직입니다(위험 구간 진입)"))
    pg.evaluate("document.querySelector('#walks').scrollIntoView()"); pg.wait_for_function("document.querySelector('#walks').classList.contains('walked')", timeout=60000); pg.wait_for_timeout(500)
    n = pg.locator("#walks h3").inner_text().replace("\n", " ")
    out.append((shot(pg), "③ 이번 주 최단경로 전체를 정문 한 점에 모은 그림. 붉은 선이 사고 위험 구간입니다"))
    pg.evaluate("document.querySelector('#regions').scrollIntoView()"); pg.wait_for_timeout(700)
    out.append((shot(pg), "④ 지역으로 찾기: 붉은 막대는 학원 앞이 위험한 학원의 비율입니다"))
    school = pg.locator("#example .fine a").first.get_attribute("href"); ctx.close(); print("desk:", n)
    ctx = b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR"); pg = ctx.new_page()      # 학교 페이지: 정문에서 걸어갈 수 있는 AI 추천 학원과 모든 경로
    pg.goto("http://" + url.split("/")[2] + school, wait_until="load"); pg.wait_for_selector("figure.fanbox.live", timeout=60000); pg.wait_for_timeout(4000)
    shot(pg).save(DOCS / "school-map.jpg", quality=84); print("saved school-map.jpg"); ctx.close()
    return out


def stage_gif(b, url, size=(800, 500), step=100):
    """넓은 화면에서 첫 화면을 열고 걷는 과정을 docs/map.gif로 만듭니다. 브라우저 시계를 step ms씩 움직입니다."""
    ctx = b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR"); pg = ctx.new_page(); pg.clock.install(); frames = []

    def snap(n=1, ms=step):
        for _ in range(n):
            pg.clock.fast_forward(ms // 2); pg.clock.fast_forward(ms // 2)
            frames.append(Image.open(io.BytesIO(pg.screenshot(type="jpeg", quality=88))).convert("RGB").resize(size, Image.LANCZOS))

    pg.goto(url + "/", wait_until="load")
    for _ in range(400):                                       # 지도를 받는 동안은 촬영하지 않음
        pg.clock.run_for(20); time.sleep(0.03)
        if "on" in (pg.get_attribute("#loc", "class") or "").split():
            break
    freeze(pg)
    for _ in range(80):
        snap()
        if "opening" not in (pg.get_attribute("#loc", "class") or ""):
            break
    snap(12)
    pg.click("#scene .plate[data-r=short]"); snap(18)          # 1번 선택: 위험 구간과 지도의 위험 격자 표시
    y0 = pg.evaluate("scrollY")
    end = pg.evaluate("""() => { const s = document.querySelector('#scene .sheet'), r = s.getBoundingClientRect(), R = JSON.parse(document.querySelector('#scene').dataset.road), k = r.width / R.w;
        return Math.round(r.top + scrollY + R.y1 * k - innerHeight * 0.46); }""")
    for i in range(1, 61):
        pg.evaluate(f"window.scrollTo(0, {y0 + (end - y0) * i / 60})"); snap()
    snap(10)
    ctx.close()
    seen = frames[::9]; mosaic = Image.new("RGB", (size[0], size[1] * len(seen)))
    for i, f in enumerate(seen):
        mosaic.paste(f, (0, size[1] * i))
    pal = mosaic.quantize(colors=48, method=Image.MEDIANCUT); q = [f.quantize(palette=pal, dither=Image.NONE) for f in frames]
    q[0].save(DOCS / "map.gif", save_all=True, append_images=q[1:], duration=step, loop=0, optimize=False, disposal=1)
    squeeze(DOCS / "map.gif")


EYE = """p => { const r = document.querySelector('.eye-road'); scrollTo({ top: r.getBoundingClientRect().top + scrollY + (r.offsetHeight - innerHeight) * p, behavior: 'instant' }); }"""


def eye_test(pg, keep=lambda ms: None, grown=44, kid=6):
    """첫 화면의 ‘직접 확인하기’를 차례대로 실행합니다. 차가 grown m 앞에 있을 때 어른 눈높이에서 한 번, kid m 앞에 있을 때 아이 눈높이에서 한 번 누릅니다.
    (아이 눈높이에서는 9.8m 앞부터 보이므로 6m는 보이고 나서 0.45초 뒤) Math.random()을 0으로 고정해 두어야 합니다. 브라우저 시계를 0.1초씩 움직이며 keep(보여 줄 시간 ms)을 부릅니다."""
    V = 30 / 3.6; now = lambda: pg.evaluate("document.querySelector('#eye .board span').textContent"); pg.clock.install(); freeze(pg)
    press = lambda sel: pg.evaluate("s => document.querySelector(s).click()", sel); tap = lambda: pg.evaluate("document.querySelector('#eye canvas').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }))")

    def run(ms, show=True):
        for _ in range(round(ms / 100)):
            pg.clock.run_for(100)
            if show: keep(100)
    press("#eye .eye-set [data-go]"); run((64 - grown) / V * 1000); tap(); run(500); keep(1200)
    press("#eye [data-down]"); run(1200); keep(1500); run(2200, False)
    for _ in range(40):      # 아이 눈높이에서 차가 다시 출발할 때까지
        if "아이 눈높이입니다" in now(): break
        pg.clock.run_for(50)
    run((34 - kid) / V * 1000); tap(); run(600); keep(3400)      # 34m: Math.random()이 0일 때 차가 출발하는 곳


def eye_gif(b, url, size=(800, 450)):
    """같은 횡단보도를 어른 눈높이와 아이 눈높이에서 본 화면을 docs/eye.gif로 만듭니다. 첫 화면의 #eye를 조금씩 내린 다음 ‘직접 확인하기’를 실행합니다."""
    ctx = b.new_context(viewport={"width": 1280, "height": 720}, locale="ko-KR"); ctx.add_init_script("Math.random = () => 0"); pg = ctx.new_page(); pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(900); frames, time_ = [], []

    def keep(ms):
        frames.append(shot(pg).resize(size, Image.LANCZOS)); time_.append(ms)
    for i in range(25):      # 어른 눈높이에서 1초, 2.4초 동안 내려간 뒤 아이 눈높이에서 1.4초
        pg.evaluate(EYE, i / 24); pg.wait_for_timeout(60); keep(1000 if i == 0 else 1400 if i == 24 else 100)
    eye_test(pg, keep); ctx.close(); eye_save(frames, time_, size, "eye.gif")


def driver_gif(b, url, size=(800, 450)):
    """같은 횡단보도를 운전석에서 본 화면을 docs/driver.gif로 만듭니다. 42m 앞에서 시속 30km로 다가가, 아이가 8m 앞에 있을 때 누릅니다(Math.random()이 0일 때 42m에서 출발)."""
    ctx = b.new_context(viewport={"width": 1280, "height": 720}, locale="ko-KR"); ctx.add_init_script("Math.random = () => 0"); pg = ctx.new_page(); pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(900); frames, time_ = [], []
    press = lambda sel: pg.evaluate("s => document.querySelector(s).click()", sel); tap = lambda: pg.evaluate("document.querySelector('#eye canvas').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }))")

    def keep(ms):
        frames.append(shot(pg).resize(size, Image.LANCZOS)); time_.append(ms)

    def run(ms):
        for _ in range(round(ms / 100)):
            pg.clock.run_for(100); keep(100)
    pg.evaluate(EYE, 1); pg.wait_for_timeout(400); keep(900); pg.clock.install(); freeze(pg); press('#eye [data-who="1"]'); run(900); keep(2200); press("#eye .eye-set [data-go]"); run((42 - 8) * 3.6 / 30 * 1000); tap(); run(800); keep(3400)
    ctx.close(); eye_save(frames, time_, size, "driver.gif")


def eye_save(frames, time_, size, name):
    seen = frames[::7] + frames[-1:]; mosaic = Image.new("RGB", (size[0], size[1] * (len(seen) + 1)))
    for i, f in enumerate(seen):
        mosaic.paste(f, (0, size[1] * i))
    for i, c in enumerate(((255, 212, 0), (222, 32, 22), (38, 40, 44), (244, 244, 240), (0, 0, 0), (212, 214, 216))):      # 색 수를 줄여도 이 사이트의 색은 그대로 남게 함
        mosaic.paste(c, (i * size[0] // 6, size[1] * len(seen), (i + 1) * size[0] // 6, size[1] * (len(seen) + 1)))
    pal = mosaic.quantize(colors=64, method=Image.MEDIANCUT); q = [f.quantize(palette=pal, dither=Image.NONE) for f in frames]
    q[0].save(DOCS / name, save_all=True, append_images=q[1:], duration=time_, loop=0, optimize=False, disposal=1)
    squeeze(DOCS / name)


def sim_gif(b, url, size=(800, 450), step=100):
    """자녀 보행로 체험 시뮬레이션을 docs/walk.gif로 만듭니다. 브라우저 시계를 0.1초씩 움직이며 촬영합니다."""
    ctx = b.new_context(viewport={"width": 1280, "height": 720}, locale="ko-KR"); pg = ctx.new_page(); pg.clock.install(); frames, time_ = [], []
    pg.goto(url + "/", wait_until="load"); pg.clock.run_for(900); js = pg.evaluate; js("document.querySelector('.sim').click()"); t = time.time()
    while time.time() - t < 60 and not js("document.querySelector('.reh').classList.contains('on')"):
        pg.clock.run_for(100); time.sleep(0.05)
    freeze(pg)
    far = lambda: int(js("document.querySelector('.rh-to').textContent.replace(/[^0-9]/g, '')") or 0)

    def snap(ms, keep=True):
        for _ in range(max(1, ms // step)):
            pg.clock.run_for(step)
            if keep:
                frames.append(shot(pg).resize(size, Image.LANCZOS)); time_.append(step)

    def hold(ms):      # 읽을 시간: 한 장을 오래 보여 줌
        snap(step); time_[-1] = ms

    def go(n, keep=True):
        for _ in range(n):
            pg.keyboard.press("Space"); snap(400, keep)
    pg.clock.run_for(1500); hold(1900); go(6)
    while far() > 312: go(1, False)      # 가운데는 건너뜀
    snap(800, False)
    for _ in range(30):
        if not js("document.querySelector('.rh-look').hidden"): break
        go(1)
    snap(600); hold(700); pg.keyboard.press("ArrowLeft"); snap(900); hold(1300); pg.keyboard.press("ArrowDown"); snap(1300); hold(1500); pg.keyboard.press("Space"); snap(1500); hold(900)
    js("document.querySelector('.rh-pick [data-r=safe]') && document.querySelector('.rh-pick [data-r=safe]').click()"); pg.clock.run_for(300)
    while far() > 105: go(1, False)
    snap(900, False); go(13); snap(600); hold(1800); ctx.close()
    seen = frames[::6] + frames[-1:]; mosaic = Image.new("RGB", (size[0], size[1] * (len(seen) + 2)))
    for i, f in enumerate(seen):
        mosaic.paste(f, (0, size[1] * i))
    keep = ((255, 212, 0), (222, 32, 22), (38, 40, 44), (244, 244, 240), (0, 0, 0), (212, 214, 216), (89, 97, 106), (72, 79, 86), (58, 64, 71), (120, 127, 134), (139, 146, 154), (48, 52, 58))      # 색 수를 줄여도 이 사이트와 자동차의 색은 그대로 남게 함
    for i, c in enumerate(keep):
        mosaic.paste(c, (i * size[0] // len(keep), size[1] * len(seen), (i + 1) * size[0] // len(keep), size[1] * (len(seen) + 2)))
    pal = mosaic.quantize(colors=112, method=Image.MEDIANCUT); q = [f.quantize(palette=pal, dither=Image.NONE) for f in frames]
    q[0].save(DOCS / "walk.gif", save_all=True, append_images=q[1:], duration=time_, loop=0, optimize=False, disposal=1)
    squeeze(DOCS / "walk.gif")


def eye_phone(b, url, save):
    """휴대폰에서 ‘직접 확인하기’를 끝까지 실행한 화면: 어른과 아이의 시간 차이."""
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR"); ctx.add_init_script("Math.random = () => 0"); pg = ctx.new_page()
    pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(900); pg.evaluate(EYE, 1); pg.wait_for_timeout(300); eye_test(pg); save(pg, "mobile-13-eye.jpg"); ctx.close()


def eye_share(b, url):
    """공유 이미지(1200×630) site/eye-share.png: 같은 횡단보도를 어른 눈높이와 1학년 눈높이에서 본 모습을 나란히 배치합니다. /eye/의 장면(HG.eye)을 그대로 그립니다."""
    pg = b.new_page(viewport={"width": 1200, "height": 630}, locale="ko-KR"); pg.goto(url + "/eye/", wait_until="load"); pg.wait_for_timeout(900)
    pg.evaluate("""() => {
      const D = JSON.parse(document.querySelector('#eyedata').textContent), box = document.createElement('div'), css = (e, s) => { e.style.cssText = s; return e; }, add = (tag, s, html) => { const e = css(document.createElement(tag), s); if (html) e.innerHTML = html; box.appendChild(e); return e; };
      css(box, 'position:fixed;inset:0;z-index:99;background:#f4f4f0;overflow:hidden;letter-spacing:-.04em');
      [[1.5, 0, '#ffd400', '#000', '어른에게는', '7초 전부터 보입니다'], [1.1, 604, '#de2016', '#fff', '키 122cm인 1학년에게는', '1.2초 전에야 보입니다']].forEach(([z, left, bg, ink, a, b], i) => {
        const c = add('canvas', `position:absolute;left:${left}px;top:0;width:596px;height:630px`); c.width = 1192; c.height = 1260; const x = c.getContext('2d'); x.scale(2, 2);
        const o = HG.eye(x, 596, 630, { W: D.W, bld: D.bld, way: D.way, x: -.35, z, yaw: -70, side: -1, van: 8.2, gap: 2.6, mark: i ? 0 : 1, ghost: i, fov: 46, hx: .5, hy: .48 });
        add('b', `position:absolute;left:${left + o.tag[0]}px;top:${o.tag[1] - 12}px;transform:translate(-50%,-100%);padding:4px 14px 6px;background:#ffd400;border:3px solid #000;color:#000;font-size:28px;font-weight:900;line-height:1.3;letter-spacing:-.04em;white-space:nowrap`, i ? '가려진 차' : '오는 차');
        add('p', `position:absolute;left:${left}px;bottom:0;width:596px;height:142px;box-sizing:border-box;margin:0;padding:17px 28px;background:${bg};color:${ink};font-size:30px;font-weight:700;line-height:1.3;letter-spacing:-.04em;white-space:nowrap`, `${a}<br><b style="font-size:54px;font-weight:900;line-height:1.2;letter-spacing:-.05em">${b}</b>`);
      });
      add('p', 'position:absolute;left:28px;top:28px;margin:0;padding:12px 24px 16px;background:#000;color:#fff;font-size:50px;font-weight:900;line-height:1.25;letter-spacing:-.04em', '차가 보이면 바로 누르세요'); add('p', 'position:absolute;right:28px;top:28px;margin:0;padding:8px 16px 10px;background:#ffd400;color:#000;font-size:28px;font-weight:900;line-height:1.3;letter-spacing:-.04em', '학원 가는 길');
      document.body.appendChild(box); }"""); pg.wait_for_timeout(300)
    shot(pg).save(ROOT / "site/eye-share.png", optimize=True); pg.close(); print("saved site/eye-share.png")


STREET = """([w, h, at, turn, hx, hy, big]) => new Promise(ok => {      /* 첫 화면의 예시 경로(최단경로)를 정문에서 at만큼 걸어간 자리에서, turn도 돌아본 모습 */
  const D = JSON.parse(document.querySelector('#locdata').textContent), SC = JSON.parse(document.querySelector('#scene').dataset.road), box = document.createElement('div'); box.style.cssText = 'position:fixed;left:0;top:0;width:480px;height:480px;visibility:hidden'; document.body.appendChild(box);
  const T = HG.town([[D.short, SC.short]], D, box, () => { T.up = 1;
    const P = T.walk[0], a = P.at(at - 2.5), b = P.at(at + 8), e = P.at(at), c = document.createElement('canvas'), x = c.getContext('2d'); c.width = w; c.height = h; c.style.cssText = `position:fixed;left:0;top:0;z-index:98;width:${w}px;height:${h}px`; document.body.appendChild(c);
    const o = HG.stroll(x, w, h, T, { k: 0, x: e[0], y: e[1], z: 1.1, yaw: Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI + turn, fov: 38, hx, hy });
    x.fillStyle = '#ffd400'; x.fillRect(0, o.hy - 2, w, 5); x.font = `900 ${big}px "Gothic A1"`; const m = x.measureText('눈높이 110cm').width; x.fillRect(w - m - big, o.hy - big * .8, m + big, big * 1.6); x.fillStyle = '#000'; x.textBaseline = 'middle'; x.fillText('눈높이 110cm', w - m - big / 2, o.hy + 3); ok(); }); })"""


def walk_share(b, url):
    """첫 화면의 공유 이미지(1200×630) site/walk-share.png와, 첫 화면 맨 위의 그림 site/assets/walk.jpg. 둘 다 자녀 보행로 체험 시뮬레이션의 화면(HG.stroll)을 그대로 그립니다."""
    pg = b.new_page(viewport={"width": 1100, "height": 400}, locale="ko-KR"); pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(900); pg.evaluate("document.fonts.load('900 42px \"Gothic A1\"', '눈높이 110cm')")
    pg.evaluate(STREET, [1100, 400, 142.5, -14, 0.6, 0.44, 42]); shot(pg).save(ROOT / "site/assets/walk.jpg", quality=86); pg.close(); print("saved site/assets/walk.jpg")
    pg = b.new_page(viewport={"width": 1200, "height": 630}, locale="ko-KR"); pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(900); pg.evaluate("document.fonts.load('900 42px \"Gothic A1\"', '눈높이 110cm')")
    pg.evaluate(STREET, [1200, 630, 139, -13, 0.56, 0.43, 34])
    pg.evaluate("""() => { const add = (s, html) => { const e = document.createElement('p'); e.style.cssText = 'position:fixed;z-index:99;margin:0;letter-spacing:-.05em;white-space:nowrap;' + s; e.innerHTML = html; document.body.appendChild(e); };
      add('left:0;bottom:76px;width:1200px;height:122px;box-sizing:border-box;padding:18px 36px;background:#000;color:#fff;font-size:76px;font-weight:900;line-height:1.1', '자녀 보행로 체험 시뮬레이션');
      add('left:0;bottom:0;width:1200px;height:76px;box-sizing:border-box;padding:14px 38px;background:#ffd400;color:#000;font-size:36px;font-weight:700;line-height:1.3;letter-spacing:-.04em', 'AI가 추천한 학원까지, 아이 눈높이로 미리 걸어 봅니다');
      add('left:36px;top:30px;padding:8px 18px 10px;background:#ffd400;border:3px solid #000;color:#000;font-size:32px;font-weight:900;line-height:1.3', '학원 가는 길'); }"""); pg.wait_for_timeout(300)
    shot(pg).save(ROOT / "site/walk-share.png", optimize=True); pg.close(); print("saved site/walk-share.png")


def style_sheet(b, url, size=(1000, 562), gap=10):
    """따로 저장한 지도 스타일이 이 사이트 밖에서도 작동하는지 확인합니다: 빈 화면에 이 파일만 넣어 네 곳을 표시합니다."""
    doc = (DOCS / "asphalt-model-style.json").read_text(encoding="utf-8"); S = Image.new("RGB", (size[0] * 2 + gap, size[1] * 2 + gap), BG)
    for i, (x, y, z, p, r) in enumerate([(126.7653, 37.6792, 15.7, 52, 20), (126.9784, 37.5665, 15.3, 55, -20), (-73.9857, 40.7484, 15.2, 55, 29), (2.2945, 48.8584, 15.4, 55, -40)]):
        pg = b.new_page(viewport={"width": size[0], "height": size[1]}); pg.goto(url + "/404.html", wait_until="load")
        pg.evaluate("document.head.innerHTML = '<style>html,body,#m{margin:0;height:100%}</style>'; document.body.innerHTML = '<div id=m></div>'")
        pg.add_style_tag(url=url + "/assets/vendor/maplibre-gl.css"); pg.add_script_tag(url=url + "/assets/vendor/maplibre-gl.js")
        pg.evaluate("""([s, x, y, z, p, r]) => new Promise(ok => { new maplibregl.Map({ container: 'm', style: JSON.parse(s), center: [x, y], zoom: z, pitch: p, bearing: r, antialias: true, attributionControl: { compact: false } }).once('idle', ok); })""", [doc, x, y, z, p, r])
        pg.wait_for_timeout(1500); S.paste(shot(pg), ((i % 2) * (size[0] + gap), (i // 2) * (size[1] + gap))); pg.close()
    S.save(DOCS / "model-style.jpg", quality=84); print("saved model-style.jpg", S.size)


def widths(b, url):
    """세 가지 폭에서 연 첫 화면."""
    out = []
    for w, h in ((320, 568), (768, 1024), (1280, 800)):
        small = w < 600
        ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if small else 1, is_mobile=small, has_touch=small, locale="ko-KR")
        pg = ctx.new_page(); pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(1200)
        if not small:      # 넓은 화면은 지도가 모두 표시된 뒤 촬영
            pg.wait_for_selector(".loc.on:not(.opening)", timeout=60000); pg.wait_for_timeout(2500)
        cols = pg.evaluate("getComputedStyle(document.querySelector('.hero')).gridTemplateColumns.split(' ').length")
        out.append((shot(pg), f"폭 {w} ({'한 열' if cols < 2 else '두 열'})")); ctx.close()
    return out


def walk_gif(b, url):
    """첫 화면을 사용하는 모습을 docs/demo.gif로 만듭니다(390×760을 320×624로 줄이고 64색 사용)."""
    ctx = b.new_context(viewport={"width": 390, "height": 760}, device_scale_factor=1, is_mobile=True, has_touch=True, locale="ko-KR")
    pg = ctx.new_page(); pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(1200)
    R = json.loads(pg.get_attribute("#scene", "data-road")); frames = []

    def snap(n=1):
        im = Image.open(io.BytesIO(pg.screenshot(type="jpeg", quality=80))).convert("RGB").resize((320, 624), Image.LANCZOS)
        frames.extend([im] * n)

    end_y = pg.evaluate("""() => { const s = document.querySelector('#scene .sheet'), r = s.getBoundingClientRect(), R = JSON.parse(document.querySelector('#scene').dataset.road), k = r.width / R.w;
        return Math.round(r.top + scrollY + R.y1 * k - innerHeight * 0.46); }""")
    asks = "ask" in (pg.get_attribute("#scene", "class") or "")
    snap(12 if asks else 8)                                   # 첫 화면(먼저 묻는 주에는 질문이 보이는 화면)
    if asks:
        # 갈림길까지 스크롤(번호 표지판이 화면의 40% 높이에 오도록). 아이가 갈림길에서 기다림
        py = pg.evaluate("(() => { const p = document.querySelector('#scene .plate').getBoundingClientRect(); return Math.round(p.top + scrollY - innerHeight * 0.40); })()")
        for i in range(1, 11):
            pg.evaluate(f"window.scrollTo(0, {py * i / 10})"); pg.wait_for_timeout(70); snap()
        snap(6)
        pg.click("#scene .plate[data-r=short]")               # 1번 선택: 위험 구간이 나타나는 동안 여러 장 촬영
        for _ in range(9):
            pg.wait_for_timeout(110); snap()
        snap(6)
    steps = 34 if asks else 40
    y0 = pg.evaluate("scrollY")
    for i in range(1, steps + 1):
        pg.evaluate(f"window.scrollTo(0, {y0 + (end_y - y0) * i / steps})"); pg.wait_for_timeout(70); snap()
    snap(7)
    fork = R["safe"]["at"][1][2] if "safe" in R else 0        # 갈림길
    pg.evaluate(TO, ["#scene", fork + 60, "short"]); pg.wait_for_timeout(250); snap(4)
    if "safe" in R:
        pg.click("#scene .plate[data-r=safe]"); pg.wait_for_timeout(250); snap(8)
    y0 = pg.evaluate("scrollY")
    for i in range(1, 25):
        pg.evaluate(f"window.scrollTo(0, {y0 + (end_y - y0) * i / 24})"); pg.wait_for_timeout(70); snap()
    snap(12)
    # 팔레트는 여러 장면을 이어 붙인 이미지에서 추출: 첫 장면만 사용하면 위험 구간과 빨간 안내판의 색이 빠짐
    seen = []
    for f in frames[::6]:
        if all(f is not g for g in seen):
            seen.append(f)
    mosaic = Image.new("RGB", (320 * len(seen), 624))
    for i, f in enumerate(seen):
        mosaic.paste(f, (320 * i, 0))
    pal = mosaic.quantize(colors=64, method=Image.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.NONE) for f in frames]
    q[0].save(DOCS / "demo.gif", save_all=True, append_images=q[1:], duration=110, loop=0, optimize=False, disposal=1)
    squeeze(DOCS / "demo.gif")
    ctx.close()


def font(size):
    """이미지 아래 설명에 사용하는 글꼴: 저장소의 Gothic A1(typeface/gothic-a1-ttf.tar.gz)."""
    tmp = pathlib.Path(tempfile.gettempdir()) / "hg-gothic-a1"
    ttf = next(iter(tmp.glob("**/*Bold.ttf")), None) if tmp.exists() else None
    if ttf is None:
        with tarfile.open(ROOT / "typeface/gothic-a1-ttf.tar.gz") as t:
            t.extractall(tmp, members=[m for m in t.getmembers() if m.isfile() and m.name.endswith(".ttf") and ".." not in m.name and not m.name.startswith("/")])
        ttf = next(iter(tmp.glob("**/*Bold.ttf")))
    return ImageFont.truetype(str(ttf), size)


def grid(items, w, out, cols=2, gap=28, pad=28, cap=44):
    """[(이미지, 설명)]을 폭 w에 맞춰 cols열로 배치합니다."""
    ims = [(im.resize((w, round(im.height * w / im.width)), Image.LANCZOS), label) for im, label in items]; h = ims[0][0].height
    rows = -(-len(ims) // cols); S = Image.new("RGB", (pad * 2 + w * cols + gap * (cols - 1), pad * 2 + (h + cap) * rows + (gap - 8) * (rows - 1)), BG); d = ImageDraw.Draw(S); f = font(21)
    for i, (im, label) in enumerate(ims):
        x, y = pad + (i % cols) * (w + gap), pad + (i // cols) * (h + cap + gap - 8)
        S.paste(im, (x, y)); d.rectangle([x - 1, y - 1, x + w, y + h], outline=EDGE, width=1); d.text((x, y + h + 10), label, font=f, fill=INK)
    S.save(out, quality=84, subsampling=0); print("saved", out.name, S.size)


def sheet(items, h, out, gap=28, pad=28, cap=44):
    """[(이미지, 설명)]을 높이 h에 맞춰 가로로 배치합니다."""
    ims = [(im.resize((round(im.width * h / im.height), h), Image.LANCZOS), label) for im, label in items]
    W = sum(i.width for i, _ in ims) + gap * (len(ims) - 1) + pad * 2
    S = Image.new("RGB", (W, h + pad * 2 + cap), BG); d = ImageDraw.Draw(S); x = pad; f = font(22)
    for im, label in ims:
        S.paste(im, (x, pad)); d.rectangle([x - 1, pad - 1, x + im.width, pad + h], outline=EDGE, width=1)
        d.text((x, pad + h + 12), label, font=f, fill=INK); x += im.width + gap
    S.save(out, quality=84, subsampling=0); print("saved", out.name, S.size)


def main():
    srv, url, _top = M.serve(str(ROOT / "dist"), "/hakwon-gil")
    exe = next((c for c in M.CHROME if c and os.path.exists(c)), None)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=exe, args=WEBGL)
            if "--share" in sys.argv:      # 공유 이미지와 첫 화면의 그림만
                eye_share(b, url); walk_share(b, url); return
            style_sheet(b, url)
            if "--style" in sys.argv:
                return
            grid(desk(b, url), 900, DOCS / "desk.jpg"); stage_gif(b, url); eye_gif(b, url); driver_gif(b, url); sim_gif(b, url)
            if "--sheets" not in sys.argv and "--desk" not in sys.argv:
                phones(b, url)
                walk_gif(b, url)
            wide = widths(b, url)
            b.close()
    finally:
        srv.shutdown()
    m = lambda n: Image.open(DOCS / f"mobile-{n}.jpg").convert("RGB")
    asks = (DOCS / ".asks").exists() and (DOCS / ".asks").read_text() == "1"
    two = "② 1번을 고르면 위험 구간 표시" if asks else "② 화면을 내려 위험 구간 진입"
    sheet([(m("1-first"), "① 첫 화면 390×844"), (m("2-walk"), two), (m("14-walk"), "③ 시뮬레이션: 아이 눈높이로 걷기"), (m("12-why"), "④ 안전경로가 필요한 이유"), (m("4-facts"), "⑤ AI 답변 집계와 출처")], 844, DOCS / "phone.jpg")
    sheet(wide, 600, DOCS / "widths.jpg")


if __name__ == "__main__":
    main()
