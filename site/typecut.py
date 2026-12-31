#!/usr/bin/env python3
"""화면에 실제로 나오는 글자만 담은 글꼴을 만듭니다 → dist/assets/type.css, dist/assets/type.json

Gothic A1은 굵기 하나에 14,719자가 들어 있어 woff2로 1MB입니다. 이 사이트에 나오는 글자는 천 자 남짓입니다.
그 글자만 남기면 굵기마다 53KB 정도로 줄어, 세 가지 굵기를 스타일 파일 하나(type.css)에 넣어 화면과 함께 보낼 수 있습니다.
덕분에 첫 화면이 처음부터 이 글꼴로 표시됩니다. 글꼴이 늦게 도착해 글자 폭이 바뀌면서 화면이 밀리는 일이 없습니다.
(이전에는 화면마다 글꼴 조각 29~40개, 317~435KB를 따로 받았고, 느린 연결에서는 중간에 글꼴이 바뀌었습니다.)

  글자를 모으는 곳   dist/의 모든 HTML과 JSON(브라우저가 읽어 표시하는 이름), app.js와 3D 화면의 문구
  항상 넣는 글자     ASCII, 한글 낱자(검색창에 입력 중인 글자), 자주 쓰는 문장 부호
  없는 글자          검색창에 입력하는 글자처럼 여기에 없는 글자는 assets/fonts/fonts.css의 조각 297개로 표시합니다. 입력창을 누를 때만 받습니다(app.js 1).

site/render.py가 화면을 모두 만든 뒤 호출하므로, 주마다 학원 이름이 바뀌어도 글꼴이 함께 갱신됩니다.
글꼴: Gothic A1, HanYang I&C, SIL Open Font License 1.1 (typeface/README.md). 저작권과 라이선스 정보는 그대로 남깁니다.
"""
import base64, io, json, pathlib, re, tarfile

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / "work/_fonts"                      # typeface/gothic-a1-ttf.tar.gz의 압축을 푸는 위치(공유 이미지와 함께 사용)
WEIGHTS = ((400, "Regular"), (700, "Bold"), (900, "Black"))
ALWAYS = ("".join(chr(c) for c in range(0x20, 0x7F)) + "".join(chr(c) for c in range(0x3131, 0x3164))
          + "·…‘’“”–—→←↑↓×±°℃%‰©")
TAGS = re.compile(r"<(script|style)\b.*?</\1>", re.S)
SOURCES = ("site/assets/app.js", "site/assets/style.css", "view3d/overlay.js", "view3d/overlay.css", "view3d/assemble.py")   # 스크립트와 스타일에 있는 화면 문구


def unpack_fonts():
    if not all((FONT_DIR / f"GothicA1-{n}.ttf").exists() for _, n in WEIGHTS):
        FONT_DIR.mkdir(parents=True, exist_ok=True)
        with tarfile.open(ROOT / "typeface/gothic-a1-ttf.tar.gz") as tar:
            tar.extractall(FONT_DIR, filter="data")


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


def chars(dist, sources=SOURCES):
    """화면에 나올 수 있는 글자를 모읍니다. 3D 화면(dist/3d)은 자체 글꼴을 사용하므로 제외합니다."""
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
    """글꼴 파일에서 text에 있는 글자만 남긴 woff2(bytes)와 남은 글자의 집합을 돌려줍니다."""
    font = TTFont(path)
    opt = subset.Options()
    opt.name_IDs = ["*"]; opt.name_languages = ["*"]       # 저작권과 라이선스 정보는 유지. 자간(kern)은 남기고, 사용하지 않는 대체 글리프(aalt, nalt)는 제외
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
            "notInFont": "".join(sorted(want - have))}       # 글꼴에 없는 글자(한자 몇 자)는 기기 글꼴로 표시
    (dist / "assets/type.json").write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
    return info


def loaded(dist):
    """type.css에 실제로 들어 있는 글자를 돌려줍니다(tests/mobile_check.py에서 화면의 글자와 비교)."""
    css = (dist / "assets/type.css").read_text(encoding="utf-8")
    data = base64.b64decode(re.search(r"base64,([A-Za-z0-9+/=]+)", css).group(1))
    return {chr(c) for c in TTFont(io.BytesIO(data)).getBestCmap()}


if __name__ == "__main__":
    i = build(ROOT / "dist")
    print(f"type: {i['chars']}자(한글 {i['hangul']}자), " + " · ".join(f"{w} {b / 1024:.0f}KB" for w, b in i["bytes"].items())
          + (f", 글꼴에 없는 글자 {i['notInFont']}" if i["notInFont"] else ""))
