#!/usr/bin/env python3
"""배포 뒤 점검: 방금 올린 판이 실제 주소에 보일 때까지 기다린 다음, 첫 화면을 열어 본다.

  python wait_live.py https://이름.github.io/저장소/ <이번 판의 표시>       (워크플로의 배포 작업 마지막 단계. 표시는 github.run_id)

왜 기다리나: GitHub Pages 는 배포가 끝난 직후 몇 초~몇 분 동안 지난 판의 파일을 돌려줄 수 있다(앞단 캐시, 최대 10분).
그 사이에 주소 목록을 받아 점검하면 지난 판의 목록으로 새 판을 열게 된다. 「학원 가는 길」의 2026-12-28 예약 실행이 그렇게 멈췄다:
새 주를 배포한 5초 뒤 지난 판의 sitemap.xml 을 받아, 이번 주에 없어진 주소 2개에서 404 를 받았다.
그래서 화면을 만들 때 dist/build.txt 에 표시를 적어 두고, 그 표시가 실제 주소에 보일 때까지 15초마다 다시 받는다(최대 15분).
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
