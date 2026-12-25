# 학원 가는 길

AI가 추천한 학원까지 아이가 걷는 길의 사고 위험 구간을 보여 주고, 그 길을 걸을 때는 30m 앞에서 휴대폰이 진동과 말로 알리는 웹 서비스. 학원 이름은 GenRank.com API로 받은 이번 주 AI 6곳의 답에서, 길의 위험은 전국 50m 보행 위험 격자(GROV, 만든 사람의 연구)에서 온다.

[서비스](https://leeminwoo1102.github.io/hakwon-gil/) · [시연 영상 46초](https://youtu.be/srdOtGeLd-o) · [앞선 영상 1분 9초](https://youtu.be/fc6cQzbu978) · 쇼츠 [하나](https://youtube.com/shorts/tes7kgGzpbA) [둘](https://youtube.com/shorts/XsJSrlsxF9k) · GenRank.com 공모전 2027 개발 트랙

[![‘이 길 미리 걸어 보기’를 누른 첫 화면](docs/demo.gif)](https://leeminwoo1102.github.io/hakwon-gil/)

## 다른 점

- AI가 추천한 학원 이름에서 출발해 AI 답에 없는 것, 아이가 걷는 길에 닿는다. 순위나 점수를 다시 그리지 않는다.
- AI에게 받은 답을 통째로 붙여 넣으면, 그 답의 학원들을 아이 학교 정문에서 걷는 길의 위험 구간이 짧은 순서로 다시 줄 세운다.
- 결과가 화면 밖으로 나간다. 그 길을 걸으면 위험 구간 30m 앞에서 휴대폰이 진동하고 “30미터 앞부터 사고 위험 구간입니다”라고 말한다. 위험 구간마다 실제 거리를 로드뷰로 연다.
- 위험은 지어낸 점수가 아니다. 전국 50m 격자 310만 개의 보행사고 위험 모델(GROV)에서 오고, 같은 길을 전국 3D 지도 GROV-3D에서 따라 걷는다.
- AI 추천 학원으로 가는 길이 가장 많이 겹치는 위험 칸을 학교마다 찾아 안전신문고 건의 문구로 잇는다 (`/spots/`).

## 실행 방법

```bash
pip install -r requirements.txt && cp .env.example .env   # .env 의 GENRANK_API_KEY= 뒤에 키
python pipeline/weekly.py    # 새 주면 API를 읽고 계산해 work/*.json 에 저장
SITE_URL=http://localhost:8000/hakwon-gil python site/render.py && python view3d/assemble.py   # 화면 → dist/ (키 없이 됨)
mkdir -p /tmp/srv && ln -sfn "$PWD/dist" /tmp/srv/hakwon-gil && python -m http.server -d /tmp/srv 8000
for t in weekly find mobile go view3d; do python tests/${t}_check.py; done   # 점검 (playwright)
```

## 쓴 GenRank.com API 경로

| 경로 | 화면에 보이는 것 |
|---|---|
| `GET /api/v2/regions?language=ko` | 지역 56곳과 물은 말 175개의 목록 (`/r/`, `/q/`) |
| `GET /api/v2/questions/{leaf}--{region}/results?language=ko` | 학원 이름과 ‘AI 6곳 중 N곳이 부름’(`entities`), ‘4주 중 N주’(`cells_4w`), 답 글에서 센 낱말(`response_text`), 자료 옆 측정 주(`week_start`) |

읽는 곳은 `pipeline/fetch_genrank.py` 하나다. 키는 환경 변수 `GENRANK_API_KEY`(저장소 Secret)에서만 읽고 저장소, 화면, 브라우저에 없다. 응답은 저장해 두고 쓰고(`work/*.json`), 새 주 측정이 나왔을 때만 다시 읽는다. `.github/workflows/site.yml`의 `cron: "10 1 * * *"`이 날마다 `pipeline/weekly.py`를 돌린다.

```python
live, st = live_week(key, probe)     # 질문 1건으로 최신 측정 주만 확인
if live == have and not force:
    sys.exit(SAME_WEEK)              # 저장한 주와 같으면 다시 읽지 않음
# 새 주: 175건을 다시 읽어 계산 → work/*.json 커밋 → 화면을 다시 만들어 배포. 다 못 읽으면 지난 주를 두고 화면 위에 알림
```

예약으로 실제 돈 기록과 가짜 API로 돌리는 점검 9가지: [docs/details.md](docs/details.md#주간-갱신), `tests/weekly_check.py`.

## 쓰는 사람과 때

초등 저학년 아이의 학원을 알아보는 부모가 AI에게 “일산 미술학원 추천해 줘”라고 물은 뒤, 상담 전화를 걸기 전에 연다. 주말에 아이와 그 길을 걸을 때 또 연다. AI 답은 주마다 바뀌어서, 저장한 학교에 새로 불린 학원이 다음 주 첫 화면 맨 위에 나온다.

1. 첫 화면에서 ‘이 길 미리 걸어 보기’를 누른다. 글자를 치지 않는다. 이번 주 실제 길(오마초등학교 → 후곡씨앤씨미술학원, 431m)을 따라가며 휴대폰이 진동하고 말한다.
2. ‘AI에게 받은 답 예시 넣어 보기’를 누른다. 답의 학원 3곳이 오마초등학교 정문에서 걷는 길로 다시 줄 선다(위험 구간 0m → 103m → 128m). 입력 칸은 학교 이름 두 글자와 학원 이름도 받는다.
3. 학원을 눌러 가장 짧은 길과 돌아가는 길을 견주고, 위험 구간을 로드뷰로 보고, ‘걸으면서 알림 받기’로 걷는다.

## 데이터에서 찾은 것 (2026-12-20 주 측정)

- AI가 추천한 학원까지 걷는 길 4,783개 중 65.9%가 사고 위험 상위 3% 구간을 지난다. 덜 위험한 길이 있는 2,553개는 18m(중앙값)만 돌면 그 구간이 44m 준다 (`pipeline/routes.py`).
- AI 6곳의 학원 추천 답 1,048편 가운데 셔틀·차량은 309편, ‘동선’은 125편이 말하지만 횡단보도·신호등·보호구역·스쿨존을 말한 답은 0편이다 (`pipeline/said.py`, 첫 화면 `#said`).
- AI 여러 곳이 함께 부른 학원일수록 문 앞이 위험하다. 문 앞 75m에 위험 상위 3% 칸이 있는 비율이 1곳만 부른 학원 42.1%, 4곳 이상 61.5%, 같은 지역·종목의 학원 전체 129,176곳은 40.6% (추세 z = 3.78, `pipeline/facts.py`, `#facts`).
- AI가 부른 학원의 84.9%가 학교 정문 300m(어린이보호구역 기준 거리) 밖에 있고, 걷는 길의 위험 상위 3% 구간 비율은 300m 안 16.4%, 밖 21.3% (`#zone`).

## 화면 규칙

스쿨존에서 가져왔다. 규칙은 `site/assets/style.css` 맨 위에 있고, 첫 화면은 그 규칙을 HTML 머리의 `<style>`에 넣어 요청 한 번으로 그린다.

| 정한 것 | 값 |
|---|---|
| 색 | 흰 바탕 `#ffffff`에 글자 `#000000`. 스쿨존 노랑 `#ffd400`은 맨 위 띠와 학교 찾기 상자, 아스팔트 `#1e2023`은 알림판. 빨강 `#de2016`은 위험 상위 3% 구간에만, 주황 `#ff8b00`은 상위 7%에만 |
| 글꼴과 크기 | Gothic A1 하나(400·700·900). 한 줄 설명 28~46px, 소제목 23px, 본문 16.5px에 줄 간격 1.7, 가장 작은 글자 13px |
| 여백 | 4·8·12·16·24·48px 여섯 단계. 묶음 사이 48px, 묶음은 4px 검은 선으로 가름 |
| 누르는 곳과 폭 | 높이 44px 이상, 학교 입력 칸 60px. 320px부터 한 열, 1180px부터 첫 화면 두 열 |
| 첫 화면 순서 | 한 줄 설명 → 학교 입력 칸 → 이번 주 실제 길의 띠 → ‘이 길 미리 걸어 보기’. 390×844에서 밀지 않고 보인다 |
| 쓰지 않는 것 | 그라데이션, 그림자, 유리, 둥근 상자, 한쪽 색 띠 카드, 이모지. 그려진 요소 4,773개의 계산된 스타일로 세어 0 |

390·360·320px 화면 24개를 재서 가로 넘침 0, 가장 낮은 버튼 44px. Lighthouse 휴대폰 성능 99~100, 접근성·권장 사항·검색 100. 어기면 배포하지 않는다 (`tests/mobile_check.py` → `docs/mobile-report.md`).

## 주소

정적 HTML 3,796쪽. 쪽마다 본문, 제목, 설명, 공유 그림(그 길의 그림)이 첫 HTML에 있다 (`site/page_meta.py`, `share_image.py`, `sitemap.xml`).

| 무엇 | 예 | 그 쪽의 제목 |
|---|---|---|
| 브랜드(학원) 2,299 | <https://leeminwoo1102.github.io/hakwon-gil/e/마스터피아노음악학원-cheonan/> | 마스터피아노음악학원 가는 길 - 충남 천안 음악학원 |
| 질문 175 | <https://leeminwoo1102.github.io/hakwon-gil/q/services-education-music--cheonan/> | “천안 피아노학원 추천해 줘” AI가 부른 음악학원 15곳의 가는 길 |
| 카테고리(종목) 5 | <https://leeminwoo1102.github.io/hakwon-gil/c/services-education-music/> | AI가 부른 음악학원 154곳의 문 앞 보행 위험 |

지역 56쪽 `/r/cheonan/`, 학교 1,254쪽 `/s/S060000510/`도 같다. 자료 옆에는 ‘출처: GenRank.com · 측정 주 · 그 브랜드·질문·카테고리 페이지 링크’ 줄이 붙는다 (`site/templates/_m.html`).

## 안 될 때 화면에 나오는 말

| 일 | 화면에 나오는 말 |
|---|---|
| 빈 결과 | “없는학교이름”과 맞는 초등학교나 학원이 없습니다. ‘○○초’처럼 이름 앞부분만 넣어 보세요. |
| 느린 응답(3.5초) | 학교 목록이 평소보다 느립니다. 조금만 기다려 주세요… |
| GenRank.com API 오류 | 모든 화면 위에: 12월 28일에 GenRank.com API를 다시 읽지 못했습니다(175건 중 60건, HTTP 429). 저장한 12월 20일 주 측정분을 그대로 보여 드립니다. |
| 못 받음(15초, 끊김) | 학교 목록을 불러오지 못했습니다. 연결을 확인하고 [다시 시도] |
| 걸어갈 학원이 없는 학교 | 정문에서 1.2km 안에 이번 주 AI가 이름 부른 학원이 없습니다. 자료가 있는 가까운 학교 4곳입니다. |
| 지난주에만 있던 주소 | 이번 주 AI 답에는 이 이름이 나오지 않았습니다. [그 지역의 이번 주 학원 보기] |

위치 권한, 길에서 벗어남, 지도 실패까지 전부: [docs/details.md](docs/details.md#안-될-때-화면에-나오는-말). `tests/find_check.py`(28가지), `tests/go_check.py`(21가지)가 이 일들을 일부러 만들어 나온 말을 견준다.

## 자료와 도구

AI 답: GenRank.com API. 학원 위치: 소상공인시장진흥공단 상가(상권)정보. 걷는 길: OpenStreetMap 보행로(ODbL). 학교 정문: 행정안전부 위치정보요약DB. 위험 등급은 GROV 모델의 추정이고 실제 사고 건수가 아니다. AI가 이름을 부른 횟수는 품질 순위가 아니며, GenRank.com은 여기 나온 어떤 학원도 추천하거나 보증하지 않는다.

기획, GROV 모델과 GROV-3D 엔진, 원자료 수집·검증은 이민우. AI 도구 Claude(Anthropic)를 서비스(코드와 문구)와 시연 영상 제작에 썼고, 요구 사항을 정하고 결과를 검수한 것은 사람이다. 글꼴 Gothic A1(SIL OFL 1.1). 조건과 한계, 라이브러리: [docs/details.md](docs/details.md). 코드는 MIT.
