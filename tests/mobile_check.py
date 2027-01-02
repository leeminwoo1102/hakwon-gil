#!/usr/bin/env python3
"""화면 자동 점검: 만든 화면(dist/)을 실제 브라우저에서 390px, 360px, 320px 폭과 노트북 크기로 열어 측정하고 docs/mobile-report.md에 기록합니다.

  python tests/mobile_check.py --base /hakwon-gil          (빌드 다음에 실행. 배포 전에 GitHub Actions에서도 실행)

측정하는 것 (하나라도 어긋나면 종료 코드 1 → 배포하지 않음)
  - 가로 넘침 없음                    scrollWidth <= 화면 폭
  - 누르는 요소는 모두 높이 44px 이상   버튼, 칩, 입력창, 선택 상자, 메뉴, 링크, 체크박스
  - 본문 16px 이상, 가장 작은 글자 13px 이상
  - 첫 화면: 서비스 설명 바로 아래에 학교 검색창이 있고(화면 높이의 60% 안), 그 아래에 50m 격자와 두 경로를 겹친 동네 모형이 이어짐.
            390px 휴대폰과 노트북(1366×657, 1440×771, 1280×800)에서는 모형, 두 경로, ‘아이 눈높이로 걷기’가 스크롤하지 않아도 모두 보임
  - 모형 위의 이름표와 ‘아이 눈높이로 걷기’, 범례가 서로 겹치지 않음. 지도 위의 범례와 출처도 겹치지 않음
  - 그림이나 지도가 늦게 나타나도 아래 내용이 밀리지 않음: 그림마다 미리 비워 둔 자리의 비율이 실제 그림과 같고, 학교 페이지의 약도와 지도는 높이가 같음(390px)
  - 넓은 화면: 첫 화면은 왼쪽에 검색과 경로 비교, 오른쪽에 모형. 학원 페이지는 왼쪽에 경로 비교, 오른쪽에 고정된 지도
  - 화면의 모든 글자가 그 화면이 먼저 받는 사이트 글꼴(assets/type.css, 필요한 화면은 type-more.css까지)에 있고, 글꼴 파일을 따로 받지 않음(site/typecut.py가 빠뜨린 글자가 있는지 확인)
    (검색창에 화면에 없는 글자를 입력하면 그때 그 글자의 글꼴 조각을 받는지도 첫 화면에서 한 번 확인)
  - 흔한 장식 없음                    브라우저가 계산한 스타일을 요소마다 읽어 집계: 보라·파랑 그라데이션, 흐림(유리) 효과, 한쪽 색 띠 상자, 같은 카드를 늘어놓은 격자, 이모지 → 모두 0개.
                                      그림자는 지도나 그림 위에 떠 있는 표지와 안내판에만 있는지도 확인
아이와 함께 걷기 화면(/go/)은 스타일을 HTML 안에 넣습니다. <head>에는 첫 화면에 필요한 스타일만, 전체 스타일은 HTML 끝에 있습니다(site/critical.py).
<head>의 스타일만으로도 처음 보이는 화면에 차이가 없는지, HTML 끝의 스타일을 뺀 화면과 비교합니다.
"""
import argparse, collections, datetime, functools, hashlib, http.server, io, json, os, pathlib, re, shutil, sys, tempfile, threading, urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "site"))
SIZES = [(390, 844, "iPhone 14 크기"), (360, 740, "갤럭시 S 크기"), (320, 640, "작은 휴대폰")]
WIDE = [(1024, 768, "태블릿(가로)"), (1366, 657, "노트북(1366×768)의 브라우저 안쪽"), (1440, 771, "노트북(1440×900)의 브라우저 안쪽"), (1280, 800, "노트북")]
CHROME = [os.environ.get("CHROME", ""), "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"]

STILL = r"""async () => {
  const bad = []; let n = 0;
  for (const i of document.querySelectorAll('main img')) {
    i.loading = 'eager'; try { await i.decode(); } catch (x) {}
    if (!i.naturalWidth || getComputedStyle(i).objectFit !== 'fill') continue;      /* 자리의 크기를 스타일로 정해 둔 그림은 밀리지 않음 */
    const r = /([\d.]+) \/ ([\d.]+)/.exec(getComputedStyle(i).aspectRatio) || [0, 0, 1]; n++;      /* 그림을 받기 전에 비워 두는 자리의 비율: width·height 속성이나 aspect-ratio */
    if (Math.abs(r[1] / r[2] / (i.naturalWidth / i.naturalHeight) - 1) > 0.02) bad.push(`${i.currentSrc.split('/').pop()} 자리 ${r[1]}:${r[2]}, 그림 ${i.naturalWidth}×${i.naturalHeight}`);
  }
  const f = document.querySelector('.fanbox');
  if (f) {
    const on = f.classList.contains('live'), tall = () => Math.round(f.getBoundingClientRect().height), a = tall(); f.classList.toggle('live', !on); const b = tall(); f.classList.toggle('live', on);
    if (Math.abs(a - b) > 1) bad.push(`학교 페이지의 약도와 지도의 높이 ${a}px, ${b}px`);
  }
  return [n, bad];
}"""

MEASURE = r"""() => {
  const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && !e.closest('[hidden]'); };
  const q = s => [...document.querySelectorAll(s)].filter(vis);
  const taps = q('button, a.btn, a.chip, select, input:not([type=checkbox]), .regs a, .hits a, header.band a, .todo label, .filters label');
  const small = taps.map(e => ({ h: Math.round(e.getBoundingClientRect().height), t: (e.innerText || e.placeholder || e.tagName).trim().slice(0, 18) })).filter(x => x.h < 44);
  const texts = q('main p, main li, main td, main th, main small, main span, main a, footer p').filter(e => (e.innerText || '').trim());   /* 그림(SVG) 안의 링크는 글자가 없다 */
  const fs = e => parseFloat(getComputedStyle(e).fontSize);
  const next = q('.nexts .btn.big');
  const h1 = document.querySelector('h1'), inp = document.querySelector('#q');
  const main = document.querySelector('main'), cs = getComputedStyle(main);
  const bodyFs = fs(document.body), mainW = main.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
  return {
    overflow: document.documentElement.scrollWidth - window.innerWidth,
    taps: taps.length, minTap: Math.min(...taps.map(e => Math.round(e.getBoundingClientRect().height))), small,
    bodyFont: bodyFs, minFont: Math.min(...texts.map(fs)), lineHeight: Math.round(parseFloat(getComputedStyle(document.body).lineHeight) / bodyFs * 100) / 100,
    charsPerLine: Math.round(mainW / bodyFs), sidePad: parseFloat(cs.paddingLeft),
    nextWide: next.length ? Math.min(...next.map(e => e.getBoundingClientRect().width / mainW)) : null,
    h1Bottom: h1 ? Math.round(h1.getBoundingClientRect().bottom + scrollY) : null,
    inputBottom: inp ? Math.round(inp.getBoundingClientRect().bottom + scrollY) : null,
  };
}"""

TRACE = r"""() => {
  const pick = ['header.band', '.hook', 'h1', '.find label', '#q', '#near', '#findState', '#town', '#town .tag.goal', '#town .tag.gate', '#town .lay', '#town .pip', '.trip .cap', '.trip .verdict', '.rt[data-r=safe]', '.rt[data-r=short]', '.trip .key', '.nexts .btn.big', '.nexts .more', '#how h2', '#how li', '#try h2', '#try .shot', '#try .steps li', '#eye h2', '.eye-sec', '.eye-side', '#facts h2', '.day', '.io', '.tiles', '#walks', '.relief', '#example h2', '.look', '.tips', '#more h2', '#regions h2', '.blocks', '#again h2', '.quick .regs'];
  const out = [];
  for (const s of pick) {
    const e = document.querySelector(s); if (!e) continue;
    const r = e.getBoundingClientRect(), c = getComputedStyle(e);
    out.push({ s, y: Math.round(r.top + scrollY), h: Math.round(r.height), w: Math.round(r.width), x: Math.round(r.left), font: c.fontSize, weight: c.fontWeight,
               bg: c.backgroundColor, text: (e.innerText || e.placeholder || '').trim().replace(/\s+/g, ' ').slice(0, 26) });
  }
  return out;
}"""


# 화면의 장식 요소를 집계: 브라우저가 계산한 스타일을 요소마다 확인(CSS 파일에서 글자를 찾는 것이 아니라 실제로 표시된 값)
STYLE = r"""() => {
  const rgb = c => { const m = c.match(/rgba?\((\d+), (\d+), (\d+)(?:, ([\d.]+))?\)/); return !m || m[4] === '0' ? null : [+m[1], +m[2], +m[3]]; };
  const hex = c => { const v = rgb(c); return v && '#' + v.map(x => x.toString(16).padStart(2, '0')).join(''); };
  const violet = v => { const M = Math.max(...v), m = Math.min(...v), d = M - m; if (d < 50) return false; const h = M === v[0] ? (60 * (v[1] - v[2]) / d + 360) % 360 : M === v[1] ? 120 + 60 * (v[2] - v[0]) / d : 240 + 60 * (v[0] - v[1]) / d; return h > 185 && h < 330; };
  const out = { grad: 0, blur: 0, bar: 0, cards: 0, shade: 0, emoji: 0, n: 0, float: 0, where: [], fill: {}, ink: {} }, groups = new Map();
  const name = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (typeof e.className === 'string' && e.className ? '.' + e.className.trim().split(/\s+/)[0] : '');
  const lifted = e => { for (; e && e !== document.body; e = e.parentElement) if (/absolute|fixed|sticky/.test(getComputedStyle(e).position)) return true; return false; };
  for (const e of document.querySelectorAll('body, body *')) {
    if (e.closest('svg, #map, script, style, noscript, .maplibregl-map')) continue;
    const r = e.getBoundingClientRect(); if (!r.width || !r.height) continue;
    const c = getComputedStyle(e); out.n++;
    if (/gradient\(/.test(c.backgroundImage) && (c.backgroundImage.match(/rgba?\([^)]*\)/g) || []).map(rgb).filter(Boolean).some(violet)) { out.grad++; out.where.push('그라데이션 ' + name(e)); }
    /* 그림자 목록: [안쪽인지, 가로, 세로, 번짐] */
    const shadows = c.boxShadow === 'none' ? [] : c.boxShadow.split(/,(?![^(]*\))/).map(x => { const n = x.replace(/rgba?\([^)]*\)/, '').match(/-?[\d.]+(?=px)/g).map(Number); return [/inset/.test(x), n[0], n[1], n[2]]; });
    if (shadows.some(x => !x[0] && x[3] > 0)) { if (lifted(e) || e.matches('input') || r.width < 30) out.float++; else { out.shade++; out.where.push('그림자 ' + name(e)); } }
    if (shadows.some(x => x[0] && Math.abs(x[1]) >= 3 && !x[2] && !x[3])) { out.bar++; out.where.push('한쪽 띠 ' + name(e)); }   /* 안쪽 그림자로 그린 한쪽 색 띠 */
    if ((c.backdropFilter && c.backdropFilter !== 'none') || (c.filter && /blur/.test(c.filter))) { out.blur++; out.where.push('흐림 ' + name(e)); }
    if (parseFloat(c.borderLeftWidth) >= 3 && parseFloat(c.borderTopWidth) === 0 && parseFloat(c.borderRightWidth) === 0 && r.height > 30) { out.bar++; out.where.push('한쪽 띠 ' + name(e)); }   /* 한쪽에만 색 띠 */
    /* 같은 카드의 격자: 네 변에 테두리나 그림자가 있는 같은 모양의 상자(폭 140px, 높이 90px 이상)가 한 부모 아래 셋 이상 */
    if (r.width > 140 && r.height > 90 && (['Top', 'Right', 'Bottom', 'Left'].every(k => parseFloat(c['border' + k + 'Width']) > 0) || c.boxShadow !== 'none')) { const k = name(e), p = e.parentElement; let g = groups.get(p); if (!g) groups.set(p, g = {}); g[k] = (g[k] || 0) + 1; if (g[k] === 3) { out.cards++; out.where.push('카드 격자 ' + k); } }
    const bg = hex(c.backgroundColor); if (bg) out.fill[bg] = (out.fill[bg] || 0) + Math.round(r.width * r.height);
    if ([...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) { const k = hex(c.color); if (k) out.ink[k] = (out.ink[k] || 0) + 1; }
  }
  out.emoji = (document.body.innerText.match(/\p{Extended_Pictographic}/gu) || []).filter(ch => !'©®™'.includes(ch)).length;
  return out;
}"""
DECO = (("grad", "보라·파랑 그라데이션"), ("blur", "흐림(유리) 효과"), ("bar", "한쪽 색 띠 상자"), ("cards", "같은 카드의 격자"), ("shade", "떠 있지 않은 상자의 그림자"), ("emoji", "이모지"))

# 첫 화면의 같은 요소가 폭에 따라 배치되는 위치
LAYOUT = r"""() => {
  const r = s => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(), c = getComputedStyle(e);
    return { x: Math.round(b.left), y: Math.round(b.top + scrollY), w: Math.round(b.width), h: Math.round(b.height), fs: parseFloat(c.fontSize), fw: c.fontWeight }; };
  /* 모형에서 실제로 그려진 것(위험 칸, 안전경로, 최단경로)의 아래쪽 끝 */
  const low = s => { const e = document.querySelector(s); return e ? Math.round(e.getBoundingClientRect().bottom + scrollY) : null; };
  return { vw: innerWidth, vh: innerHeight, pad: Math.round(document.querySelector('h1').getBoundingClientRect().left), hook: r('.hook'), h1: r('h1'), find: r('#find'), q: r('#q'), near: r('#near'), town: r('#town'), img: r('#town>img'), pip: r('#town .pip'), verdict: r('.trip .verdict'), safe: r('.rt[data-r=safe]'), short: r('.rt[data-r=short]'), walk: r('.nexts .btn.big'),
           ways: Math.max(low('#t-safe'), low('#t-short')), look: r('#example .look'), tips: r('#example .tips') };
}"""


HEAD_ONLY = [("/go/", 390, 844), ("/go/", 320, 640), ("/go/", 768, 1024), ("/go/", 1280, 800)]      # 아이와 함께 걷기 화면만 스타일을 HTML 안에 넣음. 첫 화면은 style.css를 따로 받음(아래 front)
FRONT = {"body": 5000, "link": 7800, "window": 20000, "facts": 21500}      # 첫 화면 HTML의 앞부분에 있어야 하는 것(바이트): 본문 시작, 첫 GenRank.com 세부 링크(질문, 브랜드, 카테고리), 이어서 할 일(.nexts), 데이터가 안전경로가 되는 과정(#how), 시뮬레이션(#try)과 아이 눈높이 구역(#eye)의 설명, 첫 번째 이유. 모형의 좌표처럼 긴 값은 본문 끝에 있음


LATE = ".lgd, .mk, .still, .maplibregl-control-container, .maplibregl-canvas-container, .pst .err"
# 전체 스타일이 적용된 뒤에야 나타나는 것(시연 영상 칸. <head>에는 숨기는 규칙만 있음): 비교할 때는 두 화면에서 모두 숨기고, 나타났을 때 학교 검색창을 밀지 않는지 따로 측정
# 모형 위의 이름표와 ‘아이 눈높이로 걷기’, 범례가 서로 겹친 곳: ["안전경로 × 아이 눈높이로 걷기", …]
OVERLAP = r"""() => { const E = [...document.querySelectorAll('#town .tag, #town .pip, #town .lay b')].map(e => [e.textContent.trim(), e.getBoundingClientRect()]).filter(x => x[1].width);
  const out = []; E.forEach((a, i) => E.slice(i + 1).forEach(b => { const w = Math.min(a[1].right, b[1].right) - Math.max(a[1].left, b[1].left), h = Math.min(a[1].bottom, b[1].bottom) - Math.max(a[1].top, b[1].top); if (w > 2 && h > 2) out.push(a[0] + ' × ' + b[0]); })); return out; }"""
FIND_BOX = "(() => { const e = document.getElementById('find'); if (!e) return null; const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; })()"


def front(dist):
    """첫 화면 HTML 에서 본문과 출처 링크가 앞쪽에 있는가. 읽는 쪽(검색 로봇 · 미리보기 · 심사)은 HTML 을 앞에서부터 읽다가 끊는다.
    → {body: 본문 시작, first: 첫 GenRank.com 링크의 주소, q·e·c: 질문·브랜드·카테고리 링크의 자리, nexts: 할 일 넷, facts: ‘왜 안전경로’ 구획의 자리, size: 전체} (모두 바이트)"""
    html = (pathlib.Path(dist) / "index.html").read_text(encoding="utf-8")
    at = lambda i: len(html[:i].encode("utf-8")) if i >= 0 else -1
    links = [(m.start(), m.group(1)) for m in re.finditer(r'<a [^>]*href="https://www\.genrank\.com/ko-kr([^"]*)"', html)]
    pos = lambda kind: next((at(i) for i, p in links if p.startswith("/" + kind + "/")), -1)
    return {"body": at(html.index("<body")), "first": links[0][1] if links else "", "q": pos("q"), "e": pos("e"), "c": pos("c"),
            "nexts": at(html.find('class="nexts"')), "how": at(html.find('id="how"')), "try": at(html.find('id="try"')), "eye": at(html.find("</p>", html.find('class="eye-sec"'))), "facts": at(html.find("</h3>", html.find('id="facts"'))), "size": len(html.encode("utf-8")), "inline": len(re.findall(r"<style\b", html)) - len(re.findall(r"<noscript><style\b", html))}      # 스크립트를 사용할 수 없는 브라우저를 위한 한 줄(<noscript><style>)은 제외


def head_only(b, url):
    """머리의 꾸밈 규칙만으로 그린 첫 화면 == 전체 규칙으로 그린 첫 화면 인가. [(주소, 폭, 높이, 머리 규칙 글자 수, 본문이 시작하는 자리(바이트), 다른 곳)]"""
    return [compare_head(b, url, path, w, h) for path, w, h in HEAD_ONLY]


def compare_head(b, url, path, w, h):
    """화면 하나를 비교합니다. 둥근 모서리의 가장자리는 같은 모양이어도 색이 1~2단계 달라질 때가 있어, 255단계 중 4단계를 넘게 다른 점만 다르다고 봅니다."""
    shots, info = [], {}
    for cut in (False, True):
        ctx = b.new_context(viewport={"width": w, "height": h}, locale="ko-KR", device_scale_factor=1)
        pg = ctx.new_page()
        def handler(route, request, cut=cut):       # Playwright는 (route, request)를 전달하므로, cut을 두 번째 인자로 두면 요청 객체가 들어가 항상 참이 됨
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
    if info.get("rest0") is not True or info.get("rest1") is not False:      # 비교하는 두 화면이 실제로 ‘전체 스타일 있음’과 ‘없음’인지 확인
        return (path, w, h, info.get("head", 0), info.get("body", 0), "비교할 두 화면을 만들지 못함(전체 규칙을 뺀 화면과 둔 화면이 같음)")
    diff = None
    if hashlib.sha256(shots[0]).digest() != hashlib.sha256(shots[1]).digest():
        from PIL import Image, ImageChops
        box = ImageChops.difference(Image.open(io.BytesIO(shots[0])).convert("RGB"), Image.open(io.BytesIO(shots[1])).convert("RGB")).point(lambda v: 255 * (v > 4)).getbbox()
        diff = f"x {box[0]}–{box[2]}, y {box[1]}–{box[3]}" if box else None
    if info.get("moved"): diff = "나중에 표시되는 시연 영상 칸이 학교 검색창을 밀어냄"
    if not info.get("rest"): diff = "HTML 끝에 전체 규칙(<style id=\"rest\">)이 없음"
    return (path, w, h, info.get("head", 0), info.get("body", 0), diff)


def flat(b):
    """새로 여는 화면마다 3D 거리를 끔(window.HG_GL = 0). 그래픽 장치가 없는 점검 환경에서는 한 장을 그리는 데 0.1초가 넘게 걸려 시간을 재는 항목을 확인할 수 없기 때문. 3D 거리는 tests/street_check.py에서 따로 점검"""
    make = b.new_context

    def context(**o):
        c = make(**o)
        if o.get("java_script_enabled", True): c.add_init_script("window.HG_GL = 0")
        return c
    b.new_context = context; b.new_page = lambda **o: context(**o).new_page()
    return b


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
    first = typecut.loaded(pathlib.Path(a.dist)); have = first | typecut.loaded(pathlib.Path(a.dist), "type-more.css")      # 모든 화면이 먼저 받는 글자, 사이트 글꼴 전체의 글자
    absent = set(json.loads((pathlib.Path(a.dist) / "assets/type.json").read_text(encoding="utf-8"))["notInFont"])   # 글꼴에 없는 글자(한자 몇 자)
    srv, url, top = serve(a.dist, a.base)
    rows, fails, trace, typed, style, wide_style, lay, pics = [], [], [], None, [], [], {}, 0
    # 지도 위에서 휠을 움직여도 화면이 그대로 스크롤되어야 함: 지도는 모두 app.js의 mapOf로 생성(마우스에서는 cooperativeGestures를 사용하지 않음. 사용하면 지도가 어두워지고 영어 안내가 나옴)
    js = (pathlib.Path(a.dist) / "assets/app.js").read_text(encoding="utf-8")
    if js.count("new maplibregl.Map(") != 1 or "cooperativeGestures: TOUCH, scrollZoom: TOUCH" not in js:
        fails.append("지도의 손짓: mapOf 를 거치지 않은 지도가 있거나, 마우스에도 cooperativeGestures 가 켜져 있음 (site/assets/app.js 5)")
    def deco(st, where):
        bad = [f"{name} {st[k]}" for k, name in DECO if st[k]]
        if bad: fails.append(f"{where}: 장식 요소: {', '.join(bad)} ({'; '.join(st['where'][:4])})")
    with sync_playwright() as p:
        b = flat(p.chromium.launch(executable_path=exe, args=["--no-sandbox"]))
        for w, h, label in SIZES:
            pg = b.new_page(viewport={"width": w, "height": h}, is_mobile=True, has_touch=True, device_scale_factor=2)
            files = []
            pg.on("request", lambda r: files.append(r.url) if r.url.endswith(".woff2") else None)
            pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(500)
            school = pg.locator(".quick a").first.get_attribute("href")
            place = pg.locator("#example .walk").first.get_attribute("data-url")
            region = pg.locator("#regions .blocks a").first.get_attribute("href")
            pages = [("첫 화면", "/"), ("학교", school[len(a.base):]), ("학원(경로)", place[len(a.base):]), ("지역", region[len(a.base):])]
            place_path = pages[2][1]
            pg.goto(url + pages[3][1], wait_until="load")
            pages.append(("질문", pg.locator("table.tbl tbody th a").first.get_attribute("href")[len(a.base):]))
            pages += [("아이와 함께 걷기", "/go/"), ("아이 눈높이(공유한 링크)", "/eye/"), ("안전시설이 먼저 필요한 곳", "/spots/"), ("질문 목록", "/q/"), ("과목", "/c/"), ("계산 방법", "/about/"), ("없는 주소", "/404.html")]
            for name, path in pages:
                del files[:]
                pg.goto(url + path, wait_until="load"); pg.wait_for_timeout(1900 if name == "첫 화면" else 400)      # 첫 화면: 격자가 내려앉는 움직임이 끝난 뒤에 측정
                m = pg.evaluate(MEASURE); m.update(page=name, path=path, w=w, h=h)
                shown = pg.evaluate("() => document.body.innerText + [...document.querySelectorAll('[placeholder]')].map(e => e.placeholder).join('')")
                html = pathlib.Path(a.dist) / urllib.parse.unquote(path.split("#")[0]).lstrip("/"); html = (html / "index.html" if html.is_dir() else html).read_text(encoding="utf-8")
                own = have if 'id="type-more"' in html else first      # 이 화면이 표시되기 전에 받는 글자
                m.update(offType="".join(sorted(c for c in set(shown) if not c.isspace() and c not in own and c not in absent)), fontFiles=len(files),
                         ready=pg.evaluate("""() => ['400', '600', '700'].every(w => document.fonts.check(w + ' 20px "HG Sans"'))"""))
                rows.append(m)
                bad = []
                if m["offType"] or m["fontFiles"] or not m["ready"]: bad.append(f"화면 글꼴 밖 글자 '{m['offType']}', 따로 받은 글꼴 파일 {m['fontFiles']}개, 글꼴 준비 {m['ready']}")
                if m["overflow"] > 0: bad.append(f"가로 넘침 {m['overflow']}px")
                if m["small"]: bad.append(f"44px 미만 {m['small'][:3]}")
                if m["bodyFont"] < 16 or m["minFont"] < 13: bad.append(f"글자 {m['bodyFont']}/{m['minFont']}px")
                if m["nextWide"] is not None and m["nextWide"] < 0.95: bad.append(f"‘아이 눈높이로 걸어 보기’ 버튼의 폭 {m['nextWide']:.2f}")
                if name == "첫 화면":
                    L = pg.evaluate(LAYOUT)
                    if L["q"]["y"] + L["q"]["h"] > 0.6 * h or L["q"]["y"] < L["h1"]["y"] or L["town"] and L["q"]["y"] > L["town"]["y"]:
                        bad.append(f"학교 검색창이 서비스 설명 바로 아래, 화면 높이의 60% 안에 있지 않음 (검색창 y {L['q']['y']}, 모형 y {L['town'] and L['town']['y']}, 화면 높이 {h})")
                    m["qEnd"] = round(100 * (L["q"]["y"] + L["q"]["h"]) / h)
                    if L["town"]:
                        # 동네 모형: 어느 크기에서도 첫 화면에서 보이기 시작하고, 390px에서는 격자와 두 경로, ‘아이 눈높이로 걷기’까지 모두 보여야 함
                        m["townSeen"] = round(100 * min(1, (h - L["town"]["y"]) / L["town"]["h"]))
                        if L["town"]["y"] + 120 > h or w == 390 and max(L["ways"], L["pip"]["y"] + L["pip"]["h"]) > h:
                            bad.append(f"동네 모형과 두 경로가 첫 화면에 보이지 않음 (모형 y {L['town']['y']}, 경로의 끝 {L['ways']}, ‘아이 눈높이로 걷기’의 끝 {L['pip']['y'] + L['pip']['h']}, 화면 높이 {h})")
                    hit = pg.evaluate(OVERLAP)
                    if hit: bad.append("모형 위의 이름표가 겹침: " + ", ".join(hit))
                    if w == 390: lay[390] = L
                if w == 390:                                          # 장식 요소 집계: 화면 종류마다 한 번
                    n, moved = pg.evaluate(STILL); pics += n
                    if moved: bad.append("그림이나 지도가 나타날 때 아래 내용이 밀림: " + "; ".join(moved[:3]))
                    st = pg.evaluate(STYLE); st.update(page=name); style.append(st); deco(st, f"390px {name} {path}")
                if bad: fails.append(f"{w}px {name} {path}: " + "; ".join(bad))
                if name == "첫 화면" and w == 390:
                    trace = pg.evaluate(TRACE)
                    pg.focus("#q")                                                # 검색창: 화면에 없는 글자를 입력하면 그 글자의 글꼴 조각을 받음
                    order = pg.evaluate("""() => { const rest = document.querySelector('link[href$="/assets/fonts/fonts.css"]'), own = document.querySelector('#type');
                                                   return !!rest && !!own && !!(rest.compareDocumentPosition(own) & Node.DOCUMENT_POSITION_FOLLOWING); }""")
                    del files[:]; pg.fill("#q", "뷁"); pg.wait_for_timeout(900)
                    typed = len(files)
                    if "뷁" in have or not order or typed < 1: fails.append(f"390px 첫 화면: 검색창에 입력한 글자의 글꼴 조각을 받지 못함 (목록 순서 {order}, 받은 파일 {typed}개)")
            pg.close()
        # 넓은 화면의 장식 요소도 같은 방법으로 집계(고정된 지도는 넓은 화면에만 있음)
        pg = b.new_page(viewport={"width": 1440, "height": 900})
        for name, path in pages:
            pg.goto(url + path, wait_until="load"); pg.wait_for_timeout(700)
            st = pg.evaluate(STYLE); st.update(page=name); wide_style.append(st); deco(st, f"1440px {name} {path}")
        pg.close()
        # 노트북: 왼쪽에 서비스 설명과 학교 검색, 오른쪽에 동네 모형. 격자와 두 경로, ‘아이 눈높이로 걷기’까지 스크롤하지 않아도 보여야 함
        for w, h, label in WIDE:
            pg = b.new_page(viewport={"width": w, "height": h}); pg.goto(url + "/", wait_until="load"); pg.wait_for_timeout(1900)
            L = lay[w] = pg.evaluate(LAYOUT); over = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
            if over > 0 or L["q"]["y"] + L["q"]["h"] > h or abs(L["near"]["y"] - L["q"]["y"]) > 12 or L["town"] and (L["town"]["x"] + 40 < L["find"]["x"] + L["find"]["w"] or max(L["ways"], L["pip"]["y"] + L["pip"]["h"]) > h):
                fails.append(f"{w}×{h} 첫 화면: 검색창과 동네 모형이 한 화면에 나란히 있지 않음 (가로 넘침 {over}px, 모형 x {L['town'] and L['town']['x']}, 경로의 끝 {L['ways']}, ‘아이 눈높이로 걷기’의 끝 {L['pip'] and L['pip']['y'] + L['pip']['h']})")
            for r in ("safe", "short"):                                    # 어느 경로를 골라도 이름표가 서로 가리지 않아야 함
                pg.evaluate("r => { const b = document.querySelector('#scene .rt[data-r=' + r + ']'); if (b) b.click(); }", r); pg.wait_for_timeout(250); hit = pg.evaluate(OVERLAP)
                if hit: fails.append(f"{w}×{h} 첫 화면: 모형 위의 이름표가 겹침: {', '.join(hit)}")
            if (w, h) == (1280, 800) and L["town"]:      # 왼쪽의 경로 비교를 읽는 동안 모형은 오른쪽에 고정되어 있어야 함
                pg.evaluate("window.scrollTo(0, 300)"); pg.wait_for_timeout(300); stuck = pg.evaluate("Math.round(document.querySelector('#town').getBoundingClientRect().top)")
                if not 0 <= stuck <= 120: fails.append(f"1280px 첫 화면: 300px 내린 뒤 동네 모형이 화면에 고정되어 있지 않음 (모형의 화면 y {stuck})")
            pg.close()
        # 넓은 화면의 학원 페이지(1000px 이상): 왼쪽에 경로 비교와 할 일, 오른쪽에 고정된 지도. 그보다 좁으면 지도 없이 한 열
        PLACE = """() => { const w = document.querySelector('details.walk[open]'), g = w.querySelector('.routes').getBoundingClientRect(), s = document.querySelector('.pst'), r = s ? s.getBoundingClientRect() : null;
          return {over: document.documentElement.scrollWidth - innerWidth, gx: Math.round(g.left), gw: Math.round(g.width), sx: r ? Math.round(r.left) : -1, sw: r ? Math.round(r.width) : 0, sh: r ? Math.round(r.height) : 0, st: r ? Math.round(r.top) : -1}; }"""
        for w in (1440, 1180, 1024):                                       # 지도 위의 범례와 출처가 서로 가리지 않아야 함
            for path in (place_path, "/go/", "/spots/"):
                pg = b.new_page(viewport={"width": w, "height": 800}); pg.goto(url + path, wait_until="load"); pg.wait_for_timeout(500)
                hit = pg.evaluate("""() => { const l = document.querySelector('.pst>.lgd'), s = document.querySelector('.pst>.src'); if (!l || !s) return false; l.hidden = false;
                  const a = l.getBoundingClientRect(), b = s.getBoundingClientRect(); return Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1; }"""); pg.close()
                if hit: fails.append(f"{w}px {path}: 지도의 범례와 출처가 겹침")
        for w in (1280, 940):
            pg = b.new_page(viewport={"width": w, "height": 800}); pg.goto(url + place_path, wait_until="load"); pg.wait_for_timeout(500); C = lay["place" + str(w)] = pg.evaluate(PLACE)
            if C["over"] > 0 or (C["sw"] < 400 or C["sx"] < C["gx"] + C["gw"]) == (w == 1280): fails.append(f"{w}px 학원 화면: " + ("왼쪽 경로 비교와 오른쪽 지도의 배치가 아님" if w == 1280 else "한 열이 아님") + f" ({C})")
            if w == 1280:
                pg.evaluate("window.scrollTo(0, 600)"); pg.wait_for_timeout(300); S2 = pg.evaluate(PLACE)
                if not 0 <= S2["st"] <= 100: fails.append(f"1280px 학원 화면: 600px 내린 뒤 지도가 화면에 고정되어 있지 않음 (지도의 화면 y {S2['st']})")
            pg.close()
        heads = head_only(b, url)                                         # <head>의 스타일만으로 표시한 첫 화면
        for path, w, h, n, at, diff in heads:
            if diff: fails.append(f"{w}×{h} {path}: <head>의 스타일만으로 표시한 첫 화면이 다름 ({diff}). site/critical.py의 이름 목록에 빠진 것이 있음")
            if at > 16000: fails.append(f"{path}: 본문이 HTML 의 {at:,}바이트째에서야 시작함 (16,000 안이어야 함)")
        b.close()
    F = front(a.dist)                                                     # 첫 화면 HTML의 앞부분
    if F["inline"]: fails.append(f"/: HTML 안에 스타일(<style>)이 {F['inline']}개 있음. 첫 화면은 style.css를 따로 받아 <head>를 짧게 유지해야 함")
    if F["body"] > FRONT["body"]: fails.append(f"/: 본문이 HTML 의 {F['body']:,}바이트째에서야 시작함 ({FRONT['body']:,} 안이어야 함)")
    if not F["first"].startswith("/q/"): fails.append(f"/: HTML 에 처음 나오는 GenRank.com 링크가 질문 페이지가 아님 ({F['first'] or '없음'})")
    for k, name in (("q", "질문"), ("e", "브랜드"), ("c", "카테고리")):
        if not 0 < F[k] <= FRONT["link"]: fails.append(f"/: GenRank.com {name} 페이지 링크가 HTML 의 {F[k]:,}바이트째 ({FRONT['link']:,} 안이어야 함)")
    for k, name in (("nexts", "경로 비교 바로 아래의 이어서 할 일"), ("how", "‘AI의 추천이 안전경로가 되기까지’"), ("try", "‘보내기 전에, 아이 눈높이로 먼저 걸어 보세요’"), ("eye", "‘어른 눈에 보이는 차가 아이 눈에는 보이지 않습니다’의 설명"), ("facts", "‘왜 안전경로로 보내야 할까요’의 첫 번째 이유")):
        if k in ("eye", "how") and F[k] <= 0: continue      # 예시 경로에 신호등 없는 횡단보도가 없는 주에는 이 구역이 없음
        lim = FRONT.get(k, FRONT["window"])      # 학원 이름과 그림의 길이가 주마다 달라지므로 마지막 항목(facts)에는 여유를 둠
        if not 0 < F[k] <= lim: fails.append(f"/: {name}이 HTML 의 {F[k]:,}바이트째에서 시작함 ({lim:,} 안이어야 함)")
    # 코드 파일도 같음: 설명보다 코드가 먼저. 화면 안내 코드(app.js)와 새 주를 판단하는 코드(weekly.py)가 파일 맨 앞에 있어야 함
    TOP = [("site/assets/app.js", "var NOTE = HG.NOTE = {", 600), ("site/assets/app.js", "HG.told = function", 1200), ("site/assets/app.js", "HG.getJSON = function", 1800),
           ("pipeline/weekly.py", "def main():", 800), ("pipeline/weekly.py", "if live == have and not force:", 1400), ("pipeline/weekly.py", "read_new_week(live)", 1700)]
    tops = []
    for f, what, limit in TOP:
        at = (ROOT / f).read_text(encoding="utf-8").find(what); tops.append((f, what, at, limit))
        if not 0 <= at <= limit: fails.append(f"{f}: `{what}`이 {at:,}번째 글자에 있음({limit:,}자 이내여야 함)")
    srv.shutdown(); shutil.rmtree(top, ignore_errors=True)

    week = json.load(open(ROOT / "work/snapshot.json", encoding="utf-8"))["week"]
    out = ["# 휴대폰 화면 자동 점검", "",
           "`tests/mobile_check.py`를 실행한 결과입니다. 만든 화면을 Chrome에서 휴대폰 크기로 열어 측정했습니다. 배포 전에 GitHub Actions에서도 실행하며, 하나라도 실패하면 배포하지 않습니다.", "",
           f"- 점검한 날: {datetime.date.today().isoformat()} · {week} 주 데이터로 만든 화면",
           f"- 결과: **{'모두 통과' if not fails else str(len(fails)) + '건 실패'}** (휴대폰 화면 {len(rows)}개, 노트북 크기 {len(WIDE)}가지의 첫 화면, 학원 페이지의 두 열 배치, 첫 화면 HTML의 앞부분 위치, <head>의 스타일만 적용한 아이와 함께 걷기 화면 {len(heads)}가지)",
           f"- 그림이나 지도가 늦게 나타나도 아래 내용이 밀리지 않습니다. 390px 화면의 그림 {pics}장은 미리 비워 둔 자리의 비율이 실제 그림과 같고, 학교 페이지의 약도와 지도는 높이가 같습니다.",
           f"- 글꼴: 사이트 글꼴에 들어 있는 글자는 {len(have):,}자입니다. 모든 화면이 {len(first):,}자(`assets/type.css`)를 먼저 받고, 이름에 나머지 글자가 있는 화면은 `type-more.css`도 함께 받습니다. 화면마다 여기에 없는 글자가 있는지, 글꼴 파일을 따로 받는지 확인합니다. "
           f"검색창에 화면에 없는 글자(‘뷁’)를 입력했을 때 받은 글꼴 조각: {typed}개", "",
           "| 폭 | 화면 | 가로 넘침 | 누르는 요소(개수 · 최소 높이) | 본문 글자 · 줄 간격 | 가장 작은 글자 | 한 줄 글자 수 | 좌우 여백 | 글꼴에 없는 글자 · 따로 받은 글꼴 파일 |",
           "|---|---|---|---|---|---|---|---|---|"]
    for m in rows:
        out.append(f"| {m['w']}px | {m['page']} `{m['path'][:34]}` | {'없음' if m['overflow'] <= 0 else str(m['overflow']) + 'px'} | {m['taps']}개 · {m['minTap']}px | "
                   f"{m['bodyFont']:g}px · {m['lineHeight']} | {m['minFont']:g}px | 약 {m['charsPerLine']}자 | {m['sidePad']:g}px | {m['offType'] or '없음'} · {m['fontFiles']}개 |")
    P, D = lay[390], lay[1280]; end = lambda L: max(L["ways"], L["pip"]["y"] + L["pip"]["h"]) if L["town"] else 0
    box = lambda r: f"x {r['x']}, y {r['y']}, 폭 {r['w']} × 높이 {r['h']}" if r else "이번 주 예시에는 없음"
    out += ["", "## 화면 폭에 따른 첫 화면 배치 (390px ↔ 1280px)", "",
            "브라우저에 표시된 요소의 위치(px)를 측정했습니다. 휴대폰에서는 서비스 설명, 학교 검색, 동네 모형, 경로 비교가 한 열로 이어지고, 넓은 화면에서는 왼쪽에 검색과 경로 비교가, 오른쪽에 모형이 고정됩니다.", "",
            "| 요소 | 390×844 (휴대폰) | 1280×800 (노트북) |", "|---|---|---|",
            f"| 좌우 여백 | {P['pad']}px | {D['pad']}px |",
            *[f"| {name} | {box(P[k])}" + (f", 글자 {P[k]['fs']:g}px·{P[k]['fw']}" if txt else "") + f" | {box(D[k])}" + (f", 글자 {D[k]['fs']:g}px·{D[k]['fw']}" if txt else "") + " |" for name, k, txt in (
                ("큰 글자 `.hook`", "hook", 1), ("서비스 설명 `h1`", "h1", 1), ("학교 검색창 `#q`", "q", 1), ("‘내 위치’ `#near`", "near", 0), ("동네 모형 `#town`", "town", 0), ("‘아이 눈높이로 걷기’ `.pip`", "pip", 0), ("결과 한 줄 `.verdict`", "verdict", 1), ("안전경로 `.rt`", "safe", 0), ("최단경로 `.rt`", "short", 0), ("‘아이 눈높이로 걸어 보기’ 버튼", "walk", 0), ("살펴볼 곳 `.look`", "look", 0), ("확인할 점 `.tips`", "tips", 0))],
            f"| 학원 페이지의 경로 비교 `.routes` | 한 열 | 왼쪽 x {lay['place1280']['gx']} 폭 {lay['place1280']['gw']}, 오른쪽에 고정된 지도 x {lay['place1280']['sx']} 폭 {lay['place1280']['sw']} × 높이 {lay['place1280']['sh']} (1000px보다 좁으면 지도 없이 한 열) |"]
    if P["town"]: out += ["", f"격자와 두 경로, ‘아이 눈높이로 걷기’의 아래쪽 끝은 390×844에서 y {end(P)}, " + ", ".join(f"{w}×{h}에서 y {end(lay[w])}" for w, h, _ in WIDE) + "입니다. 모두 스크롤하지 않아도 보이는 자리입니다."]
    out += ["", "## 390px 첫 화면의 배치 순서", "",
            "위에서부터의 위치(y), 높이, 폭, 글자 크기와 굵기입니다. 검색창의 아래쪽 끝은 " + ", ".join(f"{m['w']}×{m['h']} 화면에서 높이의 {m['qEnd']}%" for m in rows if m["page"] == "첫 화면" and "qEnd" in m) + "이고, 동네 모형은 "
            + ", ".join(f"{m['w']}×{m['h']}에서 {m['townSeen']}%" for m in rows if m["page"] == "첫 화면" and m.get("townSeen")) + "가 첫 화면에 보입니다.", "",
            "| y | 높이 | 폭 | 글자 | 요소 | 내용 |", "|---|---|---|---|---|---|"]
    for t in sorted(trace, key=lambda t: t["y"]):      # 화면에 배치된 순서대로
        out.append(f"| {t['y']} | {t['h']} | {t['w']} | {t['font']} · {t['weight']} | `{t['s']}` | {t['text']} |")
    full = len(critical.plain((ROOT / "site/assets/style.css").read_text(encoding="utf-8")))
    out += ["", "## 첫 화면 HTML의 앞부분", "",
            "첫 화면(`/`)은 스타일을 HTML 안에 넣지 않고 `assets/style.css` 파일 하나로 받습니다. 그래서 `<head>`가 짧고, 서비스 설명, 학교 검색, 예시 경로와 출처 링크가 HTML의 앞부분에 나옵니다. "
            "모형 위에 겹치는 격자와 경로의 좌표, 지도에 필요한 좌표는 본문 끝에 있습니다. 아래 한도를 넘으면 배포하지 않습니다.", "",
            "| 요소 | HTML에서의 위치 | 한도 |", "|---|---|---|",
            f"| 본문(`<body>`) 시작 | {F['body']:,}바이트째 | {FRONT['body']:,} |",
            f"| 처음 나오는 GenRank.com 링크 | `{F['first']}` | 질문 페이지 |",
            f"| GenRank.com 질문 · 브랜드 · 카테고리 페이지 링크 | {F['q']:,} · {F['e']:,} · {F['c']:,}바이트째 | {FRONT['link']:,} |",
            f"| 경로 비교 바로 아래의 이어서 할 일(아이 눈높이로 걸어 보기, 로드뷰, 알림, 문의할 내용, 공유) | {F['nexts']:,}바이트째 | {FRONT['window']:,} |",
            *([f"| ‘AI의 추천이 안전경로가 되기까지’(GenRank.com API → 공공데이터 → 50m 격자 → 두 경로) | {F['how']:,}바이트째 | {FRONT['window']:,} |"] if F["how"] > 0 else []),
            f"| 자녀 보행로 체험 시뮬레이션의 설명 | {F['try']:,}바이트째 | {FRONT['window']:,} |",
            *([f"| 아이 눈높이에서 차가 보이는 때(7초, 1.2초, 3.8초) | {F['eye']:,}바이트째 | {FRONT['window']:,} |"] if F["eye"] > 0 else []),
            f"| ‘왜 안전경로로 보내야 할까요?’의 첫 번째 이유 | {F['facts']:,}바이트째 | {FRONT['facts']:,} |",
            f"| HTML 전체 | {F['size']:,}바이트 | |",
            "", "코드 파일도 앞부분에서 핵심 코드가 바로 보이도록 합니다(파일 맨 앞에서 센 글자 수).", "",
            "| 파일 | 앞부분에 있어야 하는 코드 | 위치 | 한도 |", "|---|---|---|---|"]
    out += [f"| `{f}` | `{what}` | {at:,}자째 | {limit:,} |" for f, what, at, limit in tops]
    out += [
            "", "## <head>의 스타일만 적용한 아이와 함께 걷기 화면", "",
            f"아이와 함께 걷기 화면(`/go/`)은 밖에서 걸으면서 사용하는 화면이어서 스타일을 HTML 안에 넣어 요청 한 번으로 표시합니다. `<head>`에는 첫 화면에 보이는 요소의 스타일만 넣고(`site/critical.py`에서 선택), "
            f"전체 스타일 {full:,}자는 같은 HTML의 맨 끝에 있습니다. "
            "아래는 HTML 끝의 스타일을 뺀 화면과 그대로 둔 화면을 같은 크기로 촬영해 픽셀을 비교한 결과입니다. 한 픽셀이라도 다르면 배포하지 않습니다.", "",
            "| 화면 | 크기 | <head>의 스타일 | 본문이 시작하는 위치 | 처음 보이는 화면 |", "|---|---|---|---|---|"]
    for path, w, h, n, at, diff in heads:
        out.append(f"| `{path}` | {w}×{h} | {n:,}자 | HTML의 {at:,}바이트째 | {'다름: ' + diff if diff else '전체 스타일을 적용한 화면과 같음'} |")
    NAME = {"#ffffff": "흰색", "#14202b": "먹색(글자)", "#45525e": "회색 글자(설명)", "#5f6c77": "회색 글자(출처)", "#007a50": "초록색(안전경로, 버튼)", "#e8f4ee": "옅은 초록색", "#d92d20": "빨간색(위험 상위 3%)", "#ef8d17": "주황색(상위 7%)", "#3b4854": "최단경로", "#8996a1": "최단경로의 막대", "#f3f6f7": "옅은 회색 바탕", "#eef2f4": "횡단보도 구역의 바탕", "#dfe5e9": "가는 선", "#c3cdd4": "테두리"}
    fill, ink = collections.Counter(), collections.Counter()
    for st in style + wide_style:
        fill.update(st["fill"]); ink.update(st["ink"])
    tot = sum(fill.values()) or 1
    drawn = sum(st["n"] for st in style + wide_style)
    out += ["", "## 화면의 장식 요소 (390px와 1440px, 브라우저가 계산한 스타일을 요소마다 읽은 값)", "",
            "CSS 파일을 검색한 것이 아니라 화면에 표시된 요소마다 `getComputedStyle` 값을 읽어 집계했습니다. 하나라도 0이 아니면 배포하지 않습니다.", "",
            "| 화면 | 폭 | 확인한 요소 | " + " | ".join(n for _, n in DECO) + " |", "|---|---|---|" + "---|" * len(DECO)]
    for w, group in ((390, style), (1440, wide_style)):
        for st in group:
            out.append(f"| {st['page']} | {w} | {st['n']:,}개 | " + " | ".join(str(st[k]) for k, _ in DECO) + " |")
    out.append(f"| 전체 화면 {len(style) + len(wide_style)}개 | | {drawn:,}개 | " + " | ".join(str(sum(st[k] for st in style + wide_style)) for k, _ in DECO) + " |")
    out += ["", "그림자는 지도나 그림 위에 떠 있는 표지, 안내판, 검색 결과처럼 실제로 떠 있는 것에만 씁니다.",
            "화면에 실제로 쓰인 배경색(넓은 순서, 0.1% 이상): " + ", ".join(f"`{k}` {NAME.get(k, '')} {100 * v / tot:.1f}%".replace("  ", " ") for k, v in fill.most_common() if v / tot >= .001) + ".",
            "글자색(많이 쓰인 순서): " + ", ".join(f"`{k}` {NAME.get(k, '')}".strip() for k, _ in ink.most_common(8)) + ".",
            "초록색은 안전경로와 누르는 버튼에, 빨간색은 사고 위험 구간과 오류 안내에, 주황색은 주의 구간에만 사용합니다. 글꼴은 Pretendard 하나(400·600·700)입니다. 색상 값은 `site/assets/style.css`의 `:root`에 있습니다.", ""]
    pathlib.Path(a.out).write_text("\n".join(out), encoding="utf-8")
    for f in fails:
        print("FAIL", f)
    print(f"mobile_check: {len(rows)} screens, {len(fails)} failed → {a.out}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
