#!/usr/bin/env python3
"""출처 줄 점검 — GenRank.com에서 온 자료가 나오는 덩어리마다, 바로 그 자리에 출처 줄이 붙어 있는지 본다.

  python tests/source_check.py            (dist/ 의 HTML 을 읽는다. 브라우저 없이 돈다. 어기면 배포하지 않는다)
  python tests/source_check.py --text     (첫 화면을 글 순서대로 찍어 본다: 링크는 [→ 주소] 로)

출처 줄 = ‘출처: GenRank.com · 측정 주 · 그 자료가 나온 GenRank.com 페이지로 가는 링크’ (site/templates/_m.html 의 src).
          질문은 /q/…, 브랜드(학원)는 /e/…, 카테고리(종목)는 /c/…, 지역은 /r/… 로 간다.

보는 것 (하나라도 어기면 종료 코드 1, 결과는 docs/source-report.md)
  첫 화면
    1. ‘이번 주 길’ 문장 안에 그 질문의 /q/ 링크, 그 학원의 /e/ 링크, 측정 주가 함께 있다
    2. 길 그림 덩어리(.trip) 안에 주소까지 적은 출처 줄이 있다 (/q/ 와 /e/)
    3. ‘이 길이라면’ 절의 맨 끝이 출처 줄이다
    4. AI 답 표 바로 다음(문단 하나까지)이 출처 줄이다
    5. 옮겨 적은 AI 답 한 문장 아래에 그 질문의 /q/ 링크와 측정 주가 있다
    6. 발견마다 그 끝이 출처 줄이다(AI 답을 센 발견은 표 아래 출처 줄과 옮겨 적은 답의 출처). 문 앞을 견준 발견에는 카테고리 /c/ 링크가 종목 수만큼 있다
    6-1. ‘가장 적게 돌아가는 길’ 문단 바로 다음이 출처 줄이고, 그 학원의 /q/ 와 /e/ 링크가 있다 (그 주에 그런 길이 있을 때)
    7. ‘다음 측정’ 절은 숫자 문단 바로 다음이 출처 줄이다
    8. 지역 절에 /r 링크가 있는 출처 줄이 있다
    9. 출처 줄이 위 덩어리 수만큼(모두 있는 주에는 12개) 있다
  화면 종류마다 3장씩 (학원 /e/ · 질문 /q/ · 종목 /c/ · 지역 /r/ · 학교 /s/)과 목록·방법·자리 화면
   10. 출처 줄이 있고, 그 화면의 자료가 나온 바로 그 페이지로 간다 (학원 화면이면 그 학원의 /e/, 질문 화면이면 그 질문의 /q/ …)
  모든 화면에서 본 것
   11. GenRank.com 링크는 정해진 꼴뿐이고(/ko-kr, /q/…, /e/…, /c/…, /r, /r/…) rel="noopener" 가 있다
   12. 출처 줄의 측정 주는 저장해 둔 주(work/snapshot.json)다
"""
import datetime, json, pathlib, re, sys, urllib.parse
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
GR = "https://www.genrank.com/ko-kr"
API_DOC = "https://www.genrank.com/data/api"
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
SHAPE = re.compile(r"^(?:|/q/[a-z0-9-]+|/e/[^/?#]+|/c/[a-z0-9-]+(?:/r/[a-z0-9-]+)?|/r|/r/[a-z0-9-]+|/q|/c)$")


class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.a, self.parent, self.kids = tag, dict(attrs), parent, []

    @property
    def cls(self): return (self.a.get("class") or "").split()

    def text(self):
        return "".join(k if isinstance(k, str) else k.text() for k in self.kids)

    def els(self): return [k for k in self.kids if isinstance(k, Node)]

    def walk(self):
        for k in self.els():
            yield k
            yield from k.walk()

    def find(self, pred): return [n for n in self.walk() if pred(n)]

    def next(self):
        sib = self.parent.els()
        i = sib.index(self)
        return sib[i + 1] if i + 1 < len(sib) else None

    def links(self):
        return [n.a.get("href", "") for n in ([self] if self.tag == "a" else []) + self.find(lambda n: n.tag == "a")]


class Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = self.at = Node("#", [], None)

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs, self.at)
        self.at.kids.append(n)
        if tag not in VOID: self.at = n

    def handle_startendtag(self, tag, attrs):
        self.at.kids.append(Node(tag, attrs, self.at))

    def handle_endtag(self, tag):
        n = self.at
        while n is not self.root and n.tag != tag: n = n.parent
        if n is not self.root: self.at = n.parent

    def handle_data(self, d):
        self.at.kids.append(d)


def parse(path):
    t = Tree()
    t.feed(path.read_text(encoding="utf-8"))
    main = t.root.find(lambda n: n.tag == "main")
    return main[0] if main else t.root


def gr_paths(node):
    """그 덩어리 안에서 GenRank.com 으로 가는 링크의 경로들 (/q/…, /e/…)"""
    return [h[len(GR):] for h in node.links() if h.startswith(GR)]


def is_src(n):
    """출처 줄인가: ‘출처:’ 로 시작하고 GenRank.com 링크가 있다"""
    return n is not None and ("src" in n.cls or "from" in n.cls or n.tag == "figcaption") and "출처:" in n.text() and any(h.startswith(GR) for h in n.links())


def week_label(week):
    d = datetime.date.fromisoformat(week)
    return f"{d.year}년 {d.month}월 {d.day}일 주"


def as_text(node, out=None):
    """심사하는 쪽이 읽는 순서 그대로: 글과, 링크가 가는 곳"""
    out = [] if out is None else out
    for k in node.kids:
        if isinstance(k, str):
            if k.strip(): out.append(re.sub(r"\s+", " ", k))
        elif k.tag in ("script", "style", "svg", "template", "noscript"):
            continue
        else:
            if k.tag in ("p", "div", "section", "h1", "h2", "h3", "li", "figure", "figcaption", "table", "tr", "details", "summary", "form", "br"): out.append("\n")
            if k.tag == "a" and k.a.get("href", "").startswith(GR): out.append("[→ genrank.com/ko-kr" + urllib.parse.unquote(k.a["href"][len(GR):]) + "] ")
            as_text(k, out)
    return out


def main():
    week = json.load(open(ROOT / "work/snapshot.json", encoding="utf-8"))["week"]
    label = week_label(week) + " 측정"
    iso = f"{week} 주 측정"
    home = parse(DIST / "index.html")
    if "--text" in sys.argv:
        print(re.sub(r"\n\s*\n+", "\n", "".join(as_text(home))))
        return 0
    rows, bad = [], 0

    def check(name, ok, seen=""):
        nonlocal bad
        bad += not ok
        rows.append((name, bool(ok), seen))

    one = lambda pred: (home.find(pred) or [None])[0]
    has = lambda paths, kind: any(p.startswith(kind) for p in paths)

    # ── 첫 화면
    cap = one(lambda n: "cap" in n.cls)
    expect = 2                                    # 다음 측정, 지역: 어느 주에나 있다 (발견은 아래에서 하나씩 센다)
    if cap is None:
        check("1. ‘이번 주 길’ 문장", True, "이번 주에는 본보기 길이 없어 문장과 그림을 그리지 않음")
    else:
        expect += 3
        ps = gr_paths(cap)
        check("1. ‘이번 주 길’ 문장 안에 질문·브랜드 링크와 측정 주", has(ps, "/q/") and has(ps, "/e/") and label in cap.text() and "출처:" in cap.text(),
              " ".join(urllib.parse.unquote(p) for p in ps))
        trip = one(lambda n: "trip" in n.cls)
        full = [n for n in trip.els() if n.tag == "p" and is_src(n)]
        check("2. 길 그림 아래 주소까지 적은 출처 줄", bool(full) and has(gr_paths(full[0]), "/q/") and has(gr_paths(full[0]), "/e/") and "genrank.com/ko-kr/q/" in full[0].text(),
              full[0].text()[:90] if full else "없음")
        ex = one(lambda n: n.a.get("id") == "example")
        last = ex.els()[-1] if ex else None
        check("3. ‘이 길이라면’ 절의 끝이 출처 줄", is_src(last) and has(gr_paths(last), "/e/"), last.text()[:90] if last else "없음")
    facts = one(lambda n: n.a.get("id") == "facts")
    tbl = one(lambda n: n.tag == "table" and "said" in n.cls)
    if tbl is None:
        check("4. AI 답 표 다음이 출처 줄", True, "이번 주에는 답 글을 센 값이 없어 표를 그리지 않음")
    else:
        expect += 1
        nx = tbl.next()
        if nx is not None and nx.tag == "p" and not is_src(nx): nx = nx.next()      # 표를 푸는 문단 하나까지는 사이에 둔다
        check("4. AI 답 표 다음(문단 하나까지)이 출처 줄", is_src(nx) and has(gr_paths(nx), "/r") and label in nx.text(), nx.text()[:90] if nx else "없음")
        qt = one(lambda n: n.tag == "figure" and "quote" in n.cls)
        if qt is not None:
            expect += 1
            fc = (qt.find(lambda n: n.tag == "figcaption") or [None])[0]
            check("5. 옮겨 적은 AI 답 아래 그 질문의 링크와 측정 주", is_src(fc) and has(gr_paths(fc), "/q/") and label in fc.text(), fc.text()[:90] if fc else "없음")
    ol = (facts.find(lambda n: n.tag == "ol" and "facts" in n.cls) or [None])[0]
    items = [k for k in (ol.els() if ol else []) if k.tag == "li"]
    leafs = {p.name for p in (DIST / "c").iterdir() if p.is_dir()}
    ends, cats = [], []
    for li in items:
        last = li.els()[-1] if li.els() else None
        if last is not None and last.tag == "figure":                 # 옮겨 적은 AI 답: 출처는 그 아래 글(figcaption), 위 5번에서 센다
            last = (last.find(lambda n: n.tag == "figcaption") or [None])[0]
        else:
            expect += 1
        ends.append(is_src(last) and label in last.text())
        cats += [p for p in (gr_paths(last) if last is not None else []) if p.startswith("/c/")]
    check("6. 발견마다 끝이 출처 줄, 문 앞 발견에 카테고리 링크가 종목 수만큼", bool(items) and all(ends) and {c[3:] for c in cats} == leafs,
          f"발견 {len(items)}개 · 끝이 출처 줄인 것 {sum(ends)}개 · 카테고리 링크 {len(cats)}개 / 종목 {len(leafs)}개")
    case = next((n for li in items for n in li.els() if n.tag == "p" and "가장 적게 돌아가는 길" in n.text()), None)
    if case is None:
        check("6-1. ‘가장 적게 돌아가는 길’ 다음이 출처 줄", True, "이번 주에는 그런 길이 없어 적지 않음")
    else:
        nx = case.next(); to = [urllib.parse.unquote(h) for h in case.links() if "/e/" in h]
        ps = [urllib.parse.unquote(p) for p in (gr_paths(nx) if nx is not None else [])]
        slug = to[0].split("/e/")[1].split("/")[0] if to else ""
        check("6-1. ‘가장 적게 돌아가는 길’ 다음이 출처 줄, 그 학원의 질문·브랜드 링크", is_src(nx) and has(ps, "/q/") and bool(slug) and any(p.startswith("/e/") for p in ps)
              and (DIST / "e" / slug / "index.html").exists(), " ".join(p for p in ps if p[:3] in ("/q/", "/e/")) + f" · 이 사이트의 /e/{slug}/")
    why = one(lambda n: n.tag == "p" and "why" in n.cls)      # 넓은 화면에서 길 그림 옆에 보이는 문단(AI 답 가운데 건너는 곳을 말한 답 수)
    if why is not None:
        expect += 1
        check("1-1. 길 그림 옆 문단 안에 출처와 측정 주", "출처:" in why.text() and has(gr_paths(why), "/r") and label in why.text(), why.text()[-70:])
    again = one(lambda n: n.a.get("id") == "again")
    p1 = next((n for n in again.els() if n.tag == "p"), None)
    check("7. ‘다음 측정’ 절: 숫자 문단 다음이 출처 줄", is_src(p1.next()) and label in p1.next().text(), p1.next().text()[:90] if p1 and p1.next() else "없음")
    regs = one(lambda n: n.tag == "section" and any("지역에서 고르기" in h.text() for h in n.els() if h.tag == "h2"))
    rs = [n for n in (regs.els() if regs else []) if is_src(n)]
    check("8. 지역 절의 출처 줄", bool(rs) and "/r" in gr_paths(rs[0]), rs[0].text()[:90] if rs else "없음")
    n_src = len(home.find(lambda n: is_src(n) and not any(is_src(k) for k in n.walk())))
    check(f"9. 첫 화면의 출처 줄 {expect}개 이상", n_src >= expect, f"{n_src}개")

    # ── 화면 종류마다 3장씩: 그 화면의 자료가 나온 바로 그 페이지로 가는가
    def pages(kind, n=3):
        d = DIST / kind
        subs = sorted(p for p in d.iterdir() if p.is_dir() and (p / "index.html").exists())
        return [subs[i * (len(subs) - 1) // max(1, n - 1)] for i in range(min(n, len(subs)))] if subs else []

    seen = 0
    for kind, want in (("e", lambda slug: "/e/" + slug), ("q", lambda slug: "/q/" + slug), ("c", lambda slug: "/c/" + slug), ("r", lambda slug: "/r/" + slug), ("s", None)):
        for d in pages(kind):
            m = parse(d / "index.html")
            srcs = m.find(is_src)
            paths = [urllib.parse.unquote(p) for s in srcs for p in gr_paths(s)] + [urllib.parse.unquote(p) for p in gr_paths(m)]
            ok = bool(srcs) and (want(d.name) in paths if want else any(p.startswith("/e/") for p in paths))
            ok = ok and any(label in s.text() or iso in s.text() for s in srcs + m.find(lambda n: n.tag in ("li", "p", "td", "small") and iso in n.text()))
            seen += 1
            check(f"10. /{kind}/{d.name[:28]}/", ok, f"출처 줄 {len(srcs)}개 · {'그 화면의 페이지 링크 있음' if ok else '링크가 맞지 않음'}")
    for path in ("r", "q", "c", "about", "spots"):
        f = DIST / path / "index.html"
        if not f.exists(): continue
        m = parse(f)
        srcs = m.find(is_src)
        seen += 1
        check(f"10. /{path}/", bool(srcs) and any(len(p) > 1 for s in srcs for p in gr_paths(s)), f"출처 줄 {len(srcs)}개")

    # ── 모든 화면: 링크 꼴과 측정 주 (첫 화면 + 위에서 연 화면들 + 종류마다 40장 더)
    files = [DIST / "index.html"] + [p / "index.html" for k in "eqcrs" for p in pages(k, 40)] + [DIST / p / "index.html" for p in ("r", "q", "c", "about", "spots", "go") if (DIST / p / "index.html").exists()]
    odd, norel, stale, links = [], 0, 0, 0
    for f in dict.fromkeys(files):
        html = f.read_text(encoding="utf-8")
        for tag in re.findall(r'<a\b[^>]*href="https://www\.genrank\.com[^"]*"[^>]*>', html):
            links += 1
            href = re.search(r'href="([^"]*)"', tag).group(1)
            path = href[len(GR):] if href.startswith(GR) else None
            if href == API_DOC: continue                      # 계산 방법 화면의 ‘GenRank.com API v2’ 안내 링크
            if path is None or not SHAPE.match(path): odd.append(href)
            if 'rel="noopener"' not in tag: norel += 1
        for s in re.findall(r"출처: <a [^>]*>GenRank\.com</a> · ([^·<]+?) 측정", html):
            if s.strip() != week_label(week): stale += 1
    check("11. GenRank.com 링크는 정해진 꼴이고 rel=noopener", not odd and not norel, f"화면 {len(dict.fromkeys(files))}장의 링크 {links:,}개 · 다른 꼴 {len(odd)}개{(' ' + odd[0]) if odd else ''} · rel 없음 {norel}개")
    check("12. 출처 줄의 측정 주가 저장한 주와 같음", stale == 0, f"{week_label(week)} · 다른 주 {stale}개")

    out = [f"# 출처 줄 점검 ({week} 주 측정)", "", "`python tests/source_check.py` 가 만든다. GenRank.com에서 온 자료가 나오는 덩어리마다 바로 그 자리에 ‘출처: GenRank.com · 측정 주 · 그 페이지 링크’가 있는지 본다.", "",
           "| 본 것 | 결과 | 화면에서 읽은 것 |", "|---|---|---|"]
    for name, ok, seen_ in rows:
        out.append(f"| {name} | {'통과' if ok else '**어김**'} | {seen_.replace('|', '/')} |")
    out += ["", f"모두 {len(rows)}가지 · 어김 {bad}가지"]
    (ROOT / "docs/source-report.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    for name, ok, seen_ in rows:
        print(("  " if ok else "!!"), name, "—", seen_)
    print(f"source_check: {len(rows)}가지 · 어김 {bad}가지")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
