#!/usr/bin/env python3
"""아이폰 Safari 점검: 만든 화면(dist/)을 Safari와 같은 엔진(WebKit)에서 아이폰 크기로 열어 확인하고 docs/safari-report.md에 기록합니다.

  python -m playwright install webkit                      (처음 한 번)
  python tests/safari_check.py --base /hakwon-gil          (빌드 다음에 실행. WebKit이 없으면 건너뜀)

아이폰에서는 Chrome 앱도 이 엔진을 사용합니다. 다른 점검은 모두 Chrome에서 실행하므로, 여기에서는 Safari에서 결과가 달라질 수 있는 부분만 확인합니다.
하나라도 어긋나면 종료 코드 1입니다.

  - 화면                 스크립트 오류와 가로 넘침이 없는지
  - 줄바꿈               ‘64.8%’가 ‘64.’과 ‘8%’로, ‘203곳(54.3%)’이 ‘203곳(’과 ‘54.3%)’로 나뉘는 곳이 없는지(app.js 11).
                         가운뎃점으로 이어 쓴 목록은 가운뎃점 뒤에서 나뉘어도 되고, 긴 주소(URL)는 제외
  - 검색                 학교 이름을 입력하면 그 학교가 맨 위에 표시되고 지우기 버튼이 보이는지
  - 시뮬레이션            아이 눈높이에서 걷는 화면에 위험도가 겹쳐 보이는지, ‘위에서 보기’의 지도가 멈춘 뒤에도 위험 구간과 경로가 화면에 남아 있는지(app.js 5의 mapOf). 세 번 열어 모두 확인
  - 아이 눈높이            ‘직접 확인하기’에서 차가 보일 때 누르면 시간이 표시되고, 눈높이를 낮추면 같은 차가 가려지는지(app.js 10)
"""
import argparse, datetime, io, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
from go_check import flat, serve      # noqa: E402  같은 방식으로 dist/를 제공

WIDTHS = [(393, 659, "iPhone 15"), (360, 640, "폭이 좁은 휴대폰")]

# 한 글자씩 위치를 읽어, 띄어 쓰지 않은 곳에서 줄이 바뀐 부분을 모두 찾음
SPLIT = r"""() => {
  const out = [], walk = document.createTreeWalker(document.body, 4), r = document.createRange(); let t;
  while ((t = walk.nextNode())) {
    const p = t.parentElement; if (!p || !t.data.trim() || p.closest('script,style,svg,textarea,select,code,[hidden],.maplibregl-map')) continue;
    let last = null; const d = t.data;
    for (let i = 0; i < d.length; i++) {
      if (/\s/.test(d[i])) { last = null; continue; }
      r.setStart(t, i); r.setEnd(t, i + 1); const b = r.getClientRects()[0]; if (!b || !b.width) continue;
      if (last && b.top > last.top + last.height * 0.6 && d[i - 1] !== '·' && !/[a-z0-9]-|\.com\/|\/$/.test(d.slice(Math.max(0, i - 12), i))) out.push(d.slice(Math.max(0, i - 8), i) + '|' + d.slice(i, i + 8));
      last = b;
    }
  }
  return out;
}"""


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--base", default="/hakwon-gil"); a = ap.parse_args()
    dist = ROOT / "dist"
    try:
        from playwright.sync_api import sync_playwright
        from PIL import Image
    except ImportError:
        print("safari_check: playwright나 Pillow가 없어 건너뜁니다"); return 0
    walks = json.load(open(dist / "data/schools.json", encoding="utf-8")); school = max(walks["schools"], key=lambda s: s[5])
    first = lambda d: sorted(x.name for x in (dist / d).iterdir() if x.is_dir())[0]
    place = re.search(r'href="[^"]*(/e/[^"#]+/)', (dist / f"s/{school[0]}/index.html").read_text(encoding="utf-8")).group(1)
    pages = [("첫 화면", "/"), ("학교", f"/s/{school[0]}/"), ("학원", place), ("AI에게 한 질문", f"/q/{first('q')}/"), ("질문 목록", "/q/"), ("지역", f"/r/{first('r')}/"), ("지역 목록", "/r/"),
             ("과목", f"/c/{first('c')}/"), ("과목 목록", "/c/"), ("안전시설이 먼저 필요한 곳", "/spots/"), ("계산 방법", "/about/"), ("아이 눈높이", "/eye/"), ("아이와 함께 걷기", "/go/")]
    base = serve(dist, a.base); rows = []; bad = 0

    def check(name, ok, got):
        nonlocal bad
        bad += 0 if ok else 1; rows.append(f"| {name} | {'통과' if ok else '**실패**'} | {got} |")
        if not ok:
            print("실패:", name, "·", got)

    with sync_playwright() as pw:
        try:
            b = flat(pw.webkit.launch())
        except Exception as e:      # noqa: BLE001  WebKit을 설치하지 않은 컴퓨터
            print("safari_check: WebKit이 없어 건너뜁니다 ·", str(e).splitlines()[0][:120]); return 0
        ver = b.version
        for w, h, who in WIDTHS:
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR"); pg = ctx.new_page(); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:120]))
            for name, path in pages:
                errs.clear(); pg.goto(base + path, wait_until="load"); pg.wait_for_timeout(700)
                over = pg.evaluate("document.documentElement.scrollWidth - innerWidth"); cut = pg.evaluate(SPLIT)
                check(f"{w}px · {name}", not errs and over <= 0 and not cut,
                      f"스크립트 오류 {len(errs)}건 · 가로 넘침 {'없음' if over <= 0 else str(over) + 'px'} · 낱말 중간에서 나뉜 곳 {len(cut)}곳" + (f" ({' / '.join((errs + cut)[:3])})" if errs or cut else ""))
            ctx.close()
        ctx = b.new_context(viewport={"width": 393, "height": 659}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR"); pg = ctx.new_page()
        pg.goto(base + "/", wait_until="load"); word = re.sub(r"초등학교$", "초", school[1]); pg.fill("#q", word)
        pg.wait_for_function("document.querySelectorAll('#hits li').length > 0", timeout=20000); top = pg.inner_text("#hits li a").replace("\n", " ")
        wipe = pg.locator(".wipe"); seen_ = wipe.is_visible(); wipe.tap() if seen_ else None; pg.wait_for_timeout(300); empty = pg.input_value("#q") == "" and not wipe.is_visible() and pg.locator("#hits li").count() == 0      # 지우기 버튼(×)
        check("학교 이름 검색", school[1] in top and seen_ and empty, f"‘{word}’ → {top} · 지우기 버튼을 누르면 검색창과 결과가 비워짐")
        ctx.close(); seen = []
        for _ in range(3):      # 지도의 마지막 화면이 그려지지 않는 문제는 열 때마다 달라질 수 있어 세 번 확인
            ctx = b.new_context(viewport={"width": 393, "height": 659}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR"); pg = ctx.new_page()
            pg.goto(base + "/", wait_until="load"); pg.evaluate("document.querySelector('#scene .rt[data-r=short]') && document.querySelector('#scene .rt[data-r=short]').click()"); pg.wait_for_timeout(500)
            go = pg.locator(".nexts .feel").first; go.scroll_into_view_if_needed(); go.tap(); pg.wait_for_selector(".reh.on", timeout=40000); pg.wait_for_timeout(1500)
            def dots():
                im = Image.open(io.BytesIO(pg.screenshot())).convert("RGB").resize((393, 659)); px = [im.getpixel((x, y)) for x in range(0, 393, 2) for y in range(70, 540, 2)]
                return sum(1 for r, g, c in px if r > 200 and g < 90 and c < 90), sum(1 for r, g, c in px if r > 210 and 110 < g < 190 and c < 110)
            for _ in range(5): pg.touchscreen.tap(190, 400); pg.wait_for_timeout(300)      # 주의 구간(주황색 바닥)까지 걸어감
            pg.wait_for_timeout(1500); walked = dots()[1]; pg.tap(".rh-plan"); pg.wait_for_selector(".reh.top", timeout=30000); pg.wait_for_timeout(5000); seen.append((walked, *dots()))
            ctx.close()
        ctx = b.new_context(viewport={"width": 393, "height": 659}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR"); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:120]))
        pg.goto(base + "/", wait_until="load"); pg.wait_for_timeout(700)
        if pg.locator("#eye .eye-set").count():      # 예시 경로에 신호등 없는 횡단보도가 있는 주에만 나오는 장면
            say = lambda: pg.inner_text("#eye .board b")
            pg.evaluate("() => { const r = document.querySelector('.eye-road'); scrollTo({ top: r.getBoundingClientRect().top + scrollY + r.offsetHeight - innerHeight, behavior: 'instant' }); }"); pg.wait_for_timeout(500)
            pg.tap("#eye .eye-set [data-go]"); pg.wait_for_timeout(4200); pg.touchscreen.tap(150, 300); pg.wait_for_timeout(400); saw = say(); pg.tap("#eye [data-down]")
            try: pg.wait_for_function("document.querySelector('#eye .board b').textContent.includes('보이지 않습니다')", timeout=20000)      # 그래픽 장치가 없는 컴퓨터에서는 3D 거리가 느리게 그려짐
            except Exception: pass      # noqa: BLE001
            gone = say()
            check("아이 눈높이", bool(re.match(r"[1-6]\.\d초 전에 보았습니다", saw)) and "보이지 않습니다" in gone and not errs, f"차가 보일 때 누름 → ‘{saw}’ · 눈높이를 낮춤 → ‘{gone}’")
        ctx.close(); b.close()
    check("시뮬레이션", all(w > 300 and r > 150 and o > 150 for w, r, o in seen), "세 번 열어 확인 · 아이 눈높이에서 걸을 때 바닥의 주황색 빗금 " + ", ".join(f"{w}개" for w, r, o in seen) + " · 위에서 보기의 위험 구간(빨간색)과 주의 구간(주황색) 점 " + ", ".join(f"{r}개·{o}개" for w, r, o in seen))
    today = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).date().isoformat()
    (ROOT / "docs/safari-report.md").write_text(f"""# 아이폰 Safari 점검

{today}에 `python tests/safari_check.py`를 실행한 결과입니다. 만든 화면을 Safari와 같은 엔진(WebKit {ver})에서 휴대폰 크기로 열어 확인했습니다. 아이폰에서는 Chrome 앱도 이 엔진을 사용합니다.

- {walks['week']} 주 데이터로 만든 화면
- 결과: **{'모두 통과' if not bad else f'{bad}건 실패'}** ({len(rows)}개 항목)

| 확인한 것 | 결과 | 내용 |
|---|---|---|
""" + "\n".join(rows) + "\n", encoding="utf-8")
    print(f"safari_check: {len(rows) - bad}/{len(rows)} 통과 → docs/safari-report.md"); return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
