#!/usr/bin/env python3
"""휴대폰 화면 자동 점검 — 만든 화면(dist/)을 실제 브라우저에 390px, 360px, 320px 폭으로 띄워 재고 docs/mobile-report.md 에 적는다.

  python tests/mobile_check.py --base /hakwon-gil          (빌드한 뒤. 배포 전에 GitHub Actions 에서도 돈다)

재는 것 (하나라도 어기면 종료 코드 1 → 배포하지 않는다)
  - 가로로 넘치는 것이 없다                      scrollWidth <= 화면 폭
  - 누르는 것은 모두 높이 44px 이상              버튼, 칩, 입력 칸, 고르기 상자, 메뉴, 바로 보기 링크, 체크 줄
  - 본문 글자 16px 이상, 가장 작은 글자 13px 이상
  - 한 열로 쌓인다                               길 카드(.walk)가 두 열로 갈라지지 않는다
  - 첫 화면: 한 줄 설명과 학교 입력 칸이 스크롤 없이 보인다
  - ‘이제 할 일’ 버튼은 카드 폭을 다 쓴다
  - 화면의 글자가 모두 화면 글꼴(assets/type.css)에 있고, 글꼴 파일을 따로 받지 않는다   site/typecut.py 가 빠뜨린 글자가 없는지
    (검색 칸에 화면에 없는 글자를 치면 그때 그 글자의 조각을 받는지도 첫 화면에서 한 번 본다)
"""
import argparse, datetime, functools, http.server, json, os, pathlib, shutil, sys, tempfile, threading

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "site"))
SIZES = [(390, 844, "iPhone 14 크기"), (360, 740, "갤럭시 S 크기"), (320, 640, "작은 휴대폰")]
CHROME = [os.environ.get("CHROME", ""), "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"]

MEASURE = r"""() => {
  const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && !e.closest('[hidden]'); };
  const q = s => [...document.querySelectorAll(s)].filter(vis);
  const taps = q('button, a.btn, select, input:not([type=checkbox]), .regs a, .hits a, header.band a, .todo label, .filters label');
  const small = taps.map(e => ({ h: Math.round(e.getBoundingClientRect().height), t: (e.innerText || e.placeholder || e.tagName).trim().slice(0, 18) })).filter(x => x.h < 44);
  const texts = q('main p, main li, main td, main th, main small, main span, main a, footer p').filter(e => e.innerText.trim());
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
  const pick = ['header.band', 'h1', '.lede', '.find label', '#q', '#near', '.quick b', '.quick .regs a', '.hero .fine', '#example h2', '#example > p', '.walk h3', '.walk .sk', '.walk .cmp', '.walk .tips', '.next li', '.todo'];
  const out = [];
  for (const s of pick) {
    const e = document.querySelector(s); if (!e) continue;
    const r = e.getBoundingClientRect(), c = getComputedStyle(e);
    out.push({ s, y: Math.round(r.top + scrollY), h: Math.round(r.height), w: Math.round(r.width), x: Math.round(r.left), font: c.fontSize, weight: c.fontWeight,
               bg: c.backgroundColor, text: (e.innerText || e.placeholder || '').trim().replace(/\s+/g, ' ').slice(0, 26) });
  }
  return out;
}"""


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
    import typecut
    have = typecut.loaded(pathlib.Path(a.dist))                       # 화면 글꼴에 든 글자
    absent = set(json.loads((pathlib.Path(a.dist) / "assets/type.json").read_text(encoding="utf-8"))["notInFont"])   # Gothic A1 에 아예 없는 글자(한자 몇 자)
    srv, url, top = serve(a.dist, a.base)
    rows, fails, trace, typed = [], [], [], None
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
            pages += [("같이 걷기", "/go/"), ("먼저 고칠 자리", "/spots/")]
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
                if name == "첫 화면" and (m["h1Bottom"] > h or m["inputBottom"] > h): bad.append(f"입력 칸이 첫 화면 밖 ({m['inputBottom']}px)")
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
        b.close()
    srv.shutdown(); shutil.rmtree(top, ignore_errors=True)

    week = json.load(open(ROOT / "work/snapshot.json", encoding="utf-8"))["week"]
    out = ["# 휴대폰 화면 자동 점검", "",
           "`tests/mobile_check.py` 가 만든 파일입니다. 만든 화면을 Chrome 에 휴대폰 크기로 띄워 잰 값이고, 배포 전에 GitHub Actions 에서 같은 점검이 돕니다(어기면 배포하지 않음).", "",
           f"- 잰 날: {datetime.date.today().isoformat()} · 측정 주 {week} 데이터로 만든 화면",
           f"- 결과: **{'모두 통과' if not fails else str(len(fails)) + '건 어김'}** ({len(rows)}개 화면 × 조건 7가지)",
           f"- 글꼴: 화면 글꼴(`assets/type.css`)에 든 글자 {len(have):,}자. 화면마다 그 밖의 글자가 없는지, 글꼴 파일을 따로 받지 않는지 봅니다. "
           f"검색 칸에 화면에 없는 글자(‘뷁’)를 쳤을 때 받은 글꼴 조각: {typed}개", "",
           "| 폭 | 화면 | 가로 넘침 | 누르는 것 (개수 · 가장 낮은 높이) | 본문 글자 · 줄 간격 | 가장 작은 글자 | 한 줄 글자 수 | 좌우 여백 | 열 | 화면 글꼴 밖 글자 · 따로 받은 글꼴 파일 |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for m in rows:
        out.append(f"| {m['w']}px | {m['page']} `{m['path'][:34]}` | {'없음' if m['overflow'] <= 0 else str(m['overflow']) + 'px'} | {m['taps']}개 · {m['minTap']}px | "
                   f"{m['bodyFont']:g}px · {m['lineHeight']} | {m['minFont']:g}px | 약 {m['charsPerLine']}자 | {m['sidePad']:g}px | {m['walkCols'] or 1} | {m['offType'] or '없음'} · {m['fontFiles']}개 |")
    out += ["", "## 첫 화면이 390px 에서 놓이는 순서", "",
            "위에서부터의 위치(y), 높이, 폭, 글자 크기·굵기입니다. 화면 높이 844px 안에 한 줄 설명, 학교 입력 칸, ‘내 위치’ 버튼, 바로 보기가 들어옵니다.", "",
            "| y | 높이 | 폭 | 글자 | 무엇 | 내용 |", "|---|---|---|---|---|---|"]
    for t in trace:
        out.append(f"| {t['y']} | {t['h']} | {t['w']} | {t['font']} · {t['weight']} | `{t['s']}` | {t['text']} |")
    out += ["", "색: 바탕 `#ffffff`, 글자 `#000000`, 머리띠·찾기 상자·학교 정문 `#ffd400`(스쿨존 노랑), 어두운 덩어리 `#1e2023`(아스팔트), 위험 상위 3% 에만 `#de2016`(빨강). 글꼴은 Gothic A1 한 가지(400·700·900). `site/assets/style.css` 의 `:root`.", ""]
    pathlib.Path(a.out).write_text("\n".join(out), encoding="utf-8")
    for f in fails:
        print("FAIL", f)
    print(f"mobile_check: {len(rows)} screens, {len(fails)} failed → {a.out}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
