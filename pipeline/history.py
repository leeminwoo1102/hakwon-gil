#!/usr/bin/env python3
"""주마다 달라진 것 — 읽은 주마다 세어 둔 값 몇 개를 work/history.json 에 한 줄씩 남긴다.

weekly.py 가 새 주를 다 계산한 뒤에 부른다. 이름과 답 글은 남기지 않고 수만 남긴다.
  그 주의 값       질문·답·학원 수, 답 글에서 가는 길을 말한 답 수(said.json),
                  함께 추천한 AI 수별 문 앞 위험 비율과 추세 z(facts.json), 걷는 길과 위험 구간을 지나는 길
  앞 주와 비교한 값   앞 주에 나온 학원(위치를 찾은 곳) 가운데 이번 주에도 나온 곳 · 새로 나온 곳 · 빠진 곳.
                  같은 학원인지는 이름이 아니라 GenRank.com 의 id 나 자리로 본다(AI가 ‘지존영어’를 ‘지존영어학원’으로 적어도 같은 곳),
                  AI마다 앞 주 답에 넣은 이름(질문, 이름 쌍)을 이번 주에도 넣은 비율
                  ← 앞 주의 snapshot.json · routes.json 이 든 폴더를 넘겨받았을 때만
쓰기:  python pipeline/history.py [앞 주 파일이 든 폴더]
화면:  첫 화면 ‘다음 측정은 …’, /about/ ‘주마다 달라진 것’ (site/render.py 가 work/history.json 을 읽는다)
"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
KEEP = 26                                      # 반 년 치


def load(p):
    return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))


def places(routes):
    """그 주에 위치를 찾은 학원(화면에 페이지가 있는 곳)마다 알아볼 표시들: GenRank.com 의 entity id 와, 자리(상가 등록부의 상호 · 좌표)."""
    return [{v["eid"] for v in p["venues"]} | {(p["venues"][0]["store"], round(p["lat"], 5), round(p["lon"], 5))} for p in routes["places"]]


def also_in(a, b):
    """a 의 학원 가운데 b 에도 있는 곳의 수. 표시가 하나라도 같으면 같은 학원이다."""
    seen = set().union(*b)
    return sum(1 for marks in a if marks & seen)


def pairs(snap):
    """AI마다 그 주 답에 넣은 (질문, 이름) 쌍. 이름은 GenRank.com 의 entity id 로 비교한다."""
    out = {m: set() for m in snap["models"]}
    for q in snap["questions"]:
        for e in q["entities"]:
            for m in e.get("models", []):
                out.setdefault(m, set()).add((q["slug"], e["id"]))
    return out


def compare(prev_snap, prev_routes, snap, routes):
    """앞 주와 이번 주를 비교한다. 수만 돌려준다."""
    a, b = places(prev_routes), places(routes)
    kept = also_in(a, b)
    pa, pb = pairs(prev_snap), pairs(snap)
    by = [{"id": m, "name": snap["models"][m], "prev": len(pa[m]), "kept": len(pa[m] & pb[m]), "now": len(pb[m])}
          for m in snap["models"] if pa.get(m)]                      # 두 주 모두 답한 AI만
    ua, ub = set().union(*pa.values()) if pa else set(), set().union(*pb.values()) if pb else set()
    return {"prevWeek": prev_snap["week"],
            "places": {"prev": len(a), "kept": kept, "new": len(b) - also_in(b, a), "gone": len(a) - kept},
            "names": {"prev": len(ua), "kept": len(ua & ub), "now": len(ub)},
            "byModel": by}


def summary(root=ROOT):
    """work/ 에 있는 주(snapshot · said · facts · routes)에서 세어 둘 값."""
    snap, said, F = load(root / "work/snapshot.json"), load(root / "work/said.json"), load(root / "work/facts.json")
    assert said["week"] == snap["week"] == F["week"], "work/ 의 파일들이 같은 주가 아님"
    A, W, Z = F["groups"]["all"], F["walks"], F["zone"]
    return {"week": snap["week"], "questions": len(snap["questions"]), "answers": said["answers"], "places": len(load(root / "work/routes.json")["places"]),
            "said": {k: said["all"][k] for k in ("car", "route", "safe", "spot")},
            "byCount": [[r["ais"], r["n"], r["share"]] for r in F["byCount"]], "z": F["countTrendZ"],
            "base": [A["base"], round(100 * A["baseTop3"] / A["base"], 1) if A["base"] else None],
            "walks": {"n": W["n"], "through3": W["through3"], "cutHot": W["cutHot"], "unsig": W["unsig"]},
            "beyond": Z["beyond"]}


def main():
    row = summary()
    d = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if d and (d / "snapshot.json").exists() and (d / "routes.json").exists():
        prev = load(d / "snapshot.json")
        if prev["week"] < row["week"]:
            row["vsPrev"] = compare(prev, load(d / "routes.json"), load(ROOT / "work/snapshot.json"), load(ROOT / "work/routes.json"))
    p = ROOT / "work/history.json"
    log = load(p) if p.exists() else []
    old = next((x for x in log if x["week"] == row["week"]), None)
    if old and "vsPrev" in old and "vsPrev" not in row:
        row["vsPrev"] = old["vsPrev"]             # 같은 주를 다시 셀 때 앞 주와 비교한 값은 그대로 둔다
    log = sorted([x for x in log if x["week"] != row["week"]] + [row], key=lambda x: x["week"])[-KEEP:]
    p.write_text(json.dumps(log, ensure_ascii=False, separators=(",", ":")).replace('},{"week"', '},\n{"week"'), encoding="utf-8")
    v = row.get("vsPrev")
    print(f"history: week {row['week']} · places {row['places']:,}" + (f" · kept {v['places']['kept']:,} · new {v['places']['new']:,} · gone {v['places']['gone']:,}" if v else ""))


if __name__ == "__main__":
    main()
