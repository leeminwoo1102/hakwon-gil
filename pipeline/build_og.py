#!/usr/bin/env python3
"""work/og.json -> dist/og/*.png : one 1200x630 share image per page (title + the page's own number)."""
import json, pathlib, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = ["/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"]
PAPER, INK, SIGN, HOT, MUTE = "#faf7f0", "#15140f", "#ffd400", "#e5341f", "#6a655a"


def font(size, bold=True):
    return ImageFont.truetype(FONTS[0 if bold else 1], size, index=1)


def wrap(d, text, f, width, lines=2):
    out, cur = [], ""
    for ch in text:
        if d.textlength(cur + ch, font=f) > width:
            out.append(cur); cur = ch
            if len(out) == lines:
                break
        else:
            cur += ch
    if len(out) < lines:
        out.append(cur)
    elif cur:
        out[-1] = out[-1][:-1] + "…"
    return out


def render(args):
    name, (a, b, c), week, out = args
    f_logo, f1, f2, f3, f4 = font(40), font(68), font(42, False), font(44), font(26, False)
    im = Image.new("RGB", (1200, 630), PAPER); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1200, 104], fill=SIGN); d.rectangle([0, 104, 1200, 110], fill=INK)
    d.text((60, 28), "학원 가는 길", font=f_logo, fill=INK)
    y = 160
    for ln in wrap(d, a, f1, 1080):
        d.text((60, y), ln, font=f1, fill=INK); y += 86
    y += 14
    for ln in wrap(d, b, f2, 1080, 1):
        d.text((60, y), ln, font=f2, fill=INK); y += 62
    if c:
        y += 10
        d.rectangle([60, y + 6, 72, y + 56], fill=HOT)
        for ln in wrap(d, c, f3, 1040, 1):
            d.text((92, y), ln, font=f3, fill=HOT)
    d.rectangle([60, 548, 1140, 550], fill=INK)
    d.text((60, 566), f"출처: GenRank.com · {week} 주 측정 · GROV 보행 위험 격자 · © OpenStreetMap", font=f4, fill=MUTE)
    im.convert("P", palette=Image.ADAPTIVE, colors=32).save(f"{out}/{name}.png")


def main():
    import multiprocessing as mp
    week = json.load(open(ROOT / "work/facts.json"))["week"]
    items = json.load(open(ROOT / "work/og.json", encoding="utf-8")) + [["none", ["학원 가는 길", "AI가 추천한 학원까지, 아이가 걷는 길", ""]]]
    out = ROOT / "dist/og"; out.mkdir(parents=True, exist_ok=True)
    with mp.Pool() as pool:
        pool.map(render, [(n, t, week, str(out)) for n, t in items], chunksize=64)
    print("og images", len(items))


if __name__ == "__main__":
    main()
