#!/usr/bin/env python3
"""주간 갱신 — 저장해 둔 응답을 쓰다가, 새 주 측정이 나왔을 때만 GenRank.com API를 다시 읽어 저장해 둔 데이터를 바꾼다.
매일 10:10 KST 에 .github/workflows/site.yml 의 cron "10 1 * * *" 이 이 파일을 실행한다. 키는 GENRANK_API_KEY(저장소 Secret 또는 .env)에서만 읽는다."""
import datetime, json, os, pathlib, shutil, subprocess, sys

import fetch_genrank as F

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
STEPS = ["build_snapshot.py", "said.py", "geocode.py", "routes.py", "spots.py", "facts.py"]
SAME_WEEK, POSTPONED, FAILED, CLEARED = 3, 4, 2, 5      # 종료 코드: 같은 주 · 일요일이라 미룸 · 못 받음 · 알림 지움 (새 주를 다 읽으면 0)


def main():
    force = "--force" in sys.argv
    key = F.key()
    have, probe = stored()                 # 1. 저장해 둔 측정 주: work/snapshot.json 의 "week"
    live, st = live_week(key, probe)       # 2. 질문 하나만 물어 지금 측정 주를 본다(1건): GET /api/v2/questions/{slug}/results 의 "week_start"
    if live is None:                       #    못 받으면 지난 주 데이터를 그대로 두고 모든 화면 위에 알린다(work/status.json)
        F.write_status(False, st, 1, 0)
        print(f"probe failed: HTTP {st} — keeping the stored week {have}")
        sys.exit(FAILED)
    print(f"stored week {have} · live week {live}")
    if live == have and not force:         # 3. 같은 주: 저장한 응답을 계속 쓴다
        sys.exit(same_week(st))
    if sunday() and not force:             # 4. 새 주인데 일요일: 일요일 한도(하루 100건)로는 175건을 못 받으니 다음 날로 미룬다
        print("new week, but it is Sunday (100 calls a day) — reading tomorrow")
        sys.exit(POSTPONED)
    read_new_week(live)                    # 5. 새 주: 질문 175개를 다시 받아 저장하고, 걷는 길까지 다시 계산해 work/*.json 을 바꾼다


def read_new_week(live):
    """새 주 측정을 raw/{주}/ 에 받고(fetch_genrank.py), 이름 · 가는 길을 말한 답 · 위치 · 걷는 길 · 비율 순으로 다시 계산한다."""
    os.environ["GENRANK_RAW"] = str(ROOT / "raw" / live)
    if subprocess.call([sys.executable, str(HERE / "fetch_genrank.py")]) != 0:
        sys.exit(FAILED)
    prev = ROOT / "work/_prev"                           # 앞 주와 견줄 것(이름과 AI)을 잠깐 떼어 둔다. git 에는 올리지 않는다
    prev.mkdir(exist_ok=True)
    for f in ("snapshot.json", "routes.json"):
        if (ROOT / "work" / f).exists():
            shutil.copyfile(ROOT / "work" / f, prev / f)
    for step in STEPS:
        subprocess.check_call([sys.executable, str(HERE / step)])
    remember(live)
    if subprocess.call([sys.executable, str(HERE / "history.py"), str(prev)]) != 0:   # 주마다 달라진 것. 못 세어도 갱신은 그대로 간다
        print("history: not written")
    shutil.rmtree(prev, ignore_errors=True)
    print(f"week {live} stored in work/")


def same_week(st):
    """같은 주면 읽지 않는다. 지난번에 못 받았다는 알림이 남아 있으면 지운다(종료 코드 5), 아니면 3."""
    sp = ROOT / "work/status.json"
    old = json.loads(sp.read_text()) if sp.exists() else {"ok": True}
    if not old.get("ok", True):                          # 지난번 읽기 실패 알림을 지운다
        old.update(ok=True, tried=None, lastHttp=st)
        sp.write_text(json.dumps(old))
        print("same week — API answers again, failure notice cleared")
        return CLEARED
    print("same week — nothing to read")
    return SAME_WEEK


def stored():
    p = ROOT / "work/snapshot.json"
    if not p.exists():
        return None, "services-education-english--seoul"
    snap = json.load(open(p, encoding="utf-8"))
    return snap["week"], snap["questions"][0]["slug"]


def live_week(key, slug):
    st, body, _ = F.get(f"/questions/{slug}/results?language=ko", key)
    if st != 200:
        return None, st
    return json.loads(body).get("week_start"), st


def sunday():
    fixed = os.environ.get("HAKWON_NOW")                 # 점검에서 요일을 바꿔 보는 데만 쓴다
    now = datetime.datetime.fromisoformat(fixed) if fixed else datetime.datetime.now(datetime.timezone.utc)
    return 6 in (now.weekday(), (now + datetime.timedelta(hours=9)).weekday())   # UTC 로도, 한국 시간으로도


def remember(week):
    """읽은 주의 기록(work/weeks.json): 어느 주를 언제 몇 건 받아 바꿨는지. 화면의 ‘계산 방법’에 그대로 나온다."""
    p = ROOT / "work/weeks.json"
    log = json.loads(p.read_text()) if p.exists() else []
    st = json.loads((ROOT / "work/status.json").read_text())
    log = [x for x in log if x["week"] != week] + [{"week": week, "readAt": st["at"], "asked": st["asked"], "received": st["received"]}]
    p.write_text(json.dumps(log[-26:], indent=1))


# 순서와 종료 코드를 글로 적으면 (위 main 이 하는 일)
# 예약:  .github/workflows/site.yml 의  schedule: - cron: "10 1 * * *"   (매일 10:10 KST 에 이 파일을 실행)
# 키:    GENRANK_API_KEY (저장소 Secret 또는 실행하는 컴퓨터의 .env). 키가 없으면 아무것도 부르지 않는다.
#
#  1. 저장해 둔 측정 주를 읽는다                       work/snapshot.json 의 "week"
#  2. 질문 하나만 물어 지금 측정 주를 본다 (1건)         GET /api/v2/questions/{slug}/results → "week_start"
#  3. 같은 주면 그대로 끝낸다                          저장한 응답을 계속 쓴다 (종료 코드 3)
#  4. 새 주인데 일요일이면 다음 날로 미룬다              일요일 한도(하루 100건)로는 175건을 못 받는다 (종료 코드 4)
#  5. 새 주면 175개 질문을 raw/{주}/ 에 다시 받고         fetch_genrank.py
#     이름·AI·동네 단서 → 답 글에서 가는 길을 말한 답 세기(said.py) → 위치 → 걷는 길 → 비율 순으로 다시 계산해 work/*.json 을 바꾸고, 읽은 주를 work/weeks.json 에 적는다 (종료 코드 0)
#     앞 주와 견준 수(이번 주에도 불린 학원 · 새로 불린 학원 · AI마다 지난 주 이름을 다시 부른 비율)는 work/history.json 에 한 줄 더한다 (history.py)
#  6. 다 못 받으면 work/status.json 에만 적고 지난 주 데이터는 그대로 둔다 (종료 코드 2) → 모든 화면 위에 알림
#     다음 실행에서 API가 다시 답하면 그 알림을 지운다 (종료 코드 5)
#
# 화면 쪽에서도 측정 주가 9일 넘게 묵으면 알린다 (site/assets/app.js).
# 이 순서를 가짜 API로 돌려 보는 점검: tests/weekly_check.py → docs/weekly-report.md (같은 주 · 새 주 · 일요일 · 실패 · 회복 · 한도 초과 뒤 다시 실행).
# GitHub Actions 는 실행마다 새 러너라, 받다가 끊긴 주는 다음 실행이 처음부터 다시 받는다(raw/ 는 git 에 없다). raw/ 가 남아 있는 내 컴퓨터에서는 남은 것만 받는다.


if __name__ == "__main__":
    main()
