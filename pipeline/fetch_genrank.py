#!/usr/bin/env python3
"""Fetch this week's regional AI answers from the GenRank.com API (server side only).

Reads GENRANK_API_KEY from the environment (.env locally, a repository secret in CI).
Writes one JSON per question into raw/q/ (git-ignored: raw API responses are never committed).
Paths used:  GET /api/v2/regions   GET /api/v2/questions/{slug}/results
"""
import json, os, sys, time, pathlib, urllib.request, urllib.error

BASE = "https://www.genrank.com/api/v2"
LEAVES = [
    "services-education-english",
    "services-education-math",
    "services-education-art",
    "services-education-music",
    "services-fitness-martial-arts",
]
ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = pathlib.Path(os.environ.get("GENRANK_RAW") or ROOT / "raw")   # set GENRANK_RAW to keep each week apart
MIN_GAP = 2.3  # seconds between calls: stays under 30 requests a minute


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


def main():
    k = key()
    budget = float(sys.argv[1]) if len(sys.argv) > 1 else 1e9  # seconds this run may take
    t0 = time.time()
    (RAW / "q").mkdir(parents=True, exist_ok=True)
    st, body, _ = get("/regions?language=ko", k)
    if st != 200:
        (ROOT / "work").mkdir(exist_ok=True)
        (ROOT / "work/status.json").write_text(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                                            "asked": 0, "received": 0, "notFound": 0, "ok": False, "lastHttp": st}))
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
    status = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "asked": len(todo), "received": done,
              "notFound": miss, "ok": done + miss >= len(todo), "lastHttp": st}
    (ROOT / "work").mkdir(exist_ok=True)
    (ROOT / "work/status.json").write_text(json.dumps(status))
    if done + miss < len(todo):
        sys.exit(2)   # incomplete week: do not build from it


if __name__ == "__main__":
    main()
