# 학원 가는 길

데려다줄 수 없어도 안심하고 보낼 수 있는 길. AI가 추천한 학원까지 최단경로와 안전경로를 비교해, 우리 아이가 사고 위험을 피해 걸어갈 길을 찾아 주는 웹 서비스입니다. 휴대폰을 들고 제자리에서 걸으면 동네 모형 속 아이가 그 길을 먼저 걷고, 신호 없는 횡단보도에서는 휴대폰을 좌우로 돌려 살펴야 건너갑니다.

초등 저학년을 둔 맞벌이 부모가 AI에게 “일산 미술학원 추천해 줘”라고 물은 뒤 상담 전화를 걸기 전에, 그리고 아이를 처음 혼자 보내기 전에 씁니다. 초등학생 보행 사고는 학원 가는 오후 4~6시에 가장 많고, 사고를 당한 어린이의 87%는 보호구역 밖에 있었습니다. 학원 이름은 GenRank.com API로 받은 이번 주 AI 6곳의 답에서, 길의 위험은 전국 50m 보행 위험 격자(GROV, 만든 사람의 연구)에서 가져옵니다.

[서비스 열기](https://leeminwoo1102.github.io/hakwon-gil/) · [시연 영상 29초](https://youtu.be/900wDhfNBiU) · [가져다 쓰기](docs/reuse.md) · [English](docs/en.md)

![넓은 화면의 첫 화면: 1번을 고르면 최단경로의 위험 구간이 붉게 깔리고, 화면을 내리면 아이가 걷는다](docs/map.gif)

![휴대폰 화면(390×844) 다섯: ① 먼저 묻는 첫 화면, ② 1번을 고른 뒤의 답, ③ 집에서 먼저 걸어 보기, ④ 왜 안전경로인가, ⑤ AI 답 표와 출처 줄](docs/phone.jpg)

## 다른 점

- 첫 화면에 학원 가는 길 하나를 펼쳐 놓고, 431m와 441m 가운데 어느 길로 보낼지 먼저 묻습니다. 고르면 최단경로의 사고 위험 구간이 붉게 드러납니다. 화면을 내리면 아이가 걷고, 넓은 화면에서는 동네 건물이 모형으로 서고 지도가 아이를 따라갑니다.
- 답은 한 줄입니다. “10m만 더 걸으면 위험 구간 103m → 0m, 신호 없는 횡단보도 2번 → 0번”. 길 4,581개마다 같은 그림과 한 줄, ‘집에서 먼저 걸어 보기’(움직임 센서와 방향 센서)가 있습니다.
- AI에게 받은 답을 통째로 붙여 넣으면 답에 나온 학원을 아이 학교에서 걷는 길의 위험 구간이 짧은 순서로 다시 보여 줍니다. 실제로 걸을 때는 위험 구간 30m 앞에서 휴대폰이 진동하고 “30미터 앞부터 사고 위험 구간입니다”라고 말합니다.

## 실행 방법

```bash
pip install -r requirements.txt && cp .env.example .env  # .env 의 GENRANK_API_KEY= 뒤에 키
python pipeline/weekly.py  # 새 주면 API를 읽고 계산해 work/*.json 에 저장
SITE_URL=http://localhost:8000 python site/render.py && python view3d/assemble.py  # 화면 → dist/ (키 없이 됨)
python -m http.server -d dist 8000  # localhost:8000 에서 연다
```

## 쓴 GenRank.com API 경로

| 경로 | 화면에 보이는 것 |
|---|---|
| `GET /api/v2/regions?language=ko` | 지역 56곳과 질문 175개의 목록 (`/r/`, `/q/`) |
| `GET /api/v2/questions/{leaf}--{region}/results?language=ko` | 학원 이름과 ‘AI 6곳 중 N곳이 추천’(`entities`), ‘4주 중 N주’(`cells_4w`), 답 글에서 센 낱말(`response_text`), 자료 옆 측정 주(`week_start`) |

읽는 곳은 `pipeline/fetch_genrank.py` 하나입니다. 키는 환경 변수 `GENRANK_API_KEY`(저장소 Secret)에서만 읽습니다. 응답은 `work/*.json`에 저장해 두고, `.github/workflows/site.yml`의 `cron: "10 1 * * *"`이 날마다 확인해 새 주 측정이 나왔을 때만 다시 읽습니다.

## 주소

정적 HTML 3,689쪽입니다. 주소마다 제목, 설명, 공유 그림을 따로 답니다. `site/render.py` 맨 위의 표:

```python
PAGES = {  # (주소, 틀, 그 쪽만의 제목 · 설명 · 공유 그림 글: page_meta.py)
    "학원": ("/e/{}/", "place.html", M.place),  # 브랜드 2,210쪽
    "질문": ("/q/{}/", "question.html", M.question),  # 175쪽
    "종목": ("/c/{}/", "category.html", M.category),  # 카테고리 5쪽
    …}
title, desc, _ = meta  # 쪽마다 다른 제목과 설명, 공유 그림 /og/{og_id}.png
```

실제 제목:

- 질문 [“일산 미술학원 추천해 줘” AI가 추천한 미술학원 11곳의 가는 길](https://leeminwoo1102.github.io/hakwon-gil/q/services-education-art--gg-ilsan/)
- 브랜드 [후곡씨앤씨미술학원 가는 길 - 경기 일산 미술학원](https://leeminwoo1102.github.io/hakwon-gil/e/후곡씨앤씨미술학원-gg-ilsan/)
- 카테고리 [AI가 추천한 미술학원 536곳의 문 앞 보행 위험](https://leeminwoo1102.github.io/hakwon-gil/c/services-education-art/)

겹치는 제목·설명은 0쪽입니다(`site/pages-report.md`).

## 화면 규칙

학교 앞 길바닥에서 가져왔습니다. 아스팔트에는 길과 데이터를, 보도에는 읽고 누르는 것을 놓습니다. 빨강은 사고 위험 구간과 오류 알림에만 씁니다. 그라데이션, 그림자, 유리, 둥근 상자, 한쪽 색 띠 카드, 이모지는 없습니다(화면 22개에서 세어 0개). `site/assets/style.css`에서 옮긴 줄:

```css
:root{--road:#26282c;--pave:#d4d6d8;--paint:#f4f4f0;--sign:#ffd400;--hot:#de2016;--warm:#ff8b00;--s1:4px;--s2:8px;--s3:12px;--s4:16px;--s5:24px;--s6:48px;--tap:44px}
body{font:400 17px/1.7 "Gothic A1",…,sans-serif;word-break:keep-all;…}
@media (min-width:720px){.hero{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,380px)}.lead{position:sticky;top:var(--s5)}}
```

390×844 휴대폰에 띄워 잰 첫 화면(그림 ①, `tests/mobile_check.py`):

```
y   0  노란 머리띠 390×60
y  76  “데려다줄 수 없어도 안심하고 보낼 수 있는 길” 34px·900, 흰 칠
y 294  노란 표지판 위 학교 입력 칸 240×52, ‘내 위치’ 81×52
y 492  길 그림 358×1082: “어느 길로 보낼까요?” 34px·900(y 496), 1번·2번 표지 84×57(y 791), 첫 붉은 구간(y 856)
y 764  아래에 붙은 안내판 390×80과 ‘미리 걷기’ 95×44
```

720px부터 두 열입니다. 1440×900에서는 왼쪽 940px이 붙어 있는 모형 지도, 오른쪽 500px이 길바닥 그림입니다. 390·360·320px 화면 33개에서 가로 넘침 0, 누르는 곳 44px 이상, Lighthouse 휴대폰 성능 97~99·접근성 100입니다(`docs/mobile-report.md`).

![폭 320, 768, 1280에서 연 첫 화면](docs/widths.jpg)

## 데이터에서 찾은 것 (2026-12-27 주 측정)

- AI 6곳의 학원 추천 답 1,049편 가운데 횡단보도·신호등·보호구역을 말한 답은 2편입니다(지난주 0편, `pipeline/said.py`).
- 그 학원까지 최단경로 4,581개 중 2,970개(64.8%)가 사고 위험 상위 3% 구간을 지납니다. 그 절반(1,479개)은 30m(중앙값)만 더 걸으면 위험 구간이 85m 줄어듭니다(`pipeline/routes.py`).
- 학교 둘 중 하나는 학원 가는 길의 절반 이상이 위험한 한 칸(50m)을 함께 지납니다(길이 4개 이상인 374곳 중 203곳, `pipeline/spots.py`).
- AI 여러 곳이 함께 추천한 학원일수록 문 앞이 위험합니다. 문 앞 75m 안에 위험 상위 3% 칸이 있는 비율이 AI 1곳 추천은 41.0%, 4곳 이상은 59.6%, 같은 지역·종목의 학원 전체 129,176곳은 40.6%입니다(추세 z = 4.52, `pipeline/facts.py`).

## 새 주 측정이 나오면

`pipeline/weekly.py`의 `main()`과 예약 실행 기록:

```python
live, st = live_week(key, probe)  # 질문 1건으로 측정 주 확인
if live == have and not force:
    sys.exit(same_week(st))  # 같은 주: 저장한 응답을 계속 쓴다
read_new_week(live)  # 새 주: 175건을 다시 받아 work/*.json 을 바꾼다
```

```
12월 28일 16:58  stored week 2026-12-20 · live week 2026-12-27 → week 2026-12-27 stored in work/
```

## 자료 옆의 GenRank.com 링크

GenRank.com에서 온 자료마다 바로 아래에 출처 줄이 있습니다. 측정 주와 그 자료가 나온 GenRank.com 페이지(질문 `/q/…`, 브랜드 `/e/…`, 카테고리 `/c/…`, 지역 `/r/…`) 링크를 적습니다. `site/templates/_m.html`:

```html
<p class="src">출처: <a href="{{ GR }}" rel="noopener">GenRank.com</a> · {{ weekLabel }} 측정 · {{ links }}</p>
{{ label }} <a href="{{ GR }}{{ path }}" rel="noopener">genrank.com/ko-kr{{ path|urldecode }}</a>
```

링크가 그 자료의 페이지로 가는지 `tests/source_check.py`가 확인합니다(33가지).

## 안 될 때 화면에 나오는 말

`site/assets/app.js` 맨 위(`HG.NOTE`, `HG.told`):

```js
var slow = setTimeout(function () { box.textContent = words.slow; }, slowMs || 3500);
var NOTE = HG.NOTE = {
  slow: '학교 목록이 평소보다 느립니다. 조금만 기다려 주세요…',  /* 느린 응답: 3.5초 뒤 */
  fail: '학교 목록을 불러오지 못했습니다. 연결을 확인하고 ',  /* 받기 실패: 15초가 지나거나 끊기면, [다시 시도] 버튼과 함께 */
  none: function (q, wa) { return … ' 맞는 초등학교나 학원이 없습니다. ‘○○초’처럼 이름 앞부분만 넣어 보세요.'; },  /* 빈 결과 */
```

API 오류는 모든 화면 위에(`site/templates/base.html`):

```html
{% if not status.ok %}<p class="notice" role="status">… GenRank.com API를 다시 읽지 못했습니다(물은 {{ status.tried.asked }}건 중 {{ status.tried.received }}건 받음, 마지막 응답 HTTP {{ status.tried.http }}). …</p>{% endif %}
```

`tests/find_check.py`(28가지)와 `tests/go_check.py`(38가지)가 이런 일을 일부러 만들어 화면에 나온 말을 확인합니다. 전부는 [docs/details.md](docs/details.md#안-될-때-화면에-나오는-말)에 있습니다.

## 모형 지도와 넓은 화면

![넓은 화면(1440×900) 넷: 모형 지도와 길바닥 그림이 나란한 첫 화면, 위험 구간을 걷는 중, 이번 주 길 4,581개를 한 점에서 걷게 한 그림, 지역 56곳을 보도블록으로 깐 지도](docs/desk.jpg)

넓은 화면에서는 왼쪽에 그 동네의 모형이 서 있습니다. OpenFreeMap 벡터 타일의 건물 높이로 흰 건물을 세우고, 최단경로는 흰 띠, 안전경로는 노란 띠로 땅 위에 올렸습니다. 답을 고르면 위험 격자(상위 3%와 7%)가 바닥에 깔리고, 길바닥 그림의 아이가 걷는 만큼 카메라가 따라 걷습니다. 학교 화면에는 정문에서 나가는 길이 모두 서 있고, 지역 목록에서는 읽고 있는 줄의 동네로 지도가 옮겨 갑니다. 휴대폰에서는 길바닥 그림 아래에 같은 지도가 있습니다. 지도를 받지 못하면 그 자리에 알리고, 길바닥 그림과 표는 그대로 볼 수 있습니다.

지도를 그리는 MapLibre GL JS는 저장소에 두지 않고 화면을 만들 때 받아 같이 싣습니다(`site/render.py`의 `vendor_map`, sha512 고정). 모형 지도의 바탕만 따로 쓰려면 스타일 파일 [docs/asphalt-model-style.json](docs/asphalt-model-style.json) 하나를 가져가면 됩니다. OpenFreeMap 타일이 있는 곳이면 어디서나 이렇게 섭니다.

![같은 스타일 파일로 띄운 네 곳: 일산, 서울, 맨해튼, 파리](docs/model-style.jpg)

같은 길을 전국 3D 위험 지도 GROV-3D에서도 따라 걸을 수 있습니다([`/3d/`](https://leeminwoo1102.github.io/hakwon-gil/3d/)).

## 자료와 도구

첫 화면의 사고 통계는 도로교통공단(2014~2018년 초등학생 보행 사고 14,618건, 2018~2022년 어린이 보행 사상자 15,221명)과 현대해상 교통기후환경연구소(서울 초등학생 925명 설문)의 숫자를 기사에서 옮긴 것이고, 숫자 바로 아래에 기사 주소를 적었습니다. AI 답은 GenRank.com API, 학원 위치는 소상공인시장진흥공단 상가(상권)정보, 걷는 길은 OpenStreetMap 보행로(ODbL), 바탕 지도는 OpenFreeMap(© OpenStreetMap contributors), 학교 정문은 행정안전부 위치정보요약DB에서 가져왔습니다. 위험 등급은 GROV 모델의 추정이고 실제 사고 건수가 아닙니다. GenRank.com은 여기 나온 어떤 학원도 추천하거나 보증하지 않습니다.

GenRank.com 공모전 2027 개발 트랙 출품작입니다. 기획, GROV 모델과 GROV-3D 엔진, 원자료 수집·검증은 이민우가 했습니다. AI 도구 Claude(Anthropic)를 서비스(코드와 문구)와 시연 영상 제작에 썼고, 요구 사항을 정하고 결과를 검수한 것은 사람입니다. 글꼴은 Gothic A1(SIL OFL 1.1)입니다. 써 보는 순서와 한계는 [docs/details.md](docs/details.md), 코드(MIT)에서 가져다 쓸 부분은 [docs/reuse.md](docs/reuse.md)에 적었습니다.

쓸모가 있었다면 ★을 눌러 주세요. 다음 사람이 이 저장소를 찾기 쉬워집니다.
