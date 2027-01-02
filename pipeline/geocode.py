#!/usr/bin/env python3
"""work/snapshot.json x inputs/stores_edu.csv.gz -> work/venues.json

AI가 추천한 학원 이름을 공공 상가 정보(소상공인시장진흥공단 상가(상권)정보)의 상호와 비교해 위치를 찾습니다.
잘못된 위치를 표시하는 것보다 제외하는 편이 낫다고 보고, 확실한 경우에만 위치를 정합니다.
 - 질문의 지역(시·군·구) 안에서 먼저 찾습니다.
 - 지역 밖(같은 시·도)의 상호는, AI가 답변에서 학원 이름 옆에 적은 동네 이름이 그 상호의 주소와 일치할 때만 인정합니다
   (다른 도시에 있는 같은 이름의 학원을 잘못 연결하지 않기 위해서입니다).
 - 점수가 같은 후보 두 곳이 150m 넘게 떨어져 있으면 어느 쪽인지 알 수 없으므로 제외합니다.
"""
import csv, gzip, json, re, math, pathlib, unicodedata, collections

ROOT = pathlib.Path(__file__).resolve().parent.parent
GENERIC = re.compile(r"어학원|영어전문학원|수학전문학원|전문학원|보습학원|입시학원|학원|교습소|공부방|영어|수학|미술|음악|피아노|태권도|체육관|도장|캠퍼스|본원|분원|본관|본점|직영점|아카데미|스쿨|교육원|센터")
SUB = {
    "services-education-english": ("입시·교과학원", "외국어학원"),
    "services-education-math": ("입시·교과학원",),
    "services-education-art": ("미술학원", "기타 예술/스포츠 교육기관"),
    "services-education-music": ("음악학원",),
    "services-fitness-martial-arts": ("태권도/무술학원",),
}
SIDO_SHORT = {"서울특별시": "서울", "부산광역시": "부산", "대구광역시": "대구", "인천광역시": "인천", "광주광역시": "광주",
              "대전광역시": "대전", "울산광역시": "울산", "세종특별자치시": "세종", "경기도": "경기", "강원특별자치도": "강원",
              "충청북도": "충북", "충청남도": "충남", "전북특별자치도": "전북", "전라남도": "전남", "경상북도": "경북",
              "경상남도": "경남", "제주특별자치도": "제주"}


def full(s):
    s = unicodedata.normalize("NFC", s or "").lower()
    return re.sub(r"[\s\W_]+", "", s)


def noparen(s):
    return re.sub(r"[\(\[（].*?[\)\]）]", "", s or "")


def core(s, drop=()):
    t = full(noparen(s))
    for d in drop:
        if d and t.startswith(d) and len(t) > len(d) + 1:
            t = t[len(d):]
    t = GENERIC.sub("", t)
    return t


def stem(d):
    return re.sub(r"[0-9제·.]+", "", d or "").rstrip("동읍면") or d


def dist_m(a, b):
    k = 111320.0
    return math.hypot((a["lon"] - b["lon"]) * k * math.cos(math.radians(a["lat"])), (a["lat"] - b["lat"]) * k)


def load_stores():
    by_sido = collections.defaultdict(list)
    with gzip.open(ROOT / "inputs/stores_edu.csv.gz", "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            try:
                r["lat"] = float(r["lat"]); r["lon"] = float(r["lon"])
            except ValueError:
                continue
            for k in ("name", "branch", "sub", "sido", "sigungu", "dong", "addr"):
                r[k] = unicodedata.normalize("NFC", r[k] or "")
            r["addr"] = re.sub(r"^(\S+) \1 ", r"\1 ", r["addr"])      # 세종시는 시도와 시군구의 이름이 같아 원본 주소에 두 번 적혀 있음
            by_sido[r["sido"]].append(r)
    return by_sido


def main():
    snap = json.load(open(ROOT / "work/snapshot.json", encoding="utf-8"))
    stores = load_stores()
    idx_cache = {}

    def index(sido, sigungu):
        key = (sido, sigungu)
        if key in idx_cache:
            return idx_cache[key]
        short = SIDO_SHORT.get(sido, "")
        rows = [s for s in stores.get(sido, []) if not sigungu or s["sigungu"].startswith(sigungu)]
        by_core = collections.defaultdict(list)
        for s in rows:
            if "f" not in s:
                s["f"] = full(s["name"] + s["branch"]); s["fn"] = full(s["name"])
                s["c"] = core(s["name"], (short,))
            if len(s["c"]) >= 2:
                by_core[s["c"]].append(s)
        idx_cache[key] = (rows, by_core)
        return idx_cache[key]

    venues, stats = [], collections.Counter()
    for q in snap["questions"]:
        reg = snap["regions"][q["region"]]
        sido = reg["parentName"] or reg["name"]
        sigungu = reg["name"] if reg["parentName"] else ""
        short = SIDO_SHORT.get(sido, "")
        drop = tuple(sorted({short, full(sido)} | {full(a) for a in reg["aliases"]}, key=lambda a: (-len(a), a)))   # 긴 이름부터, 길이가 같으면 가나다순(실행할 때마다 같은 결과)
        for e in q["entities"]:
            if not e["models"]:
                continue
            stats["named"] += 1
            ef, ec = full(noparen(e["name"])), core(e["name"], drop)
            if len(ec) < 2:
                stats["too_generic"] += 1
                continue
            hints = [stem(h) for h in e["hints"]]
            best = None
            for wide, scope in enumerate(((sido, sigungu), (sido, "")) if sigungu else ((sido, ""),)):
                rows, by_core = index(*scope)
                cands = {}
                for s in by_core.get(ec, []):
                    cands[id(s)] = (0.9 if s["fn"] != ef and s["f"] != ef else 1.0, s)
                if not cands and len(ec) >= 3:
                    for c, lst in by_core.items():
                        if len(c) >= 3 and (ec in c or c in ec):
                            ratio = min(len(c), len(ec)) / max(len(c), len(ec))
                            if ratio >= 0.6:
                                for s in lst:
                                    cands[id(s)] = (0.7 + 0.15 * ratio, s)
                scored = []
                for sc, s in cands.values():
                    if s["sub"] in SUB[q["leaf"]]:
                        sc += 0.05
                    hit = any(h and len(h) >= 2 and (h in s["dong"] or h in s["addr"]) for h in hints)
                    if hit:
                        sc += 0.12
                    br = full(s["branch"])
                    if br and len(br) >= 2 and (br in full(e["name"]) or any(stem(br)[:2] in h for h in hints)):
                        sc += 0.08
                    scored.append((sc, hit, s))
                if not scored:
                    continue
                scored.sort(key=lambda t: -t[0])
                top = scored[0]
                rivals = [t for t in scored[1:] if top[0] - t[0] < 0.06 and dist_m(top[2], t[2]) > 150]
                if rivals:
                    stats["ambiguous"] += 1
                    best = None
                    break
                if top[0] >= 0.78 and (not wide or top[1]):   # 지역 밖의 상호는 답변에 나온 동네 이름이 주소와 일치할 때만 인정
                    best = top
                    break
                if wide and top[0] >= 0.78:
                    stats["outside_region_dropped"] += 1
            if not best:
                stats["unlocated"] += 1
                continue
            sc, hit, s = best
            stats["located"] += 1
            stats["q_" + ("exact" if sc >= 1.0 else "core" if sc >= 0.9 else "partial")] += 1
            venues.append({"eid": e["id"], "slug": e["slug"], "name": e["name"], "question": q["slug"], "leaf": q["leaf"],
                           "leafKo": q["leafKo"], "region": q["region"], "models": e["models"], "m4": e["m4"],
                           "t4": e["t4"], "w4": e.get("w4", {}), "adult": e["adult"], "new": e["new"], "rank": e["rank"],
                           "store": s["name"] + (" " + s["branch"] if s["branch"] else ""), "sub": s["sub"],
                           "addr": s["addr"], "dong": s["dong"], "sigungu": s["sigungu"], "sido": s["sido"],
                           "lat": round(s["lat"], 6), "lon": round(s["lon"], 6),
                           "match": "exact" if sc >= 1.0 else "core" if sc >= 0.9 else "partial"})
    json.dump({"week": snap["week"], "venues": venues, "stats": stats},
              open(ROOT / "work/venues.json", "w", encoding="utf-8"), ensure_ascii=False)
    print(dict(stats), "rate=%.1f%%" % (100 * stats["located"] / max(1, stats["named"])))
    by = collections.Counter(); tot = collections.Counter()
    for q in snap["questions"]:
        tot[q["leafKo"]] += sum(1 for e in q["entities"] if e["models"])
    for v in venues:
        by[v["leafKo"]] += 1
    print({k: f"{by[k]}/{tot[k]}" for k in tot})


if __name__ == "__main__":
    main()
