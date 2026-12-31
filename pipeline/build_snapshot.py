#!/usr/bin/env python3
"""raw/q/*.json (GenRank.com API 응답) -> work/snapshot.json

응답에서 화면에 필요한 항목만 추립니다: 이번 주에 어느 AI가 어느 학원을 추천했는지(responses[].entities), AI별로 최근 4주 중
몇 주나 추천했는지(cells_4w의 mentions / trials), 답변에서 학원 이름 옆에 적힌 동네 이름(위치를 찾는 단서), 측정 주(week_start).
"""
import json, re, glob, os, pathlib, collections

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = pathlib.Path(os.environ.get("GENRANK_RAW") or ROOT / "raw")   # weekly.py에서는 주마다 다른 폴더에 저장
LEAF_KO = {
    "services-education-english": "영어학원",
    "services-education-math": "수학학원",
    "services-education-art": "미술학원",
    "services-education-music": "음악학원",
    "services-fitness-martial-arts": "태권도장",
}
ADULT = re.compile(r"토익|토플|회화|성인|직장인|편입|공무원|아이엘츠|IELTS|오픽|OPIc|텝스|TEPS|유학|취업|승진|입시미술|입시 미술|실용음악", re.I)
ADULT_LEAVES = {"services-education-english", "services-education-art", "services-education-music"}
KID = re.compile(r"초등|유아|어린이|유치|초중|초·중|키즈|주니어|아이들|초1|초2|초3|저학년")
DONG = re.compile(r"([가-힣0-9]{1,6}(?:동|읍|지구|신도시))(?![가-힣])")


def squash(s):
    return re.sub(r"[\s\W_]+", "", s or "")


def hints_for(name, text):
    """Neighbourhood words on the line that names the academy and on the nearest heading above it."""
    out = []
    key = squash(name)
    if not key or not text:
        return out, ""
    lines = text.splitlines()
    head = ""
    ctx = ""
    for ln in lines:
        s = ln.strip()
        if not s:
            continue
        is_head = s.startswith("#") or (s.startswith("**") and s.rstrip(":： ").endswith("**")) or s.endswith(":")
        if is_head and key not in squash(s):
            head = s
            continue
        if key in squash(s):
            ctx += " " + s
            for src in (s, head):
                for d in DONG.findall(src):
                    if d not in out:
                        out.append(d)
    return out[:6], ctx.strip()[:400]


def main():
    regions = {r["id"]: r for r in json.load(open(RAW / "regions.json", encoding="utf-8"))["regions"]}
    by_slug = {r["slug"]: r for r in regions.values()}
    out_regions = {}
    questions = []
    weeks = collections.Counter()
    models = {}
    for p in sorted(glob.glob(str(RAW / "q/*.json"))):
        d = json.load(open(p, encoding="utf-8"))
        q = d["question"]
        leaf, rslug = q["slug"].split("--", 1)
        if leaf not in LEAF_KO or rslug not in by_slug:
            continue
        r = by_slug[rslug]
        par = regions.get(r.get("parent_id") or "", None)
        out_regions[rslug] = {"name": r["name_ko"], "level": r["level"], "parent": par["slug"] if par else None,
                              "parentName": par["name_ko"] if par else None, "aliases": r.get("aliases", [])}
        for m in d.get("models") or []:
            models[m["model_id"]] = m.get("name") or m["model_id"]
        weeks[d["week_start"]] += 1
        ent = {e["id"]: {"id": e["id"], "slug": e["slug"], "name": e["name"], "models": [], "rank": None,
                         "m4": 0, "t4": 0, "hints": [], "ctx": ""} for e in d.get("entities") or []}
        ok = 0
        for resp in d.get("responses") or []:
            if resp.get("status") != "ok":
                continue
            ok += 1
            for e in resp.get("entities") or []:
                x = ent.setdefault(e["id"], {"id": e["id"], "slug": e["slug"], "name": e["name"], "models": [],
                                             "rank": None, "m4": 0, "t4": 0, "hints": [], "ctx": ""})
                if resp["model_id"] not in x["models"]:
                    x["models"].append(resp["model_id"])
                if e.get("rank") and (x["rank"] is None or e["rank"] < x["rank"]):
                    x["rank"] = e["rank"]
                h, ctx = hints_for(e["name"], resp.get("response_text") or "")
                for t in h:
                    if t not in x["hints"]:
                        x["hints"].append(t)
                if ctx and len(x["ctx"]) < 300:
                    x["ctx"] = (x["ctx"] + " " + ctx).strip()[:400]
        trials = collections.Counter()
        cells4 = d.get("cells_4w") or {}                  # 최근 4주 표가 빠진 응답도 그 주의 답변만으로 처리
        for c in cells4.get("cells") or []:
            x = ent.get(c["entity_id"])
            if x is None:
                continue
            x["m4"] += c["mentions"] or 0
            if c["mentions"]:
                x.setdefault("w4", {})[c["model_id"]] = [c["mentions"], c["trials"] or 0]   # 이 AI가 최근 4주 중 몇 주나 추천했는지
            trials[c["model_id"]] = max(trials[c["model_id"]], c["trials"] or 0)
        t4 = sum(trials.values())
        ents = []
        for x in ent.values():
            x["t4"] = t4
            blob = x["name"] + " " + x["ctx"]
            x["adult"] = leaf in ADULT_LEAVES and bool(ADULT.search(blob)) and not KID.search(blob)
            x["kid"] = bool(KID.search(blob))
            x["new"] = bool(x["models"]) and x["m4"] <= len(x["models"])
            del x["ctx"]
            ents.append(x)
        ents.sort(key=lambda x: (-len(x["models"]), -x["m4"], x["name"]))
        questions.append({"slug": q["slug"], "leaf": leaf, "leafKo": LEAF_KO[leaf], "region": rslug, "text": q["text"],
                          "week": d["week_start"], "answers": ok, "from": cells4.get("from_week") or d["week_start"],
                          "to": cells4.get("to_week") or d["week_start"], "entities": ents})
    week = weeks.most_common(1)[0][0]
    snap = {"week": week, "models": models, "regions": out_regions, "questions": questions}
    os.makedirs(ROOT / "work", exist_ok=True)
    json.dump(snap, open(ROOT / "work/snapshot.json", "w", encoding="utf-8"), ensure_ascii=False)
    n_all = sum(len(q["entities"]) for q in questions)
    n_now = sum(1 for q in questions for e in q["entities"] if e["models"])
    print(f"week={week} weeks={dict(weeks)} questions={len(questions)} regions={len(out_regions)} "
          f"entities_4w={n_all} named_this_week={n_now}")
    by_leaf = collections.Counter()
    for q in questions:
        by_leaf[q["leafKo"]] += sum(1 for e in q["entities"] if e["models"])
    print(dict(by_leaf))
    print("adult-tagged this week:", sum(1 for q in questions for e in q["entities"] if e["models"] and e["adult"]),
          "with hints:", sum(1 for q in questions for e in q["entities"] if e["models"] and e["hints"]))


if __name__ == "__main__":
    main()
