# 다음 주 예행연습

`python tools/rehearse_week.py` 가 2026-12-31 에 돌린 결과입니다. 저장해 둔 2026-12-20 주 응답을 조금씩 바꿔 가짜 2026-12-27 주를 만들고, 저장소를 임시 폴더에 복사해 계산 6단계와 앞 주와의 비교, 화면 만들기, 배포 전 점검 다섯을 진짜 코드로 끝까지 돌렸습니다. 진짜 API와 키는 쓰지 않았고, 가짜 응답은 저장소에 넣지 않습니다.

## 가짜 다음 주에서 바꾼 것

- 측정 주 2026-12-20 → 2026-12-27
- 사라진 질문 3개: `services-education-art--gg-namyangju`, `services-education-art--seoul-gangnam`, `services-education-music--gg-namyangju`
- AI 답 1,030편 가운데 47편은 빈 답으로
- 답에 나온 이름 6,638개 가운데 2,268개를 빼고, 그 질문에서 최근 4주에 나온 다른 이름 1,340개와 처음 보는 이름 252개를 넣음

## 이번 주와 비교하면

| | 이번 주 | 가짜 다음 주 | 화면이 없어짐 | 새로 생김 |
|---|---|---|---|---|
| 학교 화면 `/s/` | 1,236 | 1,183 | 236 | 183 |
| 학원 화면 `/e/` | 2,210 | 1,865 | 1,295 | 950 |

없어진 주소로 들어온 사람과, 그 학교를 저장해 둔 사람이 보는 화면은 `tests/find_check.py` 가 봅니다(없어진 학원 · 학교 · 질문 주소, 저장한 학교에 새로 나온 학원, 저장한 학교의 화면이 그 주에 없을 때).

## 주마다 달라진 것 (`pipeline/history.py` → `work/history.json`)

- 앞 주에 나온 학원 2,299곳 가운데 가짜 다음 주에도 나온 곳 1,197곳, 새로 나온 곳 1,013곳, 빠진 곳 1,102곳
- AI마다 앞 주 답에 넣은 이름을 다음 주에도 넣은 비율: Claude Haiku 5.5 47% · Gemini 3.5 Flash-Lite 35% · GPT-6 Luna 35% · Google AI Overviews 46% · Naver AI Tab 60% · Naver AI Briefing 50%

## 돌린 것

| 단계 | 결과 | 걸린 시간 | 그 단계가 마지막에 적은 줄 |
|---|---|---|---|
| 계산 `pipeline/build_snapshot.py` | 통과 | 2초 |  |
| 계산 `pipeline/said.py` | 통과 | 0초 |  |
| 계산 `pipeline/geocode.py` | 통과 | 8초 |  |
| 계산 `pipeline/routes.py` | 통과 | 29초 |  |
| 계산 `pipeline/spots.py` | 통과 | 1초 |  |
| 계산 `pipeline/facts.py` | 통과 | 4초 |  |
| 계산 `pipeline/history.py` (앞 주와 비교) | 통과 | 0초 |  |
| 화면 `site/render.py` | 통과 | 20초 | pages=3288 places=1865 schools=1183 questions=172 regions=56 base='/hakwon-gil' type=1111자 166KB |
| 화면 `view3d/assemble.py` | 통과 | 2초 | 3d: files=4028 size=60.4MB |
| 점검 출처 줄 `tests/source_check.py` | 통과 | 0초 | source_check: 32가지 · 어김 0가지 |
| 점검 휴대폰 화면 `tests/mobile_check.py` | 통과 | 49초 | mobile_check: 33 screens, 0 failed |
| 점검 첫 화면 입력 칸 `tests/find_check.py` | 통과 | 20초 | find_check: 28/28 통과 |
| 점검 같이 걷기 `tests/go_check.py` | 통과 | 160초 | go_check: 34/34 통과 |
| 점검 GROV-3D 화면 `tests/view3d_check.py` | 통과 | 90초 | view3d_check: 14/14 통과 |

## 이 예행연습으로 찾아 고친 것

- 걸어갈 거리에 있던 추천 학원이 없어진 학교는 그 주에 화면(`/s/번호/`)이 없어집니다. 그 학교를 저장해 둔 사람의 첫 화면이 ‘목록을 불러오지 못했습니다’와 죽은 링크를 보여 주던 것을, 까닭과 자료가 있는 가까운 학교 세 곳으로 바꿨습니다. 그 주소로 바로 들어온 사람의 ‘찾는 주소가 없습니다’ 화면도 학교 이름과 가까운 학교를 보여 줍니다(`site/assets/app.js` 1 · 2).
- 첫 화면의 길 소개 줄은 그 주의 학원 · 학교 이름으로 만듭니다. 이름이 긴 주에는 360px 화면에서 ‘이 길 미리 걸어 보기’ 버튼이 첫 화면 아래로 밀려 배포 전 점검에 걸립니다. 질문 + 학원 이름 + 학교 이름이 38자 안인 길을 먼저 고르고(`site/render.py`), 좁은 화면에서 그 줄을 네 줄로 묶었습니다(`site/assets/style.css`).
- 응답에 최근 4주 표나 업체 목록이 빠져 있어도 그 주의 답만으로 읽게 했습니다(`pipeline/build_snapshot.py`).
- 걸어갈 거리에 초등학교가 있는 학원이 하나도 없는 질문이 생기면 질문 화면의 지도가 읽을 길이 없어 화면 만들기가 멈췄습니다. 그런 질문은 지도 없이 목록만 보여 줍니다(`site/templates/question.html`).
