#!/usr/bin/env python3
"""raw/q/*.json (GenRank.com API 응답) -> work/said.json

AI가 학원을 추천하면서 ‘가는 길’을 어떻게 말했는지를 낱말로 센다. GenRank.com 순위표에는 없는 쓰임이다:
API가 주는 답 글(responses[].response_text)을 문장으로 나눠, 아래 낱말이 나온 답이 몇 편인지 센다.

  car    셔틀·차량     학원이 태워 준다는 말            셔틀, 차량 운행, 통학 차량, 픽업, 승하차 …
  route  동선          가는 길을 살피라는 말            동선
  walk   걸어서        걸어 다닌다는 말                 도보, 걸어서, 걸어갈 …
  safe   길의 안전     한 문장에 ‘안전·위험’과 길 낱말이 함께   (안전|위험) + (동선·통학·등하원·귀가·도보·걸어·혼자 다니기 …)
  spot   길 위의 자리   건너는 곳과 찻길을 가리키는 말     횡단보도, 신호등, 건널목, 보호구역, 스쿨존, 교통사고, 찻길, 육교
  tryit  걸어 보라     부모에게 직접 걸어 보라는 말       직접 걸어, 걸어 보

답 글 자체는 저장하지 않는다. 남기는 것은 답 수와 낱말별 답 수(전체 · AI별 · 종목별 · 질문별),
그리고 화면에 그대로 옮겨 적을 문장 최대 3개(한 문장 140자 이하, 어느 AI가 어느 질문에 한 말인지와 함께)뿐이다.
세는 규칙은 화면의 ‘계산 방법’에 그대로 적는다(site/templates/about.html #said).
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
WALKW = r"도보(?!다)|걸어서|걸어\s?[가갈다보]|걷는|걸을"          # ‘속도보다 · 진도보다’의 ‘도보’는 뺀다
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
WORDS = {                                                     # 화면에 적는 풀이 (about.html #said)
    "car": "셔틀, 차량 운행, 차량 운영, 차량 지원, 통학 차량, 통학 버스, 학원 차량, 등하원 차량, 픽업, 승하차",
    "route": "동선",
    "walk": "도보, 걸어서, 걸어가·걸어갈·걸어 다닐·걸어 보, 걷는, 걸을",
    "safe": "한 문장 안에 ‘안전’이나 ‘위험’과, 길을 가리키는 낱말(동선, 통학, 등하원, 등하교, 등원, 하원, 하교, 귀가, 혼자 다니, 오가, 도보, 걸어 …)이 함께 나옴",
    "spot": "횡단보도, 신호등, 건널목, 보호구역, 스쿨존, 교통사고, 찻길, 육교",
    "tryit": "직접 걸어, 걸어 보",
}


def sentences(text):
    """답 글을 문장으로 나눈다: 줄바꿈과 마침표·물음표·느낌표 뒤."""
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text or "") if s.strip()]


def kinds_in(text):
    """한 답에서 낱말 종류마다 그 말이 나온 첫 문장. 없으면 그 종류는 빠진다."""
    hit = {}
    for s in sentences(text):
        for k, p in PAT.items():
            if k not in hit and p.search(s):
                hit[k] = s
        if "safe" not in hit and SAFE.search(s) and WAY.search(s):
            hit["safe"] = s
    return hit


def plain(s):
    """옮겨 적을 문장: 굵게 표시(**)와 목록 표시, 각주 번호만 떼고 낱말은 받은 그대로 둔다."""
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
    # 옮겨 적을 문장: 드문 말부터. ‘횡단보도·신호등’처럼 건너는 곳을 말한 문장 → ‘직접 걸어 보라’ → ‘혼자 다니기 안전’ → 그 밖의 길의 안전 순서,
    # 같은 종류 안에서는 짧은 문장부터. 질문이 겹치지 않게 최대 3개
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
        "byQuestion": {s: [c["answers"]] + [c[k] for k in KINDS] for s, c in sorted(by_q.items())},   # [답 수, car, route, walk, safe, spot, tryit]
        "kinds": KINDS, "words": WORDS, "quotes": quotes,
    }
    os.makedirs(ROOT / "work", exist_ok=True)
    json.dump(said, open(ROOT / "work/said.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"week={said['week']} questions={said['questions']} answers={answers} " + " ".join(f"{k}={tot[k]}" for k in KINDS))
    for c in quotes:
        print("  quote:", c["kind"], names.get(c["model"], c["model"]), "|", c["ask"], "|", c["text"])


if __name__ == "__main__":
    main()
