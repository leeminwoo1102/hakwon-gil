#!/usr/bin/env python3
"""지도 스타일을 파일로 저장합니다(MapLibre GL JS 스타일 문서, OpenFreeMap 벡터 타일).

  docs/light-model-style.json   사이트에서 사용하는 스타일. 밝은 바탕에 건물을 흰 모형처럼 세움: style(true)
  docs/light-style.json         같은 바탕에 건물은 평면으로 표시: style()

  docs/asphalt-model-style.json과 asphalt-style.json은 2026년 12월까지 사이트에서 사용한 어두운 스타일입니다. 다른 지도에서 쓸 수 있도록 그대로 남겨 두었고, 이 도구로 다시 만들지 않습니다.

  python tools/map_style.py            (site/render.py 다음에 실행) 첫 화면을 열어 HG.mapkit.style()의 결과를 그대로 저장
  python tools/map_style.py --check    저장된 파일이 현재 코드와 같은지만 확인. 다르면 종료 코드 1

스타일은 site/assets/app.js 5번의 style()에서만 정합니다. 이 파일은 다른 지도에서 쉽게 사용할 수 있도록 따로 저장한 사본이며,
사이트에서는 이 파일을 읽지 않습니다. style()을 바꾸면 이 도구를 다시 실행합니다."""
import functools, http.server, json, os, pathlib, sys, tempfile, threading

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUTS = [(False, "light", ROOT / "docs/light-style.json"), (True, "light model", ROOT / "docs/light-model-style.json")]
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
        print("map_style: dist/가 없습니다. site/render.py를 먼저 실행하세요"); return 1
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
            print(f"map_style: {out.relative_to(ROOT)}: " + ("현재 코드와 같음" if same else "현재 코드와 다름. python tools/map_style.py로 다시 저장하세요"))
        else:
            out.write_text(text, encoding="utf-8")
            print(f"map_style: {out.relative_to(ROOT)} · 레이어 {len(doc['layers'])}개 · {len(text):,}자")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
