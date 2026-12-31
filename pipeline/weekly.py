#!/usr/bin/env python3
"""주간 갱신: 저장해 둔 응답을 사용하다가, 새 측정 결과가 나왔을 때만 GenRank.com API를 다시 호출해 데이터를 바꿉니다.
매일 10:10(KST)에 .github/workflows/site.yml의 cron "10 1 * * *"이 이 파일을 실행합니다. 키는 GENRANK_API_KEY(저장소 Secret 또는 .env)에서만 읽습니다."""
import datetime, json, os, pathlib, shutil, subprocess, sys

import fetch_genrank as F

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
STEPS = ["build_snapshot.py", "said.py", "geocode.py", "routes.py", "spots.py", "facts.py"]
SAME_WEEK, POSTPONED, FAILED, CLEARED = 3, 4, 2, 5      # 종료 코드: 같은 주, 일요일이라 연기, 응답 실패, 오류 안내 해제 (새 주를 모두 받으면 0)


def main():
    force = "--force" in sys.argv
    key = F.key()
    have, probe = stored()                 # 저장해 둔 측정 주: work/snapshot.json의 "week"
    live, st = live_week(key, probe)       # 질문 1건으로 측정 주 확인: GET /api/v2/questions/{slug}/results의 "week_start"
    if live is None:                       # 응답 실패: 저장한 결과를 그대로 두고 모든 화면 위에 안내(work/status.json)
        F.write_status(False, st, 1, 0)
        print(f"probe failed: HTTP {st} — keeping the stored week {have}")
        sys.exit(FAILED)
    print(f"stored week {have} · live week {live}")
    if live == have and not force:
        sys.exit(same_week(st))            # 같은 주: 저장한 응답 사용
    if sunday() and not force:             # 일요일에는 하루 100건까지만 호출할 수 있어, 175건이 필요한 새 주는 다음 날 받음
        print("new week, but it is Sunday (100 calls a day) — reading tomorrow")
        sys.exit(POSTPONED)
    read_new_week(live)                    # 새 주: 175건을 다시 받아 work/*.json 갱신


def read_new_week(live):
    """새 측정 결과를 raw/{주}/에 받은 뒤(fetch_genrank.py) 추천 학원, 답변의 단어, 위치, 경로, 비율 순서로 다시 계산합니다."""
    os.environ["GENRANK_RAW"] = str(ROOT / "raw" / live)
    if subprocess.call([sys.executable, str(HERE / "fetch_genrank.py")]) != 0:
        sys.exit(FAILED)
    prev = ROOT / "work/_prev"                           # 지난주와 비교할 파일을 임시로 보관(git에는 올리지 않음)
    prev.mkdir(exist_ok=True)
    for f in ("snapshot.json", "routes.json"):
        if (ROOT / "work" / f).exists():
            shutil.copyfile(ROOT / "work" / f, prev / f)
    for step in STEPS:
        subprocess.check_call([sys.executable, str(HERE / step)])
    remember(live)
    if subprocess.call([sys.executable, str(HERE / "history.py"), str(prev)]) != 0:   # 주별 변화 기록. 실패해도 갱신은 계속 진행
        print("history: not written")
    shutil.rmtree(prev, ignore_errors=True)
    print(f"week {live} stored in work/")


def same_week(st):
    """같은 주면 API를 더 호출하지 않습니다. 지난번 오류 안내가 남아 있으면 지우고 5를, 아니면 3을 돌려줍니다."""
    sp = ROOT / "work/status.json"
    old = json.loads(sp.read_text()) if sp.exists() else {"ok": True}
    if not old.get("ok", True):                          # 지난번 오류 안내 해제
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
    fixed = os.environ.get("HAKWON_NOW")                 # 점검에서 요일을 바꿔 볼 때만 사용
    now = datetime.datetime.fromisoformat(fixed) if fixed else datetime.datetime.now(datetime.timezone.utc)
    return 6 in (now.weekday(), (now + datetime.timedelta(hours=9)).weekday())   # UTC와 한국 시간 모두 확인


def remember(week):
    """받은 기록(work/weeks.json): 어느 주를 언제 몇 건 받았는지 저장합니다. 화면의 ‘계산 방법’에 표시됩니다."""
    p = ROOT / "work/weeks.json"
    log = json.loads(p.read_text()) if p.exists() else []
    st = json.loads((ROOT / "work/status.json").read_text())
    log = [x for x in log if x["week"] != week] + [{"week": week, "readAt": st["at"], "asked": st["asked"], "received": st["received"]}]
    p.write_text(json.dumps(log[-26:], indent=1))


# 실행 순서와 종료 코드
# 예약:  .github/workflows/site.yml의 schedule: - cron: "10 1 * * *"   (매일 10:10 KST에 이 파일 실행)
# 키:    GENRANK_API_KEY (저장소 Secret 또는 실행하는 컴퓨터의 .env). 키가 없으면 API를 호출하지 않습니다.
#
#  1. 저장해 둔 측정 주를 읽습니다.                      work/snapshot.json의 "week"
#  2. 질문 1건으로 현재 측정 주를 확인합니다.             GET /api/v2/questions/{slug}/results → "week_start"
#  3. 같은 주면 저장한 응답을 그대로 사용하고 끝냅니다(종료 코드 3).
#  4. 새 주인데 일요일이면 다음 날로 미룹니다(종료 코드 4). 일요일 한도(하루 100건)로는 175건을 받을 수 없습니다.
#  5. 새 주면 질문 175개의 답변을 raw/{주}/에 다시 받고(fetch_genrank.py),
#     추천 학원과 AI, 답변의 단어(said.py), 위치, 경로, 비율 순서로 다시 계산해 work/*.json을 갱신합니다. 받은 기록은 work/weeks.json에 남깁니다(종료 코드 0).
#     지난주와 비교한 숫자(이번 주에도 추천된 학원, 새로 추천된 학원, AI별 반복 추천 비율)는 work/history.json에 추가합니다(history.py).
#  6. 다 받지 못하면 work/status.json에만 기록하고 저장한 결과를 유지합니다(종료 코드 2). 모든 화면 위에 안내가 표시됩니다.
#     다음 실행에서 API가 정상 응답하면 안내를 지웁니다(종료 코드 5).
#
# 화면에서도 측정 주가 9일 넘게 지나면 안내합니다(site/assets/app.js).
# 이 순서를 가짜 API로 실행해 보는 점검: tests/weekly_check.py → docs/weekly-report.md (같은 주, 새 주, 일요일, 응답 실패, 복구, 한도 초과 후 재실행)
# GitHub Actions는 실행할 때마다 새 환경이므로 중간에 끊긴 주는 다음 실행에서 처음부터 다시 받습니다(raw/는 git에 없음). raw/가 남아 있는 컴퓨터에서는 나머지만 받습니다.


if __name__ == "__main__":
    main()
