# 다음 주 예행연습

2027-01-02에 `python tools/rehearse_week.py`를 실행한 결과입니다. 저장해 둔 2026-12-20 주 응답을 조금씩 바꿔 가짜 2026-12-27 주를 만들고, 저장소를 임시 폴더에 복사해 계산 6단계, 지난주와 비교, 화면 생성, 배포 전 점검 여섯 가지를 실제 코드로 끝까지 실행했습니다. 실제 API와 키는 사용하지 않았으며, 가짜 응답은 저장소에 넣지 않습니다.

## 가짜 다음 주에서 바꾼 것

- 측정 주 2026-12-20 → 2026-12-27
- 삭제한 질문 3개: `services-education-math--gg-ilsan`, `services-education-math--gg-uijeongbu`, `services-education-music--cheonan`
- AI 답변 1,030건 중 48건을 빈 답변으로 변경
- 답변에 나온 이름 6,664개 중 2,358개를 빼고, 같은 질문에서 최근 4주에 나온 다른 이름 1,396개와 처음 나오는 이름 257개를 추가

## 이번 주와 비교

| | 이번 주 | 가짜 다음 주 | 없어진 페이지 | 새로 생긴 페이지 |
|---|---|---|---|---|
| 학교 페이지 `/s/` | 1,432 | 1,365 | 274 | 207 |
| 학원 페이지 `/e/` | 2,210 | 1,902 | 1,286 | 978 |

없어진 주소로 들어오거나 그 학교를 저장해 둔 사용자에게 보이는 화면은 `tests/find_check.py`에서 확인합니다(이번 주에 없는 학원·학교·질문 주소, 저장한 학교에 새로 추천된 학원, 저장한 학교의 페이지가 그 주에 없을 때).

## 지난주와 비교 (`pipeline/history.py` → `work/history.json`)

- 이전 주에 추천된 학원 2,299곳 중 다음 주에도 추천된 곳 1,282곳, 새로 추천된 곳 928곳, 빠진 곳 1,017곳
- AI별로 이전 주에 추천한 이름을 다음 주에도 추천한 비율: Claude Haiku 5.5 47% · Gemini 3.5 Flash-Lite 35% · GPT-6 Luna 35% · Google AI Overviews 46% · Naver AI Tab 60% · Naver AI Briefing 50%

## 실행한 단계

| 단계 | 결과 | 걸린 시간 | 마지막 출력 |
|---|---|---|---|
| 계산 `pipeline/build_snapshot.py` | 통과 | 1초 |  |
| 계산 `pipeline/said.py` | 통과 | 0초 |  |
| 계산 `pipeline/geocode.py` | 통과 | 5초 |  |
| 계산 `pipeline/routes.py` | 통과 | 146초 |  |
| 계산 `pipeline/spots.py` | 통과 | 1초 |  |
| 계산 `pipeline/facts.py` | 통과 | 3초 |  |
| 계산 `pipeline/history.py` (지난주와 비교) | 통과 | 0초 |  |
| 화면 `site/render.py` | 통과 | 27초 | pages=3508 places=1902 schools=1365 questions=172 regions=56 base='/hakwon-gil' type=1069자 85+53KB |
| 화면 `view3d/assemble.py` | 통과 | 1초 | 3d: files=4028 size=60.5MB |
| 점검 출처 줄 `tests/source_check.py` | 통과 | 0초 | source_check: 전체 33개 항목 · 실패 0개 |
| 점검 휴대폰 화면 `tests/mobile_check.py` | 통과 | 63초 | mobile_check: 36 screens, 0 failed |
| 점검 첫 화면 검색창 `tests/find_check.py` | 통과 | 30초 | find_check: 34/34 통과 |
| 점검 아이 눈높이 장면 `tests/eye_check.py` | 통과 | 103초 | eye_check: 29/29 통과 |
| 점검 3D 거리 `tests/street_check.py` | 통과 | 80초 | street_check: 12/12 통과 |
| 점검 아이와 함께 걷기 `tests/go_check.py` | 통과 | 183초 | go_check: 39/39 통과 |
| 점검 GROV-3D 화면 `tests/view3d_check.py` | 통과 | 70초 | view3d_check: 16/16 통과 |

## 예행연습에서 찾아 고친 문제

- 걸어갈 수 있는 추천 학원이 없어진 학교는 그 주에 페이지(`/s/번호/`)가 없어집니다. 그 학교를 저장해 둔 사용자의 첫 화면에 ‘목록을 불러오지 못했습니다’와 끊어진 링크가 나오던 문제를, 이유와 추천 학원이 있는 가까운 학교 세 곳을 안내하도록 고쳤습니다. 그 주소로 바로 들어온 경우에도 학교 이름과 가까운 학교를 보여 줍니다(`site/assets/app.js` 1, 2).
- 첫 화면의 예시 문장은 그 주의 학원과 학교 이름으로 만듭니다. 이름이 긴 주에는 360px 화면에서 아래 내용이 밀려 배포 전 점검에서 실패했습니다. 질문, 학원 이름, 학교 이름을 합쳐 38자 이내인 경로를 먼저 고르고(`site/render.py`), 좁은 화면에서는 네 줄을 넘지 않게 했습니다(`site/assets/style.css`).
- 응답에 최근 4주 표나 업체 목록이 빠져 있어도 그 주의 답변만으로 처리하도록 했습니다(`pipeline/build_snapshot.py`).
- 걸어갈 수 있는 초등학교가 있는 학원이 하나도 없는 질문이 생기면 지도에 표시할 경로가 없어 화면 생성이 멈췄습니다. 이런 질문은 지도 없이 목록만 보여 주도록 했습니다(`site/templates/question.html`).
- 예시로 고른 경로에 신호등 없는 횡단보도가 없는 주에는 첫 화면에서 아이 눈높이 장면이 빠졌습니다. 신호등 없는 횡단보도가 있고 안전경로에서 줄어드는 경로부터 고르도록 했습니다(`site/render.py`).
- 예시가 다른 동네로 바뀌면 갈림길 표지판의 글자 크기와 걷기 점검이 기준에 맞지 않아 배포가 멈췄습니다. 글자를 13px로 키우고, 점검은 어떤 경로에서도 할 수 있도록 고쳤습니다(`site/assets/style.css`, `tests/go_check.py`).
