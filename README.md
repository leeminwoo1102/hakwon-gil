# 학원 가는 길

**AI가 추천한 학원까지, 아이가 걷는 길의 위험 구간을 보여 줍니다.**

초등학교를 고르면, 이번 주 AI 6곳이 이름 부른 학원까지 정문에서 걷는 길을 50m 단위의 보행사고 위험 추정과 겹쳐 보여 주는 웹 서비스입니다. GenRank.com 개발·영상 공모전 2027 개발 트랙 참가작입니다.

- 서비스: https://leeminwoo1102.github.io/hakwon-gil/
- 시연 영상: https://youtu.be/AWzDaDBjB-w

## 누가, 언제 쓰나

초등 저학년 학부모가 AI에게 “○○ 태권도장 추천해 줘”라고 물어본 뒤, 상담을 예약하기 전에 엽니다.

1. 첫 화면에서 아이 학교 이름을 넣거나, ‘바로 보기’의 학교를 누릅니다. 첫 화면 아래에는 이번 주 실제 길 하나가 결과 그대로 나와 있습니다.
2. 정문에서 1.2km 안, 이번 주 AI가 이름 부른 학원이 가까운 순으로 나옵니다. 종목, 순서, 성인 대상 제외를 고르면 목록이 바뀝니다.
3. 학원을 누르면 가장 짧은 길과 돌아가는 길을 약도와 표로 견줍니다: 걷는 시간, 사고 위험 상위 3%·7% 구간 길이, 횡단보도와 신호 없는 횡단 수.
4. ‘이제 할 일’ 버튼으로 3D 지도에서 따라 걷고, 그 길에 맞춘 ‘물어볼 것’을 복사하고, 카카오맵 길찾기로 넘어가고, 같이 정할 사람에게 보냅니다.
5. 학교를 저장해 두면 다음 주에 새로 불린 학원을 첫 화면에서 알려 줍니다.

## 무엇이 어디에 있나

| 하는 일 | 파일 |
|---|---|
| GenRank.com API 호출 (키는 환경 변수에서만) | `pipeline/fetch_genrank.py` |
| 새 주 측정이 나왔을 때만 다시 읽기 | `pipeline/weekly.py`, `.github/workflows/site.yml` |
| 답에서 이름·부른 AI·동네 단서 추리기 → 위치 → 걷는 길 → 비율 | `pipeline/build_snapshot.py` → `geocode.py` → `routes.py` → `facts.py` |
| 화면 만들기 (첫 HTML에 본문이 들어가는 정적 페이지) | `pipeline/build_site.py`, `site/templates/` |
| 페이지마다 다른 제목·설명·공유 그림 | `pipeline/page_meta.py`, `pipeline/build_og.py` |
| 길 하나의 화면: 약도 → 숫자 비교 → 물어볼 것 → 이제 할 일 | `site/templates/_walk.html` |
| ‘이제 할 일’ 버튼 동작 (복사·보내기·인쇄·해 본 것 체크) | `site/assets/actions.js`, 3D 지도는 `map3d.js` |
| 학교 찾기·저장한 학교 / 목록 고르기 | `site/assets/find.js` / `list.js` |
| GenRank.com 원본 링크 한 줄 | `site/templates/_m.html` |
| 스타일 (휴대폰 먼저) | `site/assets/style.css` |
| 휴대폰 화면 자동 점검과 그 결과 | `tests/mobile_check.py` → `docs/mobile-report.md` |

## 휴대폰 화면

휴대폰에서 먼저 쓰도록 만들었습니다. 배포 주소를 390px 폭으로 찍은 화면입니다.

| 첫 화면 | 걸어갈 수 있는 학원 | 가장 짧은 길 대 돌아가는 길 | 이제 할 일 | 3D 지도 |
|---|---|---|---|---|
| ![첫 화면](docs/mobile-1-search.jpg) | ![학원 목록](docs/mobile-2-school.jpg) | ![경로 비교](docs/mobile-3-walk.jpg) | ![이제 할 일](docs/mobile-5-next.jpg) | ![3D 지도](docs/mobile-4-map.jpg) |

그림을 못 보는 경우를 위해 같은 화면을 브라우저로 잰 값이 [`docs/mobile-report.md`](docs/mobile-report.md)에 있습니다(390px·360px, 화면 10개): 가로 넘침 없음, 누르는 것 전부 높이 44px 이상, 본문 16.5px·줄 간격 1.65, 가장 작은 글자 13px, 한 열, 한 줄 약 22자, 첫 화면 844px 안에 한 줄 설명·학교 입력 칸·바로 보기. 배포 전에 GitHub Actions가 같은 점검을 돌리고, 어기면 배포하지 않습니다.

색과 글자, 간격은 `site/assets/style.css` 맨 위의 토큰으로 정했습니다. 표지판처럼: 종이색, 먹, 스쿨존 노랑, 빨강은 위험 상위 3%에만. 그라데이션·그림자·둥근 카드·이모지는 쓰지 않고 2~3px 먹선과 글자 크기로 구분합니다.

```css
:root{
  --paper:#faf7f0; --ink:#15140f; --mute:#6a655a; --soft:#e4dfd2;
  --sign:#ffd400;            /* school-zone yellow: brand band, highlights, the school gate */
  --hot:#e5341f;             /* top 3 % risk — used for nothing else */
  --warm:#f3a712;            /* top 7 % risk */
  --s1:4px; --s2:8px; --s3:12px; --s4:16px; --s5:24px; --s6:44px;   /* spacing scale */
  --tap:44px;                /* smallest thing a thumb has to hit */
  --col:744px;               /* reading column */
}

.btn,button.chip{font:inherit;font-size:15px;font-weight:600;padding:10px 14px;border:2px solid var(--ink);background:#fff;color:var(--ink);
  cursor:pointer;text-decoration:none;border-radius:0;line-height:1.3;min-height:var(--tap);display:inline-flex;align-items:center;justify-content:center}

@media (max-width:520px){
  body{font-size:16.5px}
  .band{gap:0 14px}.band nav{gap:0 14px}
  .find .row .btn,.act .btn{flex:1 1 100%}          /* full-width actions, stacked */
  .next .btn{justify-self:stretch}
  .tbl.cmp th[scope=row]{width:34%}                 /* the comparison keeps its 3 columns, labels wrap */
  .tbl th,.tbl td{padding-right:6px}
  .walk{margin-left:-6px;margin-right:-6px;padding:14px 12px}   /* cards use the full width of the phone */
  .sketch{max-height:260px}
  #map{height:62vh}
  .rows .st{line-height:1.55}
}
```

정보 순서도 정해 두었습니다. 첫 화면은 한 줄 설명 → 학교 찾기 → 이번 주 실제 길 하나 → 이번 주 숫자. 길 하나는 약도 → 숫자 비교 → 물어볼 것 → 이제 할 일. 큰 숫자 옆에는 그 분모를 문장으로 적습니다. 넓은 화면(760px 이상)에서는 약도와 비교표가 두 열이 되고, 인쇄하면 고른 길 한 장만 나옵니다.

## 결과를 본 뒤 화면에서 이어지는 일

길마다 ‘이제 할 일’ 네 단계가 번호 붙은 버튼으로 있습니다. 학원 페이지의 모든 길과 첫 화면의 ‘이번 주 실제 길 하나’에 같은 조각(`site/templates/_walk.html`)을 씁니다.

```html
<ol class="next">
  <li><span>길을 눈으로 따라가 봅니다.</span><button type="button" class="btn pri" data-map="{{ p.pid }}" data-school="{{ r.school }}">3D 지도에서 따라 걷기</button></li>
  <li><span>위 질문을 들고 학원에 묻습니다.</span><button type="button" class="btn" data-copy>물어볼 것 복사</button></li>
  <li><span>아이와 실제로 걸어 봅니다.</span><a class="btn" href="https://map.kakao.com/link/to/{{ uq(p.name) }},{{ p.lat }},{{ p.lon }}" rel="noopener">카카오맵 길찾기로 열기</a></li>
  <li><span>같이 정할 사람에게 보냅니다.</span><button type="button" class="btn" data-share="…">이 길 보내기</button> <button type="button" class="btn" data-print>이 길만 인쇄</button></li>
</ol>
```

| 누르면 | 일어나는 일 | 코드 |
|---|---|---|
| 3D 지도에서 따라 걷기 | 그 자리에서 지도가 열리고 노란 점이 정문에서 학원까지 걷습니다. 위험 격자는 기둥으로 섭니다 | `map3d.js` `openMap` `draw` `walk` |
| 물어볼 것 복사 | 이 길의 숫자로 만든 질문(셔틀 정차 위치, 신호 없는 횡단 인솔 등)이 주소와 함께 복사됩니다 | `actions.js` `[data-copy]`, 글귀는 `build_site.py` `advice()` |
| 카카오맵 길찾기로 열기 | 학원을 도착지로 한 길찾기로 넘어갑니다 | 링크 |
| 이 길 보내기 · 이 길만 인쇄 | 휴대폰 공유 창(없으면 주소 복사) · 고른 길 한 장 인쇄 | `actions.js` `[data-share]` `[data-print]` |
| 해 본 것 체크 | ‘같이 걸어 봤다 · 건너는 곳을 정했다 · 셔틀을 물어봤다’를 기기에 기억하고 학교 목록에 ‘확인 2/3’으로 표시 | `actions.js` `hg.todo` |
| 이 학교 저장 | 다음 주 첫 화면에서 새로 불린 학원만 알려 줍니다 | `list.js`, `find.js` `hg.school` |

## GenRank.com 원본으로 가는 링크

데이터가 나오는 자리마다 그 데이터가 나온 바로 그 GenRank.com 페이지로 잇고, 옆에 측정 주를 적습니다. 링크 글자에 어느 페이지인지 씁니다(`site/templates/_m.html`).

```jinja
{% macro brand(slug, name=None) -%}
<a href="{{ GR }}/e/{{ uq(slug) }}" rel="noopener">GenRank.com {% if name %}‘{{ name }}’ {% endif %}브랜드 페이지</a>
{%- endmacro %}
{% macro question(slug, text=None) -%}
<a href="{{ GR }}/q/{{ slug }}" rel="noopener">GenRank.com 질문 페이지{% if text %} “{{ text }}”{% endif %}</a>
{%- endmacro %}
```

| 우리 화면 | 보여 주는 GenRank.com 데이터 | 옆에 붙는 원본 링크 |
|---|---|---|
| 첫 화면의 실제 길 | 어느 질문에 AI 몇 곳이 이 학원을 불렀는지 | `genrank.com/ko-kr/e/{업체}` 브랜드 페이지, `…/q/{질문}` 질문 페이지 |
| 첫 화면·종목 표의 줄마다 | 종목별 합계 | `…/c/{업종}` 카테고리 페이지 |
| 학원 `/e/{업체}/` | 부른 AI 이름, 4주 언급 수 | 브랜드 페이지와 질문 페이지 |
| 학교 `/s/{id}/` 목록의 줄마다 | AI 6곳 중 몇 곳이 불렀는지 | 줄마다 브랜드 페이지, 아래에 `…/r/{지역}` 지역 페이지 |
| 질문 `/q/{slug}/` | 질문 문장, 답에 나온 이름 전부 | 질문 페이지, 이름마다 브랜드 페이지, `…/c/{업종}/r/{지역}` |
| 지역 `/r/{지역}/` 표의 줄마다 | 질문별 부른 곳 수 | 줄마다 질문 페이지, 지역 페이지 |

GenRank.com의 순위와 점수는 옮기지 않고 “AI 몇 곳이 이 이름을 답에 넣었는가”만 씁니다. 문 앞 등급, 걷는 길, 비율은 이 서비스의 계산이라고 화면에 따로 적습니다.

## 주간 갱신과 오류 처리

응답은 저장해 두고 씁니다. 새 주 측정이 나오면 `pipeline/weekly.py`가 다시 읽습니다. `.github/workflows/site.yml`의 예약 설정입니다.

```yaml
on:
  push:
    branches: [main]
  schedule:
    - cron: "10 1 * * *"          # 01:10 UTC = 10:10 KST, 매일
  workflow_dispatch:
```

`weekly.py`가 하는 일:

1. 저장해 둔 측정 주(`work/snapshot.json`의 `week`)를 읽습니다.
2. 질문 하나만 물어 지금 측정 주(`week_start`)를 봅니다. 1건.
3. 같은 주면 끝냅니다. 새 주면 질문 175개를 다시 받아 위치·걷는 길·비율을 다시 계산하고 `work/*.json`을 커밋한 뒤 화면을 다시 만들어 배포합니다.
4. 일요일(하루 100건 한도)에 새 주가 보이면 다음 날로 미룹니다.
5. 429·5xx로 다 못 받으면 `work/status.json`에 받은 수와 HTTP 코드만 적고 지난 주 데이터를 그대로 둡니다. 모든 화면 맨 위에 “○월 ○일에 GenRank.com API를 다시 읽지 못했습니다(물은 n건 중 m건 받음, HTTP 코드)”가 뜨고(`site/templates/base.html`), 다음 실행에서 API가 답하면 지웁니다.

키는 저장소 Secret `GENRANK_API_KEY`에서만 읽고, Secret이 없는 실행은 API를 부르지 않습니다. 같은 순서를 키가 있는 컴퓨터에서 돌려 `work/*.json`을 푸시해도 되며, Secret을 등록하기 전인 지금은 만든 사람 컴퓨터의 월요일 예약 실행이 그렇게 갱신합니다.

화면에서 알리는 상태: 모든 화면 아래에 마지막으로 API를 다 읽은 날과 받은 질문 수 · 측정 주가 9일 넘게 묵으면 맨 위 알림(`core.js`) · 학교 목록 불러오는 중, 느림(3.5초), 실패(다시 시도 버튼), 맞는 학교 없음, 걸어갈 거리에 학원 없음, 위치 권한 거부(`find.js`) · 고른 조건에 맞는 학원 없음(`list.js`) · 지도 느림, 실패(`map3d.js`).

## 검색 노출

- 3,792쪽이 모두 미리 만든 HTML입니다. 본문이 첫 HTML에 들어 있고 `robots.txt`는 전부 허용, `sitemap.xml`에 모든 주소가 있습니다.
- 학원(브랜드) `/e/…/`, 질문 `/q/…/`, 종목(카테고리) `/c/…/`, 지역 `/r/…/`, 학교 `/s/…/`가 각각 따로 열리는 주소이고, 페이지마다 canonical과 BreadcrumbList 구조화 데이터가 있습니다.
- 제목·설명·공유 그림은 페이지마다 그 페이지의 데이터로 만듭니다. `pipeline/page_meta.py`에 페이지 종류마다 함수가 하나씩 있고(`place` `school` `question` `region` `category` `home`), `build_site.py`의 `emit()`이 `<title>`, `<meta name="description">`, `og:*`에 넣습니다. 공유 그림은 `build_og.py`가 같은 숫자로 페이지마다 한 장 그립니다.

```python
def place(p, best):
    """/e/{학원}/ — 학원(브랜드) 한 곳. best = 가장 가까운 학교에서 오는 길(없으면 None)."""
    kind = "·".join(p["leaves"])
    where = f"{p['regionLabel']} {p['dong']}".strip()
    title = _t(f"{p['name']} 가는 길 - {where} {kind}")
    if best:
        s = best["short"]
        desc = (f"{p['name']}: 이번 주 AI {len(p['models'])}곳이 이름 부른 {where} {kind}. {best['schoolName']} 정문에서 {s['min']}분({s['len']}m), "
                f"사고 위험 상위 3% 구간 {s['l3']}m, 신호 없는 횡단 {s['unsig']}번.")
        line3 = f"{best['schoolName']}에서 {s['min']}분 · 위험 상위 3% 구간 {s['l3']}m"
```

빌드할 때마다 겹치는 제목·설명이 없는지 세어 [`docs/pages-report.md`](docs/pages-report.md)에 적습니다: 이번 주 3,792쪽, 서로 다른 제목 3,792개, 서로 다른 설명 3,792개. 종류별 실제 제목과 설명이 한 줄씩 들어 있습니다.

## 2026-12-20 주 측정분이 말하는 것

| | |
|---|---|
| 학교 정문 → AI가 부른 학원, 걷는 길 4,782개 중 가장 짧은 길이 사고 위험 상위 3% 구간을 지나는 비율 | **56.1%** |
| 덜 위험한 길이 따로 있는 2,549개 길에서 돌아가는 거리(중앙값) / 줄어드는 상위 3% 구간(중앙값) | **+29m / −67m** |
| 문 앞 75m 안에 상위 3% 격자가 있는 비율: AI가 부른 학원 2,450곳 대 같은 지역·종목 전체 학원 129,176곳 | **44.6% 대 40.6%** (z = 4.0) |
| 같은 비율, 종목별 (AI가 부른 곳 대 전체) | 미술 48.6 대 38.0 · 음악 50.6 대 35.9 · 수학 48.9 대 41.8 · 영어 43.2 대 40.7 · 태권도 24.6 대 36.2 |
| 지역으로 가면 더 벌어짐 | 산본 100.0 대 68.7 · 분당 67.3 대 41.0 · 강남 97.3 대 72.3 · 거꾸로: 마포 53.3 대 61.5 |

AI가 부른 이름 5,636개 중 위치를 찾은 것은 2,450개(43.5%)입니다. 질문의 지역 밖에서만 같은 이름이 나온 292개는 다른 학원일 수 있어 뺐습니다. 못 찾은 이름은 질문 페이지에 그대로 적혀 있습니다.

## 쓰는 GenRank.com API 경로

| 경로 | 쓰임 |
|---|---|
| `GET /api/v2/regions?language=ko` | 측정 지역과, 지역마다 공개된 업종(leaf) 목록 |
| `GET /api/v2/questions/{leaf}--{region}/results?language=ko` | 지역 질문 하나에 대한 AI 6곳의 답 원문, 답에 나온 업체, 최근 4주 언급 수, 측정 주(`week_start`) |

대상 업종: `services-education-english`, `-math`, `-art`, `-music`, `services-fitness-martial-arts` × 공개된 지역 = 질문 175개. 새 주마다 176건, 그 밖의 날은 확인 1건입니다.

- 키는 `GENRANK_API_KEY` 환경 변수로만 읽습니다(내 컴퓨터는 `.env`, GitHub Actions는 저장소 Secret). 저장소·화면·브라우저에는 없습니다.
- 응답 원문(`raw/`)은 커밋하지 않습니다. 화면에 필요한 것만 추려 `work/*.json`에 저장합니다.
- 사이트 화면은 긁지 않습니다.

## 실행 방법

```bash
pip install -r requirements.txt
cp .env.example .env            # GENRANK_API_KEY= 뒤에 키를 넣습니다

python pipeline/weekly.py            # 새 주가 나왔으면 아래 다섯 단계를 차례로 돌립니다 (키 필요)
#   python pipeline/fetch_genrank.py     GenRank.com API → raw/          약 7분
#   python pipeline/build_snapshot.py    raw/ → work/snapshot.json       이름, 부른 AI, 동네 단서
#   python pipeline/geocode.py           이름 → 위치                      work/venues.json
#   python pipeline/routes.py            학교 정문 → 학원 걷는 길          work/routes.json
#   python pipeline/facts.py             비율과 분모                      work/facts.json

SITE_URL=http://localhost:8000/hakwon-gil python pipeline/build_site.py   # dist/
python pipeline/build_og.py                                                # 공유 그림
python tests/mobile_check.py                                               # 휴대폰 화면 점검 (pip install playwright, Chrome)
mkdir -p /tmp/srv && ln -sfn "$PWD/dist" /tmp/srv/hakwon-gil && python -m http.server -d /tmp/srv 8000
```

`work/*.json`과 입력 자료(`inputs/`)가 저장소에 들어 있으므로 키 없이도 `build_site.py`부터 실행하면 같은 화면이 나옵니다. `tools/prep_inputs.py`는 GROV-3D 데이터 팩과 상가 DB에서 `inputs/`를 만든 한 번짜리 스크립트입니다.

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
- 이름으로 위치를 찾지 못한 학원(56.5%)은 계산에서 빠집니다. 틀린 곳을 붙이느니 빼는 쪽을 골랐습니다.
- ‘성인 대상으로 보이는 곳’ 표시는 답의 문맥 낱말로 한 것이라 틀릴 수 있습니다.
- 걷는 시간은 초당 1m, 신호 대기 제외. 시간대·날씨·공사는 반영하지 않습니다.

## 만든 사람과 도구

- 기획, GROV 보행 위험 모델과 원자료 수집·검증: 이민우
- AI 도구: Claude(Anthropic). 서비스(파이프라인·화면 코드와 문구)와 시연 영상 제작에 썼고, 요구 사항을 정하고 결과를 검수한 것은 사람
- 라이브러리: numpy, pyproj, Jinja2, Pillow, MapLibre GL JS · 글꼴: Pretendard

코드는 MIT, 데이터는 위 표의 조건을 따릅니다.
