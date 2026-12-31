#!/usr/bin/env python3
"""raw/q/*.json (GenRank.com API 응답) -> work/said.json

AI가 학원을 추천하면서 가는 길을 얼마나 언급하는지 단어로 집계합니다. GenRank.com 순위표에는 없는 활용 방법입니다.
API 응답에 들어 있는 답변(responses[].response_text)을 문장으로 나누고, 아래 단어가 나온 답변이 몇 건인지 셉니다.

  car    셔틀·차량         셔틀, 차량 운행, 통학 차량, 픽업, 승하차 …
  route  동선              동선
  walk   걸어서            도보, 걸어서, 걸어갈 …
  safe   길의 안전         한 문장에 ‘안전’이나 ‘위험’과 길을 가리키는 단어(동선, 통학, 등하원, 귀가, 도보, 걸어 …)가 함께 나온 경우
  spot   횡단보도·신호등    횡단보도, 신호등, 건널목, 보호구역, 스쿨존, 교통사고, 찻길, 육교
  tryit  걸어 보라는 조언   직접 걸어, 걸어 보

답변 원문은 저장하지 않습니다. 저장하는 것은 단어별 답변 수(전체, AI별, 과목별, 질문별)와
화면에 인용할 문장 최대 3개(문장당 140자 이하, 어느 AI가 어느 질문에 답한 문장인지 함께 기록)뿐입니다.
집계 기준은 화면의 ‘계산 방법’에도 똑같이 적었습니다(site/templates/about.html #said).
"""
import collections, glob, json, os, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = pathlib.Path(os.environ.get("GENRANK_RAW") or ROOT / "raw")
LEAF_KO = {
    "services-education-english": "영어학원",
    "services-education-math": "수학학원",
    "services-education-art": "미술학원",
    "services-education-music": "음악학원",
    "services-fitness-martial-arts": "태권도장",
}
WALKW = r"도보(?!다)|걸어서|걸어\s?[가갈다보]|걷는|걸을"          # ‘속도보다’, ‘진도보다’에 들어 있는 ‘도보’는 제외
WAYW = r"동선|통학|등하원|등·하원|등하교|등원|하원|하교|귀가|혼자\s?다니|오가|오갈|" + WALKW
PAT = {
    "car": re.compile(r"셔틀|차량\s?운행|차량\s?운영|차량\s?지원|통학\s?차량|통학\s?버스|학원\s?차량|등하원\s?차량|픽업|승하차"),
    "route": re.compile(r"동선"),
    "walk": re.compile(WALKW),
    "spot": re.compile(r"횡단보도|신호등|건널목|보호구역|스쿨존|교통사고|찻길|(?<!체)육교"),
    "tryit": re.compile(r"직접\s?걸어|걸어\s?보"),
}
SAFE, WAY = re.compile(r"안전|위험"), re.compile(WAYW)
KINDS = ["car", "route", "walk", "safe", "spot", "tryit"]
WORDS = {                                                     # 화면에 표시하는 설명(about.html #said)
    "car": "셔틀, 차량 운행, 차량 운영, 차량 지원, 통학 차량, 통학 버스, 학원 차량, 등하원 차량, 픽업, 승하차",
    "route": "동선",
    "walk": "도보, 걸어서, 걸어가·걸어갈·걸어 다닐·걸어 보, 걷는, 걸을",
    "safe": "한 문장 안에 ‘안전’이나 ‘위험’과, 길을 가리키는 단어(동선, 통학, 등하원, 등하교, 등원, 하원, 하교, 귀가, 혼자 다니, 오가, 도보, 걸어 …)이 함께 나옴",
    "spot": "횡단보도, 신호등, 건널목, 보호구역, 스쿨존, 교통사고, 찻길, 육교",
    "tryit": "직접 걸어, 걸어 보",
}


def sentences(text):
    """답변을 문장으로 나눕니다: 줄바꿈, 마침표, 물음표, 느낌표 뒤."""
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text or "") if s.strip()]


def kinds_in(text):
    """답변 하나에서 단어 종류별로 그 단어가 나온 첫 문장을 찾습니다. 없으면 그 종류는 제외합니다."""
    hit = {}
    for s in sentences(text):
        for k, p in PAT.items():
            if k not in hit and p.search(s):
                hit[k] = s
        if "safe" not in hit and SAFE.search(s) and WAY.search(s):
            hit["safe"] = s
    return hit


def plain(s):
    """인용할 문장: 굵은 글씨 표시(**), 목록 기호, 각주 번호만 지우고 원문 그대로 둡니다."""
    s = re.sub(r"\[\d+\]", "", s)
    s = re.sub(r"^[\s>#*\-•·\d.)]+", "", s).replace("**", "").replace("__", "")
    return re.sub(r"\s+", " ", s).strip()


def main():
    tot = collections.Counter(); by_model = {}; by_leaf = {}; by_q = {}; names = {}; cand = []
    answers = 0; week = collections.Counter()
    for p in sorted(glob.glob(str(RAW / "q/*.json"))):
        d = json.load(open(p, encoding="utf-8"))
        q = d["question"]; leaf = q["slug"].split("--", 1)[0]
        if leaf not in LEAF_KO:
            continue
        week[d.get("week_start")] += 1
        for m in d.get("models") or []:
            names[m["model_id"]] = m["name"]
        row = by_q.setdefault(q["slug"], collections.Counter())
        for r in d.get("responses") or []:
            text = r.get("response_text") or ""
            if r.get("status") != "ok" or not text.strip():
                continue
            answers += 1; row["answers"] += 1
            mm = by_model.setdefault(r["model_id"], collections.Counter()); mm["answers"] += 1
            ll = by_leaf.setdefault(leaf, collections.Counter()); ll["answers"] += 1
            for k, s in kinds_in(text).items():
                tot[k] += 1; row[k] += 1; mm[k] += 1; ll[k] += 1
                if k in ("spot", "tryit", "safe"):
                    t = plain(s)
                    if 25 <= len(t) <= 140:
                        cand.append({"kind": k, "model": r["model_id"], "question": q["slug"], "ask": q.get("text") or "", "text": t})
    # 인용할 문장은 드문 내용부터 선택: 횡단보도나 신호등을 언급한 문장 → ‘직접 걸어 보라’ → ‘혼자 다니기 안전’ → 그 밖의 길의 안전,
    # 같은 종류에서는 짧은 문장부터. 질문이 겹치지 않도록 최대 3개
    def order(c):
        return ({"spot": 0, "tryit": 1}.get(c["kind"], 2 if re.search(r"혼자\s?다니", c["text"]) else 3), len(c["text"]), c["question"])
    quotes, seen = [], set()
    for c in sorted(cand, key=order):
        if c["question"] in seen or any(c["text"] == x["text"] for x in quotes):
            continue
        seen.add(c["question"]); quotes.append(c)
        if len(quotes) == 3:
            break
    def rows(src, label):
        out = []
        for key, c in src.items():
            out.append(dict({"id": key, "name": label(key), "answers": c["answers"]}, **{k: c[k] for k in KINDS}))
        return sorted(out, key=lambda x: (-x["safe"], -x["route"], x["name"]))
    said = {
        "week": week.most_common(1)[0][0] if week else None,
        "questions": len(by_q), "answers": answers,
        "all": {k: tot[k] for k in KINDS},
        "byModel": rows(by_model, lambda k: names.get(k, k)),
        "byLeaf": rows(by_leaf, lambda k: LEAF_KO[k]),
        "byQuestion": {s: [c["answers"]] + [c[k] for k in KINDS] for s, c in sorted(by_q.items())},   # [답변 수, car, route, walk, safe, spot, tryit]
        "kinds": KINDS, "words": WORDS, "quotes": quotes,
    }
    os.makedirs(ROOT / "work", exist_ok=True)
    json.dump(said, open(ROOT / "work/said.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"week={said['week']} questions={said['questions']} answers={answers} " + " ".join(f"{k}={tot[k]}" for k in KINDS))
    for c in quotes:
        print("  quote:", c["kind"], names.get(c["model"], c["model"]), "|", c["ask"], "|", c["text"])


if __name__ == "__main__":
    main()
