#!/usr/bin/env python3
"""지도 바탕 스타일을 파일로 꺼낸다 (MapLibre GL JS 스타일 문서 · OpenFreeMap 벡터 타일).

  docs/asphalt-model-style.json   화면이 쓰는 것: 아스팔트 바닥 위에 건물을 흰 모형으로 세운다 — style(true)
  docs/asphalt-style.json         같은 바닥에 건물은 윤곽만 — style()

  python tools/map_style.py            (site/render.py 다음에) 만든 첫 화면을 띄워 HG.mapkit.style() 이 돌려준 값을 그대로 적는다
  python tools/map_style.py --check    적어 둔 파일이 지금 코드와 같은지만 본다. 다르면 종료 코드 1

스타일을 정하는 곳은 site/assets/app.js 5번 구획의 style() 하나다. 이 파일은 다른 지도에 가져다 쓰기 쉽게 꺼내 둔 사본이고,
화면은 이 파일을 읽지 않는다. style() 을 고치면 이 도구를 다시 돌린다."""
import functools, http.server, json, os, pathlib, sys, tempfile, threading

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUTS = [(False, "asphalt", ROOT / "docs/asphalt-style.json"), (True, "asphalt model", ROOT / "docs/asphalt-model-style.json")]
CHROME = [os.environ.get("CHROME", ""), "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"]
BASE = "/hakwon-gil"
NOTE = {"source": "https://github.com/leeminwoo1102/hakwon-gil (site/assets/app.js, style())", "license": "MIT",
        "tiles": "OpenFreeMap · © OpenMapTiles · data © OpenStreetMap contributors (keep the attribution control on)",
        "labels": "name:ko first, then name — change the two text-field expressions for another language"}


def serve(dist):
    top = pathlib.Path(tempfile.mkdtemp())
    os.symlink(dist, top / BASE.strip("/"))

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(top)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}{BASE}/"


def main():
    dist = ROOT / "dist"
    if not (dist / "index.html").exists():
        print("map_style: dist/ 가 없습니다. site/render.py 를 먼저 돌립니다"); return 1
    from playwright.sync_api import sync_playwright
    chrome = next((c for c in CHROME if c and os.path.exists(c)), None)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"])
        page = b.new_page()
        page.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())    # 바깥으로는 나가지 않는다
        page.goto(serve(dist), wait_until="domcontentloaded")
        page.wait_for_function("window.HG && HG.mapkit")
        styles = [page.evaluate("m => HG.mapkit.style(m)", model) for model, _, _ in OUTS]
        b.close()
    stale = 0
    for style, (_, name, out) in zip(styles, OUTS):
        doc = {"version": style.pop("version"), "name": "hakwon-gil " + name, "metadata": NOTE, **style}
        text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
        if "--check" in sys.argv:
            same = out.exists() and out.read_text(encoding="utf-8") == text
            stale += not same
            print(f"map_style: {out.relative_to(ROOT)} 이 지금 코드와 " + ("같습니다" if same else "다릅니다 — python tools/map_style.py 로 다시 꺼냅니다"))
        else:
            out.write_text(text, encoding="utf-8")
            print(f"map_style: {out.relative_to(ROOT)} · 층 {len(doc['layers'])}개 · {len(text):,}자")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
