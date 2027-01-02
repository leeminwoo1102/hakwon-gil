#!/usr/bin/env python3
"""work/*.json(GenRank.com API 응답을 pipeline/에서 계산한 결과) -> dist/ : 정적 사이트를 만듭니다 (python site/render.py). 화면에 나오는 내용은 모두 HTML에 들어 있고, API 키는 여기서 사용하지 않습니다.

페이지 주소:  /e/{학원}/ 학원(브랜드)   /q/{질문}/ 질문   /c/{과목}/ 과목(카테고리)   /r/{지역}/ 지역   /s/{학교}/ 학교
주소, 템플릿, 제목과 설명을 만드는 함수는 바로 아래 PAGES에 있고, 페이지는 write_page()에서 저장합니다. 제목, 설명, 공유 이미지는 페이지마다 다릅니다.
그 밖에 지도용 JSON(data/), sitemap.xml, robots.txt(모두 허용), 404, site/pages-report.md(제목과 설명이 겹치는지 검사)를 만듭니다."""
import json, os, re, math, gzip, hashlib, pathlib, shutil, collections, datetime, tarfile, base64, io, tempfile, urllib.request
from urllib.parse import quote
import numpy as np
import page_meta as M
import typecut
import critical
import regionblocks
import walksheet
from sketch import mini, fan, knot, advice, inquiry, hots, bigs
import compare
import streetview
import town
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from markupsafe import Markup
from pyproj import Transformer

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
SITE = os.environ.get("SITE_URL", "https://example.github.io/hakwon-gil").rstrip("/")
BASE = os.environ.get("BASE_PATH", "/" + SITE.split("/", 3)[3] if SITE.count("/") > 2 else "").rstrip("/")
GR = "https://www.genrank.com/ko-kr"
REPO = os.environ.get("REPO_URL", "https://github.com/leeminwoo1102/hakwon-gil").rstrip("/")      # 화면 맨 아래의 GitHub 링크와 오류 신고 링크. 배포할 때 워크플로가 저장소 주소를 넣습니다

PAGES = {  # (주소, 템플릿, 제목·설명·공유 이미지 문구: page_meta.py)
    "학원": ("/e/{}/", "place.html", M.place),           # 브랜드 2,210개(12월 27일 주)
    "질문": ("/q/{}/", "question.html", M.question),     # 175개
    "과목": ("/c/{}/", "category.html", M.category),     # 카테고리 5개
    "지역": ("/r/{}/", "region.html", M.region),
    "학교": ("/s/{}/", "school.html", M.school),
}


def page(kind, slug, *facts):
    """페이지 하나의 주소, 템플릿, 데이터(facts)로 만든 (제목, 설명, 공유 이미지 문구)를 돌려줍니다."""
    path, template, meta = PAGES[kind]
    return path.format(slug), template, meta(*facts)


def og_id(path):
    """페이지마다 다른 공유 이미지: /og/{og_id}.png (site/share_image.py에서 생성)"""
    return hashlib.sha1(path.encode()).hexdigest()[:12]


# "64.8%는", "(49.8%)는"이 줄 끝에서 "는"만 다음 줄로 넘어가지 않게 묶습니다(브라우저는 %나 괄호 뒤에서 줄을 바꿀 수 있음).
HOLD = re.compile(r"(\d[\d.,]*%[가-힣]+|\([^()<>]{1,12}\)[가-힣]+)")


def hold_particles(html):
    """본문의 글에만 적용합니다. 태그의 속성, 스크립트, 그림(svg), 선택 목록은 그대로 둡니다. <span>은 카드 안에서 다른 모양이 정해져 있어 <bdi>를 씁니다."""
    head, tag, body = html.partition("<body")
    parts = re.split(r"(<(?:script|style|svg|option|textarea)\b[\s\S]*?</(?:script|style|svg|option|textarea)>)", body)
    for i in range(0, len(parts), 2):
        s = re.sub(r"<b>(\d[\d.,]*%)</b>([가-힣]+)", r"<bdi><b>\1</b>\2</bdi>", parts[i])
        t = re.split(r"(<[^>]+>)", s)
        for k in range(0, len(t), 2):
            t[k] = re.sub(r"\s*\n\s*", "\n", t[k])  # 빈 줄과 들여쓰기를 줄여 본문이 HTML 앞쪽에 오게 합니다
            if k and 'class="nb"' in t[k - 1]:
                continue
            t[k] = HOLD.sub(r"<bdi>\1</bdi>", t[k])
        parts[i] = "".join(t)
    return head + tag + "".join(parts)


def write_page(env, path, template, meta, crumbs, ld=(), **ctx):
    """페이지 하나를 HTML로 저장합니다. title, desc, og는 base.html의 <title>, meta description, og:image에 들어갑니다."""
    title, desc, _ = meta  # 페이지마다 다른 제목과 설명, 공유 이미지 /og/{og_id}.png
    trail = [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + u} for i, (n, u) in enumerate(crumbs)]}] if len(crumbs) > 1 else []
    html = env.get_template(template).render(title=title, desc=desc, og=og_id(path), path=path, crumbs=crumbs,
                                             jsonld=json.dumps(trail + list(ld), ensure_ascii=False, separators=(",", ":")), **ctx)
    out = DIST / path.strip("/") / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(hold_particles(html), encoding="utf-8")


# 지도 라이브러리(MapLibre GL JS, BSD-3-Clause): 저장소에 넣지 않고, 빌드할 때 npm에서 받아 dist/assets/vendor/에 함께 배포합니다(버전과 sha512 고정).
# 빌드할 때 받지 못하면 화면에서 unpkg를 대신 사용합니다(app.js 5의 loadLib).
MAPLIB = ("4.7.1", "https://registry.npmjs.org/maplibre-gl/-/maplibre-gl-4.7.1.tgz",
          "lgL7XpIwsgICiL82ITplfS7IGwrB1OJIw/pCvprDp2dhmSSEBgmPzYRvwYYYvJGJD7fxUv1Tvpih4nZ6VrLuaA==")


def vendor_map():
    ver, url, want = MAPLIB
    cache = pathlib.Path(tempfile.gettempdir()) / f"maplibre-gl-{ver}.tgz"
    try:
        if not cache.exists():
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "hakwon-gil-build"}), timeout=30) as r:
                cache.write_bytes(r.read())
        data = cache.read_bytes()
        if base64.b64encode(hashlib.sha512(data).digest()).decode() != want:      # sha512가 다르면 사용하지 않음
            cache.unlink(missing_ok=True)
            raise ValueError("sha512")
        out = DIST / "assets/vendor"
        out.mkdir(parents=True, exist_ok=True)
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
            for name, to in (("package/dist/maplibre-gl.js", "maplibre-gl.js"), ("package/dist/maplibre-gl.css", "maplibre-gl.css"), ("package/LICENSE.txt", "maplibre-gl.LICENSE.txt")):
                (out / to).write_bytes(tar.extractfile(name).read())
        return True
    except Exception as e:
        print(f"vendor: maplibre-gl {ver}을 받지 못했습니다({type(e).__name__}: {e}). 화면에서는 unpkg를 사용합니다")
        return False
VIDEO, VIDEO_LEN = "https://youtu.be/7ePaJnXef9U", "30초"      # 시연 영상(세로, 공모전 제출 영상): 어른 눈높이와 아이 눈높이 비교, 아이 눈높이로 걸어 보기, 50m 격자의 위험도, 횡단보도 건너기, 두 경로 비교, 학교 검색. 원본 파일은 저장소에 없습니다. 첫 화면의 영상 그림은 site/assets/film.jpg
VIDEO_NEW, VIDEO_NEW_LEN = "https://youtu.be/J6qZOIcI5HY", "44초"      # 기능을 차례로 보여 주는 영상(세로): 3D 지도에서 두 경로 비교, 집에서 미리 걸어 보기, 학교 검색, AI 답변 붙여넣기, 걸으면서 알림 받기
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
    """받침에 맞는 조사를 붙입니다: ‘○○학원을’, ‘○○태권도를’. 한글로 끝나지 않으면 ‘을(를)’."""
    ch = word.rstrip(" )]”’\"'")[-1:] if word else ""
    if "가" <= ch <= "힣":
        return word + ("을" if (ord(ch) - 0xAC00) % 28 else "를")
    return word + "을(를)"


def school_where(addr):
    """학교 주소에서 시·군·구까지만 돌려줍니다: ‘대전광역시 서구’, ‘경기도 수원시 장안구’, ‘세종특별자치시’."""
    t = (addr or "").split()
    return " ".join(t[:3]) if len(t) > 2 and t[2][-1:] in "구군" else school_city(addr)


def school_city(addr):
    """검색 결과에 표시할 시·군·구: ‘경기도 고양시’, ‘서울특별시 노원구’. 세종은 구가 없어 도로 이름이 바로 나오므로 읍·면이 아니면 ‘세종특별자치시’만 표시합니다."""
    t = (addr or "").split()[:2]
    return " ".join(t[:1] if len(t) > 1 and t[0].startswith("세종") and t[1][-1:] not in "읍면" else t)


def region_label(slug, r):
    if r["parentName"]:
        return SIDO_SHORT.get(r["parentName"], r["parentName"]) + " " + (r["aliases"][0] if r["aliases"] else r["name"])
    return SIDO_SHORT.get(r["name"], r["name"])


def next_ics(sid, name, day, week):
    """학교마다 캘린더 파일을 하나 만듭니다. 다음 측정일부터 8주 동안 매주 아침에 이 학교 페이지를 확인하라는 일정입니다.
    학교마다 UID가 하나이므로 다시 추가해도 일정이 중복되지 않고 갱신됩니다."""
    url = f"{SITE}/s/{sid}/"
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//hakwon-gil//KO", "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "BEGIN:VEVENT",
             f"UID:{sid}@hakwon-gil", f"DTSTAMP:{week.replace('-', '')}T000000Z", f"SEQUENCE:{datetime.date.fromisoformat(week).toordinal() // 7}",
             f"DTSTART;VALUE=DATE:{day:%Y%m%d}", f"DTEND;VALUE=DATE:{day + datetime.timedelta(days=1):%Y%m%d}", "RRULE:FREQ=WEEKLY;COUNT=8",
             f"SUMMARY:학원 가는 길 · {name} 새 측정 결과 확인",
             f"DESCRIPTION:AI가 추천하는 학원은 매주 바뀝니다. {name}에서 걸어갈 수 있는 학원 중 새로 추천된 곳과 가는 길을 확인해 보세요. {url}",
             f"URL:{url}", "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:학원 가는 길 · {name} 새 측정 결과 확인", "TRIGGER:PT9H", "END:VALARM",
             "END:VEVENT", "END:VCALENDAR"]
    out = []
    for ln in lines:                      # 캘린더 파일은 한 줄이 75바이트까지이므로, 넘으면 다음 줄로 나눔
        b = ln.encode("utf-8"); first = True
        while len(b) > (75 if first else 74):
            cut = 75 if first else 74
            while (b[cut] & 0xC0) == 0x80:
                cut -= 1
            out.append((b"" if first else b" ") + b[:cut]); b = b[cut:]; first = False
        out.append((b"" if first else b" ") + b)
    return b"\r\n".join(out) + b"\r\n"


def week_label(w):
    d = datetime.date.fromisoformat(w)
    return f"{d.year}년 {d.month}월 {d.day}일 주"


def spot_ask(school, sid, t, week):
    """안전시설이 먼저 필요한 곳을 지자체나 학교에 건의할 때 붙여넣을 문구입니다(학교 페이지의 ‘민원 문구 복사’)."""
    return (f"[보행 안전 검토 요청] {school} 정문에서 약 {t['gate']}m 떨어진 곳(위도 {t['lat']}, 경도 {t['lon']}, "
            f"https://map.kakao.com/link/map/{t['lat']},{t['lon']})은 보행 사고 위험이 전국 상위 3%로 추정되는 구간입니다. "
            f"이 학교 정문에서 주변 학원으로 걸어가는 최단경로 {t['n']}개가 이곳을 지납니다"
            f"(‘학원 가는 길’ {SITE}/s/{sid}/ 계산, {week} 주 기준). "
            "현장을 확인하신 뒤 횡단 안전시설, 보행 신호등, 방호울타리 설치와 등하원 시간 교통지도를 검토해 주시기 바랍니다. "
            "※ 위험도는 모델이 추정한 값이며 실제 사고 건수가 아닙니다.")


def spot_ask_top(t, week):
    """전국에서 경로가 가장 많이 겹치는 지점의 민원 문구입니다(‘안전시설이 먼저 필요한 곳’ 화면의 ‘민원 문구 복사’)."""
    who = ", ".join(f"{s[1]} {s[2]}개" for s in t["schools"][:4])
    return (f"[보행 안전 검토 요청] {t['where']}의 이 지점(위도 {t['lat']}, 경도 {t['lon']}, "
            f"https://map.kakao.com/link/map/{t['lat']},{t['lon']})은 보행 사고 위험이 전국 상위 3%로 추정되는 구간입니다. "
            f"초등학교 정문에서 주변 학원으로 걸어가는 최단경로 {t['walks']}개가 이곳을 지납니다({who}). "
            f"‘학원 가는 길’({SITE}/spots/)에서 {week} 주를 기준으로 계산했습니다. "
            "현장을 확인하신 뒤 횡단 안전시설, 보행 신호등, 방호울타리 설치와 등하원 시간 교통지도를 검토해 주시기 바랍니다. "
            "※ 위험도는 모델이 추정한 값이며 실제 사고 건수가 아닙니다.")


def report_meta(metas, week):
    """제목과 설명이 페이지마다 다른지 확인해 site/pages-report.md에 기록합니다(겹치면 빌드 로그에도 출력)."""
    kinds = [("/e/", "학원(브랜드)"), ("/s/", "학교"), ("/q/", "질문"), ("/r/", "지역"), ("/c/", "과목(카테고리)")]
    titles = collections.Counter(t for _, t, _ in metas); descs = collections.Counter(d for _, _, d in metas)
    dup_t = sum(c for c in titles.values() if c > 1); dup_d = sum(c for c in descs.values() if c > 1)
    out = ["# 페이지별 제목과 설명 점검", "",
           "`site/render.py`가 빌드할 때마다 새로 만드는 파일입니다. 제목과 설명은 `site/page_meta.py`에서 페이지의 데이터로 만듭니다.", "",
           f"- 측정 주: {week}", f"- 페이지: {len(metas):,}개(404 제외), 모두 `sitemap.xml`에 포함",
           f"- 서로 다른 제목: {len(titles):,}개 · 제목이 겹치는 페이지: {dup_t}개",
           f"- 서로 다른 설명: {len(descs):,}개 · 설명이 겹치는 페이지: {dup_d}개",
           "- 공유 이미지(og:image): 페이지마다 한 장, `site/share_image.py`에서 같은 데이터로 생성", "",
           "| 종류 | 페이지 수 | 예시 | 제목 | 설명 |", "|---|---|---|---|---|"]
    for pre, ko in kinds:
        rows = [m for m in metas if m[0].startswith(pre) and len(m[0]) > len(pre)]
        if rows:
            p, t, d = rows[len(rows) // 2]
            out.append(f"| {ko} | {len(rows):,} | `{p}` | {t.replace('|', '·')} | {d} |")
    p, t, d = next(m for m in metas if m[0] == "/")
    out.append(f"| 첫 화면 | 1 | `/` | {t} | {d} |")
    (ROOT / "site/pages-report.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    if dup_t or dup_d:
        print("duplicate titles:", [t for t, c in titles.items() if c > 1][:5], "duplicate descriptions:", [d for d, c in descs.items() if c > 1][:5])
    print(f"meta: pages={len(metas)} titles={len(titles)} descriptions={len(descs)}")


def main():
    snap = json.load(open(ROOT / "work/snapshot.json", encoding="utf-8"))
    R = json.load(open(ROOT / "work/routes.json", encoding="utf-8"))
    F = json.load(open(ROOT / "work/facts.json", encoding="utf-8"))
    SP = json.load(open(ROOT / "work/spots.json", encoding="utf-8"))      # 안전시설이 먼저 필요한 곳 (pipeline/spots.py)
    week = snap["week"]; regions = snap["regions"]
    # AI 답변에서 가는 길을 언급한 단어를 집계한 값(pipeline/said.py). 저장해 둔 주와 다른 주의 값이면 사용하지 않음
    sd = ROOT / "work/said.json"
    SAID = json.load(open(sd, encoding="utf-8")) if sd.exists() else None
    if SAID and (SAID.get("week") != week or not SAID.get("answers")):
        SAID = None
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
    sch_meta = {v["id"]: dict(v, address=re.sub("^(강원도|전라북도) ", lambda m: {"강원도": "강원특별자치도 ", "전라북도": "전북특별자치도 "}[m[1]], v["address"] or "")) for v in schools_all.values()}      # 자료마다 다르게 적힌 도 이름을 지금 이름으로 맞춤

    # ---- places
    q_text = {q["slug"]: q["text"] for q in snap["questions"]}
    places, used = [], set()
    for p in R["places"]:
        v0 = p["venues"][0]
        slug = v0["slug"]
        # 학원 번호는 위치(상가 정보의 상호와 좌표)로 만듦: AI가 다음 주에 이름을 조금 다르게 적어도 새 학원으로 표시되지 않음
        pid = hashlib.sha1(f"{v0['store']}|{p['lat']}|{p['lon']}".encode()).hexdigest()[:10]
        if slug in used:
            slug = f"{slug}-{hashlib.sha1(f'{slug}|{p["lat"]}|{p["lon"]}'.encode()).hexdigest()[:4]}"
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
        p["dong"] = next((t for t in toks[1:5] if t[-1:] in "동읍면가리"), "")
        p["qs"] = [{"slug": v["question"], "text": q_text[v["question"]], "leafKo": v["leafKo"], "models": v["models"],
                    "m4": v["m4"], "t4": v["t4"], "eslug": v["slug"], "ename": v["name"],
                    # 최근 4주 동안 AI별로 이 학원을 추천한 주 수(GenRank.com API의 cells_4w): [AI 이름, 추천한 주, 측정한 주, 이번 주에도 추천했는지]
                    "w4": sorted(([models[m], k[0], k[1], m in v["models"]] for m, k in v.get("w4", {}).items() if m in models),
                                 key=lambda t: (-t[1], t[0]))} for v in p["venues"]]
        p["steady"] = len({m for v in p["venues"] for m, k in v.get("w4", {}).items() if k[1] == 4 and k[0] == 4 and m in v["models"]})
        for r in p["routes"]:
            r["tips"] = advice(r); r["ask"] = inquiry(r); r["hot"] = hots(p, r); r["bigs"] = bigs(p, r)
            r["schoolUrl"] = f"{BASE}/s/{r['school']}/"
            r["road"] = compare.lanes(p, r)                     # 두 경로를 견주는 막대와 숫자(site/compare.py)
        places.append(p)
    by_key = {p["key"]: p for p in places}

    # ---- schools
    schools = collections.defaultdict(list)
    for p in places:
        for r in p["routes"]:
            schools[r["school"]].append((p, r))
    # ---- questions
    q_places = collections.defaultdict(list)
    for p in places:
        for qslug in dict.fromkeys(v["question"] for v in p["venues"]):      # 한 질문에서 여러 이름이 같은 학원으로 확인되면 한 번만 계산
            q_places[qslug].append(p)
    located = {(v["question"], v["eid"]) for p in places for v in p["venues"]}

    # StrictUndefined: 템플릿에서 정의되지 않은 이름을 사용하면 빈칸으로 두지 않고 빌드를 중단
    env = Environment(loader=FileSystemLoader(str(ROOT / "site/templates")), autoescape=select_autoescape(["html"]), undefined=StrictUndefined)
    env.filters["eul"] = eul
    env.filters["n"] = lambda v: f"{v:,}"                                     # 1132 → 1,132
    env.filters["day"] = lambda w: f"{int(w[5:7])}월 {int(w[8:10])}일"          # 2026-12-27 → 12월 27일
    env.filters["ira"] = lambda w: "이라는" if eul(w).endswith(("을", "을(를)")) else "라는"      # ‘○○학원’이라는 / ‘○○태권도’라는
    env.filters["urldecode"] = lambda s: __import__("urllib.parse").parse.unquote(s)
    nxt = datetime.date.fromisoformat(week) + datetime.timedelta(days=8)      # 새 측정 결과가 이 사이트에 반영되는 날
    env.globals.update(nextUpdate=f"{nxt.month}월 {nxt.day}일")
    env.globals.update(repo=REPO, video=VIDEO, videoLen=VIDEO_LEN, videoNew=VIDEO_NEW, videoNewLen=VIDEO_NEW_LEN, base=BASE, site=SITE, GR=GR, week=week, weekLabel=week_label(week), LEVEL=LEVEL, uq=uq, pct=pct, more=compare.more, icons=json.load(open(ROOT / "site/icons.json", encoding="utf-8")),
                       models=models, nModels=len(models), built=datetime.date.today().isoformat())
    # 지난주와 비교(work/history.json, pipeline/history.py가 새 주를 받을 때마다 추가): 이번 주 항목에 비교한 값이 있을 때만 화면에 표시
    hp = ROOT / "work/history.json"
    hist = json.load(open(hp, encoding="utf-8")) if hp.exists() else []
    row = next((x for x in hist if x["week"] == week), None)
    vs = dict(row["vsPrev"]) if row and row.get("vsPrev") and row["vsPrev"]["places"]["prev"] else None
    if vs:
        vs["label"] = week_label(vs["prevWeek"]); vs["short"] = f'{int(vs["prevWeek"][5:7])}월 {int(vs["prevWeek"][8:10])}일 주'; vs["row"] = next((x for x in hist if x["week"] == vs["prevWeek"]), None)
        vs["keptPct"] = pct(vs["places"]["kept"], vs["places"]["prev"])
        vs["byModel"] = sorted(({**m, "pct": pct(m["kept"], m["prev"])} for m in vs["byModel"] if m["prev"]), key=lambda m: m["pct"])
    env.globals.update(vs=vs, hist=hist)
    if SAID:
        q_text0 = {q["slug"]: q["text"] for q in snap["questions"]}
        for c in SAID["quotes"]:
            c["modelName"] = models.get(c["model"], c["model"]); c["ask"] = q_text0.get(c["question"], c.get("ask") or "")
        bm = SAID["byModel"]
        SAID["top"] = max(bm, key=lambda r: r["safe"]) if bm and max(r["safe"] for r in bm) else None       # 길의 안전을 가장 많이 언급한 AI
        SAID["none"] = [r["name"] for r in bm if not r["safe"]]                                               # 한 번도 언급하지 않은 AI
        SAID["q"] = {s: dict(zip(["answers"] + SAID["kinds"], v)) for s, v in SAID["byQuestion"].items()}
    env.globals.update(said=SAID, nQuestions=len(snap["questions"]))      # 질문 수: 출처 줄의 ‘지역별 질문 N개의 AI 답변’에 사용(주마다 달라질 수 있음)
    css = (ROOT / "site/assets/style.css").read_text(encoding="utf-8")
    # 버전 표시: 스타일과 스크립트 주소 끝에 내용에서 만든 8글자를 붙임(?v=). 배포 직후 이전 파일이 남아 새 HTML과 맞지 않는 일을 막음(GitHub Pages는 최대 10분 동안 이전 파일을 돌려줄 수 있음)
    env.globals.update(ver={"css": hashlib.sha1(css.encode("utf-8")).hexdigest()[:8], "js": hashlib.sha1((ROOT / "site/assets/app.js").read_bytes()).hexdigest()[:8], "st": hashlib.sha1((ROOT / "site/assets/street/street.js").read_bytes()).hexdigest()[:8]})
    env.globals.update(cssFirst=Markup(critical.first_screen(css)), cssText=Markup(critical.plain(css)))   # 아이와 함께 걷기 화면(/go/)만 스타일을 HTML 안에 넣음: <head>에 첫 화면용 스타일, 끝에 전체 스타일(base.html, critical.py). 첫 화면(/)은 style.css를 따로 받아 <head>를 짧게 유지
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
    with tarfile.open(ROOT / "typeface/pretendard.tar.gz") as tar:          # 화면에 없는 글자(검색창에 입력하는 글자)를 위한 글꼴 조각: typeface/README.md
        tar.extractall(DIST / "assets/fonts", filter="data")
    shutil.copytree(ROOT / "inputs/omt", DIST / "assets/omt")               # 첫 화면 예시 동네의 지도 타일(tools/town_tiles.py) → <footer data-omt>
    env.globals.update(omt=" ".join(sorted(f.stem for f in (ROOT / "inputs/omt").glob("*.bin"))))
    env.globals.update(maplib=vendor_map())                                # 지도 라이브러리를 함께 배포했는지 → <body data-ml>
    pages, ogs = [], []

    metas = []

    def emit(path, template, meta, crumbs, art=None, **ctx):
        """페이지 하나를 저장하고, 공유 이미지(art = 넣을 경로나 사진), 제목 중복 검사, 사이트맵에 필요한 정보를 모읍니다."""
        write_page(env, path, template, meta, crumbs, **ctx)
        ogs.append((og_id(path), meta[2], art)); metas.append((path, *meta[:2])); pages.append(path)

    def og_walks(pairs):
        """공유 이미지(site/share_image.py)에 넣을 경로: 정문을 원점으로 한 좌표(m)와 구간 등급. pairs = [(학원, 경로)]. 정문은 경로의 양 끝 중 학원에서 먼 쪽입니다."""
        out = []
        for p, r in pairs:
            ln = r["shortLine"]; kx = 111320.0 * math.cos(math.radians(p["lat"])); ky = 110540.0
            far = lambda q: math.hypot((q[0] - p["lon"]) * kx, (q[1] - p["lat"]) * ky)
            if far(ln[0]) < far(ln[-1]):
                ln = ln[::-1]
            out.append([[round((q[0] - ln[0][0]) * kx), round((q[1] - ln[0][1]) * ky), q[2]] for q in ln])
        return {"lines": out}

    def og_road(r):
        """공유 이미지에 가로로 눕혀 그릴 경로 하나: 화면의 구간 막대와 같은 값(site/compare.py의 meta)과 두 경로의 길이."""
        return {"road": {"meta": r["road"]["meta"], "m": [r["short"]["len"], r["safe"]["len"] if r.get("safe") else 0]}}

    W = F["walks"]; A = F["groups"]["all"]
    # 첫 화면의 ‘최단경로 3개 중 2개는 …’ 그림에 사용하는 데이터: 이번 주에 계산한 모든 경로(site/walksheet.py). 경로 수가 계산 결과와 다르면 여기에서 중단
    (DIST / "data/walks.json").write_text(json.dumps(walksheet.build(places, W["n"], W["through3"], F["week"]), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    head = {"walks": W["n"], "through": pct(W["through3"], W["n"]), "unsig": pct(W["unsig"], W["n"]),
            # 모든 경로를 한 번씩 걸을 때 신호등 없는 횡단보도를 건너는 횟수: 최단경로, 안전경로
            "unsigAll": W.get("unsigTimes", 0), "unsigSafe": W.get("unsigTimesSafe", 0),
            # 확인이 필요한 큰길: 이런 곳을 건너는 최단경로의 비율, 모든 경로를 한 번씩 걸을 때 건너는 횟수(최단경로, 안전경로)
            "bigN": W["bigRoutes"], "bigPct": pct(W["bigRoutes"], W["n"]), "bigAll": W["bigTimes"], "bigSafe": W["bigTimesSafe"], "sig": {**F["signals"], "pct": pct(F["signals"]["same"], F["signals"]["both"])},
            "hasSafer": W["hasSafer"], "extra": W["saferExtraMedian"], "cut": W["saferCutsL3Median"],
            # 위험 구간을 지나는 경로 중 안전경로로 가면 위험 구간이 줄어드는 경로(pipeline/routes.py의 gain 1): 개수, 더 걷는 거리와 줄어드는 길이의 중앙값, 완전히 없어지는 경로 수
            "throughN": W["through3"], "cutN": W.get("cutHot", 0), "cutShare": pct(W.get("cutHot", 0), W["through3"]),
            "cutExtra": W.get("cutHotExtraMedian", 0), "cutM": W.get("cutHotMedian", 0), "cutZero": W.get("cutHotZero", 0),
            # named, locatedNames는 이름 수(추천한 이름 중 위치를 확인한 비율), located는 장소 수(한 질문에서 여러 이름으로 나온 같은 학원은 한 번만)
            "named": A["named"], "located": A["located"], "locatedNames": A.get("locatedNames", A["located"]), "locatedPct": pct(A.get("locatedNames", A["located"]), A["named"]),
            "top3": pct(A["top3"], A["located"]), "baseTop3": pct(A["baseTop3"], A["base"]), "base": A["base"],
            "schools": len(schools), "places": len(places)}
    leaf_rows = []
    for lf in LEAVES:
        g = F["groups"].get("leaf:" + lf)
        if g:
            ko = next(q["leafKo"] for q in snap["questions"] if q["leaf"] == lf)
            leaf_rows.append({"leaf": lf, "ko": ko, "located": g["located"], "named": g["named"], "top3": pct(g["top3"], g["located"]), "hotN": g["top3"],
                              "base": g["base"], "baseTop3": pct(g["baseTop3"], g["base"])})
    wl = ROOT / "work/weeks.json"                                          # 받은 기록(pipeline/weekly.py의 remember)
    # 데이터와 다른 문장이 나오지 않도록 함: ‘여러 AI가 추천할수록 위험하다’ 같은 문장은 그 주의 숫자가 실제로 그럴 때만 사용(템플릿의 ct.dir, gapsMore, leafLow …)
    def leaning(rows, z):
        up = z >= 2 and rows[-1]["share"] > rows[0]["share"]; down = z <= -2 and rows[-1]["share"] < rows[0]["share"]
        steps = list(zip(rows, rows[1:]))
        return {"dir": 1 if up else -1 if down else 0,
                "mono": all(a["share"] <= b["share"] for a, b in steps) if up else all(a["share"] >= b["share"] for a, b in steps)}
    env.globals.update(ct=leaning(F["byCount"], F["countTrendZ"]),
                       leafLow=[r["ko"] for r in leaf_rows if r["top3"] is not None and r["top3"] < r["baseTop3"]],
                       leafHigh=[r["ko"] for r in leaf_rows if r["top3"] is not None and r["top3"] > r["baseTop3"]])
    env.globals.update(head=head, leafRows=leaf_rows, status=status, weeksLog=json.load(open(wl)) if wl.exists() else [])
    env.globals.update(zone=F["zone"], RS=json.load(open(ROOT / "inputs/research.json", encoding="utf-8")))   # 연구 요약값과 300m 안팎 비교

    # ---- place pages + map data
    for p in places:
        json.dump({"name": p["name"], "lat": p["lat"], "lon": p["lon"],
                   "cx": round(p["x"] - math.floor(p["x"] / 50) * 50, 1), "cy": round(p["y"] - math.floor(p["y"] / 50) * 50, 1),
                   "cells": p.get("cells", []),
                   "routes": [{"school": r["school"], "name": r["schoolName"], "short": r["shortLine"],
                               "safe": r.get("safeLine"), "m": [r["short"], r.get("safe")],
                               "crow": r.get("crow", 0), "round": bool(r.get("round")),
                               # 횡단보도의 위치 [정문에서 m, 횡단 길이 m, 신호등 1/0]: 아이와 함께 걷기 화면에서 신호등 없는 횡단보도 알림에 사용
                               "x": [[x[:3] for x in r[k]] if k in r else None for k in ("shortX", "safeX")],
                               # 확인이 필요한 큰길의 위치 [정문에서 m, 끝나는 m]: 같은 화면의 큰길 알림에 사용
                               "b": [[[max(0, x[0]), x[0] + x[1]] for x in r[k]] if k in r else None for k in ("shortB", "safeB")],
                               # 결과 한 줄(얼마나 더 걸으면 위험 구간을 피할 수 있는지): GROV-3D 화면과 아이와 함께 걷기 화면에서 같은 문장을 사용
                               "v": r["road"]["v"]["line"], **({"no": 1} if r["road"]["v"]["kind"] in ("stuck", "cross") else {})} for r in p["routes"]],
                   # 아래는 GROV-3D 화면(view3d/overlay.js)에서 사용하는 부분: GenRank.com 주간 측정과 원본 링크
                   "week": week, "url": p["url"], "leaf": "·".join(p["leaves"]), "region": p["regionLabel"],
                   "qs": [{"q": q["slug"], "text": q["text"], "brand": q["eslug"], "w4": q["w4"]} for q in p["qs"]]},
                  open(DIST / f"data/p/{p['pid']}.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        best = min(p["routes"], key=lambda r: r["short"]["len"]) if p["routes"] else None
        emit(*page("학원", p["slug"], p, best),
             [("학원 가는 길", "/"), (p["regionLabel"], f"/r/{p['region']}/"), (p["name"], f"/e/{uq(p['slug'])}/")],
             art=og_road(best) if best else None, p=p, qs=p["qs"], region=regions[p["region"]])

    # GROV-3D 전국 화면의 점: [학원 id, 이름, 위도, 경도, 이번 주에 추천한 AI 수, 과목, 가장 가까운 학교 id]
    json.dump({"week": week, "places": [[p["pid"], p["name"], p["lat"], p["lon"], len(p["models"]), "·".join(p["leaves"]),
                                         min(p["routes"], key=lambda r: r["short"]["len"])["school"] if p["routes"] else ""]
                                        for p in places]},
              open(DIST / "data/3d.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    # ---- school pages + data
    def school_cells(lst, lat, lon):
        """학교 지도에 세우는 50m 위험 칸: 그 학교에서 가는 학원들의 칸(data/p의 cells)을 합쳐, 정문에서의 거리(m)로 바꿈. [동쪽, 북쪽, 등급(3 상위 3%, 2 상위 7%)]"""
        kx, lv = 111320 * math.cos(math.radians(lat)), {}
        for p, _ in lst:
            for i, j, v in p.get("cells", []):
                if v >= 2:
                    lv[math.floor(p["x"] / 50) + i, math.floor(p["y"] / 50) + j] = v
        out = []
        for (i, j), v in sorted(lv.items()):
            x, y = T4326.transform(i * 50 + 25, j * 50 + 25); out.append([round((x - lon) * kx - 25), round((y - lat) * 110540 - 25), v])
        return out

    index = []
    for sid, meta in sch_meta.items():
        if sid not in sid_xy:
            continue
        lst = schools.get(sid, [])
        for _p, _r in lst:                                                    # 같은 경로(같은 건물로 가는 경로)인지 구분하는 값: 목록에서 바로 위 학원과 같으면 막대와 설명을 생략(school.html, app.js 4)
            _r["sig"] = hashlib.md5(json.dumps(_r.get("shortLine") or [_p["pid"]]).encode()).hexdigest()[:8]
        lon, lat = T4326.transform(*sid_xy[sid])
        index.append([sid, meta["name"], school_city(meta["address"]) or (regions[lst[0][0]["region"]]["label"] if lst else ""),   # 주소가 없는 학교는 측정 지역 이름을 사용
                      round(lat, 4), round(lon, 4), len(lst)])
        if not lst:
            continue
        lst.sort(key=lambda t: t[1]["short"]["len"])
        sp = SP["schools"].get(sid)
        if sp:      # 안전시설이 먼저 필요한 곳: 그 지점을 지나는 학원 이름을 링크로 만들고, 민원 문구를 미리 작성
            sp = {"walks": sp["walks"], "spots": [dict(t, places=[by_key[k] for k in t["keys"] if k in by_key][:6],
                                                        ask=spot_ask(meta["name"], sid, t, week)) for t in sp["spots"]]}
        json.dump({"week": week, "name": meta["name"],
                   "places": [[p["pid"], p["name"], "·".join(p["leaves"]), r["short"]["min"], r["short"]["l3"], int(p["new"])] for p, r in lst],
                   # 아래는 GROV-3D 학교 화면(/3d/?s=학교)에서 사용하는 부분: 정문, 이 학교에서 가는 모든 경로, 안전시설이 먼저 필요한 곳
                   "gate": [round(lat, 5), round(lon, 5)],
                   "lines": [[p["pid"], r["shortLine"]] for p, r in lst if not r.get("round")],
                   "cells": school_cells(lst, lat, lon),
                   "walks": sp["walks"] if sp else 0,
                   "spots": [[t["lat"], t["lon"], t["n"], t["cum"], t["gate"]] for t in sp["spots"]] if sp else []},
                  open(DIST / f"data/s/{sid}.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        reg = lst[0][0]["region"]
        hot = sum(1 for p, r in lst if r["short"]["l3"] > 0)
        beyond = sum(1 for p, r in lst if r["crow"] >= F["zone"]["m"])      # 정문에서 직선거리 300m 밖에 있는 학원 수
        zs = F.get("zoneSchools", {}).get(sid)                              # [300m 이내 경로 m, 그중 상위 3% m, 300m 밖 경로 m, 그중 상위 3% m]
        near_p, near_r = lst[0]
        # 위험 구간을 지나는 경로 중 안전경로로 가면 위험 구간이 줄어드는 경로(결과 한 줄이 ‘위험 구간’으로 시작)와, 그중 가장 많이 줄어드는 경로
        cuts = [(p, r) for p, r in lst if r["short"]["l3"] > 0 and r["road"]["v"]["kind"] == "detour" and r["road"]["v"].get("why") == 1]
        shown = [t for t in cuts if not t[0].get("adult")]
        best = max(shown, key=lambda t: (t[1]["short"]["l3"] - t[1]["safe"]["l3"], -t[1]["road"]["v"]["extra"])) if shown and len(lst) > 1 else None
        (DIST / f"s/{sid}").mkdir(parents=True, exist_ok=True)
        (DIST / f"s/{sid}/next.ics").write_bytes(next_ics(sid, meta["name"], nxt, week))
        emit(*page("학교", sid, meta["name"], school_where(meta["address"]) or regions[reg]["label"], len(lst), hot,
                   f"{near_p['name']}({near_r['short']['min']}분)", beyond, len(cuts)),
             [("학원 가는 길", "/"), (regions[reg]["label"], f"/r/{reg}/"), (meta["name"], f"/s/{sid}/")],
             art=og_walks([t for t in lst if not t[1].get("round")] or lst), s=meta, rows=lst, hot=hot, beyond=beyond, zs=zs, w=M.school_words(len(lst), hot, beyond, F["zone"]["m"], len(cuts)), best=best,
             churnLine=M.churn_words(len(lst), sum(1 for p, _ in lst if p["new"]), sum(1 for p, _ in lst if p["steady"])), spots=sp, region=regions[reg], mini=mini, fan=fan([t for t in lst if not t[1].get("round")] or lst, sp["spots"][0] if sp and sp["spots"] else None), longest=max(r["short"]["len"] for _, r in lst), nNew=sum(1 for p, _ in lst if p["new"]), nSteady=sum(1 for p, _ in lst if p["steady"]),
             leafs=sorted({l for p, _ in lst for l in p["leaves"]}),
             askedOf=[m for m in models if any(m in p["models"] for p, _ in lst)])      # 이 학교 주변 학원을 이번 주에 추천한 AI
    json.dump({"week": week, "schools": index}, open(DIST / "data/schools.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    env.globals.update(nSchoolsAll=len(index))      # 검색할 수 있는 학교 수(계산 방법 화면)

    # ---- 지역 화면과 ‘안전시설이 먼저 필요한 곳’ 화면의 지도(app.js 5 마)에 사용하는 데이터
    (DIST / "data/r").mkdir(parents=True, exist_ok=True)
    short_name = lambda s: s.replace("등학교", "")
    by_region = collections.defaultdict(lambda: {"schools": {}, "walks": []})
    line_of = {}
    for sid, lst in schools.items():
        for p, r in lst:
            line_of[(sid, p["key"])] = r["shortLine"]
            for reg in dict.fromkeys(v["region"] for v in p["venues"]):
                R_ = by_region[reg]; g = r["shortLine"][0]
                s_ = R_["schools"].setdefault(sid, [sid, short_name(r["schoolName"]), g[0], g[1], 0]); s_[4] += 1
                if not r.get("round"):
                    R_["walks"].append([sid, r["shortLine"]])
    for reg, R_ in by_region.items():
        json.dump({"schools": sorted(R_["schools"].values(), key=lambda s: -s[4]), "walks": R_["walks"]}, open(DIST / f"data/r/{reg}.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    json.dump({"spots": [{"at": [t["lon"], t["lat"]], "n": t["walks"],
                          "gates": [[line_of[g][0][0], line_of[g][0][1], short_name(s[1])] for s in t["schools"] for g in [next((tuple(x) for x in t.get("through", []) if x[0] == s[0] and tuple(x) in line_of), None)] if g],
                          "lines": [line_of[tuple(x)] for x in t.get("through", []) if tuple(x) in line_of]} for t in SP["top"]]},
              open(DIST / "data/spots.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    # ---- 안전시설이 먼저 필요한 곳: 전국에서 경로가 가장 많이 겹치는 지점
    emit("/spots/", "spots.html", M.spots(SP["stats"], SP["top"]), [("학원 가는 길", "/"), ("안전시설이 먼저 필요한 곳", "/spots/")],
         top=[dict(t, schools=[s for s in t["schools"] if s[0] in SP["schools"] or s[0] in schools], ask=spot_ask_top(t, week)) for t in SP["top"]], sp=SP["stats"])

    # ---- question pages
    q_rows = []
    for q in snap["questions"]:
        f = F["perQuestion"][q["slug"]]
        ps = sorted(q_places.get(q["slug"], []), key=lambda p: (-len(p["models"]), -p["door"], p["name"]))
        named = [e for e in q["entities"] if e["models"]]
        missing = [e for e in named if (q["slug"], e["id"]) not in located]
        rl = regions[q["region"]]["label"]
        row = {"q": q, "f": f, "label": rl, "top3": pct(f["top3"], f["located"]), "baseTop3": pct(f["baseTop3"], f["base"]),
               "url": f"{BASE}/q/{q['slug']}/", "named": len(named)}
        q_rows.append(row)
        emit(*page("질문", q["slug"], q, rl, len(named), f),
             [("학원 가는 길", "/"), (rl, f"/r/{q['region']}/"), (q["leafKo"], f"/q/{q['slug']}/")],
             art={"tiles": [f["located"], f["top3"]]} if f["located"] else None, q=q, f=f, ps=ps, missing=missing, named=len(named), row=row, region=regions[q["region"]],
             sq=SAID["q"].get(q["slug"]) if SAID else None)

    # 모든 질문을 한 표로 정리: 질문별 페이지로 연결
    emit("/q/", "questions.html", M.questions_index(len(q_rows), len(models)), [("학원 가는 길", "/"), ("AI에게 한 질문", "/q/")],
         rows=sorted(q_rows, key=lambda x: (x["label"], x["q"]["leafKo"])), sqs=SAID["q"] if SAID else {})

    # ---- region pages
    reg_rows, reg_at = [], {}
    for slug, r in sorted(regions.items(), key=lambda t: t[1]["label"]):
        g = F["groups"].get("region:" + slug, {})
        qs = [x for x in q_rows if x["q"]["region"] == slug]
        sl = sorted(((sid, sch_meta[sid]["name"], len(v)) for sid, v in schools.items() if v[0][0]["region"] == slug), key=lambda t: -t[2])
        row = {"slug": slug, "label": r["label"], "g": g, "top3": pct(g.get("top3", 0), g.get("located", 0)),
               "baseTop3": pct(g.get("baseTop3", 0), g.get("base", 0)), "schools": len(sl)}
        # 이 지역 학교들의 시·군·구(다섯 곳 중 한 곳 이상). 검색창에 지역과 학교 이름을 함께 입력했을 때 그 지역의 학교를 먼저 표시하는 데 사용
        city = collections.Counter((sch_meta[sid]["address"] or "").split()[0] if " " not in r["label"] else school_city(sch_meta[sid]["address"]) for sid, _, _ in sl if sch_meta[sid]["address"])
        row["city"] = [c for c, n in city.most_common() if n * 5 >= sum(city.values())]
        xy = [sid_xy[sid] for sid, _, _ in sl if sid in sid_xy]                 # 지역에 있는 정문들의 중심: 목록 화면의 전국 지도에 점을 표시하는 위치
        row["at"] = "%.4f,%.4f" % T4326.transform(sum(x for x, _ in xy) / len(xy), sum(y for _, y in xy) / len(xy)) if xy else ""
        reg_rows.append(row); reg_at[slug] = row["at"]
        emit(*page("지역", slug, r["label"], g, len(sl), row["top3"], row["baseTop3"]),
             [("학원 가는 길", "/"), (r["label"], f"/r/{slug}/")], art={"tiles": [g["located"], g["top3"]]} if g.get("located") else None, r=r, row=row, qs=qs, sl=sl)
    emit("/r/", "regions.html", M.regions_index(len(reg_rows)), [("학원 가는 길", "/"), ("지역", "/r/")], rows=reg_rows)

    # ---- class pages
    for lr in leaf_rows:
        qs = sorted([x for x in q_rows if x["q"]["leaf"] == lr["leaf"]], key=lambda x: x["label"])
        emit(*page("과목", lr["leaf"], lr),
             [("학원 가는 길", "/"), (lr["ko"], f"/c/{lr['leaf']}/")], art={"tiles": [lr["located"], lr["hotN"]]}, lr=lr, qs=qs, at=reg_at)
    emit("/c/", "categories.html", M.categories_index(), [("학원 가는 길", "/"), ("과목", "/c/")])

    # 첫 화면 검색창(app.js 2)에서 학교 이름 외에 검색할 수 있는 항목: 학원 이름, AI에게 한 질문(“일산 미술학원”), 지역, 과목.
    #   places  [이름, 주소의 slug, 지역, 과목, 이번 주에 추천한 AI 수, 경로 데이터(data/p/…json)의 번호]
    #   qs      [질문 slug, GenRank.com이 AI에게 한 질문에서 ‘추천해 줘’를 뺀 것, 위치가 확인된 학원 수, 지역 이름]
    #   regions [지역 slug, 이름, 학교 수, 그 지역 학교들의 시·군·구], leaves [과목 slug, 이름, AI가 추천한 학원 수, 같은 뜻으로 쓰는 단어]
    json.dump({"week": week,
               "places": [[p["name"], p["slug"], p["regionLabel"], "·".join(p["leaves"]), len(p["models"]), p["pid"]] for p in places],
               "qs": [[x["q"]["slug"], re.sub(r"\s*추천해 줘$", "", x["q"]["text"]), x["f"]["located"], x["label"]] for x in q_rows],
               "regions": [[x["slug"], x["label"], x["schools"], x["city"]] for x in reg_rows],
               "leaves": [[lr["leaf"], lr["ko"], lr["located"], ["피아노학원"] if lr["ko"] == "음악학원" else []] for lr in leaf_rows]},
              open(DIST / "data/places.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    # ---- home, about
    # 이번 주 예시 경로: 첫 화면의 그림과 지도, 아이 눈높이 장면, ‘아이 눈높이로 걸어 보기’, 주소 없이 연 아이와 함께 걷기(/go/), 3D 화면 이미지에 모두 사용.
    # 매주 데이터에서 다시 고름. 걸으면서 알림이 여러 번 바뀌고, 조금만 더 걸으면 위험 구간이 줄어드는 것이 잘 보이는 경로:
    #   AI 2개 이상이 추천한 태권도장, 미술학원, 음악학원 중 상호명이 정확히 일치하고 성인 대상이 아닌 곳,
    #   거리 350~700m(보행로가 끊겨 크게 우회하는 경로 제외), 위험 상위 3% 구간이 두 곳 이상이고 전체의 15~45%,
    #   첫 위험 구간이 정문에서 60m 넘게 떨어져 있어 ‘30m 앞’ 알림이 먼저 나오는 경로,
    #   90m 이내로 더 걸으면 위험 구간이 줄고 신호등 없는 횡단보도가 늘지 않는 경로 중 (줄어드는 위험 구간 − 더 걷는 거리)가 가장 큰 것.
    young = {"태권도장", "미술학원", "음악학원"}

    def hot_runs(line):
        lv = [max(a[2], b[2]) for a, b in zip(line, line[1:])]
        return sum(1 for i, v in enumerate(lv) if v == 3 and (i == 0 or lv[i - 1] != 3))

    def first_hot(p, line):
        """정문(경로의 첫 점)에서 첫 위험 상위 3% 구간까지의 거리(m)를 돌려줍니다. 없으면 None."""
        kx = 111320.0 * math.cos(math.radians(p["lat"])); cum = 0.0
        for a, b in zip(line, line[1:]):
            if max(a[2], b[2]) == 3:
                return cum
            cum += math.hypot((b[0] - a[0]) * kx, (b[1] - a[1]) * 110540.0)
        return None

    def options(kinds, ai, dist, share, runs, lead):
        """조건에 맞는 경로의 목록. kinds: 과목(None이면 모든 과목), ai: 추천한 AI의 수, dist: 거리(m), share: 위험 구간의 비율, runs: 위험 구간의 수, lead: 정문에서 첫 위험 구간까지(m)"""
        return [(r["short"]["l3"] - r["safe"]["l3"] - (r["safe"]["len"] - r["short"]["len"]), len(p["models"]), p["name"], p, r) for p in places
                if not p["adult"] and len(p["models"]) >= ai and p["match"] == "exact" and (kinds is None or set(p["leaves"]) <= kinds)
                for r in p["routes"] if "safe" in r and not r.get("round") and dist[0] <= r["short"]["len"] <= dist[1]
                and share[0] <= r["short"]["l3"] / r["short"]["len"] <= share[1] and hot_runs(r["shortLine"]) >= runs and (first_hot(p, r["shortLine"]) or 0) >= lead
                and r["safe"]["l3"] < r["short"]["l3"] and 0 <= r["safe"]["len"] - r["short"]["len"] <= 90 and r["safe"]["unsig"] <= r["short"]["unsig"]]
    cands = options(young, 2, (350, 700), (0.15, 0.45), 2, 60)
    wide = options(None, 1, (300, 800), (0.10, 0.60), 1, 40)      # 위의 조건을 조금 넓혀 모든 과목에서 찾은 경로
    if not cands:      # 조건에 맞는 경로가 없는 주: 위험 구간이 가장 많이 줄어드는 가까운 경로
        cands = [(r["short"]["l3"] - r["safe"]["l3"], len(p["models"]), p["name"], p, r) for p in places
                 if not p["adult"] and len(p["models"]) >= 2 and p["match"] == "exact" and set(p["leaves"]) <= young
                 for r in p["routes"] if "safe" in r and r["short"]["len"] <= 600 and r["safe"]["len"] - r["short"]["len"] <= 90
                 and r["safe"]["unsig"] <= r["short"]["unsig"] and r["short"]["len"] <= 1.6 * r.get("crow", 0)]
    if not cands:
        cands = [(0, len(p["models"]), p["name"], p, p["routes"][0]) for p in places if p["routes"]]

    # 같은 질문의 학원 중 그 학교에서 걸어갈 수 있는 곳이 3곳 이상인 경로를 먼저 고름: ‘예시 답변으로 체험하기’에서 비교할 학원이 필요함
    def peers(c):
        p, r = c[3], c[4]
        return min(3, sum(1 for o in q_places.get(p["qs"][0]["slug"], []) if not o["adult"] and any(x["school"] == r["school"] and not x.get("round") for x in o["routes"]))) if r else 0

    def ranked(lst):
        # 예시 문장이 길어지지 않도록 질문, 학원 이름, 학교 이름을 합쳐 38자 이내인 경로를 먼저 고름(없으면 그대로)
        brief = [c for c in lst if c[4] and len(c[3]["qs"][0]["text"]) + len(c[3]["name"]) + len(sch_meta[c[4]["school"]]["name"]) <= 38]
        return sorted(brief or lst, key=lambda t: (peers(t),) + t[:3], reverse=True)

    # 아이 눈높이 장면(#eye)에는 신호등 없는 횡단보도가 필요함. 안전경로로 가면 그런 횡단보도가 줄어들고(fewer) 위험 구간이 남지 않는(clear) 경로부터 차례로 확인.
    # 첫 횡단보도가 정문에서 40m 넘게 떨어져 있어야 걷다가 멈추는 연습이 됨(apart)
    fewer = lambda c: bool(c[4]) and "safe" in c[4] and c[4]["short"]["unsig"] > c[4]["safe"]["unsig"]
    clear = lambda c: bool(c[4]) and "safe" in c[4] and c[4]["safe"]["l3"] == 0
    apart = lambda c: bool(c[4]) and bool(c[4]["road"]["meta"]["short"]["x"]) and c[4]["road"]["meta"]["short"]["x"][0][0] >= 40
    pick, both = None, cands + wide
    for group in ([c for c in cands if fewer(c) and clear(c)], [c for c in wide if fewer(c) and clear(c)], [c for c in both if fewer(c)]):
        pick = pick or next((c for c in ranked(group) if apart(c)), None)
    _, _, _, ex, exr = pick or next((c for c in ranked(cands) if c[4] and "safe" in c[4]), ranked(cands)[0])
    # 시연 영상에 나온 경로(inputs/featured.json)에서 이번 주에도 위험 구간과 횡단보도가 줄어들면 그대로 사용: 영상을 보고 온 사용자가 같은 경로를 볼 수 있음.
    # 그 학원이 이번 주에 추천되지 않았거나 안전경로가 없어지면 위에서 고른 경로를 사용
    fp = ROOT / "inputs/featured.json"
    if fp.exists():
        want = json.load(open(fp, encoding="utf-8"))
        same = next(((0, len(p["models"]), p["name"], p, r) for p in places if p["slug"] == want["place"] for r in p["routes"]
                     if r["school"] == want["school"] and "safe" in r and r["safe"]["l3"] < r["short"]["l3"]), None)
        # 그 학원이 빠진 주에는 첫 화면의 동네 모형(site/town.py) 안에 있는 다른 추천 학원 중에서, 모형을 만든 학원과 가장 가까운 곳
        inside = sorted((d, -len(p["models"]), p["name"], p, r) for p in places if not p["adult"] for r in p["routes"] if "safe" in r and r["safe"]["l3"] < r["short"]["l3"] and fewer((0, 0, "", p, r))
                        for d in [town.reach(r["school"], p, r)] if d is not None) if not (same and fewer(same)) else []
        if same and fewer(same):
            _, _, _, ex, exr = same
        elif inside:
            _, _, _, ex, exr = inside[0]
    best_by_sido = {}
    for sid, lst in schools.items():
        lab = regions[lst[0][0]["region"]]["label"]
        k = lab.split()[0]
        if k not in best_by_sido or len(lst) > best_by_sido[k]["n"]:
            best_by_sido[k] = {"id": sid, "name": sch_meta[sid]["name"], "where": lab, "n": len(lst)}
    quick = sorted(best_by_sido.values(), key=lambda q: -q["n"])[:6]
    gaps = [dict(g, label=regions[g["region"]]["label"]) for g in F.get("gaps", []) if g["region"] in regions]
    # ‘예시 답변으로 체험하기’: 이번 주 한 질문에서 AI가 추천한 학원 이름 3개로 만든 문장(실제 AI 답변이 아님).
    # 누르면 검색창에 입력되고, 위험 구간이 짧은 순서로 정리됨. 순서가 바뀌는 것이 잘 보이도록
    # 한 학교에서 모두 걸어갈 수 있고 위험 구간의 길이 차이가 고른 3곳을 골라, 문장에는 가장 긴 곳부터 적음
    sample, sampleSchool, top = "", "", None
    for q in snap["questions"]:
        by = {}
        for p in q_places.get(q["slug"], []):
            k = re.sub(r"\W", "", p["name"])
            if p["adult"] or not 5 <= len(k) <= 12:
                continue
            for r in p["routes"]:
                if not r.get("round"):
                    by.setdefault(r["school"], {})[k] = (r["short"]["l3"], p)
        for sid, d in by.items():
            lst = sorted(d.values(), key=lambda t: (t[0], t[1]["name"])); lo, hi = lst[0], lst[-1]
            for mid in lst[1:-1]:
                rank = (min(mid[0] - lo[0], hi[0] - mid[0], 90), sum(len(t[1]["models"]) for t in (lo, mid, hi)), sid)
                if rank[0] >= 20 and (top is None or rank > top[0]):
                    top = (rank, q["text"].replace(" 추천해 줘", ""), [hi[1]["name"], lo[1]["name"], mid[1]["name"]], sid)
    if top:
        sample, sampleSchool = f"{top[1]}으로는 {', '.join(top[2][:-1])}, {eul(top[2][-1])} 추천합니다.", top[3]
    # 첫 화면에 표시할 위험 지점: 경로가 가장 많이 겹치는 격자(안전시설이 먼저 필요한 곳 1위)와 그곳을 지나는 모든 경로
    kt, ks = SP["top"][0], SP["stats"]
    kl = [tuple(x) for x in kt.get("through", []) if tuple(x) in line_of]
    over = None
    if len(kl) >= 8 and ks["schools4"] >= 50:
        kg = [[*line_of[g][0][:2], short_name(s[1])] for s in kt["schools"] for g in [next((x for x in kl if x[0] == s[0]), None)] if g]
        over = dict(knot(kt, [line_of[x] for x in kl], kg), n=kt["walks"], places=kt["places"], where=kt["where"], share=round(100 * ks["half"] / ks["schools4"], 1),
                    half=ks["half"], schools=ks["schools4"], names=("와 " if len(kg) == 2 else ", ").join(g[2] for g in kg), count=len(SP["top"]))
        over["svg"] = Markup(over["svg"])
    road = exr["road"] if exr else None                         # 첫 화면의 예시 경로. 시뮬레이션에서 쓰는 값(road.meta)은 HTML에 함께 넣음
    # 첫 화면의 지도(app.js 5 가)에 필요한 값도 HTML에 함께 넣음: 학원 위치, 위험 격자(상위 3%, 7%), 두 경로의 좌표, 이 학교에서 걸어갈 수 있는 다른 AI 추천 학원의 위치
    exloc = None
    if exr:
        exloc = json.dumps({"lat": ex["lat"], "lon": ex["lon"],
                            "cx": round(ex["x"] - math.floor(ex["x"] / 50) * 50, 1), "cy": round(ex["y"] - math.floor(ex["y"] / 50) * 50, 1),
                            "cells": [c for c in ex.get("cells", []) if c[2] >= 2],
                            "short": exr["shortLine"], "safe": exr.get("safeLine"),
                            "oth": [r["shortLine"][-1][:2] for p, r in schools.get(exr["school"], []) if p["pid"] != ex["pid"] and not r.get("round") and r.get("shortLine")]},
                           ensure_ascii=False, separators=(",", ":"))
    # 아이 눈높이 장면(app.js 10)에 필요한 값: 예시 경로의 첫 번째 신호등 없는 횡단보도와 그 주변에 실제로 있는 건물
    street = None
    if exr and road["meta"]["short"]["x"]:
        street = streetview.scene(exr["shortLine"], road["meta"]["short"]["x"][0], road["meta"]["short"]["len"], ex["lat"])
    facts_ctx = dict(
         z=F.get("z"), gaps=gaps,
         gapsMore=[g for g in gaps if g["gap"] > max(0, (head["top3"] or 0) - (head["baseTop3"] or 0))][:3] if (head["top3"] or 0) > (head["baseTop3"] or 0) else [],
         gapsRev=[g for g in gaps if g["gap"] < 0][-2:],
         byCount=F["byCount"], byModel=F["byModel"], trendZ=F["countTrendZ"], top=F["byCount"][-1], one=F["byCount"][0],
         strict={"rows": F["byCountOne"], "z": F["countTrendZOne"], "merged": F["merged"], "dir": leaning(F["byCountOne"], F["countTrendZOne"])["dir"]} if F.get("byCountOne") else None,   # 여러 이름을 합친 학원을 제외하고 다시 계산한 값
         sp=SP["stats"], spTop=SP["top"][0])
    # 검색엔진에 페이지 구성을 알리는 데이터(schema.org): 예시 경로의 질문, 학원, 과목 페이지의 제목, 설명, 공유 이미지
    said_of = {path: (title, desc) for path, title, desc in metas}
    parts = [f"/q/{ex['qs'][0]['slug']}/", f"/e/{ex['slug']}/", f"/c/{ex['qs'][0]['slug'].split('--')[0]}/"] if ex else []
    site_ld = {"@context": "https://schema.org", "@type": "WebSite", "name": "학원 가는 길", "url": SITE + "/", "inLanguage": "ko", "hasPart": [
        {"@type": "WebPage", "url": SITE + quote(u), "name": said_of[u][0], "description": said_of[u][1], "image": f"{SITE}/og/{og_id(u)}.png"} for u in parts if u in said_of]}
    emit("/", "home.html", M.home(head, len(models), SAID),
         [("학원 가는 길", "/")], art={"file": "site/home-share.png"},
         street=street, ld=[site_ld], ex=ex, exr=exr, exq=ex["qs"][0], exn=len(schools.get(exr["school"], [])) if exr else 0, sample=sample, sampleSchool=sampleSchool,
         road=road, weekly=dict(n=len(schools.get(exr["school"], [])), fresh=sum(1 for p, _ in schools.get(exr["school"], []) if p["new"])) if exr else None, town=town.overlay(exr["school"], ex, exr, road, [(p["lon"], p["lat"], len(p["models"]), p is ex) for p, r in schools.get(exr["school"], []) if not p["adult"]]) if exr else None, venueStats=json.load(open(ROOT / "work/venues.json", encoding="utf-8"))["stats"], exloc=exloc, over=over, cutMore=compare.more(head["cutExtra"]), nQuestions=len(snap["questions"]),
         regs=reg_rows, blocks=regionblocks.lay(reg_rows), quick=quick, newCount=sum(1 for p in places if p["new"]), churn=F["churn"], **facts_ctx)
    emit("/eye/", "eye.html", M.eye(), [("학원 가는 길", "/"), ("아이 눈높이", "/eye/")], art={"file": "site/eye-share.png"},
         spot=json.loads((ROOT / "site/eye.json").read_text(encoding="utf-8")), nQuestions=len(snap["questions"]))
    emit("/go/", "go.html", M.go(), [("학원 가는 길", "/"), ("아이와 함께 걷기", "/go/")], ex=ex, exr=exr)
    emit("/about/", "about.html", M.about(),
         [("학원 가는 길", "/"), ("계산 방법", "/about/")], stats=json.load(open(ROOT / "work/venues.json", encoding="utf-8"))["stats"], merged=F.get("merged"), ex=ex, exr=exr,
         cutMore=compare.more(head["cutExtra"]), **facts_ctx)

    # ---- sitemap, robots, 404
    urls = "".join(f"<url><loc>{SITE}{quote(p)}</loc><lastmod>{week}</lastmod></url>" for p in pages + ["/3d/"])   # /3d/는 view3d/assemble.py에서 생성
    # <!-- build … -->: 배포 후 점검(tests/live_check.py --build)에서 새 버전이 실제 주소에 보일 때까지 기다리는 데 사용(배포 직후에는 이전 sitemap이 남아 있을 수 있음)
    build = re.sub(r"[^\w.-]", "", os.environ.get("BUILD_ID", "local"))
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><!-- build {build} --><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>', encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
    (DIST / "404.html").write_text(env.get_template("404.html").render(title="페이지를 찾을 수 없습니다 | 학원 가는 길", desc="주소가 바뀌었거나 이번 주 AI 답변에 나오지 않은 곳입니다.", path="/404.html", og="none", crumbs=[], jsonld="{}",
                                                                      lostRegions=json.dumps({k: v["label"] for k, v in regions.items()}, ensure_ascii=False), blocks=regionblocks.lay(reg_rows)), encoding="utf-8")
    (DIST / ".nojekyll").write_text("")
    key = (ROOT / "site/indexnow.key").read_text().strip()               # 검색엔진에 바뀐 주소를 알릴 때(tools/indexnow.py) 사용하는 공개 확인용 파일
    (DIST / f"{key}.txt").write_text(key)
    json.dump(ogs, open(ROOT / "work/og.json", "w", encoding="utf-8"), ensure_ascii=False)
    report_meta(metas, week)
    t = typecut.build(DIST)                                                # 화면에 나오는 글자만 담은 글꼴 → assets/type.css, type-more.css
    print(f"pages={len(pages)} places={len(places)} schools={len(schools)} questions={len(q_rows)} regions={len(reg_rows)} base={BASE!r} "
          f"type={t['chars']}자 {t['bytes'][0] // 1024}+{t['bytes'][1] // 1024}KB")


if __name__ == "__main__":
    main()
