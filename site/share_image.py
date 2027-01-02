#!/usr/bin/env python3
"""work/og.json -> dist/og/*.png : 링크를 공유했을 때 미리보기에 나오는 이미지(1200×630)를 페이지마다 만듭니다.

  python site/share_image.py           (site/render.py, view3d/assemble.py를 실행한 다음)

글 세 줄(제목, 요약, 주요 숫자)은 site/page_meta.py에서 정하고, 페이지의 데이터를 그림으로 함께 넣습니다.
  - 학원   가장 가까운 학교 정문에서 학원까지, 두 경로를 같은 축척의 막대로 비교(화면의 막대와 같은 값: site/compare.py의 meta)
  - 학교   정문에서 AI 추천 학원까지 가는 모든 경로. 빨간색은 사고 위험 상위 3% 구간
  - 질문, 지역, 과목   위치가 확인된 학원 하나를 네모 하나로 표시하고, 학원 앞이 사고 위험 상위 3%인 곳을 빨간색으로 표시
  - 첫 화면, 아이 눈높이   화면을 촬영한 이미지(site/home-share.png, site/eye-share.png. tools/shots.py에서 촬영)
그 밖의 페이지는 글만 넣습니다. 색과 글꼴은 화면과 같습니다(site/assets/style.css의 :root, Pretendard).
"""
import json, math, pathlib, tarfile
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / "work/_fonts"                      # typeface/pretendard-ttf.tar.gz의 압축을 푸는 위치(화면과 같은 글꼴)
PAPER, INK, INK2, INK3, LINE, FOG, SAFE, HOT, WAY, CELL = "#ffffff", "#14202b", "#45525e", "#5f6c77", "#dfe5e9", "#f3f6f7", "#007a50", "#d92d20", "#8996a1", "#cfd7dc"
ZONE_M = 300                                         # 정문에서 300m: 어린이보호구역 지정 기준 거리
W, H, LEFT, WIDE = 1200, 630, 64, 1072


def unpack_fonts():
    if not (FONT_DIR / "Pretendard-Bold.ttf").exists():
        FONT_DIR.mkdir(parents=True, exist_ok=True)
        with tarfile.open(ROOT / "typeface/pretendard-ttf.tar.gz") as tar:
            tar.extractall(FONT_DIR, filter="data")


def font(size, bold=True):
    return ImageFont.truetype(str(FONT_DIR / ("Pretendard-Bold.ttf" if bold else "Pretendard-Regular.ttf")), size)


def wrap(d, text, f, width, lines=2):
    """단어 단위로 줄을 바꿉니다(‘3%’나 ‘300m 밖’이 나뉘지 않도록). 한 단어가 줄보다 길면 글자 단위로 자르고, 넘치면 끝에 ‘…’를 붙입니다.
    마지막 줄에 짧은 단어 하나만 남으면 앞줄의 마지막 단어를 내려 보냅니다."""
    out, cur = [], ""
    for word in text.split(" "):
        trial = (cur + " " + word).strip()
        if d.textlength(trial, font=f) <= width:
            cur = trial
            continue
        if cur:
            out.append(cur); cur = ""
        while d.textlength(word, font=f) > width:            # 줄보다 긴 단어(긴 상호명)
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
    """두 줄로 나눕니다. 한 줄에 들어가면 한 줄, 아니면 ‘ · ’에서 먼저 나누고(‘경기 / 일산’처럼 나뉘지 않도록), 그래도 안 되면 두 줄의 길이가 가장 비슷해지는 곳에서 나눕니다."""
    if "\n" in text:                                         # page_meta.py에서 나눌 위치를 정해 둔 글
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
    """화면의 색과 그 중간색만 담은 팔레트를 만듭니다. 그림마다 따로 만들면 작게 나온 빨간색이 다른 색으로 바뀔 수 있습니다."""
    rgb = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)); cols = [rgb(c) for c in (PAPER, INK, INK2, INK3, LINE, FOG, SAFE, HOT, WAY, CELL)]
    for a, b in ((PAPER, INK), (PAPER, INK2), (PAPER, INK3), (PAPER, SAFE), (PAPER, HOT), (FOG, INK), (FOG, WAY), (FOG, HOT), (FOG, SAFE), (WAY, HOT), (WAY, INK), (SAFE, INK), (PAPER, WAY), (PAPER, CELL), (HOT, INK)):
        a, b = rgb(a), rgb(b); cols += [tuple(round(x + (y - x) * i / 9) for x, y in zip(a, b)) for i in range(1, 9)]
    cols = [c for c in dict.fromkeys(cols) if c == (255, 255, 255) or min(c) < 244][:256]; im = Image.new("P", (1, 1)); im.putpalette([v for c in cols for v in c] + list(cols[0]) * (256 - len(cols)))
    return im


def fitted(d, text, size, least, width):
    """한 줄에 들어가도록 글자를 줄입니다. least까지 줄여도 넘치면 두 줄로 나눕니다."""
    if "\n" in text:
        return font(least), least, text.split("\n")
    while size > least and d.textlength(text, font=font(size)) > width:
        size -= 2
    f = font(size)
    return f, size, [text] if d.textlength(text, font=f) <= width else wrap(d, text, f, width, 2)


def logo(im, x, y, size=44):
    """왼쪽 위의 이름: 정문(동그라미)에서 학원(네모)까지 이어진 초록 길"""
    k = 4; b = Image.new("RGBA", (26 * size * k // 26, 26 * size * k // 26), (255, 255, 255, 0)); d = ImageDraw.Draw(b); q = size * k / 26
    d.line([(6 * q, 20 * q), (6 * q, 11 * q)], fill=SAFE, width=round(4.4 * q)); d.arc([(6 - 2.2) * q, (7 - 2.2) * q, (14 + 2.2) * q, (15 + 2.2) * q], 180, 270, fill=SAFE, width=round(4.4 * q)); d.line([(10 * q, 7 * q), (20 * q, 7 * q)], fill=SAFE, width=round(4.4 * q))
    d.ellipse([1.4 * q, 15.4 * q, 10.6 * q, 24.6 * q], fill=INK); d.rectangle([15.6 * q, 2.6 * q, 23.8 * q, 10.8 * q], fill=INK); b = b.resize((size, size), Image.LANCZOS); im.paste(b, (x, y), b)
    ImageDraw.Draw(im).text((x + size + 12, y + size / 2), "학원 가는 길", font=font(30), fill=INK, anchor="lm")


def bars(im, road, y, k=3):
    """두 경로를 같은 축척의 막대로: 길이는 걷는 거리, 빨강은 사고 위험 구간, 줄무늬는 신호등 없는 횡단보도. road = {"meta": site/compare.py의 meta, "m": [최단경로 m, 안전경로 m]}"""
    meta = road["meta"]; rows = [n for n in ("safe", "short") if n in meta]; top = max(meta[n]["len"] for n in rows); T = 30
    for n in rows:
        r = meta[n]; w = WIDE * r["len"] / top; s = w / r["len"]; d = ImageDraw.Draw(im); m = road["m"][1 if n == "safe" else 0]
        name = "안전경로" if n == "safe" else "최단경로"; f = font(30); d.text((LEFT, y), name, font=f, fill=INK); x = LEFT + d.textlength(name, font=f) + 14; d.text((x, y), f"{m:,}m", font=font(30, False), fill=INK2)
        tail = f"위험 구간 {r['l3']}m"; d.text((LEFT + WIDE - d.textlength(tail, font=f), y), tail, font=f, fill=HOT if r["l3"] else SAFE)
        b = Image.new("RGB", (WIDE * k, (T + 12) * k), PAPER); e = ImageDraw.Draw(b); t0, t1 = 6 * k, (T + 6) * k; mask = Image.new("L", b.size, 0); ImageDraw.Draw(mask).rounded_rectangle([0, t0, w * k, t1], T * k // 2, fill=255)
        c = Image.new("RGB", b.size, SAFE if n == "safe" else WAY); g = ImageDraw.Draw(c)
        for a, z in r["hot"]: g.rectangle([a * s * k, t0, z * s * k, t1], fill=HOT)
        b.paste(c, (0, 0), mask)
        for q in r["x"]:      # 신호등 없는 횡단보도
            x = min(max(q[0] * s, 12), w - 12) * k; e.rounded_rectangle([x - 13 * k, 0, x + 13 * k, (T + 12) * k], 5 * k, fill=PAPER)
            for i in range(3): e.rectangle([x + (-9.5 + 7 * i) * k, 3 * k, x + (-5 + 7 * i) * k, (T + 9) * k], fill=INK)
        im.paste(b.resize((WIDE, T + 12), Image.LANCZOS), (LEFT, y + 42)); y += 104


def walks(im, lines, box, k=2):
    """정문에서 출발하는 모든 경로를 그립니다. lines = [[(x m, y m, 등급), …], …], 첫 점이 정문(원점)입니다."""
    bx, by, w, h = box
    big = Image.new("RGB", (w * k, h * k), FOG); d = ImageDraw.Draw(big); pw, ph = w * k, h * k
    xs = [q[0] for ln in lines for q in ln] + [0]; ys = [q[1] for ln in lines for q in ln] + [0]; pad = 90
    x0, x1, y0, y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    if (x1 - x0) / pw < (y1 - y0) / ph:                       # 비율에 맞춰 좁은 쪽을 넓힘
        mid = (x0 + x1) / 2; half = (y1 - y0) / ph * pw / 2; x0, x1 = mid - half, mid + half
    else:
        mid = (y0 + y1) / 2; half = (x1 - x0) / pw * ph / 2; y0, y1 = mid - half, mid + half
    s = pw / (x1 - x0); P = lambda q: ((q[0] - x0) * s, ph - (q[1] - y0) * s); gx, gy = P((0, 0)); r = ZONE_M * s
    for a in range(0, 360, 5): d.arc([gx - r, gy - r, gx + r, gy + r], a, a + 2.4, fill="#b9c3ca", width=2 * k)      # 정문에서 300m: 점선 원
    for ln in lines: d.line([P(q) for q in ln], fill=WAY, width=6 * k, joint="curve")
    for ln in lines:                                          # 사고 위험 상위 3% 구간
        for a, b in zip(ln, ln[1:]):
            if max(a[2], b[2]) == 3: d.line([P(a), P(b)], fill=HOT, width=8 * k); [d.ellipse([x - 4 * k, y - 4 * k, x + 4 * k, y + 4 * k], fill=HOT) for x, y in (P(a), P(b))]
    for ln in lines: ex, ey = P(ln[-1]); t = 10 * k; d.ellipse([ex - t, ey - t, ex + t, ey + t], fill=INK, outline=PAPER, width=3 * k)      # 학원
    t = 13 * k; d.ellipse([gx - t, gy - t, gx + t, gy + t], fill=PAPER, outline=INK, width=6 * k)      # 정문
    im.paste(big.resize((w, h), Image.LANCZOS), (bx, by)); d = ImageDraw.Draw(im); f = font(24)
    tw = d.textlength("정문", font=f) + 26; lx = bx + min(max(gx / k - tw / 2, 8), w - tw - 8); ly = by + max(gy / k - 64, 8)
    d.rounded_rectangle([lx, ly, lx + tw, ly + 42], 8, fill=INK); d.text((lx + tw / 2, ly + 21), "정문", font=f, fill=PAPER, anchor="mm")


def tiles(im, n, hot, box, k=3):
    """위치가 확인된 학원 n곳을 네모 n개로 그립니다. 학원 앞이 사고 위험 상위 3%인 hot개만 빨간색입니다."""
    x, y, w, h = box; size = 74
    while size > 8 and math.ceil(n / (w // size)) * size > h: size -= 1
    cols = w // size; g = max(2, size // 9); b = Image.new("RGB", (w * k, h * k), PAPER); d = ImageDraw.Draw(b)
    for i in range(n):
        p, q = (i % cols) * size * k, (i // cols) * size * k; d.rounded_rectangle([p, q, p + (size - g) * k, q + (size - g) * k], max(1, size // 9) * k, fill=HOT if i < hot else CELL)
    im.paste(b.resize((w, h), Image.LANCZOS), (x, y))


def card(a, b, c, week, art=None):
    """글 세 줄과 그림 한 장을 배치합니다: a 제목, b 요약, c 주요 숫자"""
    art = art or {}
    if art.get("file") and (ROOT / art["file"]).exists():      # 미리 촬영해 둔 이미지(첫 화면, 아이 눈높이)
        return Image.open(ROOT / art["file"]).convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=240)
    im = Image.new("RGB", (W, H), PAPER); wide = WIDE
    if art.get("lines"): walks(im, art["lines"], (620, 0, 580, H)); wide = 520
    elif art.get("road"): bars(im, art["road"], 372 if "safe" in art["road"]["meta"] else 426)
    elif art.get("tiles"): tiles(im, *art["tiles"], (LEFT, 352, WIDE, 210))
    logo(im, LEFT, 46); d = ImageDraw.Draw(im); y = 124; plain = not any(art.get(k) for k in ("lines", "road", "tiles"))
    f1, size, rows = fitted(d, a, 76 if plain else 62, 44, wide); y += 60 if plain else 0
    for ln in rows: d.text((LEFT, y), ln, font=f1, fill=INK); y += round(size * 1.28)
    f2 = font(30, False); y += 4
    for ln in wrap2(d, b, f2, wide): d.text((LEFT, y), ln, font=f2, fill=INK2); y += 42
    if c:
        y += 8; f3, size, rows = fitted(d, c, 38, 30 if wide < WIDE else 32, wide)
        for ln in rows: d.text((LEFT, y), ln, font=f3, fill=SAFE if art.get("road") and ("safe" in art["road"]["meta"] or not art["road"]["meta"]["short"]["l3"]) else INK); y += round(size * 1.34)
    f4 = font(20, False); y, m, day = map(int, week.split("-")); src = [f"출처: GenRank.com · {y}년 {m}월 {day}일 주 측정", "GROV 보행 위험 격자 · © OpenStreetMap contributors"]
    for i, ln in enumerate(src if wide < WIDE else [" · ".join(src)]): d.text((LEFT, 582 - (28 * (1 - i) if wide < WIDE else 0)), ln, font=f4, fill=INK3)
    return im.quantize(palette=palette(), dither=Image.Dither.NONE)


def render(args):
    name, (a, b, c), art, week, out = args
    card(a, b, c, week, art).save(f"{out}/{name}.png", optimize=True)


def main():
    import multiprocessing as mp
    week = json.load(open(ROOT / "work/facts.json"))["week"]
    items = [(x[0], x[1], x[2] if len(x) > 2 else None) for x in json.load(open(ROOT / "work/og.json", encoding="utf-8"))]
    items.append(("none", ["학원 가는 길", "AI가 추천한 학원까지, 우리 아이가 걸어갈 안전경로", ""], None))
    out = ROOT / "dist/og"; out.mkdir(parents=True, exist_ok=True)
    unpack_fonts()
    with mp.Pool() as pool:
        pool.map(render, [(n, t, art, week, str(out)) for n, t, art in items], chunksize=64)
    count = lambda k: sum(1 for x in items if x[2] and x[2].get(k))
    print("og images", len(items), "· 경로 비교", count("road"), "· 모든 경로", count("lines"), "· 학원 비율", count("tiles"), "· 촬영한 화면", count("file"))


if __name__ == "__main__":
    main()
