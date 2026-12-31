#!/usr/bin/env python3
"""README에 넣는 화면 그림을 찍는다. dist/ 를 진짜 브라우저(Chromium)에 띄워 찍은 것만 쓰고, 손으로 그리거나 고치지 않는다.

  python tools/shots.py            (site/render.py, view3d/assemble.py 다음에. playwright 와 Pillow 가 있어야 한다)
  python tools/shots.py --sheets   (휴대폰 화면 아홉은 다시 찍지 않고 docs/ 에 있는 것으로 묶음 그림만 다시 만든다)

만드는 것
  docs/mobile-1-first.jpg … mobile-9-go.jpg   390×844(배율 2) 휴대폰 화면 아홉
  docs/phone.jpg    그 가운데 다섯을 나란히: 첫 화면, 화면을 내려 위험 구간에 들어선 때(먼저 묻는 주에는 1번을 고른 때), 돌아가는 길을 누른 때, AI 답 표와 그 아래 출처 줄, 학교 화면
  docs/widths.jpg   폭 320·768·1280 에서 연 첫 화면 (320은 한 열, 720부터 두 열)
  docs/demo.gif     첫 화면을 실제로 쓰는 모습(390×760 을 한 장씩 찍어 이음): 화면을 내려 갈림길까지 걷고(먼저 묻는 주에는 거기서 1번을 골라 붉은 포장이 깔리고), 가장 짧은 길을 끝까지 걷고, 갈림길에서 돌아가는 길을 눌러 다시 걷는다

잰 값(가로 넘침, 누르는 곳 높이, 첫 화면 자리)은 tests/mobile_check.py 가 따로 재서 docs/mobile-report.md 에 적는다.
"""
import io, json, os, pathlib, sys, tarfile, tempfile

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
import mobile_check as M  # noqa: E402  (같은 방식으로 dist/ 를 띄운다)

DOCS = ROOT / "docs"
BG, INK, EDGE = (233, 234, 236), (0, 0, 0), (120, 124, 130)
TO = """([sel, m, lane]) => { const s = document.querySelector(sel + ' .sheet'), r = s.getBoundingClientRect(), R = JSON.parse(document.querySelector(sel).dataset.road), k = r.width / R.w;
  window.scrollTo(0, r.top + scrollY + (R.y0 + (R.y1 - R.y0) * m / R.short.len) * k - innerHeight * 0.46); }"""


def shot(pg):
    return Image.open(io.BytesIO(pg.screenshot())).convert("RGB")


def phones(b, url):
    """휴대폰 화면 아홉. 서비스를 쓰는 순서대로 찍는다."""
    host = "http://" + url.split("/")[2]
    save = lambda pg, name: (shot(pg).save(DOCS / name, quality=76), print("saved", name))
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    pg = ctx.new_page()
    pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(1200); save(pg, "mobile-1-first.jpg")
    R = json.loads(pg.get_attribute("#scene", "data-road")); hot = R["short"]["hot"][0]
    place = pg.locator("#example .walk").get_attribute("data-url"); school = pg.locator("#example .fine a").first.get_attribute("href")
    asks = "ask" in (pg.get_attribute("#scene", "class") or "")
    (DOCS / ".asks").write_text("1" if asks else "")      # 묶음 그림의 글을 맞춘다(--sheets 로 따로 묶을 때도)
    if asks:      # 먼저 묻는 주: ② 는 1번(가장 짧은 길)을 고른 때. 붉은 포장이 깔리고 답이 나온다. ③ 은 돌아가는 길을 누른 때(안내판이 답을 2.6초 들고 있다가 걷는 말로 돌아온 뒤)
        pg.evaluate("(() => { const p = document.querySelector('#scene .plate'); scrollTo(0, p.getBoundingClientRect().top + scrollY - innerHeight * 0.34); })()"); pg.wait_for_timeout(400)
        pg.click("#scene .plate[data-r=short]"); pg.wait_for_timeout(1600); save(pg, "mobile-2-walk.jpg")
        pg.wait_for_timeout(1400); pg.click("#scene .plate[data-r=safe]"); pg.wait_for_timeout(700); save(pg, "mobile-3-detour.jpg")
    else:
        pg.evaluate(TO, ["#scene", (hot[0] + hot[1]) / 2, "short"]); pg.wait_for_timeout(500); save(pg, "mobile-2-walk.jpg")
        pg.click("#scene .plate[data-r=safe]"); pg.wait_for_timeout(500); save(pg, "mobile-3-detour.jpg")
    pg.click("#scene .plate[data-r=short]")
    # AI 답 표: 표와 그것을 푸는 문단, 출처 줄이 함께 보이게. 표가 없는 주에는 발견 절의 머리부터
    pg.evaluate("""(() => { const t = document.querySelector('#facts .tbl.said'); if (!t) { document.querySelector('#facts').scrollIntoView(); scrollBy(0, -8); return; }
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
    try:  # 지도 타일은 바깥에서 받는다. 못 받으면 앞서 찍어 둔 그림을 그대로 둔다
        art.locator("[data-map]").click(); pg.wait_for_timeout(9000); pg.locator("#mapbox").scroll_into_view_if_needed(); pg.evaluate("window.scrollBy(0,-10)"); pg.wait_for_timeout(2500)
        if "불러오지 못했습니다" not in pg.locator("#mapState").inner_text()[:80]:
            save(pg, "mobile-8-map.jpg")
    except Exception as e:
        print("map shot skipped:", str(e)[:120])
    pg.goto(url + "/go/", wait_until="load"); pg.wait_for_selector("#goDemo:not([disabled])"); pg.click("#goDemo")
    pg.wait_for_function("document.getElementById('goBoard').className.includes('hot')", timeout=60000); pg.wait_for_timeout(600); save(pg, "mobile-9-go.jpg")
    ctx.close()


def widths(b, url):
    """폭 셋에서 연 첫 화면."""
    out = []
    for w, h in ((320, 568), (768, 1024), (1280, 800)):
        small = w < 600
        ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if small else 1, is_mobile=small, has_touch=small, locale="ko-KR")
        pg = ctx.new_page(); pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(1200)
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
    print("saved demo.gif", len(q), "frames", os.path.getsize(DOCS / "demo.gif"), "bytes")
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
            b = p.chromium.launch(executable_path=exe, args=["--no-sandbox"])
            if "--sheets" not in sys.argv:
                phones(b, url)
                walk_gif(b, url)
            wide = widths(b, url)
            b.close()
    finally:
        srv.shutdown()
    m = lambda n: Image.open(DOCS / f"mobile-{n}.jpg").convert("RGB")
    asks = (DOCS / ".asks").exists() and (DOCS / ".asks").read_text() == "1"
    two = "② 1번을 고르면 붉은 포장이 깔림" if asks else "② 화면을 내려 위험 구간에"
    sheet([(m("1-first"), "① 첫 화면 390×844" + (": 먼저 묻는다" if asks else "")), (m("2-walk"), two), (m("3-detour"), "③ 돌아가는 길을 누름"), (m("4-facts"), "④ AI 답 표와 출처 줄"), (m("5-school"), "⑤ 학교 화면")], 844, DOCS / "phone.jpg")
    sheet(wide, 600, DOCS / "widths.jpg")


if __name__ == "__main__":
    main()
