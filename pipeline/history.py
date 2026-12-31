#!/usr/bin/env python3
"""주별 변화 기록: 측정 주마다 주요 값을 work/history.json에 한 줄씩 저장합니다.

weekly.py가 새 측정 결과를 모두 계산한 뒤 실행합니다. 이름과 답변 원문은 저장하지 않고 숫자만 저장합니다.
  이번 주 값      질문, 답변, 학원 수와 가는 길을 언급한 답변 수(said.json), 함께 추천한 AI 수별 학원 앞 위험 비율과 추세 z(facts.json),
                 전체 경로 수와 위험 구간을 지나는 경로 수
  지난주와 비교   지난주에 추천된 학원(위치가 확인된 곳) 중 이번 주에도 추천된 곳, 새로 추천된 곳, 빠진 곳.
                 같은 학원인지는 이름이 아니라 GenRank.com의 id나 위치로 판단합니다(‘지존영어’와 ‘지존영어학원’은 같은 곳).
                 AI별로 지난주 답변에 나온 이름(질문과 이름의 조합)이 이번 주에도 나온 비율.
                 지난주의 snapshot.json과 routes.json이 있는 폴더를 지정했을 때만 계산합니다.
실행:  python pipeline/history.py [지난주 파일이 있는 폴더]
화면:  첫 화면의 ‘다음 측정 결과는 …’, /about/의 ‘지난주와 비교’ (site/render.py가 work/history.json을 읽습니다)
"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
KEEP = 26                                      # 반년 분량


def load(p):
    return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))


def places(routes):
    """그 주에 위치를 확인한 학원(페이지가 있는 곳)을 구분하는 값: GenRank.com의 entity id와 위치(상가 정보의 상호, 좌표)."""
    return [{v["eid"] for v in p["venues"]} | {(p["venues"][0]["store"], round(p["lat"], 5), round(p["lon"], 5))} for p in routes["places"]]


def also_in(a, b):
    """a의 학원 중 b에도 있는 곳의 수. 구분하는 값이 하나라도 같으면 같은 학원으로 봅니다."""
    seen = set().union(*b)
    return sum(1 for marks in a if marks & seen)


def pairs(snap):
    """AI별로 그 주 답변에 나온 (질문, 이름) 조합. 이름은 GenRank.com의 entity id로 비교합니다."""
    out = {m: set() for m in snap["models"]}
    for q in snap["questions"]:
        for e in q["entities"]:
            for m in e.get("models", []):
                out.setdefault(m, set()).add((q["slug"], e["id"]))
    return out


def compare(prev_snap, prev_routes, snap, routes):
    """지난주와 이번 주를 비교합니다. 숫자만 돌려줍니다."""
    a, b = places(prev_routes), places(routes)
    kept = also_in(a, b)
    pa, pb = pairs(prev_snap), pairs(snap)
    by = [{"id": m, "name": snap["models"][m], "prev": len(pa[m]), "kept": len(pa[m] & pb[m]), "now": len(pb[m])}
          for m in snap["models"] if pa.get(m)]                      # 두 주 모두 답변한 AI만
    ua, ub = set().union(*pa.values()) if pa else set(), set().union(*pb.values()) if pb else set()
    return {"prevWeek": prev_snap["week"],
            "places": {"prev": len(a), "kept": kept, "new": len(b) - also_in(b, a), "gone": len(a) - kept},
            "names": {"prev": len(ua), "kept": len(ua & ub), "now": len(ub)},
            "byModel": by}


def summary(root=ROOT):
    """work/에 있는 주(snapshot, said, facts, routes)에서 기록할 값을 계산합니다."""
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
        row["vsPrev"] = old["vsPrev"]             # 같은 주를 다시 계산할 때는 지난주와 비교한 값을 유지
    log = sorted([x for x in log if x["week"] != row["week"]] + [row], key=lambda x: x["week"])[-KEEP:]
    p.write_text(json.dumps(log, ensure_ascii=False, separators=(",", ":")).replace('},{"week"', '},\n{"week"'), encoding="utf-8")
    v = row.get("vsPrev")
    print(f"history: week {row['week']} · places {row['places']:,}" + (f" · kept {v['places']['kept']:,} · new {v['places']['new']:,} · gone {v['places']['gone']:,}" if v else ""))


if __name__ == "__main__":
    main()
