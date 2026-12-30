# 학원 가는 길

AI가 추천한 학원까지, 아이가 몇 걸음 돌아가면 덜 위험한지 찾아 주는 웹 서비스. 초등 저학년 아이의 학원을 알아보는 부모가 AI에게 “일산 미술학원 추천해 줘”라고 물은 뒤 상담 전화를 걸기 전에, 그리고 주말에 아이와 그 길을 걸을 때 연다. 학원 이름은 GenRank.com API로 받은 이번 주 AI 6곳의 답에서, 길의 위험은 전국 50m 보행 위험 격자(GROV, 만든 사람의 연구)에서 온다.

[서비스](https://leeminwoo1102.github.io/hakwon-gil/) · [시연 영상 29초](https://youtu.be/900wDhfNBiU) · [가져다 쓰기](docs/reuse.md)

![실제 휴대폰 화면(390×844) 다섯: 먼저 묻는 첫 화면, 1번을 고른 때, 돌아가는 길을 누른 때, AI 답 표와 출처 줄, 학교 화면](docs/phone.jpg)

## 다른 점

- 첫 화면이 길 하나다. 정문에서 학원까지를 길바닥 그림으로 펴고 어느 길이 덜 위험한지 먼저 묻는다. 화면을 내리면 아이가 걷는다. 위험 구간에서 글판이 빨개진다.
- 답을 걸음 수로 준다. 갈림목에서 ‘돌아가는 길’을 누르면 “스무 걸음 돌아가면 위험 구간 103m → 0m, 신호 없는 횡단보도 2번 → 0번”. 길 4,581개마다 같은 그림과 한 줄이 있다.
- AI에게 받은 답을 통째로 붙여 넣으면 그 답의 학원을 아이 학교에서 걷는 길로 다시 줄 세운다. 실제로 걸을 때는 위험 구간 30m 앞에서 휴대폰이 진동하고 “30미터 앞부터 사고 위험 구간입니다”라고 말한다. 같은 길을 GROV-3D 지도에서 따라 걷는다.

## 실행 방법

```bash
pip install -r requirements.txt && cp .env.example .env   # .env 의 GENRANK_API_KEY= 뒤에 키
python pipeline/weekly.py    # 새 주면 API를 읽고 계산해 work/*.json 에 저장
SITE_URL=http://localhost:8000 python site/render.py && python view3d/assemble.py   # 화면 → dist/ (키 없이 됨)
python -m http.server -d dist 8000    # localhost:8000 에서 연다
```

## 쓴 GenRank.com API 경로

| 경로 | 화면에 보이는 것 |
|---|---|
| `GET /api/v2/regions?language=ko` | 지역 56곳과 물은 말 175개의 목록 (`/r/`, `/q/`) |
| `GET /api/v2/questions/{leaf}--{region}/results?language=ko` | 학원 이름과 ‘AI 6곳 중 N곳이 부름’(`entities`), ‘4주 중 N주’(`cells_4w`), 답 글에서 센 낱말(`response_text`), 자료 옆 측정 주(`week_start`) |

읽는 곳은 `pipeline/fetch_genrank.py` 하나다. 키는 환경 변수 `GENRANK_API_KEY`(저장소 Secret)에서만 읽는다. 응답은 `work/*.json`에 저장해 두고 쓰고, 새 주 측정이 나왔을 때만 다시 읽는다. `.github/workflows/site.yml`의 `cron: "10 1 * * *"`이 날마다 `pipeline/weekly.py`를 돌린다:

```python
live, st = live_week(key, probe)     # 질문 1건으로 최신 측정 주 확인
if live == have and not force:
    sys.exit(SAME_WEEK)     # 같은 주면 다시 읽지 않음. 새 주면 175건을 다시 읽고 배포
```

예약 실행이 실제로 남긴 기록(한국 시간):

```
12월 27일 16:04  stored week 2026-12-20 · live week 2026-12-27 → new week, but it is Sunday (100 calls a day) — reading tomorrow
12월 28일 16:58  stored week 2026-12-20 · live week 2026-12-27 → week 2026-12-27 stored in work/
```

## 자료 옆의 GenRank.com 링크

GenRank.com에서 온 자료가 나오는 덩어리마다 바로 그 자리에 출처 줄을 단다: 측정 주와, 그 자료가 나온 GenRank.com 페이지(질문 `/q/…`, 브랜드 `/e/…`, 카테고리 `/c/…`, 지역 `/r/…`) 링크. `site/templates/_m.html`:

```html
<p class="src">출처: <a href="{{ GR }}" rel="noopener">GenRank.com</a> · {{ weekLabel }} 측정 · {{ links }}</p>
{{ label }} <a href="{{ GR }}{{ path }}" rel="noopener">genrank.com/ko-kr{{ path|urldecode }}</a>
```

첫 화면에 9곳. 화면마다 그 자료가 나온 바로 그 페이지로 가는지 `tests/source_check.py`가 본다(32가지).

## 데이터에서 찾은 것 (2026-12-27 주 측정)

- AI 여러 곳이 함께 부른 학원일수록 문 앞이 위험하다. 문 앞 75m에 사고 위험 상위 3% 칸이 있는 학원: 1곳 41.0% → 2곳 50.4% → 3곳 53.1% → 4곳 이상 59.6%, 같은 지역·종목의 학원 전체 129,176곳은 40.6% (추세 z = 4.52, 지난 주 3.78, `pipeline/facts.py`).
- AI 6곳의 학원 추천 답 1,049편에 횡단보도·신호등·보호구역·스쿨존을 말한 답은 2편이다(지난 주 0편). 셔틀·차량은 292편, ‘동선’은 117편. 길이 안전한지를 말한 31편 중 20편이 Gemini 3.5 Flash-Lite 한 곳의 답이다 (`pipeline/said.py`).
- 걷는 길 4,581개 중 2,970개(64.8%)가 사고 위험 상위 3% 구간을 지난다. 그 절반(1,479개)은 예순 걸음(30m, 중앙값) 돌아가면 위험 구간이 85m 줄어든다 (`pipeline/routes.py`의 `worth()`).
- 지난 주에 불린 학원 2,299곳 중 이번 주에도 불린 곳은 1,197곳(52.1%)이다. AI마다 지난 주 이름을 다시 부른 비율: Gemini 3.5 Flash-Lite 34.7% ~ Naver AI Tab 60.2% (`pipeline/history.py`).

## 화면 규칙

스쿨존의 길바닥에서 가져왔다: 아스팔트, 흰 칠, 노란 글자, 붉은 미끄럼방지 포장. 빨강은 위험 상위 3% 구간에만 쓴다. 그라데이션, 그림자, 유리, 둥근 상자, 한쪽 색 띠 카드, 이모지는 그려진 요소 4,701개의 계산된 스타일로 세어 0이다. `site/assets/style.css`에서 옮긴 줄(선언 일부):

```css
:root{--road:#26282c;--pave:#d4d6d8;--paint:#f4f4f0;--sign:#ffd400;--hot:#de2016;--warm:#ff8b00;--s1:4px;--s2:8px;--s3:12px;--s4:16px;--s5:24px;--s6:48px;--tap:44px}
body{font:400 17px/1.7 "Gothic A1","Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif;word-break:keep-all}
@media (min-width:720px){.hero{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,380px)}.lead{position:sticky;top:var(--s5)}}
```

390×844 휴대폰에 띄워 잰 첫 화면(맨 위 그림 ①, `tests/mobile_check.py`, y는 위에서 px):

```
y  76  한 줄 설명 22px·900
y 189  학교 입력 칸 240×52, 그 옆 ‘내 위치’ 81×52
y 377  길 그림 358×1082: 길바닥 글자 34px·900(y 381), 번호 표지 84×46 둘(y 682), 첫 붉은 구간(y 741)
y 764  아래에 붙은 글판 390×80과 ‘미리 걷기’ 95×44
```

![폭 320, 768, 1280에서 연 첫 화면: 320은 한 열, 768과 1280은 두 열](docs/widths.jpg)

720px부터 두 열이다. 390·360·320px 화면 24개에서 가로 넘침 0, 누르는 곳 44px 이상, Lighthouse 휴대폰 성능 98~99·접근성 100. 어기면 배포하지 않는다(`docs/mobile-report.md`).

## 주소

정적 HTML 3,689쪽. 주소마다 한 장을 만들고 제목, 설명, 공유 그림을 따로 단다. `site/render.py`(인자 줄임):

```python
emit(f"/e/{p['slug']}/", "place.html", M.place(p, best), …)        # 브랜드(학원) 2,210쪽
emit(f"/q/{q['slug']}/", "question.html", M.question(q, rl, len(named), f), …)   # 질문 175쪽
emit(f"/c/{lr['leaf']}/", "category.html", M.category(lr), …)       # 카테고리(종목) 5쪽
    title, desc, og_lines = meta     # emit() 안: page_meta.py 가 쪽마다 따로 만든 제목, 설명, 공유 그림 글
    og = hashlib.sha1(path.encode()).hexdigest()[:12]     # 쪽마다 다른 공유 그림 /og/{og}.png
```

쪽마다의 실제 제목: 브랜드 `/e/칸타빌레-성인피아노학원-cheonan/` ‘칸타빌레 성인피아노학원 가는 길 - 충남 천안 음악학원’ · 질문 `/q/services-education-music--cheonan/` ‘“천안 피아노학원 추천해 줘” AI가 부른 음악학원 17곳의 가는 길’ · 카테고리 `/c/services-education-music/` ‘AI가 부른 음악학원 140곳의 문 앞 보행 위험’. 겹치는 제목·설명은 0쪽(`site/pages-report.md`).

## 안 될 때 화면에 나오는 말

`site/assets/app.js` 맨 위의 말(`HG.NOTE`)과 그 말을 화면에 쓰는 `HG.told`:

```js
var NOTE = HG.NOTE = {
  slow: '학교 목록이 평소보다 느립니다. 조금만 기다려 주세요…',   /* 느린 응답: 3.5초 뒤 */
  none: function (q, wa) { return '“' + q + '”' + wa + ' 맞는 초등학교나 학원이 없습니다. ‘○○초’처럼 이름 앞부분만 넣어 보세요.'; },   /* 빈 결과 */
  …
  var slow = setTimeout(function () { box.textContent = words.slow; }, slowMs || 3500);
    box.innerHTML = words.fail + '<button type="button" class="btn" id="' + id + '">다시 시도</button>' + (words.tail || '');
```

API 오류는 모든 화면 위에(`site/templates/base.html`, 일부 줄임):

```html
{% if not status.ok %}<p class="notice" role="status">… GenRank.com API를 다시 읽지 못했습니다(물은 {{ status.tried.asked }}건 중 {{ status.tried.received }}건 받음, 마지막 응답 HTTP {{ status.tried.http }}). …</p>{% endif %}
```

`tests/find_check.py`(28가지)와 `tests/go_check.py`(34가지)가 이 일들을 일부러 만들어 나온 말을 견준다. 전부: [docs/details.md](docs/details.md#안-될-때-화면에-나오는-말).

## 지도

첫 화면(넓은 화면은 학교 입력 칸 아래, 휴대폰은 길바닥 그림 아래)과 학교 화면 맨 위에 그 길의 실제 지도가 있다. 답을 고르면 위험 격자(상위 3% · 7%)가 땅에서 솟고, 길바닥 그림의 아이를 따라 지도의 점이 같이 걷는다. 학교 화면에서는 학원을 누르면 그 길이 굵어지고 목록의 그 줄로 간다. 바탕은 OpenFreeMap 벡터 타일에 이 사이트의 색(아스팔트 · 보도 · 표지판 노랑)을 입힌 것이고, 지도를 그리는 MapLibre GL JS는 저장소에 두지 않고 만들 때 받아 같이 싣는다(`site/render.py`의 `vendor_map`, sha512 고정). 지도를 받지 못하면 그 자리에 그렇게 알리고 길바닥 그림과 표는 그대로다.

![넓은 화면의 첫 화면: 번호를 고르면 지도에서 위험 격자가 솟고, 화면을 내리면 길바닥 그림의 아이와 지도의 점이 같이 걷는다](docs/map.gif)

바탕 스타일만 따로 꺼낸 파일: [docs/asphalt-style.json](docs/asphalt-style.json) (MapLibre 스타일 문서, `tools/map_style.py`가 `style()`에서 꺼낸다).

## 자료와 도구

AI 답: GenRank.com API. 학원 위치: 소상공인시장진흥공단 상가(상권)정보. 걷는 길: OpenStreetMap 보행로(ODbL). 바탕 지도: OpenFreeMap(© OpenStreetMap contributors). 학교 정문: 행정안전부 위치정보요약DB. 위험 등급은 GROV 모델의 추정이고 실제 사고 건수가 아니다. GenRank.com은 여기 나온 어떤 학원도 추천하거나 보증하지 않는다.

GenRank.com 공모전 2027 개발 트랙 출품작. 기획, GROV 모델과 GROV-3D 엔진, 원자료 수집·검증은 이민우. AI 도구 Claude(Anthropic)를 서비스(코드와 문구)와 시연 영상 제작에 썼고, 요구 사항을 정하고 결과를 검수한 것은 사람이다. 글꼴 Gothic A1(SIL OFL 1.1). 써 보는 순서와 한계: [docs/details.md](docs/details.md). 코드는 MIT, 가져다 쓸 부분: [docs/reuse.md](docs/reuse.md).

![실제 휴대폰 화면을 찍어 이은 것: 1번을 고르면 붉은 포장이 깔리고, 화면을 내리면 아이가 걷는다](docs/demo.gif)

In English, for developers: [docs/en.md](docs/en.md). 가져다 썼거나 쓸모가 있었다면 ★ 하나가 다음 사람이 이 저장소를 찾는 데 도움이 된다.
