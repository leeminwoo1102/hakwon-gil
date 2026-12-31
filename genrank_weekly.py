#!/usr/bin/env python3
"""GenRank.com API 주간 갱신: 파일 하나, 표준 라이브러리만 사용합니다.

새 측정 결과가 나왔을 때만 API를 다시 호출하고, 그 밖의 날에는 요청 1건으로 확인만 합니다. 서버 없이 GitHub Actions의 예약 실행으로 동작합니다.
「학원 가는 길」(github.com/leeminwoo1102/hakwon-gil)의 pipeline/fetch_genrank.py와 weekly.py에서 서비스와 관련된 부분을 뺀 코드입니다.

  python genrank_weekly.py            새 주이면 다시 받음
  python genrank_weekly.py --force    같은 주이거나 일요일이어도 다시 받음

수정할 부분은 두 곳입니다.
  1. questions(regions)  사용할 질문 선택(아래 LEAVES만 바꿔도 됨)
  2. build(raw, week)    받은 응답으로 화면에 필요한 값 생성

종료 코드(워크플로가 이 코드에 따라 커밋과 배포 여부를 결정)
  3  같은 주        요청 1건으로 측정 주(week_start)만 확인하고 종료. 저장한 응답을 계속 사용
  5  같은 주        지난번 실패 안내가 남아 있었지만 API가 다시 응답해 안내를 제거(status.json만 변경)
  4  새 주, 일요일   필요한 질문이 일요일 한도(하루 100건)를 넘으면 다음 날로 연기. 넘지 않으면 분당 10건 미만으로 천천히 받음
  0  새 주          모두 다시 받아 build()를 실행하고 data/week.json을 갱신
  2  받지 못함      지난주 데이터를 유지하고 data/status.json에만 기록. 다음 실행에서 모두 받으면 새 주로 변경
                   받은 응답은 raw/에 저장: 같은 폴더에서 다시 실행하면 나머지만 받고, GitHub Actions처럼 매번 새 환경이면 처음부터 다시 받음

주의할 점
  - 키는 환경 변수 GENRANK_API_KEY에서만 읽습니다(저장소 Secret, 개인 컴퓨터는 .env). 주소, 코드, 화면에 넣지 않습니다.
  - 분당 30건 미만으로 호출합니다(2.3초 간격). 429이면 Retry-After만큼 기다리고, 하루 한도 초과(QUOTA_EXCEEDED)이면 중단합니다.
  - 응답 원문은 raw/{주}/에 저장하고 git에 올리지 않습니다(.gitignore). 저장소에는 화면에 필요한 값만 저장합니다.
  - 화면에는 측정 주와 “출처: GenRank.com”을 표시합니다. 지수 전체나 상당 부분을 다시 제공하지 않습니다(GenRank.com 이용약관).
"""
import datetime, json, os, pathlib, sys, time, urllib.error, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
DATA = ROOT / "data"                      # git에 올리는 파일: week.json, status.json, build()가 만든 파일
RAW = ROOT / "raw"                        # git에 올리지 않는 파일: 받은 응답 원문(raw/{주}/q/{질문}.json)
LANG = "ko"
LEAVES = ["services-education-english"]   # 사용할 질문 종류. 지역 목록(/regions)의 leaves[].key 값
SUNDAY_OK = 90                            # 필요한 질문이 이보다 많으면 일요일에는 연기(일요일 한도: 하루 100건, 분당 10건. 확인용 요청을 위해 여유를 둠)
MIN_GAP = float(os.environ.get("GENRANK_MIN_GAP", "2.3"))      # 요청 간격(초). 분당 30건 미만
SUNDAY_GAP = float(os.environ.get("GENRANK_SUNDAY_GAP", "6.5"))  # 일요일: 분당 10건 미만

_alt = os.environ.get("GENRANK_API_BASE", "")
# 테스트(test_weekly.py)에서는 로컬의 가짜 API를 사용. 키가 GenRank.com 밖으로 나가지 않도록 그 밖의 주소는 허용하지 않음
BASE = _alt if _alt.startswith("http://127.0.0.1:") else "https://www.genrank.com/api/v2"
SAME_WEEK, POSTPONED, FAILED, CLEARED = 3, 4, 2, 5


def questions(regions):
    """지역 목록에서 사용할 질문의 slug를 고릅니다: 공개된 질문 종류 중 LEAVES에 있는 것 × 모든 지역."""
    out = []
    for r in regions:
        have = {l["key"] for l in r.get("leaves", []) if l.get("published")}
        out += [f"{leaf}--{r['slug']}" for leaf in LEAVES if leaf in have]
    return out


def build(raw, week):
    """받은 응답(raw/q/*.json)으로 화면에 필요한 값을 만듭니다. 이 예제는 질문마다 AI가 추천한 이름의 수만 셉니다. 필요한 계산으로 바꿔 사용하세요."""
    rows = []
    for f in sorted((raw / "q").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        rows.append({"slug": f.stem, "week": d.get("week_start"), "entities": len(d.get("entities", []))})
    (DATA / "questions.json").write_text(json.dumps({"week": week, "source": "GenRank.com", "questions": rows}, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------- 아래는 수정하지 않아도 됨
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
    """(HTTP 코드, 본문, 헤더)를 돌려줍니다. 429가 하루 한도 초과이면 그대로 돌려주고, 아니면 Retry-After만큼 기다린 뒤 다시 요청합니다(최대 4회). 0은 연결 실패입니다."""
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
    fixed = os.environ.get("GENRANK_NOW")              # 테스트에서 요일을 바꿀 때만 사용
    return datetime.datetime.fromisoformat(fixed) if fixed else datetime.datetime.now(datetime.timezone.utc)


def sunday():
    n = now_utc()
    return 6 in (n.weekday(), (n + datetime.timedelta(hours=9)).weekday())      # UTC와 한국 시간 모두 확인


def read_json(p, default):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def write_status(ok, http, asked, received, miss=0):
    """화면에서 사용하는 상태(data/status.json)를 저장합니다. 실패하면 마지막으로 모두 받은 기록은 유지하고 tried에 이번 시도를 적어, 화면 위에 안내를 표시할 수 있습니다."""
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
    """질문을 하나씩 받아 raw/q/에 저장합니다. 이미 받은 것과 404였던 것은 건너뛰므로, raw/가 남아 있으면 끊긴 곳부터 이어서 받습니다(새 환경에는 raw/가 없어 모두 다시 받음). (받은 수, 없는 수, 마지막 HTTP 코드)를 돌려줍니다."""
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
            break                                       # 5xx나 연결 끊김: 여기에서 중단. 다음 실행에서 다시 받음(raw/가 남아 있으면 나머지만)
    return done, miss, st


def main():
    force = "--force" in sys.argv
    k = key()
    DATA.mkdir(exist_ok=True)
    wk = read_json(DATA / "week.json", {})
    have, probe = wk.get("week"), wk.get("probe")
    if not probe:                                       # 처음 실행: 지역 목록에서 질문 하나를 골라 측정 주를 확인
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
    st, body, _ = get(f"/regions?language={LANG}", k)   # 새 주: 지역 목록부터 받음(1건)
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
        sys.exit(FAILED)                                # 일부를 받지 못함: 지난주 데이터로 만든 화면을 유지
    build(raw, live)
    st_ok = write_status(True, st, asked, done, miss)
    (DATA / "week.json").write_text(json.dumps({"week": live, "probe": probe, "readAt": st_ok["at"], "asked": asked, "received": done}), encoding="utf-8")
    print(f"week {live} stored in data/")


if __name__ == "__main__":
    main()
