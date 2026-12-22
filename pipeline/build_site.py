#!/usr/bin/env python3
"""work/*.json -> dist/ : the static site (HTML per school, academy, question, region and class;
JSON for the map; share images; sitemap). No API key is needed or read here."""
import json, os, re, math, gzip, hashlib, pathlib, shutil, collections, datetime, sys
from urllib.parse import quote
import numpy as np
from jinja2 import Environment, FileSystemLoader, select_autoescape
from pyproj import Transformer

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
SITE = os.environ.get("SITE_URL", "https://example.github.io/hakwon-gil").rstrip("/")
BASE = os.environ.get("BASE_PATH", "/" + SITE.split("/", 3)[3] if SITE.count("/") > 2 else "").rstrip("/")
GR = "https://www.genrank.com/ko-kr"
LEVEL = {3: "상위 3%", 2: "상위 7%", 1: "상위 20%", 0: "상위 20% 밖"}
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
        tips.append(f"{max(0, f['len'] - s['len'])}m 돌아가면 {', '.join(gain)} 줄어듭니다. 점선 길로 한 번 같이 걸어 보세요.")
    if not tips:
        tips.append("가장 짧은 길에 위험 상위 3% 구간과 신호 없는 횡단이 없습니다. 그래도 첫 주는 같이 걸어 보세요.")
    return tips


def main():
    snap = json.load(open(ROOT / "work/snapshot.json", encoding="utf-8"))
    R = json.load(open(ROOT / "work/routes.json", encoding="utf-8"))
    F = json.load(open(ROOT / "work/facts.json", encoding="utf-8"))
    week = snap["week"]; regions = snap["regions"]
    sp = ROOT / "work/status.json"
    status = json.load(open(sp)) if sp.exists() else {"at": week, "asked": 0, "received": 0, "notFound": 0, "ok": True, "lastHttp": 200}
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

    def emit(path, tpl, title, desc, og_lines, crumbs, **ctx):
        og = hashlib.sha1(path.encode()).hexdigest()[:12]
        ogs.append((og, og_lines))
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
        qs = [{"slug": v["question"], "text": next(q["text"] for q in snap["questions"] if q["slug"] == v["question"]),
               "leafKo": v["leafKo"], "models": v["models"], "m4": v["m4"], "t4": v["t4"], "eslug": v["slug"]} for v in p["venues"]]
        best = min(p["routes"], key=lambda r: r["short"]["len"]) if p["routes"] else None
        desc = (f"이번 주 AI {len(p['models'])}곳이 이름 부른 {p['regionLabel']} {'·'.join(p['leaves'])}. "
                + (f"{best['schoolName']} 정문에서 {best['short']['min']}분, 사고 위험 상위 3% 구간 {best['short']['l3']}m." if best
                   else "걸어갈 거리의 초등학교 정문을 찾지 못했습니다."))
        emit(f"/e/{p['slug']}/", "place.html", f"{p['name']} 가는 길 - {p['regionLabel']} {'·'.join(p['leaves'])} | 학원 가는 길", desc,
             [p["name"], f"{p['regionLabel']} · {'·'.join(p['leaves'])}",
              (f"{best['schoolName']}에서 {best['short']['min']}분 · 위험 상위 3% 구간 {best['short']['l3']}m" if best else "문 앞 " + LEVEL[p["door"]])],
             [("학원 가는 길", "/"), (p["regionLabel"], f"/r/{p['region']}/"), (p["name"], f"/e/{uq(p['slug'])}/")],
             p=p, qs=qs, region=regions[p["region"]])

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
        emit(f"/s/{sid}/", "school.html", f"{meta['name']}에서 걸어가는 AI 추천 학원 {len(lst)}곳 | 학원 가는 길",
             f"{meta['name']} 정문에서 1.2km 안, 이번 주 AI가 이름 부른 학원 {len(lst)}곳까지 걷는 길. {hot}곳은 가는 길에 사고 위험 상위 3% 구간이 있습니다.",
             [meta["name"], f"걸어갈 수 있는 AI 추천 학원 {len(lst)}곳", f"{hot}곳은 위험 상위 3% 구간을 지납니다"],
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
        emit(f"/q/{q['slug']}/", "question.html", f"“{q['text']}” AI가 부른 {q['leafKo']} {len(named)}곳의 가는 길 | 학원 가는 길",
             f"{rl} {q['leafKo']}: AI {q['answers']}곳의 답에 나온 {len(named)}곳 중 위치를 찾은 {f['located']}곳. 문 앞 75m 안에 사고 위험 상위 3% 격자가 있는 곳은 {f['top3']}곳입니다.",
             [f"“{q['text']}”", f"AI가 부른 {q['leafKo']} {len(named)}곳", f"문 앞이 위험 상위 3%인 곳 {f['top3']}곳 / 위치 찾은 {f['located']}곳"],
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
        emit(f"/r/{slug}/", "region.html", f"{r['label']} AI 추천 학원 가는 길 - 초등학교 {len(sl)}곳 기준 | 학원 가는 길",
             f"{r['label']}에서 이번 주 AI가 이름 부른 학원 {g.get('named', 0)}곳 중 위치를 찾은 {g.get('located', 0)}곳의 문 앞 보행 위험과, 초등학교 {len(sl)}곳 정문에서 걷는 길.",
             [r["label"], f"AI가 부른 학원 {g.get('located', 0)}곳의 가는 길", f"문 앞 위험 상위 3%: {row['top3']}% (전체 학원 {row['baseTop3']}%)"],
             [("학원 가는 길", "/"), (r["label"], f"/r/{slug}/")], r=r, row=row, qs=qs, sl=sl)
    emit("/r/", "regions.html", "지역별 AI 추천 학원 가는 길 | 학원 가는 길",
         f"측정 지역 {len(reg_rows)}곳에서 AI가 이름 부른 학원의 문 앞 보행 위험을 같은 지역 전체 학원과 나란히 봅니다.",
         ["지역별 보기", f"측정 지역 {len(reg_rows)}곳", "AI가 부른 학원 대 전체 학원"], [("학원 가는 길", "/"), ("지역", "/r/")], rows=reg_rows)

    # ---- class pages
    for lr in leaf_rows:
        qs = sorted([x for x in q_rows if x["q"]["leaf"] == lr["leaf"]], key=lambda x: x["label"])
        emit(f"/c/{lr['leaf']}/", "category.html", f"AI가 부른 {lr['ko']} {lr['located']}곳의 문 앞 보행 위험 | 학원 가는 길",
             f"AI가 이름 부른 {lr['ko']} 중 위치를 찾은 {lr['located']}곳. 문 앞 75m 안에 사고 위험 상위 3% 격자가 있는 비율은 {lr['top3']}%, 같은 지역 전체 {lr['ko']} {lr['base']}곳은 {lr['baseTop3']}%입니다.",
             [lr["ko"], f"AI가 부른 곳 {lr['top3']}% · 전체 {lr['baseTop3']}%", "문 앞 75m 안 사고 위험 상위 3% 격자"],
             [("학원 가는 길", "/"), (lr["ko"], f"/c/{lr['leaf']}/")], lr=lr, qs=qs)
    emit("/c/", "categories.html", "종목별 AI 추천 학원 문 앞 보행 위험 | 학원 가는 길",
         "영어·수학·미술·음악학원과 태권도장: AI가 이름 부른 곳과 같은 지역 전체 학원의 문 앞 보행 위험을 견줍니다.",
         ["종목별 보기", "영어 · 수학 · 미술 · 음악 · 태권도", "AI가 부른 학원 대 전체 학원"], [("학원 가는 길", "/"), ("종목", "/c/")])

    # ---- home, about
    ex = max((p for p in places if p["routes"] and any("safe" in r and r["short"]["l3"] >= 150 for r in p["routes"]) and p["region"] == "daejeon"),
             key=lambda p: len(p["models"]), default=places[0])
    exr = next((r for r in ex["routes"] if "safe" in r and r["short"]["l3"] >= 150), ex["routes"][0] if ex["routes"] else None)
    best_by_sido = {}
    for sid, lst in schools.items():
        lab = regions[lst[0][0]["region"]]["label"]
        k = lab.split()[0]
        if k not in best_by_sido or len(lst) > best_by_sido[k]["n"]:
            best_by_sido[k] = {"id": sid, "name": sch_meta[sid]["name"], "where": lab, "n": len(lst)}
    quick = sorted(best_by_sido.values(), key=lambda q: -q["n"])[:6]
    nxt = datetime.date.fromisoformat(week) + datetime.timedelta(days=8)
    gaps = [dict(g, label=regions[g["region"]]["label"]) for g in F.get("gaps", []) if g["region"] in regions]
    emit("/", "home.html", "학원 가는 길 - AI가 추천한 학원까지 아이가 걷는 길의 위험 구간",
         f"아이 학교를 고르면 이번 주 AI 6곳이 이름 부른 학원까지 걷는 길을 50m 단위로 보여 줍니다. 길 {head['walks']}개 중 {head['through']}%가 사고 위험 상위 3% 구간을 지납니다.",
         ["학원 가는 길", "AI가 추천한 학원까지, 아이가 걷는 길", f"길 {head['walks']}개 중 {head['through']}%가 위험 상위 3% 구간을 지납니다"],
         [("학원 가는 길", "/")], ex=ex, exr=exr, regs=reg_rows, quick=quick, newCount=sum(1 for p in places if p["new"]),
         nextUpdate=f"{nxt.month}월 {nxt.day}일 월요일", z=F.get("z"), gaps=gaps)
    emit("/about/", "about.html", "계산 방법과 데이터 출처 | 학원 가는 길",
         "GenRank.com API의 AI 답변, GROV 보행 위험 격자, OpenStreetMap 보행망, 공공 상가 정보로 학원 가는 길을 계산한 방법과 한계.",
         ["계산 방법과 데이터 출처", "GenRank.com API × GROV 보행 위험 격자", "무엇을 재고, 무엇을 못 쟀는지"],
         [("학원 가는 길", "/"), ("계산 방법", "/about/")], stats=json.load(open(ROOT / "work/venues.json", encoding="utf-8"))["stats"])

    # ---- sitemap, robots, 404
    urls = "".join(f"<url><loc>{SITE}{quote(p)}</loc><lastmod>{week}</lastmod></url>" for p in pages)
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>', encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
    (DIST / "404.html").write_text(env.get_template("404.html").render(title="찾는 주소가 없습니다 | 학원 가는 길", desc="주소가 바뀌었거나 이번 주 측정에서 빠진 곳입니다.", path="/404.html", og="none", crumbs=[], jsonld="{}"), encoding="utf-8")
    (DIST / ".nojekyll").write_text("")
    json.dump(ogs, open(ROOT / "work/og.json", "w", encoding="utf-8"), ensure_ascii=False)
    print(f"pages={len(pages)} places={len(places)} schools={len(schools)} questions={len(q_rows)} regions={len(reg_rows)} base={BASE!r}")


if __name__ == "__main__":
    main()
