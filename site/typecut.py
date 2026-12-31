#!/usr/bin/env python3
"""화면에 실제로 나오는 글자만 담은 글꼴을 만든다 → dist/assets/type.css, dist/assets/type.json

Gothic A1 한 굵기에는 글자가 14,719자 들어 있고 woff2 로 1MB 다. 이 사이트 화면에 나오는 글자는 천 자 남짓이다.
그 글자만 남기면 굵기마다 53KB 쯤이 되어, 세 굵기를 스타일 한 파일(type.css)에 넣어 화면과 같이 보낼 수 있다.
그러면 첫 화면이 처음부터 이 글꼴로 그려진다. 글꼴이 늦게 와서 글자 폭이 바뀌고 줄이 다시 나뉘면서 화면이 밀리는 일이 없다.
(전에는 화면마다 글꼴 조각 29~40개, 317~435KB 를 따로 받았고, 느린 연결에서는 받는 동안 글자가 한 번 바뀌었다.)

  글자를 모으는 곳   dist/ 의 모든 HTML · dist/ 의 JSON(브라우저가 읽어 화면에 쓰는 이름) · app.js 와 3D 덧씌움의 문구
  늘 넣는 글자       ASCII, 한글 낱자(검색 칸에 치는 중인 글자), 자주 쓰는 문장 부호
  화면에 없는 글자   검색 칸에 치는 글자처럼 여기 없는 글자는 assets/fonts/fonts.css 의 조각 297개가 맡는다. 입력 칸을 누를 때만 받는다(app.js 1)

site/render.py 가 화면을 다 만든 뒤 부른다. 주마다 학원 이름이 바뀌어도 그때 다시 만든다.
글꼴: Gothic A1, HanYang I&C, SIL Open Font License 1.1 (typeface/README.md). 저작권·라이선스 이름표는 그대로 둔다.
"""
import base64, io, json, pathlib, re, tarfile

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / "work/_fonts"                      # typeface/gothic-a1-ttf.tar.gz 를 여기에 푼다 (공유 그림과 같이 쓴다)
WEIGHTS = ((400, "Regular"), (700, "Bold"), (900, "Black"))
ALWAYS = ("".join(chr(c) for c in range(0x20, 0x7F)) + "".join(chr(c) for c in range(0x3131, 0x3164))
          + "·…‘’“”–—→←↑↓×±°℃%‰©")
TAGS = re.compile(r"<(script|style)\b.*?</\1>", re.S)
SOURCES = ("site/assets/app.js", "site/assets/style.css", "view3d/overlay.js", "view3d/overlay.css", "view3d/assemble.py")   # 스크립트·스타일이 화면에 쓰는 문구


def unpack_fonts():
    if not all((FONT_DIR / f"GothicA1-{n}.ttf").exists() for _, n in WEIGHTS):
        FONT_DIR.mkdir(parents=True, exist_ok=True)
        with tarfile.open(ROOT / "typeface/gothic-a1-ttf.tar.gz") as tar:
            tar.extractall(FONT_DIR, filter="data")


def strings(v, out):
    """JSON 안의 문자열에 나오는 글자."""
    if isinstance(v, str):
        out.update(v)
    elif isinstance(v, dict):
        for k, x in v.items():
            out.update(k); strings(x, out)
    elif isinstance(v, list):
        for x in v:
            strings(x, out)


def chars(dist, sources=SOURCES):
    """화면에 나올 수 있는 글자의 모음. 3D 묶음(dist/3d)은 제 글꼴을 쓰므로 보지 않는다."""
    out = set(ALWAYS)
    for f in dist.rglob("*.html"):
        if "3d" not in f.relative_to(dist).parts:
            out.update(TAGS.sub(" ", f.read_text(encoding="utf-8")))
    for f in dist.rglob("*.json"):
        if "3d" not in f.relative_to(dist).parts:
            strings(json.loads(f.read_text(encoding="utf-8")), out)
    for f in sources:
        out.update((ROOT / f).read_text(encoding="utf-8"))
    return {c for c in out if ord(c) >= 0x20}


def cut(path, text):
    """글꼴 파일 하나에서 text 의 글자만 남긴 woff2 (bytes)와 남은 글자 집합."""
    font = TTFont(path)
    opt = subset.Options()
    opt.name_IDs = ["*"]; opt.name_languages = ["*"]       # 저작권·라이선스 이름표는 그대로 둔다. 자간(kern)은 남고, 쓰지 않는 대체 글리프(aalt·nalt)는 빠진다
    opt.hinting = False; opt.desubroutinize = True; opt.notdef_outline = True
    s = subset.Subsetter(opt); s.populate(text=text); s.subset(font)
    have = {chr(c) for c in font.getBestCmap()}
    font.flavor = "woff2"; buf = io.BytesIO(); font.save(buf)
    return buf.getvalue(), have


def build(dist):
    unpack_fonts()
    want = chars(dist); text = "".join(sorted(want))
    css = ["/* 학원 가는 길: 이 사이트 화면에 나오는 글자만 담은 Gothic A1 (HanYang I&C, SIL Open Font License 1.1). site/typecut.py 가 만든다. */"]
    size, have = {}, set()
    for weight, name in WEIGHTS:
        data, have = cut(FONT_DIR / f"GothicA1-{name}.ttf", text)
        size[str(weight)] = len(data)
        css.append(f'@font-face{{font-family:"Gothic A1";font-style:normal;font-weight:{weight};font-display:block;'
                   f'src:url(data:font/woff2;base64,{base64.b64encode(data).decode()}) format("woff2")}}')
    (dist / "assets/type.css").write_text("\n".join(css) + "\n", encoding="utf-8")
    info = {"chars": len(have), "hangul": sum(1 for c in have if "가" <= c <= "힣"), "bytes": size,
            "notInFont": "".join(sorted(want - have))}       # 글꼴에 아예 없는 글자(한자 몇 자)는 기기 글꼴로 보인다
    (dist / "assets/type.json").write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
    return info


def loaded(dist):
    """type.css 에 실제로 들어간 글자 (tests/mobile_check.py 가 화면의 글자와 비교한다)."""
    css = (dist / "assets/type.css").read_text(encoding="utf-8")
    data = base64.b64decode(re.search(r"base64,([A-Za-z0-9+/=]+)", css).group(1))
    return {chr(c) for c in TTFont(io.BytesIO(data)).getBestCmap()}


if __name__ == "__main__":
    i = build(ROOT / "dist")
    print(f"type: {i['chars']}자(한글 {i['hangul']}자), " + " · ".join(f"{w} {b / 1024:.0f}KB" for w, b in i["bytes"].items())
          + (f", 글꼴에 없는 글자 {i['notInFont']}" if i["notInFont"] else ""))
