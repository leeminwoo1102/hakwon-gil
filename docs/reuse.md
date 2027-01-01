# 재사용 안내

이 저장소의 코드는 MIT 라이선스입니다. 다른 서비스에서도 쓸 수 있는 부분을 일곱 가지로 정리했습니다. 각각 수정할 곳과 먼저 실행해 볼 점검을 함께 적었습니다.

## 0. 가장 빠른 방법: `starter` 브랜치

GenRank.com API의 주간 갱신 기능만 필요하다면 [`starter` 브랜치](https://github.com/leeminwoo1102/hakwon-gil/tree/starter)의 파일 4개와 워크플로 1개만 가져가면 됩니다.

```bash
git clone -b starter --single-branch https://github.com/leeminwoo1102/hakwon-gil genrank-weekly
```

Python 표준 라이브러리만 사용하며, 가짜 API로 실행하는 점검 15개가 들어 있습니다. 1분 설명 영상: [GenRank.com API 결과를 매주 자동으로 갱신하는 방법](https://youtu.be/tsit0Uliuso). 아래 1번은 같은 구조에 이 서비스의 계산 단계를 더한 버전입니다.

## 1. 서버 없이 GenRank.com API 매주 갱신하기

정적 사이트(GitHub Pages)에서 API 키를 노출하지 않고 주간 측정 결과를 반영하는 방법입니다.

| 파일 | 역할 |
| --- | --- |
| `.github/workflows/site.yml` | 매일 한 번(`cron: "10 1 * * *"`, 오전 10시 10분) `pipeline/weekly.py`를 실행하고, 변경 사항이 있을 때만 다시 배포합니다. 키는 저장소 Secret `GENRANK_API_KEY`에서만 읽습니다 |
| `pipeline/weekly.py` | 질문 1건으로 현재 측정 주(`week_start`)를 확인합니다. 저장한 주와 같으면 종료하고, 새 주이면 전체를 다시 받아 계산 단계(`STEPS`)를 차례로 실행합니다 |
| `pipeline/fetch_genrank.py` | API를 호출합니다. 호출 간격은 2.3초(분당 30건 미만)이고, 429 응답을 받으면 `Retry-After`만큼 기다립니다. 하루 한도(`QUOTA_EXCEEDED`)에 도달하면 중단하고 다음 실행에서 다시 받습니다 |
| `tests/weekly_check.py` | 컴퓨터 안의 가짜 API로 같은 주, 새 주, 일요일, 실패, 복구, 한도 초과 후 재실행을 점검합니다 |
| `tests/live_check.py` | 배포한 버전이 실제 주소에 반영될 때까지 기다린 뒤(`--build`) 주소를 종류별로 열어 확인합니다 |

적용 순서

1. 저장소의 Settings → Secrets and variables → Actions에 `GENRANK_API_KEY`를 등록합니다. 코드와 화면에는 키를 적지 않습니다.
2. `pipeline/fetch_genrank.py`의 `LEAVES`(과목)와 `/questions/{leaf}--{region}/results` 경로를 사용할 질문에 맞게 바꿉니다.
3. `pipeline/weekly.py`의 `STEPS`를 필요한 계산 단계로 바꿉니다. 측정 주는 `work/snapshot.json`의 `"week"`에 저장합니다.
4. `python tests/weekly_check.py`를 통과하면 워크플로를 켭니다.

동작 규칙

- 새 주가 일요일에 나오면 다음 날로 미룹니다. 일요일 한도(100건)로는 질문 175건을 한 번에 받을 수 없기 때문입니다.
- 일부만 받은 날에는 지난 데이터를 유지하고 `work/status.json`에 기록합니다. 화면은 이 파일을 읽어 안내 문구를 표시하고, 다음 실행에서 정상 응답을 받으면 지웁니다.
- 응답 원문은 `raw/`에 저장하고 git에는 올리지 않습니다. 저장소에는 화면에 필요한 값과 집계 결과만 남깁니다.
- 화면에는 측정 주와 “출처: GenRank.com”을 함께 표시하고, 직접 계산한 값과 GenRank.com의 데이터를 구분합니다.

## 2. 경로 하나를 세로 그림으로 그리기

`site/roadpaint.py`의 `paint(place, route)`는 경로 하나를 위에서 아래로 곧게 펼친 SVG 그림과, 그림 위에서 표시를 움직일 때 필요한 값(`meta`)을 돌려줍니다. 표준 라이브러리만 사용합니다.

- 입력: 경로 좌표(`shortLine`, `safeLine`), 구간별 등급, 횡단보도 위치와 신호등 유무(`shortX`, `safeX`), 출발지 위도
- 그리는 것: 보도, 등급이 높은 붉은색 구간, 횡단보도와 노란 발자국, 두 경로가 갈라지고 만나는 지점. 1m를 1.1~2px로 그립니다
- 움직임: `site/assets/app.js`의 7번 영역에서 화면 스크롤을 걸은 거리로 바꿉니다

산책로의 경사나 자전거 도로의 상태처럼 거리에 따라 상태가 달라지는 경로라면 등급만 바꿔서 사용할 수 있습니다.

## 3. 휴대폰 화면 자동 점검

`tests/mobile_check.py`는 화면을 실제 브라우저(Playwright)에 390·360·320px 폭으로 띄워 측정하고 결과를 `docs/mobile-report.md`에 기록합니다. 기준을 벗어나면 종료 코드 1을 반환해 배포를 막습니다.

- 가로 넘침이 없는지
- 누르는 요소의 높이가 모두 44px 이상인지
- 본문 글자가 16px 이상, 가장 작은 글자가 13px 이상인지
- 화면의 모든 글자가 용량을 줄인 글꼴(`site/typecut.py`)에 들어 있는지
- 그라데이션, 그림자, 흐림 효과, 둥근 카드, 한쪽 색 띠, 이모지가 없는지

화면 크기(`SIZES`)와 측정할 주소, 선택자를 바꾸면 다른 사이트에도 적용할 수 있습니다.

## 4. 3D 지도 스타일

![같은 스타일 파일로 표시한 네 도시: 일산, 서울, 맨해튼, 파리](model-style.jpg)

MapLibre GL JS와 OpenFreeMap 벡터 타일을 사용합니다. 프레임워크나 빌드 과정 없이 `site/assets/app.js`의 5번 영역(`HG.mapkit`)에 모여 있습니다.

- 스타일만 필요하면 [`docs/asphalt-model-style.json`](asphalt-model-style.json) 파일 하나를 가져가면 됩니다. `new maplibregl.Map({ style: '…/asphalt-model-style.json', pitch: 52 })`처럼 사용합니다. 건물을 윤곽선으로만 표시한 평면 스타일은 [`docs/asphalt-style.json`](asphalt-style.json)입니다.
- 건물 높이는 실제의 0.4배로 줄였습니다. 실제 높이로 세우면 아파트 사이의 길이 가려지기 때문입니다. `fill-extrusion-height`와 `fill-extrusion-base`의 0.4를 바꾸면 조정할 수 있습니다.
- 지명은 `name:ko`를 먼저 사용합니다. 다른 언어로 바꾸려면 `text-field` 두 곳을 수정합니다.
- 경로는 선이 아니라 높이가 있는 띠로 그려 건물에 자연스럽게 가려지도록 했습니다(`band()`). 위험 격자는 `cells()`에서 만듭니다.
- 마우스 휠은 화면을 내리는 데만 사용하고, `cooperativeGestures`는 터치 기기에서만 켭니다. 지도 위를 지나며 화면을 내릴 때 방해받지 않도록 하기 위해서입니다.
- 라이브러리는 화면을 만들 때 npm에서 받아 sha512를 확인한 뒤 함께 배포합니다(`site/render.py`의 `vendor_map`). 받지 못하면 CDN을 사용하고, 그래도 실패하면 안내 문구를 표시합니다.
- 타일은 OpenFreeMap(© OpenMapTiles, © OpenStreetMap contributors)입니다. 출처 표시는 반드시 남겨 주세요.

스타일 파일 두 개는 `python tools/map_style.py`로 만듭니다.

## 5. 휴대폰 센서로 걸음, 좌우 확인, 휴대폰 내리기 인식하기

`site/assets/app.js`의 9번 영역에 있는 ‘집에서 미리 걸어 보기’ 기능입니다. 라이브러리 없이 두 가지 센서를 사용합니다.

- 걸음 인식: `devicemotion`에서 위아래 흔들림만 골라 부드럽게 만든 뒤, 기준값을 넘을 때마다 한 걸음으로 인식합니다. 0.3초 안에 다시 넘으면 같은 걸음으로 봅니다. 기준값은 걷는 세기에 맞춰 조정됩니다.
- 좌우 확인: `deviceorientation`으로 휴대폰 방향을 확인합니다. 멈춘 방향에서 38도 넘게 돌리면 그쪽을 본 것으로 인식합니다.
- 휴대폰 내리기: `devicemotion`의 위아래 가속도를 두 번 더해 휴대폰이 움직인 높이를 어림합니다. 오차가 쌓이지 않도록 값을 조금씩 0으로 되돌리며, 제자리걸음의 흔들림(3~5cm)에는 반응하지 않습니다.
- 아이폰에서는 먼저 센서 사용 권한을 요청합니다. 센서를 사용할 수 없으면 화면 두드리기, 스페이스바, 화살표 키로 대신할 수 있습니다. 센서 값은 저장하거나 전송하지 않습니다.

`tests/go_check.py`에서 가상의 센서 값으로 정문부터 학원까지 걸어 보며 점검합니다.

영어 설명: [`docs/en.md`](en.md)

## 6. Safari에서 한글 줄바꿈 바로잡기

한글 문장은 보통 `word-break: keep-all`로 띄어 쓴 곳에서만 줄을 바꿉니다. 그런데 Safari(아이폰의 Chrome 앱 포함)는 이 설정이 있어도 문장 부호 뒤에서 줄을 바꿉니다. ‘64.8%’가 ‘64.’과 ‘8%’로, ‘203곳(54.3%)’이 ‘203곳(’과 ‘54.3%)’로 나뉩니다.

`site/assets/app.js`의 11번 영역은 문장 부호가 들어간 짧은 낱말을 찾아 `<nobr>`로 묶습니다. 나중에 바뀐 글자도 `MutationObserver`로 같은 방식으로 처리하며, Safari 엔진에서만 실행합니다. 이 영역은 다른 코드에 의존하지 않으므로 그대로 복사해 사용할 수 있습니다. `tests/safari_check.py`는 글자마다 위치를 읽어, 낱말 중간에서 줄이 바뀐 곳을 모두 찾아 줍니다.

## 7. 사람의 눈높이에서 본 거리 그리기

`site/assets/app.js`의 10번 영역에 있는 `HG.eye(cx, w, h, S)`는 횡단보도 앞에 선 사람이 보는 거리를 캔버스에 원근법으로 그립니다. 라이브러리를 사용하지 않으며, 보는 위치, 눈높이, 방향을 바꿀 때마다 다시 그립니다.

- 입력: 횡단보도 길이, 주변 건물의 모양과 높이, 이어지는 경로, 눈의 위치와 높이, 주차된 차와 오는 차의 위치. 단위는 모두 m입니다
- `HG.eye.seen(S)`는 눈에서 오는 차의 앞모습까지 직선을 이어, 주차된 차에 막히지 않는 비율을 계산합니다. `HG.eye.far(z, gap)`는 눈높이 z에서 차가 보이기 시작하는 거리를, `HG.eye.blocked(A, B, gap)`는 두 점 사이가 막히는지를 구합니다
- `HG.lift()`는 동작 센서로 휴대폰을 위아래로 움직인 높이를 어림합니다. 휴대폰을 내리는 동작을 입력으로 쓸 때 사용할 수 있습니다
- `HG.town(R, d, box, done)`과 `HG.stroll(cx, w, h, T, S)`는 경로 전체를 걸어 볼 수 있는 거리를 만들고 그립니다. 경로 주변 200m의 건물과 도로를 벡터 타일에서 읽고, 그 위에 50m 격자의 위험도와 경로를 겹칩니다. 휴대폰 화면 한 장을 그리는 데 5ms 안팎이 걸립니다. `HG.plan`은 같은 데이터로 작은 지도를 그립니다
- `HG.street(pts, L, x, lat, map)`는 경로 위의 횡단보도 한 곳을 위의 입력으로 바꿉니다. 건너가는 방향을 경로에서 구하고, 주변 건물의 모양과 높이는 MapLibre 지도에서 읽습니다
- 화면을 만들 때 미리 읽어 두려면 `site/streetview.py`를 사용합니다. OpenFreeMap 벡터 타일을 Python 표준 라이브러리만으로 읽습니다

교차로 모퉁이의 불법 주차나 키 작은 화단처럼 눈높이에 따라 보이는 것이 달라지는 장면에 사용할 수 있습니다. `tests/eye_check.py`에서 눈높이별 계산값과 화면의 숫자를 비교합니다.

## 주의 사항

- GenRank.com API 응답을 사용하는 화면에는 측정 주와 “출처: GenRank.com”을 표시해야 합니다. 지수 전체나 상당 부분을 다른 데이터베이스로 다시 제공할 수 없습니다(GenRank.com 이용 약관).
- 이 저장소의 보행 위험 격자(GROV)에는 화면에 필요한 등급만 들어 있습니다. 모델 점수와 계수는 포함하지 않습니다.
