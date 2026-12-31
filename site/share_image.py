#!/usr/bin/env python3
"""work/og.json -> dist/og/*.png : 페이지마다 1200×630 공유 그림 한 장 (링크를 보냈을 때 미리보기에 뜨는 그림).

  python site/share_image.py           전부 그린다 (site/render.py, view3d/assemble.py 다음에)
  python site/share_image.py --home    첫 화면의 그림만 다시 (첫 화면을 새로 찍은 뒤에: tests/go_check.py --shot work/_scene.png)

바탕은 어느 그림이나 아스팔트다. 글 세 줄(제목 · 한 줄 · 그 페이지의 숫자)은 site/page_meta.py 가 정하고, 그 페이지에서 센 것을 그림으로 함께 넣는다:
  - 학원   가장 가까운 학교 정문에서 그 학원까지의 길을 옆으로 눕힌 길바닥 그림(화면의 길바닥 그림과 같은 값: site/roadpaint.py 의 meta)
  - 학교   정문에서 AI가 추천한 학원들로 가는 길 전부. 빨강은 사고 위험 상위 3% 구간
  - 질문 · 지역 · 종목   위치를 찾은 학원 하나를 보도블록 한 장으로 깔고, 문 앞이 사고 위험 상위 3%인 곳만 붉게
  - 첫 화면   그 동네의 모형 위에 선 두 길을 찍은 것(work/_stage.png)에 물음을 크게. 모형을 찍지 못했으면 길바닥 그림을 찍은 것(work/_scene.png), 그것도 없으면 글만
그 밖의 페이지는 글만 넣는다. 색과 글꼴은 화면과 같다(아스팔트, 보도, 스쿨존 노랑, 빨강, Gothic A1).
"""
import json, math, pathlib, sys, tarfile
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / "work/_fonts"                      # typeface/gothic-a1-ttf.tar.gz 를 여기에 푼다 (화면과 같은 글꼴)
ROAD, PAVE, JOINT, PAINT, SIGN, HOT, INK, DIM = "#26282c", "#d4d6d8", "#bcbfc3", "#f4f4f0", "#ffd400", "#de2016", "#000000", "#c3c6ca"
SCENE = ROOT / "work/_scene.png"                     # 첫 화면의 길바닥 그림 윗부분을 찍은 것 (tests/go_check.py --shot)
STAGE = ROOT / "work/_stage.png"                     # 첫 화면의 모형 지도를 찍은 것 (같은 점검이 함께 찍는다)
ZONE_M = 300                                         # 정문에서 300m: 어린이보호구역 지정 기준 거리
W, H, LEFT, WIDE = 1200, 630, 60, 1080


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
    if "\n" in text:                                         # 나눌 자리를 page_meta.py 가 정해 둔 글
        return text.split("\n")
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


def palette():
    """화면의 색과, 그 색들이 맞닿는 자리의 중간색만 담은 색 판. 그림마다 따로 뽑으면 작게 나온 빨강이 다른 색에 묻힌다"""
    rgb = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    pairs = [(ROAD, PAINT), (ROAD, SIGN), (ROAD, HOT), (ROAD, PAVE), (PAVE, HOT), (INK, SIGN), (INK, PAINT), (ROAD, DIM), (ROAD, INK), (PAVE, INK), (PAINT, HOT), (INK, "#ffffff"), ("#ffffff", HOT)]
    cols = [rgb(c) for c in (ROAD, PAVE, JOINT, PAINT, SIGN, HOT, INK, DIM, "#ffffff", "#8b9097", "#1b1b1b")]
    for a, b in pairs:
        a, b = rgb(a), rgb(b); cols += [tuple(round(x + (y - x) * i / 8) for x, y in zip(a, b)) for i in range(1, 8)]
    cols = list(dict.fromkeys(cols))[:256]; im = Image.new("P", (1, 1)); im.putpalette([v for c in cols for v in c] + list(cols[0]) * (256 - len(cols)))
    return im


def fitted(d, text, size, least, width):
    """한 줄에 들어갈 만큼만 글자를 줄인다. least 까지 줄여도 넘치면 두 줄."""
    if "\n" in text:
        return font(least), least, text.split("\n")
    while size > least and d.textlength(text, font=font(size)) > width:
        size -= 2
    f = font(size)
    return f, size, [text] if d.textlength(text, font=f) <= width else wrap(d, text, f, width, 2)


def tag(d, x, y, text="학원 가는 길", size=30):
    """노란 표지판에 검은 글자"""
    f = font(size); w = d.textlength(text, font=f)
    d.rectangle([x, y, x + w + 32, y + size + 20], fill=SIGN)
    d.text((x + 16, y + 7), text, font=f, fill=INK)
    return x + w + 32


def kid(d, x, y, k):
    """위에서 본 아이(오른쪽으로 걷는다): 노란 책가방, 머리, 신발. 화면의 길바닥 그림에 있는 아이와 같은 모양"""
    q = lambda *v: [n * k for n in v]; w = lambda n: max(1, round(n * k))
    for dy in (-7, 7):
        d.ellipse(q(x + 14, y + dy - 4, x + 27, y + dy + 4), fill="#ffffff", outline=INK, width=w(1.5))
    d.ellipse(q(x - 2, y - 11, x + 20, y + 11), fill="#1b1b1b")
    d.rounded_rectangle(q(x - 22, y - 15, x + 6, y + 15), 6 * k, fill=SIGN, outline=INK, width=w(2))
    d.ellipse(q(x - 17, y - 9, x + 1, y + 9), fill="#ffffff", outline=HOT, width=w(2.6))
    f = font(max(6, round(9 * k))); tw = d.textlength("30", font=f); d.text(((x - 8) * k - tw / 2, (y - 6.4) * k), "30", font=f, fill=INK)


def strip(im, road, k=2):
    """그 길을 옆으로 눕힌 길바닥 그림. 왼쪽이 정문, 오른쪽이 학원이다. road = {"meta": site/roadpaint.py 의 meta, "m": [가장 짧은 길 m, 돌아가는 길 m]}"""
    meta = road["meta"]; two = "safe" in meta
    x0, x1, lane, gap = 188, 1012, 56 if two else 78, 82
    ya = 432 if two else 470                                  # 가장 짧은 길의 가운데 높이
    s = (x1 - x0) / (meta["y1"] - meta["y0"])                 # 세로로 그린 길을 그대로 옆으로 눕힌다
    ca, cb = meta["short"]["at"][0][0], max(q[0] for q in (meta["safe"]["at"] if two else [[1, 0, 0]]))
    P = lambda q: (x0 + (q[1] - meta["y0"]) * s, ya + ((q[0] - ca) / (cb - ca) * gap if two else 0))
    big = im.resize((W * k, H * k)); d = ImageDraw.Draw(big)
    lanes = [[(*P(q), q[2]) for q in meta[n]["at"]] for n in (("safe", "short") if two else ("short",))]

    def at(ln, m):                                            # 정문에서 m 만큼 간 자리
        for a, b in zip(ln, ln[1:]):
            if m <= b[2]:
                f = (m - a[2]) / ((b[2] - a[2]) or 1); return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
        return ln[-1][:2]

    def part(ln, m0, m1):                                     # m0 ~ m1 의 토막
        return [at(ln, m0)] + [q[:2] for q in ln if m0 < q[2] < m1] + [at(ln, m1)]

    def paint(pts, color, w):
        d.line([(x * k, y * k) for x, y in pts], fill=color, width=w * k, joint="curve")
    for ln in lanes:
        paint([q[:2] for q in ln], PAVE, lane)
    for ln, n in zip(lanes, ("safe", "short") if two else ("short",)):
        for m in range(5, int(ln[-1][2]), 5):                 # 5m 마다 줄눈
            (ax, ay), (bx, by) = at(ln, m - 0.5), at(ln, m + 0.5); l = math.hypot(bx - ax, by - ay) or 1; nx, ny = -(by - ay) / l * lane / 2, (bx - ax) / l * lane / 2
            d.line([((ax + nx) * k, (ay + ny) * k), ((ax - nx) * k, (ay - ny) * k)], fill=JOINT, width=k)
        for m0, m1 in meta[n]["hot"]:
            paint(part(ln, m0, m1), HOT, lane)
        for m0, wide in meta[n]["x"]:                         # 신호 없는 횡단보도: 보도가 끊기고 흰 줄
            x, y = at(ln, m0); w = max(16, wide * s * (meta["y1"] - meta["y0"]) / meta[n]["len"])
            d.rectangle([x * k, (y - lane / 2) * k, (x + w) * k, (y + lane / 2) * k], fill=ROAD)
            for i in range(2):
                bx = x + w * (0.25 + 0.5 * i); d.rectangle([(bx - 2.5) * k, (y - lane / 2) * k, (bx + 2.5) * k, (y + lane / 2) * k], fill=PAINT)
    for a, b in ((0, x0), (x1, W)):                           # 갈라지고 만나는 자리가 정문과 학원 밖으로 삐져나오지 않게
        d.rectangle([a * k, (ya - lane) * k, b * k, (ya + gap + lane) * k], fill=ROAD)
    for dy in (-1, 1):                                        # 정문의 문기둥
        y = ya + dy * (lane / 2 + 9); d.rectangle([(x0 - 6) * k, (y - 6) * k, (x0 + 12) * k, (y + 6) * k], fill=PAINT)
    u = lane / 46; kid(d, (x0 + 26 * u) / u, ya / u, k * u)
    im = big.resize((W, H), Image.LANCZOS); d = ImageDraw.Draw(im)
    f = font(25)
    for text, x, tone in (("정문", x0 - 14, SIGN), ("학원", x1 + 14, PAINT)):
        w = d.textlength(text, font=f) + 24; x = x - w if tone == SIGN else x
        d.rectangle([x, ya - 22, x + w, ya + 22], fill=tone, outline=INK, width=2); d.text((x + 12, ya - 15), text, font=f, fill=INK)
    f = font(25)
    d.text((x0 + (120 if two else 60), ya - lane / 2 - 40), f"가장 짧은 길 {road['m'][0]}m", font=f, fill=PAINT)
    if two:
        text = f"돌아가는 길 {road['m'][1]}m"; mx = sum(P(q)[0] for q in meta["safe"]["at"] if q[0] >= cb - 1) / max(1, sum(q[0] >= cb - 1 for q in meta["safe"]["at"]))
        w = d.textlength(text, font=f); d.text((min(max(mx - w / 2, x0), x1 - w), ya + gap + lane / 2 + 8), text, font=f, fill=SIGN)
    return im


def walks(im, lines, box, k=2):
    """정문에서 나가는 길 전부. lines = [[(x m, y m, 단계), …], …], 첫 점이 정문(원점)"""
    bx, by, w, h = box
    big = Image.new("RGB", (w * k, h * k), ROAD); d = ImageDraw.Draw(big); pw, ph = w * k, h * k
    xs = [q[0] for ln in lines for q in ln] + [0]; ys = [q[1] for ln in lines for q in ln] + [0]
    pad = 110
    x0, x1, y0, y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    if (x1 - x0) / pw < (y1 - y0) / ph:                       # 틀에 맞춰 좁은 쪽을 넓힌다
        mid = (x0 + x1) / 2; half = (y1 - y0) / ph * pw / 2; x0, x1 = mid - half, mid + half
    else:
        mid = (y0 + y1) / 2; half = (x1 - x0) / pw * ph / 2; y0, y1 = mid - half, mid + half
    s = pw / (x1 - x0); P = lambda q: ((q[0] - x0) * s, ph - (q[1] - y0) * s)
    gx, gy = P((0, 0)); r = ZONE_M * s
    for a in range(0, 360, 6):                                # 정문에서 300m: 점선 원
        d.arc([gx - r, gy - r, gx + r, gy + r], a, a + 2.6, fill="#8b9097", width=2 * k)
    for width, tone in ((9, INK), (5, SIGN)):
        for ln in lines:
            d.line([P(q) for q in ln], fill=tone, width=width * k, joint="curve")
    for ln in lines:                                          # 사고 위험 상위 3% 구간
        for a, b in zip(ln, ln[1:]):
            if max(a[2], b[2]) == 3:
                d.line([P(a), P(b)], fill=HOT, width=9 * k)
    for ln in lines:                                          # 학원
        ex, ey = P(ln[-1]); t = 8 * k; d.ellipse([ex - t, ey - t, ex + t, ey + t], fill=SIGN, outline=INK, width=3 * k)
    t = 11 * k; d.rectangle([gx - t, gy - t, gx + t, gy + t], fill=SIGN, outline=INK, width=4 * k)
    im.paste(big.resize((w, h), Image.LANCZOS), (bx, by)); d = ImageDraw.Draw(im); f = font(24)
    tw = d.textlength("정문", font=f) + 18; lx = bx + min(max(gx / k - tw / 2, 6), w - tw - 6); ly = by + max(gy / k - 60, 6)
    d.rectangle([lx, ly, lx + tw, ly + 38], fill=SIGN, outline=INK, width=2); d.text((lx + 9, ly + 5), "정문", font=f, fill=INK)


def tiles(im, n, hot, box):
    """위치를 찾은 학원 n곳을 보도블록 n장으로. 문 앞이 사고 위험 상위 3%인 hot 장만 붉다"""
    x, y, w, h = box; size = 64
    while size > 8 and math.ceil(n / (w // size)) * size > h:
        size -= 1
    cols = w // size; g = 3 if size >= 24 else 2 if size >= 14 else 1; d = ImageDraw.Draw(im)
    for i in range(n):
        a, b = x + (i % cols) * size, y + (i // cols) * size
        d.rectangle([a, b, a + size - g - 1, b + size - g - 1], fill=HOT if i < hot else PAVE)


def home(b, week, art):
    """첫 화면: 모형 위의 두 길에 물음을 크게 적는다"""
    src = f"출처: GenRank.com · {week} 주 측정 · GROV 보행 위험 격자"
    if art.get("stage"):
        im = Image.open(art["stage"]).convert("RGB").resize((W, H), Image.LANCZOS); d = ImageDraw.Draw(im)
        q = ("어느 길이", "덜 위험할까") if art.get("ask") else ("학원까지,", "어떤 길일까"); f = font(92); x, y = 44, 40
        w = max(d.textlength(ln, font=f) for ln in q)
        f3 = font(26); rows = wrap2(d, b, f3, 520); tall = 96 + 98 * 2 + 24 + 38 * len(rows) + 16
        d.rectangle([x, y, x + w + 60, y + tall], fill=INK); tag(d, x + 30, y + 28, size=26)
        for i, ln in enumerate(q):
            d.text((x + 30, y + 90 + i * 98), ln, font=f, fill=SIGN)
        for i, ln in enumerate(rows):
            d.text((x + 30, y + 96 + 98 * 2 + 20 + 38 * i), ln, font=f3, fill=PAINT)
        f4 = font(18, False); rows = ([art["cap"]] if art.get("cap") else []) + [src + " · 지도 © OpenStreetMap contributors · OpenFreeMap"]
        w = max(d.textlength(ln, font=f4) for ln in rows); y = H - 14 - 26 * len(rows)
        d.rectangle([x, y - 6, x + w + 24, H - 10], fill=INK)
        for i, ln in enumerate(rows):
            d.text((x + 12, y + 26 * i - 1), ln, font=f4, fill=DIM)
        return im.convert("P", palette=Image.ADAPTIVE, colors=200)
    im = Image.new("RGB", (W, H), ROAD); d = ImageDraw.Draw(im); wide = WIDE
    if art.get("scene"):
        sc = Image.open(art["scene"]).convert("RGB"); w = 440
        im.paste(sc.resize((w, round(sc.height * w / sc.width)), Image.LANCZOS).crop((0, 0, w, 608)), (W - 40 - w, 22)); wide = W - 40 - w - 90
    tag(d, LEFT, 54, size=34); f = font(104); y = 138
    for ln in ("어느 길이", "덜 위험할까") if art.get("ask") else ("학원까지,", "어떤 길일까"):
        d.text((LEFT, y), ln, font=f, fill=SIGN); y += 118
    f3 = font(29, False); y += 30
    for ln in wrap2(d, b, f3, wide):
        d.text((LEFT, y), ln, font=f3, fill=PAINT); y += 40
    f4 = font(20, False); rows = ([art["cap"]] if art.get("cap") else []) + [src]; y = 606 - 29 * len(rows)
    for ln in rows:
        d.text((LEFT, y), wrap(d, ln, f4, wide, 1)[0], font=f4, fill=DIM); y += 30
    return im.convert("P", palette=Image.ADAPTIVE, colors=96)


def card(a, b, c, week, art=None):
    """글 세 줄과 그림 한 장: a 제목 · b 한 줄 · c 그 페이지의 숫자"""
    art = art or {}
    if "scene" in art:
        return home(b, week, art)
    im = Image.new("RGB", (W, H), ROAD); wide = WIDE
    if art.get("lines"):
        walks(im, art["lines"], (600, 0, 600, H)); wide = 520
    elif art.get("road"):
        im = strip(im, art["road"])
    elif art.get("tiles"):
        tiles(im, *art["tiles"], (LEFT, 372, WIDE, 190))
    d = ImageDraw.Draw(im); tag(d, LEFT, 48)
    f1, size, rows = fitted(d, a, 64, 44, wide); y = 122
    for ln in rows:
        d.text((LEFT, y), ln, font=f1, fill=PAINT); y += round(size * 1.28)
    f2 = font(30, False); y += 6
    for ln in wrap2(d, b, f2, wide):
        d.text((LEFT, y), ln, font=f2, fill=DIM); y += 42
    if c:
        y += 8; f3, size, rows = fitted(d, c, 40, 34 if wide == WIDE else 32, wide)
        for ln in rows:
            d.text((LEFT, y), ln, font=f3, fill=SIGN); y += round(size * 1.32)
    if not any(art.get(k) for k in ("lines", "road", "tiles")):      # 그림이 없는 페이지: 차선 한 줄
        for x in range(0, W, 104):
            d.rectangle([x, 520, x + 60, 527], fill=PAINT)
    f4 = font(20, False); src = [f"출처: GenRank.com · {week} 주 측정", "GROV 보행 위험 격자 · © OpenStreetMap"]
    for i, ln in enumerate(src if wide < WIDE else [" · ".join(src)]):
        d.text((LEFT, 588 - (28 * (1 - i) if wide < WIDE else 0)), ln, font=f4, fill=DIM)
    return im.quantize(palette=palette(), dither=Image.Dither.NONE)


def render(args):
    name, (a, b, c), art, week, out = args
    card(a, b, c, week, art).save(f"{out}/{name}.png", optimize=True)


def main():
    import multiprocessing as mp
    week = json.load(open(ROOT / "work/facts.json"))["week"]
    items = [(x[0], x[1], x[2] if len(x) > 2 else None) for x in json.load(open(ROOT / "work/og.json", encoding="utf-8"))]
    items.append(("none", ["학원 가는 길", "AI가 추천한 학원까지, 아이가 걷는 길", ""], None))
    for i, (n, t, art) in enumerate(items):                  # 첫 화면: 찍어 둔 모형이나 길바닥 그림과 함께, 없으면 글만
        if art and "scene" in art:
            items[i] = (n, t, dict(art, scene=str(SCENE) if SCENE.exists() else "", stage=str(STAGE) if STAGE.exists() else ""))
    if "--home" in sys.argv:
        items = [x for x in items if x[2] and "scene" in x[2]]
    out = ROOT / "dist/og"; out.mkdir(parents=True, exist_ok=True)
    unpack_fonts()
    with mp.Pool() as pool:
        pool.map(render, [(n, t, art, week, str(out)) for n, t, art in items], chunksize=64)
    count = lambda k: sum(1 for x in items if x[2] and x[2].get(k))
    print("og images", len(items), "· 길바닥 그림", count("road"), "· 길 전부", count("lines"), "· 보도블록", count("tiles"), "· 첫 화면", "모형" if count("stage") else "길바닥" if count("scene") else "글만")


if __name__ == "__main__":
    main()
