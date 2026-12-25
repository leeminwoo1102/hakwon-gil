#!/usr/bin/env python3
"""휴대폰 화면 자동 점검 — 만든 화면(dist/)을 실제 브라우저에 390px, 360px, 320px 폭으로 띄워 재고 docs/mobile-report.md 에 적는다.

  python tests/mobile_check.py --base /hakwon-gil          (빌드한 뒤. 배포 전에 GitHub Actions 에서도 돈다)

재는 것 (하나라도 어기면 종료 코드 1 → 배포하지 않는다)
  - 가로로 넘치는 것이 없다                      scrollWidth <= 화면 폭
  - 누르는 것은 모두 높이 44px 이상              버튼, 칩, 입력 칸, 고르기 상자, 메뉴, 바로 보기 링크, 체크 줄
  - 본문 글자 16px 이상, 가장 작은 글자 13px 이상
  - 한 열로 쌓인다                               길 카드(.walk)가 두 열로 갈라지지 않는다
  - 첫 화면: 한 줄 설명 바로 아래가 학교 입력 칸이다   입력 칸이 설명 문단보다 위에 있고, 화면 높이의 60% 안에 다 들어온다
  - ‘이제 할 일’ 버튼은 카드 폭을 다 쓴다
  - 화면의 글자가 모두 화면 글꼴(assets/type.css)에 있고, 글꼴 파일을 따로 받지 않는다   site/typecut.py 가 빠뜨린 글자가 없는지
    (검색 칸에 화면에 없는 글자를 치면 그때 그 글자의 조각을 받는지도 첫 화면에서 한 번 본다)
  - 그려진 화면에 흔한 꾸밈이 없다               브라우저가 계산한 스타일을 요소마다 읽어 센다: 그라데이션, 그림자, 흐림(유리) 효과, 둥근 상자,
                                               한쪽에만 색 띠를 두른 상자, 이모지 → 모두 0 이어야 한다. 화면에 실제로 쓰인 색도 적는다
그리고 첫 화면을 390px 와 1280px 에서 재어, 같은 요소가 폭에 따라 어디로 가는지(한 열 ↔ 두 열) 적는다.
또 첫 화면(/)과 같이 걷기 화면(/go/)은 꾸밈 규칙을 HTML 안에 넣는데, 머리(head)에는 첫 화면에 쓰는 규칙만 있고 전체 규칙은 HTML 끝에 있다(site/critical.py).
머리의 규칙만으로도 처음 보이는 화면이 한 픽셀도 다르지 않은지, HTML 끝의 규칙을 뺀 화면과 찍어서 견준다.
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
  const pick = ['header.band', 'h1', '.find label', '#q', '#near', '#findState', '.try .cap', '#go .board', '#goRoad', '#goDemo', '.quick b', '.quick .regs button', '.quick .regs a', '.hero .lede', '.hero .hook', '.hero .again', '.shot', '#said h2', '.tbl.said', '.quote blockquote', '#example h2', '#example > p', '.walk h3', '.walk .sk', '.walk .cmp', '.walk .tips', '.next li', '.todo', '#zone h2', '#facts h2'];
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
  for (const e of document.querySelectorAll('body *')) {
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
           lede: r('.hero .lede'), shot: r('.shot'), board: r('#go .board'), demo: r('#goDemo'), sk: r('.walk .sk'), cmp: r('.walk .cmp'), walkCols: cols('.walk'), pairCols: cols('.pair'), factCols: cols('.facts li') };
}"""


HEAD_ONLY = [("/", 390, 844), ("/", 360, 740), ("/", 320, 640), ("/", 768, 1024), ("/", 1280, 800), ("/go/", 390, 844), ("/go/", 1280, 800)]


def head_only(b, url):
    """머리의 꾸밈 규칙만으로 그린 첫 화면 == 전체 규칙으로 그린 첫 화면 인가. [(주소, 폭, 높이, 머리 규칙 글자 수, 본문이 시작하는 자리(바이트), 다른 곳)]"""
    out = []
    for path, w, h in HEAD_ONLY:
        shots, info = [], {}
        for cut in (False, True):
            ctx = b.new_context(viewport={"width": w, "height": h}, locale="ko-KR", device_scale_factor=1)
            pg = ctx.new_page()
            def handler(route, cut=cut):
                r = route.fetch(); html = r.body().decode("utf-8")
                info.update(head=len(re.search(r"<style>(.*?)</style>", html, flags=re.S).group(1)), body=len(html[:html.index("<body")].encode("utf-8")),
                            rest=bool(re.search(r'<style id="rest">', html)))
                route.fulfill(response=r, body=re.sub(r'<style id="rest">.*?</style>', "", html, flags=re.S) if cut else html)
            pg.route(url + path, handler)
            pg.goto(url + path, wait_until="load"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(600)
            shots.append(pg.screenshot()); ctx.close()
        diff = None
        if hashlib.sha256(shots[0]).digest() != hashlib.sha256(shots[1]).digest():
            from PIL import Image, ImageChops
            box = ImageChops.difference(Image.open(io.BytesIO(shots[0])).convert("RGB"), Image.open(io.BytesIO(shots[1])).convert("RGB")).getbbox()
            diff = f"x {box[0]}–{box[2]}, y {box[1]}–{box[3]}" if box else None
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
    rows, fails, trace, typed, style, lay = [], [], [], None, [], {}
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=exe, args=["--no-sandbox"])
        for w, h, label in SIZES:
            pg = b.new_page(viewport={"width": w, "height": h}, is_mobile=True, has_touch=True, device_scale_factor=2)
            files = []
            pg.on("request", lambda r: files.append(r.url) if r.url.endswith(".woff2") else None)
            pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(500)
            school = pg.locator(".quick a").first.get_attribute("href")
            place = pg.locator("#example .walk").first.get_attribute("data-url")
            region = pg.locator("main section:last-of-type .regs a").first.get_attribute("href")
            pages = [("첫 화면", "/"), ("학교", school[len(a.base):]), ("학원(길)", place[len(a.base):].split("#")[0]), ("지역", region[len(a.base):])]
            pg.goto(url + pages[3][1], wait_until="load")
            pages.append(("질문", pg.locator("table.tbl tbody th a").first.get_attribute("href")[len(a.base):]))
            pages += [("같이 걷기", "/go/"), ("먼저 고칠 자리", "/spots/"), ("물은 말 전부", "/q/")]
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
                    if L["q"]["y"] + L["q"]["h"] > 0.6 * h or L["q"]["y"] > L["lede"]["y"] or L["q"]["y"] < L["h1"]["y"]:
                        bad.append(f"학교 입력 칸이 한 줄 설명 바로 아래, 화면 높이의 60% 안에 있지 않음 (입력 칸 y {L['q']['y']}, 설명 문단 y {L['lede']['y']}, 화면 높이 {h})")
                    m["qEnd"] = round(100 * (L["q"]["y"] + L["q"]["h"]) / h)
                    # 글자를 치지 않고 한 번 누르는 ‘이 길 미리 걸어 보기’: 입력 칸 바로 아래에 있고, 390·360px 화면에서는 스크롤하지 않고 보여야 한다
                    if not L["demo"] or L["demo"]["y"] < L["q"]["y"] or L["demo"]["y"] > L["lede"]["y"] or (w >= 360 and L["demo"]["y"] + L["demo"]["h"] > h):
                        bad.append(f"‘이 길 미리 걸어 보기’가 입력 칸 아래 첫 화면 안에 있지 않음 (버튼 y {L['demo'] and L['demo']['y']}, 화면 높이 {h})")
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
        pg = b.new_page(viewport={"width": 1280, "height": 800})          # 책상 화면: 같은 첫 화면이 두 열로 바뀌는지
        pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(500)
        lay[1280] = pg.evaluate(LAYOUT)
        wide_over = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
        D = lay[1280]
        if wide_over > 0 or D["walkCols"] < 2 or D["shot"]["x"] <= D["find"]["x"] + D["find"]["w"] or abs(D["near"]["y"] - D["q"]["y"]) > 4:
            fails.append(f"1280px 첫 화면: 두 열 배치가 아님 (가로 넘침 {wide_over}px, 길 카드 {D['walkCols']}열, 3D 그림 x {D['shot']['x']}, 버튼 y {D['near']['y']} / 입력 칸 y {D['q']['y']})")
        # 책상 화면: 왼쪽 열에 학교 입력 칸, 오른쪽 열에 ‘이 길 미리 걸어 보기’. 둘 다 노트북 화면 높이(660px) 안에 보여야 한다
        if D["demo"]["x"] <= D["find"]["x"] + D["find"]["w"] or D["demo"]["y"] + D["demo"]["h"] > 660 or D["q"]["y"] + D["q"]["h"] > 660:
            fails.append(f"1280px 첫 화면: 입력 칸과 ‘이 길 미리 걸어 보기’가 660px 안에 나란히 있지 않음 (버튼 x {D['demo']['x']} y {D['demo']['y']}, 입력 칸 y {D['q']['y']})")
        pg.close()
        heads = head_only(b, url)                                         # 머리의 규칙만으로 그린 첫 화면
        for path, w, h, n, at, diff in heads:
            if diff: fails.append(f"{w}×{h} {path}: 머리의 꾸밈 규칙만으로 그린 첫 화면이 다름 ({diff}) — site/critical.py 의 이름 목록에 빠진 것이 있음")
            if at > 16000: fails.append(f"{path}: 본문이 HTML 의 {at:,}바이트째에서야 시작함 (16,000 안이어야 함)")
        b.close()
    srv.shutdown(); shutil.rmtree(top, ignore_errors=True)

    week = json.load(open(ROOT / "work/snapshot.json", encoding="utf-8"))["week"]
    out = ["# 휴대폰 화면 자동 점검", "",
           "`tests/mobile_check.py` 가 만든 파일입니다. 만든 화면을 Chrome 에 휴대폰 크기로 띄워 잰 값이고, 배포 전에 GitHub Actions 에서 같은 점검이 돕니다(어기면 배포하지 않음).", "",
           f"- 잰 날: {datetime.date.today().isoformat()} · 측정 주 {week} 데이터로 만든 화면",
           f"- 결과: **{'모두 통과' if not fails else str(len(fails)) + '건 어김'}** ({len(rows)}개 화면 × 조건 8가지, 1280px 첫 화면의 두 열 배치, 머리의 꾸밈 규칙만으로 그린 첫 화면 {len(heads)}가지)",
           f"- 글꼴: 화면 글꼴(`assets/type.css`)에 든 글자 {len(have):,}자. 화면마다 그 밖의 글자가 없는지, 글꼴 파일을 따로 받지 않는지 봅니다. "
           f"검색 칸에 화면에 없는 글자(‘뷁’)를 쳤을 때 받은 글꼴 조각: {typed}개", "",
           "| 폭 | 화면 | 가로 넘침 | 누르는 것 (개수 · 가장 낮은 높이) | 본문 글자 · 줄 간격 | 가장 작은 글자 | 한 줄 글자 수 | 좌우 여백 | 열 | 화면 글꼴 밖 글자 · 따로 받은 글꼴 파일 |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for m in rows:
        out.append(f"| {m['w']}px | {m['page']} `{m['path'][:34]}` | {'없음' if m['overflow'] <= 0 else str(m['overflow']) + 'px'} | {m['taps']}개 · {m['minTap']}px | "
                   f"{m['bodyFont']:g}px · {m['lineHeight']} | {m['minFont']:g}px | 약 {m['charsPerLine']}자 | {m['sidePad']:g}px | {m['walkCols'] or 1} | {m['offType'] or '없음'} · {m['fontFiles']}개 |")
    P, D = lay[390], lay[1280]
    side = lambda L: "입력 칸 아래 한 줄 전체" if L["near"]["y"] > L["q"]["y"] + 4 else f"입력 칸 오른쪽 같은 줄(x {L['near']['x']})"
    shot = lambda L: f"오른쪽 열 x {L['shot']['x']}, 폭 {L['shot']['w']} (미리 걸어 보기 아래 y {L['shot']['y']})" if L["shot"]["x"] > L["find"]["x"] + L["find"]["w"] else f"글 아래 y {L['shot']['y']}, 화면 끝에서 끝까지 폭 {L['shot']['w']}"
    demo = lambda L: ("입력 칸 옆 오른쪽 열" if L["demo"]["x"] > L["find"]["x"] + L["find"]["w"] else "입력 칸 아래") + f" y {L['demo']['y']} (화면 높이의 {round(100 * (L['demo']['y'] + L['demo']['h']) / L['vh'])}% 안)"
    out += ["", "## 같은 첫 화면이 폭에 따라 놓이는 자리 (390px ↔ 1280px)", "",
            "브라우저에 그려진 요소의 자리(px)를 잰 값입니다. 휴대폰에서는 한 열로 쌓이고, 넓은 화면에서는 학교 찾기 옆에 ‘이 길 미리 걸어 보기’와 3D 그림이, 약도 옆에 비교표가 옵니다.", "",
            "| 무엇 | 390×844 (휴대폰) | 1280×800 (책상) |", "|---|---|---|",
            f"| 좌우 여백 | {P['pad']}px | {D['pad']}px |",
            f"| 한 줄 설명 `h1` | y {P['h1']['y']}, 폭 {P['h1']['w']}, {P['h1']['fs']:g}px·{P['h1']['fw']}, 높이 {P['h1']['h']} | y {D['h1']['y']}, 폭 {D['h1']['w']}, {D['h1']['fs']:g}px·{D['h1']['fw']}, 높이 {D['h1']['h']} |",
            f"| 학교 입력 칸 `#q` | y {P['q']['y']} (화면 높이의 {round(100 * (P['q']['y'] + P['q']['h']) / P['vh'])}% 안), 폭 {P['q']['w']} × 높이 {P['q']['h']}, 글자 {P['q']['fs']:g}px | y {D['q']['y']}, 폭 {D['q']['w']} × 높이 {D['q']['h']} |",
            f"| ‘내 위치에서 가까운 학교’ | {side(P)}, 폭 {P['near']['w']} × 높이 {P['near']['h']} | {side(D)}, 폭 {D['near']['w']} |",
            f"| 글자를 치지 않고 해 보기 첫 줄 | y {P['quick']['y']}, 높이 {P['quick']['h']} | y {D['quick']['y']}, 높이 {D['quick']['h']} |",
            f"| 설명 두 문장 `.lede` | 미리 걸어 보기 아래 y {P['lede']['y']}, {P['lede']['fs']:g}px | 학교 찾기 아래 y {D['lede']['y']}, {D['lede']['fs']:g}px |",
            f"| GROV-3D 그림 `.shot` | {shot(P)} | {shot(D)} |",
            f"| ‘이 길 미리 걸어 보기’ 버튼 `#goDemo` | {demo(P)}, 폭 {P['demo']['w']} × 높이 {P['demo']['h']}, 판 폭 {P['board']['w']} | {demo(D)}, 폭 {D['demo']['w']}, 판 폭 {D['board']['w']} |",
            f"| 길 카드 `.walk` | {P['walkCols']}열: 띠 → 약도(폭 {P['sk']['w']}) → 비교표(폭 {P['cmp']['w']}) | {D['walkCols']}열: 약도(폭 {D['sk']['w']}) 옆에 비교표(폭 {D['cmp']['w']}) |",
            f"| 숫자 두 개 `.pair` · 발견 `.facts` | {P['pairCols']}열 · {P['factCols']}열 | {D['pairCols']}열 · 숫자 옆에 문장({D['factCols']}열) |"]
    out += ["", "## 첫 화면이 390px 에서 놓이는 순서", "",
            f"위에서부터의 위치(y), 높이, 폭, 글자 크기·굵기입니다. 한 줄 설명 바로 아래가 학교 입력 칸이고(y {P['q']['y']}), 그 아래가 이번 주 실제 길 하나의 띠와 ‘이 길 미리 걸어 보기’ 버튼입니다(y {P['demo']['y']}). 화면 높이 {P['vh']}px 안에 입력 칸, ‘내 위치’ 버튼, 길 띠, 그 버튼이 들어옵니다. 설명 문단은 그 아래입니다. "
            + "입력 칸의 아래 끝은 " + ", ".join(f"{m['w']}×{m['h']} 화면에서 높이의 {m['qEnd']}%" for m in rows if m["page"] == "첫 화면" and "qEnd" in m) + " 자리이고, "
            + "‘이 길 미리 걸어 보기’ 버튼의 아래 끝은 " + ", ".join(f"{m['w']}×{m['h']}에서 {m['demoEnd']}%" for m in rows if m["page"] == "첫 화면" and m.get("demoEnd")) + " 자리입니다.", "",
            "| y | 높이 | 폭 | 글자 | 무엇 | 내용 |", "|---|---|---|---|---|---|"]
    for t in trace:
        out.append(f"| {t['y']} | {t['h']} | {t['w']} | {t['font']} · {t['weight']} | `{t['s']}` | {t['text']} |")
    full = len(critical.plain((ROOT / "site/assets/style.css").read_text(encoding="utf-8")))
    out += ["", "## 머리의 꾸밈 규칙만으로 그린 첫 화면", "",
            f"첫 화면(`/`)과 같이 걷기 화면(`/go/`)은 꾸밈 규칙을 HTML 안에 넣어 요청 한 번으로 그립니다. 머리(`<head>`)에는 첫 화면에 보이는 것의 규칙만 두고(`site/critical.py` 가 고름), "
            f"전체 규칙 {full:,}자는 같은 HTML 의 맨 끝에 둡니다. 그래서 한 줄 설명과 학교 입력 칸이 HTML 앞쪽에 옵니다. "
            "아래는 HTML 끝의 규칙을 뺀 화면과 그대로 둔 화면을 같은 크기로 찍어 픽셀을 견준 결과입니다. 한 픽셀이라도 다르면 배포하지 않습니다.", "",
            "| 화면 | 크기 | 머리의 규칙 | 본문이 시작하는 자리 | 처음 보이는 화면 |", "|---|---|---|---|---|"]
    for path, w, h, n, at, diff in heads:
        out.append(f"| `{path}` | {w}×{h} | {n:,}자 | HTML 의 {at:,}바이트째 | {'다름: ' + diff if diff else '전체 규칙으로 그린 것과 같음'} |")
    NAME = {"#ffffff": "흰색", "#000000": "검정", "#ffd400": "스쿨존 노랑", "#1e2023": "아스팔트", "#de2016": "빨강(위험 상위 3%)", "#ff8b00": "주황(상위 7%)",
            "#55595f": "회색 글자", "#d2d5d9": "가는 선", "#f1f2f4": "칸 바탕", "#d9dbdf": "아스팔트 위 글자", "#2a2d31": "지도 자리"}
    fill, ink = collections.Counter(), collections.Counter()
    for st in style:
        fill.update(st["fill"]); ink.update(st["ink"])
    tot = sum(fill.values()) or 1
    out += ["", "## 그려진 화면의 꾸밈 (390px, 브라우저가 계산한 스타일을 요소마다 읽은 값)", "",
            "CSS 파일에서 글자를 찾은 것이 아니라, 화면에 그려진 요소 하나하나의 `getComputedStyle` 값을 센 것입니다. 하나라도 0이 아니면 배포하지 않습니다.", "",
            "| 화면 | 본 요소 | 그라데이션 | 그림자 | 흐림(유리) 효과 | 둥근 상자 | 한쪽 색 띠 상자 | 이모지 |", "|---|---|---|---|---|---|---|---|"]
    for st in style:
        out.append(f"| {st['page']} | {st['n']:,}개 | {st['grad']} | {st['shadow']} | {st['blur']} | {st['round']} | {st['bar']} | {st['emoji']} |")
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
