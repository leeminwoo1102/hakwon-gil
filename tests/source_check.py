#!/usr/bin/env python3
"""출처 점검: GenRank.com 자료마다 바로 아래에 출처 줄이 있는지 확인합니다.

  python tests/source_check.py            (dist/의 HTML을 읽음. 브라우저 없이 실행. 어긋나면 배포하지 않음)
  python tests/source_check.py --text     (첫 화면을 글 순서대로 출력. 링크는 [→ 주소]로 표시)

출처 줄 = ‘출처: GenRank.com · 측정 주 · 해당 GenRank.com 페이지 링크’ (site/templates/_m.html의 src).
          질문은 /q/…, 브랜드(학원)는 /e/…, 카테고리(과목)는 /c/…, 지역은 /r/…로 연결합니다.

확인하는 것 (하나라도 어긋나면 종료 코드 1, 결과는 docs/source-report.md)
  첫 화면
    1. 예시 문장 안에 질문 /q/ 링크, 학원 /e/ 링크, 측정 주가 함께 있음
    2. 경로 비교(.trip)의 첫 문단 끝에 출처 줄이 있고, 질문 /q/, 브랜드 /e/, 카테고리 /c/ 페이지와 측정 주가 모두 있음
    2-1. ‘AI의 추천이 안전경로가 되기까지’의 네 단계마다 어디에서 온 데이터인지 적혀 있음(GenRank.com API, 공공데이터, 직접 계산). 첫 단계에는 질문 /q/ 링크와 측정 주
    3. ‘이 학원에 보내기로 했다면’의 맨 끝이 출처 줄
    4. AI 답변 표 바로 다음(문단 하나 이내)이 출처 줄
    5. 인용한 AI 답변 아래에 질문 /q/ 링크와 측정 주가 있음
    6. 데이터로 확인한 사실 바로 다음이 출처 줄이고, 카테고리 /c/ 링크가 과목 수만큼 있음
    6-1. ‘왜 안전경로로 보내야 할까요?’의 항목마다 글의 맨 끝이 출처 줄(외부 통계는 기관, 기간, 기사 주소)
    7. ‘다음 측정 결과’의 숫자 문단 바로 다음이 출처 줄
    8. ‘지역으로 찾기’에 /r 링크가 있는 출처 줄이 있음
    9. 출처 줄의 수가 위 항목과 같음(모든 항목이 있는 주에는 8개)
  페이지 종류마다 3장씩(학원 /e/, 질문 /q/, 과목 /c/, 지역 /r/, 학교 /s/)과 목록, 계산 방법, 위험 지점 화면
   10. 출처 줄이 있고, 그 자료가 나온 바로 그 페이지로 연결(학원 페이지는 그 학원의 /e/, 질문 페이지는 그 질문의 /q/ …)
  확인한 모든 화면
   11. GenRank.com 링크는 정해진 형식뿐이고(/ko-kr, /q/…, /e/…, /c/…, /r, /r/…) rel="noopener"가 있음
   12. 출처 줄의 측정 주가 저장한 주(work/snapshot.json)와 같음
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
    """그 구획 안에서 GenRank.com 으로 가는 링크의 경로들 (/q/…, /e/…)"""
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
    expect = 3                                    # 데이터 구역, 다음 측정, 지역: 항상 있음
    if cap is None:
        check("1. 예시 문장", True, "이번 주에는 본보기 길이 없어 문장과 그림을 그리지 않음")
    else:
        expect += 3
        ps = gr_paths(cap)
        check("1. 예시 문장 안에 질문·브랜드 링크와 측정 주", has(ps, "/q/") and has(ps, "/e/") and label in cap.text() and "출처:" in cap.text(),
              " ".join(urllib.parse.unquote(p) for p in ps))
        full = cap.find(lambda n: "src" in n.cls)
        check("2. 경로 비교의 첫 문단 끝이 출처 줄(질문, 브랜드, 카테고리 페이지와 측정 주)", bool(full) and full[-1] is cap.els()[-1] and all(has(gr_paths(full[-1]), k) for k in ("/q/", "/e/", "/c/")) and label in full[-1].text(),
              re.sub(r"\s+", " ", full[-1].text())[:90] if full else "없음")
        how = one(lambda n: n.a.get("id") == "how")
        if how is not None:
            steps = how.find(lambda n: n.tag == "li" and "data-s" in n.a); by = [(li.find(lambda n: "by" in n.cls) or [None])[0] for li in steps]
            check("2-1. ‘AI의 추천이 안전경로가 되기까지’의 단계마다 데이터의 출처", len(steps) == 4 and all(by) and "GenRank.com API" in by[0].text() and "공공데이터" in by[1].text() and all("직접 계산" in b.text() for b in by[2:])
                  and has(gr_paths(steps[0]), "/q/") and label in steps[0].text(), " / ".join(b.text() if b else "없음" for b in by))
        ex = one(lambda n: n.a.get("id") == "example")
        last = ex.els()[-1] if ex else None
        check("3. ‘이 학원에 보내기로 했다면’의 끝이 출처 줄", is_src(last) and has(gr_paths(last), "/e/"), last.text()[:90] if last else "없음")
    facts = one(lambda n: n.a.get("id") == "facts")
    tbl = one(lambda n: n.tag == "table" and "said" in n.cls)
    if tbl is None:
        check("4. AI 답변 표 다음이 출처 줄", True, "이번 주에는 AI 답변 집계가 없어 표를 표시하지 않음")
    else:
        expect += 1
        nx = tbl.next()
        if nx is not None and nx.tag == "p" and not is_src(nx): nx = nx.next()      # 표를 설명하는 문단은 하나까지 허용
        check("4. AI 답변 표 다음(문단 하나 이내)이 출처 줄", is_src(nx) and has(gr_paths(nx), "/r") and label in nx.text(), nx.text()[:90] if nx else "없음")
        qt = one(lambda n: n.tag == "figure" and "quote" in n.cls)
        if qt is not None:
            expect += 1
            fc = (qt.find(lambda n: n.tag == "figcaption") or [None])[0]
            check("5. 인용한 AI 답변 아래에 질문 링크와 측정 주", is_src(fc) and has(gr_paths(fc), "/q/") and label in fc.text(), fc.text()[:90] if fc else "없음")
    ol = one(lambda n: n.tag == "ol" and "facts" in n.cls)
    after = ol.next() if ol else None
    cats = [p for p in (gr_paths(after) if after else []) if p.startswith("/c/")]
    leafs = {p.name for p in (DIST / "c").iterdir() if p.is_dir()}
    check("6. 데이터로 확인한 사실 다음이 출처 줄, 카테고리 링크가 과목 수만큼", is_src(after) and {c[3:] for c in cats} == leafs and label in after.text(), f"카테고리 링크 {len(cats)}개 / 과목 {len(leafs)}개")
    whys = [li.els()[0].els()[-1] for li in (facts.find(lambda n: n.tag == "ol" and "whys" in n.cls) or [None])[0].els() if li.els() and li.els()[0].els()]      # 항목마다 왼쪽이 글, 오른쪽이 그림
    check("6-1. ‘왜 안전경로로 보내야 할까요?’의 항목마다 끝이 출처 줄", len(whys) >= 2 and all("src" in p.cls and p.find(lambda n: n.tag == "a" and n.a.get("href", "").startswith("https://")) for p in whys), " / ".join(p.text()[:44] for p in whys))
    why = one(lambda n: n.tag == "p" and "why" in n.cls)      # 넓은 화면에서 경로 그림 옆에 보이는 문단(횡단보도나 신호등을 언급한 AI 답변 수)
    if why is not None:
        expect += 1
        check("1-1. 경로 그림 옆 문단 안에 출처와 측정 주", "출처:" in why.text() and has(gr_paths(why), "/r") and label in why.text(), why.text()[-70:])
    again = one(lambda n: n.a.get("id") == "again")
    p1 = next((n for n in again.walk() if n.tag == "p"), None)      # 넓은 화면에서는 글 묶음(.a-text) 안에 있음: 구역의 첫 문단
    check("7. ‘다음 측정 결과’의 숫자 문단 다음이 출처 줄", is_src(p1.next()) and label in p1.next().text(), p1.next().text()[:90] if p1 and p1.next() else "없음")
    regs = one(lambda n: n.tag == "section" and any("지역으로 찾기" in h.text() for h in n.walk() if h.tag == "h2"))
    rs = [n for n in (regs.walk() if regs else []) if n.tag == "p" and is_src(n)]      # 넓은 화면에서는 글 묶음(.r-text) 안에 있음
    check("8. ‘지역으로 찾기’의 출처 줄", bool(rs) and "/r" in gr_paths(rs[0]), rs[0].text()[:90] if rs else "없음")
    n_src = len(home.find(lambda n: is_src(n) and not any(is_src(k) for k in n.walk())))
    check(f"9. 첫 화면의 출처 줄 {expect}개 이상", n_src >= expect, f"{n_src}개")

    # ── 화면 종류마다 3장씩: 그 화면의 데이터가 나온 GenRank.com 페이지로 연결되는지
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

    # ── 모든 화면: 링크 형식과 측정 주(첫 화면 + 위에서 연 화면 + 종류마다 40장 추가)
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
    check("11. GenRank.com 링크는 정해진 형식이고 rel=noopener", not odd and not norel, f"화면 {len(dict.fromkeys(files))}장의 링크 {links:,}개 · 다른 꼴 {len(odd)}개{(' ' + odd[0]) if odd else ''} · rel 없음 {norel}개")
    check("12. 출처 줄의 측정 주가 저장한 주와 같음", stale == 0, f"{week_label(week)} · 다른 주 {stale}개")

    out = [f"# 출처 점검 ({week} 주 측정)", "", "`python tests/source_check.py`를 실행한 결과입니다. GenRank.com 자료마다 바로 아래에 ‘출처: GenRank.com · 측정 주 · 해당 페이지 링크’가 있는지 확인합니다.", "",
           "| 확인한 항목 | 결과 | 화면에서 읽은 값 |", "|---|---|---|"]
    for name, ok, seen_ in rows:
        out.append(f"| {name} | {'통과' if ok else '**실패**'} | {seen_.replace('|', '/')} |")
    out += ["", f"전체 {len(rows)}개 항목 · 실패 {bad}개"]
    (ROOT / "docs/source-report.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    for name, ok, seen_ in rows:
        print(("  " if ok else "!!"), name, "—", seen_)
    print(f"source_check: 전체 {len(rows)}개 항목 · 실패 {bad}개")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
