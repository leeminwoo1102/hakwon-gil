# 학원 가는 길

데려다줄 수 없어도 안심하고 보낼 수 있는 길. AI가 추천한 학원까지 최단경로와 안전경로를 비교해, 우리 아이가 사고 위험을 피해 걸어갈 길을 찾아 주는 웹 서비스입니다.

휴대폰이 아이의 눈이 됩니다. 신호등 없는 횡단보도에서 어른에게 보이던 차가, 휴대폰을 아이 눈높이까지 내리면 주차된 차에 가려 사라집니다. 같은 차가 어른에게는 7초 전부터, 키 122cm인 1학년에게는 1.2초 전에야 보입니다. 차가 보이는 순간 화면을 눌러 직접 재 볼 수 있습니다. 추천 학원까지 가는 길의 실제 횡단보도를 우리 아이 키에 맞춰 보여 줍니다. 지도 앱과 로드뷰에는 없는 모습입니다.

맞벌이 부모가 AI에게 “일산 미술학원 추천해 줘”라고 물어본 뒤 상담 전화를 걸기 전에, 그리고 초등학생 아이를 처음 혼자 보내기 전에 사용합니다. 초등학생 보행 사고는 학원에 가는 오후 4~6시에 가장 많습니다. 추천 학원은 GenRank.com API로 받은 이번 주 AI 서비스 6개의 답변에서, 경로는 학교 정문과 OpenStreetMap 보행로에서, 위험도는 전국 50m 보행 위험 격자(GROV, 제작자의 연구)에서 가져옵니다.

[서비스 열기](https://leeminwoo1102.github.io/hakwon-gil/) · [시연 영상 29초](https://youtu.be/900wDhfNBiU)

![어른 눈높이와 아이 눈높이에서 본 같은 횡단보도](docs/eye.gif)

![휴대폰 화면: ① 어느 길로 보낼지 묻는 화면, ② 1번을 고른 뒤, ③ 아이 눈높이, ④ 안전경로가 필요한 이유, ⑤ AI 답변 집계와 출처](docs/phone.jpg)

## 특징

- 추천 순위를 다시 보여 주는 서비스가 아닙니다. 첫 화면에서 학원까지 431m와 441m 두 경로를 보여 주고, 어느 길로 보낼지 묻습니다. 하나를 고르면 위험 구간이 붉게 표시됩니다. 화면을 내리면 아이가 걸어가고, 넓은 화면에서는 실제 동네의 3D 지도가 함께 움직입니다.
- 결과는 한 줄로 알려 줍니다. “10m만 더 걸으면 위험 구간 103m → 0m, 신호등 없는 횡단보도 2곳 → 0곳”. 경로 4,581개마다 이 한 줄과 그림이 있고, 제자리에서 걸으면 3D 지도 속 아이가 그 길을 걸어갑니다(동작·방향 센서).
- AI에게 받은 답변을 그대로 붙여넣으면, 답변에 나온 학원을 아이 학교에서 가는 길의 위험 구간이 짧은 순서로 정리해 줍니다.
- 위험 구간 로드뷰를 보고, 학원에 보낼 문의 글을 복사하고, 가족에게 공유하거나 인쇄할 수 있습니다. 실제로 걸을 때는 위험 구간 30m 전에 진동과 음성으로 알려 줍니다.
- AI 추천은 매주 바뀝니다. 학교를 저장해 두면 다음에 방문할 때 새로 추천된 학원부터 보여 줍니다.

## 실행 방법

```bash
pip install -r requirements.txt && cp .env.example .env  # .env의 GENRANK_API_KEY에 키 입력
python pipeline/weekly.py  # 새 측정 결과를 API로 받아 계산하고 work/*.json에 저장
SITE_URL=http://localhost:8000 python site/render.py && python view3d/assemble.py  # dist/에 화면 생성(키 없이)
python -m http.server -d dist 8000  # http://localhost:8000 접속
```

## 사용한 GenRank.com API

| 경로 | 사용하는 데이터 |
|---|---|
| `GET /api/v2/regions` | 지역 56곳과 질문 175개의 목록 (`/r/`, `/q/`) |
| `GET /api/v2/questions/{leaf}--{region}/results` | 학원 이름과 ‘AI 6개 중 N개 추천’(`entities`), ‘4주 중 N주’(`cells_4w`), 답변에서 집계한 단어(`response_text`), 측정 주(`week_start`) |

API를 호출하는 코드는 `pipeline/fetch_genrank.py` 하나입니다. 키는 환경 변수 `GENRANK_API_KEY`(저장소 Secret)에서만 읽습니다. 응답은 `work/*.json`에 저장하고, `.github/workflows/site.yml`의 `cron: "10 1 * * *"`이 매일 확인해 새 측정 결과가 나왔을 때만 다시 받습니다.

## 페이지 주소

정적 HTML 페이지 3,690개입니다. 페이지마다 제목, 설명, 공유 이미지가 다릅니다. `site/render.py` 앞부분:

```python
PAGES = {  # (주소, 템플릿, 제목·설명·공유 이미지 문구: page_meta.py)
    "학원": ("/e/{}/", "place.html", M.place),  # 브랜드 2,210개
    "질문": ("/q/{}/", "question.html", M.question),  # 175개
    "과목": ("/c/{}/", "category.html", M.category),  # 카테고리 5개
    …}
title, desc, _ = meta  # 페이지마다 다른 제목과 설명, 공유 이미지 /og/{og_id}.png
```

실제 제목:
- 질문 [“일산 미술학원 추천해 줘” AI가 추천한 미술학원 11곳 가는 길](https://leeminwoo1102.github.io/hakwon-gil/q/services-education-art--gg-ilsan/)
- 브랜드 [후곡씨앤씨미술학원 가는 길 - 경기 일산 미술학원](https://leeminwoo1102.github.io/hakwon-gil/e/후곡씨앤씨미술학원-gg-ilsan/)
- 카테고리 [AI 추천 미술학원 536곳의 보행 위험도](https://leeminwoo1102.github.io/hakwon-gil/c/services-education-art/)

제목이나 설명이 겹치는 페이지는 없습니다(`site/pages-report.md`). 배포할 때마다 실제 주소 24곳을 열어 확인합니다(`tests/live_check.py`).

## 디자인

학교 앞 도로에서 색과 모양을 가져왔습니다. 아스팔트 바탕에는 길과 데이터를, 보도 바탕에는 읽고 누르는 요소를 배치합니다. 빨간색은 사고 위험 구간과 오류 안내에만 사용합니다. 그라데이션, 그림자, 유리 효과, 둥근 카드, 한쪽 색 띠, 이모지는 없습니다(화면 22개에서 0개). `site/assets/style.css`의 일부:

```css
:root{--road:#26282c;--pave:#d4d6d8;--paint:#f4f4f0;--sign:#ffd400;--hot:#de2016;…;--s1:4px;--s2:8px;--s3:12px;--s4:16px;--s5:24px;--s6:48px}
body{font:400 17px/1.7 "Gothic A1",…,sans-serif;word-break:keep-all;…}
.verdict{font-size:9.5cqw;font-weight:900;transform:scaleY(1.3)}  /* 도로 글씨: 세로 1.3배 */
@media (min-width:720px){.hero{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,380px)}.lead{position:sticky;top:var(--s5)}}
```

그림은 완성된 화면을 실제 브라우저로 촬영했습니다(`tools/shots.py`). 390×844 휴대폰 첫 화면(그림 ①, `tests/mobile_check.py`):

```
y  76  “데려다줄 수 없어도 안심하고 보낼 수 있는 길” 34px·900
y 294  학교 검색창 240×52, ‘내 위치’ 버튼 81×52
y 492  경로 그림 358×1082: “어느 길로 보낼까요?” 34px·900(y 496), 1번·2번 버튼 84×57(y 791), 첫 위험 구간(y 856)
y 764  안내판 390×80, ‘자동 재생’ 버튼 95×44
```

720px부터 두 열입니다. 1440×900에서는 왼쪽 940px에 고정된 3D 지도, 오른쪽 500px에 경로 그림을 배치합니다. 390·360·320px 화면 33개에서 가로 넘침이 없고, 누르는 요소는 44px 이상입니다.

![폭 320, 768, 1280에서 연 첫 화면](docs/widths.jpg)

## 데이터로 확인한 사실 (2026-12-27 주 측정)

- AI 서비스 6개의 학원 추천 답변 1,049건 중 횡단보도·신호등·보호구역을 언급한 답변은 2건뿐입니다(지난주 0건, `pipeline/said.py`).
- 추천받은 학원까지의 최단경로 4,581개 중 2,970개(64.8%)가 사고 위험 상위 3% 구간을 지납니다. 그중 절반(1,479개)은 30m(중앙값)만 더 걸으면 위험 구간이 85m 줄어듭니다(`pipeline/routes.py`).
- 학교 2곳 중 1곳은 학원 가는 길의 절반 이상이 같은 위험 지점을 지납니다(374곳 중 203곳).
- 여러 AI가 함께 추천한 학원일수록 학원 앞이 더 위험합니다. 75m 이내에 위험 상위 3% 지점이 있는 비율이 AI 1개 추천은 41.0%, 4개 이상은 59.6%입니다. 같은 지역·과목의 학원 전체 129,176곳은 40.6%입니다(추세 z = 4.52, `pipeline/facts.py`).

## 새 측정 결과 반영

`pipeline/weekly.py`의 `main()`과 예약 실행 기록:

```python
live, st = live_week(key, probe)  # 질문 1건으로 측정 주 확인
if live == have and not force:
    sys.exit(same_week(st))  # 같은 주: 저장한 응답 사용
read_new_week(live)  # 새 주: 175건을 다시 받아 work/*.json 갱신
# 12월 28일 실행 기록: stored week 2026-12-20 · live week 2026-12-27
```

## 출처와 GenRank.com 링크

GenRank.com 자료마다 바로 아래에 출처 줄이 있습니다. 측정 주와 해당 페이지(질문 `/q/…`, 브랜드 `/e/…`, 카테고리 `/c/…`, 지역 `/r/…`) 링크를 표시합니다. `site/templates/_m.html`:

```html
<p class="src">출처: <a href="{{ GR }}" …>GenRank.com</a> · {{ weekLabel }} 측정 · {{ links }}</p>
{{ label }} <a href="{{ GR }}{{ path }}" …>genrank.com/ko-kr{{ path|urldecode }}</a>
```

링크는 `tests/source_check.py`로 확인합니다(33개).

## 오류와 빈 결과 안내

API 오류가 나면 모든 화면 위에 “새 데이터를 받지 못했습니다”라고 안내하고 저장한 결과를 보여 줍니다. `site/assets/app.js`(`HG.NOTE`, `HG.told`):

```js
var slow = setTimeout(function () { box.textContent = words.slow; }, slowMs || 3500);
var NOTE = HG.NOTE = {
  slow: '학교 목록을 불러오는 데 시간이 걸리고 있습니다. …',  /* 느린 응답: 3.5초 뒤 */
  fail: '학교 목록을 불러오지 못했습니다. 인터넷 연결을 확인하고 ',  /* 실패: [다시 시도] 버튼 */
  none: function (q, wa) { return … ' 일치하는 초등학교나 학원이 없습니다. …'; }  /* 빈 결과 */
```

API 오류 안내(`site/templates/base.html`):

```html
{% if not status.ok %}<p class="notice" role="status">… GenRank.com에서 새 데이터를 받지 못했습니다(요청 {{ status.tried.asked }}건 중 {{ status.tried.received }}건 응답, 마지막 응답 HTTP {{ status.tried.http }}). …</p>{% endif %}
```

`tests/find_check.py`(31개 항목)와 `tests/go_check.py`(49개 항목)에서 이런 상황을 직접 만들어 화면에 나오는 안내를 확인합니다. 아이폰 Safari와 같은 엔진(WebKit)에서도 화면 13개와 검색, 아이 눈높이 장면, 3D 지도를 확인했습니다([결과](docs/safari-report.md)). 전체 목록은 [docs/details.md](docs/details.md#오류와-빈-결과-안내)에 있습니다.

## 아이 눈높이에서 본 횡단보도

신호등 없는 횡단보도 바로 앞에 차가 주차되어 있으면, 어른에게 보이는 차가 아이에게는 보이지 않습니다. 우리 아이 키를 맞추고 ‘직접 확인하기’를 누르면 차가 시속 30km로 달려옵니다. 차가 보이는 순간 화면을 누르면 어른 눈높이와 아이 눈높이에서 각각 몇 초 전에 보았는지 나옵니다. [여기에서 바로 해 볼 수 있습니다](https://leeminwoo1102.github.io/hakwon-gil/eye/). 학원 페이지에서는 그 학원까지 가는 길에 있는 횡단보도를 하나씩 볼 수 있습니다.

| 키 | 110cm | 122cm (1학년 평균) | 130cm | 137cm | 140cm (4학년 평균) | 162cm (어른) |
|---|---|---|---|---|---|---|
| 차가 보이기 시작하는 거리 | 8.7m | 9.8m | 11.5m | 16.5m | 60m 밖 | 60m 밖 |
| 시속 30km로 걸리는 시간 | 1.0초 | 1.2초 | 1.4초 | 2.0초 | 7초 이상 | 7초 이상 |

- 이번 주 AI가 추천한 학원까지의 최단경로 4,581개를 모두 걸으면 신호등 없는 횡단보도를 2,549번 건넙니다. 안전경로로 가면 849번으로 줄어듭니다(`pipeline/facts.py`).
- 횡단보도에서 10m 안에는 차를 세울 수 없습니다(도로교통법 제32조). 이 10m만 비어 있으면 1학년도 3.8초 전부터 차를 볼 수 있습니다.
- `site/assets/app.js`의 `HG.eye`가 라이브러리 없이 캔버스에 원근법으로 그리고, `HG.eye.seen`이 눈에서 차까지 직선을 이어 주차된 차에 막히지 않는 비율을 계산합니다. 횡단보도의 위치와 길이, 주변 건물은 실제 경로의 값이고(`site/streetview.py`), 자동차는 연습용입니다.
- 서울디지털재단이 초등학생 24명의 등하굣길 영상을 분석한 조사에서도 아이의 시야를 가장 자주 가린 것은 주정차 차량(45.8%)이었습니다.

계산 조건과 출처는 [docs/details.md](docs/details.md#아이-눈높이)에 있고, 화면의 숫자가 계산과 같은지는 `tests/eye_check.py`로 확인합니다([결과](docs/eye-report.md)).

## 3D 지도와 넓은 화면

![넓은 화면에서 1번 길을 고르고 내려가는 모습](docs/map.gif)

![넓은 화면(1440×900) 4장: 3D 지도와 경로 그림이 나란한 첫 화면, 위험 구간을 걷는 화면, 이번 주 경로 4,581개를 한 점에 모은 그림, 지역 56곳 지도](docs/desk.jpg)

넓은 화면에서는 왼쪽에 실제 동네의 3D 지도가 나옵니다. OpenFreeMap 벡터 타일의 건물 높이로 건물을 세우고, 최단경로는 흰색, 안전경로는 노란색으로 표시합니다. 길을 고르면 위험 격자(상위 3%와 7%)가 나타나고, 경로 그림에서 아이가 걸어가는 만큼 지도도 따라 움직입니다. 학교 페이지에서는 정문에서 출발하는 모든 경로를, 지역 목록에서는 보고 있는 지역을 지도로 보여 줍니다. 휴대폰에서는 경로 그림 아래에 같은 지도가 있습니다. 지도를 불러오지 못하면 안내 문구를 표시하고, 경로 그림과 표는 그대로 볼 수 있습니다.

MapLibre GL JS는 저장소에 넣지 않고 화면을 만들 때 받아 함께 배포합니다(`site/render.py`의 `vendor_map`, sha512 고정). 지도 스타일만 따로 쓰고 싶다면 [docs/asphalt-model-style.json](docs/asphalt-model-style.json) 파일 하나를 가져가면 됩니다. OpenFreeMap 타일이 있는 곳이면 어디서나 사용할 수 있습니다.

![같은 스타일 파일로 표시한 네 도시: 일산, 서울, 맨해튼, 파리](docs/model-style.jpg)

같은 경로를 전국 3D 위험 지도인 GROV-3D에서도 볼 수 있습니다([`/3d/`](https://leeminwoo1102.github.io/hakwon-gil/3d/)). Lighthouse 모바일 점수는 성능 97~99, 접근성 100입니다.

## 데이터 출처와 제작 도구

첫 화면의 사고 통계는 도로교통공단(2014~2018년 초등학생 보행 사고 14,618건, 2018~2022년 어린이 보행 사상자 15,221명)과 현대해상 교통기후환경연구소(서울 초등학생 925명 설문), 서울디지털재단(초등학생 24명의 등하굣길 영상), 교육부(2025년 학생 건강검사 평균 키)의 수치를 기사에서 인용했으며, 수치 바로 아래에 기사 링크를 표시했습니다. AI 답변은 GenRank.com API, 학원 위치는 소상공인시장진흥공단 상가(상권)정보, 보행로는 OpenStreetMap(ODbL), 배경 지도와 건물은 OpenFreeMap(© OpenStreetMap contributors), 학교 정문은 행정안전부 위치정보요약DB를 사용했습니다. 위험 등급은 GROV 모델이 추정한 값이며 실제 사고 건수가 아닙니다. GenRank.com은 이 서비스에 나온 학원을 추천하거나 보증하지 않습니다.

GenRank.com 공모전 2027 개발 트랙 출품작입니다. 기획, GROV 모델과 GROV-3D 엔진, 원자료 수집과 검증은 이민우가 했습니다. 서비스(코드와 문구)와 시연 영상 제작에는 AI 도구 Claude(Anthropic)를 사용했고, 요구 사항을 정하고 결과를 검수하는 일은 제작자가 했습니다. 글꼴은 Gothic A1(SIL OFL 1.1)입니다. 체험 순서와 한계는 [docs/details.md](docs/details.md), 재사용할 수 있는 코드(MIT)는 [docs/reuse.md](docs/reuse.md)에 정리했습니다. 영어 소개는 [docs/en.md](docs/en.md)에 있습니다.

도움이 되었다면 ★을 눌러 주세요. 다른 사람들이 이 저장소를 찾는 데 도움이 됩니다.
