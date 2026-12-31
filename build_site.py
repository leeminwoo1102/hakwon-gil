#!/usr/bin/env python3
"""화면을 만드는 가장 간단한 예제: data/의 값으로 dist/index.html 한 페이지를 만듭니다. 필요한 화면으로 바꿔 사용하세요.

꼭 필요한 것만 넣었습니다.
  - GenRank.com 데이터 옆에 측정 주와 “출처: GenRank.com” 링크
  - 갱신에 실패한 주(data/status.json의 ok가 false)에는 지난주 데이터라는 안내를 화면 위에 표시
  - dist/build.txt에 버전(BUILD_ID) 기록: 배포한 뒤 wait_live.py가 이 버전이 실제 주소에 보일 때까지 기다림
"""
import html, json, os, pathlib

ROOT = pathlib.Path(__file__).resolve().parent
DIST = ROOT / "dist"
DIST.mkdir(exist_ok=True)
load = lambda name, default: json.loads((ROOT / "data" / name).read_text(encoding="utf-8")) if (ROOT / "data" / name).exists() else default
week, status, q = load("week.json", {}), load("status.json", {"ok": True}), load("questions.json", {"questions": []})
notice = ""
if not status.get("ok", True):
    t = status.get("tried") or {}
    notice = (f'<p role="status"><b>이번 주 측정 결과를 받지 못했습니다</b>({t.get("asked", 0)}건 중 {t.get("received", 0)}건 받음, 마지막 응답 HTTP {t.get("http", 0)}). '
              f'아래는 {html.escape(week.get("week", "지난"))} 주 측정 결과입니다.</p>')
rows = "".join(f'<li><a href="https://www.genrank.com/ko-kr/q/{html.escape(r["slug"])}" rel="noopener">{html.escape(r["slug"])}</a>: AI가 추천한 곳 {r["entities"]}개</li>' for r in q["questions"])
(DIST / "index.html").write_text(f"""<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GenRank.com API 주간 갱신 예제</title>
{notice}
<h1>이번 주 AI 추천 결과</h1>
<ul>{rows}</ul>
<p>출처: <a href="https://www.genrank.com/ko-kr" rel="noopener">GenRank.com</a> · {html.escape(week.get("week", "?"))} 주 측정 · 개수는 이 사이트에서 집계</p>
</html>""", encoding="utf-8")
(DIST / "build.txt").write_text(os.environ.get("BUILD_ID", "local"), encoding="utf-8")
print(f"dist/index.html · {len(q['questions'])} questions · week {week.get('week')} · build {os.environ.get('BUILD_ID', 'local')}")
