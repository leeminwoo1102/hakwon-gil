"""아이와 함께 걷기 화면(/go/)의 <head>에 넣을 스타일을 고릅니다(site/assets/style.css에서 골라 base.html에서 사용).

/go/는 밖에서 걸으면서 여는 화면이라 연결이 나쁠 수 있습니다. 그래서 스타일을 HTML 안에 넣어 요청 한 번으로 표시합니다.
<head>에는 처음 보이는 요소의 스타일만 넣고, 전체 스타일은 같은 HTML의 맨 끝에 한 번 더 넣습니다. 우선순위가 같은 규칙은 나중에 나온 것이
적용되므로, 원본의 순서를 지키기 위해 전체를 다시 넣습니다.
<head>의 스타일만으로도 처음 보이는 화면에 차이가 없는지는 tests/mobile_check.py가 화면을 촬영해 비교합니다.

  python site/critical.py > /tmp/go.css          (고른 규칙을 눈으로 확인)
"""
import itertools, re

# /go/의 첫 화면에 있는 이름. 선택자에 나오는 태그, class, id가 모두 여기에 있을 때만 <head>에 넣음
#   지도 위의 표지와 단추(.mk, .maplibregl-*)는 지도를 받은 뒤에 나오므로 넣지 않음
TAGS = set("html body main header nav a p h1 h2 b strong small em span div button input label ol li svg canvas i u s img".split())
CLASSES = set("""band logo crumbs lede pst lgd k l2 l3 way w two nb vh i skip notice src fine who board idle strip ln bar end act trio btn pri opt state tips
                 chip on me z l r g b safe sub type-wait""".split())
IDS = set("main stale go goWho goBoard goNow goSub goStrip goLane goRoad goEnd goStart goDemo goFlip goPick goSay goState goLine goMore goSrc pst pstmap".split())
LATER = re.compile(r":hover|:focus(?!-visible)|:active")      # 누르거나 가리킨 뒤의 모양은 HTML 끝의 전체 스타일에 있음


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


def parts(selector):
    """괄호 밖의 쉼표로 나눕니다: 'a,:is(b,c) d' → ['a', ':is(b,c) d']"""
    out, depth, cur = [], 0, ""
    for c in selector:
        depth += (c == "(") - (c == ")")
        if c == "," and depth == 0: out.append(cur); cur = ""
        else: cur += c
    return out + [cur]


def spread(part):
    """:is(a,b)를 경우마다 하나씩 펼치고, :not()과 :has()의 조건은 뺍니다."""
    part = re.sub(r":(?:not|has)\((?:[^()]|\([^()]*\))*\)", "", part)
    picks = re.findall(r":is\(([^()]*)\)", part)
    if not picks: return [part]
    frame = re.sub(r":is\([^()]*\)", "\0", part).split("\0")
    return ["".join(x + y for x, y in itertools.zip_longest(frame, [" " * (c.strip()[:1].isalpha()) + c.strip() for c in chosen], fillvalue="")) for chosen in itertools.product(*(parts(p) for p in picks))]


def here(one):
    """이 선택자가 /go/의 첫 화면에 있는 요소를 가리킬 수 있는지"""
    one = re.sub(r"\[[^\]]*\]|::?[a-z-]+(?:\([^)]*\))?", "", one)
    return (set(re.findall(r"\.([\w-]+)", one)) <= CLASSES and set(re.findall(r"#([\w-]+)", one)) <= IDS
            and set(re.findall(r"(?:^|[\s>+~])([a-z][a-z0-9]*)", one)) <= TAGS)


def wanted(selector):
    return any(not LATER.search(p) and any(here(s) for s in spread(p)) for p in parts(selector))


def pick(css):
    keep = []
    for head, body in blocks(css):
        if head.startswith("@media"):
            if "print" in head: continue
            inner = pick(body)                # @media 안의 @media까지 처리
            if inner: keep.append(head + "{\n" + inner + "}")
        elif not head.startswith("@") and wanted(head):
            keep.append(f"{head}{{{body}}}")
    return "\n".join(keep) + "\n" if keep else ""


def rules_note(css):
    """원본 맨 위의 설명 주석(구역의 순서, 색의 뜻). HTML 안의 사본에도 남겨 소스를 볼 때 먼저 읽을 수 있게 합니다."""
    m = re.match(r"\s*/\*.*?\*/", css, flags=re.S)
    return m.group(0).strip() + "\n" if m else ""


def first_screen(css):
    """첫 화면에 필요한 규칙만 원본 순서대로 돌려줍니다. 맨 위에 설명 주석을 넣습니다."""
    return rules_note(css) + pick(plain(css))


if __name__ == "__main__":
    import pathlib, sys
    src = (pathlib.Path(__file__).parent / "assets/style.css").read_text(encoding="utf-8")
    a, b = first_screen(src), plain(src)
    print(f"원본 {len(src):,}자 · 주석 제외 {len(b):,}자 · 첫 화면 {len(a):,}자", file=sys.stderr)
    sys.stdout.write(a)
