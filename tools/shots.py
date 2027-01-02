#!/usr/bin/env python3
"""README와 문서에 사용하는 화면 이미지를 촬영합니다. dist/를 실제 브라우저(Chromium)에서 열어 찍은 화면만 사용하며, 직접 그리거나 수정하지 않습니다.

  python tools/shots.py                 (site/render.py, view3d/assemble.py 다음에 실행. playwright와 Pillow 필요)
  python tools/shots.py phones walk     (고른 것만. 이름은 아래 괄호 안)

만드는 이미지
  docs/desk.jpg         (desk)    넓은 화면의 첫 화면 1440×900
  docs/phone.jpg        (phones)  휴대폰 화면 5장을 나란히: 첫 화면, 두 경로 비교, 50m 격자의 위험도, 시뮬레이션, 횡단보도
  docs/mobile-*.jpg     (phones)  390×844(배율 2) 휴대폰 화면. docs/details.md의 표에서 사용
  docs/two-eyes.jpg     (phones)  시뮬레이션의 ‘이 장면 공유하기’를 눌러 받은 그림(크기만 줄임)
  docs/how.jpg          (how)     안전경로가 나오기까지의 네 단계: GenRank.com API → 공공데이터 → 50m 격자 → 두 경로
  docs/pages.jpg        (pages)   넓은 화면 4장: 시뮬레이션, 이번 주 경로 전체, 학원 페이지, 지역으로 찾기
  docs/school-map.jpg   (pages)   학교 페이지: 정문에서 걸어갈 수 있는 AI 추천 학원과 모든 경로
  docs/widths.jpg       (widths)  폭 320, 768, 1280에서 연 첫 화면
  docs/walk.webp        (walk)    시뮬레이션: 사고 위험 구간을 지나 횡단보도에서 눈높이를 낮추면 차가 가려지고, 안전경로로 학원에 도착
  docs/eye.webp         (eye)     첫 화면의 횡단보도: 화면을 내리면 눈높이가 150cm에서 110cm로 낮아짐. 이어서 ‘직접 확인하기’
  docs/driver.webp      (driver)  같은 횡단보도를 운전석에서: ‘직접 찾아보기’
  docs/light-model-style.jpg (style)  docs/light-model-style.json 하나로 표시한 네 곳(일산, 서울, 맨해튼, 파리). tools/map_style.py 다음에 실행
  site/home-share.png, site/eye-share.png (share)   첫 화면과 /eye/의 공유 이미지 1200×630
  site/assets/eye.webp, eye-m.webp  (still)  첫 화면의 횡단보도에서 3D 거리를 준비하는 동안 보여 주는 그림: 어른 눈높이
  site/assets/grov3d.jpg, view3d/preview.*  (grov)  GROV-3D 화면(/3d/)의 예시 경로. 계산 방법 페이지와 /3d/의 공유 이미지에서 사용

3D 거리(WebGL)는 그래픽 장치가 없는 컴퓨터에서도 촬영할 수 있게 window.HG_GL = 1로 켭니다. 움직이는 이미지는 브라우저 시계를 한 장에 0.1초씩 움직이며
촬영하므로, 컴퓨터가 느려도 움직임은 실제 속도와 같습니다. 가로 넘침, 누르는 요소의 높이 같은 측정값은 tests/mobile_check.py가 기록합니다.
"""
import base64, io, json, os, pathlib, re, sys, tarfile, tempfile, time

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
import mobile_check as M  # noqa: E402  (같은 방식으로 dist/를 제공)

DOCS = ROOT / "docs"
BG, INK, EDGE = (238, 242, 244), (20, 32, 43), (195, 205, 212)
WEBGL = ["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]      # 그래픽 장치가 없는 컴퓨터에서도 3D 거리와 지도를 표시
INIT = "window.HG_GL = 1; try { SpeechSynthesis.prototype.speak = function () {}; } catch (e) {}"
EYE = """p => { const r = document.querySelector('.eye-road'); scrollTo({ top: r.getBoundingClientRect().top + scrollY + (r.offsetHeight - innerHeight) * p, behavior: 'instant' }); }"""
PHONE = {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 2, "is_mobile": True, "has_touch": True, "locale": "ko-KR"}
V = 30 / 3.6      # 시속 30km(초속 m)


def shot(pg, **o):
    return Image.open(io.BytesIO(pg.screenshot(timeout=180000, **o))).convert("RGB")


def page(b, url, path="/", init="", **o):
    """새 화면을 열고 [컨텍스트, 화면]을 돌려줍니다."""
    ctx = b.new_context(**{"locale": "ko-KR", **o}); ctx.add_init_script(INIT + init); pg = ctx.new_page(); pg.goto(url + path, wait_until="load"); pg.wait_for_timeout(1900); return ctx, pg


def top(pg, sel, gap=0):
    pg.evaluate("([s, g]) => { const e = document.querySelector(s); scrollTo({ top: e.getBoundingClientRect().top + scrollY - g, behavior: 'instant' }); }", [sel, gap]); pg.wait_for_timeout(700)


def real(pg, sel=".eye-view"):
    """3D 거리로 바뀔 때까지 기다립니다."""
    pg.wait_for_selector(f"{sel}.real", timeout=240000); pg.wait_for_timeout(2500)


def fixed(pg):
    """차가 늘 같은 거리에서 출발하도록 난수를 0으로 고정합니다. 3D 거리는 난수로 부품의 번호를 정하므로 준비된 뒤에 고정합니다."""
    pg.evaluate("Math.random = () => 0")


def sim(pg, route="short"):
    """시뮬레이션을 열고 3D 거리가 준비될 때까지 기다립니다. 지도 타일을 한 번에 받지 못하면 닫고 다시 엽니다."""
    for left in (2, 1, 0):
        pg.evaluate("r => { const b = document.querySelector('#scene .rt[data-r=' + r + ']'); if (b) b.click(); [...document.querySelectorAll('.feel')].find(e => e.offsetParent).click(); }", route)
        try:
            pg.wait_for_selector(".reh.real", timeout=90000); break
        except Exception:
            if not left: raise
            pg.evaluate("document.querySelector('.rh-x').click()"); pg.wait_for_timeout(2000)
    pg.wait_for_timeout(2500); pg.evaluate("r => { const b = document.querySelector('.rh-pick [data-r=' + r + ']'); if (b) b.click(); }", route); pg.wait_for_timeout(900)


STEP = "document.querySelector('.reh').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }))"


def phones(b, url):
    """휴대폰 화면을 서비스를 사용하는 순서대로 촬영합니다."""
    host = "http://" + url.split("/")[2]; pick = {}

    def save(pg, name):
        pick[name] = shot(pg); pick[name].save(DOCS / f"mobile-{name}.jpg", quality=78); print("saved", f"mobile-{name}.jpg")
    ctx, pg = page(b, url, **PHONE); save(pg, "first")
    place = pg.locator("#example .walk").first.get_attribute("data-url"); school = pg.locator(".quick a").first.get_attribute("href")
    top(pg, ".trip", 74); save(pg, "compare")
    if pg.locator("#story li[data-s='3']").count(): top(pg, "#story li[data-s='3']", 404); pg.wait_for_timeout(1500); save(pg, "how")
    top(pg, "#facts", 60); save(pg, "why")
    top(pg, "#walks", 74); pg.wait_for_function("document.querySelector('#walks').classList.contains('walked')", timeout=120000); pg.wait_for_timeout(500); save(pg, "all")
    if pg.locator("#more .tbl.said").count(): top(pg, "#more .tbl.said", 74); save(pg, "said")
    ctx.close()
    ctx, pg = page(b, url, init="navigator.canShare = () => true; navigator.share = d => { const f = new FileReader(); f.onload = () => { window.__pic = f.result.split(',')[1]; }; f.readAsDataURL(d.files[0]); return Promise.resolve(); };", **PHONE)
    sim(pg); save(pg, "start"); face = lambda a: pg.evaluate("a => window.dispatchEvent(new DeviceOrientationEvent('deviceorientation', { alpha: a, beta: 55, gamma: 0 }))", a); face(0)
    R = json.loads(pg.get_attribute("#scene", "data-road"))["short"]
    for _ in range(int((R["x"][0][0] - 14) // 5)): pg.evaluate(STEP); pg.wait_for_timeout(300)      # 첫 횡단보도 조금 앞: 사고 위험 구간에 들어선 화면
    pg.wait_for_timeout(6000); save(pg, "walk")
    for _ in range(20):
        if not pg.evaluate("document.querySelector('.rh-look').hidden"): break
        pg.evaluate(STEP); pg.wait_for_timeout(900)
    for a in (14, 30, 48, 62, 72): face(a); pg.wait_for_timeout(300)
    pg.wait_for_timeout(4000); pg.click(".rh-do"); pg.wait_for_timeout(7000); save(pg, "crossing")
    pg.click(".rh-shot"); pg.wait_for_selector(".rh-pic button", timeout=60000); pg.wait_for_function("document.querySelector('.rh-pic img').naturalWidth", timeout=60000); pg.click(".rh-pic button"); pg.wait_for_function("window.__pic", timeout=60000)
    Image.open(io.BytesIO(base64.b64decode(pg.evaluate("window.__pic")))).convert("RGB").resize((720, 900), Image.LANCZOS).save(DOCS / "two-eyes.jpg", quality=88, optimize=True); print("saved two-eyes.jpg"); ctx.close()
    ctx, pg = page(b, url, "/eye/", **PHONE); real(pg); fixed(pg); eye_test(pg); save(pg, "eye"); ctx.close()
    ctx, pg = page(b, host + school, "", **PHONE); top(pg, "#rows", 90); save(pg, "school"); ctx.close()
    ctx, pg = page(b, host + place, "", **PHONE); pg.wait_for_timeout(5000); save(pg, "place"); ctx.close()
    ctx, pg = page(b, url, "/go/?r=short", **PHONE); pg.wait_for_selector("#goDemo:not([disabled])"); pg.click("#goDemo")
    pg.wait_for_function("document.getElementById('goBoard').className.includes('hot')", timeout=120000); top(pg, "#go", 74); save(pg, "go"); ctx.close()
    names = [("first", "① 첫 화면"), ("compare", "② 두 경로 비교"), ("how", "③ 50m 격자의 위험도"), ("walk", "④ 시뮬레이션: 사고 위험 구간"), ("crossing", "⑤ 횡단보도: 아이 눈높이")]
    sheet([(pick[n], t) for n, t in names if n in pick], 844, DOCS / "phone.jpg")


def desk(b, url):
    """넓은 화면의 첫 화면."""
    ctx, pg = page(b, url, viewport={"width": 1440, "height": 900}, device_scale_factor=1.25); shot(pg).save(DOCS / "desk.jpg", quality=86); print("saved desk.jpg"); ctx.close()


def how(b, url):
    """안전경로가 나오기까지의 네 단계를 2×2로."""
    ctx, pg = page(b, url, viewport={"width": 1280, "height": 760}); out = []
    for i, t in enumerate(("① GenRank.com API: 답변에 나온 학원과 추천한 AI의 수", "② 공공데이터: 학원과 학교의 위치, 보행로와 횡단보도", "③ 직접 계산: 50m 격자의 보행 위험도", "④ 직접 계산: 최단경로와 안전경로"), 1):
        pg.evaluate("i => { const e = document.querySelector('#story li[data-s=\"' + i + '\"]'), r = e.getBoundingClientRect(); scrollTo({ top: r.top + scrollY - (innerHeight - r.height) / 2, behavior: 'instant' }); }", i); pg.wait_for_timeout(2200); out.append((shot(pg), t))
    ctx.close(); grid(out, 900, DOCS / "how.jpg")


def pages(b, url):
    """넓은 화면 4장과 학교 페이지. 지도 타일은 외부에서 받습니다."""
    host = "http://" + url.split("/")[2]; size = {"viewport": {"width": 1440, "height": 900}}; out = []
    ctx, pg = page(b, url, **size); place = pg.locator("#example .walk").first.get_attribute("data-url"); school = pg.locator(".quick a").first.get_attribute("href"); sim(pg)
    R = json.loads(pg.get_attribute("#scene", "data-road"))["short"]
    for _ in range(int((R["hot"][0][0] + 8) // 5)): pg.evaluate(STEP); pg.wait_for_timeout(300)
    pg.wait_for_timeout(9000); out.append((shot(pg), "① 자녀 보행로 체험 시뮬레이션: 사고 위험 구간")); ctx.close()
    ctx, pg = page(b, url, **size); top(pg, "#walks", 90); pg.wait_for_function("document.querySelector('#walks').classList.contains('walked')", timeout=120000); pg.wait_for_timeout(500); out.append((shot(pg), "② 이번 주 최단경로 전체를 정문 한 점에 모은 그림"))
    top(pg, "#regions", 90); last = (shot(pg), "④ 지역으로 찾기: 학원 앞이 위험한 학원의 비율"); ctx.close()
    ctx, pg = page(b, host + place, "", **size); pg.wait_for_timeout(9000); out += [(shot(pg), "③ 학원 페이지: 경로 비교와 지도"), last]; ctx.close(); grid(out, 900, DOCS / "pages.jpg")
    ctx, pg = page(b, host + school, "", viewport={"width": 1280, "height": 800}); pg.wait_for_selector("figure.fanbox.live", timeout=60000); pg.wait_for_timeout(5000); shot(pg).save(DOCS / "school-map.jpg", quality=84); print("saved school-map.jpg"); ctx.close()


def widths(b, url):
    """세 가지 폭에서 연 첫 화면."""
    out = []
    for w, h in ((320, 568), (768, 1024), (1280, 800)):
        small = w < 600; ctx, pg = page(b, url, viewport={"width": w, "height": h}, device_scale_factor=2 if small else 1, is_mobile=small, has_touch=small)
        cols = pg.evaluate("getComputedStyle(document.querySelector('.hero')).gridTemplateColumns.split(' ').length"); out.append((shot(pg), f"폭 {w} ({'한 열' if cols < 2 else '두 열'})")); ctx.close()
    sheet(out, 600, DOCS / "widths.jpg")


# ---------------------------------------------------------------- 움직이는 이미지
class Film:
    """브라우저 시계를 멈추고 0.1초씩 움직이며 촬영합니다. 한 장을 오래 보여 줄 때는 hold를 사용합니다."""
    def __init__(self, pg, size):
        self.pg, self.size, self.frames, self.times = pg, size, [], []

    def start(self):
        self.pg.clock.install(); self.pg.clock.pause_at(self.pg.evaluate("Date.now() + 3000") / 1000)

    def keep(self, ms=100):
        im = shot(self.pg, type="jpeg", quality=92).resize(self.size, Image.LANCZOS)
        if self.frames and self.frames[-1].tobytes() == im.tobytes(): self.times[-1] += ms
        else: self.frames.append(im); self.times.append(ms)

    def run(self, ms, show=True):
        for _ in range(max(1, round(ms / 100))):
            self.pg.clock.fast_forward(50); self.pg.clock.fast_forward(50)
            if show: self.keep()

    def hold(self, ms):
        self.run(100); self.times[-1] += ms - 100

    def save(self, name):
        """움직이는 WebP로 저장합니다. 같은 화질의 GIF보다 용량이 절반 정도입니다."""
        self.frames[0].save(DOCS / name, save_all=True, append_images=self.frames[1:], duration=self.times, loop=0, quality=62, method=5, minimize_size=True)
        print("saved", name, len(self.frames), "장", sum(self.times) / 1000, "초", os.path.getsize(DOCS / name) // 1024, "KB")


WIDE, SMALL = {"viewport": {"width": 1280, "height": 720}}, (800, 450)
click = lambda pg, sel: pg.evaluate("s => document.querySelector(s).click()", sel)


def eye_test(pg, film=None, grown=44, kid=6):
    """‘직접 확인하기’를 차례대로 실행합니다. 차가 grown m 앞에 있을 때 어른 눈높이에서 한 번, kid m 앞에 있을 때 아이 눈높이에서 한 번 누릅니다.
    (아이 눈높이에서는 9.8m 앞부터 보이므로 6m는 보이고 나서 0.45초 뒤) Math.random()을 0으로 고정해 두어야 합니다."""
    f = film or Film(pg, SMALL); now = lambda: pg.evaluate("document.querySelector('#eye .board span').textContent"); show = film is not None
    if not show: f.start()
    hold = lambda ms: f.hold(ms) if show else f.run(100, False)
    click(pg, "#eye .eye-set [data-go]"); f.run((64 - grown) / V * 1000, show); press(pg); f.run(500, show); hold(1300)
    click(pg, "#eye [data-down]"); f.run(1200, show); hold(1600); f.run(2200, False)
    for _ in range(80):      # 아이 눈높이에서 차가 다시 출발할 때까지
        if "아이 눈높이입니다" in now(): break
        f.run(100, False)
    f.run((34 - kid) / V * 1000, show); press(pg); f.run(600, show); hold(3400)      # 34m: Math.random()이 0일 때 차가 출발하는 곳


def press(pg):
    """화면의 빈 곳을 누름(차가 보이는 순간)"""
    pg.evaluate("document.querySelector('#eye canvas:not(.gl)').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }))")


def eye(b, url):
    """같은 횡단보도를 어른 눈높이와 아이 눈높이에서 본 화면. 첫 화면의 #eye를 조금씩 내린 다음 ‘직접 확인하기’를 실행합니다."""
    ctx, pg = page(b, url, **WIDE); pg.evaluate(EYE, 0); real(pg); fixed(pg); f = Film(pg, SMALL)
    for i in range(25):      # 어른 눈높이에서 1초, 2.4초 동안 내려간 뒤 아이 눈높이에서 1.4초
        pg.evaluate(EYE, i / 24); pg.wait_for_timeout(1200); f.keep(1000 if i == 0 else 1400 if i == 24 else 100)
    f.start(); eye_test(pg, f); ctx.close(); f.save("eye.webp")


def still(b, url):
    """3D 거리를 준비하는 동안 보여 주는 그림. 글자와 안내판 없이 거리만 찍습니다."""
    only = ".eye-view>:not(.gl),header,.skip{visibility:hidden!important}#eye.on .eye-view{height:100vh!important}"
    for name, size in (("eye.webp", {"viewport": {"width": 1600, "height": 900}}), ("eye-m.webp", {"viewport": {"width": 430, "height": 900}, "device_scale_factor": 2})):
        ctx, pg = page(b, url, **size); pg.evaluate(EYE, 0); real(pg); pg.add_style_tag(content=only); pg.wait_for_timeout(1500); im = shot(pg); ctx.close()
        im.save(ROOT / "site" / "assets" / name, quality=78, method=6); print("saved", name, im.size, (ROOT / "site" / "assets" / name).stat().st_size)


def driver(b, url):
    """같은 횡단보도를 운전석에서 본 화면. 42m 앞에서 시속 30km로 다가가, 아이가 8m 앞에 있을 때 누릅니다(Math.random()이 0일 때 42m에서 출발)."""
    ctx, pg = page(b, url, **WIDE); pg.evaluate(EYE, 1); real(pg); fixed(pg); f = Film(pg, SMALL); f.keep(900); f.start(); click(pg, '#eye [data-who="1"]'); f.run(900); f.hold(2200)
    click(pg, "#eye .eye-set [data-go]"); f.run((42 - 8) / V * 1000); press(pg); f.run(800); f.hold(3400); ctx.close(); f.save("driver.webp")


def walk(b, url):
    """자녀 보행로 체험 시뮬레이션."""
    ctx, pg = page(b, url, **WIDE); sim(pg); f = Film(pg, SMALL); f.start(); f.hold(1900)
    far = lambda: int(pg.evaluate("document.querySelector('.rh-to').textContent.replace(/[^0-9]/g, '')") or 0); hidden = lambda: pg.evaluate("document.querySelector('.rh-look').hidden")

    def go(n, show=True):
        for _ in range(n): pg.keyboard.press("Space"); f.run(400, show)
    R = json.loads(pg.get_attribute("#scene", "data-road"))["short"]; go(5)
    while R["m"] - far() < R["hot"][0][0] - 12: go(1, False)      # 가운데는 건너뜀
    f.run(900, False); go(5)
    for _ in range(30):
        if not hidden(): break
        go(1)
    f.run(600); f.hold(700); pg.keyboard.press("ArrowLeft"); f.run(900); f.hold(1300); pg.keyboard.press("ArrowDown"); f.run(1300); f.hold(1500); pg.keyboard.press("Space"); f.run(1500); f.hold(900)
    click(pg, ".rh-pick [data-r=safe]"); f.run(300, False)
    while far() > 105: go(1, False)
    f.run(900, False); go(13); f.run(600); f.hold(1800); ctx.close(); f.save("walk.webp")


# ---------------------------------------------------------------- 공유 이미지와 지도 스타일
def share(b, url):
    """공유 이미지(1200×630). 첫 화면은 동네 모형과 두 경로, /eye/는 어른과 아이의 눈으로 본 같은 횡단보도입니다."""
    ctx, pg = page(b, url, viewport={"width": 1200, "height": 630})
    pg.evaluate("""() => { const t = document.querySelector('#town'), box = document.createElement('div'); box.style.cssText = 'position:fixed;inset:0;z-index:99;background:#fff;overflow:hidden';
      const logo = document.querySelector('.logo').cloneNode(true); logo.style.cssText = 'position:absolute;left:64px;top:44px;height:auto;font-size:30px;gap:12px'; logo.querySelector('svg').style.cssText = 'width:42px;height:42px';
      const h = document.createElement('p'); h.style.cssText = 'position:absolute;left:64px;top:128px;margin:0;font-size:60px;font-weight:700;line-height:1.24;letter-spacing:-.045em'; h.innerHTML = '데려다줄 수 없어도<br>안심하고<br>보낼 수 있는 길';
      const p = document.createElement('p'); p.style.cssText = 'position:absolute;left:64px;top:384px;margin:0;font-size:27px;line-height:1.56;letter-spacing:-.03em;color:#45525e'; p.innerHTML = 'AI가 추천한 학원까지<br>최단경로와 안전경로를 비교합니다';
      const s = document.createElement('p'); s.style.cssText = 'position:absolute;left:64px;bottom:36px;margin:0;font-size:18px;line-height:1.5;letter-spacing:-.02em;color:#5f6c77'; s.innerHTML = '출처: GenRank.com(' + document.body.textContent.match(/20[0-9]+년 [0-9]+월 [0-9]+일 주 측정/)[0] + ')<br>보행 위험도: GROV · 지도: © OpenStreetMap contributors';
      t.style.cssText += ';position:absolute;left:auto;right:-46px;top:-14px;width:760px;margin:0'; t.querySelectorAll('.lay,.pip').forEach(e => e.remove()); t.querySelectorAll('.tag').forEach(e => { e.style.fontSize = '19px'; });
      box.append(t, logo, h, p, s); document.body.appendChild(box); }"""); pg.wait_for_timeout(900)
    shot(pg).save(ROOT / "site/home-share.png", optimize=True); ctx.close(); print("saved site/home-share.png"); half = []
    for z in (0, 1):      # 왼쪽은 어른(150cm), 오른쪽은 1학년(110cm)
        ctx, pg = page(b, url, viewport={"width": 598, "height": 630}); pg.add_style_tag(content=".band,#eye h2,#eye .board,.eye-lv,.eye-who{display:none!important}.eye-tag{font-size:24px!important;padding:6px 14px!important}"); pg.evaluate(EYE, z); real(pg); pg.evaluate(EYE, z); pg.wait_for_timeout(2500); half.append(shot(pg)); ctx.close()
    im = Image.new("RGB", (1200, 630), "white"); im.paste(half[0].crop((0, 0, 598, 630)), (0, 0)); im.paste(half[1].crop((0, 0, 598, 630)), (602, 0)); d = ImageDraw.Draw(im, "RGBA")
    d.rectangle([0, 0, 1200, 96], fill=(255, 255, 255, 240)); d.text((36, 24), "차가 보이면 바로 누르세요", font=font(40), fill=INK); d.text((1164, 34), "학원 가는 길", font=font(26), fill=INK, anchor="ra")
    for x, c, a, t in ((0, (20, 32, 43, 236), "어른에게는", "7초 전부터 보입니다"), (602, (217, 45, 32, 240), "키 122cm인 1학년에게는", "1.2초 전에야 보입니다")):
        d.rectangle([x, 494, x + 598, 630], fill=c); d.text((x + 36, 512), a, font=font(27), fill="white"); d.text((x + 36, 550), t, font=font(44), fill="white")
    im.save(ROOT / "site/eye-share.png", optimize=True); print("saved site/eye-share.png")


def grov(b, url):
    """GROV-3D 화면: 계산 방법 페이지에 연결된 예시 경로. 경로를 따라 흐르는 빛이 지나간 뒤에 촬영합니다."""
    path = re.search(r'/3d/\?p=[0-9a-f]+&amp;s=\w+', (ROOT / "dist/about/index.html").read_text(encoding="utf-8")).group(0).replace("&amp;", "&")
    for size, out in (((1440, 900), [((1120, 700), ROOT / "site/assets/grov3d.jpg")]),
                      ((1440, 810), [((1200, 675), ROOT / "view3d/preview.jpg"), ((1200, 675), ROOT / "view3d/preview.webp"), ((720, 405), ROOT / "view3d/preview-720.webp")])):
        pg = b.new_page(viewport={"width": size[0], "height": size[1]}, locale="ko-KR"); pg.goto(url + path, wait_until="load")
        pg.wait_for_function("document.documentElement.dataset.view3d === 'walk'", timeout=150000); pg.wait_for_timeout(9000); im = shot(pg).convert("RGB"); pg.close()
        for wh, f in out:
            im.resize(wh, Image.LANCZOS).save(f, quality=84, **({"method": 6} if f.suffix == ".webp" else {})); print("saved", f.relative_to(ROOT))


def style(b, url, size=(1000, 562), gap=10):
    """따로 저장한 지도 스타일이 이 사이트 밖에서도 작동하는지 확인합니다: 빈 화면에 이 파일만 넣어 네 곳을 표시합니다."""
    doc = (DOCS / "light-model-style.json").read_text(encoding="utf-8"); S = Image.new("RGB", (size[0] * 2 + gap, size[1] * 2 + gap), BG)
    for i, (x, y, z, p, r) in enumerate([(126.7653, 37.6792, 15.7, 52, 20), (126.9784, 37.5665, 15.3, 55, -20), (-73.9857, 40.7484, 15.2, 55, 29), (2.2945, 48.8584, 15.4, 55, -40)]):
        pg = b.new_page(viewport={"width": size[0], "height": size[1]}); pg.goto(url + "/404.html", wait_until="load")
        pg.evaluate("document.head.innerHTML = '<style>html,body,#m{margin:0;height:100%}</style>'; document.body.innerHTML = '<div id=m></div>'")
        pg.add_style_tag(url=url + "/assets/vendor/maplibre-gl.css"); pg.add_script_tag(url=url + "/assets/vendor/maplibre-gl.js")
        pg.evaluate("""([s, x, y, z, p, r]) => new Promise(ok => { new maplibregl.Map({ container: 'm', style: JSON.parse(s), center: [x, y], zoom: z, pitch: p, bearing: r, antialias: true, attributionControl: { compact: false } }).once('idle', ok); })""", [doc, x, y, z, p, r])
        pg.wait_for_timeout(1500); S.paste(shot(pg), ((i % 2) * (size[0] + gap), (i // 2) * (size[1] + gap))); pg.close()
    S.save(DOCS / "light-model-style.jpg", quality=84); print("saved light-model-style.jpg", S.size)


# ---------------------------------------------------------------- 묶음
def font(size):
    """이미지 아래 설명에 사용하는 글꼴: 저장소의 Pretendard(typeface/pretendard-ttf.tar.gz)."""
    tmp = pathlib.Path(tempfile.gettempdir()) / "hg-pretendard"; ttf = next(iter(tmp.glob("**/*Bold.ttf")), None) if tmp.exists() else None
    if ttf is None:
        with tarfile.open(ROOT / "typeface/pretendard-ttf.tar.gz") as t: t.extractall(tmp, filter="data")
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
    jobs = [desk, phones, how, pages, widths, walk, eye, driver, share, still, grov, style]; want = sys.argv[1:]; srv, url, _top = M.serve(str(ROOT / "dist"), "/hakwon-gil")
    exe = next((c for c in M.CHROME if c and os.path.exists(c)), None); px = os.environ.get("HTTPS_PROXY")
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=exe, args=WEBGL, proxy={"server": px, "bypass": "localhost,127.0.0.1"} if px else None)
            for job in jobs:
                if want and job.__name__ not in want: continue
                t = time.time(); job(b, url); print(f"{job.__name__}: {time.time() - t:.0f}초")
            b.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    main()
