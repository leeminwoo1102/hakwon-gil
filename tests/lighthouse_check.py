#!/usr/bin/env python3
"""Lighthouse 점검(모바일 조건): 만든 화면(dist/)의 성능, 접근성, 권장 사항, 검색 점수를 측정해 docs/lighthouse-report.md에 기록합니다.

  npm i -g lighthouse
  python tests/lighthouse_check.py --base /hakwon-gil          (site/render.py, view3d/assemble.py 다음에 실행)

Lighthouse 기본 조건(Moto G Power 크기, 느린 4G, CPU 4배 느리게)으로 첫 화면, 학교, 학원, 아이와 함께 걷기 네 화면을 측정합니다.
네 가지 점수 중 하나라도 90보다 낮으면 종료 코드 1입니다. lighthouse나 Chrome이 없으면 건너뜁니다(종료 코드 0).
로컬 서버에서 측정하되, 실제 배포 주소(GitHub Pages)처럼 HTML, CSS, JS, JSON은 gzip으로 보내고 캐시는 사용하지 않습니다(처음 방문한 사용자의 조건).
"""
import argparse, datetime, functools, gzip, http.server, json, os, pathlib, re, shutil, subprocess, sys, tempfile, threading

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHROME = [os.environ.get("CHROME", ""), "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"]
CATS = [("performance", "성능"), ("accessibility", "접근성"), ("best-practices", "권장 사항"), ("seo", "검색")]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--base", default="/hakwon-gil"); a = ap.parse_args()
    dist = ROOT / "dist"; chrome = next((c for c in CHROME if c and os.path.exists(c)), None)
    if not shutil.which("lighthouse") or not chrome or not (dist / "index.html").exists():
        print("lighthouse_check: lighthouse, Chrome, dist/ 가운데 없는 것이 있어 건너뜁니다"); return 0
    top = pathlib.Path(tempfile.mkdtemp()); os.symlink(dist, top / a.base.strip("/"))
    class Quiet(http.server.SimpleHTTPRequestHandler):
        """글자 파일은 gzip 으로 보낸다(GitHub Pages 와 같게). 그림·글꼴은 그대로."""
        def log_message(self, *x):
            pass

        def do_GET(self):
            path = pathlib.Path(self.translate_path(self.path))
            if path.is_dir():
                path = path / "index.html"
            if path.suffix not in (".html", ".css", ".js", ".json", ".svg", ".txt") or not path.is_file() or "gzip" not in self.headers.get("Accept-Encoding", ""):
                return super().do_GET()
            body = gzip.compress(path.read_bytes(), 6)
            self.send_response(200)
            self.send_header("Content-Type", self.guess_type(str(path)) + ("; charset=utf-8" if path.suffix != ".svg" else ""))
            self.send_header("Content-Encoding", "gzip"); self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(top)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    host = f"http://127.0.0.1:{srv.server_address[1]}"
    home = (dist / "index.html").read_text(encoding="utf-8")
    # 첫 화면의 예시 경로에서 학교 페이지와 학원 페이지의 주소를 가져옴: 학원 간판과 ‘같은 학교에서 걸어갈 수 있는 다른 학원’ 링크
    pages = [("첫 화면", a.base + "/"), ("학교", re.search(r'href="([^"#]*/s/[^"#/]+/)"', home).group(1)),
             ("학원(길)", re.search(r'<article class="walk[^"]*"[^>]* data-url="([^"#]+)', home).group(1)), ("아이와 함께 걷기", a.base + "/go/")]
    rows, low = [], 0
    for name, path in pages:
        out = top / "lh.json"
        subprocess.run(["lighthouse", host + path, "--quiet", "--chrome-flags=--headless=new --no-sandbox", "--output=json", f"--output-path={out}",
                        "--only-categories=" + ",".join(c for c, _ in CATS)], env=dict(os.environ, CHROME_PATH=chrome),
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
        d = json.load(open(out, encoding="utf-8")); au = d["audits"]
        score = [round(100 * (d["categories"][c]["score"] or 0)) for c, _ in CATS]
        low += sum(1 for s in score if s < 90)
        rows.append(f"| {name} `{path[len(a.base):][:30]}` | " + " | ".join(str(s) for s in score) +
                    f" | {au['largest-contentful-paint']['displayValue']} | {au['cumulative-layout-shift']['displayValue']} | {au['total-blocking-time']['displayValue']} |")
        print("  ", name, score)
    srv.shutdown(); shutil.rmtree(top, ignore_errors=True)
    ver = subprocess.run(["lighthouse", "--version"], capture_output=True, text=True).stdout.strip()
    text = ["# Lighthouse 점검 (모바일 조건)", "",
            f"{datetime.date.today()}에 `python tests/lighthouse_check.py`를 실행한 결과입니다. 만든 화면(dist/)을 Lighthouse {ver} 기본 조건(휴대폰 크기, 느린 4G, CPU 4배 느리게)으로 측정했습니다. "
            "로컬 서버에서 측정했고, 실제 배포 주소(GitHub Pages)처럼 HTML, CSS, JS, JSON은 gzip으로 보냈습니다. 캐시가 없는 첫 방문 조건입니다.", "",
            "| 화면 | " + " | ".join(k for _, k in CATS) + " | 가장 큰 요소가 표시되는 시간(LCP) | 화면 밀림(CLS) | 응답 지연(TBT) |", "|---|---|---|---|---|---|---|---|"] + rows
    (ROOT / "docs/lighthouse-report.md").write_text("\n".join(text) + "\n", encoding="utf-8")
    print(f"lighthouse_check: {len(rows)}개 화면, 90 아래 {low}건 → docs/lighthouse-report.md")
    return 1 if low else 0


if __name__ == "__main__":
    sys.exit(main())
