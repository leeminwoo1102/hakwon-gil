"""첫 화면에 쓰는 꾸밈 규칙만 고른다 — site/assets/style.css 에서 골라 HTML 머리의 <style> 에 넣는다(base.html).

왜: 첫 화면(/)과 같이 걷기 화면(/go/)은 꾸밈 규칙을 HTML 안에 넣어 요청 한 번으로 그린다. 그런데 규칙 전부를 머리에 두면
본문(한 줄 설명, 학교 찾기)이 HTML 의 3만 번째 글자 뒤로 밀린다. 그래서 머리에는 첫 화면에 보이는 것의 규칙만 두고,
전체 규칙은 같은 HTML 의 맨 끝에 한 번 더 둔다. 전체를 다시 두는 까닭은 규칙의 순서(같은 무게면 뒤에 온 것이 이긴다)를
원본 그대로 지키려는 것이다. 첫 화면이 머리의 규칙만으로도 같은 모양인지는 tests/mobile_check.py 가 화면을 찍어 견준다.
"""
import re

# 첫 화면에 나오는 것: 머리띠, 한 줄 설명, 학교 찾기와 찾은 목록, 저장한 학교, 미리 걸어 보기(글판·띠), 대표 그림, 같이 걷기 화면
NAMED = re.compile(
    r"\.(home|hero|side|nb|lede|src|state|skip|crumbs|fine|band|logo|btn|chip|act|trio|find|hits|quick|regs|hook|saved|back|back-s"
    r"|again|shot|opt|strip|lane|track|road(?!\.mini)|board|try|who)(?![\w-])"
    r"|#(near|saved|goRoad|goLane|goPick)(?![\w-])")
BARE = re.compile(r"^(:root|\*|html|body|main|a|b|strong|small|p|h1|\[hidden\]|:focus-visible)(?![\w-])")
# 처음 그릴 때는 쓰이지 않는 것: 손을 대야 나오는 모양(가리킴·누름·찾은 목록·알림이 온 글판)과 첫 화면 아래 구역. 이 규칙들은 HTML 끝의 전체 규칙에 있다
LATER = re.compile(r":hover|:focus(?!-visible)|::-webkit-search-cancel-button|\.board\.(near|hot|off)|section:not\(\.hero\)|\.mapbox|\.walk>")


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


def wanted(selector):
    return any((BARE.search(s.strip()) or NAMED.search(s)) and not LATER.search(s) for s in selector.split(","))


def pick(css):
    keep = []
    for head, body in blocks(css):
        if head.startswith("@media"):
            if "print" in head: continue
            inner = pick(body)                      # @media 안의 @media 까지
            if inner: keep.append(head + "{\n" + inner + "}")
        elif head.startswith("@") or wanted(head):
            keep.append(f"{head}{{{body}}}")
    return "\n".join(keep) + "\n" if keep else ""


def rules_note(css):
    """원본 맨 위의 ‘화면 규칙’ 주석(색, 글꼴, 크기, 여백, 누르는 곳, 쓰지 않는 것). HTML 안의 사본에도 이 주석 하나는 남겨, 소스를 연 사람이 규칙부터 읽게 한다."""
    m = re.match(r"\s*/\*.*?\*/", css, flags=re.S)
    return m.group(0).strip() + "\n" if m else ""


def first_screen(css):
    """첫 화면에 쓰는 규칙만, 원본의 순서대로. 맨 위에 ‘화면 규칙’ 주석을 둔다."""
    return rules_note(css) + pick(plain(css))


if __name__ == "__main__":
    import pathlib, sys
    src = (pathlib.Path(__file__).parent / "assets/style.css").read_text(encoding="utf-8")
    a, b = first_screen(src), plain(src)
    print(f"원본 {len(src):,}자 · 주석 뺀 전체 {len(b):,}자 · 첫 화면 {len(a):,}자", file=sys.stderr)
    sys.stdout.write(a)
