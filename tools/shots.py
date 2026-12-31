#!/usr/bin/env python3
"""README에 넣는 화면 그림을 찍는다. dist/ 를 진짜 브라우저(Chromium)에 띄워 찍은 것만 쓰고, 손으로 그리거나 고치지 않는다.

  python tools/shots.py            (site/render.py, view3d/assemble.py 다음에. playwright 와 Pillow 가 있어야 한다)
  python tools/shots.py --sheets   (휴대폰 화면은 다시 찍지 않고 docs/ 에 있는 것으로 묶음 그림만 다시 만든다)
  python tools/shots.py --desk     (넓은 화면의 것만: desk.jpg, widths.jpg, map.gif)
  python tools/shots.py --style    (지도 스타일 견본만: model-style.jpg. tools/map_style.py 다음에)

만드는 것
  docs/mobile-1-first.jpg … mobile-12-why.jpg   390×844(배율 2) 휴대폰 화면 열둘
  docs/phone.jpg    그 가운데 다섯을 나란히: 첫 화면, 화면을 내려 위험 구간에 들어선 때(먼저 묻는 주에는 1번을 고른 때), 집에서 먼저 걸어 보기(횡단보도 앞에서 왼쪽을 보는 때), 왜 안전경로인가, AI 답 표와 그 아래 출처 줄
  docs/desk.jpg     넓은 화면(1440×900) 넷: 첫 화면, 화면을 내려 위험 구간을 걷는 중, 이번 주 길 전부를 한 장에, 지역으로 찾기(보도블록 지도)
  docs/school-map.jpg   넓은 화면의 학교 화면: 정문에서 걸어갈 수 있는 AI 추천 학원과 가는 길 전부
  docs/widths.jpg   폭 320·768·1280 에서 연 첫 화면 (320은 한 열, 720부터 두 열)
  docs/map.gif      넓은 화면의 첫 화면을 실제로 여는 모습: 그 동네의 건물이 서고 두 길이 그려진 뒤, 번호를 골라 답을 보고, 화면을 내려 걷는다.
                    브라우저의 시계를 한 장에 0.1초씩 밀어 가며 찍는다(찍는 컴퓨터가 느려도 움직임은 실제 빠르기 그대로)
  docs/model-style.jpg   docs/asphalt-model-style.json 하나로 띄운 네 곳(일산, 서울, 맨해튼, 파리)
  docs/demo.gif     첫 화면을 실제로 쓰는 모습(390×760 을 한 장씩 찍어 이음): 화면을 내려 갈림길까지 걷고(먼저 묻는 주에는 거기서 1번을 골라 붉은 포장이 깔리고), 최단경로를 끝까지 걷고, 갈림길에서 안전경로를 눌러 다시 걷는다

잰 값(가로 넘침, 누르는 곳 높이, 첫 화면 자리)은 tests/mobile_check.py 가 따로 재서 docs/mobile-report.md 에 적는다.
"""
import io, json, os, pathlib, shutil, subprocess, sys, tarfile, tempfile, time

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
import mobile_check as M  # noqa: E402  (같은 방식으로 dist/ 를 띄운다)

DOCS = ROOT / "docs"
BG, INK, EDGE = (233, 234, 236), (0, 0, 0), (120, 124, 130)
WEBGL = ["--no-sandbox", "--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--enable-webgl"]      # 그림을 그리는 장치가 없는 컴퓨터에서도 지도를 그리게
TO = """([sel, m, lane]) => { const s = document.querySelector(sel + ' .sheet'), r = s.getBoundingClientRect(), R = JSON.parse(document.querySelector(sel).dataset.road), k = r.width / R.w;
  window.scrollTo(0, r.top + scrollY + (R.y0 + (R.y1 - R.y0) * m / R.short.len) * k - innerHeight * 0.46); }"""


def squeeze(path):
    """gifsicle 이 있으면 눈에 띄지 않을 만큼만 줄인다(없으면 그대로 둔다)."""
    exe = os.environ.get("GIFSICLE") or shutil.which("gifsicle")
    if exe:
        subprocess.run([exe, "-O3", "--lossy=40", str(path), "-o", str(path)], check=True)
    print("saved", path.name, os.path.getsize(path), "bytes")


def shot(pg):
    return Image.open(io.BytesIO(pg.screenshot())).convert("RGB")


def phones(b, url):
    """휴대폰 화면 열둘. 서비스를 쓰는 순서대로 찍는다."""
    host = "http://" + url.split("/")[2]
    save = lambda pg, name: (shot(pg).save(DOCS / name, quality=76), print("saved", name))
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    pg = ctx.new_page()
    pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(1200); save(pg, "mobile-1-first.jpg")
    R = json.loads(pg.get_attribute("#scene", "data-road")); hot = R["short"]["hot"][0]
    place = pg.locator("#example .walk").get_attribute("data-url"); school = pg.locator("#example .fine a").first.get_attribute("href")
    asks = "ask" in (pg.get_attribute("#scene", "class") or "")
    (DOCS / ".asks").write_text("1" if asks else "")      # 묶음 그림의 글을 맞춘다(--sheets 로 따로 묶을 때도)
    if asks:      # 먼저 묻는 주: ② 는 1번(최단경로)을 고른 때. 붉은 포장이 깔리고 답이 나온다. ③ 은 안전경로를 누른 때(안내판이 답을 3.2초 들고 있다가 걷는 말로 돌아온 뒤)
        pg.evaluate("(() => { const p = document.querySelector('#scene .say'); scrollTo(0, p.getBoundingClientRect().top + scrollY - 14); })()"); pg.wait_for_timeout(400)      # 답의 큰 글자가 맨 위에 오는 자리
        pg.click("#scene .plate[data-r=short]"); pg.wait_for_timeout(1600); save(pg, "mobile-2-walk.jpg")
        pg.wait_for_timeout(1400); pg.click("#scene .plate[data-r=safe]"); pg.wait_for_timeout(700); save(pg, "mobile-3-detour.jpg")
    else:
        pg.evaluate(TO, ["#scene", (hot[0] + hot[1]) / 2, "short"]); pg.wait_for_timeout(500); save(pg, "mobile-2-walk.jpg")
        pg.click("#scene .plate[data-r=safe]"); pg.wait_for_timeout(500); save(pg, "mobile-3-detour.jpg")
    pg.click("#scene .plate[data-r=short]")
    try:  # 같은 길의 모형 지도(타일은 바깥에서 받는다. 못 받으면 앞서 찍어 둔 그림을 그대로 둔다)
        pg.evaluate("document.querySelector('#loc').scrollIntoView({block: 'center'})"); pg.wait_for_selector(".loc.on:not(.opening)", timeout=60000); pg.wait_for_timeout(5000); save(pg, "mobile-10-model.jpg")
    except Exception as e:
        print("skip mobile-10-model.jpg:", str(e).splitlines()[0])
    pg.evaluate("document.querySelector('#walks').scrollIntoView()"); pg.wait_for_function("document.querySelector('#walks').classList.contains('walked')", timeout=60000); pg.wait_for_timeout(500); save(pg, "mobile-11-all.jpg")
    pg.evaluate("document.querySelector('#facts h2').scrollIntoView(); scrollBy(0, -14)"); pg.wait_for_timeout(400); save(pg, "mobile-12-why.jpg")
    # AI 답 표: 표와 그것을 푸는 문단, 출처 줄이 함께 보이게. 표가 없는 주에는 발견 절의 머리부터
    pg.evaluate("""(() => { const t = document.querySelector('#more .tbl.said'); if (!t) { document.querySelector('#more').scrollIntoView(); scrollBy(0, -8); return; }
      let s = t.nextElementSibling; while (s && !s.classList.contains('src')) s = s.nextElementSibling;
      const top = t.getBoundingClientRect().top + scrollY - 8, need = s ? s.getBoundingClientRect().bottom + scrollY - innerHeight + 16 : top;
      scrollTo(0, Math.max(top, need)); })()""")      # 표의 끝줄(모두 …편)과 그 아래 출처 줄이 화면 안에 들어오게
    pg.wait_for_timeout(400); save(pg, "mobile-4-facts.jpg")
    pg.goto(host + school, wait_until="load"); pg.wait_for_timeout(900)
    pg.evaluate("document.querySelector('#rows').scrollIntoView(); window.scrollBy(0,-150)"); pg.wait_for_timeout(300); save(pg, "mobile-5-school.jpg")
    pg.goto(host + place, wait_until="load"); pg.wait_for_timeout(900)
    sid = place[place.index("#") + 1:]
    pg.evaluate(f"document.getElementById('{sid}').scrollIntoView(); window.scrollBy(0,-12)"); pg.wait_for_timeout(500); save(pg, "mobile-6-place.jpg")
    art = pg.locator(f"#{sid}")
    art.locator(".sub", has_text="이제 할 일").scroll_into_view_if_needed(); pg.evaluate("window.scrollBy(0,250)"); pg.wait_for_timeout(300); save(pg, "mobile-7-next.jpg")
    home_walk(b, url, save)
    pg.goto(url + "/go/", wait_until="load"); pg.wait_for_selector("#goDemo:not([disabled])"); pg.click("#goDemo")
    pg.wait_for_function("document.getElementById('goBoard').className.includes('hot')", timeout=60000); pg.wait_for_timeout(600); save(pg, "mobile-9-go.jpg")
    ctx.close()


def home_walk(b, url, save):
    """집에서 먼저 걸어 보기: 최단경로의 첫 신호 없는 횡단보도까지 걷고, 휴대폰을 왼쪽으로 돌려 차가 멈추는 것을 보는 때."""
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR"); pg = ctx.new_page()
    try:  # 지도 타일은 바깥에서 받는다. 못 받으면 앞서 찍어 둔 그림을 그대로 둔다
        pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(900)
        pg.evaluate("document.querySelector('#scene .plate[data-r=short]') && document.querySelector('#scene .plate[data-r=short]').click()"); pg.wait_for_timeout(700)
        pg.evaluate("[...document.querySelectorAll('.feel')].find(e => e.offsetParent).click()"); pg.wait_for_selector(".reh.on", timeout=60000); pg.wait_for_timeout(1500)
        face = lambda a: pg.evaluate("a => window.dispatchEvent(new DeviceOrientationEvent('deviceorientation', { alpha: a, beta: 55, gamma: 0 }))", a); face(0)
        for _ in range(120):
            if not pg.evaluate("document.querySelector('.rh-look').hidden"): break
            pg.evaluate("document.querySelector('.reh').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }))"); pg.wait_for_timeout(120)
        pg.wait_for_timeout(1200)
        for a in (10, 22, 34, 45): face(a); pg.wait_for_timeout(120)
        pg.wait_for_timeout(1500); save(pg, "mobile-8-home.jpg")
    except Exception as e:
        print("skip mobile-8-home.jpg:", str(e).splitlines()[0])
    ctx.close()


def desk(b, url):
    """넓은 화면 넷. 지도는 바깥에서 타일을 받아 그린다."""
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR"); pg = ctx.new_page(); out = []
    pg.goto(url + "/", wait_until="load")
    pg.wait_for_selector(".loc.on:not(.opening)", timeout=60000); pg.wait_for_timeout(2500)
    out.append((shot(pg), "① 첫 화면: 그 동네 모형 위의 두 길, 어느 길로 보낼지 먼저 묻는다"))
    R = json.loads(pg.get_attribute("#scene", "data-road")); hot = R["short"]["hot"][0]
    pg.click("#scene .plate[data-r=short]"); pg.wait_for_timeout(1500)
    pg.evaluate(TO, ["#scene", hot[0] + (hot[1] - hot[0]) * 0.35, "short"]); pg.wait_for_timeout(5000)
    out.append((shot(pg), "② 화면을 내리면 아이가 걷고 지도도 따라 걷는다. 위험 구간에 들어선 때"))
    pg.evaluate("document.querySelector('#walks').scrollIntoView()"); pg.wait_for_function("document.querySelector('#walks').classList.contains('walked')", timeout=60000); pg.wait_for_timeout(500)
    n = pg.locator("#walks h3").inner_text().replace("\n", " ")
    out.append((shot(pg), "③ 이번 주 최단경로 전부를 정문 한 점에 겹친 그림. 붉은 선이 사고 위험 구간"))
    pg.evaluate("document.querySelector('#regions').scrollIntoView()"); pg.wait_for_timeout(700)
    out.append((shot(pg), "④ 지역으로 찾기: 지역 하나가 보도블록 한 장, 붉은 띠는 문 앞이 위험한 학원의 비율"))
    school = pg.locator("#example .fine a").first.get_attribute("href"); ctx.close(); print("desk:", n)
    ctx = b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR"); pg = ctx.new_page()      # 학교 화면: 정문에서 걸어갈 수 있는 AI 추천 학원과 가는 길 전부
    pg.goto("http://" + url.split("/")[2] + school, wait_until="load"); pg.wait_for_selector("figure.fanbox.live", timeout=60000); pg.wait_for_timeout(4000)
    shot(pg).save(DOCS / "school-map.jpg", quality=84); print("saved school-map.jpg"); ctx.close()
    return out


def stage_gif(b, url, size=(800, 500), step=100):
    """넓은 화면의 첫 화면을 여는 데서 걷는 데까지 → docs/map.gif. 브라우저의 시계를 step ms 씩 민다."""
    ctx = b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR"); pg = ctx.new_page(); pg.clock.install(); frames = []

    def snap(n=1, ms=step):
        for _ in range(n):
            pg.clock.fast_forward(ms // 2); pg.clock.fast_forward(ms // 2)
            frames.append(Image.open(io.BytesIO(pg.screenshot(type="jpeg", quality=88))).convert("RGB").resize(size, Image.LANCZOS))

    pg.goto(url + "/", wait_until="load")
    for _ in range(400):                                       # 지도 자료를 받는 동안은 찍지 않는다
        pg.clock.run_for(20); time.sleep(0.03)
        if "on" in (pg.get_attribute("#loc", "class") or "").split():
            break
    for _ in range(80):
        snap()
        if "opening" not in (pg.get_attribute("#loc", "class") or ""):
            break
    snap(12)
    pg.click("#scene .plate[data-r=short]"); snap(18)          # 1번을 고른다: 붉은 포장이 깔리고 지도의 위험 격자가 솟는다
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


def style_sheet(b, url, size=(1000, 562), gap=10):
    """따로 꺼낸 지도 스타일이 이 사이트 밖에서도 그대로 도는지: 빈 화면에 그 파일만 넣어 네 곳을 띄운다."""
    doc = (DOCS / "asphalt-model-style.json").read_text(encoding="utf-8"); S = Image.new("RGB", (size[0] * 2 + gap, size[1] * 2 + gap), BG)
    for i, (x, y, z, p, r) in enumerate([(126.7653, 37.6792, 15.7, 52, 20), (126.9784, 37.5665, 15.3, 55, -20), (-73.9857, 40.7484, 15.2, 55, 29), (2.2945, 48.8584, 15.4, 55, -40)]):
        pg = b.new_page(viewport={"width": size[0], "height": size[1]}); pg.goto(url + "/404.html", wait_until="load")
        pg.evaluate("document.head.innerHTML = '<style>html,body,#m{margin:0;height:100%}</style>'; document.body.innerHTML = '<div id=m></div>'")
        pg.add_style_tag(url=url + "/assets/vendor/maplibre-gl.css"); pg.add_script_tag(url=url + "/assets/vendor/maplibre-gl.js")
        pg.evaluate("""([s, x, y, z, p, r]) => new Promise(ok => { new maplibregl.Map({ container: 'm', style: JSON.parse(s), center: [x, y], zoom: z, pitch: p, bearing: r, antialias: true, attributionControl: { compact: false } }).once('idle', ok); })""", [doc, x, y, z, p, r])
        pg.wait_for_timeout(1500); S.paste(shot(pg), ((i % 2) * (size[0] + gap), (i // 2) * (size[1] + gap))); pg.close()
    S.save(DOCS / "model-style.jpg", quality=84); print("saved model-style.jpg", S.size)


def widths(b, url):
    """폭 셋에서 연 첫 화면."""
    out = []
    for w, h in ((320, 568), (768, 1024), (1280, 800)):
        small = w < 600
        ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if small else 1, is_mobile=small, has_touch=small, locale="ko-KR")
        pg = ctx.new_page(); pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(1200)
        if not small:      # 넓은 화면은 지도가 다 뜬 뒤에
            pg.wait_for_selector(".loc.on:not(.opening)", timeout=60000); pg.wait_for_timeout(2500)
        cols = pg.evaluate("getComputedStyle(document.querySelector('.hero')).gridTemplateColumns.split(' ').length")
        out.append((shot(pg), f"폭 {w} ({'한 열' if cols < 2 else '두 열'})")); ctx.close()
    return out


def walk_gif(b, url):
    """첫 화면을 쓰는 모습을 한 장씩 찍어 docs/demo.gif 로 묶는다(390×760 을 320×624 로 줄여 64색)."""
    ctx = b.new_context(viewport={"width": 390, "height": 760}, device_scale_factor=1, is_mobile=True, has_touch=True, locale="ko-KR")
    pg = ctx.new_page(); pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(1200)
    R = json.loads(pg.get_attribute("#scene", "data-road")); frames = []

    def snap(n=1):
        im = Image.open(io.BytesIO(pg.screenshot(type="jpeg", quality=80))).convert("RGB").resize((320, 624), Image.LANCZOS)
        frames.extend([im] * n)

    end_y = pg.evaluate("""() => { const s = document.querySelector('#scene .sheet'), r = s.getBoundingClientRect(), R = JSON.parse(document.querySelector('#scene').dataset.road), k = r.width / R.w;
        return Math.round(r.top + scrollY + R.y1 * k - innerHeight * 0.46); }""")
    asks = "ask" in (pg.get_attribute("#scene", "class") or "")
    snap(12 if asks else 8)                                   # 첫 화면(먼저 묻는 주에는 물음이 서 있는 화면)
    if asks:
        # 화면을 내려 갈림길까지 걷는다(번호 표지가 화면의 40% 높이에 오게). 아이가 갈림길에서 기다린다
        py = pg.evaluate("(() => { const p = document.querySelector('#scene .plate').getBoundingClientRect(); return Math.round(p.top + scrollY - innerHeight * 0.40); })()")
        for i in range(1, 11):
            pg.evaluate(f"window.scrollTo(0, {py * i / 10})"); pg.wait_for_timeout(70); snap()
        snap(6)
        pg.click("#scene .plate[data-r=short]")               # 1번을 고른다: 붉은 포장이 깔리는 동안을 여러 장으로
        for _ in range(9):
            pg.wait_for_timeout(110); snap()
        snap(6)
    steps = 34 if asks else 40
    y0 = pg.evaluate("scrollY")
    for i in range(1, steps + 1):
        pg.evaluate(f"window.scrollTo(0, {y0 + (end_y - y0) * i / steps})"); pg.wait_for_timeout(70); snap()
    snap(7)
    fork = R["safe"]["at"][1][2] if "safe" in R else 0        # 갈림길(두 길이 갈라지는 자리)
    pg.evaluate(TO, ["#scene", fork + 60, "short"]); pg.wait_for_timeout(250); snap(4)
    if "safe" in R:
        pg.click("#scene .plate[data-r=safe]"); pg.wait_for_timeout(250); snap(8)
    y0 = pg.evaluate("scrollY")
    for i in range(1, 25):
        pg.evaluate(f"window.scrollTo(0, {y0 + (end_y - y0) * i / 24})"); pg.wait_for_timeout(70); snap()
    snap(12)
    # 색 판은 여러 장면을 이어 붙인 그림에서 뽑는다: 첫 장면만 보면 붉은 포장과 빨간 안내판의 색이 빠진다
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
    """그림 아래 글씨: 저장소에 든 Gothic A1(typeface/gothic-a1-ttf.tar.gz)."""
    tmp = pathlib.Path(tempfile.gettempdir()) / "hg-gothic-a1"
    ttf = next(iter(tmp.glob("**/*Bold.ttf")), None) if tmp.exists() else None
    if ttf is None:
        with tarfile.open(ROOT / "typeface/gothic-a1-ttf.tar.gz") as t:
            t.extractall(tmp, members=[m for m in t.getmembers() if m.isfile() and m.name.endswith(".ttf") and ".." not in m.name and not m.name.startswith("/")])
        ttf = next(iter(tmp.glob("**/*Bold.ttf")))
    return ImageFont.truetype(str(ttf), size)


def grid(items, w, out, cols=2, gap=28, pad=28, cap=44):
    """[(그림, 아래 글)] 을 폭 w 로 맞춰 cols 줄로 늘어놓는다."""
    ims = [(im.resize((w, round(im.height * w / im.width)), Image.LANCZOS), label) for im, label in items]; h = ims[0][0].height
    rows = -(-len(ims) // cols); S = Image.new("RGB", (pad * 2 + w * cols + gap * (cols - 1), pad * 2 + (h + cap) * rows + (gap - 8) * (rows - 1)), BG); d = ImageDraw.Draw(S); f = font(21)
    for i, (im, label) in enumerate(ims):
        x, y = pad + (i % cols) * (w + gap), pad + (i // cols) * (h + cap + gap - 8)
        S.paste(im, (x, y)); d.rectangle([x - 1, y - 1, x + w, y + h], outline=EDGE, width=1); d.text((x, y + h + 10), label, font=f, fill=INK)
    S.save(out, quality=84, subsampling=0); print("saved", out.name, S.size)


def sheet(items, h, out, gap=28, pad=28, cap=44):
    """[(그림, 아래 글)] 을 높이 h 로 맞춰 옆으로 늘어놓는다."""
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
            style_sheet(b, url)
            if "--style" in sys.argv:
                return
            grid(desk(b, url), 900, DOCS / "desk.jpg"); stage_gif(b, url)
            if "--sheets" not in sys.argv and "--desk" not in sys.argv:
                phones(b, url)
                walk_gif(b, url)
            wide = widths(b, url)
            b.close()
    finally:
        srv.shutdown()
    m = lambda n: Image.open(DOCS / f"mobile-{n}.jpg").convert("RGB")
    asks = (DOCS / ".asks").exists() and (DOCS / ".asks").read_text() == "1"
    two = "② 1번을 고르면 답이 나온다" if asks else "② 화면을 내려 위험 구간에"
    sheet([(m("1-first"), "① 첫 화면 390×844"), (m("2-walk"), two), (m("8-home"), "③ 집에서 먼저 걸어 보기"), (m("12-why"), "④ 왜 안전경로인가"), (m("4-facts"), "⑤ AI 답 표와 출처 줄")], 844, DOCS / "phone.jpg")
    sheet(wide, 600, DOCS / "widths.jpg")


if __name__ == "__main__":
    main()
