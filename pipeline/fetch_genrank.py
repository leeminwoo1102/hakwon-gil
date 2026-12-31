#!/usr/bin/env python3
"""GenRank.com API에서 이번 주 지역별 질문의 AI 답변을 받아 저장합니다(서버에서만 실행).

키: 환경 변수 GENRANK_API_KEY에서만 읽습니다(로컬은 .env, CI는 저장소 Secret). 저장소, 화면, 브라우저에는 키가 없습니다.
사용하는 경로:  GET /api/v2/regions?language=ko
             GET /api/v2/questions/{leaf}--{region}/results?language=ko     (학원 과목 5개 × 공개 지역 = 질문 175개)
응답은 질문마다 raw/q/에 파일 하나로 저장합니다(git에는 올리지 않습니다). 화면에 필요한 항목은 build_snapshot.py에서 추립니다.
요청 한도: 분당 30건을 넘지 않도록 2.3초 간격으로 호출합니다. 429를 받으면 Retry-After만큼 기다리고, 하루 한도(QUOTA_EXCEEDED)에 닿으면 멈춥니다.
응답을 다 받지 못하면 work/status.json에 받은 건수와 HTTP 코드를 기록하고 종료 코드 2로 끝냅니다. 이 내용은 모든 화면 위에 안내됩니다.
새 측정 결과가 나왔을 때만 다시 받는 주간 갱신은 weekly.py에 있습니다.
"""
import json, os, sys, time, pathlib, urllib.request, urllib.error

_ALT = os.environ.get("GENRANK_API_BASE", "")
# 점검(tests/weekly_check.py)에서는 가짜 API를 사용. 키가 GenRank.com 밖으로 나가지 않도록 로컬 주소일 때만 허용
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
    """화면에서 사용하는 API 상태를 기록합니다. 실패하면 마지막으로 모두 받은 기록(at, asked, received)은 유지하고 tried에 이번 시도를 적습니다."""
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
