# 학원 가는 길

**AI가 추천한 학원까지, 아이가 걷는 길의 위험 구간을 보여 주고, 걸을 때는 30m 앞에서 휴대폰이 말로 알립니다.**

초등학교를 고르면, 이번 주 AI 6곳이 이름 부른 학원까지 정문에서 걷는 길을 50m 격자의 보행사고 위험 추정과 겹쳐 보여 주는 웹 서비스입니다. AI 추천 순위를 다시 보여 주는 것이 아니라, 추천받은 학원까지 아이가 걸어갈 길을 따져 보고 그 길을 같이 걸어 주는 도구입니다. GenRank.com 개발·영상 공모전 2027 개발 트랙 참가작입니다.

- 서비스 https://leeminwoo1102.github.io/hakwon-gil/ · 시연 영상(1분 9초) https://youtu.be/fc6cQzbu978
- **쓰는 사람**: 초등 저학년 학부모. AI에게 “○○ 태권도장 추천해 줘”라고 물어본 뒤, 상담을 예약하기 전에 엽니다.
- **AI의 답에 없는 것**: 이번 주 AI 6곳이 학원 추천 질문 175개에 내놓은 답 **1,048편**을 문장으로 나눠 세면, 309편이 셔틀·차량을, 125편이 ‘동선’을 말하지만 길에서 건너는 곳(횡단보도·신호등·건널목·보호구역·스쿨존·교통사고)을 말한 답은 **한 편도 없습니다**. 부모에게 직접 걸어 보라고 한 답이 1편입니다. 이 서비스는 그 걸음보다 먼저 볼 것을 보여 줍니다(`pipeline/said.py` → 첫 화면 `#said`와 질문 페이지마다).
- **첫 화면에서 바로**: 한 줄 설명 아래에 입력 칸(390×844 화면 높이의 37% 안)과, 글자를 치지 않고 **한 번 누르는 ‘이 길 미리 걸어 보기’**(80% 안)가 같이 있습니다. 누르면 이번 주 실제 길 하나(오마초등학교 → 후곡씨앤씨미술학원, 431m)를 따라가며 휴대폰이 진동하고 “30미터 앞부터 사고 위험 구간입니다”라고 말합니다. 입력 칸은 학교 이름 두 글자, 학원 이름, AI에게 물은 말(“일산 미술학원”), **AI에게 받은 답을 통째로 붙여 넣은 글**을 받고(글에 나온 그 지역 학원을 찾아 걷는 길로 보냄), ‘내 위치’, 한 번 누르는 ‘AI에게 받은 답 예시 넣어 보기’, 다른 학교 바로 보기도 됩니다. 넣을 만한 글을 실제로 넣어 보는 점검 21가지(`tests/find_check.py` → `docs/find-report.md`).
- **결과와 이어서 할 일**: 학교를 고르면 가는 길 전부를 그린 그림과 결과(대전둔산초: 28곳 중 26곳이 정문 300m 밖) → 학원을 눌러 가장 짧은 길과 돌아가는 길을 견주고 → ‘이제 할 일’ 버튼(3D에서 따라가기, 학원에 물어볼 것 복사, 보내기, 인쇄). 실제로 걸을 때는 **같이 걷기** https://leeminwoo1102.github.io/hakwon-gil/go/ 가 위험 상위 3% 구간 30m 앞과 들어설 때 진동·소리·말로 알립니다(위치는 기기 안에서만).
- **다시 올 이유**: AI 답은 주마다 바뀝니다(이번 주 이름의 36.5%는 그 AI가 지난 3주 동안 부르지 않던 곳). 학교를 저장하면 다음에 열 때 첫 화면 맨 위, 학교 찾기보다 먼저 ‘저장한 뒤 새로 불린 학원’이 나옵니다. 걷던 길은 기기에 기억해, 그 학원이 다음 주 답에서 빠져도 ‘다시 걷기’가 됩니다. 달력에 넣으면 8주 동안 측정일 아침에 알림(`/s/…/next.ics`).
- **GROV-3D** https://leeminwoo1102.github.io/hakwon-gil/3d/ — 만든 사람이 먼저 만든 전국 보행 위험 3D 지도(Three.js)에 이번 주 ‘AI가 부른 학원’ 2,299곳과 걷는 두 길을 얹었습니다(`view3d/overlay.js`).
- **먼저 고칠 자리** https://leeminwoo1102.github.io/hakwon-gil/spots/ — AI 추천 학원으로 가는 길이 가장 많이 겹치는 위험 칸(50m)을 찾아 ‘건의 문구 복사 → 안전신문고’로 잇습니다. 길이 4개 이상인 학교 390곳 중 207곳은 길의 절반 이상이 한 칸에 모입니다(`pipeline/spots.py`).

| 첫 화면에서 한 번 누르면 (2026-12-20 주의 길, 2배 빠르게 돌린 그림) | 같은 길을 GROV-3D에서 |
|---|---|
| [![첫 화면의 ‘이 길 미리 걸어 보기’: 길을 따라가며 판이 30m 앞에서 노랑, 위험 구간에서 빨강으로 바뀐다](docs/demo.gif)](https://leeminwoo1102.github.io/hakwon-gil/) | [![GROV-3D 화면](view3d/preview.jpg)](https://leeminwoo1102.github.io/hakwon-gil/3d/) |

## 이번 주(2026-12-20 주 측정) 데이터에서 나온 것

- **AI는 학원을 추천하면서 길에서 건너는 곳을 말하지 않습니다.** 답 1,048편 가운데 셔틀·차량 309편(29.5%), ‘동선’ 125편(11.9%), 길의 안전 26편(2.5%, 그중 21편이 Gemini 3.5 Flash-Lite 한 곳), 횡단보도·신호등·건널목·보호구역·스쿨존·교통사고 **0편**. 어느 AI에게 묻느냐에 따라 길 이야기를 듣기도 하고 못 듣기도 합니다(`pipeline/said.py`, 센 낱말과 한계는 [계산 방법](https://leeminwoo1102.github.io/hakwon-gil/about/#said)).
- **보호구역이 끝나는 곳에서 사고가 다시 늘고, AI가 추천한 학원은 대부분 그 바깥에 있습니다.** GROV 연구에서 초등학교 출입구 5,463곳 둘레의 보행사고 수준(같은 조건의 칸 = 1.0)은 50~158m 0.91~0.92, 250~600m 1.10~1.12. AI가 부른 학원의 **84.9%**가 정문에서 300m 밖에 있고, 걷는 길의 위험 상위 3% 구간 비율은 300m 안 16.4% → 밖 **21.3%**(`pipeline/facts.py`).
- **AI 여러 곳이 함께 추천한 학원일수록 문 앞이 위험합니다.** 문 앞 75m 안에 위험 상위 3% 격자가 있는 비율: 1곳만 부른 학원 42.1%(1,794곳) → 4곳 이상 **61.5%**(52곳), 같은 지역·종목 전체 129,176곳은 40.6%(추세 z = 3.78). 이름이 다른 답을 한 자리로 합친 130곳을 빼고 세어도 41.9% → 63.6%입니다(z = 3.34).
- 걷는 길 4,783개 중 **65.9%**가 위험 상위 3% 구간을 지나고, 덜 위험한 길이 있는 2,553개는 **18m**(중앙값)만 돌면 그 구간이 44m 줄어듭니다.

## 쓰는 GenRank.com API 경로와 주간 갱신

| 경로 | 쓰임 |
|---|---|
| `GET /api/v2/regions?language=ko` | 측정 지역과, 지역마다 공개된 업종(leaf) 목록 |
| `GET /api/v2/questions/{leaf}--{region}/results?language=ko` | 지역 질문 하나에 대한 AI 6곳의 답 글(`response_text`: 가는 길을 말한 답을 셈), 답에 나온 업체(`entities`: 학원 이름과 위치), AI별 최근 4주 언급 수(`cells_4w`), 측정 주(`week_start`) |

업종 5개(영어·수학·미술·음악학원, 태권도장) × 공개 지역 = 질문 175개. 키는 `GENRANK_API_KEY` 환경 변수에서만 읽습니다(`pipeline/fetch_genrank.py`). 저장소·화면·브라우저에는 없습니다.

**응답은 저장해 두고 쓰고, 새 주 측정이 나왔을 때만 다시 읽습니다.** `.github/workflows/site.yml`의 `cron: "10 1 * * *"`(매일 10:10 KST)이 `pipeline/weekly.py`를 돌려, 질문 1건으로 측정 주만 확인하고 저장한 주와 같으면 끝냅니다. 새 주면 175개를 다시 받아 `work/*.json`을 커밋하고 화면을 다시 만듭니다(읽은 주: `work/weeks.json`). 이 순서를 가짜 API에 붙여 실제로 돌리는 점검 9가지(`tests/weekly_check.py` → `docs/weekly-report.md`: 같은 주 1건 · 새 주 177건과 답 글 다시 세기 · 일요일 미룸 · 실패하면 지난 주 유지와 화면 알림 · 한도 초과 뒤 이어 받기).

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
```

**실제로 돈 기록.** 아래는 GitHub Actions가 예약(schedule)으로 돌린 실행이고, 주는 그 실행 로그에 `pipeline/weekly.py`가 적은 값입니다(`stored week … · live week …`). 예약 시각은 10:10 KST인데 GitHub가 늦게 시작해 실제로 돈 때는 아래와 같습니다.

| 확인한 때 (KST) | 저장한 주 | GenRank.com의 최신 주 | 한 일 | 실행 기록 |
|---|---|---|---|---|
| 12월 24일 16:20 | 2026-12-20 | 2026-12-20 | 같은 주: 질문 1건만 묻고 끝냄, 다시 읽지 않음 | [51534902222](https://github.com/leeminwoo1102/hakwon-gil/actions/runs/51534902222) |
| 12월 23일 16:08 | 2026-12-20 | 2026-12-20 | 같은 주: 질문 1건만 묻고 끝냄, 다시 읽지 않음 | [51272838222](https://github.com/leeminwoo1102/hakwon-gil/actions/runs/51272838222) |

## 실행 방법

```bash
pip install -r requirements.txt && cp .env.example .env   # .env 의 GENRANK_API_KEY= 뒤에 키
python pipeline/weekly.py         # 새 주면 API → 답 글에서 가는 길 세기 → 위치 → 걷는 길 → 비율 (work/*.json)
SITE_URL=http://localhost:8000/hakwon-gil python site/render.py && python view3d/assemble.py   # 화면 → dist/ (키 없이도 됨)
for t in weekly find mobile go view3d; do python tests/${t}_check.py; done   # 점검 (playwright)
mkdir -p /tmp/srv && ln -sfn "$PWD/dist" /tmp/srv/hakwon-gil && python -m http.server -d /tmp/srv 8000
```

## 휴대폰 화면과 디자인

브라우저에 그려진 화면을 잰 값입니다(`tests/mobile_check.py` → `docs/mobile-report.md`, 어기면 배포하지 않음). 390·360·320px 24개 화면: 가로 넘침 없음, 누르는 것 모두 44px 이상, 본문 16.5px·줄 간격 1.7, 가장 작은 글자 13px. Lighthouse 휴대폰: 성능 99~100 · 접근성 100 · 권장 사항 100 · 검색 100.

| 첫 화면의 같은 요소 | 390×844 휴대폰 | 1280×800 책상 |
|---|---|---|
| 한 줄 설명 | 28px·900, 폭 358 | 46px·900, 폭 607 |
| 학교 입력 칸 | y 255(화면 높이의 37% 안), 폭 232 × 높이 60 | y 354, 폭 368 × 높이 60 |
| ‘내 위치’ 버튼 | 입력 칸 오른쪽 같은 줄(x 275) | 입력 칸 오른쪽 같은 줄 |
| ‘이 길 미리 걸어 보기’ | 입력 칸 아래 y 632(화면 높이의 80% 안), 폭 358 × 높이 44 | 입력 칸 옆 오른쪽 열 y 341(화면 높이의 48% 안) |
| GROV-3D 그림 | 글 아래, 화면 끝에서 끝까지(폭 390) | 오른쪽 열, 미리 걸어 보기 아래(폭 513) |
| 길 카드 | 1열: 띠 → 약도 → 비교표 | 2열: 약도 옆에 비교표 |
| 좌우 여백 | 16px | 60px |

흔한 꾸밈도 그려진 요소 4,715개의 계산된 스타일로 셉니다: 그라데이션 0 · 그림자 0 · 흐림(유리) 0 · 둥근 상자 0 · 한쪽 색 띠 상자 0 · 이모지 0, 바탕색 7가지. 색은 스쿨존에 있는 것만(빨강은 위험 상위 3%에만), 글꼴은 Gothic A1 하나, 구분은 굵은 선과 글자 크기로 합니다(`site/assets/style.css`). 첫 화면과 같이 걷기 화면은 이 규칙을 HTML 안에 넣어 요청 한 번으로 그립니다(길 위에서 연결이 나빠도 꾸밈이 깨지지 않게). HTML 머리의 `<style>`에는 첫 화면에 보이는 것의 규칙 10,441자만 두고(`site/critical.py`가 고름), 전체 규칙은 같은 HTML의 맨 끝에 둡니다. 그래서 한 줄 설명과 학교 입력 칸이 HTML의 13,729바이트째부터 나옵니다. 머리의 규칙만으로 그린 첫 화면이 전체 규칙으로 그린 것과 한 픽셀도 다르지 않은지 7가지 크기에서 찍어 견주고, 다르면 배포하지 않습니다(`tests/mobile_check.py`).

```css
:root{
  --paper:#ffffff; --ink:#000000; --mute:#55595f; --rule:#d2d5d9; --field:#f1f2f4;
  --road:#1e2023; /* asphalt: the dark blocks */
  --sign:#ffd400; /* school-zone yellow */
  --hot:#de2016; /* top 3 % risk, nothing else */
  --warm:#ff8b00; /* top 7 % risk */
  --s1:4px; --s2:8px; --s3:12px; --s4:16px; --s5:24px; --s6:48px; /* spacing scale */
  --tap:44px; /* smallest thing a thumb has to hit */
}
body{margin:0;background:var(--paper);color:var(--ink);
  font:400 17px/1.7 "Gothic A1","Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif;
  word-break:keep-all;overflow-wrap:anywhere}
h1{font-size:clamp(28px,6.8vw,46px);line-height:1.16;letter-spacing:-.045em;margin:var(--s2) 0 var(--s4);font-weight:900;text-wrap:balance}
h2{font-size:23px;line-height:1.3;letter-spacing:-.03em;margin:var(--s6) 0 var(--s3);padding-top:14px;border-top:4px solid var(--ink);font-weight:900;text-wrap:balance}
@media (max-width:520px){
  body{font-size:16.5px}
}
@media (min-width:1180px){ /* first screen on a desk: the school field on the left, one real walk to press and its 3D view on the right */
  .home main>.hero{max-width:none;display:grid;grid-template-columns:minmax(0,13fr) minmax(0,11fr);gap:0 40px;align-items:start}
  .hero>.try{grid-column:2;grid-row:1/span 4;margin-top:var(--s2)}
  .home main>section:not(.hero){display:grid;grid-template-columns:minmax(0,4fr) minmax(0,9fr) … }
}
```

## 따로 열리는 주소와 페이지별 제목 · 설명 · 공유 그림

브랜드(학원) 2,299 · 질문 175 · 카테고리(종목) 5 · 지역 56 · 학교 1,254쪽이 저마다 따로 열리는 정적 HTML입니다(`sitemap.xml`). 질문 175개는 `/q/` 한 표에서 모두 갈 수 있고(질문마다 AI가 부른 학원 수와 가는 길을 말한 답 수), 학원은 질문·지역·학교 화면에서 이어집니다. 제목·설명·공유 그림은 `site/page_meta.py`가 그 페이지의 숫자로 만들고(겹침 0건), 학교·학원의 공유 그림에는 그 길의 그림을 넣습니다(`site/share_image.py`). 배포 뒤 Actions가 종류마다 3개씩 실제로 열어 HTTP 200·제목·canonical·공유 그림을 확인하고(`tests/live_check.py` → `docs/live-report.md`, 22개 모두 열림), 새 주 측정이 들어온 배포면 바뀐 주소를 IndexNow로 Naver·Bing에 알립니다(`tools/indexnow.py`).

| 종류 | 주소 | `<title>` | `og:image` |
|---|---|---|---|
| 브랜드(학원) | <https://leeminwoo1102.github.io/hakwon-gil/e/마스터피아노음악학원-cheonan/> | 마스터피아노음악학원 가는 길 - 충남 천안 음악학원 | `69f67d56ab15.png` |
| 질문 | <https://leeminwoo1102.github.io/hakwon-gil/q/services-education-music--cheonan/> | “천안 피아노학원 추천해 줘” AI가 부른 음악학원 15곳의 가는 길 | `c2a4b9a2a8e6.png` |
| 카테고리(종목) | <https://leeminwoo1102.github.io/hakwon-gil/c/services-education-music/> | AI가 부른 음악학원 154곳의 문 앞 보행 위험 | `a1d7dfd21029.png` |
| 지역 | <https://leeminwoo1102.github.io/hakwon-gil/r/cheonan/> | 충남 천안 AI 추천 학원 가는 길 - 초등학교 25곳 기준 | `221b7dfcc49b.png` |
| 학교 | <https://leeminwoo1102.github.io/hakwon-gil/s/S060000510/> | 대전둔산초등학교(대전광역시 서구)에서 걸어가는 AI 추천 학원 28곳 | `e0168daa0e95.png` |

## 코드에서 확인할 곳 (아래는 모두 발췌)

**빈 결과 · 느린 응답 · 오류를 화면에 알림** — `site/assets/app.js`. 걸어갈 학원이 없는 학교는 막다른 길로 두지 않고 자료가 있는 가까운 학교를 보여 줍니다. API를 다 못 읽은 주에는 모든 화면 위에 받은 수와 HTTP 코드를 띄웁니다(`site/templates/base.html`).

```js
var slow = setTimeout(function () { say('학교 목록이 평소보다 느립니다. 조금만 기다려 주세요…'); }, 3500);
state.innerHTML = '학교 목록을 불러오지 못했습니다. 연결을 확인하고 <button type="button" class="btn" id="retry">다시 시도</button> 하거나 <a href="' + B + '/r/">지역 목록</a>에서 골라 주세요.';
say(pasted ? '넣은 글에서 초등학교나 이번 주 AI가 부른 학원 이름을 찾지 못했습니다. 학교 이름 앞부분만 넣어 보세요.'
: '“' + raw + '”' + wa(raw) + ' 맞는 초등학교나 학원이 없습니다. ‘○○초’처럼 이름 앞부분만 넣어 보세요.');
if (near.length) { show(near, why + '자료가 있는 가까운 학교 ' + near.length + '곳입니다.'); return; }
```

**데이터 옆의 GenRank.com 원본 링크와 측정 주** — 배포된 첫 화면의 HTML(주소의 한글은 읽기 쉽게 풀어 적음). 첫 화면 맨 위부터 브랜드 `/e/`, 질문 `/q/`, 카테고리 `/c/` 페이지로, 안쪽 화면은 지역 `/r/`까지 같은 식으로 잇습니다(`site/templates/_m.html`).

```html
<p class="src">출처: <a href="https://www.genrank.com/ko-kr">GenRank.com</a> · 2026년 12월 20일 주 측정 · 브랜드 페이지 <a href="https://www.genrank.com/ko-kr/e/후곡씨앤씨미술학원-gg-ilsan">genrank.com/ko-kr/e/후곡씨앤씨미술학원-gg-ilsan</a> · 질문 페이지 <a href="https://www.genrank.com/ko-kr/q/services-education-art--gg-ilsan">genrank.com/ko-kr/q/services-education-art--gg-ilsan</a> · 길과 위험 등급은 이 사이트의 계산</p>
```

**답 글에서 가는 길을 말한 답 세기** — `pipeline/said.py`. API가 주는 답 글을 문장으로 나눠 아래 낱말이 나온 답을 셉니다(‘길의 안전’은 한 문장에 `SAFE`와 `WAY`가 함께). 답 글은 저장하지 않고 낱말별 답 수와 옮겨 적을 문장 3개 이하만 `work/said.json`에 남깁니다.

```python
WALKW = r"도보(?!다)|걸어서|걸어\s?[가갈다보]|걷는|걸을"          # ‘속도보다 · 진도보다’의 ‘도보’는 뺀다
WAYW = r"동선|통학|등하원|등·하원|등하교|등원|하원|하교|귀가|혼자\s?다니|오가|오갈|" + WALKW
PAT = {
    "car": re.compile(r"셔틀|차량\s?운행|차량\s?운영|차량\s?지원|통학\s?차량|통학\s?버스|학원\s?차량|등하원\s?차량|픽업|승하차"),
    "route": re.compile(r"동선"),
    "walk": re.compile(WALKW),
    "spot": re.compile(r"횡단보도|신호등|건널목|보호구역|스쿨존|교통사고|찻길|(?<!체)육교"),
    "tryit": re.compile(r"직접\s?걸어|걸어\s?보"),
}
SAFE, WAY = re.compile(r"안전|위험"), re.compile(WAYW)
```

**같이 걷기와 첫 화면의 미리 걸어 보기** — `site/assets/app.js` 6. 휴대폰의 위치를 길 위의 가장 가까운 점에 올려, 위험 상위 3% 구간 30m 앞에서 한 번, 들어설 때 두 번 진동·소리로 알리고 같은 내용을 말로 읽습니다. 가짜 위치를 길 위에 놓아 가며 보는 점검 21가지(`tests/go_check.py` → `docs/go-report.md`)가 배포 전에 Actions에서 돕니다.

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

## 화면

| 첫 화면 | AI가 말한 길 | 학교 | 두 길 견주기 | 이제 할 일 | 3D 지도 | 같이 걷기 |
|---|---|---|---|---|---|---|
| ![첫 화면: 한 줄 설명 아래 노란 학교 찾기 상자, 그 아래 이번 주 실제 길의 띠와 ‘이 길 미리 걸어 보기’](docs/mobile-1-search.jpg) | ![AI마다 가는 길을 말한 답 수 표](docs/mobile-8-said.jpg) | ![학교: 가는 길 전부를 그린 그림과 학원 목록](docs/mobile-2-school.jpg) | ![길 띠, 약도, 가장 짧은 길과 돌아가는 길 비교표](docs/mobile-3-walk.jpg) | ![이제 할 일 버튼 네 단계](docs/mobile-5-next.jpg) | ![위험 격자 기둥 위의 걷는 길](docs/mobile-4-map.jpg) | ![걸으면서 알림: 빨간 판과 길 띠](docs/mobile-7-go.jpg) |

## 폴더

`pipeline/` API 읽기와 계산(fetch_genrank → build_snapshot → said → geocode → routes → spots → facts, 묶어서 weekly) · `site/` 화면(render.py, page_meta.py, sketch.py, share_image.py, typecut.py, templates/, assets/) · `typeface/` 글꼴 원본과 라이선스 · `view3d/` GROV-3D 화면(overlay.js·overlay.css = GenRank 측정값과 길을 엔진에 얹는 코드, assemble.py, pack/ = 빌드된 엔진과 공개 데이터, README.md) · `work/` 저장한 주간 데이터 · `inputs/` 보행 그래프·상가 정보·학교 정문·GROV 연구 요약값(research.json) · `tests/` 주간 갱신·첫 화면 입력 칸·휴대폰 화면·같이 걷기·3D 화면·Lighthouse 점검과 배포된 주소 열어 보기 · `tools/` 입력 자료를 만든 한 번짜리 스크립트와 검색엔진에 바뀐 주소 알리기(indexnow.py)

## 데이터와 조건

| 데이터 | 출처와 수집 방법 | 조건 |
|---|---|---|
| AI 답변 | GenRank.com API v2 (키 발급 계정으로 호출) | 출처: GenRank.com 표기, 원본 링크, 측정 주. 순위·점수는 옮기지 않음. 답 글은 저장하지 않고 낱말별 답 수와 옮겨 적은 문장 3개 이하만 둠 |
| 보행 위험 격자 | GROV 모델(이민우). 전국 50m 격자 상위 20% 619,675개의 등급(1~3)만 `inputs/cells.npz`에 둠 | 만든 사람의 연구 결과물(상위 3% 칸의 20.6%가 실제 사고다발지, 전체 평균의 12.2배). 연구 요약값은 `inputs/research.json`, 설명은 [계산 방법](https://leeminwoo1102.github.io/hakwon-gil/about/#grov). 다른 용도 재사용은 문의 |
| 보행망 | OpenStreetMap 한국 추출본(Geofabrik)을 보행 그래프로 가공 | © OpenStreetMap contributors, ODbL 1.0. `inputs/ped/*.bin`도 ODbL |
| 학원 위치 | 공공데이터포털 ‘소상공인시장진흥공단_상가(상권)정보’ 교육 업종 187,341곳 | 이용허락범위 제한 없음 |
| 초등학교 정문 | 행정안전부 ‘위치정보요약DB’의 출입구 중 학교 부지에 걸친 5,542개(2024-12) | 공개 제공 자료, 좌표만 사용 |
| 지도 | OpenFreeMap(positron), MapLibre GL JS | © OpenStreetMap contributors |
| GROV-3D 화면 | 엔진: GROV-3D(이민우, 공모전 전에 만든 것)의 빌드 묶음. 데이터: 격자 위치·등급, OpenStreetMap에서 만든 보행망·건물 타일(`view3d/pack/`) | 엔진 소스·모델 원점수·격자별 원자료는 싣지 않음. 타일은 ODbL 1.0 |

## 한계

- 위험 등급은 모델 추정이고 실제 사고 건수가 아닙니다(검증: PAI@1% 24.58 ± 3.64, 공간 5겹 교차검증). AI가 이름을 부른 횟수는 품질 순위가 아니며, GenRank.com은 여기 나온 어떤 학원도 추천하거나 보증하지 않습니다.
- AI가 부른 이름 5,636개 중 위치를 찾은 것은 2,451개(43.5%)이고, 한 질문에서 이름 여러 개로 불린 같은 곳을 한 번만 세면 2,365곳입니다. 질문의 지역 밖에서만 같은 이름이 나온 291개는 다른 학원일 수 있어 뺐습니다. ‘성인 대상으로 보이는 곳’ 표시는 답의 문맥 낱말로 한 것이라 틀릴 수 있습니다. AI마다 다릅니다: Google AI Overviews가 부른 학원은 문 앞 상위 3% 비율이 52.3%, Naver AI Briefing은 42.1%.
- 걷는 시간은 초당 1m, 신호 대기 제외. 시간대·날씨·공사는 반영하지 않습니다. 보행망 자료가 끊겨 직선거리의 2.5배 넘게 도는 것으로 나온 길 105개(2.2%)는 화면에 그렇게 적고 예시로 쓰지 않습니다.

## 만든 사람과 도구

기획, GROV 보행 위험 모델, 원자료 수집·검증: 이민우. AI 도구 Claude(Anthropic)를 서비스(파이프라인·화면 코드와 문구)와 시연 영상 제작에 썼고, 요구 사항을 정하고 결과를 검수한 것은 사람입니다. GROV-3D 엔진(Three.js)은 이민우가 이 공모전 전에 만든 것이고, 이번에 새로 만든 것은 그 위에 GenRank.com 측정값을 얹는 부분입니다. 라이브러리: numpy, pyproj, Jinja2, Pillow, fontTools, Brotli, MapLibre GL JS, Three.js · 글꼴 Gothic A1(한양정보통신, SIL OFL 1.1) · 시연 영상의 읽어 주는 목소리 Supertonic 3(Supertone, OpenRAIL-M; 화면 녹화에 소리가 담기지 않아 앱이 읽는 것과 같은 문장을 입혔습니다). 코드는 MIT, 데이터는 위 표의 조건을 따릅니다.
