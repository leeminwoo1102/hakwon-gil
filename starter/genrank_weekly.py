#!/usr/bin/env python3
"""GenRank.com API 주간 갱신 — 파일 하나, 표준 라이브러리만.

새 주 측정이 나왔을 때만 API를 다시 읽고, 그 밖의 날은 1건만 묻고 끝낸다. 서버 없이 GitHub Actions 의 예약 실행으로 돌린다.
「학원 가는 길」(github.com/leeminwoo1102/hakwon-gil)의 pipeline/fetch_genrank.py + weekly.py 에서 서비스에 묶인 부분을 떼어 낸 것이다.

  python genrank_weekly.py            새 주면 다시 읽는다
  python genrank_weekly.py --force    같은 주여도, 일요일이어도 다시 읽는다

고칠 곳은 두 군데다.
  1. questions(regions)  내가 쓸 질문 고르기 (아래 LEAVES 만 바꿔도 된다)
  2. build(raw, week)    받은 응답으로 내 화면에 쓸 값 만들기

하는 일과 종료 코드 (워크플로가 이 코드를 보고 커밋·배포를 정한다)
  3  같은 주        질문 1건으로 측정 주(week_start)만 확인하고 끝낸다. 저장한 응답을 계속 쓴다
  5  같은 주        지난번 실패 알림이 남아 있었고, API가 다시 답해 그 알림을 지웠다 (status.json 만 바뀜)
  4  새 주, 일요일   물을 질문이 일요일 한도(하루 100건)를 넘으면 다음 날로 미룬다. 넘지 않으면 분당 10건 아래로 천천히 받는다
  0  새 주          전부 다시 받아 build() 를 돌리고 data/week.json 을 바꿨다
  2  다 못 받음      지난 주 데이터를 그대로 두고 data/status.json 에만 적는다. 다음 실행이 다 받으면 새 주로 바뀐다.
                   받은 응답은 raw/ 에 남는다: 같은 폴더에서 다시 돌리면 남은 것만 받고, GitHub Actions 처럼 실행마다 새 러너면 그 주를 처음부터 다시 받는다

지키는 것
  - 키는 환경 변수 GENRANK_API_KEY 에서만 읽는다(저장소 Secret, 내 컴퓨터는 .env). 주소·코드·화면에 넣지 않는다.
  - 분당 30건 아래로: 호출 사이 2.3초. 429 면 Retry-After 만큼 쉬고, 하루 한도(QUOTA_EXCEEDED)면 멈춘다.
  - 응답 원문은 raw/{주}/ 에 두고 git 에 올리지 않는다(.gitignore). 저장소에는 화면에 필요한 값만 둔다.
  - 화면에는 측정 주와 “출처: GenRank.com”을 적는다. 지수 전체나 상당 부분을 다시 내놓지 않는다(GenRank.com 이용 약관).
"""
import datetime, json, os, pathlib, sys, time, urllib.error, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
DATA = ROOT / "data"                      # git 에 올리는 것: week.json, status.json, 그리고 build() 가 만든 파일
RAW = ROOT / "raw"                        # git 에 올리지 않는 것: 받은 응답 원문 (raw/{주}/q/{질문}.json)
LANG = "ko"
LEAVES = ["services-education-english"]   # 내가 쓸 질문 종목. 지역 목록(/regions)의 leaves[].key 에 있는 값
SUNDAY_OK = 90                            # 물을 질문이 이보다 많으면 일요일에는 미룬다 (일요일 한도: 하루 100건, 분당 10건. 확인용 호출 몫을 남긴다)
MIN_GAP = float(os.environ.get("GENRANK_MIN_GAP", "2.3"))      # 호출 사이 초. 분당 30건 아래
SUNDAY_GAP = float(os.environ.get("GENRANK_SUNDAY_GAP", "6.5"))  # 일요일: 분당 10건 아래

_alt = os.environ.get("GENRANK_API_BASE", "")
# 점검(test_weekly.py)은 이 컴퓨터 안의 가짜 API를 쓴다. 그 밖의 주소는 받지 않는다 — 키가 GenRank.com 밖으로 나가지 않게
BASE = _alt if _alt.startswith("http://127.0.0.1:") else "https://www.genrank.com/api/v2"
SAME_WEEK, POSTPONED, FAILED, CLEARED = 3, 4, 2, 5


def questions(regions):
    """지역 목록에서 내가 물을 질문의 이름(slug)을 고른다: 공개된 종목 가운데 LEAVES 에 든 것 × 모든 지역."""
    out = []
    for r in regions:
        have = {l["key"] for l in r.get("leaves", []) if l.get("published")}
        out += [f"{leaf}--{r['slug']}" for leaf in LEAVES if leaf in have]
    return out


def build(raw, week):
    """받은 응답(raw/q/*.json)으로 화면에 쓸 값을 만든다. 여기서는 질문마다 AI가 부른 이름 수만 센다 — 내 계산으로 바꿔 쓴다."""
    rows = []
    for f in sorted((raw / "q").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        rows.append({"slug": f.stem, "week": d.get("week_start"), "entities": len(d.get("entities", []))})
    (DATA / "questions.json").write_text(json.dumps({"week": week, "source": "GenRank.com", "questions": rows}, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------- 아래는 고치지 않아도 된다
def key():
    k = os.environ.get("GENRANK_API_KEY")
    env = ROOT / ".env"
    if not k and env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.startswith("GENRANK_API_KEY="):
                k = line.split("=", 1)[1].strip()
    if not k:
        sys.exit("GENRANK_API_KEY is not set")
    return k


def get(path, k):
    """→ (HTTP 코드, 본문, 머리말). 429: 하루 한도면 그대로 돌려주고, 아니면 Retry-After 만큼 쉬었다 다시(네 번까지). 0 = 연결 안 됨."""
    req = urllib.request.Request(BASE + path, headers={"Authorization": "Bearer " + k, "User-Agent": "genrank-weekly-starter/1"})
    for _ in range(4):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.status, r.read(), dict(r.headers)
        except urllib.error.HTTPError as e:
            if e.code != 429:
                return e.code, e.read(), dict(e.headers)
            try:
                code = json.loads(e.read()).get("code", "")
            except Exception:
                code = ""
            if code == "QUOTA_EXCEEDED":
                return 429, b"", dict(e.headers)
            time.sleep(min(int(e.headers.get("Retry-After", "20")) + 1, 65))
        except Exception:
            time.sleep(5)
    return 0, b"", {}


def now_utc():
    fixed = os.environ.get("GENRANK_NOW")              # 점검에서 요일을 바꿔 보는 데만 쓴다
    return datetime.datetime.fromisoformat(fixed) if fixed else datetime.datetime.now(datetime.timezone.utc)


def sunday():
    n = now_utc()
    return 6 in (n.weekday(), (n + datetime.timedelta(hours=9)).weekday())      # UTC 로도, 한국 시간으로도


def read_json(p, default):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def write_status(ok, http, asked, received, miss=0):
    """화면이 읽는 상태(data/status.json). 실패하면 마지막으로 다 읽은 기록은 두고 tried 에 이번 시도를 적는다 → 화면 위에 알릴 수 있다."""
    p = DATA / "status.json"
    now = now_utc().strftime("%Y-%m-%dT%H:%M:%SZ")
    old = read_json(p, {})
    if ok:
        st = {"ok": True, "at": now, "asked": asked, "received": received, "notFound": miss, "lastHttp": http, "tried": None}
    else:
        st = {"ok": False, "at": old.get("at", now), "asked": old.get("asked", 0), "received": old.get("received", 0),
              "notFound": old.get("notFound", 0), "lastHttp": http, "tried": {"at": now, "asked": asked, "received": received, "http": http}}
    DATA.mkdir(exist_ok=True)
    p.write_text(json.dumps(st), encoding="utf-8")
    return st


def fetch(k, raw, todo, gap):
    """질문을 raw/q/ 에 하나씩 받는다. 이미 받은 것과 404 였던 것은 건너뛴다 → raw/ 가 남아 있는 곳에서는 끊긴 데서 이어 받는다(새 러너에는 raw/ 가 없어 전부 다시 받는다). → (받은 수, 없는 수, 마지막 HTTP)"""
    (raw / "q").mkdir(parents=True, exist_ok=True)
    lp = raw / "fetch_log.json"
    log = read_json(lp, {})
    done = miss = 0
    st = 200
    for slug in todo:
        out = raw / "q" / f"{slug}.json"
        if out.exists():
            done += 1
            continue
        if log.get(slug) == 404:
            miss += 1
            continue
        time.sleep(gap)
        st, body, h = get(f"/questions/{slug}/results?language={LANG}", k)
        if st == 200:
            out.write_bytes(body); done += 1
        elif st == 429:
            print(f"quota exceeded (X-Quota-Remaining {h.get('X-Quota-Remaining', '?')}) — stopping; what was received stays in raw/")
            break
        elif st == 404:
            log[slug] = 404; miss += 1; lp.write_text(json.dumps(log))
        else:
            break                                       # 5xx·연결 끊김: 여기서 멈춘다. 다음 실행이 다시 받는다(raw/ 가 남아 있으면 남은 것만)
    return done, miss, st


def main():
    force = "--force" in sys.argv
    k = key()
    DATA.mkdir(exist_ok=True)
    wk = read_json(DATA / "week.json", {})
    have, probe = wk.get("week"), wk.get("probe")
    if not probe:                                       # 처음: 지역 목록에서 질문 하나를 골라 측정 주를 묻는다
        st, body, _ = get(f"/regions?language={LANG}", k)
        todo = questions(json.loads(body)["regions"]) if st == 200 else []
        if not todo:
            write_status(False, st, 1, 0)
            print(f"probe failed: HTTP {st} — no question to ask")
            sys.exit(FAILED)
        probe = todo[0]
    st, body, _ = get(f"/questions/{probe}/results?language={LANG}", k)
    live = json.loads(body).get("week_start") if st == 200 else None
    if live is None:
        write_status(False, st, 1, 0)
        print(f"probe failed: HTTP {st} — keeping the stored week {have}")
        sys.exit(FAILED)
    print(f"stored week {have} · live week {live}")
    if live == have and not force:
        old = read_json(DATA / "status.json", {"ok": True})
        if not old.get("ok", True):
            old.update(ok=True, tried=None, lastHttp=st)
            (DATA / "status.json").write_text(json.dumps(old), encoding="utf-8")
            print("same week — API answers again, failure notice cleared")
            sys.exit(CLEARED)
        print("same week — nothing to read")
        sys.exit(SAME_WEEK)
    st, body, _ = get(f"/regions?language={LANG}", k)   # 새 주: 지역 목록부터 (1건)
    if st != 200:
        write_status(False, st, 1, 0)
        print(f"regions: HTTP {st} — keeping the stored week {have}")
        sys.exit(FAILED)
    raw = RAW / live
    raw.mkdir(parents=True, exist_ok=True)
    (raw / "regions.json").write_bytes(body)
    todo = questions(json.loads(body)["regions"])
    if sunday() and not force and len(todo) > SUNDAY_OK:
        print(f"new week, but it is Sunday (100 calls a day, {len(todo)} to ask) — reading tomorrow")
        sys.exit(POSTPONED)
    done, miss, st = fetch(k, raw, todo, SUNDAY_GAP if sunday() else MIN_GAP)
    asked = len(todo)
    print(f"asked={asked} received={done} notFound={miss}")
    if asked == 0 or done + miss < asked:
        write_status(False, st, asked, done)
        sys.exit(FAILED)                                # 다 못 받음: 지난 주 데이터로 만든 화면을 그대로 둔다
    build(raw, live)
    st_ok = write_status(True, st, asked, done, miss)
    (DATA / "week.json").write_text(json.dumps({"week": live, "probe": probe, "readAt": st_ok["at"], "asked": asked, "received": done}), encoding="utf-8")
    print(f"week {live} stored in data/")


if __name__ == "__main__":
    main()
