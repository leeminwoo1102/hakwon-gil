#!/usr/bin/env python3
"""휴대폰 화면 자동 점검 — 만든 화면(dist/)을 실제 브라우저에 390px, 360px, 320px 폭으로 띄워 재고 docs/mobile-report.md 에 적는다.

  python tests/mobile_check.py --base /hakwon-gil          (빌드한 뒤. 배포 전에 GitHub Actions 에서도 돈다)

재는 것 (하나라도 어기면 종료 코드 1 → 배포하지 않는다)
  - 가로로 넘치는 것이 없다                      scrollWidth <= 화면 폭
  - 누르는 것은 모두 높이 44px 이상              버튼, 칩, 입력 칸, 고르기 상자, 메뉴, 바로 보기 링크, 체크 줄
  - 본문 글자 16px 이상, 가장 작은 글자 13px 이상
  - 한 열로 쌓인다                               길 카드(.walk)가 두 열로 갈라지지 않는다
  - 첫 화면: 한 줄 설명 바로 아래가 학교 입력 칸이다   입력 칸이 길 그림보다 위에 있고, 화면 높이의 60% 안에 다 들어온다.
                                               그 아래가 이번 주 길의 그림이고(맨 위 48px: 정문 표지와 큰 글자 첫 줄이 안내판 위로 보인다), ‘미리 걷기’ 버튼은 화면 아래에 붙은 안내판에 있어 스크롤하지 않고 보인다
  - ‘이제 할 일’ 버튼은 카드 폭을 다 쓴다
  - 화면의 글자가 모두 화면 글꼴(assets/type.css)에 있고, 글꼴 파일을 따로 받지 않는다   site/typecut.py 가 빠뜨린 글자가 없는지
    (검색 칸에 화면에 없는 글자를 치면 그때 그 글자의 조각을 받는지도 첫 화면에서 한 번 본다)
  - 그려진 화면에 흔한 꾸밈이 없다               브라우저가 계산한 스타일을 요소마다 읽어 센다: 그라데이션, 그림자, 흐림(유리) 효과, 둥근 상자,
                                               한쪽에만 색 띠를 두른 상자, 이모지 → 모두 0 이어야 한다. 화면에 실제로 쓰인 색도 적는다
그리고 첫 화면을 390px 와 1280px 에서 재어, 같은 요소가 폭에 따라 어디로 가는지(한 열 ↔ 두 열: 왼쪽에 설명과 학교 찾기, 오른쪽에 길 그림) 적는다.
또 첫 화면(/)과 같이 걷기 화면(/go/)은 꾸밈 규칙을 HTML 안에 넣는데, 머리(head)에는 첫 화면에 쓰는 규칙만 있고 전체 규칙은 HTML 끝에 있다(site/critical.py).
머리의 규칙만으로도 처음 보이는 화면이 한 픽셀도 다르지 않은지, HTML 끝의 규칙을 뺀 화면과 찍어서 비교한다.
"""
import argparse, collections, datetime, functools, hashlib, http.server, io, json, os, pathlib, re, shutil, sys, tempfile, threading

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "site"))
SIZES = [(390, 844, "iPhone 14 크기"), (360, 740, "갤럭시 S 크기"), (320, 640, "작은 휴대폰")]
CHROME = [os.environ.get("CHROME", ""), "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"]

MEASURE = r"""() => {
  const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && !e.closest('[hidden]'); };
  const q = s => [...document.querySelectorAll(s)].filter(vis);
  const taps = q('button, a.btn, select, input:not([type=checkbox]), .regs a, .hits a, header.band a, .todo label, .filters label');
  const small = taps.map(e => ({ h: Math.round(e.getBoundingClientRect().height), t: (e.innerText || e.placeholder || e.tagName).trim().slice(0, 18) })).filter(x => x.h < 44);
  const texts = q('main p, main li, main td, main th, main small, main span, main a, footer p').filter(e => (e.innerText || '').trim());   /* 그림(SVG) 안의 링크는 글자가 없다 */
  const fs = e => parseFloat(getComputedStyle(e).fontSize);
  const walk = document.querySelector('.walk');
  const next = q('.next .btn').filter(e => !e.matches('[data-print]'));
  const h1 = document.querySelector('h1'), inp = document.querySelector('#q');
  const main = document.querySelector('main'), cs = getComputedStyle(main);
  const bodyFs = fs(document.body), mainW = main.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
  return {
    overflow: document.documentElement.scrollWidth - window.innerWidth,
    taps: taps.length, minTap: Math.min(...taps.map(e => Math.round(e.getBoundingClientRect().height))), small,
    bodyFont: bodyFs, minFont: Math.min(...texts.map(fs)), lineHeight: Math.round(parseFloat(getComputedStyle(document.body).lineHeight) / bodyFs * 100) / 100,
    charsPerLine: Math.round(mainW / bodyFs), sidePad: parseFloat(cs.paddingLeft),
    walkCols: walk ? getComputedStyle(walk).gridTemplateColumns.split(' ').length * (getComputedStyle(walk).display === 'grid' ? 1 : 0) || 1 : null,
    nextWide: next.length ? Math.min(...next.map(e => e.getBoundingClientRect().width / e.closest('li').getBoundingClientRect().width)) : null,
    h1Bottom: h1 ? Math.round(h1.getBoundingClientRect().bottom + scrollY) : null,
    inputBottom: inp ? Math.round(inp.getBoundingClientRect().bottom + scrollY) : null,
  };
}"""

TRACE = r"""() => {
  const pick = ['header.band', '.hook', 'h1', '.find label', '#q', '#near', '#findState', '.trip .cap', '#scene .sheet', '.say .verdict', '.say .gain', '.plate', '.plate + .plate', '#scene .board', '#scene [data-walk]', '.nexts', '.trip .key', '.trip .opt', '#example h2', '#example > p', '.walk .hots', '.walk .tips', '.next li', '.todo', '#facts h2', '#facts .lede', '.facts li', '#again h2', '.quick .regs button', '.quick .regs a', '.fold summary'];
  const out = [];
  for (const s of pick) {
    const e = document.querySelector(s); if (!e) continue;
    const r = e.getBoundingClientRect(), c = getComputedStyle(e);
    out.push({ s, y: Math.round(r.top + scrollY), h: Math.round(r.height), w: Math.round(r.width), x: Math.round(r.left), font: c.fontSize, weight: c.fontWeight,
               bg: c.backgroundColor, text: (e.innerText || e.placeholder || '').trim().replace(/\s+/g, ' ').slice(0, 26) });
  }
  return out;
}"""


# 그려진 화면의 꾸밈을 센다: 브라우저가 계산한 스타일을 요소마다 읽는다 (CSS 파일을 글자로 찾는 것이 아니라 실제로 칠해진 값)
STYLE = r"""() => {
  const hex = c => { const m = c.match(/rgba?\((\d+), (\d+), (\d+)(?:, ([\d.]+))?\)/); if (!m || m[4] === '0') return null; return '#' + [1, 2, 3].map(i => (+m[i]).toString(16).padStart(2, '0')).join(''); };
  const out = { grad: 0, shadow: 0, blur: 0, round: 0, bar: 0, emoji: 0, n: 0, fill: {}, ink: {} };
  for (const e of document.querySelectorAll('body, body *')) {
    if (e.closest('svg, #map, script, style, noscript')) continue;
    const r = e.getBoundingClientRect(); if (!r.width || !r.height) continue;
    const c = getComputedStyle(e); out.n++;
    if (/gradient\(/.test(c.backgroundImage)) out.grad++;
    if (c.boxShadow !== 'none' || c.textShadow !== 'none') out.shadow++;
    if ((c.backdropFilter && c.backdropFilter !== 'none') || (c.filter && c.filter !== 'none')) out.blur++;
    if (parseFloat(c.borderTopLeftRadius) > 0 && r.width > 40) out.round++;                 /* 둥근 상자 (길 끝 동그라미와 내 자리 점 같은 작은 표식은 뺀다) */
    if (parseFloat(c.borderLeftWidth) >= 3 && parseFloat(c.borderTopWidth) === 0 && parseFloat(c.borderRightWidth) === 0 && r.height > 30) out.bar++;   /* 한쪽에만 색 띠 */
    const bg = hex(c.backgroundColor); if (bg) out.fill[bg] = (out.fill[bg] || 0) + Math.round(r.width * r.height);
    if ([...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) { const k = hex(c.color); if (k) out.ink[k] = (out.ink[k] || 0) + 1; }
  }
  out.emoji = (document.body.innerText.match(/\p{Extended_Pictographic}/gu) || []).filter(ch => !'©®™'.includes(ch)).length;
  return out;
}"""

# 첫 화면의 같은 요소가 폭에 따라 놓이는 자리
LAYOUT = r"""() => {
  const r = s => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(), c = getComputedStyle(e);
    return { x: Math.round(b.left), y: Math.round(b.top + scrollY), w: Math.round(b.width), h: Math.round(b.height), fs: parseFloat(c.fontSize), fw: c.fontWeight }; };
  const cols = s => { const e = document.querySelector(s); if (!e) return 1; const c = getComputedStyle(e); return c.display === 'grid' ? c.gridTemplateColumns.split(' ').length : 1; };
  return { vw: innerWidth, vh: innerHeight, pad: Math.round(document.querySelector('h1').getBoundingClientRect().left), h1: r('h1'), find: r('#find'), q: r('#q'), near: r('#near'), quick: r('.quick .regs > *'),
           scene: r('#scene .sheet'), say: r('.say'), lead: r('.lead'), board: r('#scene .board'), demo: r('#scene [data-walk]'), hots: r('.walk .hots'), next: r('.walk .next'), walkCols: cols('.walk'),
           hot: [...document.querySelectorAll('#scene .rp-hot')].map(e => Math.round(e.getBoundingClientRect().top + scrollY)).sort((a, b) => a - b)[0] || null };
}"""


HEAD_ONLY = [("/go/", 390, 844), ("/go/", 320, 640), ("/go/", 768, 1024), ("/go/", 1280, 800)]      # 같이 걷기 화면만 꾸밈 규칙을 HTML 안에 넣는다. 첫 화면은 style.css 를 따로 받는다(아래 front)
FRONT = {"body": 5000, "link": 7500, "window": 20000}      # 첫 화면 HTML 의 앞쪽에 와야 하는 것(바이트): 본문 시작 · 첫 GenRank.com 세부 링크(질문 · 브랜드 · 카테고리) · 답 바로 아래의 할 일 넷(.nexts)과 ‘왜 안전경로로 보내야 할까요’ 구획의 시작


LATE = ".lead .film, .lead .why, #locmap > *, #pstmap > *, .lgd"    # (.why: 넓고 높은 화면에서만 지도 아래에 보이는 문단. 맨 끝이라 아무것도 밀지 않는다 · #locmap > * · #pstmap > *: 지도 자리(크기 · 테)는 비교하고, 뒤에 그려지는 지도의 그림은 비교하지 않는다)
# 전체 규칙이 온 뒤에야 나타나는 것(시연 영상 칸. 머리에는 감추는 규칙 하나만 둔다): 비교할 때는 두 화면에서 모두 감추고, 나타나도 학교 입력 칸을 밀지 않는지 따로 잰다
FIND_BOX = "(() => { const e = document.getElementById('find'); if (!e) return null; const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; })()"


def front(dist):
    """첫 화면 HTML 에서 본문과 출처 링크가 앞쪽에 있는가. 읽는 쪽(검색 로봇 · 미리보기 · 심사)은 HTML 을 앞에서부터 읽다가 끊는다.
    → {body: 본문 시작, first: 첫 GenRank.com 링크의 주소, q·e·c: 질문·브랜드·카테고리 링크의 자리, nexts: 할 일 넷, facts: ‘왜 안전경로’ 구획의 자리, size: 전체} (모두 바이트)"""
    html = (pathlib.Path(dist) / "index.html").read_text(encoding="utf-8")
    at = lambda i: len(html[:i].encode("utf-8")) if i >= 0 else -1
    links = [(m.start(), m.group(1)) for m in re.finditer(r'<a [^>]*href="https://www\.genrank\.com/ko-kr([^"]*)"', html)]
    pos = lambda kind: next((at(i) for i, p in links if p.startswith("/" + kind + "/")), -1)
    return {"body": at(html.index("<body")), "first": links[0][1] if links else "", "q": pos("q"), "e": pos("e"), "c": pos("c"),
            "nexts": at(html.find('class="nexts"')), "facts": at(html.find('id="facts"')), "size": len(html.encode("utf-8")), "inline": len(re.findall(r"<style\b", html)) - len(re.findall(r"<noscript><style\b", html))}      # 스크립트 없는 브라우저용 한 줄(<noscript><style>)은 세지 않는다


def head_only(b, url):
    """머리의 꾸밈 규칙만으로 그린 첫 화면 == 전체 규칙으로 그린 첫 화면 인가. [(주소, 폭, 높이, 머리 규칙 글자 수, 본문이 시작하는 자리(바이트), 다른 곳)]"""
    out = []
    for path, w, h in HEAD_ONLY:
        shots, info = [], {}
        for cut in (False, True):
            ctx = b.new_context(viewport={"width": w, "height": h}, locale="ko-KR", device_scale_factor=1)
            pg = ctx.new_page()
            def handler(route, request, cut=cut):       # Playwright 는 (route, request) 를 넘긴다: cut 을 둘째 자리에 두면 요청 객체가 들어가 늘 참이 된다
                r = route.fetch(); html = r.body().decode("utf-8")
                info.update(head=len(re.search(r"<style>(.*?)</style>", html, flags=re.S).group(1)), body=len(html[:html.index("<body")].encode("utf-8")),
                            rest=bool(re.search(r'<style id="rest">', html)))
                route.fulfill(response=r, body=re.sub(r'<style id="rest">.*?</style>', "", html, flags=re.S) if cut else html)
            pg.route(url + path, handler)
            pg.goto(url + path, wait_until="load"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(600)
            info["rest" + str(int(cut))] = pg.evaluate("!!document.getElementById('rest')")
            box0 = pg.evaluate(FIND_BOX)
            pg.evaluate("s => document.querySelectorAll(s).forEach(e => e.style.setProperty('display', 'none', 'important'))", LATE)
            if not cut and pg.evaluate(FIND_BOX) != box0: info["moved"] = True
            shots.append(pg.screenshot()); ctx.close()
        if info.get("rest0") is not True or info.get("rest1") is not False:      # 비교하는 두 화면이 정말 ‘전체 규칙 있음’과 ‘없음’인지
            out.append((path, w, h, info.get("head", 0), info.get("body", 0), "비교할 두 화면을 만들지 못함(전체 규칙을 뺀 화면과 둔 화면이 같음)")); continue
        diff = None
        if hashlib.sha256(shots[0]).digest() != hashlib.sha256(shots[1]).digest():
            from PIL import Image, ImageChops
            box = ImageChops.difference(Image.open(io.BytesIO(shots[0])).convert("RGB"), Image.open(io.BytesIO(shots[1])).convert("RGB")).getbbox()
            diff = f"x {box[0]}–{box[2]}, y {box[1]}–{box[3]}" if box else None
        if info.get("moved"): diff = "늦게 나타나는 시연 영상 칸이 학교 입력 칸을 밂"
        if not info.get("rest"): diff = "HTML 끝에 전체 규칙(<style id=\"rest\">)이 없음"
        out.append((path, w, h, info.get("head", 0), info.get("body", 0), diff))
    return out


def serve(dist, base):
    top = pathlib.Path(tempfile.mkdtemp())
    os.symlink(dist, top / base.strip("/"))
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(top)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}{base}", top


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dist", default=str(ROOT / "dist")); ap.add_argument("--base", default="/hakwon-gil")
    ap.add_argument("--out", default=str(ROOT / "docs/mobile-report.md"))
    a = ap.parse_args()
    exe = next((c for c in CHROME if c and os.path.exists(c)), None)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        exe = None
    if not exe:
        print("mobile_check: no browser here — skipped"); return 0
    import typecut, critical
    have = typecut.loaded(pathlib.Path(a.dist))                       # 화면 글꼴에 든 글자
    absent = set(json.loads((pathlib.Path(a.dist) / "assets/type.json").read_text(encoding="utf-8"))["notInFont"])   # Gothic A1 에 아예 없는 글자(한자 몇 자)
    srv, url, top = serve(a.dist, a.base)
    rows, fails, trace, typed, style, wide_style, lay = [], [], [], None, [], [], {}
    # 지도 위에서 휠을 굴려도 화면이 그대로 내려가야 한다: 지도는 모두 app.js 의 mapOf 로 만든다(마우스에는 cooperativeGestures 를 켜지 않는다. 켜면 지도가 어두워지고 영어 안내가 뜬다)
    js = (pathlib.Path(a.dist) / "assets/app.js").read_text(encoding="utf-8")
    if js.count("new maplibregl.Map(") != 1 or "cooperativeGestures: TOUCH, scrollZoom: TOUCH" not in js:
        fails.append("지도의 손짓: mapOf 를 거치지 않은 지도가 있거나, 마우스에도 cooperativeGestures 가 켜져 있음 (site/assets/app.js 5)")
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=exe, args=["--no-sandbox"])
        for w, h, label in SIZES:
            pg = b.new_page(viewport={"width": w, "height": h}, is_mobile=True, has_touch=True, device_scale_factor=2)
            files = []
            pg.on("request", lambda r: files.append(r.url) if r.url.endswith(".woff2") else None)
            pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(500)
            school = pg.locator(".quick a").first.get_attribute("href")
            place = pg.locator("#example .walk").first.get_attribute("data-url")
            region = pg.locator("#regions .blocks a").first.get_attribute("href")
            pages = [("첫 화면", "/"), ("학교", school[len(a.base):]), ("학원(길)", place[len(a.base):].split("#")[0]), ("지역", region[len(a.base):])]
            place_path = pages[2][1]
            pg.goto(url + pages[3][1], wait_until="load")
            pages.append(("질문", pg.locator("table.tbl tbody th a").first.get_attribute("href")[len(a.base):]))
            pages += [("같이 걷기", "/go/"), ("먼저 고칠 자리", "/spots/"), ("질문 목록", "/q/"), ("종목", "/c/"), ("계산 방법", "/about/"), ("없는 주소", "/404.html")]
            for name, path in pages:
                del files[:]
                pg.goto(url + path, wait_until="load"); pg.wait_for_timeout(400)
                m = pg.evaluate(MEASURE); m.update(page=name, path=path, w=w, h=h)
                shown = pg.evaluate("() => document.body.innerText + [...document.querySelectorAll('[placeholder]')].map(e => e.placeholder).join('')")
                m.update(offType="".join(sorted(c for c in set(shown) if not c.isspace() and c not in have and c not in absent)), fontFiles=len(files),
                         ready=pg.evaluate("""() => ['400', '700', '900'].every(w => document.fonts.check(w + ' 20px "Gothic A1"'))"""))
                rows.append(m)
                bad = []
                if m["offType"] or m["fontFiles"] or not m["ready"]: bad.append(f"화면 글꼴 밖 글자 '{m['offType']}', 따로 받은 글꼴 파일 {m['fontFiles']}개, 글꼴 준비 {m['ready']}")
                if m["overflow"] > 0: bad.append(f"가로 넘침 {m['overflow']}px")
                if m["small"]: bad.append(f"44px 미만 {m['small'][:3]}")
                if m["bodyFont"] < 16 or m["minFont"] < 13: bad.append(f"글자 {m['bodyFont']}/{m['minFont']}px")
                if m["walkCols"] and m["walkCols"] > 1: bad.append("길 카드가 두 열")
                if m["nextWide"] is not None and m["nextWide"] < 0.8: bad.append(f"할 일 버튼 폭 {m['nextWide']:.2f}")
                if name == "첫 화면":
                    L = pg.evaluate(LAYOUT)
                    if L["q"]["y"] + L["q"]["h"] > 0.6 * h or L["q"]["y"] > L["scene"]["y"] or L["q"]["y"] < L["h1"]["y"]:
                        bad.append(f"학교 입력 칸이 한 줄 설명 바로 아래, 화면 높이의 60% 안에 있지 않음 (입력 칸 y {L['q']['y']}, 길 그림 y {L['scene']['y']}, 화면 높이 {h})")
                    m["qEnd"] = round(100 * (L["q"]["y"] + L["q"]["h"]) / h)
                    # 글자를 치지 않고 한 번 누르는 ‘미리 걷기’: 화면 아래에 붙은 안내판에 있어, 어느 크기에서도 스크롤하지 않고 보여야 한다.
                    # 그림은 입력 칸 아래에서 시작하고, 맨 위 48px(정문 표지와 큰 글자 첫 줄)이 아래에 붙은 안내판 위로 보여야 한다
                    if not L["demo"] or L["demo"]["y"] < L["q"]["y"] or L["demo"]["y"] + L["demo"]["h"] > h or not L["board"] or L["scene"]["y"] + 48 > L["board"]["y"]:
                        bad.append(f"‘미리 걷기’와 길 그림이 입력 칸 아래 첫 화면 안에 있지 않음 (버튼 y {L['demo'] and L['demo']['y']}, 그림 y {L['scene']['y']}, 안내판 y {L['board'] and L['board']['y']}, 화면 높이 {h})")
                    m["demoEnd"] = round(100 * (L["demo"]["y"] + L["demo"]["h"]) / h) if L["demo"] else None
                    if w == 390: lay[390] = L
                if w == 390:                                          # 그려진 화면의 꾸밈: 화면 종류마다 한 번
                    st = pg.evaluate(STYLE); st.update(page=name); style.append(st)
                    if st["grad"] or st["shadow"] or st["blur"] or st["round"] or st["bar"] or st["emoji"]:
                        bad.append(f"꾸밈: 그라데이션 {st['grad']} 그림자 {st['shadow']} 흐림 {st['blur']} 둥근 상자 {st['round']} 한쪽 색 띠 {st['bar']} 이모지 {st['emoji']}")
                if bad: fails.append(f"{w}px {name} {path}: " + "; ".join(bad))
                if name == "첫 화면" and w == 390:
                    trace = pg.evaluate(TRACE)
                    pg.focus("#q")                                                # 검색 칸: 화면에 없는 글자를 치면 그 글자의 조각을 받는다
                    order = pg.evaluate("""() => { const rest = document.querySelector('link[href$="/assets/fonts/fonts.css"]'), own = document.querySelector('#type');
                                                   return !!rest && !!own && !!(rest.compareDocumentPosition(own) & Node.DOCUMENT_POSITION_FOLLOWING); }""")
                    del files[:]; pg.fill("#q", "뷁"); pg.wait_for_timeout(900)
                    typed = len(files)
                    if "뷁" in have or not order or typed < 1: fails.append(f"390px 첫 화면: 검색 칸에 친 글자의 글꼴 조각을 받지 못함 (목록 순서 {order}, 받은 파일 {typed}개)")
            pg.close()
        # 넓은 화면의 꾸밈도 같은 방법으로 센다(무대와 두 바닥은 넓은 화면에만 있다)
        pg = b.new_page(viewport={"width": 1440, "height": 900})
        for name, path in pages:
            pg.goto(url + path, wait_until="load"); pg.wait_for_timeout(700)
            st = pg.evaluate(STYLE); st.update(page=name); wide_style.append(st)
            if st["grad"] or st["shadow"] or st["blur"] or st["round"] or st["bar"] or st["emoji"]:
                fails.append(f"1440px {name} {path}: 꾸밈: 그라데이션 {st['grad']} 그림자 {st['shadow']} 흐림 {st['blur']} 둥근 상자 {st['round']} 한쪽 색 띠 {st['bar']} 이모지 {st['emoji']}")
        pg.close()
        pg = b.new_page(viewport={"width": 1280, "height": 800})          # 책상 화면: 같은 첫 화면이 두 열로 바뀌는지
        pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(500)
        lay[1280] = pg.evaluate(LAYOUT)
        wide_over = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
        D = lay[1280]
        if wide_over > 0 or D["scene"]["x"] <= D["find"]["x"] + D["find"]["w"] or abs(D["near"]["y"] - D["q"]["y"]) > 4:
            fails.append(f"1280px 첫 화면: 두 열 배치가 아님 (가로 넘침 {wide_over}px, 길 그림 x {D['scene']['x']}, 버튼 y {D['near']['y']} / 입력 칸 y {D['q']['y']})")
        # 책상 화면: 길을 따라 내려가도 왼쪽 열(한 줄 설명과 학교 입력 칸)은 화면에 붙어 있어야 한다
        pg.evaluate("window.scrollTo(0, 600)"); pg.wait_for_timeout(300)
        stuck = pg.evaluate("Math.round(document.querySelector('#q').getBoundingClientRect().top)")
        if not 0 <= stuck <= 400:
            fails.append(f"1280px 첫 화면: 600px 내려간 뒤 학교 입력 칸이 화면에 붙어 있지 않음 (입력 칸의 화면 y {stuck})")
        pg.close()
        # 책상 화면의 학원 페이지(1100px 이상): 왼쪽에 무대(모형 지도)가 붙어 있고, 오른쪽 한 열에 길바닥 그림 → 숫자와 할 일
        pg = b.new_page(viewport={"width": 1280, "height": 800})
        pg.goto(url + place_path, wait_until="load"); pg.wait_for_timeout(500)
        PLACE = """() => { const w = document.querySelector('details.walk[open]'), g = w.querySelector('.ground').getBoundingClientRect(), i = w.querySelector('.info').getBoundingClientRect(),
          s = document.querySelector('#pst'), sr = s ? s.getBoundingClientRect() : null;
          return {over: document.documentElement.scrollWidth - innerWidth, gx: Math.round(g.left), gw: Math.round(g.width), ix: Math.round(i.left), iw: Math.round(i.width), sameRow: Math.abs(g.top - i.top) < 8,
                  below: i.top >= g.bottom - 8, sx: sr ? Math.round(sr.left) : -1, sw: sr ? Math.round(sr.width) : 0, sh: sr ? Math.round(sr.height) : 0, st: sr ? Math.round(sr.top) : -1}; }"""
        C = pg.evaluate(PLACE)
        lay["place"] = C
        if C["over"] > 0 or C["sw"] < 400 or C["gx"] < C["sx"] + C["sw"] or not C["below"] or abs(C["ix"] - C["gx"]) > 4:
            fails.append(f"1280px 학원 화면: 왼쪽 무대 + 오른쪽 한 열(그림 → 숫자)이 아님 ({C})")
        pg.evaluate("window.scrollTo(0, 600)"); pg.wait_for_timeout(300)
        S2 = pg.evaluate(PLACE)
        if not -2 <= S2["st"] <= 2:
            fails.append(f"1280px 학원 화면: 600px 내려간 뒤 무대가 화면에 붙어 있지 않음 (무대의 화면 y {S2['st']})")
        pg.close()
        # 그보다 좁은 책상·태블릿(760~1099px): 무대 없이, 펼친 길은 왼쪽에 길바닥 그림 · 오른쪽에 숫자와 할 일
        pg = b.new_page(viewport={"width": 1000, "height": 800})
        pg.goto(url + place_path, wait_until="load"); pg.wait_for_timeout(500)
        C2 = pg.evaluate(PLACE)
        lay["place1000"] = C2
        if C2["over"] > 0 or not C2["sameRow"] or C2["ix"] < C2["gx"] + C2["gw"] or C2["sw"] > 0:
            fails.append(f"1000px 학원 화면: 그림과 숫자가 두 열로 놓이지 않음 ({C2})")
        pg.close()
        pg = b.new_page(viewport={"width": 1280, "height": 660})          # 노트북 화면 높이: 왼쪽 열의 학교 입력 칸과 오른쪽 열의 ‘미리 걷기’가 스크롤하지 않고 함께 보여야 한다
        pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(500)
        N = pg.evaluate(LAYOUT)
        if N["demo"]["x"] <= N["find"]["x"] + N["find"]["w"] or N["demo"]["y"] + N["demo"]["h"] > 660 or N["q"]["y"] + N["q"]["h"] > 660:
            fails.append(f"1280×660 첫 화면: 입력 칸과 ‘미리 걷기’가 한 화면에 나란히 있지 않음 (버튼 x {N['demo']['x']} y {N['demo']['y']}, 입력 칸 y {N['q']['y']})")
        pg.close()
        heads = head_only(b, url)                                         # 머리의 규칙만으로 그린 첫 화면
        for path, w, h, n, at, diff in heads:
            if diff: fails.append(f"{w}×{h} {path}: 머리의 꾸밈 규칙만으로 그린 첫 화면이 다름 ({diff}) — site/critical.py 의 이름 목록에 빠진 것이 있음")
            if at > 16000: fails.append(f"{path}: 본문이 HTML 의 {at:,}바이트째에서야 시작함 (16,000 안이어야 함)")
        b.close()
    F = front(a.dist)                                                     # 첫 화면 HTML 의 앞쪽
    if F["inline"]: fails.append(f"/: HTML 안에 꾸밈 규칙(<style>)이 {F['inline']}개 들어 있음 — 첫 화면은 style.css 를 따로 받아 머리를 짧게 둔다")
    if F["body"] > FRONT["body"]: fails.append(f"/: 본문이 HTML 의 {F['body']:,}바이트째에서야 시작함 ({FRONT['body']:,} 안이어야 함)")
    if not F["first"].startswith("/q/"): fails.append(f"/: HTML 에 처음 나오는 GenRank.com 링크가 질문 페이지가 아님 ({F['first'] or '없음'})")
    for k, name in (("q", "질문"), ("e", "브랜드"), ("c", "카테고리")):
        if not 0 < F[k] <= FRONT["link"]: fails.append(f"/: GenRank.com {name} 페이지 링크가 HTML 의 {F[k]:,}바이트째 ({FRONT['link']:,} 안이어야 함)")
    for k, name in (("nexts", "답 바로 아래의 할 일 넷"), ("facts", "‘왜 안전경로로 보내야 할까요’")):
        if not 0 < F[k] <= FRONT["window"]: fails.append(f"/: {name}이 HTML 의 {F[k]:,}바이트째에서 시작함 ({FRONT['window']:,} 안이어야 함)")
    # 코드 파일도 같다: 설명보다 코드가 먼저. 화면에 알리는 코드(app.js)와 새 주를 가르는 코드(weekly.py)가 파일 맨 앞에 있어야 한다
    TOP = [("site/assets/app.js", "var NOTE = HG.NOTE = {", 600), ("site/assets/app.js", "HG.told = function", 1200), ("site/assets/app.js", "HG.getJSON = function", 1800),
           ("pipeline/weekly.py", "def main():", 800), ("pipeline/weekly.py", "if live == have and not force:", 1400), ("pipeline/weekly.py", "read_new_week(live)", 1700)]
    tops = []
    for f, what, limit in TOP:
        at = (ROOT / f).read_text(encoding="utf-8").find(what); tops.append((f, what, at, limit))
        if not 0 <= at <= limit: fails.append(f"{f}: `{what}` 가 {at:,}자째에 있음 ({limit:,}자 안이어야 함)")
    srv.shutdown(); shutil.rmtree(top, ignore_errors=True)

    week = json.load(open(ROOT / "work/snapshot.json", encoding="utf-8"))["week"]
    out = ["# 휴대폰 화면 자동 점검", "",
           "`tests/mobile_check.py` 가 만든 파일입니다. 만든 화면을 Chrome 에 휴대폰 크기로 띄워 잰 값이고, 배포 전에 GitHub Actions 에서 같은 점검이 돕니다(어기면 배포하지 않음).", "",
           f"- 잰 날: {datetime.date.today().isoformat()} · 측정 주 {week} 데이터로 만든 화면",
           f"- 결과: **{'모두 통과' if not fails else str(len(fails)) + '건 어김'}** ({len(rows)}개 화면 × 조건 8가지, 1280px 첫 화면의 두 열 배치, 첫 화면 HTML 의 앞쪽 자리, 머리의 꾸밈 규칙만으로 그린 같이 걷기 화면 {len(heads)}가지)",
           f"- 글꼴: 화면 글꼴(`assets/type.css`)에 든 글자 {len(have):,}자. 화면마다 그 밖의 글자가 없는지, 글꼴 파일을 따로 받지 않는지 봅니다. "
           f"검색 칸에 화면에 없는 글자(‘뷁’)를 쳤을 때 받은 글꼴 조각: {typed}개", "",
           "| 폭 | 화면 | 가로 넘침 | 누르는 것 (개수 · 가장 낮은 높이) | 본문 글자 · 줄 간격 | 가장 작은 글자 | 한 줄 글자 수 | 좌우 여백 | 열 | 화면 글꼴 밖 글자 · 따로 받은 글꼴 파일 |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for m in rows:
        out.append(f"| {m['w']}px | {m['page']} `{m['path'][:34]}` | {'없음' if m['overflow'] <= 0 else str(m['overflow']) + 'px'} | {m['taps']}개 · {m['minTap']}px | "
                   f"{m['bodyFont']:g}px · {m['lineHeight']} | {m['minFont']:g}px | 약 {m['charsPerLine']}자 | {m['sidePad']:g}px | {m['walkCols'] or 1} | {m['offType'] or '없음'} · {m['fontFiles']}개 |")
    P, D = lay[390], lay[1280]
    side = lambda L: "입력 칸 아래 한 줄 전체" if L["near"]["y"] > L["q"]["y"] + 4 else f"입력 칸 오른쪽 같은 줄(x {L['near']['x']})"
    scene = lambda L: f"오른쪽 열 x {L['scene']['x']}, 폭 {L['scene']['w']} × 높이 {L['scene']['h']}" if L["scene"]["x"] > L["find"]["x"] + L["find"]["w"] else f"학교 찾기 아래 y {L['scene']['y']}, 폭 {L['scene']['w']} × 높이 {L['scene']['h']}"
    demo = lambda L: ("오른쪽 열의 안내판" if L["demo"]["x"] > L["find"]["x"] + L["find"]["w"] else "화면 아래에 붙은 안내판") + f" y {L['demo']['y']} (화면 높이의 {round(100 * (L['demo']['y'] + L['demo']['h']) / L['vh'])}% 안)"
    out += ["", "## 같은 첫 화면이 폭에 따라 놓이는 자리 (390px ↔ 1280px)", "",
            "브라우저에 그려진 요소의 자리(px)를 잰 값입니다. 휴대폰에서는 한 열로 쌓이고, 넓은 화면에서는 왼쪽에 한 줄 설명과 학교 찾기가 붙어 있고 오른쪽에서 길 그림이 내려갑니다. 학원 페이지의 펼친 길도 넓은 화면에서는 그림 옆에 숫자와 할 일이 옵니다.", "",
            "| 무엇 | 390×844 (휴대폰) | 1280×800 (책상) |", "|---|---|---|",
            f"| 좌우 여백 | {P['pad']}px | {D['pad']}px |",
            f"| 한 줄 설명 `h1` | y {P['h1']['y']}, 폭 {P['h1']['w']}, {P['h1']['fs']:g}px·{P['h1']['fw']}, 높이 {P['h1']['h']} | y {D['h1']['y']}, 폭 {D['h1']['w']}, {D['h1']['fs']:g}px·{D['h1']['fw']}, 높이 {D['h1']['h']} |",
            f"| 학교 입력 칸 `#q` | y {P['q']['y']} (화면 높이의 {round(100 * (P['q']['y'] + P['q']['h']) / P['vh'])}% 안), 폭 {P['q']['w']} × 높이 {P['q']['h']}, 글자 {P['q']['fs']:g}px | y {D['q']['y']}, 폭 {D['q']['w']} × 높이 {D['q']['h']} |",
            f"| ‘내 위치에서 가까운 학교’ | {side(P)}, 폭 {P['near']['w']} × 높이 {P['near']['h']} | {side(D)}, 폭 {D['near']['w']} |",
            f"| 길 그림 `#scene .sheet` | {scene(P)} | {scene(D)} |",
            f"| 그림의 첫 붉은 구간(답을 고른 뒤) | y {P['hot']} | y {D['hot']} |",
            f"| 길바닥의 큰 글자 `.say` | x {P['say']['x']} y {P['say']['y']}, 폭 {P['say']['w']} × 높이 {P['say']['h']} | x {D['say']['x']} y {D['say']['y']}, 폭 {D['say']['w']} × 높이 {D['say']['h']} |" if P["say"] and D["say"] else "| 길바닥의 큰 글자 | 이번 주 길은 갈림길이 정문 가까이에 있어 그림 위에 적음 | 같음 |",
            f"| ‘미리 걷기’ 버튼 `[data-walk]` | {demo(P)}, 폭 {P['demo']['w']} × 높이 {P['demo']['h']}, 안내판 폭 {P['board']['w']} | {demo(D)}, 폭 {D['demo']['w']}, 안내판 폭 {D['board']['w']} |",
            f"| 이 길에서 할 일 `.walk` | {P['walkCols']}열: 로드뷰(폭 {P['hots']['w']}) → 물어볼 것 → 이제 할 일(폭 {P['next']['w']}) | {D['walkCols']}열 틀, 할 일 폭 {D['next']['w']} |" if P["hots"] and P["next"] else f"| 이 길에서 할 일 `.walk` | {P['walkCols']}열 | {D['walkCols']}열 |",
            f"| 학원 페이지의 펼친 길 `details.walk` | 한 열: 그림 → 숫자 → 할 일 | 왼쪽에 붙어 있는 무대(모형 지도) 폭 {lay['place']['sw']} × 높이 {lay['place']['sh']}, 오른쪽 한 열 x {lay['place']['gx']} 폭 {lay['place']['gw']}에 그림 → 숫자와 할 일 (1000px 에서는 두 열: 그림 폭 {lay['place1000']['gw']}, 그 옆 x {lay['place1000']['ix']} 폭 {lay['place1000']['iw']}) |"]
    out += ["", "## 첫 화면이 390px 에서 놓이는 순서", "",
            f"위에서부터의 위치(y), 높이, 폭, 글자 크기·굵기입니다. 한 줄 설명 바로 아래가 학교 입력 칸이고(y {P['q']['y']}), 그 아래가 이번 주 길의 그림입니다(y {P['scene']['y']}). 화면 높이 {P['vh']}px 안에 입력 칸, ‘내 위치’ 버튼, 길 그림의 정문과 물음(‘어느 길로 보낼까요?’ y {P['say']['y']}), 화면 아래에 붙은 안내판의 ‘미리 걷기’ 버튼(y {P['demo']['y']})이 들어옵니다. "
            + "입력 칸의 아래 끝은 " + ", ".join(f"{m['w']}×{m['h']} 화면에서 높이의 {m['qEnd']}%" for m in rows if m["page"] == "첫 화면" and "qEnd" in m) + " 자리이고, "
            + "‘미리 걷기’ 버튼의 아래 끝은 " + ", ".join(f"{m['w']}×{m['h']}에서 {m['demoEnd']}%" for m in rows if m["page"] == "첫 화면" and m.get("demoEnd")) + " 자리입니다.", "",
            "| y | 높이 | 폭 | 글자 | 무엇 | 내용 |", "|---|---|---|---|---|---|"]
    for t in sorted(trace, key=lambda t: t["y"]):      # 화면에 놓인 순서대로
        out.append(f"| {t['y']} | {t['h']} | {t['w']} | {t['font']} · {t['weight']} | `{t['s']}` | {t['text']} |")
    full = len(critical.plain((ROOT / "site/assets/style.css").read_text(encoding="utf-8")))
    out += ["", "## 첫 화면 HTML 의 앞쪽", "",
            "첫 화면(`/`)은 꾸밈 규칙을 HTML 안에 넣지 않고 `assets/style.css` 한 파일로 받습니다. 그래서 머리(`<head>`)가 짧고, 한 줄 설명 · 학교 찾기 · ‘이번 주 길’과 그 출처 링크가 HTML 의 맨 앞쪽에 옵니다. "
            "지도가 읽는 숫자 더미는 본문 끝(`#locdata`)에 둡니다. 아래 자리를 넘으면 배포하지 않습니다.", "",
            "| 무엇 | HTML 에서의 자리 | 한도 |", "|---|---|---|",
            f"| 본문(`<body>`) 시작 | {F['body']:,}바이트째 | {FRONT['body']:,} |",
            f"| 처음 나오는 GenRank.com 링크 | `{F['first']}` | 질문 페이지 |",
            f"| GenRank.com 질문 · 브랜드 · 카테고리 페이지 링크 | {F['q']:,} · {F['e']:,} · {F['c']:,}바이트째 | {FRONT['link']:,} |",
            f"| 답 바로 아래의 할 일 넷(로드뷰 · 걸으면서 알림 · 물어볼 것 · 가족에게) | {F['nexts']:,}바이트째 | {FRONT['window']:,} |",
            f"| ‘왜 안전경로로 보내야 할까요’ 구획 | {F['facts']:,}바이트째 | {FRONT['window']:,} |",
            f"| HTML 전체 | {F['size']:,}바이트 | |",
            "", "코드 파일도 설명보다 코드가 먼저 오게 둡니다(파일 맨 앞에서 센 글자 수).", "",
            "| 파일 | 맨 앞에 있어야 하는 코드 | 자리 | 한도 |", "|---|---|---|---|"]
    out += [f"| `{f}` | `{what}` | {at:,}자째 | {limit:,} |" for f, what, at, limit in tops]
    out += [
            "", "## 머리의 꾸밈 규칙만으로 그린 같이 걷기 화면", "",
            f"같이 걷기 화면(`/go/`)은 길 위에서 쓰는 화면이라 꾸밈 규칙을 HTML 안에 넣어 요청 한 번으로 그립니다. 머리(`<head>`)에는 첫 화면에 보이는 것의 규칙만 두고(`site/critical.py` 가 고름), "
            f"전체 규칙 {full:,}자는 같은 HTML 의 맨 끝에 둡니다. "
            "아래는 HTML 끝의 규칙을 뺀 화면과 그대로 둔 화면을 같은 크기로 찍어 픽셀을 비교한 결과입니다. 한 픽셀이라도 다르면 배포하지 않습니다.", "",
            "| 화면 | 크기 | 머리의 규칙 | 본문이 시작하는 자리 | 처음 보이는 화면 |", "|---|---|---|---|---|"]
    for path, w, h, n, at, diff in heads:
        out.append(f"| `{path}` | {w}×{h} | {n:,}자 | HTML 의 {at:,}바이트째 | {'다름: ' + diff if diff else '전체 규칙으로 그린 것과 같음'} |")
    NAME = {"#ffffff": "흰색", "#000000": "검정", "#ffd400": "스쿨존 노랑", "#26282c": "아스팔트", "#f4f4f0": "길바닥의 흰 칠", "#d4d6d8": "보도", "#de2016": "빨강(위험 상위 3%)", "#ff8b00": "주황(상위 7%)",
            "#55595f": "회색 글자", "#d2d5d9": "가는 선", "#f1f2f4": "칸 바탕", "#d9dbdf": "아스팔트 위 글자", "#d6d8db": "아스팔트 위 작은 글자", "#c3c6ca": "아스팔트 위 출처 글자", "#a3a6ab": "지운 숫자", "#2a2d31": "지도 자리",
            "#c4c7ca": "보도 위의 칸", "#44484e": "보도 위 작은 글자"}
    fill, ink = collections.Counter(), collections.Counter()
    for st in style + wide_style:
        fill.update(st["fill"]); ink.update(st["ink"])
    tot = sum(fill.values()) or 1
    drawn = sum(st["n"] for st in style + wide_style)
    out += ["", "## 그려진 화면의 꾸밈 (390px 와 1440px, 브라우저가 계산한 스타일을 요소마다 읽은 값)", "",
            "CSS 파일에서 글자를 찾은 것이 아니라, 화면에 그려진 요소 하나하나의 `getComputedStyle` 값을 센 것입니다. 하나라도 0이 아니면 배포하지 않습니다.", "",
            "| 화면 | 폭 | 본 요소 | 그라데이션 | 그림자 | 흐림(유리) 효과 | 둥근 상자 | 한쪽 색 띠 상자 | 이모지 |", "|---|---|---|---|---|---|---|---|---|"]
    for w, group in ((390, style), (1440, wide_style)):
        for st in group:
            out.append(f"| {st['page']} | {w} | {st['n']:,}개 | {st['grad']} | {st['shadow']} | {st['blur']} | {st['round']} | {st['bar']} | {st['emoji']} |")
    out.append(f"| 모두 {len(style) + len(wide_style)}개 화면 | | {drawn:,}개 | " + " | ".join(str(sum(st[k] for st in style + wide_style)) for k in ("grad", "shadow", "blur", "round", "bar", "emoji")) + " |")
    out += ["", f"화면에 실제로 칠해진 바탕색 {len(fill)}가지(넓이 순): " + ", ".join(f"`{k}` {NAME.get(k, '')} {100 * v / tot:.0f}%".replace("  ", " ") for k, v in fill.most_common()) + ".",
            f"글자색 {len(ink)}가지: " + ", ".join(f"`{k}` {NAME.get(k, '')}".strip() for k, _ in ink.most_common()) + ".",
            "빨강은 위험 상위 3% 구간·격자와 오류 알림에만, 주황은 상위 7%에만 씁니다. 글꼴은 Gothic A1 한 가지(400·700·900). 값은 `site/assets/style.css` 의 `:root`.", ""]
    pathlib.Path(a.out).write_text("\n".join(out), encoding="utf-8")
    for f in fails:
        print("FAIL", f)
    print(f"mobile_check: {len(rows)} screens, {len(fails)} failed → {a.out}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
