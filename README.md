# 학원 가는 길

**AI가 추천한 학원까지, 아이가 걷는 길의 위험 구간을 보여 줍니다.**

초등학교를 고르면, 이번 주 AI 6곳이 이름 부른 학원까지 정문에서 걷는 길을 50m 단위의 보행사고 위험 추정과 겹쳐 보여 주는 웹 서비스입니다. GenRank.com 개발·영상 공모전 2027 개발 트랙 참가작입니다.

- 서비스: https://leeminwoo1102.github.io/hakwon-gil/
- 시연 영상: https://youtu.be/AWzDaDBjB-w

## 누가, 언제 쓰나

초등 저학년 학부모가 AI에게 “○○ 영어학원 추천해 줘”라고 물어본 뒤, 상담을 예약하기 전에 엽니다.

1. 첫 화면에서 아이 학교 이름을 넣습니다.
2. 정문에서 1.2km 안, 이번 주 AI가 이름 부른 학원이 가까운 순으로 나옵니다. 종목, 순서, 성인 대상 제외를 고르면 목록이 바뀝니다.
3. 학원을 누르면 가장 짧은 길과 돌아가는 길을 약도와 표로 견줍니다: 걷는 시간, 사고 위험 상위 3%·7% 구간 길이, 횡단보도와 신호 없는 횡단 수.
4. 그 길에 맞춘 ‘물어볼 것’을 복사해 상담에 가져가거나, 3D 지도에서 따라 걸어 보거나, 카카오맵 길찾기로 넘어갑니다.
5. 학교를 저장해 두면 다음 주에 새로 불린 학원을 첫 화면에서 알려 줍니다.

## 휴대폰 화면

390px 폭에서 배포 주소를 그대로 찍은 화면입니다. 한 열 배치, 버튼·칩·메뉴·선택 상자는 높이 44px 이상, 표는 줄바꿈으로 줄어듭니다(`site/assets/style.css`).

| 학교 찾기 | 걸어갈 수 있는 학원 | 가장 짧은 길 대 돌아가는 길 | 3D 지도 |
|---|---|---|---|
| ![학교 검색](docs/mobile-1-search.jpg) | ![학원 목록](docs/mobile-2-school.jpg) | ![경로 비교](docs/mobile-3-walk.jpg) | ![3D 지도](docs/mobile-4-map.jpg) |

## 2026-12-20 주 측정분이 말하는 것

| | |
|---|---|
| 학교 정문 → AI가 부른 학원, 걷는 길 5,183개 중 가장 짧은 길이 사고 위험 상위 3% 구간을 지나는 비율 | **55.7%** |
| 덜 위험한 길이 따로 있는 2,739개 길에서 돌아가는 거리(중앙값) / 줄어드는 상위 3% 구간(중앙값) | **+29m / −70m** |
| 문 앞 75m 안에 상위 3% 격자가 있는 비율: AI가 부른 학원 2,741곳 대 같은 지역·종목 전체 학원 129,176곳 | **43.6% 대 40.6%** |
| 같은 비율, 종목별 (AI가 부른 곳 대 전체) | 미술 48.0 대 38.0 · 음악 49.1 대 35.9 · 수학 47.8 대 41.8 · 영어 42.3 대 40.7 · 태권도 23.5 대 36.2 |

AI가 부른 이름 5,636개 중 위치를 찾은 것은 2,741개(48.6%)입니다. 못 찾은 이름은 질문 페이지에 그대로 적혀 있습니다.

## 쓰는 GenRank.com API 경로

| 경로 | 쓰임 |
|---|---|
| `GET /api/v2/regions?language=ko` | 측정 지역과, 지역마다 공개된 업종(leaf) 목록 |
| `GET /api/v2/questions/{leaf}--{region}/results?language=ko` | 지역 질문 하나에 대한 AI 6곳의 답 원문, 답에 나온 업체, 최근 4주 언급 수 |

대상 업종: `services-education-english`, `-math`, `-art`, `-music`, `services-fitness-martial-arts` × 공개된 지역 = 질문 175개(주 1회 175건).

- 키는 `GENRANK_API_KEY` 환경 변수로만 읽습니다(로컬 `.env`, GitHub Actions 저장소 비밀값). 저장소·화면·브라우저에는 없습니다.
- 응답 원문(`raw/`)은 커밋하지 않습니다. 사이트에 필요한 것만 추려 `work/*.json`에 저장하고, 매주 월요일 03:10(KST)에 새 측정분으로 바꿉니다(`.github/workflows/site.yml`).
- 화면에서는 GenRank.com의 순위·점수를 옮기지 않고 “AI 몇 곳이 이 이름을 답에 넣었는가”만 쓰며, 데이터가 나오는 곳마다 원본 GenRank.com 페이지 링크와 측정 주를 붙입니다.
- 사이트 화면은 긁지 않습니다.

## 실행 방법

```bash
pip install -r requirements.txt
cp .env.example .env            # GENRANK_API_KEY= 뒤에 키를 넣습니다

# 입력 자료(보행 그래프, 상가 정보, 학교 정문)는 inputs/ 에 들어 있습니다

python pipeline/fetch_genrank.py     # GenRank.com API → raw/        (키 필요, 약 7분)
python pipeline/build_snapshot.py    # raw/ → work/snapshot.json     이름, 부른 AI, 동네 단서
python pipeline/geocode.py           # 이름 → 위치                    work/venues.json
python pipeline/routes.py            # 학교 정문 → 학원 걷는 길        work/routes.json
python pipeline/facts.py             # 비율과 분모                    work/facts.json

SITE_URL=http://localhost:8000/hakwon-gil python pipeline/build_site.py   # dist/
python pipeline/build_og.py                                                # 공유 이미지
mkdir -p /tmp/srv && ln -sfn "$PWD/dist" /tmp/srv/hakwon-gil && python -m http.server -d /tmp/srv 8000
```

`work/*.json`이 저장소에 들어 있으므로 키 없이도 `build_site.py`부터 실행하면 같은 화면이 나옵니다.

## 구조

```
pipeline/fetch_genrank.py   GenRank.com API 호출 (서버 쪽에서만)
pipeline/build_snapshot.py  답에서 이름·AI·동네 단서 추리기
pipeline/geocode.py         상가(상권)정보와 상호명 맞추기 (헷갈리면 넣지 않음)
pipeline/routes.py          보행망에서 최단·우회 경로, 위험 구간 길이
pipeline/facts.py           AI가 부른 곳 대 전체 학원 비교
pipeline/build_site.py      정적 HTML (학교·학원·질문·지역·종목별 주소), 지도용 JSON, sitemap
pipeline/build_og.py        페이지별 공유 이미지
pipeline/prep_inputs.py     GROV-3D 데이터 팩과 상가 DB에서 입력 자료 만들기 (만든 사람 PC에서 한 번)
site/                       템플릿, CSS, 브라우저 스크립트
work/                       저장한 주간 데이터
```

## 데이터와 조건

| 데이터 | 출처와 수집 방법 | 조건 |
|---|---|---|
| AI 답변 | GenRank.com API v2 (키 발급 계정으로 호출) | 출처: GenRank.com 표기, 원본 링크. 약관 3조 |
| 보행 위험 격자 | GROV 모델(이민우). 전국 50m 격자의 보행사고 다발 가능성 추정, 상위 20% 격자 619,675개의 등급(1~3)만 `inputs/cells.npz`에 둠. 점수와 원자료는 없음 | 만든 사람의 연구 결과물. 이 서비스 실행 목적 외 재사용은 문의 |
| 보행망 | OpenStreetMap 한국 추출본(Geofabrik `south-korea-latest.osm.pbf`)을 내려받아 보행 그래프로 가공 | © OpenStreetMap contributors, ODbL 1.0. 가공 그래프(`inputs/ped/*.bin`)는 이 저장소에 ODbL로 공개 |
| 학원 위치 | 공공데이터포털 ‘소상공인시장진흥공단_상가(상권)정보’ 파일의 교육 업종 187,341곳 | 이용허락범위 제한 없음 |
| 초등학교 정문 | 행정안전부 주소기반산업지원서비스 ‘위치정보요약DB’의 건물 출입구 중 학교 부지에 걸친 것(2024-12), 5,542개 | 공개 제공 자료. 좌표만 사용 |
| 지도 타일 | OpenFreeMap (positron), MapLibre GL JS | © OpenStreetMap contributors |

## 한계

- 위험 등급은 모델 추정이고 실제 사고 건수가 아닙니다(검증: PAI@1% 24.58 ± 3.64, 공간 5겹 교차검증).
- 이름으로 위치를 찾지 못한 학원(51.4%)은 계산에서 빠집니다.
- ‘성인 대상으로 보이는 곳’ 표시는 답의 문맥 낱말로 한 것이라 틀릴 수 있습니다.
- 걷는 시간은 초당 1m, 신호 대기 제외. 시간대·날씨·공사는 반영하지 않습니다.

## 만든 사람과 도구

- 기획, GROV 보행 위험 모델과 원자료 수집·검증: 이민우
- AI 도구: Claude(Anthropic). 서비스(파이프라인·화면 코드와 문구)와 시연 영상 제작에 썼고, 요구 사항을 정하고 결과를 검수한 것은 사람
- 라이브러리: numpy, pyproj, Jinja2, Pillow, MapLibre GL JS · 글꼴: Pretendard

코드는 MIT, 데이터는 위 표의 조건을 따릅니다.
