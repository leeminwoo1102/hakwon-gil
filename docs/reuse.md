# 가져다 쓰기

이 저장소의 코드는 MIT 라이선스입니다. 아래 다섯 가지는 「학원 가는 길」과 따로 떼어 다른 서비스에 쓸 수 있게 한 파일에 모아 두었습니다. 고칠 곳과 먼저 돌려 볼 점검을 함께 적었습니다.

## 0. 가장 빨리: `starter` 가지

GenRank.com API의 주간 갱신만 필요하면 이 저장소의 [`starter` 가지](https://github.com/leeminwoo1102/hakwon-gil/tree/starter)에 있는 파일 넷과 워크플로 하나를 가져가면 됩니다(`git clone -b starter --single-branch https://github.com/leeminwoo1102/hakwon-gil genrank-weekly`). 표준 라이브러리만 쓰고, 가짜 API 점검(15가지)이 함께 들어 있습니다. 1분 영상: [GenRank.com API, 새 주에만 다시 읽기](https://youtu.be/tsit0Uliuso). 아래 1번은 같은 뼈대에 이 서비스의 계산 단계를 붙인 본체의 설명입니다.

## 1. GenRank.com API를 서버 없이 매주 다시 읽기

정적 사이트(GitHub Pages)에서 API 키를 화면에 내보내지 않고 주간 측정을 따라가는 방식입니다.

| 파일 | 하는 일 |
| --- | --- |
| `.github/workflows/site.yml` | 매일 한 번(`cron: "10 1 * * *"`, 10:10 KST) `pipeline/weekly.py`를 돌리고, 바뀐 것이 있을 때만 다시 만들어 배포합니다. 키는 저장소 Secret `GENRANK_API_KEY`에서만 읽습니다 |
| `pipeline/weekly.py` | 질문 1건으로 지금 측정 주(`week_start`)를 봅니다. 저장해 둔 주와 같으면 아무것도 받지 않고 끝냅니다. 새 주면 전체를 다시 받고 계산 단계(`STEPS`)를 차례로 돌립니다 |
| `pipeline/fetch_genrank.py` | 실제 호출입니다. 호출 사이 2.3초(분당 30건 아래), 429면 `Retry-After`만큼 쉬고, 하루 한도(`QUOTA_EXCEEDED`)면 멈춥니다. 다음 실행이 다시 받습니다. GitHub Actions의 새 러너에서는 그 주를 처음부터, 받은 응답(`raw/`)이 남은 내 컴퓨터에서는 남은 것만 받습니다 |
| `tests/weekly_check.py` | 내 컴퓨터 안의 가짜 API로 같은 주, 새 주, 일요일, 실패, 회복, 한도 초과 뒤 다시 실행을 실제로 돌려 봅니다 |
| `tests/live_check.py` | 배포 뒤 점검입니다. 방금 올린 빌드가 실제 주소에 보일 때까지 기다린 뒤(`--build`) 주소를 종류마다 열어 봅니다. 배포 직후에는 이전 `sitemap.xml`이 잠깐 남아 있어서, 기다리지 않으면 없어진 주소를 열게 됩니다(12월 28일에 실제로 겪었습니다) |

내 저장소로 옮기는 순서

1. 저장소 Settings → Secrets and variables → Actions에 `GENRANK_API_KEY`를 넣습니다. 코드와 화면에는 키를 적지 않습니다.
2. `pipeline/fetch_genrank.py`의 `LEAVES`(질문 종목)와 `/questions/{leaf}--{region}/results` 경로를 내가 쓰는 질문으로 바꿉니다.
3. `pipeline/weekly.py`의 `STEPS`를 내 계산 단계로 바꿉니다. 측정 주는 `work/snapshot.json`의 `"week"`에 적어 둡니다.
4. `python tests/weekly_check.py`가 통과하는지 본 다음 워크플로를 켭니다.

정해 둔 것

- 새 주가 나온 날이 일요일이면 다음 날로 미룹니다. 일요일의 하루 한도(100건)로는 질문 175건을 한 번에 받지 못합니다.
- 다 받지 못한 날은 지난주 데이터를 그대로 두고 `work/status.json`에만 적습니다. 화면은 그 파일을 읽어 맨 위에 알리고, 다음 실행에서 API가 답하면 알림을 지웁니다.
- 받은 응답 원문은 `raw/`에 두고 git에 올리지 않습니다. 저장소에는 화면에 필요한 값과 세어 둔 수만 둡니다.
- 화면에는 측정 주와 "출처: GenRank.com"을 함께 적고, 우리 계산과 GenRank.com의 숫자를 따로 표시합니다.

## 2. 길바닥 그림: 길 하나를 축척에 맞춘 세로 SVG로

`site/roadpaint.py`의 `paint(place, route)`는 길 하나를 위에서 아래로 편 그림(SVG 문자열)과, 그 그림 위에서 표식을 움직이는 데 쓰는 값(`meta`)을 돌려줍니다. 표준 라이브러리만 씁니다.

- 넣는 것: 길의 좌표(`shortLine`, 있으면 `safeLine`), 구간마다의 등급, 횡단보도 위치와 신호 유무(`shortX`, `safeX`), 시작점 위도
- 그리는 것: 5m 줄눈이 있는 보도, 등급이 높은 구간의 붉은 포장, 횡단보도와 그 앞의 노란 발자국, 두 길이 실제로 갈라지고 만나는 자리. 1m를 1.1~2px로 그립니다
- 움직임: `site/assets/app.js` 7번 구획이 `meta`의 자리 값으로 화면 스크롤을 걷는 거리로 바꿉니다

통학로가 아니어도 산책로의 경사나 자전거길의 포장 상태처럼 거리에 따라 상태가 바뀌는 길이면 등급만 바꿔 쓸 수 있습니다.

## 3. 휴대폰 화면 자동 점검

`tests/mobile_check.py`는 만든 화면을 실제 브라우저(Playwright)에 390·360·320px 폭으로 띄워 재고, 결과를 `docs/mobile-report.md`에 적습니다. 하나라도 어기면 종료 코드 1을 내어 배포를 막습니다.

- 가로로 넘치는 것이 없는가(`scrollWidth <= 화면 폭`)
- 누르는 것이 모두 높이 44px 이상인가
- 본문 글자 16px 이상, 가장 작은 글자 13px 이상인가
- 화면의 글자가 모두 잘라 만든 화면 글꼴에 들어 있는가(`site/typecut.py`)
- 쓰지 않기로 한 꾸밈(그라데이션, 그림자, 흐림, 둥근 상자, 한쪽 색 띠, 이모지)이 그려진 요소에 하나도 없는가. 계산된 스타일을 요소마다 읽습니다

화면 크기(`SIZES`)는 파일 위쪽에 있습니다. 재는 화면의 주소와 고르는 기준(선택자)은 내 화면에 맞게 바꿔 쓰면 됩니다.

## 4. 모형 지도: 아스팔트 위에 흰 건물

![같은 스타일 파일로 띄운 네 곳: 일산, 서울, 맨해튼, 파리](model-style.jpg)

지도는 MapLibre GL JS와 OpenFreeMap 벡터 타일로 그립니다. 프레임워크나 빌드 단계 없이 `site/assets/app.js` 5번 구획(`HG.mapkit`)에 모여 있습니다.

- 바탕 스타일만 따로 쓰려면 [`docs/asphalt-model-style.json`](asphalt-model-style.json)을 가져가면 됩니다. 층 9개이고 스프라이트가 없습니다. 땅은 아스팔트, 찻길은 한 단계 밝고 큰길일수록 넓고, 건물은 흰 모형으로 섭니다. `new maplibregl.Map({ style: '…/asphalt-model-style.json', pitch: 52 })`처럼 주소로 바로 쓸 수 있습니다. 건물을 윤곽만 그린 평면 판은 [`docs/asphalt-style.json`](asphalt-style.json)입니다.
- 건물 높이는 실제의 0.4배입니다. 다 세우면 아파트 사이의 길이 가려집니다. 바꾸려면 `fill-extrusion-height`와 `fill-extrusion-base` 두 곳의 0.4를 고칩니다. 바닥 그림자는 조명이 아니라 같은 건물 층을 검은 면으로 한 번 더 깔고 `fill-translate`로 비껴 놓은 것입니다.
- 이름은 `name:ko`를 먼저 씁니다. 다른 말로 바꾸려면 `text-field` 두 곳을 고칩니다.
- 길은 선이 아니라 솟은 띠입니다. `band(pts, 너비, 위도)`가 길을 모서리를 이은 다각형으로 바꾸고, `fill-extrusion`으로 2.4m 높이에 세웁니다. 앞에 건물이 있으면 제대로 가려집니다.
- 위험 격자는 `cells()`가 50m 칸을 높이와 색이 있는 네모(GeoJSON)로 만듭니다. 높이 0으로 두었다가 답을 고르면 `setPaintProperty`로 0.7초 동안 올립니다. 움직임을 줄여 달라고 한 기기에서는 바로 다 올린 모습을 보입니다.
- 따라 걷는 카메라는 `along(pts, f)`가 돌려주는 자리(길의 처음부터 f만큼 간 곳)를 뒤에서 내려다봅니다. 길바닥 그림이 스크롤에 맞춰 `hg:walk`를 내보내면 점과 카메라가 그 자리로 갑니다.
- 지도는 모두 `mapOf()` 한 곳에서 만듭니다. 지도 위에서 마우스 휠을 굴리면 화면이 내려가고 지도는 커지지 않습니다. `cooperativeGestures`는 손가락으로 만지는 기기에만 켭니다. 마우스에도 켜면 지도를 지나 화면을 내릴 때마다 지도가 어두워지고 안내가 뜹니다.
- 라이브러리는 저장소에 두지 않고 화면을 만들 때 npm에서 받아 sha512를 비교한 뒤 같이 싣습니다(`site/render.py`의 `vendor_map`). 그 파일을 못 받으면 CDN에서 받고, 그래도 안 되면 지도 자리에 그렇게 알리고 나머지 화면은 그대로 둡니다. 휴대폰에서는 지도 자리가 화면에 가까워졌을 때(첫 화면)나 처음 손을 댔을 때(학교 화면) 받습니다.
- 타일은 OpenFreeMap(© OpenMapTiles, 자료 © OpenStreetMap contributors)입니다. 출처 표시를 지우지 마세요.

스타일 파일 두 개는 `python tools/map_style.py`가 `style()`에서 꺼낸 사본입니다. 화면은 이 파일을 읽지 않습니다. `--check`를 붙이면 둘이 같은지만 봅니다.

## 5. 휴대폰 센서로 걸음 세기와 좌우 살피기

`site/assets/app.js` 9번 구획은 ‘집에서 먼저 걸어 보기’입니다. 센서 둘을 라이브러리 없이 입력으로 바꿉니다.

- 걸음: `devicemotion`에서 중력 쪽(위아래) 흔들림만 골라 고르게 편 뒤, 문턱을 넘을 때마다 한 걸음으로 셉니다. 0.3초 안에 다시 넘은 것은 같은 걸음입니다. 문턱은 그 사람이 걷는 세기를 따라 움직입니다.
- 좌우 살피기: `deviceorientation`으로 휴대폰이 보는 방위를 구합니다. 멈춘 때보다 22도 넘게 돌리면 그쪽을 본 것으로 칩니다.
- 아이폰은 먼저 허락을 받습니다. 센서가 없거나 허락하지 않으면 화면 두드리기, 스페이스바, 화살표 글쇠가 같은 일을 합니다. 센서 값은 저장하거나 보내지 않습니다.

`tests/go_check.py`가 만들어 낸 센서 값과 앞당긴 시계로 정문에서 학원까지 걸어 봅니다. 지도 타일을 막은 채로도 한 번 더 걷습니다.

영어 설명: [`docs/en.md`](en.md)

## 쓰면서 지킬 것

- GenRank.com API 응답을 쓰는 화면에는 측정 주와 "출처: GenRank.com"을 적습니다. 지수 전체나 상당 부분을 다른 데이터베이스로 다시 내놓지 않습니다(GenRank.com 이용 약관).
- 이 저장소의 보행 위험 격자(GROV)는 화면에 필요한 등급만 들어 있습니다. 모델의 원점수와 계수는 들어 있지 않습니다.
