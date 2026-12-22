#!/usr/bin/env python3
"""work/*.json -> dist/ : 정적 사이트. 화면 내용이 전부 첫 HTML에 들어가도록 미리 만든다 (API 키는 여기서 읽지 않는다).

따로 열리는 주소:  /e/{학원}/ 학원(브랜드)   /q/{질문}/ 질문   /c/{종목}/ 종목(카테고리)   /r/{지역}/ 지역   /s/{학교}/ 학교
페이지마다 다른 제목 · 설명 · 공유 그림 글귀는 page_meta.py 가 만든다 (emit() 의 meta 인자).
그 밖에: 지도용 JSON(data/), sitemap.xml, robots.txt(전부 허용), 404, docs/pages-report.md(제목·설명 겹침 검사)."""
import json, os, re, math, gzip, hashlib, pathlib, shutil, collections, datetime, sys
from urllib.parse import quote
import numpy as np
import page_meta as M
from jinja2 import Environment, FileSystemLoader, select_autoescape
from pyproj import Transformer

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
SITE = os.environ.get("SITE_URL", "https://example.github.io/hakwon-gil").rstrip("/")
BASE = os.environ.get("BASE_PATH", "/" + SITE.split("/", 3)[3] if SITE.count("/") > 2 else "").rstrip("/")
GR = "https://www.genrank.com/ko-kr"
LEVEL = M.LEVEL
SIDO_SHORT = {"서울특별시": "서울", "부산광역시": "부산", "대구광역시": "대구", "인천광역시": "인천", "광주광역시": "광주",
              "대전광역시": "대전", "울산광역시": "울산", "세종특별자치시": "세종", "경기도": "경기", "강원특별자치도": "강원",
              "충청북도": "충북", "충청남도": "충남", "전북특별자치도": "전북", "전라남도": "전남", "경상북도": "경북",
              "경상남도": "경남", "제주특별자치도": "제주"}
LEAVES = ["services-education-english", "services-education-math", "services-education-art",
          "services-education-music", "services-fitness-martial-arts"]
T4326 = Transformer.from_crs(5179, 4326, always_xy=True)


def pct(a, n):
    return None if not n else round(100.0 * a / n, 1)


def uq(s):
    return quote(s, safe="")


def eul(word):
    """한글 받침에 맞춘 조사: ‘○○학원을’, ‘○○태권도를’. 한글로 끝나지 않으면 ‘을(를)’."""
    ch = word.rstrip(" )]”’\"'")[-1:] if word else ""
    if "가" <= ch <= "힣":
        return word + ("을" if (ord(ch) - 0xAC00) % 28 else "를")
    return word + "을(를)"


def school_where(addr):
    """학교 주소에서 시·도와 시·군·구까지만: ‘대전광역시 서구’, ‘경기도 수원시 장안구’."""
    t = (addr or "").split()
    return " ".join(t[:3] if len(t) > 2 and t[2][-1:] in "구군" else t[:2])


def region_label(slug, r):
    if r["parentName"]:
        return SIDO_SHORT.get(r["parentName"], r["parentName"]) + " " + (r["aliases"][0] if r["aliases"] else r["name"])
    return SIDO_SHORT.get(r["name"], r["name"])


def week_label(w):
    d = datetime.date.fromisoformat(w)
    return f"{d.year}년 {d.month}월 {d.day}일 주"


def sketch(place, route, w=340, h=210):
    """Inline SVG of one walk: risk cells, the shortest walk, the safer walk, the two ends."""
    lat0, lon0 = place["lat"], place["lon"]
    kx = 111320.0 * math.cos(math.radians(lat0)); ky = 110540.0

    def m(p):
        return ((p[0] - lon0) * kx, (p[1] - lat0) * ky)
    lines = [[m(p) + (p[2],) for p in route["shortLine"]]]
    if "safeLine" in route:
        lines.append([m(p) + (p[2],) for p in route["safeLine"]])
    xs = [p[0] for ln in lines for p in ln]; ys = [p[1] for ln in lines for p in ln]
    pad = 45
    x0, x1, y0, y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    s = min((w - 8) / (x1 - x0), (h - 8) / (y1 - y0))
    ox = (w - (x1 - x0) * s) / 2; oy = (h - (y1 - y0) * s) / 2

    def X(x): return round(ox + (x - x0) * s, 1)
    def Y(y): return round(h - oy - (y - y0) * s, 1)
    out = [f'<svg class="sketch" viewBox="0 0 {w} {h}" role="img" aria-label="{route["schoolName"]} 정문에서 {place["name"]}까지 걷는 길 약도">']
    cx0 = place["x"] - math.floor(place["x"] / 50) * 50; cy0 = place["y"] - math.floor(place["y"] / 50) * 50
    for dx, dy, lv in place.get("cells", []):
        if lv < 2:
            continue
        ax, ay = dx * 50 - cx0, dy * 50 - cy0
        if ax + 50 < x0 or ax > x1 or ay + 50 < y0 or ay > y1:
            continue
        out.append(f'<rect class="c{lv}" x="{X(ax)}" y="{Y(ay + 50)}" width="{round(50 * s, 1)}" height="{round(50 * s, 1)}"/>')
    if len(lines) > 1:
        out.append('<polyline class="safe" points="' + " ".join(f"{X(p[0])},{Y(p[1])}" for p in lines[1]) + '"/>')
    out.append('<polyline class="short" points="' + " ".join(f"{X(p[0])},{Y(p[1])}" for p in lines[0]) + '"/>')
    seg = []
    for a, b in zip(lines[0], lines[0][1:]):
        if max(a[2], b[2]) == 3:
            seg.append(f'M{X(a[0])},{Y(a[1])}L{X(b[0])},{Y(b[1])}')
    if seg:
        out.append(f'<path class="hot" d="{"".join(seg)}"/>')
    sx, sy = lines[0][0][0], lines[0][0][1]; ex, ey = lines[0][-1][0], lines[0][-1][1]
    out.append(f'<rect class="gate" x="{X(sx) - 5}" y="{Y(sy) - 5}" width="10" height="10"/><text x="{X(sx) + 8}" y="{Y(sy) + 4}">학교 정문</text>')
    out.append(f'<circle class="door" cx="{X(ex)}" cy="{Y(ey)}" r="6"/><text x="{X(ex) + 9}" y="{Y(ey) + 4}">학원</text>')
    bar = 100 * s
    out.append(f'<path class="scale" d="M10,{h - 10}h{round(bar, 1)}"/><text class="sc" x="10" y="{h - 14}">100m</text></svg>')
    return "".join(out)


def advice(r):
    s, tips = r["short"], []
    if s["l3"] >= 50:
        tips.append(f"가장 짧은 길로는 사고 위험 상위 3% 구간을 {s['l3']}m 걷습니다. 셔틀이 학교 앞에서 서는지, 내리는 곳이 학원 쪽 보도인지 물어보세요.")
    if s["unsig"]:
        tips.append(f"신호 없는 횡단보도를 {s['unsig']}번 건넙니다. 하원 때 건널목까지 인솔하는지 물어보세요.")
    if s["nosw"] >= 30:
        tips.append(f"보도가 없는 큰길 구간이 {s['nosw']}m 있습니다. 아이와 미리 걸어 보고 건너는 지점을 정해 두세요.")
    if "safe" in r:
        f = r["safe"]; gain = []
        if f["l3"] < s["l3"]:
            gain.append(f"위험 상위 3% 구간이 {s['l3']}m에서 {f['l3']}m로")
        if f["unsig"] < s["unsig"]:
            gain.append(f"신호 없는 횡단이 {s['unsig']}번에서 {f['unsig']}번으로")
        if not gain:
            gain.append(f"위험 상위 7% 구간이 {s['l2']}m에서 {f['l2']}m로")
        cost = f" 대신 상위 7% 구간은 {s['l2']}m에서 {f['l2']}m로 늘어납니다." if f["l3"] < s["l3"] and f["l2"] > s["l2"] else ""
        tips.append(f"{max(0, f['len'] - s['len'])}m 돌아가면 {', '.join(gain)} 줄어듭니다.{cost} 점선 길로 한 번 같이 걸어 보세요.")
    if not tips:
        tips.append("가장 짧은 길에 위험 상위 3% 구간과 신호 없는 횡단이 없습니다. 그래도 첫 주는 같이 걸어 보세요.")
    return tips


def report_meta(metas, week):
    """제목·설명이 페이지마다 다른지 세어 docs/pages-report.md 에 적는다 (겹치면 빌드 로그에도 찍는다)."""
    kinds = [("/e/", "학원(브랜드)"), ("/s/", "학교"), ("/q/", "질문"), ("/r/", "지역"), ("/c/", "종목(카테고리)")]
    titles = collections.Counter(t for _, t, _ in metas); descs = collections.Counter(d for _, _, d in metas)
    dup_t = sum(c for c in titles.values() if c > 1); dup_d = sum(c for c in descs.values() if c > 1)
    out = ["# 페이지별 제목 · 설명 점검", "",
           "`pipeline/build_site.py` 가 빌드할 때마다 다시 쓰는 파일입니다. 글귀는 `pipeline/page_meta.py` 가 페이지의 데이터로 만듭니다.", "",
           f"- 측정 주: {week}", f"- 페이지: {len(metas):,}쪽 (404 제외), 전부 `sitemap.xml` 에 있음",
           f"- 서로 다른 제목: {len(titles):,}개 · 제목이 겹치는 페이지: {dup_t}쪽",
           f"- 서로 다른 설명: {len(descs):,}개 · 설명이 겹치는 페이지: {dup_d}쪽",
           "- 공유 그림(og:image): 페이지마다 한 장, `pipeline/build_og.py` 가 아래 제목의 숫자를 그대로 그림", "",
           "| 종류 | 쪽 수 | 예 | 제목 | 설명 |", "|---|---|---|---|---|"]
    for pre, ko in kinds:
        rows = [m for m in metas if m[0].startswith(pre) and len(m[0]) > len(pre)]
        if rows:
            p, t, d = rows[len(rows) // 2]
            out.append(f"| {ko} | {len(rows):,} | `{p}` | {t.replace('|', '·')} | {d} |")
    p, t, d = next(m for m in metas if m[0] == "/")
    out.append(f"| 첫 화면 | 1 | `/` | {t} | {d} |")
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs/pages-report.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    if dup_t or dup_d:
        print("duplicate titles:", [t for t, c in titles.items() if c > 1][:5], "duplicate descriptions:", [d for d, c in descs.items() if c > 1][:5])
    print(f"meta: pages={len(metas)} titles={len(titles)} descriptions={len(descs)}")


def main():
    snap = json.load(open(ROOT / "work/snapshot.json", encoding="utf-8"))
    R = json.load(open(ROOT / "work/routes.json", encoding="utf-8"))
    F = json.load(open(ROOT / "work/facts.json", encoding="utf-8"))
    week = snap["week"]; regions = snap["regions"]
    sp = ROOT / "work/status.json"
    status = json.load(open(sp)) if sp.exists() else {"at": week, "asked": 0, "received": 0, "notFound": 0, "ok": True, "lastHttp": 200, "tried": None}
    for slug, r in regions.items():
        r["label"] = region_label(slug, r); r["slug"] = slug
    models = snap["models"]
    schools_all = json.load(gzip.open(ROOT / "inputs/schools.json.gz", "rt", encoding="utf-8"))
    gates = np.load(ROOT / "inputs/school_gates.npz")
    sid_xy = {}
    for x, y, f in zip(gates["x"].tolist(), gates["y"].tolist(), gates["facility"].tolist()):
        sid_xy.setdefault(schools_all[str(f)]["id"], (x, y))
    sch_meta = {v["id"]: v for v in schools_all.values()}

    # ---- places
    q_text = {q["slug"]: q["text"] for q in snap["questions"]}
    places, used = [], set()
    for p in R["places"]:
        v0 = p["venues"][0]
        slug = v0["slug"]
        pid = hashlib.sha1(f"{slug}|{p['lat']}|{p['lon']}".encode()).hexdigest()[:10]
        if slug in used:
            slug = f"{slug}-{pid[:4]}"
        used.add(slug)
        ms = []
        for v in p["venues"]:
            for m in v["models"]:
                if m not in ms:
                    ms.append(m)
        p.update(pid=pid, slug=slug, name=v0["name"], region=v0["region"], regionLabel=regions[v0["region"]]["label"],
                 leaves=sorted({v["leafKo"] for v in p["venues"]}), models=ms, addr=v0["addr"], store=v0["store"],
                 match=v0["match"], adult=any(v["adult"] for v in p["venues"]), new=any(v["new"] for v in p["venues"]),
                 m4=max(v["m4"] for v in p["venues"]), t4=max(v["t4"] for v in p["venues"]),
                 url=f"{BASE}/e/{uq(slug)}/")
        toks = (v0["addr"] or "").split()
        p["dong"] = next((t for t in toks[2:5] if t[-1:] in "동읍면가리"), "")
        p["qs"] = [{"slug": v["question"], "text": q_text[v["question"]], "leafKo": v["leafKo"], "models": v["models"],
                    "m4": v["m4"], "t4": v["t4"], "eslug": v["slug"]} for v in p["venues"]]
        for r in p["routes"]:
            r["svg"] = sketch(p, r); r["tips"] = advice(r)
            r["schoolUrl"] = f"{BASE}/s/{r['school']}/"
        places.append(p)
    by_pid = {p["pid"]: p for p in places}

    # ---- schools
    schools = collections.defaultdict(list)
    for p in places:
        for r in p["routes"]:
            schools[r["school"]].append((p, r))
    # ---- questions
    q_places = collections.defaultdict(list)
    for p in places:
        for v in p["venues"]:
            q_places[v["question"]].append(p)
    located = {(v["question"], v["eid"]) for p in places for v in p["venues"]}

    env = Environment(loader=FileSystemLoader(str(ROOT / "site/templates")), autoescape=select_autoescape(["html"]))
    env.filters["eul"] = eul
    env.globals.update(base=BASE, site=SITE, GR=GR, week=week, weekLabel=week_label(week), LEVEL=LEVEL, uq=uq, pct=pct,
                       models=models, nModels=len(models), built=datetime.date.today().isoformat())
    keep = ROOT / "work/_og_keep"
    if (DIST / "og").exists() and os.environ.get("KEEP_OG"):
        shutil.move(str(DIST / "og"), str(keep))
    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "data/p").mkdir(parents=True); (DIST / "data/s").mkdir(parents=True)
    if keep.exists():
        shutil.move(str(keep), str(DIST / "og"))
    else:
        (DIST / "og").mkdir()
    shutil.copytree(ROOT / "site/assets", DIST / "assets")
    pages, ogs = [], []

    metas = []

    def emit(path, tpl, meta, crumbs, **ctx):
        """페이지 한 장. meta = page_meta 의 (제목, 설명, 공유 그림 세 줄) — 페이지마다 다르다."""
        title, desc, og_lines = meta
        og = hashlib.sha1(path.encode()).hexdigest()[:12]
        ogs.append((og, og_lines)); metas.append((path, title, desc))
        ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + u} for i, (n, u) in enumerate(crumbs)]}
        html = env.get_template(tpl).render(title=title, desc=desc, path=path, og=og, crumbs=crumbs,
                                            jsonld=json.dumps(ld, ensure_ascii=False), **ctx)
        out = DIST / path.strip("/") / "index.html" if path != "/" else DIST / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding="utf-8")
        pages.append(path)

    W = F["walks"]; A = F["groups"]["all"]
    head = {"walks": W["n"], "through": pct(W["through3"], W["n"]), "unsig": pct(W["unsig"], W["n"]),
            "hasSafer": W["hasSafer"], "extra": W["saferExtraMedian"], "cut": W["saferCutsL3Median"],
            "named": A["named"], "located": A["located"], "locatedPct": pct(A["located"], A["named"]),
            "top3": pct(A["top3"], A["located"]), "baseTop3": pct(A["baseTop3"], A["base"]), "base": A["base"],
            "schools": len(schools), "places": len(places)}
    leaf_rows = []
    for lf in LEAVES:
        g = F["groups"].get("leaf:" + lf)
        if g:
            ko = next(q["leafKo"] for q in snap["questions"] if q["leaf"] == lf)
            leaf_rows.append({"leaf": lf, "ko": ko, "located": g["located"], "named": g["named"], "top3": pct(g["top3"], g["located"]),
                              "base": g["base"], "baseTop3": pct(g["baseTop3"], g["base"])})
    env.globals.update(head=head, leafRows=leaf_rows, status=status)

    # ---- place pages + map data
    for p in places:
        json.dump({"name": p["name"], "lat": p["lat"], "lon": p["lon"],
                   "cx": round(p["x"] - math.floor(p["x"] / 50) * 50, 1), "cy": round(p["y"] - math.floor(p["y"] / 50) * 50, 1),
                   "cells": p.get("cells", []),
                   "routes": [{"school": r["school"], "name": r["schoolName"], "short": r["shortLine"],
                               "safe": r.get("safeLine")} for r in p["routes"]]},
                  open(DIST / f"data/p/{p['pid']}.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        best = min(p["routes"], key=lambda r: r["short"]["len"]) if p["routes"] else None
        emit(f"/e/{p['slug']}/", "place.html", M.place(p, best),
             [("학원 가는 길", "/"), (p["regionLabel"], f"/r/{p['region']}/"), (p["name"], f"/e/{uq(p['slug'])}/")],
             p=p, qs=p["qs"], region=regions[p["region"]])

    # ---- school pages + data
    index = []
    for sid, meta in sch_meta.items():
        if sid not in sid_xy:
            continue
        lst = schools.get(sid, [])
        lon, lat = T4326.transform(*sid_xy[sid])
        index.append([sid, meta["name"], " ".join((meta["address"] or "").split()[:2]), round(lat, 4), round(lon, 4), len(lst)])
        if not lst:
            continue
        lst.sort(key=lambda t: t[1]["short"]["len"])
        json.dump({"week": week, "name": meta["name"],
                   "places": [[p["pid"], p["name"], "·".join(p["leaves"]), r["short"]["min"], r["short"]["l3"], int(p["new"])] for p, r in lst]},
                  open(DIST / f"data/s/{sid}.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        reg = lst[0][0]["region"]
        hot = sum(1 for p, r in lst if r["short"]["l3"] > 0)
        near_p, near_r = lst[0]
        emit(f"/s/{sid}/", "school.html",
             M.school(meta["name"], school_where(meta["address"]), len(lst), hot,
                      f"{near_p['name']}({near_r['short']['min']}분)"),
             [("학원 가는 길", "/"), (regions[reg]["label"], f"/r/{reg}/"), (meta["name"], f"/s/{sid}/")],
             s=meta, rows=lst, hot=hot, region=regions[reg],
             leafs=sorted({l for p, _ in lst for l in p["leaves"]}))
    json.dump({"week": week, "schools": index}, open(DIST / "data/schools.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    # ---- question pages
    q_rows = []
    for q in snap["questions"]:
        f = F["perQuestion"][q["slug"]]
        ps = sorted(q_places.get(q["slug"], []), key=lambda p: (-len(p["models"]), -p["door"], p["name"]))
        named = [e for e in q["entities"] if e["models"]]
        missing = [e for e in named if (q["slug"], e["id"]) not in located]
        rl = regions[q["region"]]["label"]
        row = {"q": q, "f": f, "label": rl, "top3": pct(f["top3"], f["located"]), "baseTop3": pct(f["baseTop3"], f["base"]),
               "url": f"{BASE}/q/{q['slug']}/"}
        q_rows.append(row)
        emit(f"/q/{q['slug']}/", "question.html", M.question(q, rl, len(named), f),
             [("학원 가는 길", "/"), (rl, f"/r/{q['region']}/"), (q["leafKo"], f"/q/{q['slug']}/")],
             q=q, f=f, ps=ps, missing=missing, named=len(named), row=row, region=regions[q["region"]])

    # ---- region pages
    reg_rows = []
    for slug, r in sorted(regions.items(), key=lambda t: t[1]["label"]):
        g = F["groups"].get("region:" + slug, {})
        qs = [x for x in q_rows if x["q"]["region"] == slug]
        sl = sorted(((sid, sch_meta[sid]["name"], len(v)) for sid, v in schools.items() if v[0][0]["region"] == slug), key=lambda t: -t[2])
        row = {"slug": slug, "label": r["label"], "g": g, "top3": pct(g.get("top3", 0), g.get("located", 0)),
               "baseTop3": pct(g.get("baseTop3", 0), g.get("base", 0)), "schools": len(sl)}
        reg_rows.append(row)
        emit(f"/r/{slug}/", "region.html", M.region(r["label"], g, len(sl), row["top3"], row["baseTop3"]),
             [("학원 가는 길", "/"), (r["label"], f"/r/{slug}/")], r=r, row=row, qs=qs, sl=sl)
    emit("/r/", "regions.html", M.regions_index(len(reg_rows)), [("학원 가는 길", "/"), ("지역", "/r/")], rows=reg_rows)

    # ---- class pages
    for lr in leaf_rows:
        qs = sorted([x for x in q_rows if x["q"]["leaf"] == lr["leaf"]], key=lambda x: x["label"])
        emit(f"/c/{lr['leaf']}/", "category.html", M.category(lr),
             [("학원 가는 길", "/"), (lr["ko"], f"/c/{lr['leaf']}/")], lr=lr, qs=qs)
    emit("/c/", "categories.html", M.categories_index(), [("학원 가는 길", "/"), ("종목", "/c/")])

    # ---- home, about
    # 첫 화면의 ‘이번 주 실제 길 하나’를 고르는 규칙 (매주 데이터에서 다시 고른다):
    #   AI 2곳 이상이 부른 태권도장·미술·음악학원, 상호명이 그대로 일치, 성인 대상 제외, 정문에서 600m(10분) 안,
    #   90m 안쪽으로 돌면 위험 상위 3% 구간이 가장 많이 줄고, 돌아가는 길의 신호 없는 횡단이 늘지 않는 길
    young = {"태권도장", "미술학원", "음악학원"}
    cands = [(r["short"]["l3"] - r["safe"]["l3"], len(p["models"]), p["name"], p, r) for p in places
             if not p["adult"] and len(p["models"]) >= 2 and p["match"] == "exact" and set(p["leaves"]) <= young
             for r in p["routes"] if "safe" in r and r["short"]["len"] <= 600 and r["safe"]["len"] - r["short"]["len"] <= 90
             and r["safe"]["unsig"] <= r["short"]["unsig"]]
    if not cands:
        cands = [(0, len(p["models"]), p["name"], p, p["routes"][0]) for p in places if p["routes"]]
    _, _, _, ex, exr = max(cands, key=lambda t: t[:3])
    best_by_sido = {}
    for sid, lst in schools.items():
        lab = regions[lst[0][0]["region"]]["label"]
        k = lab.split()[0]
        if k not in best_by_sido or len(lst) > best_by_sido[k]["n"]:
            best_by_sido[k] = {"id": sid, "name": sch_meta[sid]["name"], "where": lab, "n": len(lst)}
    quick = sorted(best_by_sido.values(), key=lambda q: -q["n"])[:6]
    nxt = datetime.date.fromisoformat(week) + datetime.timedelta(days=8)
    gaps = [dict(g, label=regions[g["region"]]["label"]) for g in F.get("gaps", []) if g["region"] in regions]
    emit("/", "home.html", M.home(head, len(models)),
         [("학원 가는 길", "/")], ex=ex, exr=exr, exq=ex["qs"][0], exn=len(schools.get(exr["school"], [])) if exr else 0, regs=reg_rows, quick=quick, newCount=sum(1 for p in places if p["new"]),
         nextUpdate=f"{nxt.month}월 {nxt.day}일", z=F.get("z"), gaps=gaps)
    emit("/about/", "about.html", M.about(),
         [("학원 가는 길", "/"), ("계산 방법", "/about/")], stats=json.load(open(ROOT / "work/venues.json", encoding="utf-8"))["stats"])

    # ---- sitemap, robots, 404
    urls = "".join(f"<url><loc>{SITE}{quote(p)}</loc><lastmod>{week}</lastmod></url>" for p in pages)
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>', encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
    (DIST / "404.html").write_text(env.get_template("404.html").render(title="찾는 주소가 없습니다 | 학원 가는 길", desc="주소가 바뀌었거나 이번 주 측정에서 빠진 곳입니다.", path="/404.html", og="none", crumbs=[], jsonld="{}"), encoding="utf-8")
    (DIST / ".nojekyll").write_text("")
    json.dump(ogs, open(ROOT / "work/og.json", "w", encoding="utf-8"), ensure_ascii=False)
    report_meta(metas, week)
    print(f"pages={len(pages)} places={len(places)} schools={len(schools)} questions={len(q_rows)} regions={len(reg_rows)} base={BASE!r}")


if __name__ == "__main__":
    main()
