#!/usr/bin/env python3
"""work/og.json -> dist/og/*.png : 페이지마다 1200×630 공유 그림 한 장 (링크를 보냈을 때 미리보기에 뜨는 그림).

  python site/share_image.py           전부 그린다 (site/render.py, view3d/assemble.py 다음에)
  python site/share_image.py --home    첫 화면의 그림만 다시 (GROV-3D 화면을 새로 찍은 뒤에)

글 세 줄(제목 · 한 줄 · 그 페이지의 숫자)은 site/page_meta.py 가 정한다. 그 옆에 그 페이지의 그림을 넣는다:
  - 학교   정문에서 AI가 부른 학원들로 가는 가장 짧은 길 전부. 빨강은 사고 위험 상위 3% 구간 (학교 화면 맨 위의 그림과 같은 것)
  - 학원   가장 가까운 학교 정문에서 그 학원까지의 길 하나
  - 첫 화면 GROV-3D 화면을 찍은 사진(dist/3d/preview.jpg)에서 길이 보이는 가운데 부분
그림이 없는 페이지(질문·지역·종목 등)는 글만 넣는다. 색과 글꼴은 화면과 같다(스쿨존 노랑·검정·빨강, Gothic A1).
"""
import json, math, pathlib, sys, tarfile
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / "work/_fonts"                      # typeface/gothic-a1-ttf.tar.gz 를 여기에 푼다 (화면과 같은 글꼴)
PAPER, INK, SIGN, HOT, MUTE, ROAD, RULE = "#ffffff", "#000000", "#ffd400", "#de2016", "#55595f", "#1e2023", "#d2d5d9"
ZONE_M = 300                                         # 정문에서 300m: 어린이보호구역 지정 기준 거리
BOX = (700, 150, 1140, 510)                          # 길 그림이 들어가는 자리


def unpack_fonts():
    if not (FONT_DIR / "GothicA1-Black.ttf").exists():
        FONT_DIR.mkdir(parents=True, exist_ok=True)
        with tarfile.open(ROOT / "typeface/gothic-a1-ttf.tar.gz") as tar:
            tar.extractall(FONT_DIR, filter="data")


def font(size, bold=True):
    return ImageFont.truetype(str(FONT_DIR / ("GothicA1-Black.ttf" if bold else "GothicA1-Regular.ttf")), size)


def wrap(d, text, f, width, lines=2):
    """낱말 사이에서 줄을 바꾼다(‘3%’나 ‘300m 밖’이 갈라지지 않게). 한 낱말이 줄보다 길면 글자에서 자르고, 넘치면 끝에 ‘…’.
    마지막 줄에 짧은 낱말 하나만 남으면 앞 줄의 끝 낱말을 내려 보낸다."""
    out, cur = [], ""
    for word in text.split(" "):
        trial = (cur + " " + word).strip()
        if d.textlength(trial, font=f) <= width:
            cur = trial
            continue
        if cur:
            out.append(cur); cur = ""
        while d.textlength(word, font=f) > width:            # 줄보다 긴 낱말(긴 상호명)
            n = len(word)
            while n > 1 and d.textlength(word[:n], font=f) > width:
                n -= 1
            out.append(word[:n]); word = word[n:]
        cur = word
    if cur:
        out.append(cur)
    if len(out) > lines:
        out = out[:lines]
        while out[-1] and d.textlength(out[-1] + "…", font=f) > width:
            out[-1] = out[-1][:-1]
        out[-1] = out[-1].rstrip() + "…"
    elif len(out) >= 2 and " " not in out[-1] and " " in out[-2] and d.textlength(out[-1], font=f) < width * 0.22:
        head, _, tail = out[-2].rpartition(" ")
        if d.textlength(tail + " " + out[-1], font=f) <= width:
            out[-2], out[-1] = head, tail + " " + out[-1]
    return out


def walks(lines, w, h, k=2):
    """길 그림. lines = [[(x m, y m, 단계), …], …], 첫 점이 정문(원점). 두 배 크기로 그린 뒤 줄여서 선이 매끈하다."""
    W, H = w * k, h * k
    im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
    xs = [q[0] for ln in lines for q in ln] + [0]; ys = [q[1] for ln in lines for q in ln] + [0]
    pad = 70
    x0, x1, y0, y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    if (x1 - x0) / W < (y1 - y0) / H:                       # 틀에 맞춰 좁은 쪽을 넓힌다
        mid = (x0 + x1) / 2; half = (y1 - y0) / H * W / 2; x0, x1 = mid - half, mid + half
    else:
        mid = (y0 + y1) / 2; half = (x1 - x0) / W * H / 2; y0, y1 = mid - half, mid + half
    s = W / (x1 - x0)
    P = lambda q: ((q[0] - x0) * s, H - (q[1] - y0) * s)
    gx, gy = P((0, 0)); r = ZONE_M * s
    for a in range(0, 360, 4):                               # 정문에서 300m: 점선 원
        d.arc([gx - r, gy - r, gx + r, gy + r], a, a + 1.6, fill=MUTE, width=2 * k)
    for ln in lines:
        d.line([P(q) for q in ln], fill=INK, width=3 * k, joint="curve")
    for ln in lines:                                         # 사고 위험 상위 3% 구간: 굵은 빨강, 끝은 둥글게
        for a, b in zip(ln, ln[1:]):
            if max(a[2], b[2]) == 3:
                pa, pb = P(a), P(b); t = 4 * k
                d.line([pa, pb], fill=HOT, width=2 * t)
                for px, py in (pa, pb):
                    d.ellipse([px - t, py - t, px + t, py + t], fill=HOT)
    for ln in lines:                                         # 학원: 흰 동그라미
        ex, ey = P(ln[-1]); t = 7 * k
        d.ellipse([ex - t, ey - t, ex + t, ey + t], fill=PAPER, outline=INK, width=3 * k)
    t = 9 * k                                                # 정문: 노란 네모
    d.rectangle([gx - t, gy - t, gx + t, gy + t], fill=SIGN, outline=INK, width=3 * k)
    unit = 200 if 200 * s <= W * 0.4 else 100                # 축척
    d.line([(14 * k, H - 14 * k), (14 * k + unit * s, H - 14 * k)], fill=INK, width=3 * k)
    im = im.resize((w, h), Image.LANCZOS)
    d = ImageDraw.Draw(im); f = font(20, False)
    d.text((14, h - 44), f"{unit}m", font=f, fill=INK)
    lx = min(max(gx / k + 14, 6), w - 54); ly = min(max(gy / k - 34, 6), h - 60)
    d.text((lx, ly), "정문", font=font(20), fill=INK, stroke_width=3, stroke_fill=PAPER)
    return im


def card(a, b, c, week, art=None):
    f_logo, f4 = font(40), font(25, False)
    im = Image.new("RGB", (1200, 630), PAPER); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1200, 104], fill=SIGN); d.rectangle([0, 104, 1200, 112], fill=INK)
    d.text((60, 28), "학원 가는 길", font=f_logo, fill=INK)
    src = f"출처: GenRank.com · {week} 주 측정 · GROV 보행 위험 격자 · © OpenStreetMap"
    if art and art.get("photo"):                             # 첫 화면: GROV-3D 화면 사진 위에 글 (어두운 띠는 화면의 사진 설명 자리와 같은 색)
        ph = Image.open(art["photo"]).convert("RGB")
        pw, phh = ph.size; cw = int(pw * 0.733); ch = int(cw * 318 / 1200)      # 옆 판을 뺀 지도 쪽, 길이 지나는 가운데 높이
        top = max(0, min(phh - ch, int(phh * 0.53) - ch // 2))
        im.paste(ph.crop((0, top, cw, top + ch)).resize((1200, 318), Image.LANCZOS), (0, 112))
        d.rectangle([0, 430, 1200, 630], fill=ROAD)
        f1, f3 = font(56), font(34)
        d.text((60, 448), wrap(d, b, f1, 1080, 1)[0], font=f1, fill=PAPER)
        d.text((60, 526), wrap(d, c, f3, 1080, 1)[0], font=f3, fill=SIGN)
        d.text((60, 584), src, font=font(22, False), fill=RULE)
        return im.convert("P", palette=Image.ADAPTIVE, colors=160)
    wide = 1080 if not art else BOX[0] - 60 - 40             # 길 그림이 있으면 글은 왼쪽 600px 안에
    f1, f2, f3 = font(64 if not art else 56), font(40 if not art else 34, False), font(42 if not art else 34)
    y = 160
    for ln in wrap(d, a, f1, wide):
        d.text((60, y), ln, font=f1, fill=INK); y += 86 if not art else 76
    y += 14
    for ln in wrap(d, b, f2, wide, 1 if not art else 2):
        d.text((60, y), ln, font=f2, fill=INK); y += 62 if not art else 50
    if c:
        y += 10
        rows = wrap(d, c, f3, wide - 32, 1 if not art else 2)
        d.rectangle([60, y + 6, 72, y + (56 if not art else 46 * len(rows))], fill=HOT)
        for ln in rows:
            d.text((92, y), ln, font=f3, fill=HOT); y += 46
    if art:
        im.paste(walks(art["lines"], BOX[2] - BOX[0], BOX[3] - BOX[1]), (BOX[0], BOX[1]))
        d.rectangle(BOX, outline=INK, width=4)
    d.rectangle([60, 546, 1140, 550], fill=INK)
    d.text((60, 566), src, font=f4, fill=MUTE)
    return im.convert("P", palette=Image.ADAPTIVE, colors=32)


def render(args):
    name, (a, b, c), art, week, out = args
    card(a, b, c, week, art).save(f"{out}/{name}.png")


def main():
    import multiprocessing as mp
    week = json.load(open(ROOT / "work/facts.json"))["week"]
    items = [(x[0], x[1], x[2] if len(x) > 2 else None) for x in json.load(open(ROOT / "work/og.json", encoding="utf-8"))]
    items.append(("none", ["학원 가는 길", "AI가 추천한 학원까지, 아이가 걷는 길", ""], None))
    photo = ROOT / "dist/3d/preview.jpg"
    for i, (n, t, art) in enumerate(items):                  # 첫 화면: 사진이 있으면 사진으로, 없으면 글만
        if art and art.get("photo"):
            items[i] = (n, t, {"photo": str(photo)} if photo.exists() else None)
    if "--home" in sys.argv:
        items = [x for x in items if x[2] and x[2].get("photo")]
    out = ROOT / "dist/og"; out.mkdir(parents=True, exist_ok=True)
    unpack_fonts()
    with mp.Pool() as pool:
        pool.map(render, [(n, t, art, week, str(out)) for n, t, art in items], chunksize=64)
    print("og images", len(items), "· with a drawing", sum(1 for x in items if x[2] and x[2].get("lines")), "· with the 3D photo", sum(1 for x in items if x[2] and x[2].get("photo")))


if __name__ == "__main__":
    main()
