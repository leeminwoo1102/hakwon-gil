#!/usr/bin/env python3
"""화면 만들기의 가장 작은 본보기: data/ 의 값으로 dist/index.html 한 장을 만든다. 내 화면 만들기로 바꿔 쓴다.

지킬 것만 담았다:
  - GenRank.com 자료 옆에 측정 주와 “출처: GenRank.com” 링크
  - 다 못 읽은 주(data/status.json 의 ok 가 false)에는 화면 위에 알림 — 지난 주 데이터를 보여 주고 있다는 것
  - dist/build.txt 에 이번 판의 표시(BUILD_ID) — 배포 뒤 wait_live.py 가 이 표시가 실제 주소에 보일 때까지 기다린다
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
    notice = (f'<p role="status"><b>GenRank.com API를 다시 읽지 못했습니다</b>(물은 {t.get("asked", 0)}건 중 {t.get("received", 0)}건 받음, 마지막 응답 HTTP {t.get("http", 0)}). '
              f'아래는 {html.escape(week.get("week", "지난"))} 주 측정분입니다.</p>')
rows = "".join(f'<li><a href="https://www.genrank.com/ko-kr/q/{html.escape(r["slug"])}" rel="noopener">{html.escape(r["slug"])}</a>: AI가 부른 이름 {r["entities"]}곳</li>' for r in q["questions"])
(DIST / "index.html").write_text(f"""<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GenRank.com API 주간 갱신 본보기</title>
{notice}
<h1>이번 주 AI가 부른 이름</h1>
<ul>{rows}</ul>
<p>출처: <a href="https://www.genrank.com/ko-kr" rel="noopener">GenRank.com</a> · {html.escape(week.get("week", "?"))} 주 측정 · 센 값은 이 사이트의 계산</p>
</html>""", encoding="utf-8")
(DIST / "build.txt").write_text(os.environ.get("BUILD_ID", "local"), encoding="utf-8")
print(f"dist/index.html · {len(q['questions'])} questions · week {week.get('week')} · build {os.environ.get('BUILD_ID', 'local')}")
