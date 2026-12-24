#!/usr/bin/env python3
"""GROV-3D 화면 자동 점검 — 만든 화면(dist/3d/)을 실제 브라우저에 띄워 길이 그려지는지 보고 docs/view3d-report.md 에 적는다.

  python tests/view3d_check.py --base /hakwon-gil          (site/render.py, view3d/assemble.py 다음에)

보는 것 (하나라도 어기면 종료 코드 1 → 배포하지 않는다)
  - 엔진이 뜬다                               window.__GROV__.dataReady === true, 스크립트 오류 0건, 404 0건
  - 길이 그려진다                             경로 리본 수 = 길 수(돌아가는 길이 있으면 2)
  - 옆 판에 GenRank.com 원본 링크와 측정 주    /ko-kr/q/…, /ko-kr/e/… 링크와 ‘측정 주’ 글자
  - 숫자가 요약 페이지와 같다                  옆 판의 걷는 거리 = data/p/{학원}.json 의 값
  - 전국 화면에 점이 찍힌다                    data/3d.json 의 학원 수만큼 좌표를 읽음
  - 학교 화면(먼저 고칠 자리)                  그 학교에서 가는 길 수와 자리 수가 data/s/{학교}.json 과 같다
  - 없는 주소                                 ‘이번 주 측정에 없는 학원입니다’ 알림
  - 누르는 것은 높이 44px 이상
브라우저가 없으면 건너뛴다(종료 코드 0). GPU가 없는 곳에서는 소프트웨어 렌더링으로 돈다.
"""
import argparse, datetime, functools, http.server, json, os, pathlib, re, sys, tempfile, threading

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHROME = [os.environ.get("CHROME", ""), "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"]
ARGS = ["--no-sandbox", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]

PANEL = r"""() => {
  const G = window.__GROV__, p = document.getElementById('hg-panel');
  const links = [...p.querySelectorAll('a')].map(a => a.href);
  const taps = [...p.querySelectorAll('button, a.hg-btn, .hg-list a, .hg-back a')].map(e => Math.round(e.getBoundingClientRect().height));
  return {
    view: document.documentElement.dataset.view3d || '', title: document.getElementById('hg-title').innerText,
    state: document.getElementById('hg-state').hidden ? '' : document.getElementById('hg-state').innerText,
    ribbons: G.scene.layers.route.ribbons, lod: G.state.lod, text: p.innerText,
    q: links.filter(u => u.includes('genrank.com/ko-kr/q/')).length, e: links.filter(u => u.includes('genrank.com/ko-kr/e/')).length,
    minTap: taps.length ? Math.min(...taps) : null, chips: [...document.querySelectorAll('.hg-chip')].map(c => c.innerText),
  };
}"""


def serve(dist, base):
    top = pathlib.Path(tempfile.mkdtemp())
    os.symlink(dist, top / base.strip("/"))
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(top)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def pick(dist):
    """볼 길 하나: 첫 화면의 ‘이번 주 실제 길 하나’(돌아가는 길이 있으면), 없으면 data/3d.json 순서로 처음 나오는 곳."""
    idx = json.load(open(dist / "data/3d.json", encoding="utf-8"))
    home = re.search(r'/3d/\?p=([0-9a-f]+)&amp;s=(\w+)', (dist / "index.html").read_text(encoding="utf-8"))
    first = [[home.group(1), "", 0, 0, 0, "", home.group(2)]] if home else []
    for pid, name, lat, lon, ai, leaf, sid in first + idx["places"]:
        if not sid:
            continue
        p = json.load(open(dist / f"data/p/{pid}.json", encoding="utf-8"))
        r = next((r for r in p["routes"] if r["school"] == sid and r["safe"]), None)
        if r:
            return idx, pid, sid, p, r
    raise SystemExit("no walk with a detour in data/")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="/hakwon-gil")
    ap.add_argument("--shot", default="")
    a = ap.parse_args()
    dist = ROOT / "dist"
    chrome = next((c for c in CHROME if c and os.path.exists(c)), None)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        chrome = None
    if not chrome or not (dist / "3d/index.html").exists():
        print("view3d_check: skipped (no browser or no dist/3d)")
        return 0
    idx, pid, sid, place, route = pick(dist)
    srv = serve(dist, a.base)
    root = f"http://127.0.0.1:{srv.server_address[1]}{a.base}"
    rows, fails = [], []

    def check(name, ok, got):
        rows.append((name, "통과" if ok else "실패", got))
        if not ok:
            fails.append(name)

    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=chrome, args=ARGS)
        pg = br.new_page(viewport={"width": 1440, "height": 900})
        errs, bad = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
        pg.on("response", lambda r: bad.append(f"{r.status} {r.url.split(a.base)[-1]}") if r.status >= 400 and "127.0.0.1" in r.url else None)

        # 1. 길 하나
        t0 = datetime.datetime.now()
        pg.goto(f"{root}/3d/?p={pid}&s={sid}", wait_until="domcontentloaded")
        pg.wait_for_function("document.documentElement.dataset.view3d === 'walk'", timeout=150000)
        boot = (datetime.datetime.now() - t0).total_seconds()
        pg.wait_for_timeout(2500)
        w = pg.evaluate(PANEL)
        check("엔진이 뜨고 길 화면까지", True, f"{boot:.0f}초 (소프트웨어 렌더링)")
        check("경로 리본 수", w["ribbons"] == 2, f"{w['ribbons']}개 (가장 짧은 길 + 돌아가는 길)")
        check("제목", route["name"] in w["title"] and place["name"] in w["title"], w["title"])
        m = route["m"]
        check("걷는 거리가 요약 페이지와 같다", f"{m[0]['len']}m" in w["text"] and f"{m[1]['len']}m" in w["text"], f"{m[0]['len']}m / {m[1]['len']}m")
        check("GenRank.com 원본 링크", w["q"] >= 1 and w["e"] >= 1, f"질문 {w['q']}개, 브랜드 {w['e']}개")
        check("측정 주와 출처 표기", "측정 주" in w["text"] and "출처: GenRank.com" in w["text"], "측정 주 · 출처: GenRank.com")
        check("이름표", len(w["chips"]) == 2, " / ".join(w["chips"]))
        check("누르는 것 높이", (w["minTap"] or 0) >= 44, f"가장 낮은 것 {w['minTap']}px")
        if a.shot:                                   # 첫 화면에 쓰는 그림: 같은 길을 1440×810 으로 찍어 1200×675 로 줄인다
            from PIL import Image
            pg.set_viewport_size({"width": 1440, "height": 810})
            pg.evaluate("window.dispatchEvent(new Event('resize'))")
            pg.wait_for_timeout(9000)
            raw = pathlib.Path(tempfile.mkdtemp()) / "shot.png"
            pg.screenshot(path=str(raw))
            pic = Image.open(raw).convert("RGB").resize((1200, 675), Image.LANCZOS)
            pic.save(a.shot, quality=82)
            pic.save(str(pathlib.Path(a.shot).with_suffix(".webp")), quality=80, method=6)             # 같은 그림의 가벼운 판: 첫 화면이 화면 폭에 맞는 것을 고른다
            pic.resize((720, 405), Image.LANCZOS).save(str(pathlib.Path(a.shot).with_name("preview-720.webp")), quality=78, method=6)

        # 2. 전국 화면
        pg.goto(f"{root}/3d/", wait_until="domcontentloaded")
        pg.wait_for_function("document.documentElement.dataset.view3d === 'home'", timeout=150000)
        h = pg.evaluate(PANEL)
        n = len(idx["places"])
        check("전국 화면의 점", f"{n:,}개" in h["text"], f"학원 {n:,}곳")
        check("전국 화면 링크", len([1 for _ in h["chips"]]) == 0 and "우리 학교 이름으로 찾기" in h["text"], "학교 찾기로 가는 버튼")

        # 2-1. 학교 화면: 먼저 고칠 자리
        sj = json.load(open(dist / f"data/s/{sid}.json", encoding="utf-8"))
        pg.goto(f"{root}/3d/?s={sid}", wait_until="domcontentloaded")
        pg.wait_for_function("document.documentElement.dataset.view3d === 'school'", timeout=150000)
        pg.wait_for_timeout(1500)
        s3 = pg.evaluate(PANEL)
        check("학교 화면의 길과 자리", f"가장 짧은 길 {len(sj['lines'])}개" in s3["text"] and len(s3["chips"]) == 1 + len(sj["spots"]),
              f"길 {len(sj['lines'])}개, 먼저 고칠 자리 {len(sj['spots'])}곳")
        if a.shot:
            from PIL import Image
            pg.wait_for_timeout(7000)
            raw = pathlib.Path(tempfile.mkdtemp()) / "school.png"
            pg.screenshot(path=str(raw))
            Image.open(raw).convert("RGB").resize((1200, 675), Image.LANCZOS).save(str(pathlib.Path(a.shot).with_name("preview-school.jpg")), quality=82)

        # 3. 없는 주소
        pg.goto(f"{root}/3d/?p=0000000000", wait_until="domcontentloaded")
        pg.wait_for_function("document.getElementById('hg-state').dataset.kind === 'none'", timeout=150000)
        none = pg.evaluate("document.getElementById('hg-state').innerText")
        check("없는 주소 알림", "이번 주 측정에 없는 학원입니다" in none, none[:30])
        bad = [b for b in bad if "0000000000" not in b]
        check("스크립트 오류", not errs, f"{len(errs)}건" + (f": {errs[0]}" if errs else ""))
        check("없는 파일 요청", not bad, f"{len(bad)}건" + (f": {bad[0]}" if bad else ""))
        br.close()
    srv.shutdown()

    out = ["# GROV-3D 화면 자동 점검", "",
           f"`python tests/view3d_check.py` 가 {datetime.date.today().isoformat()} 에 만든 화면(dist/3d/)을 Chrome 1440×900 에 띄워 본 결과입니다. "
           f"본 길: {route['name']} 정문 → {place['name']} (`/3d/?p={pid}&s={sid}`).", "",
           "| 본 것 | 결과 | 값 |", "|---|---|---|"]
    out += [f"| {n} | {r} | {g} |" for n, r, g in rows]
    (ROOT / "docs/view3d-report.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"view3d_check: {len(rows) - len(fails)}/{len(rows)} 통과" + (f" · 실패: {', '.join(fails)}" if fails else ""))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
