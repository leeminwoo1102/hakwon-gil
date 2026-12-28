#!/usr/bin/env python3
"""주간 갱신 자동 점검 — pipeline/weekly.py 를 이 컴퓨터 안의 가짜 GenRank.com API에 붙여, 새 주 측정이 나왔을 때만 다시 읽는지 본다.
결과는 docs/weekly-report.md 에 적는다. 진짜 API는 부르지 않고 진짜 키도 쓰지 않는다.

  python tests/weekly_check.py          (배포 전에 GitHub Actions 에서도 돈다. 어기면 배포하지 않는다)

하는 일
  임시 폴더에 pipeline/weekly.py 와 fetch_genrank.py 를 그대로 복사하고(계산 단계는 측정 주만 옮겨 적는 대역으로 바꾼다),
  work/snapshot.json 에 ‘저장해 둔 주’를 적어 둔 다음, 가짜 API가 알려 주는 측정 주와 요일, 응답 코드를 바꿔 가며 weekly.py 를 실제로 실행한다.
  가짜 API는 진짜와 같은 두 경로만 받는다: /api/v2/regions, /api/v2/questions/{leaf}--{region}/results (질문 175개는 저장해 둔 이번 주 목록 그대로).

보는 것 (하나라도 어기면 종료 코드 1)
  1. 같은 주                     1건(측정 주 확인)만 묻고 끝낸다. 저장해 둔 응답을 그대로 쓴다 (종료 코드 3)
  2. 새 주인데 일요일             1건만 묻고 다음 날로 미룬다 (종료 코드 4)
  3. 새 주(평일)                  지역 목록 1건 + 질문 175건을 다시 받아 raw/{새 주}/ 에 두고, 저장한 주와 읽은 기록(work/weeks.json)을 바꾼다 (종료 코드 0)
  4. API가 답하지 않음(HTTP 500)  저장한 주는 그대로 두고 work/status.json 에 실패를 적는다 → 모든 화면 위에 알림 (종료 코드 2)
  5. 그 뒤 API가 다시 답함         알림을 지운다 (종료 코드 5)
  6. 새 주를 받다가 하루 한도 초과  받은 데까지만 두고 저장한 주는 바꾸지 않는다 (종료 코드 2)
  7. 다음 날 다시 실행             GitHub Actions 는 실행마다 새로 받아 온 저장소에서 돈다(raw/ 는 git 에 없다) → 그 주를 처음부터 다시 받아 새 주로 바꾸고 알림을 지운다 (종료 코드 0)
  7-1. 받은 응답이 남은 폴더에서    내 컴퓨터처럼 raw/ 가 남아 있으면 이미 받은 질문은 건너뛰고 남은 것만 받는다 (종료 코드 0)
  3-1. 새 주를 읽으면 답 글에서 가는 길을 말한 답도 다시 센다 (pipeline/said.py → work/said.json: 낱말별 답 수와 옮겨 적을 문장만, 답 글은 저장하지 않음)
  3-2. 새 주를 다 계산한 뒤 앞 주의 파일(이름과 AI)을 넘겨 ‘주마다 달라진 것’을 세게 한다 (pipeline/history.py → work/history.json). 떼어 둔 앞 주 파일은 지운다
  3-3. 그 단계가 실패해도 새 주로 바꾸는 일은 끝난다
  + 모든 호출이 Authorization 머리말로 키를 보내고, 주소에는 키가 없다
"""
import datetime, functools, http.server, json, os, pathlib, shutil, subprocess, sys, tempfile, threading

ROOT = pathlib.Path(__file__).resolve().parent.parent
KEY = "weekly-check-not-a-real-key"
OLD, NEW = "2026-12-20", "2026-12-27"
STUB = '''import json, os, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
raw = pathlib.Path(os.environ["GENRANK_RAW"]) / "q"
first = sorted(raw.glob("*.json"))[0]
week = json.loads(first.read_text())["week_start"]
(ROOT / "work/snapshot.json").write_text(json.dumps({"week": week, "questions": [{"slug": first.stem}]}))
'''
HIST = '''import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
d = pathlib.Path(sys.argv[1])
prev = json.loads((d / "snapshot.json").read_text())["week"] if (d / "snapshot.json").exists() else None
(ROOT / "work/history_seen.json").write_text(json.dumps({"prev": prev, "now": json.loads((ROOT / "work/snapshot.json").read_text())["week"]}))
'''


class Api:
    """가짜 GenRank.com API: 진짜와 같은 두 경로. week = 지금 알려 줄 측정 주, fail = 모든 응답을 이 코드로, quota = 질문을 이만큼 준 뒤 한도 초과."""

    def __init__(self, slugs):
        self.slugs = slugs; self.week = OLD; self.fail = 0; self.quota = None
        self.calls = []; self.bad_auth = 0; self.key_in_url = 0; self.served = 0
        regions = {}
        for s in slugs:
            leaf, reg = s.split("--")
            regions.setdefault(reg, []).append(leaf)
        self.regions = {"regions": [{"slug": r, "leaves": [{"key": l, "published": True} for l in ls]} for r, ls in sorted(regions.items())]}

    def handler(api):
        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def send(self, code, body, extra=None):
                data = json.dumps(body).encode()
                self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(data)))
                for k, v in (extra or {}).items():
                    self.send_header(k, v)
                self.end_headers(); self.wfile.write(data)

            def do_GET(self):
                api.calls.append(self.path)
                if KEY in self.path:
                    api.key_in_url += 1
                if self.headers.get("Authorization") != "Bearer " + KEY:
                    api.bad_auth += 1
                    return self.send(401, {"code": "UNAUTHORIZED"})
                if api.fail:
                    return self.send(api.fail, {"code": "SERVER_ERROR"})
                if self.path.startswith("/api/v2/regions"):
                    return self.send(200, api.regions)
                if self.path.startswith("/api/v2/questions/") and "/results" in self.path:
                    slug = self.path.split("/questions/")[1].split("/results")[0]
                    if slug not in api.slugs:
                        return self.send(404, {"code": "NOT_FOUND"})
                    probe = len(api.calls) == 1                    # weekly.py 가 측정 주만 보려고 묻는 첫 1건은 한도에 넣지 않는다
                    if api.quota is not None and not probe:
                        if api.served >= api.quota:
                            return self.send(429, {"code": "QUOTA_EXCEEDED"}, {"Retry-After": "1", "X-Quota-Remaining": "0"})
                        api.served += 1
                    # 답 글: AI 두 곳이 답하고 한 곳은 빈 답. 모든 질문의 첫 답은 학원 차 이야기, 새 주의 첫 질문 하나에만 걸어 보라는 말과 횡단보도가 나온다
                    talk = "아이가 걸어갈 때 위험 요소는 없는지 직접 걸어보시는 것이 좋습니다. 큰길의 횡단보도를 한 번 건넙니다." if api.week == NEW and slug == api.slugs[0] else "수업은 주 2회입니다. 진도보다 기초를 봅니다."
                    return self.send(200, {"week_start": api.week, "question": {"slug": slug, "text": "점검용 질문"},
                                           "models": [{"model_id": "t/a", "name": "가짜 AI 가"}, {"model_id": "t/b", "name": "가짜 AI 나"}, {"model_id": "t/c", "name": "가짜 AI 다"}],
                                           "responses": [{"model_id": "t/a", "status": "ok", "response_text": "**셔틀** 차량 운행 여부를 확인하세요.", "entities": []},
                                                         {"model_id": "t/b", "status": "ok", "response_text": talk, "entities": []},
                                                         {"model_id": "t/c", "status": "empty", "response_text": "", "entities": []}], "entities": []})
                return self.send(404, {"code": "NOT_FOUND"})
        return H


def main():
    snap = json.load(open(ROOT / "work/snapshot.json", encoding="utf-8"))
    slugs = [q["slug"] for q in snap["questions"]]
    api = Api(slugs)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), api.handler())
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    top = pathlib.Path(tempfile.mkdtemp())
    (top / "pipeline").mkdir(); (top / "work").mkdir()
    for f in ("weekly.py", "fetch_genrank.py", "said.py"):
        shutil.copy(ROOT / "pipeline" / f, top / "pipeline" / f)                # 점검하는 코드는 저장소의 것 그대로 (said.py: 답 글에서 가는 길을 말한 답 세기)
    (top / "pipeline/build_snapshot.py").write_text(STUB)                       # 계산 단계의 대역: 받은 응답의 측정 주를 저장한 주로 옮겨 적는다
    for f in ("geocode.py", "routes.py", "spots.py", "facts.py"):
        (top / "pipeline" / f).write_text("")
    (top / "pipeline/history.py").write_text(HIST)                              # 대역: 넘겨받은 앞 주와 지금 주를 적어 둔다 (진짜 history.py 는 tools/rehearse_week.py 가 돌린다)
    work = top / "work"

    def reset(week=OLD, status=None):
        (work / "snapshot.json").write_text(json.dumps({"week": week, "questions": [{"slug": slugs[0]}]}))
        (work / "status.json").write_text(json.dumps(status or {"ok": True, "at": "2026-12-22T12:03:10Z", "asked": len(slugs), "received": len(slugs), "notFound": 0, "lastHttp": 200, "tried": None}))
        (work / "weeks.json").write_text(json.dumps([{"week": OLD, "readAt": "2026-12-22T12:03:10Z", "asked": len(slugs), "received": len(slugs)}]))

    def run(day):
        """weekly.py 를 한 번 실행한다. day = 그날(UTC) — 요일을 바꿔 보려고 넣는다."""
        del api.calls[:]; api.served = 0
        env = dict(os.environ, GENRANK_API_KEY=KEY, GENRANK_API_BASE=f"http://127.0.0.1:{srv.server_address[1]}/api/v2", GENRANK_MIN_GAP="0", HAKWON_NOW=day + "T01:10:00+00:00")
        env.pop("GENRANK_RAW", None)
        r = subprocess.run([sys.executable, str(top / "pipeline/weekly.py")], env=env, capture_output=True, text=True, timeout=300)
        run.out = r.stdout
        return r.returncode, r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-120:]

    week = lambda: json.loads((work / "snapshot.json").read_text())["week"]
    talk = lambda: json.loads((work / "said.json").read_text(encoding="utf-8")) if (work / "said.json").exists() else None
    status = lambda: json.loads((work / "status.json").read_text())
    got = lambda w: len(list((top / "raw" / w / "q").glob("*.json"))) if (top / "raw" / w / "q").exists() else 0
    n = len(slugs); rows = []; bad = 0

    def check(case, did, ok, kept):
        nonlocal bad
        bad += 0 if ok else 1
        rows.append(f"| {case} | {did} | {kept} | {'통과' if ok else '**실패**'} |")

    # 1. 같은 주 (수요일)
    reset(); api.week = OLD
    rc, said = run("2026-12-23")
    check("1. 같은 주", f"API {len(api.calls)}건(측정 주 확인) · 종료 코드 {rc}", rc == 3 and len(api.calls) == 1 and week() == OLD and got(OLD) == 0,
          f"저장한 주 {week()} 그대로, 다시 받은 응답 {got(OLD)}개")
    # 2. 새 주인데 일요일
    api.week = NEW
    rc, said = run("2026-12-27")
    check("2. 새 주, 일요일", f"API {len(api.calls)}건 · 종료 코드 {rc} (하루 100건 한도라 다음 날로 미룸)", rc == 4 and len(api.calls) == 1 and week() == OLD and got(NEW) == 0,
          f"저장한 주 {week()} 그대로")
    # 3. 새 주, 월요일
    rc, said = run("2026-12-28")
    log = json.loads((work / "weeks.json").read_text())
    check("3. 새 주, 월요일", f"API {len(api.calls)}건(확인 1 + 지역 목록 1 + 질문 {n}) · 종료 코드 {rc}",
          rc == 0 and len(api.calls) == n + 2 and week() == NEW and got(NEW) == n and status()["ok"] and status()["received"] == n and log[-1]["week"] == NEW and len(log) == 2,
          f"raw/{NEW}/ 에 응답 {got(NEW)}개, 저장한 주 {week()}, 읽은 기록 {' → '.join(x['week'] for x in log)}")
    t = talk() or {"all": {}, "quotes": []}
    check("3-1. 새 주의 답 글에서 가는 길을 다시 셈", f"`pipeline/said.py`: 답 {t.get('answers')}편(빈 답 {n}편은 빼고), 셔틀·차량 {t['all'].get('car')}편, 걸어 보라 {t['all'].get('tryit')}편, 건너는 곳 {t['all'].get('spot')}편, 걸어서 {t['all'].get('walk')}편",
          t.get("week") == NEW and t.get("answers") == 2 * n and t["all"].get("car") == n and t["all"].get("tryit") == 1 and t["all"].get("spot") == 1 and t["all"].get("safe") == 1
          and t["all"].get("walk") == 1 and len(t["quotes"]) == 1 and "**" not in json.dumps(t, ensure_ascii=False) and "수업은 주 2회" not in json.dumps(t, ensure_ascii=False),
          f"work/said.json 의 주 {t.get('week')} · 옮겨 적을 문장 {len(t['quotes'])}개만 남기고 답 글은 저장하지 않음 · ‘진도보다’의 ‘도보’는 세지 않음")
    seen = json.loads((work / "history_seen.json").read_text()) if (work / "history_seen.json").exists() else {}
    check("3-2. 앞 주와 견줄 것을 넘김", "`pipeline/history.py` 에 앞 주의 snapshot · routes 가 든 폴더를 넘김", seen == {"prev": OLD, "now": NEW} and not (work / "_prev").exists() and said == f"week {NEW} stored in work/",
          f"넘겨받은 앞 주 {seen.get('prev')} → 이번 주 {seen.get('now')} · 떼어 둔 work/_prev/ 는 지움")
    shutil.rmtree(top / "raw", ignore_errors=True); reset()
    (top / "pipeline/history.py").write_text("import sys; sys.exit(1)")
    rc, said = run("2026-12-28")
    check("3-3. 그 단계가 실패함", f"`pipeline/history.py` 가 종료 코드 1 · weekly.py 종료 코드 {rc}", rc == 0 and week() == NEW and "history: not written" in run.out and said == f"week {NEW} stored in work/" and not (work / "_prev").exists(),
          f"저장한 주 {week()} 로 바뀜(갱신은 그대로 끝남) · 기록에 ‘history: not written’")
    (top / "pipeline/history.py").write_text(HIST)
    # 4. API가 답하지 않음
    reset(); api.week = NEW; api.fail = 500
    rc, said = run("2026-12-28")
    st = status()
    check("4. API가 HTTP 500", f"API {len(api.calls)}건 · 종료 코드 {rc}", rc == 2 and week() == OLD and not st["ok"] and st["tried"]["http"] == 500 and st["received"] == n,
          f"저장한 주 {week()} 그대로 · status.json: ok={st['ok']}, 이번 시도 HTTP {st['tried']['http']}, 지난번에 다 읽은 {st['received']}건은 유지 → 모든 화면 위에 알림")
    # 5. 다시 답함 (같은 주)
    api.fail = 0; api.week = OLD
    rc, said = run("2026-12-29")
    check("5. 그 뒤 API가 다시 답함", f"API {len(api.calls)}건 · 종료 코드 {rc}", rc == 5 and status()["ok"] and status()["tried"] is None and week() == OLD,
          f"status.json: ok={status()['ok']} → 알림 지움, 저장한 주 {week()}")
    # 6. 새 주를 받다가 한도 초과
    shutil.rmtree(top / "raw", ignore_errors=True); reset(); api.week = NEW; api.quota = 60
    rc, said = run("2026-12-28")
    st = status()
    check("6. 새 주를 받다가 하루 한도 초과", f"API {len(api.calls)}건(61번째 질문에서 429 QUOTA_EXCEEDED) · 종료 코드 {rc}",
          rc == 2 and week() == OLD and got(NEW) == 60 and not st["ok"] and st["tried"]["received"] == 60 and st["tried"]["asked"] == n,
          f"받은 {got(NEW)}개만 raw/{NEW}/ 에 두고 저장한 주 {week()} 그대로 · status.json: {st['tried']['asked']}건 중 {st['tried']['received']}건, HTTP {st['tried']['http']}")
    # 7. 다음 날 다시 실행 — 실제 워크플로처럼: GitHub Actions 는 실행마다 새로 받아 온 저장소에서 돈다. raw/ 는 git 에 올리지 않으므로 거기에는 없다
    keep = top / "_after6"
    shutil.copytree(top / "raw", keep / "raw"); shutil.copytree(work, keep / "work")
    shutil.rmtree(top / "raw")
    api.quota = None
    rc, said = run("2026-12-29")
    check("7. 다음 날 다시 실행(새 러너, raw/ 없음)", f"API {len(api.calls)}건(확인 1 + 지역 목록 1 + 질문 {n}: 처음부터 다시) · 종료 코드 {rc}",
          rc == 0 and len(api.calls) == n + 2 and week() == NEW and got(NEW) == n and status()["ok"] and status()["tried"] is None,
          f"응답 {got(NEW)}개, 저장한 주 {week()}, status.json: ok={status()['ok']} → 알림 지움 · GitHub Actions 의 예약 실행이 이 경우")
    # 7-1. 받은 응답이 남아 있는 폴더에서 다시 실행 (내 컴퓨터에서 돌릴 때): 6번 직후의 상태로 되돌려 놓고 본다
    shutil.rmtree(top / "raw"); shutil.rmtree(work)
    shutil.copytree(keep / "raw", top / "raw"); shutil.copytree(keep / "work", work)
    rc, said = run("2026-12-29")
    check("7-1. 받은 응답이 남은 폴더에서 다시 실행", f"API {len(api.calls)}건(확인 1 + 지역 목록 1 + 남은 질문 {n - 60}) · 종료 코드 {rc}",
          rc == 0 and len(api.calls) == n - 60 + 2 and week() == NEW and got(NEW) == n and status()["ok"],
          f"이미 받은 60개는 건너뜀, 응답 {got(NEW)}개, 저장한 주 {week()}")
    check("키를 보내는 방법", f"호출마다 `Authorization: Bearer …` 머리말", api.bad_auth == 0 and api.key_in_url == 0, f"머리말 없는 호출 {api.bad_auth}건 · 주소에 키가 든 호출 {api.key_in_url}건")
    srv.shutdown(); shutil.rmtree(top, ignore_errors=True)

    out = ["# 주간 갱신 자동 점검", "",
           f"`python tests/weekly_check.py` 가 {datetime.date.today()} 에 `pipeline/weekly.py` 를 이 컴퓨터 안의 가짜 GenRank.com API에 붙여 실제로 실행해 본 결과입니다. "
           "진짜 API와 진짜 키는 쓰지 않습니다. 배포 전에 GitHub Actions 에서도 같은 점검이 돕니다(어기면 배포하지 않음).", "",
           f"- 예약: `.github/workflows/site.yml` 의 `cron: \"10 1 * * *\"` → 매일 10:10(한국 시간)에 `pipeline/weekly.py`",
           f"- 저장해 둔 주 `{OLD}`, 가짜 API가 새로 알려 주는 주 `{NEW}`, 질문 {n}개(저장해 둔 이번 주 목록 그대로)",
           "- 종료 코드: 0 새 주로 바꿈 · 2 다 못 읽음(지난 주 유지, 화면에 알림) · 3 같은 주 · 4 일요일이라 미룸 · 5 알림 지움", "",
           "| 상황 | weekly.py 가 한 일 | 저장된 것 | 결과 |", "|---|---|---|---|"] + rows
    real = json.loads((ROOT / "work/weeks.json").read_text()) if (ROOT / "work/weeks.json").exists() else []
    if real:
        out += ["", "## 진짜 API로 읽은 기록 (`work/weeks.json`)", "", "| 측정 주 | 읽은 때(UTC) | 물은 질문 | 받은 응답 |", "|---|---|---|---|"]
        out += [f"| {x['week']} | {x['readAt']} | {x['asked']} | {x['received']} |" for x in real]
    (ROOT / "docs/weekly-report.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"weekly_check: {len(rows) - bad}/{len(rows)} 통과 → docs/weekly-report.md")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
