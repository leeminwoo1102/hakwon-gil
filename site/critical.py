"""첫 화면에 필요한 스타일만 골라 HTML의 <head>에 넣습니다(site/assets/style.css에서 골라 base.html에서 사용).

첫 화면(/)과 아이와 함께 걷기 화면(/go/)은 스타일을 HTML 안에 넣어 요청 한 번으로 표시합니다. 그런데 스타일 전체를 <head>에 넣으면
본문(서비스 설명, 학교 검색)이 HTML의 3만 번째 글자 뒤로 밀립니다. 그래서 <head>에는 첫 화면에 보이는 요소의 스타일만 넣고,
전체 스타일은 같은 HTML의 맨 끝에 한 번 더 넣습니다. 우선순위가 같은 규칙은 나중에 나온 것이 적용되므로, 원본의 순서를 지키기 위해
전체를 다시 넣습니다. <head>의 스타일만으로도 첫 화면이 똑같이 보이는지는 tests/mobile_check.py가 화면을 촬영해 비교합니다.
"""
import re

# 첫 화면에 나오는 요소를 화면별로 선택: <head>의 스타일이 짧을수록 본문(서비스 설명, 학교 검색)이 HTML 앞부분에 나옴
#   두 화면 공통: 헤더, 글과 버튼의 기본 모양
#   첫 화면(/): 서비스 설명, 학교 검색, 저장한 학교를 표시할 자리, 예시 경로(그림, 아이, 표지판, 아래에 고정된 안내판)
#   아이와 함께 걷기 화면(/go/): 경로 막대와 현재 위치, 안내판, 버튼 3개, 넓은 화면의 지도 자리(.pst)
BOTH = r"nb|vh|lede|src|state|skip|crumbs|fine|band|logo|btn|chip|act|board"
ONLY = {
    "/": r"home|hero|lead|find|saved|back|back-s|trip|cap|scene|sheet|rp(?:-\w+)?|say|verdict|gain|plates|plate|kid|loc|frame",
    "/go/": r"trio|back|back-s|opt|strip|lane|track|road(?!\.mini)|who|tips|pst",
}
IDS = {"/": r"near|saved|locmap", "/go/": r"goRoad|goLane|goPick"}
# 비어 있어도 자리를 차지하는 요소: 검색 결과 목록(<ul id="hits">)은 여백을 0으로 하는 규칙 하나만 <head>에 포함(목록의 모양은 검색한 뒤에 필요)
#   지도 자리(.loc, #locmap)는 넓은 화면에서 학교 검색 아래에 처음부터 확보하므로 크기 규칙을 <head>에 포함. 지도 위의 표지판과 범례(.mk, .lgd)는 지도가 준비된 뒤에 나오므로 제외
EXACT = {"/": {".hits", ".why"}, "/go/": set()}      # .why: 넓은 화면에서만 지도 아래에 보이는 문단. <head>에는 숨기는 규칙만 포함(왼쪽 열의 맨 끝이라 나타나도 다른 요소를 밀지 않음)
# 첫 화면 아래에 있거나 다른 화면에만 있는 요소: 위 이름과 함께 쓰였어도(.spotlist .act 등) <head>에 넣지 않음
BELOW = r"spotlist|filters|next|hots|order|type-wait|walk|todo|quick|regs|hits|key|k|facts|tbl|jump|notice|film|asking|why|lgd|mk|onroad|tosay|quote|pv|pvs|duo|overview|fanbox|fan|side|doc|blocks|reh|feel|whys|day|io|tiles|relief"
BELOW_ONLY = {"/": r"tips|pst", "/go/": r""}
BELOW_IDS = r"example|facts|try|more|again|regions"      # 첫 화면 아래 구역의 이름: #facts .lede처럼 첫 화면의 이름과 함께 쓰여도 <head>에 넣지 않음
BARE = {page: re.compile(rf"^(:root|\*|html|body|main|a|b|strong|small|p|h1|{more}\[hidden\]|:focus-visible)(?![\w-])") for page, more in (("/", ""), ("/go/", "h2|"))}   # 아이와 함께 걷기 화면은 큰 화면에서 ‘사용 방법’ 소제목까지 보임
# 처음 표시할 때 필요 없는 것: 조작한 뒤에 나오는 모양(가리킴, 누름, 알림이 온 안내판, 아이 옆의 표시). 이 규칙은 HTML 끝의 전체 스타일에 있음
LATER = re.compile(r":hover|:focus(?!-visible)|::-webkit-search-cancel-button|\.board\.(near|hot|off|cross)|\.kid\[data-k|\.kid b|\.told(?![\w-])|\.loc\.(put|off)")   # .told: 길을 고른 뒤의 그림, .kid b: 걷기 시작한 뒤의 걸음 수(처음에는 비어 있음), .loc.put/.off: 지도를 옮기거나 숨긴 뒤
LATER_AT = ("@keyframes lay",)      # 길을 고른 뒤에만 사용하는 애니메이션


def _names(page):
    """(이 화면의 첫 화면에 필요한 이름, 필요 없는 이름)을 돌려줍니다."""
    mine = re.compile(rf"\.({BOTH}|{ONLY[page]})(?![\w-])|#({IDS[page]})(?![\w-])")
    rest = "|".join(v for k, v in ONLY.items() if k != page)
    keep = set(ONLY[page].split("|"))
    rest = "|".join(n for n in rest.split("|") if n not in keep)
    below = BELOW + ("|" + BELOW_ONLY[page] if BELOW_ONLY[page] else "")
    other = re.compile(rf"\.({below}|{rest})(?![\w-])|#({'|'.join([v for k, v in IDS.items() if k != page] + [BELOW_IDS])})(?![\w-])")
    ids = set(IDS[page].split("|"))
    return mine, other, ids


def plain(css):
    """주석과 빈 줄을 제거합니다(HTML 안에 넣는 사본에만 적용. 따로 받는 style.css에는 주석이 그대로 있음)."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return "\n".join(line.rstrip() for line in css.splitlines() if line.strip()) + "\n"


def blocks(css):
    """가장 바깥 규칙으로 나눕니다: [(선택자, 내용)]. @media는 내용 안에 규칙이 또 들어 있습니다."""
    out, depth, start, head = [], 0, 0, None
    for i, c in enumerate(css):
        if c == "{":
            if depth == 0: head, body0 = css[start:i].strip(), i + 1
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0: out.append((head, css[body0:i])); start = i + 1
    return out


def wanted(selector, page="/"):
    mine, other, ids = _names(page)
    def foreign(part):
        return any(m.group(1) or (m.group(2) not in ids) for m in other.finditer(part))
    if selector.strip() in EXACT[page]: return True
    return any((BARE[page].search(s.strip()) or mine.search(s)) and not LATER.search(s) and not foreign(s) for s in selector.split(","))


def pick(css, page="/"):
    keep = []
    for head, body in blocks(css):
        if head.startswith("@media"):
            if "print" in head: continue
            inner = pick(body, page)                # @media 안의 @media까지 처리
            if inner: keep.append(head + "{\n" + inner + "}")
        elif head.startswith(LATER_AT):
            continue
        elif head.startswith("@") or wanted(head, page):
            keep.append(f"{head}{{{body}}}")
    return "\n".join(keep) + "\n" if keep else ""


def rules_note(css):
    """원본 맨 위의 스타일 설명 주석(색, 글꼴, 크기, 여백, 누르는 요소, 사용하지 않는 것). HTML 안의 사본에도 남겨 소스를 볼 때 먼저 읽을 수 있게 합니다."""
    m = re.match(r"\s*/\*.*?\*/", css, flags=re.S)
    return m.group(0).strip() + "\n" if m else ""


def first_screen(css, page="/"):
    """해당 화면의 첫 화면에 필요한 규칙만 원본 순서대로 돌려줍니다. 맨 위에 스타일 설명 주석을 넣습니다."""
    return rules_note(css) + pick(plain(css), page)


if __name__ == "__main__":
    import pathlib, sys
    src = (pathlib.Path(__file__).parent / "assets/style.css").read_text(encoding="utf-8")
    page = sys.argv[1] if len(sys.argv) > 1 else "/"
    a, b = first_screen(src, page), plain(src)
    print(f"원본 {len(src):,}자 · 주석 뺀 전체 {len(b):,}자 · {page} 의 첫 화면 {len(a):,}자", file=sys.stderr)
    sys.stdout.write(a)
