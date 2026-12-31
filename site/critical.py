"""첫 화면에 쓰는 꾸밈 규칙만 고른다 — site/assets/style.css 에서 골라 HTML 머리의 <style> 에 넣는다(base.html).

왜: 첫 화면(/)과 같이 걷기 화면(/go/)은 꾸밈 규칙을 HTML 안에 넣어 요청 한 번으로 그린다. 그런데 규칙 전부를 머리에 두면
본문(한 줄 설명, 학교 찾기)이 HTML 의 3만 번째 글자 뒤로 밀린다. 그래서 머리에는 첫 화면에 보이는 것의 규칙만 두고,
전체 규칙은 같은 HTML 의 맨 끝에 한 번 더 둔다. 전체를 다시 두는 까닭은 규칙의 순서(같은 무게면 뒤에 온 것이 이긴다)를
원본 그대로 지키려는 것이다. 첫 화면이 머리의 규칙만으로도 같은 모양인지는 tests/mobile_check.py 가 화면을 찍어 비교한다.
"""
import re

# 첫 화면에 나오는 것. 화면마다 따로 고른다: 머리의 규칙이 짧을수록 본문(한 줄 설명, 학교 찾기)이 HTML 앞쪽에 온다
#   두 화면 모두: 머리띠, 글과 버튼의 기본 모양
#   첫 화면(/): 한 줄 설명, 학교 찾기, 저장한 학교가 들어갈 자리, 이번 주 길(길바닥 그림 · 아이 · 이름표 · 아래에 붙은 안내판)
#   같이 걷기 화면(/go/): 길 띠와 내 자리, 안내판, 버튼 세 개, 넓은 화면의 무대가 설 자리(.pst)
BOTH = r"nb|vh|lede|src|state|skip|crumbs|fine|band|logo|btn|chip|act|board"
ONLY = {
    "/": r"home|hero|lead|find|saved|back|back-s|trip|cap|scene|sheet|rp(?:-\w+)?|say|verdict|gain|plates|plate|kid|loc|frame",
    "/go/": r"trio|back|back-s|opt|strip|lane|track|road(?!\.mini)|who|tips|pst",
}
IDS = {"/": r"near|saved|locmap", "/go/": r"goRoad|goLane|goPick"}
# 비어 있어도 자리를 차지하는 것: 찾은 목록의 빈 틀(<ul id="hits">)은 여백을 0으로 하는 규칙 하나만 머리에 둔다 (목록의 줄 모양은 찾은 뒤에야 쓰인다)
#   지도 자리(.loc · #locmap)는 넓은 화면에서 학교 찾기 아래에 처음부터 자리를 잡는다(지도는 뒤에 그려진다): 자리의 크기 규칙은 머리에 둔다. 지도 위의 표지와 범례(.mk · .lgd)는 지도가 뜬 뒤의 것이라 머리에 두지 않는다
EXACT = {"/": {".hits", ".why"}, "/go/": set()}      # .why: 넓고 높은 화면에서만 지도 아래에 보이는 문단. 머리에는 ‘감춘다’만 둔다(나타날 때 다른 것을 밀지 않는다: 왼쪽 열의 맨 끝)
# 첫 화면 아래에 있거나 다른 화면에만 있는 것: 위 이름과 함께 쓰였어도(.spotlist .act 처럼) 머리에는 넣지 않는다
BELOW = r"spotlist|filters|next|hots|order|type-wait|walk|todo|quick|regs|hits|key|k|facts|tbl|jump|notice|film|asking|why|lgd|mk|onroad|tosay|quote|pv|pvs|duo|overview|fanbox|fan|side|doc|blocks|reh|feel|whys|day|io|tiles|relief"
BELOW_ONLY = {"/": r"tips|pst", "/go/": r""}
BELOW_IDS = r"example|facts|try|more|again|regions"      # 첫 화면 아래 구역의 이름: #facts .lede 처럼 첫 화면의 이름과 함께 쓰여도 머리에 넣지 않는다
BARE = {page: re.compile(rf"^(:root|\*|html|body|main|a|b|strong|small|p|h1|{more}\[hidden\]|:focus-visible)(?![\w-])") for page, more in (("/", ""), ("/go/", "h2|"))}   # 같이 걷기 화면은 큰 화면에서 ‘걷기 전에’ 소제목까지 보인다
# 처음 그릴 때는 쓰이지 않는 것: 손을 대야 나오는 모양(가리킴·누름·알림이 온 안내판·걷는 아이의 말풍선). 이 규칙들은 HTML 끝의 전체 규칙에 있다
LATER = re.compile(r":hover|:focus(?!-visible)|::-webkit-search-cancel-button|\.board\.(near|hot|off|cross)|\.kid\[data-k|\.kid b|\.told(?![\w-])|\.loc\.(put|off)")   # .told: 물음에 답한 뒤의 그림 · .kid b: 걷기 시작해야 나오는 걸음 수(처음에는 비어 있다) · .loc.put/.off: 지도를 옮기거나 감춘 뒤
LATER_AT = ("@keyframes lay",)      # 답한 뒤에야 쓰는 움직임


def _names(page):
    """(이 화면의 첫 화면에 쓰는 이름, 쓰지 않는 이름)"""
    mine = re.compile(rf"\.({BOTH}|{ONLY[page]})(?![\w-])|#({IDS[page]})(?![\w-])")
    rest = "|".join(v for k, v in ONLY.items() if k != page)
    keep = set(ONLY[page].split("|"))
    rest = "|".join(n for n in rest.split("|") if n not in keep)
    below = BELOW + ("|" + BELOW_ONLY[page] if BELOW_ONLY[page] else "")
    other = re.compile(rf"\.({below}|{rest})(?![\w-])|#({'|'.join([v for k, v in IDS.items() if k != page] + [BELOW_IDS])})(?![\w-])")
    ids = set(IDS[page].split("|"))
    return mine, other, ids


def plain(css):
    """주석과 빈 줄을 뺀다(HTML 안에 넣는 사본만. 따로 받는 style.css 는 주석이 있는 원본 그대로)."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return "\n".join(line.rstrip() for line in css.splitlines() if line.strip()) + "\n"


def blocks(css):
    """맨 바깥 규칙으로 나눈다: [(머리, 몸)] — @media 는 몸 안에 규칙이 또 들어 있다."""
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
            inner = pick(body, page)                # @media 안의 @media 까지
            if inner: keep.append(head + "{\n" + inner + "}")
        elif head.startswith(LATER_AT):
            continue
        elif head.startswith("@") or wanted(head, page):
            keep.append(f"{head}{{{body}}}")
    return "\n".join(keep) + "\n" if keep else ""


def rules_note(css):
    """원본 맨 위의 ‘화면 규칙’ 주석(색, 글꼴, 크기, 여백, 누르는 곳, 쓰지 않는 것). HTML 안의 사본에도 이 주석 하나는 남겨, 소스를 연 사람이 규칙부터 읽게 한다."""
    m = re.match(r"\s*/\*.*?\*/", css, flags=re.S)
    return m.group(0).strip() + "\n" if m else ""


def first_screen(css, page="/"):
    """그 화면의 첫 화면에 쓰는 규칙만, 원본의 순서대로. 맨 위에 ‘화면 규칙’ 주석을 둔다."""
    return rules_note(css) + pick(plain(css), page)


if __name__ == "__main__":
    import pathlib, sys
    src = (pathlib.Path(__file__).parent / "assets/style.css").read_text(encoding="utf-8")
    page = sys.argv[1] if len(sys.argv) > 1 else "/"
    a, b = first_screen(src, page), plain(src)
    print(f"원본 {len(src):,}자 · 주석 뺀 전체 {len(b):,}자 · {page} 의 첫 화면 {len(a):,}자", file=sys.stderr)
    sys.stdout.write(a)
