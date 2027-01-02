#!/usr/bin/env python3
"""다음 주 예행연습: 새 측정 결과가 들어와도 계산과 화면, 배포 전 점검이 문제없이 끝나는지 미리 확인합니다.

  python tools/rehearse_week.py        (raw/에 이번 주 응답이 있어야 합니다. 실제 API를 호출하지 않고 키도 사용하지 않습니다)
  python tools/rehearse_week.py 7      (숫자를 바꾸면 빼고 넣는 이름이 달라져 다른 가짜 주로 다시 확인할 수 있습니다)

AI 답변은 매주 바뀝니다(이번 주에 추천된 이름의 3분의 1은 지난 3주 동안 나오지 않던 곳입니다). 새 주를 처음 받는 날 화면이 깨지거나
점검이 멈추면 지난주 화면이 그대로 남습니다. 그런 일이 없도록 가짜 데이터로 다음 주를 만들어 처음부터 끝까지 실행해 봅니다.

실행 순서
  1. 저장해 둔 이번 주 응답(raw/q/*.json)을 조금씩 바꿔 가짜 다음 주를 만듭니다. 임시 폴더에만 두고 저장소에는 넣지 않습니다.
       - 측정 주를 7일 뒤로 바꿈
       - 질문 3개를 삭제(그 지역에서 그 과목을 더 이상 측정하지 않는 경우)
       - AI 답변마다 추천한 이름의 35%를 빼고, 같은 질문에서 최근 4주에 나온 다른 이름을 0~3개 추가. 네 번에 한 번은 처음 나오는 이름을 하나 추가
       - 답변 25건 중 1건은 빈 답변으로 바꿈
  2. 저장소를 임시 폴더에 복사하고, 가짜 응답으로 계산 6단계(pipeline/weekly.py의 STEPS)를 그대로 실행합니다.
  3. 화면을 만들고(site/render.py, view3d/assemble.py) 배포 전 점검 여섯 가지를 실행합니다: 출처, 휴대폰 화면, 검색창, 아이 눈높이 장면, 아이와 함께 걷기, GROV-3D.
  4. 이번 주와 비교한 값(없어진 학교와 학원 페이지 수)과 결과를 docs/rehearsal-report.md에 기록합니다. 하나라도 실패하면 종료 코드 1입니다.

주간 갱신의 순서(같은 주, 새 주, 일요일, 실패, 재실행)는 tests/weekly_check.py에서 가짜 API로 점검합니다.
이 파일에서는 그 점검이 간단한 코드로 대신한 계산 단계와 화면까지 실제 코드로 실행합니다.
"""
import copy, datetime, json, os, pathlib, random, re, shutil, subprocess, sys, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import weekly                                           # noqa: E402  계산 단계의 순서를 그대로 사용(weekly.STEPS)

CHECKS = [("출처 줄", "source_check.py", []), ("휴대폰 화면", "mobile_check.py", []), ("첫 화면 검색창", "find_check.py", []), ("아이 눈높이 장면", "eye_check.py", []), ("3D 거리", "street_check.py", []), ("아이와 함께 걷기", "go_check.py", []),
          ("GROV-3D 화면", "view3d_check.py", ["--shot", "dist/3d/preview.jpg"])]
DROP, EMPTY, FRESH, GONE = 0.35, 0.04, 0.25, 3


def shake(src, dst, seed):
    """raw/의 이번 주 응답으로 가짜 다음 주를 만듭니다. 새 측정 주와 변경한 개수를 돌려줍니다."""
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
            if rnd.random() < EMPTY:                    # 이 AI가 이번 주에는 답변하지 않음
                resp.update(status="empty", response_text="", entities=[]); n["empty"] += 1; now = set()
            else:
                keep = [e for e in resp["entities"] if rnd.random() > DROP]
                rest = [e for i, e in pool.items() if i not in before]
                add = rnd.sample(rest, min(len(rest), rnd.choice([0, 1, 1, 2, 3])))
                if rnd.random() < FRESH:                # 이 질문에서 처음 나오는 이름(같은 과목의 다른 지역 질문에서 가져옴)
                    other = rnd.choice(by_leaf[leaf])
                    if other["entities"]:
                        x = rnd.choice(other["entities"]); nid = f"rehearsal-{x['id'][:18]}-{region}"
                        if nid not in pool:
                            pool[nid] = {"id": nid, "slug": re.sub(r"-[a-z-]+$", "", x["slug"]) + "-" + region, "name": x["name"]}
                            d["entities"].append(pool[nid]); add.append(pool[nid]); n["fresh"] += 1
                n["kept"] += len(keep); n["dropped"] += len(resp["entities"]) - len(keep); n["added"] += len(add)
                resp["entities"] = [{"id": e["id"], "slug": e["slug"], "name": e["name"], "rank": i + 1, "role": "answer"} for i, e in enumerate(keep + add)]
                now = {e["id"] for e in resp["entities"]}
            for eid in before | now:                    # 최근 4주 표도 그 주에 맞게 이동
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
        print("rehearse_week: raw/에 저장된 응답이 없어 건너뜁니다 (python pipeline/fetch_genrank.py로 먼저 받으세요)"); return 0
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
    if ok:                                              # weekly.remember의 역할: 받은 기록 저장
        (repo / "work/status.json").write_text(json.dumps({"ok": True, "at": new + "T07:20:00Z", "asked": asked, "received": asked, "notFound": 0, "lastHttp": 200, "tried": None}))
        wl = json.loads((repo / "work/weeks.json").read_text())
        (repo / "work/weeks.json").write_text(json.dumps(wl + [{"week": new, "readAt": new + "T07:20:00Z", "asked": asked, "received": asked}], indent=1))
        good, _ = run([sys.executable, "pipeline/history.py", str(ROOT / "work")], repo, env, "계산 `pipeline/history.py` (지난주와 비교)", log)   # weekly.py가 계산한 뒤 하는 일: 지난주와 비교
        ok = ok and good
        good, out = run([sys.executable, "site/render.py"], repo, env, "화면 `site/render.py`", log)
        ok = ok and good
        good, _ = run([sys.executable, "view3d/assemble.py"], repo, env, "화면 `view3d/assemble.py`", log)
        ok = ok and good
    if ok:
        for label, f, extra in CHECKS:
            good, _ = run([sys.executable, f"tests/{f}", "--base", "/hakwon-gil"] + extra, repo, env, f"점검 {label} `tests/{f}`", log)
            ok = ok and good
    # 이번 주와 비교: 페이지가 없어지는 학교와 학원(다시 방문한 사용자가 저장해 둔 주소)
    lost = {}; vs = None
    if ok:
        vs = json.loads((repo / "work/history.json").read_text(encoding="utf-8"))[-1].get("vsPrev")
        ok = ok and bool(vs) and vs["prevWeek"] == old
        after = json.loads((repo / "work/routes.json").read_text(encoding="utf-8"))
        schools = lambda R: {r["school"] for p in R["places"] for r in p["routes"]}      # 걸어갈 수 있는 경로가 하나라도 있는 학교 = 페이지가 있는 학교
        places = lambda R: {p["key"] for p in R["places"]}
        sb, sa, pb, pa = schools(before), schools(after), places(before), places(after)
        lost = {"schoolsBefore": len(sb), "schoolsAfter": len(sa), "schoolsGone": len(sb - sa), "schoolsNew": len(sa - sb),
                "placesBefore": len(before["places"]), "placesAfter": len(after["places"]), "placesGone": len(pb - pa), "placesNew": len(pa - pb)}
    out = ["# 다음 주 예행연습", "",
           f"{datetime.date.today()}에 `python tools/rehearse_week.py`를 실행한 결과입니다. 저장해 둔 {old} 주 응답을 조금씩 바꿔 가짜 {new} 주를 만들고, "
           "저장소를 임시 폴더에 복사해 계산 6단계, 지난주와 비교, 화면 생성, 배포 전 점검 여섯 가지를 실제 코드로 끝까지 실행했습니다. 실제 API와 키는 사용하지 않았으며, 가짜 응답은 저장소에 넣지 않습니다.", "",
           "## 가짜 다음 주에서 바꾼 것", "",
           f"- 측정 주 {old} → {new}",
           f"- 삭제한 질문 {len(gone)}개: " + ", ".join(f"`{g}`" for g in gone),
           f"- AI 답변 {n['answers']:,}건 중 {n['empty']}건을 빈 답변으로 변경",
           f"- 답변에 나온 이름 {n['kept'] + n['dropped']:,}개 중 {n['dropped']:,}개를 빼고, 같은 질문에서 최근 4주에 나온 다른 이름 {n['added'] - n['fresh']:,}개와 처음 나오는 이름 {n['fresh']}개를 추가", ""]
    if lost:
        out += ["## 이번 주와 비교", "",
                "| | 이번 주 | 가짜 다음 주 | 없어진 페이지 | 새로 생긴 페이지 |", "|---|---|---|---|---|",
                f"| 학교 페이지 `/s/` | {lost['schoolsBefore']:,} | {lost['schoolsAfter']:,} | {lost['schoolsGone']:,} | {lost['schoolsNew']:,} |",
                f"| 학원 페이지 `/e/` | {lost['placesBefore']:,} | {lost['placesAfter']:,} | {lost['placesGone']:,} | {lost['placesNew']:,} |", "",
                "없어진 주소로 들어오거나 그 학교를 저장해 둔 사용자에게 보이는 화면은 `tests/find_check.py`에서 확인합니다"
                "(이번 주에 없는 학원·학교·질문 주소, 저장한 학교에 새로 추천된 학원, 저장한 학교의 페이지가 그 주에 없을 때).", ""]
    if vs:
        out += ["## 지난주와 비교 (`pipeline/history.py` → `work/history.json`)", "",
                f"- 이전 주에 추천된 학원 {vs['places']['prev']:,}곳 중 다음 주에도 추천된 곳 {vs['places']['kept']:,}곳, 새로 추천된 곳 {vs['places']['new']:,}곳, 빠진 곳 {vs['places']['gone']:,}곳",
                "- AI별로 이전 주에 추천한 이름을 다음 주에도 추천한 비율: " + " · ".join(f"{m['name']} {round(100 * m['kept'] / m['prev'])}%" for m in vs["byModel"]), ""]
    out += ["## 실행한 단계", "", "| 단계 | 결과 | 걸린 시간 | 마지막 출력 |", "|---|---|---|---|"]
    said = lambda label, last: re.sub(r"(→|->) .*$", "", last).replace("|", "/").strip()[:110] if label.startswith(("화면", "점검")) else ""      # 계산 단계의 마지막 출력은 중간값이므로 표시하지 않음
    out += [f"| {label} | {'통과' if rc == 0 else '**실패**'} | {sec}초 | {said(label, last)} |" for label, rc, sec, last in log]
    out += ["", "## 예행연습에서 찾아 고친 문제", "",
            "- 걸어갈 수 있는 추천 학원이 없어진 학교는 그 주에 페이지(`/s/번호/`)가 없어집니다. 그 학교를 저장해 둔 사용자의 첫 화면에 ‘목록을 불러오지 못했습니다’와 끊어진 링크가 나오던 문제를, "
            "이유와 추천 학원이 있는 가까운 학교 세 곳을 안내하도록 고쳤습니다. 그 주소로 바로 들어온 경우에도 학교 이름과 가까운 학교를 보여 줍니다(`site/assets/app.js` 1, 2).",
            "- 첫 화면의 예시 문장은 그 주의 학원과 학교 이름으로 만듭니다. 이름이 긴 주에는 360px 화면에서 아래 내용이 밀려 배포 전 점검에서 실패했습니다. "
            "질문, 학원 이름, 학교 이름을 합쳐 38자 이내인 경로를 먼저 고르고(`site/render.py`), 좁은 화면에서는 네 줄을 넘지 않게 했습니다(`site/assets/style.css`).",
            "- 응답에 최근 4주 표나 업체 목록이 빠져 있어도 그 주의 답변만으로 처리하도록 했습니다(`pipeline/build_snapshot.py`).",
            "- 걸어갈 수 있는 초등학교가 있는 학원이 하나도 없는 질문이 생기면 지도에 표시할 경로가 없어 화면 생성이 멈췄습니다. 이런 질문은 지도 없이 목록만 보여 주도록 했습니다(`site/templates/question.html`).",
            "- 예시로 고른 경로에 신호등 없는 횡단보도가 없는 주에는 첫 화면에서 아이 눈높이 장면이 빠졌습니다. 신호등 없는 횡단보도가 있고 안전경로에서 줄어드는 경로부터 고르도록 했습니다(`site/render.py`).",
            "- 예시가 다른 동네로 바뀌면 갈림길 표지판의 글자 크기와 걷기 점검이 기준에 맞지 않아 배포가 멈췄습니다. 글자를 13px로 키우고, 점검은 어떤 경로에서도 할 수 있도록 고쳤습니다(`site/assets/style.css`, `tests/go_check.py`).", ""]
    (ROOT / "docs/rehearsal-report.md").write_text("\n".join(out), encoding="utf-8")
    if os.environ.get("KEEP_REHEARSAL"):                # 만든 화면을 직접 확인하기 위해 남겨 둘 때
        print(f"rehearse_week: kept {repo}")
    else:
        shutil.rmtree(top, ignore_errors=True)
    print(f"rehearse_week: {'모두 통과' if ok else '실패'} → docs/rehearsal-report.md")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
