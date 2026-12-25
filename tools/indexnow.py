#!/usr/bin/env python3
"""배포한 주소를 검색엔진에 알린다 — IndexNow (Naver · Bing 등이 함께 받는 공개 규약).

  python tools/indexnow.py https://leeminwoo1102.github.io/hakwon-gil            (배포 작업의 마지막 단계)
  python tools/indexnow.py https://leeminwoo1102.github.io/hakwon-gil --dry       (보낼 내용만 보기)

계정이나 비밀 키가 필요 없다: 사이트에 둔 열쇠 파일(/{열쇠}.txt, site/render.py 가 만든다)을 검색엔진이 열어 보고 이 사이트가 보낸 것임을 확인한다.
열쇠는 공개 값이고(site/indexnow.key), GenRank.com API 키와는 아무 상관이 없다.
배포된 sitemap.xml 의 주소를 모두 한 번에 보낸다. 새 주 측정으로 화면이 바뀐 배포 뒤에만 돈다(.github/workflows/site.yml).
검색엔진이 받지 않아도 배포는 실패로 치지 않는다 (종료 코드는 늘 0)."""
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
        print(f"indexnow: 배포된 sitemap.xml 이나 열쇠 파일을 읽지 못했습니다 ({e}) — 보내지 않음"); return 0
    if not served:
        print("indexnow: 배포된 열쇠 파일의 내용이 다릅니다 — 보내지 않음"); return 0
    body = {"host": host, "key": key, "keyLocation": f"{site}/{key}.txt", "urlList": urls[:10000]}
    print(f"indexnow: 주소 {len(urls):,}개 · 열쇠 파일 {body['keyLocation']}")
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
            print(f"  {ep} → 보내지 못함 ({type(e).__name__})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
