#!/usr/bin/env python3
"""배포한 주소를 검색엔진에 알립니다. IndexNow(Naver, Bing 등이 함께 지원하는 공개 규약)를 사용합니다.

  python tools/indexnow.py https://leeminwoo1102.github.io/hakwon-gil            (배포 작업의 마지막 단계)
  python tools/indexnow.py https://leeminwoo1102.github.io/hakwon-gil --dry       (보낼 내용만 확인)

계정이나 비밀 키가 필요 없습니다. 사이트에 올린 확인용 파일(/{열쇠}.txt, site/render.py에서 생성)을 검색엔진이 열어 이 사이트에서 보낸 요청인지 확인합니다.
확인용 열쇠는 공개 값이며(site/indexnow.key), GenRank.com API 키와는 관계가 없습니다.
배포된 sitemap.xml의 모든 주소를 한 번에 보냅니다. 새 측정 결과로 화면이 바뀐 배포 다음에만 실행합니다(.github/workflows/site.yml).
검색엔진이 받지 않아도 배포는 실패로 처리하지 않습니다(종료 코드는 항상 0)."""
import json, pathlib, re, sys, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
ENDPOINTS = ["https://searchadvisor.naver.com/indexnow", "https://www.bing.com/indexnow", "https://api.indexnow.org/indexnow"]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    site = (args[0] if args else "https://leeminwoo1102.github.io/hakwon-gil").rstrip("/")
    key = (ROOT / "site/indexnow.key").read_text().strip()
    host = urllib.parse.urlsplit(site).netloc
    try:
        with urllib.request.urlopen(site + "/sitemap.xml", timeout=30) as r:
            urls = re.findall(r"<loc>([^<]+)</loc>", r.read().decode("utf-8"))
        with urllib.request.urlopen(f"{site}/{key}.txt", timeout=30) as r:
            served = r.read().decode("utf-8").strip() == key
    except Exception as e:
        print(f"indexnow: 배포된 sitemap.xml이나 확인용 파일을 받지 못해 전송하지 않았습니다 ({e})"); return 0
    if not served:
        print("indexnow: 배포된 확인용 파일의 내용이 달라 전송하지 않았습니다"); return 0
    body = {"host": host, "key": key, "keyLocation": f"{site}/{key}.txt", "urlList": urls[:10000]}
    print(f"indexnow: 주소 {len(urls):,}개 · 확인용 파일 {body['keyLocation']}")
    if "--dry" in sys.argv:
        return 0
    for ep in ENDPOINTS:
        req = urllib.request.Request(ep, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": "hakwon-gil-indexnow"})
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                print(f"  {ep} → HTTP {r.status}")
        except urllib.error.HTTPError as e:
            print(f"  {ep} → HTTP {e.code}")
        except Exception as e:
            print(f"  {ep} → 전송 실패 ({type(e).__name__})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
