# 학원 가는 길

AI가 추천한 학원까지, 아이가 몇 걸음 돌아가면 덜 위험한지 찾아 주는 웹 서비스. 초등 저학년 아이의 학원을 알아보는 부모가 AI에게 “일산 미술학원 추천해 줘”라고 물은 뒤 상담 전화를 걸기 전에, 그리고 주말에 아이와 그 길을 걸을 때 연다. 학원 이름은 GenRank.com API로 받은 이번 주 AI 6곳의 답에서, 길의 위험은 전국 50m 보행 위험 격자(GROV, 만든 사람의 연구)에서 온다.

[서비스](https://leeminwoo1102.github.io/hakwon-gil/) · [시연 영상 38초](https://youtu.be/wQIivo-a1j4) · GenRank.com 공모전 2027 개발 트랙

[![390×844 휴대폰 화면 넷: 첫 화면, 위험 구간에 들어선 때, 돌아가는 길을 누른 때, 학교 화면](docs/phone.jpg)](https://leeminwoo1102.github.io/hakwon-gil/)

## 다른 점

- 첫 화면이 길 하나다. 정문에서 학원까지(오마초등학교 → 후곡씨앤씨미술학원, 431m)를 길바닥 그림으로 펴고, 화면을 내리면 아이가 걷는다. 위험 구간에서 글판이 빨개진다.
- 답을 걸음 수로 준다. 갈림목에서 ‘돌아가는 길’을 누르면 “스무 걸음 돌아가면 위험 구간 103m → 0m, 신호 없는 횡단보도 2번 → 0번”. 길 4,783개마다 같은 그림과 한 줄이 있다.
- AI에게 받은 답을 통째로 붙여 넣으면 그 답의 학원을 아이 학교에서 걷는 길로 다시 줄 세운다. 실제로 걸을 때는 위험 구간 30m 앞에서 휴대폰이 진동하고 “30미터 앞부터 사고 위험 구간입니다”라고 말한다. 같은 길을 3D 지도 GROV-3D에서 따라 걷는다.

![화면을 내리면 아이가 걷는 모습](docs/demo.gif)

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

읽는 곳은 `pipeline/fetch_genrank.py` 하나다. 키는 환경 변수 `GENRANK_API_KEY`(저장소 Secret)에서만 읽는다. 응답은 `work/*.json`에 저장해 두고 쓰고, 새 주 측정이 나왔을 때만 다시 읽는다.

```yaml
schedule:
  - cron: "10 1 * * *"      # .github/workflows/site.yml: 날마다 pipeline/weekly.py 를 돌린다
```

```python
live, st = live_week(key, probe)     # pipeline/weekly.py: 질문 1건으로 최신 측정 주 확인
print(f"stored week {have} · live week {live}")
if live == have and not force:
    sys.exit(SAME_WEEK)     # 같은 주면 다시 읽지 않음. 새 주면 175건을 다시 읽고 배포
```

이 예약 실행이 실제로 남긴 기록(GitHub Actions의 `site` 실행, 한국 시간):

```
12월 25일 16:37  stored week 2026-12-20 · live week 2026-12-20 → same week — nothing to read
12월 26일 16:12  stored week 2026-12-20 · live week 2026-12-20 → same week — nothing to read
```

## 데이터에서 찾은 것 (2026-12-20 주 측정)

- AI가 추천한 학원까지 걷는 길 4,783개 중 3,154개(65.9%)가 사고 위험 상위 3% 구간을 지난다. 그 절반(1,549개)은 예순네 걸음(32m, 중앙값) 돌아가면 위험 구간이 88m(중앙값) 줄어든다 (`pipeline/routes.py`의 `worth()`).
- AI 6곳의 학원 추천 답 1,048편 가운데 셔틀·차량은 309편, ‘동선’은 125편이 말하지만 횡단보도·신호등·보호구역·스쿨존을 말한 답은 0편이다 (`pipeline/said.py`).
- AI 여러 곳이 함께 부른 학원일수록 문 앞이 위험하다: 1곳만 부른 학원 42.1%, 4곳 이상 61.5% (추세 z = 3.78, `pipeline/facts.py`).

## 화면 규칙

스쿨존의 길바닥에서 가져왔다: 아스팔트, 흰 칠, 노란 글자, 붉은 미끄럼방지 포장. 빨강은 위험 상위 3% 구간에만 쓴다. 그라데이션, 그림자, 유리, 둥근 상자, 한쪽 색 띠 카드, 이모지는 그려진 요소 4,548개의 계산된 스타일로 세어 0이다. `site/assets/style.css`에서 옮긴 줄(선언 일부):

```css
:root{--road:#26282c;--pave:#d4d6d8;--paint:#f4f4f0;--sign:#ffd400;--hot:#de2016;--warm:#ff8b00;--s1:4px;--s2:8px;--s3:12px;--s4:16px;--s5:24px;--s6:48px;--tap:44px}
body{font:400 17px/1.7 "Gothic A1","Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif;word-break:keep-all}
.verdict{font-size:9.5cqw;font-weight:900;transform:scaleY(1.3)}   /* 길바닥 글자: 세로로 1.3배 */
@media (min-width:720px){.hero{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,380px)}.lead{position:sticky;top:var(--s5)}}   /* 넓으면 두 열 */
```

390×844 휴대폰에 띄워 잰 첫 화면(맨 위 그림 ①, `tests/mobile_check.py`, y는 위에서 px):

```
y   0  노란 머리띠 60px
y  76  한 줄 설명 22px·900
y 189  학교 입력 칸 240×52, 그 옆 ‘내 위치’ 81×52
y 362  길 그림 358×1082: 길바닥 글자 34px·900(y 366), 갈림목 표지 84×46 둘(y 667), 첫 붉은 구간(y 726)
y 781  아래에 붙은 글판 390×63과 ‘미리 걷기’ 95×44
```

![폭 320, 768, 1280에서 연 첫 화면: 320은 한 열, 768과 1280은 두 열](docs/widths.jpg)

720px부터 두 열이다. 390·360·320px 화면 24개에서 가로 넘침 0, 누르는 곳 44px 이상, Lighthouse 휴대폰 성능 98~99·접근성 100. 어기면 배포하지 않는다(`docs/mobile-report.md`). 그림은 `tools/shots.py`가 진짜 브라우저에 띄워 찍은 것이다.

## 주소

정적 HTML 3,796쪽. 주소마다 HTML 한 장을 만들고 제목, 설명, 공유 그림을 따로 단다. `site/render.py`에서 옮긴 줄(인자 일부 줄임):

```python
emit(f"/e/{p['slug']}/", "place.html", M.place(p, best), …)        # 브랜드(학원) 2,299쪽
emit(f"/q/{q['slug']}/", "question.html", M.question(q, rl, len(named), f), …)   # 질문 175쪽
emit(f"/c/{lr['leaf']}/", "category.html", M.category(lr), …)       # 카테고리(종목) 5쪽
def emit(path, tpl, meta, crumbs, art=None, **ctx):
    title, desc, og_lines = meta     # page_meta.py 가 쪽마다 따로 만든 제목, 설명, 공유 그림 글
    og = hashlib.sha1(path.encode()).hexdigest()[:12]     # 쪽마다 다른 공유 그림 /og/{og}.png
```

열어 볼 주소와 그 쪽의 실제 제목: 브랜드 <https://leeminwoo1102.github.io/hakwon-gil/e/마스터피아노음악학원-cheonan/> ‘마스터피아노음악학원 가는 길 - 충남 천안 음악학원’ · 질문 `/q/services-education-music--cheonan/` ‘“천안 피아노학원 추천해 줘” AI가 부른 음악학원 15곳의 가는 길’ · 카테고리 `/c/services-education-music/` ‘AI가 부른 음악학원 154곳의 문 앞 보행 위험’. 제목과 설명이 겹치는 쪽은 0쪽이다(`site/pages-report.md`).

## 안 될 때 화면에 나오는 말

`site/assets/app.js` 맨 위에서 옮긴 줄이다.

```js
var NOTE = HG.NOTE = {
  slow: '학교 목록이 평소보다 느립니다. 조금만 기다려 주세요…',   /* 느린 응답: 3.5초 뒤 */
  fail: '학교 목록을 불러오지 못했습니다. 연결을 확인하고 ',   /* 받기 실패: 15초가 지나거나 끊기면, [다시 시도] 버튼과 함께 */
  none: function (q, wa) { return '“' + q + '”' + wa + ' 맞는 초등학교나 학원이 없습니다. ‘○○초’처럼 이름 앞부분만 넣어 보세요.'; },   /* 빈 결과 */
```

GenRank.com API 오류는 모든 화면 위에 알린다(`site/templates/base.html`, 일부 줄임):

```html
{% if not status.ok %}<p class="notice" role="status">… GenRank.com API를 다시 읽지 못했습니다(물은 {{ status.tried.asked }}건 중 {{ status.tried.received }}건 받음, 마지막 응답 HTTP {{ status.tried.http }}). …</p>{% endif %}
```

`HG.told`가 위의 말을 느림(3.5초) → 실패(다시 시도 버튼) 순서로 화면에 쓴다.

```js
HG.told = function (url, box, words, again, id, slowMs) {
  var slow = setTimeout(function () { box.textContent = words.slow; }, slowMs || 3500);
  return HG.getJSON(url).then(function (d) { clearTimeout(slow); return d; }, function (e) {
    box.innerHTML = words.fail + '<button type="button" class="btn" id="' + id + '">다시 시도</button>' + (words.tail || '');
```

`tests/find_check.py`(28가지)와 `tests/go_check.py`(26가지)가 이 일들을 일부러 만들어 나온 말을 견준다. 전부: [docs/details.md](docs/details.md#안-될-때-화면에-나오는-말).

## 자료와 도구

AI 답: GenRank.com API. 학원 위치: 소상공인시장진흥공단 상가(상권)정보. 걷는 길: OpenStreetMap 보행로(ODbL). 학교 정문: 행정안전부 위치정보요약DB. 위험 등급은 GROV 모델의 추정이고 실제 사고 건수가 아니다. GenRank.com은 여기 나온 어떤 학원도 추천하거나 보증하지 않는다.

기획, GROV 모델과 GROV-3D 엔진, 원자료 수집·검증은 이민우. AI 도구 Claude(Anthropic)를 서비스(코드와 문구)와 시연 영상 제작에 썼고, 요구 사항을 정하고 결과를 검수한 것은 사람이다. 글꼴 Gothic A1(SIL OFL 1.1). 써 보는 순서와 한계: [docs/details.md](docs/details.md). 코드는 MIT, 가져다 쓸 부분: [docs/reuse.md](docs/reuse.md).
