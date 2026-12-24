#!/usr/bin/env python3
"""GenRank.com API에서 이번 주 지역 질문의 AI 답을 받는다 (서버 쪽에서만 실행).

키: GENRANK_API_KEY 환경 변수에서만 읽는다 (내 컴퓨터는 .env, CI는 저장소 Secret). 저장소·화면·브라우저에는 없다.
쓰는 경로:  GET /api/v2/regions?language=ko
           GET /api/v2/questions/{leaf}--{region}/results?language=ko     (학원 5종목 × 공개 지역 = 질문 175개)
받은 응답은 raw/q/ 에 질문마다 한 파일로 둔다 (git 에 올리지 않는다). 화면에 필요한 것만 build_snapshot.py 가 추린다.
한도: 분당 30건 → 호출 사이 2.3초. 429 면 Retry-After 만큼 쉬고, 하루 한도(QUOTA_EXCEEDED)면 멈춘다.
다 못 받으면 work/status.json 에 받은 수와 HTTP 코드를 적고 종료 코드 2 — 화면 맨 위에 그대로 알린다.
새 주가 나왔을 때만 부르는 주간 갱신은 weekly.py.
"""
import json, os, sys, time, pathlib, urllib.request, urllib.error

_ALT = os.environ.get("GENRANK_API_BASE", "")
# 점검(tests/weekly_check.py)은 가짜 API를 쓴다. 이 컴퓨터 안의 주소일 때만 받는다 — 키가 GenRank.com 밖으로 나가지 않게
BASE = _ALT if _ALT.startswith("http://127.0.0.1:") else "https://www.genrank.com/api/v2"
LEAVES = [
    "services-education-english",
    "services-education-math",
    "services-education-art",
    "services-education-music",
    "services-fitness-martial-arts",
]
ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = pathlib.Path(os.environ.get("GENRANK_RAW") or ROOT / "raw")   # set GENRANK_RAW to keep each week apart
MIN_GAP = float(os.environ.get("GENRANK_MIN_GAP", "2.3"))  # seconds between calls: stays under 30 requests a minute


def key():
    k = os.environ.get("GENRANK_API_KEY")
    if not k:
        env = ROOT / ".env"
        if env.exists():
            for line in env.read_text(encoding="utf-8").splitlines():
                if line.startswith("GENRANK_API_KEY="):
                    k = line.split("=", 1)[1].strip()
    if not k:
        sys.exit("GENRANK_API_KEY is not set")
    return k


def get(path, k):
    req = urllib.request.Request(BASE + path, headers={"Authorization": "Bearer " + k, "User-Agent": "hakwon-gil/0.1"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.status, r.read(), dict(r.headers)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = int(e.headers.get("Retry-After", "20"))
                code = ""
                try:
                    code = json.loads(e.read()).get("code", "")
                except Exception:
                    pass
                if code == "QUOTA_EXCEEDED":
                    return 429, b"", dict(e.headers)
                time.sleep(min(wait + 1, 65))
                continue
            return e.code, e.read(), dict(e.headers)
        except Exception:
            time.sleep(5)
    return 0, b"", {}


def write_status(ok, http, asked, received, miss=0):
    """화면이 읽는 API 읽기 상태. 실패하면 마지막으로 다 읽은 기록(at, asked, received)은 두고 tried 에 이번 시도를 적는다."""
    p = ROOT / "work/status.json"
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    old = json.loads(p.read_text()) if p.exists() else {}
    if ok:
        st = {"ok": True, "at": now, "asked": asked, "received": received, "notFound": miss, "lastHttp": http, "tried": None}
    else:
        st = {"ok": False, "at": old.get("at", now), "asked": old.get("asked", 0), "received": old.get("received", 0),
              "notFound": old.get("notFound", 0), "lastHttp": http,
              "tried": {"at": now, "asked": asked, "received": received, "http": http}}
    (ROOT / "work").mkdir(exist_ok=True)
    p.write_text(json.dumps(st))
    return st


def main():
    k = key()
    budget = float(sys.argv[1]) if len(sys.argv) > 1 else 1e9  # seconds this run may take
    t0 = time.time()
    (RAW / "q").mkdir(parents=True, exist_ok=True)
    st, body, _ = get("/regions?language=ko", k)
    if st != 200:
        write_status(False, st, 0, 0)
        sys.exit(f"regions: HTTP {st}")
    (RAW / "regions.json").write_bytes(body)
    regions = json.loads(body)["regions"]
    todo = []
    for r in regions:
        have = {l["key"] for l in r["leaves"] if l.get("published")}
        for leaf in LEAVES:
            if leaf in have:
                todo.append(f"{leaf}--{r['slug']}")
    done = miss = 0
    log = {}
    lp = RAW / "fetch_log.json"
    if lp.exists():
        log = json.loads(lp.read_text())
    for slug in todo:
        out = RAW / "q" / f"{slug}.json"
        if out.exists() or log.get(slug) == 404:
            done += 1
            continue
        if time.time() - t0 > budget:
            break
        time.sleep(MIN_GAP)
        st, body, h = get(f"/questions/{slug}/results?language=ko", k)
        if st == 200:
            out.write_bytes(body)
            done += 1
        elif st == 429:
            print("quota exceeded; stop", h.get("X-Quota-Remaining"))
            break
        else:
            log[slug] = st
            miss += 1
        lp.write_text(json.dumps(log))
    print(f"todo={len(todo)} done={done} miss={miss} elapsed={time.time()-t0:.0f}s")
    write_status(done + miss >= len(todo), st, len(todo), done, miss)
    if done + miss < len(todo):
        sys.exit(2)   # incomplete week: do not build from it


if __name__ == "__main__":
    main()
