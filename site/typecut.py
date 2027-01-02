#!/usr/bin/env python3
"""화면에 실제로 나오는 글자만 담은 글꼴을 만듭니다 → dist/assets/type.css, type-more.css, type.json

Pretendard의 가변 글꼴에는 14,000자가 넘게 들어 있어 woff2로 2MB입니다. 이 사이트에 나오는 글자는 천 자 남짓입니다.
그 글자만, 사용하는 굵기(400~700)만 남기면 130KB 안팎으로 줄어, 스타일 파일에 넣어 화면과 함께 보낼 수 있습니다.
(굵기마다 파일을 따로 만들면 세 굵기에 230KB라서, 굵기를 이어서 담는 가변 글꼴 하나로 만듭니다.)
덕분에 첫 화면이 처음부터 이 글꼴로 표시됩니다. 글꼴이 늦게 도착해 글자 폭이 바뀌면서 화면이 밀리는 일이 없습니다.

  type.css         첫 화면과 걷기 화면, 목록 화면의 글자, 그리고 학원과 학교 이름에 자주 나오는 글자. 모든 화면이 먼저 받습니다.
  type-more.css    나머지 글자. 이름에 그 글자가 있는 화면은 함께 먼저 받고, 다른 화면은 표시가 끝난 뒤에 받습니다(app.js 1).

  글자를 모으는 곳   dist/의 모든 HTML과 JSON(브라우저가 읽어 표시하는 이름), app.js와 3D 화면의 문구
  항상 넣는 글자     ASCII, 한글 낱자(검색창에 입력 중인 글자), 자주 쓰는 문장 부호
  없는 글자          검색창에 입력하는 글자처럼 여기에 없는 글자는 assets/fonts/fonts.css의 조각 92개로 표시합니다. 입력창을 누를 때만 받습니다(app.js 1).

site/render.py가 화면을 모두 만든 뒤 호출하므로, 주마다 학원 이름이 바뀌어도 글꼴이 함께 갱신됩니다.
글꼴: Pretendard, 길형진, SIL Open Font License 1.1 (typeface/README.md). 저작권과 라이선스 정보는 그대로 남깁니다.
글자를 추린 글꼴에는 원래 이름(예약된 이름 Pretendard)을 쓸 수 없으므로, 추린 파일의 이름은 HG Sans로 바꿉니다.
"""
import base64, collections, io, json, pathlib, re

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONT = ROOT / "typeface/PretendardVariable.woff2"     # 굵기를 이어서 담은 원본(45~930)
WEIGHTS = (400, 700)                                   # 화면에서 사용하는 굵기의 범위(400, 600, 700)
FAMILY = "HG Sans"                                     # 추린 글꼴의 이름
ALWAYS = "".join(chr(c) for c in range(0x20, 0x7F)) + "·…‘’“”–—→←↑↓×±°℃%‰©"
JAMO = "".join(chr(c) for c in range(0x3131, 0x3164))  # 검색창에 입력 중인 낱자(ㄱ, ㅏ)
TAGS = re.compile(r"<(script|style|head)\b.*?</\1>|<!--.*?-->", re.S)
NOTES = re.compile(r"/\*.*?\*/|^\s*//[^\n]*", re.S | re.M)        # 스크립트와 스타일의 설명(화면에 나오지 않음)
COMMON = ("index.html", "404.html", "go/index.html", "eye/index.html", "r/index.html", "c/index.html", "spots/index.html")      # 이 화면의 글자는 모두 type.css에
ENOUGH = 0.5                                           # type.css만으로 표시되는 화면의 비율
MORE = re.compile(r'\n<link rel="stylesheet" href="[^"]*/assets/type-more\.css" id="type-more">')
SCRIPTS = ("site/assets/app.js", "site/assets/style.css")      # 모든 화면에 나올 수 있는 문구
VIEW3D = ("view3d/overlay.js", "view3d/overlay.css", "view3d/assemble.py")      # 3D 화면의 문구


def strings(v, out):
    """JSON 안의 문자열에 나오는 글자를 모읍니다."""
    if isinstance(v, str):
        out.update(v)
    elif isinstance(v, dict):
        for k, x in v.items():
            out.update(k); strings(x, out)
    elif isinstance(v, list):
        for x in v:
            strings(x, out)


def pages(dist):
    """화면마다 나오는 글자 {HTML 파일: 글자}. 3D 화면(dist/3d)은 자체 글꼴을 사용하므로 제외합니다."""
    return {f: set(TAGS.sub(" ", f.read_text(encoding="utf-8"))) for f in sorted(dist.rglob("*.html")) if "3d" not in f.relative_to(dist).parts}


def chars(dist, seen):
    """(먼저 받을 글자, 나머지 글자)로 나눕니다."""
    first = set(ALWAYS)
    for f in SCRIPTS:
        first.update(NOTES.sub(" ", (ROOT / f).read_text(encoding="utf-8")))
    for f in COMMON:
        first |= seen[dist / f]
    every = set(first).union(JAMO, *seen.values())
    for f in VIEW3D:
        every.update(NOTES.sub(" ", (ROOT / f).read_text(encoding="utf-8")))
    for f in dist.rglob("*.json"):
        if "3d" not in f.relative_to(dist).parts:
            strings(json.loads(f.read_text(encoding="utf-8")), every)
    first, every = ({c for c in group if ord(c) >= 0x20} for group in (first, every))
    often = collections.Counter(c for v in seen.values() for c in v & every - first)
    for c, _ in often.most_common():                       # 많은 화면에 나오는 글자부터, 화면의 절반이 type.css만으로 표시될 때까지
        if sum(1 for v in seen.values() if not v & every - first) >= ENOUGH * len(seen): break
        first.add(c)
    return first, every - first


def cut(path, text):
    """글꼴 파일에서 text에 있는 글자와 사용하는 굵기만 남긴 woff2(bytes)와 남은 글자의 집합을 돌려줍니다."""
    font = TTFont(path)
    opt = subset.Options()
    opt.name_IDs = ["*"]; opt.name_languages = ["*"]       # 저작권과 라이선스 정보는 유지. 자간(kern)은 남기고, 사용하지 않는 대체 글리프(aalt, nalt)는 제외
    opt.hinting = False; opt.desubroutinize = True; opt.notdef_outline = True
    s = subset.Subsetter(opt); s.populate(text=text); s.subset(font)
    font.flavor = None; buf = io.BytesIO(); font.save(buf); font = TTFont(io.BytesIO(buf.getvalue()))      # 글자를 줄인 뒤 굵기의 범위를 줄여야 빠름
    font = instancer.instantiateVariableFont(font, {"wght": (WEIGHTS[0], WEIGHTS[0], WEIGHTS[1])})
    have = {chr(c) for c in font.getBestCmap()}
    for n in list(font["name"].names):                     # 이름표에서 글꼴 이름만 바꿈(저작권, 라이선스 항목은 그대로)
        if n.nameID in (1, 3, 4, 6, 16, 18, 25): font["name"].setName(n.toUnicode().replace("Pretendard", "HGSans" if n.nameID in (6, 25) else FAMILY), n.nameID, n.platformID, n.platEncID, n.langID)
    font.flavor = "woff2"; buf = io.BytesIO(); font.save(buf)
    return buf.getvalue(), have


def face(data, have=()):
    """@font-face 규칙 하나. have를 넣으면 그 글자에만 사용합니다."""
    only = "unicode-range:" + ",".join(f"U+{ord(c):X}" for c in sorted(have)) + ";" if have else ""
    return (f'@font-face{{font-family:"{FAMILY}";font-style:normal;font-weight:{WEIGHTS[0]} {WEIGHTS[1]};font-display:block;{only}'
            f'src:url(data:font/woff2;base64,{base64.b64encode(data).decode()}) format("woff2")}}\n')


def build(dist):
    seen = pages(dist); first, rest = chars(dist, seen)
    note = "/* 학원 가는 길: HG Sans: 이 사이트 화면에 나오는 글자만 Pretendard에서 추린 글꼴 (Kil Hyung-jin, SIL Open Font License 1.1). site/typecut.py 가 만든다. */\n"
    a, have = cut(FONT, "".join(sorted(first))); b, more = cut(FONT, "".join(sorted(rest))); more -= have
    (dist / "assets/type.css").write_text(note + face(a), encoding="utf-8")
    (dist / "assets/type-more.css").write_text(note + face(b, more), encoding="utf-8")
    both = 0
    for f, v in seen.items():                              # 나머지 글자가 있는 화면은 type-more.css도 먼저 받게 함
        html = f.read_text(encoding="utf-8"); new = MORE.sub("", html)
        if v & more: new = re.sub(r'(<link rel="stylesheet" href="([^"]*)/assets/type\.css" id="type">)', r'\1\n<link rel="stylesheet" href="\2/assets/type-more.css" id="type-more">', new, count=1); both += 1
        if new != html: f.write_text(new, encoding="utf-8")
    info = {"chars": len(have | more), "hangul": sum(1 for c in have | more if "가" <= c <= "힣"), "first": len(have), "bytes": [len(a), len(b)], "pagesWithBoth": both,
            "notInFont": "".join(sorted((first | rest) - have - more))}       # 글꼴에 없는 글자(한자 몇 자)는 기기 글꼴로 표시
    (dist / "assets/type.json").write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
    return info


def loaded(dist, name="type.css"):
    """스타일 파일에 실제로 들어 있는 글자를 돌려줍니다(tests/mobile_check.py에서 화면의 글자와 비교)."""
    css = (dist / "assets" / name).read_text(encoding="utf-8")
    data = base64.b64decode(re.search(r"base64,([A-Za-z0-9+/=]+)", css).group(1))
    return {chr(c) for c in TTFont(io.BytesIO(data)).getBestCmap()}


if __name__ == "__main__":
    i = build(ROOT / "dist")
    print(f"type: {i['chars']}자(한글 {i['hangul']}자). 먼저 받는 글꼴 {i['first']}자 {i['bytes'][0] / 1024:.0f}KB, 나머지 {i['bytes'][1] / 1024:.0f}KB(함께 먼저 받는 화면 {i['pagesWithBoth']}개)"
          + (f", 글꼴에 없는 글자 {i['notInFont']}" if i["notInFont"] else ""))
