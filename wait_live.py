#!/usr/bin/env python3
"""배포 후 점검: 새 버전이 실제 주소에 보일 때까지 기다린 뒤 첫 화면을 확인합니다.

  python wait_live.py https://이름.github.io/저장소/ <버전>       (워크플로의 배포 작업 마지막 단계. 버전은 github.run_id)

기다리는 이유: GitHub Pages는 배포가 끝난 직후 몇 초에서 몇 분 동안 이전 파일을 돌려줄 수 있습니다(캐시, 최대 10분).
그 사이에 주소 목록을 받아 점검하면 이전 목록으로 새 버전을 확인하게 됩니다. 「학원 가는 길」의 2026-12-28 예약 실행이 이 때문에 실패했습니다.
새 주를 배포한 지 5초 뒤에 이전 sitemap.xml을 받아, 이번 주에 없어진 주소 2개에서 404가 발생했습니다.
그래서 화면을 만들 때 dist/build.txt에 버전을 기록하고, 그 버전이 실제 주소에 보일 때까지 15초마다 다시 확인합니다(최대 15분).
"""
import sys, time, urllib.error, urllib.request

EVERY, LIMIT = 15, 900


def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "wait-live"}), timeout=30) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception:
        return 0, ""


def main(site, build, every=EVERY, limit=LIMIT):
    site = site.rstrip("/")
    t0 = time.time()
    while True:
        st, body = get(site + "/build.txt")
        if st == 200 and body.strip() == build:
            break
        if time.time() - t0 >= limit:
            print(f"FAIL build {build} is not live after {limit}s — build.txt HTTP {st}, shows “{body.strip()[:40]}”")
            return 1
        time.sleep(every)
    print(f"build {build} is live after {round(time.time() - t0)}s")
    st, page = get(site + "/")
    bad = [w for w, ok in (("HTTP 200", st == 200), ("출처: GenRank.com", "GenRank.com" in page and "출처" in page), ("측정 주", "주 측정" in page)) if not ok]
    print("first page:", "ok" if not bad else "missing " + ", ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
