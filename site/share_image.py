#!/usr/bin/env python3
"""work/og.json -> dist/og/*.png : 페이지마다 1200×630 공유 그림 한 장 (링크를 보냈을 때 미리보기에 뜨는 그림).

  python site/share_image.py           전부 그린다 (site/render.py, view3d/assemble.py 다음에)
  python site/share_image.py --home    첫 화면의 그림만 다시 (첫 화면의 길바닥 그림을 새로 찍은 뒤에: tests/go_check.py --shot work/_scene.png)

글 세 줄(제목 · 한 줄 · 그 페이지의 숫자)은 site/page_meta.py 가 정한다. 그 옆에 그 페이지의 그림을 넣는다:
  - 학교   정문에서 AI가 추천한 학원들로 가는 가장 짧은 길 전부. 빨강은 사고 위험 상위 3% 구간 (학교 화면 맨 위의 그림과 같은 것)
  - 학원   가장 가까운 학교 정문에서 그 학원까지의 길 하나
  - 첫 화면 아스팔트 바탕에 한 줄 설명, 그 옆에 첫 화면의 길바닥 그림(정문, 길바닥 글자, 갈림길, 첫 붉은 구간)을 찍은 것(work/_scene.png).
            찍은 그림이 없으면 글만 넣는다
그림이 없는 페이지(질문·지역·종목 등)는 글만 넣는다. 색과 글꼴은 화면과 같다(스쿨존 노랑·검정·빨강, 아스팔트, Gothic A1).
"""
import json, math, pathlib, sys, tarfile
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / "work/_fonts"                      # typeface/gothic-a1-ttf.tar.gz 를 여기에 푼다 (화면과 같은 글꼴)
PAPER, INK, SIGN, HOT, MUTE, ROAD, RULE = "#ffffff", "#000000", "#ffd400", "#de2016", "#55595f", "#26282c", "#d2d5d9"
SCENE = ROOT / "work/_scene.png"                     # 첫 화면의 길바닥 그림 윗부분을 찍은 것 (tests/go_check.py --shot)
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


def wrap2(d, text, f, width):
    """두 줄에 고르게: 한 줄에 들어가면 한 줄, 아니면 ‘ · ’에서 먼저 나누고(‘경기 / 일산’처럼 갈라지지 않게), 그것도 안 되면 두 줄의 길이가 가장 비슷해지는 낱말 사이에서 나눈다."""
    if d.textlength(text, font=f) <= width:
        return [text]
    fits = lambda t: d.textlength(t, font=f) <= width
    for a, b in ((text[:i], text[i + 3:]) for i in range(len(text)) if text.startswith(" · ", i)):
        if fits(a) and fits(b):
            return [a, b]
    words = text.split(" ")
    cuts = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
    cuts = [c for c in cuts if fits(c[0]) and fits(c[1])]
    if cuts:
        return list(min(cuts, key=lambda c: abs(d.textlength(c[0], font=f) - d.textlength(c[1], font=f))))
    return wrap(d, text, f, width, 2)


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
    if art and "scene" in art:                               # 첫 화면: 아스팔트 바탕에 한 줄 설명, 오른쪽에 첫 화면의 길바닥 그림
        im = Image.new("RGB", (1200, 630), ROAD); d = ImageDraw.Draw(im)
        wide = 1080
        if art["scene"]:
            sc = Image.open(art["scene"]).convert("RGB")
            w = 440; sc = sc.resize((w, round(sc.height * w / sc.width)), Image.LANCZOS).crop((0, 0, w, 608))
            im.paste(sc, (1200 - 40 - w, 22)); wide = 1200 - 40 - w - 60 - 30
        f_tag = font(34); tw = d.textlength("학원 가는 길", font=f_tag)
        d.rectangle([60, 54, 60 + tw + 36, 54 + 58], fill=SIGN); d.text((78, 62), "학원 가는 길", font=f_tag, fill=INK)
        if art.get("ask") and art["scene"]:                  # 먼저 묻는 첫 화면: 물음을 길바닥 글자로 크게(작게 줄여 보는 목록에서도 읽히게), 그 아래 한 줄 설명
            f_q = font(108); y = 134
            for ln in ("어느 길이", "덜 위험할까"):
                tw = round(d.textlength(ln, font=f_q)); t = Image.new("RGBA", (tw + 8, 136), (0, 0, 0, 0))
                ImageDraw.Draw(t).text((0, 0), ln, font=f_q, fill=SIGN)
                t = t.resize((t.width, round(t.height * 1.16)), Image.LANCZOS)      # 화면의 길바닥 글자처럼 세로로 조금 늘인다
                im.paste(t, (58, y), t); y += 140
            f3 = font(29, False); y += 26
            for ln in wrap2(d, b, f3, wide):
                d.text((60, y), ln, font=f3, fill=PAPER); y += 40
            f4 = font(20, False); rows = ([art["cap"]] if art.get("cap") else []) + [f"출처: GenRank.com · {week} 주 측정 · GROV 보행 위험 격자"]
            y = 606 - 29 * len(rows)
            for ln in rows:
                d.text((60, y), wrap(d, ln, f4, wide, 1)[0], font=f4, fill="#c3c6ca"); y += 30
            return im.convert("P", palette=Image.ADAPTIVE, colors=96)
        f1 = font(52); y = 150
        for ln in wrap(d, b, f1, wide, 4):
            d.text((60, y), ln, font=f1, fill=PAPER); y += 70
        f3 = font(31); y += 18
        for ln in wrap2(d, c, f3, wide):
            d.text((60, y), ln, font=f3, fill=SIGN); y += 44
        f4 = font(21, False); rows = ([art["cap"]] if art.get("cap") else []) + wrap2(d, f"출처: GenRank.com · {week} 주 측정 · GROV 보행 위험 격자 · © OpenStreetMap", f4, wide)
        y = 600 - 32 * len(rows)
        for i, ln in enumerate(rows):
            d.text((60, y), wrap(d, ln, f4, wide, 1)[0], font=f4, fill="#d6d8db" if i == 0 and art.get("cap") else "#c3c6ca"); y += 32
        return im.convert("P", palette=Image.ADAPTIVE, colors=96)
    wide = 1080 if not art else BOX[0] - 60 - 40             # 길 그림이 있으면 글은 왼쪽 600px 안에
    f1, f2, f3 = font(64 if not art else 56), font(40 if not art else 34, False), font(42 if not art else 34)
    y = 160
    for ln in wrap(d, a, f1, wide):
        d.text((60, y), ln, font=f1, fill=INK); y += 86 if not art else 76
    y += 14
    for ln in (wrap(d, b, f2, wide, 1) if not art else wrap2(d, b, f2, wide)):
        d.text((60, y), ln, font=f2, fill=INK); y += 62 if not art else 50
    if c:
        y += 10
        rows = wrap(d, c, f3, wide - 32, 1 if not art else 2)
        tone = INK if art and art.get("calm") else HOT       # 위험 구간을 지나지 않는 길의 한 줄은 검정
        d.rectangle([60, y + 6, 72, y + (56 if not art else 46 * len(rows))], fill=tone)
        for ln in rows:
            d.text((92, y), ln, font=f3, fill=tone); y += 46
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
    for i, (n, t, art) in enumerate(items):                  # 첫 화면: 찍어 둔 길바닥 그림이 있으면 그 그림과 함께, 없으면 글만
        if art and "scene" in art:
            items[i] = (n, t, dict(art, scene=str(SCENE) if SCENE.exists() else ""))
    if "--home" in sys.argv:
        items = [x for x in items if x[2] and "scene" in x[2]]
    out = ROOT / "dist/og"; out.mkdir(parents=True, exist_ok=True)
    unpack_fonts()
    with mp.Pool() as pool:
        pool.map(render, [(n, t, art, week, str(out)) for n, t, art in items], chunksize=64)
    print("og images", len(items), "· with a drawing", sum(1 for x in items if x[2] and x[2].get("lines")), "· with the road scene", sum(1 for x in items if x[2] and x[2].get("scene")))


if __name__ == "__main__":
    main()
