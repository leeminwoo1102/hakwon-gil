#!/usr/bin/env python3
"""배포된 주소 열어 보기 — 배포가 끝난 뒤 GitHub Actions 에서, 실제 주소를 종류마다 골라 열어 본다 (브라우저 없이 요청만).

  python tests/live_check.py https://leeminwoo1102.github.io/hakwon-gil            (배포 작업의 마지막 단계)
  python tests/live_check.py https://leeminwoo1102.github.io/hakwon-gil --out docs/live-report.md

배포된 sitemap.xml 을 받아 주소를 종류로 나누고 — 학원(브랜드) /e/, 질문 /q/, 종목(카테고리) /c/, 지역 /r/, 학교 /s/, 그 밖(첫 화면·같이 걷기·3D·먼저 고칠 자리·계산 방법) —
종류마다 처음·가운데·끝 3개씩 실제로 연다.

보는 것 (하나라도 어기면 종료 코드 1)
  - HTTP 200
  - <title> 이 있고, 연 주소끼리 서로 다르다
  - rel=canonical 이 바로 그 주소다
  - og:image 그림이 열린다 (종류마다 1장)
  - 화면에 “출처: GenRank.com” 과 측정 주가 있다 (GenRank.com 데이터를 싣는 종류)
  - noindex 가 없고, robots.txt 가 막지 않는다

방금 올린 판이 보일 때까지 기다리기 (--build <표시>)
  배포가 끝난 직후 몇 초~몇 분 동안은 실제 주소가 지난 판의 파일을 돌려줄 수 있다(GitHub Pages 앞의 캐시, 최대 10분).
  새 주 측정이 들어온 배포에서는 지난 판의 sitemap.xml 에 이번 주에 빠진 학원·학교 주소가 남아 있어, 그 주소를 열면 404 가 난다
  (2026-12-28 예약 실행이 바로 이렇게 멈췄다: 배포 5초 뒤에 지난 판의 sitemap 을 받아 없어진 주소 2개를 열었다).
  그래서 화면을 만들 때 sitemap.xml 에 적어 둔 <!-- build 표시 --> 가 실제 주소의 sitemap 에 보일 때까지 15초마다 다시 받고(최대 15분),
  보인 뒤에 연 주소가 어긋나면 30초 뒤에 그 판을 다시 열어 본다(두 번까지). 끝내 보이지 않으면 종료 코드 1.

  python tests/live_check.py --selftest      가짜 서버로 이 기다림을 점검한다(지난 판이 남아 있다가 바뀌는 경우 · 끝내 안 바뀌는 경우 · 새 판에 없는 주소가 섞인 경우)
"""
import datetime, re, ssl, sys, time, urllib.parse, urllib.request

KINDS = [("/e/", "학원(브랜드)"), ("/q/", "질문"), ("/c/", "종목(카테고리)"), ("/r/", "지역"), ("/s/", "학교")]


def get(url, tries=3):
    ctx = ssl.create_default_context()
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "hakwon-gil-live-check"}), timeout=30, context=ctx) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code < 500:
                return e.code, b""
        except Exception:
            pass
        time.sleep(3)
    return 0, b""


WAIT_EVERY, WAIT_MAX, AGAIN_AFTER, AGAIN = 15, 900, 30, 2      # 새 판을 기다리는 간격·한도(초), 어긋났을 때 다시 열어 보기까지(초)·횟수


def opt(name):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv and sys.argv.index(name) + 1 < len(sys.argv) else ""


def main():
    if "--selftest" in sys.argv:
        return selftest()
    flags = {"--out", "--build"}
    args = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and sys.argv[i - 1] not in flags]
    site = (args[0] if args else "https://leeminwoo1102.github.io/hakwon-gil").rstrip("/")
    out_path, build = opt("--out"), opt("--build")
    waited = 0
    if build:           # 방금 올린 판이 실제 주소에 보일 때까지
        t0 = time.time()
        while True:
            st, body = get(site + "/sitemap.xml")
            if st == 200 and f"<!-- build {build} -->" in body.decode("utf-8", "replace"):
                break
            if time.time() - t0 >= WAIT_MAX:
                seen = re.search(r"<!-- build ([\w.-]+) -->", body.decode("utf-8", "replace")) if st == 200 else None
                print(f"FAIL 올린 판(build {build})이 {str(WAIT_MAX // 60) + '분' if WAIT_MAX >= 60 else str(WAIT_MAX) + '초'} 안에 실제 주소에 보이지 않음 — sitemap.xml HTTP {st}, 보이는 판: {seen.group(1) if seen else '표시 없음'}")
                return 1
            time.sleep(WAIT_EVERY)
        waited = round(time.time() - t0)
        print(f"live_check: build {build} 가 {waited}초 만에 보임")
    for attempt in range(AGAIN + 1):
        code, text, bad, n = check(site, waited if build else None)
        if not bad or attempt == AGAIN:
            break
        print(f"live_check: {len(bad)}건 어긋남 — {AGAIN_AFTER}초 뒤에 다시 열어 봄 ({attempt + 1}/{AGAIN})")
        time.sleep(AGAIN_AFTER)
    if out_path:
        open(out_path, "w", encoding="utf-8").write(text)
    import os
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8").write(text)
    for b in bad:
        print("FAIL", b)
    print(f"live_check: {n - len(bad)}/{n} 주소 열림 ({site})")
    return code


def check(site, waited=None):
    """실제 주소의 sitemap 에서 종류마다 골라 열어 본다 → (종료 코드, 보고서 글, 어긴 것, 연 주소 수)"""
    st, body = get(site + "/sitemap.xml")
    if st != 200:
        return 1, f"sitemap.xml HTTP {st}\n", [f"sitemap.xml HTTP {st}"], 1
    locs = re.findall(r"<loc>([^<]+)</loc>", body.decode("utf-8"))
    path = lambda u: urllib.parse.unquote(u[len(site):])
    groups = [(ko, [u for u in locs if path(u).startswith(pre) and len(path(u)) > len(pre)]) for pre, ko in KINDS]
    groups.append(("그 밖", [u for u in locs if not any(path(u).startswith(pre) and len(path(u)) > len(pre) for pre, _ in KINDS)]))
    st, robots = get(site + "/robots.txt")
    blocked = st != 200 or re.search(r"(?mi)^disallow:\s*/\s*$", robots.decode("utf-8", "replace")) is not None
    rows, bad, titles = [], [], {}
    for ko, urls in groups:
        pick = urls if ko == "그 밖" else [urls[0], urls[len(urls) // 2], urls[-1]] if len(urls) >= 3 else urls
        for i, u in enumerate(pick):
            st, html = get(u); h = html.decode("utf-8", "replace")
            title = (re.search(r"<title>([^<]*)</title>", h) or [None, ""])[1]
            canon = (re.search(r'<link rel="canonical" href="([^"]+)"', h) or [None, ""])[1]
            og = (re.search(r'<meta property="og:image" content="([^"]+)"', h) or [None, ""])[1]
            src = "출처: GenRank.com" in re.sub(r"<[^>]+>", "", h) and "주 측정" in h
            noindex = bool(re.search(r'<meta name="robots"[^>]*noindex', h))
            ogst = get(og)[0] if og and i == 0 else None
            why = []
            if st != 200: why.append(f"HTTP {st}")
            if not title: why.append("제목 없음")
            if title in titles: why.append(f"제목이 {titles[title]} 와 같음")
            if urllib.parse.unquote(canon) != urllib.parse.unquote(u): why.append("canonical 이 다른 주소")
            if not src and ko != "그 밖": why.append("출처·측정 주 없음")
            if noindex: why.append("noindex")
            if ogst not in (None, 200): why.append(f"og:image HTTP {ogst}")
            titles.setdefault(title, path(u))
            if why: bad.append(f"{path(u)}: " + ", ".join(why))
            rows.append(f"| {ko} | {len(urls):,} | [{path(u)}]({u}) | {st} | {title.replace('|', '·')} | {'같음' if not why or 'canonical' not in ' '.join(why) else '다름'} | "
                        f"{'열림' if ogst == 200 else '–' if ogst is None else ogst} | {'있음' if src else '–'} |")
    if blocked:
        bad.append("robots.txt 가 막음")
    head = ["# 배포된 주소 열어 보기", "",
            f"`python tests/live_check.py {site}` 가 {datetime.datetime.now(datetime.timezone.utc):%Y-%m-%d %H:%M} UTC 에 배포된 `sitemap.xml` 의 주소 {len(locs):,}개 가운데 "
            f"종류마다 처음·가운데·끝을 실제로 열어 본 결과입니다({len(rows)}개). 배포가 끝날 때마다 GitHub Actions 의 배포 작업이 같은 점검을 돌립니다.", "",
            f"- 결과: **{'모두 열림' if not bad else str(len(bad)) + '건 어김'}** · robots.txt: {'막음' if blocked else '전부 허용, sitemap 안내 있음'}",
            "- 종류별 주소 수: " + " · ".join(f"{ko} {len(urls):,}" for ko, urls in groups), "",
            "| 종류 | 그 종류의 주소 수 | 연 주소 | HTTP | `<title>` | canonical | og:image | 출처·측정 주 |", "|---|---|---|---|---|---|---|---|"]
    if waited is not None:
        head.insert(3, f"- 올린 판이 실제 주소에 보일 때까지 기다린 시간: {waited}초 (sitemap.xml 의 build 표시로 확인)")
    text = "\n".join(head + rows + ([""] + ["어긴 것: " + b for b in bad] if bad else [])) + "\n"
    return (1 if bad else 0), text, bad, len(rows)


def selftest():
    """가짜 서버로 ‘방금 올린 판을 기다리기’를 점검한다. 지난 판: 학원 둘(하나는 새 판에 없음), 새 판: 학원 둘(하나는 지난 판에 없음)."""
    import http.server, threading, subprocess, os
    page = lambda path, title: (f'<!doctype html><title>{title}</title><link rel="canonical" href="{{site}}{path}"><p>출처: GenRank.com · 2026년 12월 27일 주 측정</p>')
    def site_of(build, names):
        files = {"/robots.txt": "User-agent: *\nAllow: /\n", "/": page("/", "첫 화면 " + build)}
        for n in names:
            files[f"/e/{n}/"] = page(f"/e/{n}/", f"{n} {build}")
        files["/sitemap.xml"] = ('<?xml version="1.0" encoding="UTF-8"?>' + f"<!-- build {build} -->" + "<urlset>" +
                                 "".join(f"<url><loc>{{site}}{p}</loc></url>" for p in files if p not in ("/robots.txt", "/sitemap.xml")) + "</urlset>")
        return files
    old, new = site_of("old", ["a", "gone"]), site_of("new", ["a", "fresh"])
    results = []
    def case(name, stale_secs, page_lag, want_rc, want_text):
        """stale_secs: 그동안은 지난 판을 돌려준다. page_lag: sitemap 이 바뀐 뒤에도 이만큼 더 새 판에만 있는 주소가 404."""
        t0 = [None]
        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_GET(self):
                if t0[0] is None: t0[0] = time.time()
                age = time.time() - t0[0]; site = f"http://127.0.0.1:{self.server.server_address[1]}"
                files = old if age < stale_secs else new
                body = files.get(self.path)
                if body is not None and files is new and self.path not in old and age < stale_secs + page_lag:
                    body = None
                self.send_response(200 if body is not None else 404); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers()
                self.wfile.write((body or "").replace("{site}", site).encode("utf-8"))
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
        env = dict(os.environ, LIVE_CHECK_FAST="1"); env.pop("GITHUB_STEP_SUMMARY", None)
        r = subprocess.run([sys.executable, __file__, f"http://127.0.0.1:{srv.server_address[1]}", "--build", "new"], capture_output=True, text=True, env=env)
        srv.shutdown()
        ok = r.returncode == want_rc and want_text in r.stdout
        results.append(ok); print(("통과" if ok else "실패"), name, "—", r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-200:])
    case("1. 지난 판이 3초 남아 있다가 바뀜: 기다렸다가 새 판의 주소만 연다", 3, 0, 0, "3/3 주소 열림")
    case("2. 끝내 새 판이 보이지 않음: 없어진 주소를 열지 않고 멈춘다", 10 ** 6, 0, 1, "실제 주소에 보이지 않음")
    case("3. 새 판의 sitemap 은 보이는데 새 주소가 2초 늦게 열림: 다시 열어 보고 통과", 0, 2, 0, "3/3 주소 열림")
    print(f"live_check --selftest: {sum(results)}/{len(results)} 통과")
    return 0 if all(results) else 1


if __name__ == "__main__":
    import os
    if os.environ.get("LIVE_CHECK_FAST"):          # --selftest 가 스스로를 부를 때: 기다림을 초 단위로 줄인다
        WAIT_EVERY, WAIT_MAX, AGAIN_AFTER = 1, 6, 2
    sys.exit(main())
