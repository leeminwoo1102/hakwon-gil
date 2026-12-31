#!/usr/bin/env python3
"""다음 주 예행연습 — 새 주 측정이 들어와도 계산과 화면, 배포 전 점검이 그대로 도는지 미리 돌려 본다.

  python tools/rehearse_week.py        (raw/ 에 이번 주 응답이 있어야 한다. 진짜 API는 부르지 않고 키도 쓰지 않는다)
  python tools/rehearse_week.py 7      (다른 가짜 주로 한 번 더: 숫자만 바꾸면 빼고 넣는 이름이 달라진다)

AI 답은 주마다 바뀐다(이번 주 이름의 셋 중 하나는 지난 3주 동안 나오지 않던 곳). 새 주를 처음 읽는 날 화면이 깨지거나
배포 전 점검이 그 주의 데이터 때문에 막히면 지난주 화면이 그대로 남는다. 그래서 그날이 오기 전에 가짜 다음 주로 끝까지 돌려 본다.

하는 일
  1. 저장해 둔 이번 주 응답(raw/q/*.json)을 조금씩 바꿔 가짜 다음 주를 만든다. 임시 폴더에만 두고 저장소에는 넣지 않는다
       - 측정 주를 7일 뒤로 옮긴다
       - 질문 3개가 사라진다 (그 지역에서 그 종목을 더는 재지 않는 주)
       - AI 답마다 추천한 이름의 35%를 빼고, 그 질문에서 최근 4주에 나온 다른 이름을 0~3개 넣고, 네 번에 한 번은 그 질문에서 처음 보는 이름을 하나 넣는다
       - 답 25편에 1편은 빈 답으로 바꾼다
  2. 저장소를 임시 폴더에 복사해 그 응답으로 계산 6단계(pipeline/weekly.py 의 STEPS)를 그대로 돌린다
  3. 화면을 만들고(site/render.py, view3d/assemble.py) 배포 전 점검 다섯을 돌린다: 출처 줄 · 휴대폰 화면 · 첫 화면 입력 칸 · 같이 걷기 · GROV-3D
  4. 이번 주와 비교한 것(없어진 학교·학원 화면 수)과 결과를 docs/rehearsal-report.md 에 적는다. 하나라도 실패하면 종료 코드 1

가짜 API로 주간 갱신의 순서(같은 주 · 새 주 · 일요일 · 실패 · 다시 실행)를 보는 점검은 tests/weekly_check.py 이고,
이 파일은 그 점검이 대역으로 바꿔 둔 계산 단계와 화면까지 진짜 코드로 돌린다.
"""
import copy, datetime, json, os, pathlib, random, re, shutil, subprocess, sys, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import weekly                                           # noqa: E402  계산 단계의 순서를 그대로 쓴다 (weekly.STEPS)

CHECKS = [("출처 줄", "source_check.py", []), ("휴대폰 화면", "mobile_check.py", []), ("첫 화면 입력 칸", "find_check.py", []), ("같이 걷기", "go_check.py", []),
          ("GROV-3D 화면", "view3d_check.py", ["--shot", "dist/3d/preview.jpg"])]
DROP, EMPTY, FRESH, GONE = 0.35, 0.04, 0.25, 3


def shake(src, dst, seed):
    """raw/ 의 이번 주 응답으로 가짜 다음 주를 만든다. 돌려주는 것: 새 측정 주, 바꾼 것의 수."""
    rnd = random.Random(seed)
    docs = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((src / "q").glob("*.json"))}
    old = next(iter(docs.values()))["week_start"]
    new = (datetime.date.fromisoformat(old) + datetime.timedelta(days=7)).isoformat()
    gone = set(rnd.sample(sorted(docs), GONE))
    reg = json.loads((src / "regions.json").read_text(encoding="utf-8"))
    for r in reg["regions"]:
        for leaf in r["leaves"]:
            if f"{leaf['key']}--{r['slug']}" in gone:
                leaf["published"] = False
    (dst / "q").mkdir(parents=True)
    (dst / "regions.json").write_text(json.dumps(reg, ensure_ascii=False), encoding="utf-8")
    by_leaf = {}
    for slug, d in docs.items():
        by_leaf.setdefault(slug.split("--")[0], []).append(d)
    n = dict(kept=0, dropped=0, added=0, fresh=0, empty=0, answers=0)
    for slug, d in docs.items():
        if slug in gone:
            continue
        leaf, region = slug.split("--", 1)
        d = copy.deepcopy(d)
        d["week_start"] = new; d["meta"]["week_start"] = new
        d["cells_4w"]["to_week"] = new
        d["cells_4w"]["from_week"] = (datetime.date.fromisoformat(new) - datetime.timedelta(days=21)).isoformat()
        pool = {e["id"]: e for e in d["entities"]}
        cells = {(c["entity_id"], c["model_id"]): c for c in d["cells_4w"]["cells"]}
        for resp in d["responses"]:
            resp["week_start"] = new
            if resp["status"] != "ok":
                continue
            n["answers"] += 1
            before = {e["id"] for e in resp["entities"]}
            if rnd.random() < EMPTY:                    # 이 AI가 이번 주에는 답하지 않음
                resp.update(status="empty", response_text="", entities=[]); n["empty"] += 1; now = set()
            else:
                keep = [e for e in resp["entities"] if rnd.random() > DROP]
                rest = [e for i, e in pool.items() if i not in before]
                add = rnd.sample(rest, min(len(rest), rnd.choice([0, 1, 1, 2, 3])))
                if rnd.random() < FRESH:                # 이 질문에서 처음 불리는 이름 (같은 종목의 다른 지역 질문에서 빌려 온다)
                    other = rnd.choice(by_leaf[leaf])
                    if other["entities"]:
                        x = rnd.choice(other["entities"]); nid = f"rehearsal-{x['id'][:18]}-{region}"
                        if nid not in pool:
                            pool[nid] = {"id": nid, "slug": re.sub(r"-[a-z-]+$", "", x["slug"]) + "-" + region, "name": x["name"]}
                            d["entities"].append(pool[nid]); add.append(pool[nid]); n["fresh"] += 1
                n["kept"] += len(keep); n["dropped"] += len(resp["entities"]) - len(keep); n["added"] += len(add)
                resp["entities"] = [{"id": e["id"], "slug": e["slug"], "name": e["name"], "rank": i + 1, "role": "answer"} for i, e in enumerate(keep + add)]
                now = {e["id"] for e in resp["entities"]}
            for eid in before | now:                    # 최근 4주 표도 그 주에 맞게 옮긴다
                c = cells.get((eid, resp["model_id"]))
                if c is None:
                    c = {"entity_id": eid, "model_id": resp["model_id"], "trials": 4, "mentions": 0, "mean_rank": None, "cited": None}
                    cells[(eid, resp["model_id"])] = c; d["cells_4w"]["cells"].append(c)
                m = (c["mentions"] or 0) + (eid in now) - (eid in before)
                c["mentions"] = max(1 if eid in now else 0, min(c["trials"] or 4, m))
        (dst / "q" / f"{slug}.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return old, new, sorted(gone), n


def run(cmd, cwd, env, label, log):
    t0 = time.time()
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    last = (r.stdout.strip().splitlines() or r.stderr.strip().splitlines() or [""])[-1]
    log.append((label, r.returncode, round(time.time() - t0), last))
    print(f"{label}: rc={r.returncode} {log[-1][2]}s · {last}")
    return r.returncode == 0, r.stdout


def main():
    raw = ROOT / "raw"
    if not (raw / "q").exists() or not (raw / "regions.json").exists():
        print("rehearse_week: raw/ 에 저장해 둔 응답이 없어 건너뜁니다 (python pipeline/fetch_genrank.py 로 먼저 받습니다)"); return 0
    top = pathlib.Path(tempfile.mkdtemp(prefix="hakwon-rehearsal-"))
    seed = next((int(a) for a in sys.argv[1:] if a.isdigit()), 20261227)
    old, new, gone, n = shake(raw, top / "raw_next", seed)
    repo = top / "repo"
    shutil.copytree(ROOT, repo, ignore=shutil.ignore_patterns(".git", "dist", "raw", "__pycache__", ".env"))
    env = dict(os.environ, GENRANK_RAW=str(top / "raw_next"), SITE_URL="https://example.github.io/hakwon-gil")
    env.pop("GENRANK_API_KEY", None)
    log, ok = [], True
    before = json.loads((ROOT / "work/routes.json").read_text(encoding="utf-8"))
    for step in weekly.STEPS:                           # build_snapshot → said → geocode → routes → spots → facts
        good, _ = run([sys.executable, f"pipeline/{step}"], repo, env, f"계산 `pipeline/{step}`", log)
        if not good:
            ok = False; break
    asked = len(list((top / "raw_next/q").glob("*.json")))
    if ok:                                              # weekly.remember 가 하는 일: 읽은 주의 기록
        (repo / "work/status.json").write_text(json.dumps({"ok": True, "at": new + "T07:20:00Z", "asked": asked, "received": asked, "notFound": 0, "lastHttp": 200, "tried": None}))
        wl = json.loads((repo / "work/weeks.json").read_text())
        (repo / "work/weeks.json").write_text(json.dumps(wl + [{"week": new, "readAt": new + "T07:20:00Z", "asked": asked, "received": asked}], indent=1))
        good, _ = run([sys.executable, "pipeline/history.py", str(ROOT / "work")], repo, env, "계산 `pipeline/history.py` (앞 주와 비교)", log)   # weekly.py 가 계산 뒤에 하는 일: 주마다 달라진 것
        ok = ok and good
        good, out = run([sys.executable, "site/render.py"], repo, env, "화면 `site/render.py`", log)
        ok = ok and good
        good, _ = run([sys.executable, "view3d/assemble.py"], repo, env, "화면 `view3d/assemble.py`", log)
        ok = ok and good
    if ok:
        for label, f, extra in CHECKS:
            good, _ = run([sys.executable, f"tests/{f}", "--base", "/hakwon-gil"] + extra, repo, env, f"점검 {label} `tests/{f}`", log)
            ok = ok and good
    # 이번 주와 비교한 것: 화면이 없어지는 학교와 학원 (다시 온 사람이 저장해 둔 주소)
    lost = {}; vs = None
    if ok:
        vs = json.loads((repo / "work/history.json").read_text(encoding="utf-8"))[-1].get("vsPrev")
        ok = ok and bool(vs) and vs["prevWeek"] == old
        after = json.loads((repo / "work/routes.json").read_text(encoding="utf-8"))
        schools = lambda R: {r["school"] for p in R["places"] for r in p["routes"]}      # 걷는 길이 하나라도 있는 학교 = 화면이 있는 학교
        places = lambda R: {p["key"] for p in R["places"]}
        sb, sa, pb, pa = schools(before), schools(after), places(before), places(after)
        lost = {"schoolsBefore": len(sb), "schoolsAfter": len(sa), "schoolsGone": len(sb - sa), "schoolsNew": len(sa - sb),
                "placesBefore": len(before["places"]), "placesAfter": len(after["places"]), "placesGone": len(pb - pa), "placesNew": len(pa - pb)}
    out = ["# 다음 주 예행연습", "",
           f"`python tools/rehearse_week.py` 가 {datetime.date.today()} 에 돌린 결과입니다. 저장해 둔 {old} 주 응답을 조금씩 바꿔 가짜 {new} 주를 만들고, "
           "저장소를 임시 폴더에 복사해 계산 6단계와 앞 주와의 비교, 화면 만들기, 배포 전 점검 다섯을 진짜 코드로 끝까지 돌렸습니다. 진짜 API와 키는 쓰지 않았고, 가짜 응답은 저장소에 넣지 않습니다.", "",
           "## 가짜 다음 주에서 바꾼 것", "",
           f"- 측정 주 {old} → {new}",
           f"- 사라진 질문 {len(gone)}개: " + ", ".join(f"`{g}`" for g in gone),
           f"- AI 답 {n['answers']:,}편 가운데 {n['empty']}편은 빈 답으로",
           f"- 답에 나온 이름 {n['kept'] + n['dropped']:,}개 가운데 {n['dropped']:,}개를 빼고, 그 질문에서 최근 4주에 나온 다른 이름 {n['added'] - n['fresh']:,}개와 처음 보는 이름 {n['fresh']}개를 넣음", ""]
    if lost:
        out += ["## 이번 주와 비교하면", "",
                "| | 이번 주 | 가짜 다음 주 | 화면이 없어짐 | 새로 생김 |", "|---|---|---|---|---|",
                f"| 학교 화면 `/s/` | {lost['schoolsBefore']:,} | {lost['schoolsAfter']:,} | {lost['schoolsGone']:,} | {lost['schoolsNew']:,} |",
                f"| 학원 화면 `/e/` | {lost['placesBefore']:,} | {lost['placesAfter']:,} | {lost['placesGone']:,} | {lost['placesNew']:,} |", "",
                "없어진 주소로 들어온 사람과, 그 학교를 저장해 둔 사람이 보는 화면은 `tests/find_check.py` 가 봅니다"
                "(없어진 학원 · 학교 · 질문 주소, 저장한 학교에 새로 나온 학원, 저장한 학교의 화면이 그 주에 없을 때).", ""]
    if vs:
        out += ["## 주마다 달라진 것 (`pipeline/history.py` → `work/history.json`)", "",
                f"- 앞 주에 나온 학원 {vs['places']['prev']:,}곳 가운데 가짜 다음 주에도 나온 곳 {vs['places']['kept']:,}곳, 새로 나온 곳 {vs['places']['new']:,}곳, 빠진 곳 {vs['places']['gone']:,}곳",
                "- AI마다 앞 주 답에 넣은 이름을 다음 주에도 넣은 비율: " + " · ".join(f"{m['name']} {round(100 * m['kept'] / m['prev'])}%" for m in vs["byModel"]), ""]
    out += ["## 돌린 것", "", "| 단계 | 결과 | 걸린 시간 | 그 단계가 마지막에 적은 줄 |", "|---|---|---|---|"]
    said = lambda label, last: re.sub(r"(→|->) .*$", "", last).replace("|", "/").strip()[:110] if label.startswith(("화면", "점검")) else ""      # 계산 단계의 마지막 줄은 셈하는 중간값이라 옮기지 않는다
    out += [f"| {label} | {'통과' if rc == 0 else '**실패**'} | {sec}초 | {said(label, last)} |" for label, rc, sec, last in log]
    out += ["", "## 이 예행연습으로 찾아 고친 것", "",
            "- 걸어갈 거리에 있던 추천 학원이 없어진 학교는 그 주에 화면(`/s/번호/`)이 없어집니다. 그 학교를 저장해 둔 사람의 첫 화면이 ‘목록을 불러오지 못했습니다’와 죽은 링크를 보여 주던 것을, "
            "까닭과 자료가 있는 가까운 학교 세 곳으로 바꿨습니다. 그 주소로 바로 들어온 사람의 ‘찾는 주소가 없습니다’ 화면도 학교 이름과 가까운 학교를 보여 줍니다(`site/assets/app.js` 1 · 2).",
            "- 첫 화면의 길 소개 줄은 그 주의 학원 · 학교 이름으로 만듭니다. 이름이 긴 주에는 360px 화면에서 ‘이 길 미리 걸어 보기’ 버튼이 첫 화면 아래로 밀려 배포 전 점검에 걸립니다. "
            "질문 + 학원 이름 + 학교 이름이 38자 안인 길을 먼저 고르고(`site/render.py`), 좁은 화면에서 그 줄을 네 줄로 묶었습니다(`site/assets/style.css`).",
            "- 응답에 최근 4주 표나 업체 목록이 빠져 있어도 그 주의 답만으로 읽게 했습니다(`pipeline/build_snapshot.py`).",
            "- 걸어갈 거리에 초등학교가 있는 학원이 하나도 없는 질문이 생기면 질문 화면의 지도가 읽을 길이 없어 화면 만들기가 멈췄습니다. 그런 질문은 지도 없이 목록만 보여 줍니다(`site/templates/question.html`).", ""]
    (ROOT / "docs/rehearsal-report.md").write_text("\n".join(out), encoding="utf-8")
    if os.environ.get("KEEP_REHEARSAL"):                # 만든 화면을 눈으로 보려고 남겨 둘 때
        print(f"rehearse_week: kept {repo}")
    else:
        shutil.rmtree(top, ignore_errors=True)
    print(f"rehearse_week: {'모두 통과' if ok else '실패'} → docs/rehearsal-report.md")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
