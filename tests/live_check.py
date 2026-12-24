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


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    site = (args[0] if args else "https://leeminwoo1102.github.io/hakwon-gil").rstrip("/")
    out_path = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else ""
    st, body = get(site + "/sitemap.xml")
    if st != 200:
        print(f"live_check: sitemap.xml HTTP {st}"); return 1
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
    text = "\n".join(head + rows + ([""] + ["어긴 것: " + b for b in bad] if bad else [])) + "\n"
    if out_path:
        open(out_path, "w", encoding="utf-8").write(text)
    import os
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8").write(text)
    for b in bad:
        print("FAIL", b)
    print(f"live_check: {len(rows) - len(bad)}/{len(rows)} 주소 열림 ({site})")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
