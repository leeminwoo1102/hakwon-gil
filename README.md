# 학원 가는 길

**AI가 추천한 학원까지, 아이가 걷는 길의 위험 구간을 보여 주고, 걸을 때는 30m 앞에서 휴대폰이 말로 알립니다.**

초등학교를 고르면, 이번 주 AI 6곳이 이름 부른 학원까지 정문에서 걷는 길을 50m 격자의 보행사고 위험 추정과 겹쳐 보여 주는 웹 서비스입니다. GenRank.com 개발·영상 공모전 2027 개발 트랙 참가작입니다.

- 서비스 https://leeminwoo1102.github.io/hakwon-gil/ · 시연 영상(2분 43초) https://youtu.be/KeMDPSYKMaw
- 쓰는 사람: 초등 저학년 학부모. AI에게 “○○ 태권도장 추천해 줘”라고 물어본 뒤, 상담을 예약하기 전에 엽니다. 학교를 고르면 그 학교의 결과(예: 대전둔산초는 28곳 중 26곳이 정문 300m 밖)가 먼저 나오고 → 종목이나 AI로 골라 → 학원을 눌러 가장 짧은 길과 돌아가는 길을 견주고 → ‘이제 할 일’ 버튼으로 넘어갑니다.
- **같이 걷기** https://leeminwoo1102.github.io/hakwon-gil/go/ — 그 길을 아이와 실제로 걸으면, 위험 상위 3% 구간 30m 앞과 들어설 때 휴대폰이 진동·소리와 말(“30미터 앞부터 사고 위험 구간입니다”)로 알립니다(위치는 기기 안에서만 씀). 걷지 않고 ‘미리 보기’로도 볼 수 있습니다.
- **GROV-3D 화면** https://leeminwoo1102.github.io/hakwon-gil/3d/ — 만든 사람이 먼저 만든 전국 보행 위험 3D 지도(Three.js) 위에, GenRank.com API로 받은 이번 주 ‘AI가 부른 학원’ 2,299곳과 거기까지 걷는 두 길을 얹었습니다(`view3d/overlay.js`).

[![GROV-3D 화면](view3d/preview.jpg)](https://leeminwoo1102.github.io/hakwon-gil/3d/)

## 이번 주(2026-12-20 주 측정) 데이터에서 나온 것

- **보호구역이 끝나는 곳에서 사고가 다시 늘고, AI가 추천한 학원은 대부분 그 바깥에 있습니다.** GROV 연구에서 초등학교 출입구 5,463곳 둘레의 보행사고 수준(같은 조건의 칸 = 1.0)은 50~158m 0.91~0.92, 250~600m 1.10~1.12. AI가 부른 학원의 **84.9%**가 정문에서 300m 밖에 있고, 걷는 길의 위험 상위 3% 구간 비율은 300m 안 16.4% → 밖 **21.3%**(`pipeline/facts.py` `zone()`).
- **AI 여러 곳이 함께 추천한 학원일수록 문 앞이 위험합니다.** 문 앞 75m 안에 위험 상위 3% 격자가 있는 비율: 1곳만 부른 학원 42.1%(1,794곳) → 4곳 이상 **61.5%**(52곳), 같은 지역·종목 전체 129,176곳은 40.6%(추세 z = 3.78).
- 걷는 길 4,783개 중 **65.9%**가 위험 상위 3% 구간을 지나고, 덜 위험한 길이 있는 2,553개는 **18m**(중앙값)만 돌면 그 구간이 44m 줄어듭니다.
- 길이 4개 이상인 학교 390곳 중 **207곳(53.1%)**은 길의 절반 이상이 같은 위험 한 칸(50m)에 모입니다 → [먼저 고칠 자리](https://leeminwoo1102.github.io/hakwon-gil/spots/)(`pipeline/spots.py`).
- AI 답은 주마다 바뀝니다: 이번 주 이름의 36.5%는 그 AI가 지난 3주 동안 부르지 않던 곳. 학교를 저장하면 다음 측정 뒤 새로 불린 곳·빠진 곳을 알려 주고, 달력에 넣으면 8주 동안 측정일 아침마다 알림이 옵니다(`/s/…/next.ics`).

## 쓰는 GenRank.com API 경로

| 경로 | 쓰임 |
|---|---|
| `GET /api/v2/regions?language=ko` | 측정 지역과, 지역마다 공개된 업종(leaf) 목록 |
| `GET /api/v2/questions/{leaf}--{region}/results?language=ko` | 지역 질문 하나에 대한 AI 6곳의 답 원문, 답에 나온 업체, AI별 최근 4주 언급 수(`cells_4w`), 측정 주(`week_start`) |

업종 5개(영어·수학·미술·음악학원, 태권도장) × 공개 지역 = 질문 175개. 키는 `GENRANK_API_KEY` 환경 변수에서만 읽고(`pipeline/fetch_genrank.py`), 저장소·화면·브라우저에는 없습니다.

## 실행 방법

```bash
pip install -r requirements.txt
cp .env.example .env              # GENRANK_API_KEY= 뒤에 키
python pipeline/weekly.py         # 새 주면 API 읽기 → 위치 → 걷는 길 → 비율 (work/*.json)
SITE_URL=http://localhost:8000/hakwon-gil python site/render.py   # 화면 → dist/ (work/*.json이 있어 키 없이도 됨)
python view3d/assemble.py && python site/share_image.py           # GROV-3D 화면, 공유 그림
for t in mobile view3d go lighthouse; do python tests/${t}_check.py; done   # 화면 점검 (playwright, Chrome)
mkdir -p /tmp/srv && ln -sfn "$PWD/dist" /tmp/srv/hakwon-gil && python -m http.server -d /tmp/srv 8000
```

## 휴대폰 화면

| 첫 화면 | 학교 | 두 길 견주기 | 이제 할 일 | 3D 지도 | 같이 걷기 |
|---|---|---|---|---|---|
| ![첫 화면](docs/mobile-1-search.jpg) | ![학원 목록](docs/mobile-2-school.jpg) | ![경로 비교](docs/mobile-3-walk.jpg) | ![이제 할 일](docs/mobile-5-next.jpg) | ![3D 지도](docs/mobile-4-map.jpg) | ![걸으면서 알림](docs/mobile-7-go.jpg) |

390·360·320px 폭 21개 화면을 잰 값(`tests/mobile_check.py` → `docs/mobile-report.md`): 가로 넘침 없음, 누르는 것 모두 44px 이상, 본문 16.5px·줄 간격 1.7, 가장 작은 글자 13px, 좌우 여백 16px, 한 열. Lighthouse 휴대폰 조건(`tests/lighthouse_check.py` → `docs/lighthouse-report.md`): 성능 99 · 접근성 100 · 권장 사항 100 · 검색 100, 화면 밀림(CLS) 0.004 이하.

`site/assets/style.css`: 색은 스쿨존에 있는 것만(흰 바탕·검정·스쿨존 노랑·아스팔트, 빨강은 위험 상위 3%에만). 그라데이션·그림자·둥근 카드·이모지 없이 굵은 선과 글자 크기로 구분합니다. 글꼴은 Gothic A1 하나. 화면에 나오는 1,059자만 남겨 스타일과 같이 보내므로(`site/typecut.py`) 글자가 늦게 바뀌며 화면이 밀리지 않습니다. 길은 한 줄로 편 띠 그림(`site/sketch.py`)으로 먼저 보여 줍니다.

```css
:root{
  --paper:#ffffff; --ink:#000000; --mute:#55595f; --rule:#d2d5d9; --field:#f1f2f4;
  --road:#1e2023; /* asphalt: the dark blocks */
  --sign:#ffd400; /* school-zone yellow */
  --hot:#de2016; /* top 3 % risk, nothing else */
  --warm:#ff8b00; /* top 7 % risk */
  --tap:44px; /* smallest thing a thumb has to hit */
}
@media (max-width:520px){
  body{font-size:16.5px}
  .find .row .btn,.act .btn{flex:1 1 100%} /* full-width actions, stacked */
}
```

## 코드에서 확인할 곳 (아래는 모두 발췌)

**데이터 옆의 GenRank.com 원본 링크와 측정 주** — 배포된 첫 화면의 HTML 그대로. 첫 화면 맨 위부터 학원(브랜드) `/e/`, 질문 `/q/`, 카테고리 `/c/` 페이지로, 안쪽 화면도 지역 `/r/`까지 같은 식으로 잇습니다(`site/templates/_m.html`).

```html
<p class="src">출처: <a href="https://www.genrank.com/ko-kr" rel="noopener">GenRank.com</a> · 2026년 12월 20일 주 측정 · 브랜드 페이지 <a href="https://www.genrank.com/ko-kr/e/%EC%95%84%ED%8A%B8%EC%95%A4%ED%95%98%ED%8A%B8-%EB%B6%80%EC%B2%9C%EC%86%8C%EC%82%AC-%EC%9B%90-%EB%AF%B8%EC%88%A0%ED%95%99%EC%9B%90-gg-bucheon" rel="noopener">genrank.com/ko-kr/e/아트앤하트-부천소사-원-미술학원-gg-bucheon</a> · 질문 페이지 <a href="https://www.genrank.com/ko-kr/q/services-education-art--gg-bucheon" rel="noopener">genrank.com/ko-kr/q/services-education-art--gg-bucheon</a></p>
```

**페이지마다 다른 제목 · 설명 · 공유 그림** — `site/page_meta.py`가 그 페이지의 숫자로 만듭니다. 3,795쪽에 겹치는 제목·설명 0건(`site/pages-report.md`). 학원 `/e/…/`, 종목 `/c/…/`, 지역 `/r/…/`도 따로 열리는 주소입니다. 배포된 값:

| 주소 | `<title>` | `og:image` (`/og/…`) |
|---|---|---|
| [학교](https://leeminwoo1102.github.io/hakwon-gil/s/S060000510/) | 대전둔산초등학교(대전광역시 서구)에서 걸어가는 AI 추천 학원 28곳 | `e0168daa0e95.png` |
| [질문](https://leeminwoo1102.github.io/hakwon-gil/q/services-education-art--gg-bucheon/) | “부천 미술학원 추천해 줘” AI가 부른 미술학원 32곳의 가는 길 | `9c306dbbe4f5.png` |
| [같이 걷기](https://leeminwoo1102.github.io/hakwon-gil/go/) | 같이 걷기 - 걸으면서 위험 구간 알림 | `340ca03d91a5.png` |

```python
    title = _t(f"{p['name']} 가는 길 - {where} {kind}")
    if best:
        s = best["short"]
        desc = (f"{p['name']}: 이번 주 AI {len(p['models'])}곳이 이름 부른 {where} {kind}. {best['schoolName']} 정문에서 {s['min']}분({s['len']}m), "
                f"사고 위험 상위 3% 구간 {s['l3']}m, 신호 없는 횡단 {s['unsig']}번.")
```

**빈 결과 · 느린 응답 · 오류를 화면에 알림** — `site/assets/app.js` 앞부분. API를 다 못 읽은 주에는 모든 화면 위에 받은 수와 HTTP 코드를 띄웁니다(`site/templates/base.html`).

```js
var slow = setTimeout(function () { say('학교 목록이 평소보다 느립니다. 조금만 기다려 주세요…'); }, 3500);
state.innerHTML = '학교 목록을 불러오지 못했습니다. 연결을 확인하고 <button type="button" class="btn" id="retry">다시 시도</button> 하거나 <a href="' + B + '/r/">지역 목록</a>에서 골라 주세요.';
if (!m.length) { hits.innerHTML = ''; say('“' + q.value + '”와 맞는 초등학교가 없습니다. ‘○○초’처럼 이름 앞부분만 넣어 보세요.'); return; }
```

**새 주 측정이 나오면 다시 읽기** — `.github/workflows/site.yml`의 `schedule: - cron: "10 1 * * *"`(매일 10:10 KST)이 `pipeline/weekly.py`를 돌립니다. 키는 저장소 Secret `GENRANK_API_KEY`에서만 읽습니다.

```python
    have, probe = stored()
    live, st = live_week(key, probe)
    if live == have and not force:
        sys.exit(SAME_WEEK)
    if sunday() and not force:
        sys.exit(POSTPONED)
    os.environ["GENRANK_RAW"] = str(ROOT / "raw" / live)
    if subprocess.call([sys.executable, str(HERE / "fetch_genrank.py")]) != 0:
        sys.exit(FAILED)
    for step in STEPS:
        subprocess.check_call([sys.executable, str(HERE / step)])
```

**같이 걷기: 걸으면서 알림** — `site/assets/app.js` 6. 휴대폰의 위치를 길 위의 가장 가까운 점에 올려, 위험 상위 3% 구간 30m 앞에서 한 번, 들어설 때 두 번 진동·소리로 알리고 같은 내용을 말로 읽습니다. 가짜 위치를 길 위에 놓아 가며 보는 점검(`tests/go_check.py` → `docs/go-report.md`)은 휴대폰 화면 점검과 함께 배포 전에 Actions에서 돕니다.

```js
    if (kind !== last) {                             /* 알림은 상태가 바뀔 때만: 30m 앞 한 번, 들어설 때 두 번, 구간을 지나면 짧게 */
      if (kind === 'near') buzz([200], 660, 1);
      else if (kind === 'hot') buzz([300, 120, 300], 880, 2);
      else if (last === 'hot' && (kind === 'ok' || kind === 'clear')) { buzz([80], 440, 1); words = '위험 구간을 지났습니다.'; }   /* 길 위에서 구간을 빠져나왔을 때만 */
      if (words) speak(words);
      last = kind;
    }
```

**GROV-3D 엔진에 GenRank.com 측정값 얹기** — `view3d/overlay.js`. 사이트가 만든 `data/p/{학원}.json`(AI별 최근 4주, 원본 주소, 걷는 길)을 읽어 엔진의 경로 리본으로 그리고, 옆 판에 원본 링크와 측정 주를 적습니다. 점검: `tests/view3d_check.py` → `docs/view3d-report.md`.

```js
  function drawWalk(place, route) {
    stopFly();
    ribbon.clear();
    sch = null;
    var s = viewOf('shortest', route.short, route.m[0]);
    var f = route.safe ? viewOf('safest', route.safe, route.m[1]) : null;
    var a = [s.polyline[0], s.polyline[1]], n = s.polyline.length;
    var b = [s.polyline[n - 2], s.polyline[n - 1]];
    cur = { place: place, route: route, short: s, safe: f, a: a, b: b };
    ribbon.setEndpoint('a', a);
    ribbon.setEndpoint('b', b);
    …
      src.appendChild(document.createTextNode('출처: GenRank.com · '));
      src.appendChild(link(GR + '/e/' + q.brand, 'genrank.com/ko-kr/e/' + q.brand));
```

## 폴더

`pipeline/` API 읽기와 계산(fetch_genrank → build_snapshot → geocode → routes → spots → facts, 묶어서 weekly) · `site/` 화면(render.py, page_meta.py, sketch.py, share_image.py, typecut.py, templates/, assets/) · `typeface/` 글꼴 원본과 라이선스 · `view3d/` GROV-3D 화면(overlay.js·overlay.css = GenRank 측정값과 길을 엔진에 얹는 코드, assemble.py, pack/ = 빌드된 엔진과 공개 데이터, README.md) · `work/` 저장한 주간 데이터 · `inputs/` 보행 그래프·상가 정보·학교 정문·GROV 연구 요약값(research.json) · `tests/` 휴대폰·3D·같이 걷기 화면 점검과 Lighthouse 점검 · `tools/` 입력 자료를 만든 한 번짜리 스크립트

## 데이터와 조건

| 데이터 | 출처와 수집 방법 | 조건 |
|---|---|---|
| AI 답변 | GenRank.com API v2 (키 발급 계정으로 호출) | 출처: GenRank.com 표기, 원본 링크, 측정 주. 순위·점수는 옮기지 않음 |
| 보행 위험 격자 | GROV 모델(이민우). 전국 50m 격자 상위 20% 619,675개의 등급(1~3)만 `inputs/cells.npz`에 둠 | 만든 사람의 연구 결과물(상위 3% 칸의 20.6%가 실제 사고다발지, 전체 평균의 12.2배). 연구 요약값은 `inputs/research.json`, 설명은 [계산 방법](https://leeminwoo1102.github.io/hakwon-gil/about/#grov). 다른 용도 재사용은 문의 |
| 보행망 | OpenStreetMap 한국 추출본(Geofabrik)을 보행 그래프로 가공 | © OpenStreetMap contributors, ODbL 1.0. `inputs/ped/*.bin`도 ODbL |
| 학원 위치 | 공공데이터포털 ‘소상공인시장진흥공단_상가(상권)정보’ 교육 업종 187,341곳 | 이용허락범위 제한 없음 |
| 초등학교 정문 | 행정안전부 ‘위치정보요약DB’의 출입구 중 학교 부지에 걸친 5,542개(2024-12) | 공개 제공 자료, 좌표만 사용 |
| 지도 | OpenFreeMap(positron), MapLibre GL JS | © OpenStreetMap contributors |
| GROV-3D 화면 | 엔진: GROV-3D(이민우, 공모전 전에 만든 것)의 빌드 묶음. 데이터: 격자 위치·등급, OpenStreetMap에서 만든 보행망·건물 타일(`view3d/pack/`) | 엔진 소스·모델 원점수·격자별 원자료는 싣지 않음. 타일은 ODbL 1.0 |

## 한계

- 위험 등급은 모델 추정이고 실제 사고 건수가 아닙니다(검증: PAI@1% 24.58 ± 3.64, 공간 5겹 교차검증). AI가 이름을 부른 횟수는 품질 순위가 아니며, GenRank.com은 여기 나온 어떤 학원도 추천하거나 보증하지 않습니다.
- AI가 부른 이름 5,636개 중 위치를 찾은 것은 2,451개(43.5%)입니다. 질문의 지역 밖에서만 같은 이름이 나온 291개는 다른 학원일 수 있어 뺐습니다. ‘성인 대상으로 보이는 곳’ 표시는 답의 문맥 낱말로 한 것이라 틀릴 수 있습니다. AI마다 다릅니다: Google AI Overviews가 부른 학원은 문 앞 상위 3% 비율이 52.3%, Naver AI Briefing은 42.1%.
- 걷는 시간은 초당 1m, 신호 대기 제외. 시간대·날씨·공사는 반영하지 않습니다. 보행망 자료가 끊겨 직선거리의 2.5배 넘게 도는 것으로 나온 길 105개(2.2%)는 화면에 그렇게 적고 예시로 쓰지 않습니다.

## 만든 사람과 도구

기획, GROV 보행 위험 모델, 원자료 수집·검증: 이민우. AI 도구 Claude(Anthropic)를 서비스(파이프라인·화면 코드와 문구)와 시연 영상 제작에 썼고, 요구 사항을 정하고 결과를 검수한 것은 사람입니다. GROV-3D 엔진(Three.js)은 이민우가 이 공모전 전에 만든 것이고, 이번에 새로 만든 것은 그 위에 GenRank.com 측정값을 얹는 부분입니다. 라이브러리: numpy, pyproj, Jinja2, Pillow, fontTools, Brotli, MapLibre GL JS, Three.js · 글꼴 Gothic A1(한양정보통신, SIL OFL 1.1). 코드는 MIT, 데이터는 위 표의 조건을 따릅니다.
