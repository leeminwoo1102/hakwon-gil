# 학원 가는 길

**AI가 추천한 학원까지, 아이가 걷는 길의 위험 구간을 보여 줍니다.**

초등학교를 고르면, 이번 주 AI 6곳이 이름 부른 학원까지 정문에서 걷는 길을 50m 격자의 보행사고 위험 추정과 겹쳐 보여 주는 웹 서비스입니다. GenRank.com 개발·영상 공모전 2027 개발 트랙 참가작입니다.

- 서비스 https://leeminwoo1102.github.io/hakwon-gil/ · 시연 영상 https://youtu.be/AWzDaDBjB-w
- 쓰는 사람: 초등 저학년 학부모. AI에게 “○○ 태권도장 추천해 줘”라고 물어본 뒤, 상담을 예약하기 전에 엽니다. 학교를 고르고 → 걸어갈 수 있는 학원 목록에서 종목·순서를 바꾸고 → 학원을 눌러 가장 짧은 길과 돌아가는 길을 견주고 → ‘이제 할 일’ 버튼(3D 지도에서 따라 걷기, 물어볼 것 복사, 카카오맵 길찾기, 보내기)으로 넘어갑니다.

## 이번 주(2026-12-20 주 측정) 데이터에서 나온 것

- **AI 여러 곳이 함께 추천한 학원일수록 문 앞이 위험합니다.** 문 앞 75m 안에 사고 위험 상위 3% 격자가 있는 비율이 AI 1곳만 부른 학원 42.2%(1,793곳) → 2곳 48.8% → 3곳 51.4% → 4곳 이상 **61.5%**(52곳)로 올라갑니다. 같은 지역·종목 전체 학원 129,176곳은 40.6%입니다(추세 검정 z = 3.77).
- 학교 정문에서 AI가 부른 학원까지 걷는 길 4,782개 중 **56.1%**는 가장 짧은 길이 위험 상위 3% 구간을 지납니다. 덜 위험한 길이 따로 있는 2,549개 길은 **29m**(중앙값)만 돌면 그 구간이 67m 줄어듭니다.
- AI마다 다릅니다: Google AI Overviews가 부른 학원은 52.3%, Naver AI Briefing은 42.1%. 음악학원은 50.6% 대 전체 35.9%, 태권도장은 거꾸로 24.6% 대 36.2%.

## 쓰는 GenRank.com API 경로

| 경로 | 쓰임 |
|---|---|
| `GET /api/v2/regions?language=ko` | 측정 지역과, 지역마다 공개된 업종(leaf) 목록 |
| `GET /api/v2/questions/{leaf}--{region}/results?language=ko` | 지역 질문 하나에 대한 AI 6곳의 답 원문, 답에 나온 업체, 최근 4주 언급 수, 측정 주(`week_start`) |

업종 5개(영어·수학·미술·음악학원, 태권도장) × 공개 지역 = 질문 175개. 키는 `GENRANK_API_KEY` 환경 변수에서만 읽습니다(`pipeline/fetch_genrank.py`. 내 컴퓨터는 `.env`, GitHub Actions는 저장소 Secret). 저장소·화면·브라우저에는 키가 없고, 응답 원문(`raw/`)은 커밋하지 않으며, 사이트 화면은 긁지 않습니다.

## 실행 방법

```bash
pip install -r requirements.txt
cp .env.example .env              # GENRANK_API_KEY= 뒤에 키를 넣습니다
python pipeline/weekly.py         # 새 주 측정이 나왔으면: API 읽기 → 이름 추리기 → 위치 → 걷는 길 → 비율 (work/*.json)
SITE_URL=http://localhost:8000/hakwon-gil python site/render.py    # 화면 만들기 → dist/
python site/share_image.py        # 페이지별 공유 그림
python tests/mobile_check.py      # 휴대폰 화면 점검 (pip install playwright, Chrome)
mkdir -p /tmp/srv && ln -sfn "$PWD/dist" /tmp/srv/hakwon-gil && python -m http.server -d /tmp/srv 8000
```

`work/*.json`과 `inputs/`가 저장소에 있어, 키 없이도 `site/render.py`부터 돌리면 같은 화면이 나옵니다.

## 코드에서 바로 확인할 곳

**빈 결과 · 느린 응답 · 오류를 화면에 알림** — `site/assets/app.js` (발췌). 지도도 같은 식으로 느림·실패를 알립니다.

```js
say('학교 목록을 불러오는 중입니다…');
var slow = setTimeout(function () { say('학교 목록이 평소보다 느립니다. 조금만 기다려 주세요…'); }, 3500);
…
state.innerHTML = '학교 목록을 불러오지 못했습니다. 연결을 확인하고 <button type="button" class="btn" id="retry">다시 시도</button> 하거나 <a href="' + B + '/r/">지역 목록</a>에서 골라 주세요.';
…
if (!m.length) { hits.innerHTML = ''; say('“' + q.value + '”와 맞는 초등학교가 없습니다. ‘○○초’처럼 이름 앞부분만 넣어 보세요.'); return; }
count.textContent = n ? n + '곳을 보여 드립니다.' : '고른 조건에 맞는 학원이 없습니다. 종목을 ‘전체’로 바꾸거나 ‘성인 대상’ 빼기를 풀어 보세요.';
```

API를 다 못 읽으면 지난 주 데이터를 그대로 두고 모든 화면 위에 띄웁니다 — `site/templates/base.html`, 기록은 `pipeline/fetch_genrank.py`의 `write_status`.

```jinja
{% if not status.ok %}<p class="notice" role="status">{{ status.tried.at[:10] }}에 GenRank.com API를 다시 읽지 못했습니다(물은 {{ status.tried.asked }}건 중 {{ status.tried.received }}건 받음, 마지막 응답 HTTP {{ status.tried.http }}). 지난번에 저장한 {{ weekLabel }} 측정분을 그대로 보여 드립니다.</p>{% endif %}
```

**데이터 옆의 GenRank.com 원본 링크와 측정 주** — 배포된 첫 화면 HTML 그대로(‘이번 주 실제 길 하나’ 바로 아래). 학원은 `/e/{업체}`, 질문은 `/q/{질문}`, 종목은 `/c/{업종}`, 지역은 `/r/{지역}` 페이지로 잇습니다(`site/templates/_m.html`).

```html
<p class="src">출처: <a href="https://www.genrank.com/ko-kr" rel="noopener">GenRank.com</a> · 2026년 12월 20일 주 측정 · 브랜드 페이지 <a href="https://www.genrank.com/ko-kr/e/%EA%B2%BD%ED%9D%AC%EB%8C%80%EC%95%88%ED%99%94%ED%83%9C%EA%B6%8C%EB%8F%84%EC%9E%A5-gg-dongtan" rel="noopener">genrank.com/ko-kr/e/경희대안화태권도장-gg-dongtan</a> · 질문 페이지 <a href="https://www.genrank.com/ko-kr/q/services-fitness-martial-arts--gg-dongtan" rel="noopener">genrank.com/ko-kr/q/services-fitness-martial-arts--gg-dongtan</a></p>
```

**새 주 측정이 나오면 다시 읽기** — `.github/workflows/site.yml`이 매일 10:10(KST)에 `pipeline/weekly.py`를 돌립니다.

```yaml
  schedule:
    - cron: "10 1 * * *"          # 01:10 UTC = 10:10 KST, 매일
```
```python
    have, probe = stored()
    live, st = live_week(key, probe)
    print(f"stored week {have} · live week {live}")
    if live == have and not force:
        print("same week — nothing to read")
        sys.exit(SAME_WEEK)
    if sunday() and not force:
        print("new week, but it is Sunday (100 calls a day) — reading tomorrow")
        sys.exit(POSTPONED)
    os.environ["GENRANK_RAW"] = str(ROOT / "raw" / live)
    if subprocess.call([sys.executable, str(HERE / "fetch_genrank.py")]) != 0:
        sys.exit(FAILED)
    for step in STEPS:
        subprocess.check_call([sys.executable, str(HERE / step)])
```

Secret `GENRANK_API_KEY`가 없는 실행은 API를 부르지 않습니다. Secret을 넣기 전인 지금은 만든 사람 컴퓨터의 월요일 예약 실행이 같은 순서를 돌려 `work/*.json`을 푸시합니다.

**페이지마다 다른 제목 · 설명 · 공유 그림** — `site/page_meta.py`에 페이지 종류마다 함수 하나(`place` `school` `question` `region` `category` `home`). 3,792쪽에 겹치는 제목·설명 0건(`site/pages-report.md`).

```python
    kind = "·".join(p["leaves"])
    where = f"{p['regionLabel']} {p['dong']}".strip()
    title = _t(f"{p['name']} 가는 길 - {where} {kind}")
    if best:
        s = best["short"]
        desc = (f"{p['name']}: 이번 주 AI {len(p['models'])}곳이 이름 부른 {where} {kind}. {best['schoolName']} 정문에서 {s['min']}분({s['len']}m), "
                f"사고 위험 상위 3% 구간 {s['l3']}m, 신호 없는 횡단 {s['unsig']}번.")
```

따로 열리는 주소: [학원(브랜드)](https://leeminwoo1102.github.io/hakwon-gil/e/%EA%B2%BD%ED%9D%AC%EB%8C%80%EC%95%88%ED%99%94%ED%83%9C%EA%B6%8C%EB%8F%84%EC%9E%A5-gg-dongtan/) · [질문](https://leeminwoo1102.github.io/hakwon-gil/q/services-fitness-martial-arts--gg-dongtan/) · [종목(카테고리)](https://leeminwoo1102.github.io/hakwon-gil/c/services-fitness-martial-arts/) · [지역](https://leeminwoo1102.github.io/hakwon-gil/r/gg-dongtan/) · [학교](https://leeminwoo1102.github.io/hakwon-gil/s/S090005017/) · [sitemap.xml](https://leeminwoo1102.github.io/hakwon-gil/sitemap.xml)

**휴대폰 먼저 쓴 스타일** — `site/assets/style.css`. 빨강은 위험 상위 3%에만 쓰고, 그라데이션·그림자·둥근 카드·이모지 없이 먹선과 글자 크기로 구분합니다. 390px·360px에서 브라우저로 잰 값(가로 넘침 없음, 누르는 것 44px 이상, 본문 16.5px, 가장 작은 글자 13px, 한 열)은 `docs/mobile-report.md`, 재는 코드는 `tests/mobile_check.py`(배포 전에 Actions에서도 돕니다).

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

## 휴대폰 화면 (390px)

| 첫 화면 | 걸어갈 수 있는 학원 | 가장 짧은 길 대 돌아가는 길 | 이제 할 일 | 3D 지도 |
|---|---|---|---|---|
| ![첫 화면](docs/mobile-1-search.jpg) | ![학원 목록](docs/mobile-2-school.jpg) | ![경로 비교](docs/mobile-3-walk.jpg) | ![이제 할 일](docs/mobile-5-next.jpg) | ![3D 지도](docs/mobile-4-map.jpg) |

## 폴더

`pipeline/` API 읽기와 계산(fetch_genrank → build_snapshot → geocode → routes → facts, 묶어서 weekly) · `site/` 화면(render.py, page_meta.py, sketch.py, share_image.py, templates/, assets/) · `work/` 저장한 주간 데이터 · `inputs/` 보행 그래프·상가 정보·학교 정문 · `tests/` 휴대폰 점검 · `tools/` 입력 자료를 만든 한 번짜리 스크립트

## 데이터와 조건

| 데이터 | 출처와 수집 방법 | 조건 |
|---|---|---|
| AI 답변 | GenRank.com API v2 (키 발급 계정으로 호출) | 출처: GenRank.com 표기, 원본 링크, 측정 주. 순위·점수는 옮기지 않음 |
| 보행 위험 격자 | GROV 모델(이민우). 전국 50m 격자 상위 20% 619,675개의 등급(1~3)만 `inputs/cells.npz`에 둠 | 만든 사람의 연구 결과물. 다른 용도 재사용은 문의 |
| 보행망 | OpenStreetMap 한국 추출본(Geofabrik)을 보행 그래프로 가공 | © OpenStreetMap contributors, ODbL 1.0. `inputs/ped/*.bin`도 ODbL |
| 학원 위치 | 공공데이터포털 ‘소상공인시장진흥공단_상가(상권)정보’ 교육 업종 187,341곳 | 이용허락범위 제한 없음 |
| 초등학교 정문 | 행정안전부 ‘위치정보요약DB’의 출입구 중 학교 부지에 걸친 5,542개(2024-12) | 공개 제공 자료, 좌표만 사용 |
| 지도 | OpenFreeMap(positron), MapLibre GL JS | © OpenStreetMap contributors |

## 한계

- 위험 등급은 모델 추정이고 실제 사고 건수가 아닙니다(검증: PAI@1% 24.58 ± 3.64, 공간 5겹 교차검증). AI가 이름을 부른 횟수는 품질 순위가 아니며, GenRank.com은 여기 나온 어떤 학원도 추천하거나 보증하지 않습니다.
- AI가 부른 이름 5,636개 중 위치를 찾은 것은 2,450개(43.5%)입니다. 질문의 지역 밖에서만 같은 이름이 나온 292개는 다른 학원일 수 있어 뺐습니다. ‘성인 대상으로 보이는 곳’ 표시는 답의 문맥 낱말로 한 것이라 틀릴 수 있습니다.
- 걷는 시간은 초당 1m, 신호 대기 제외. 시간대·날씨·공사는 반영하지 않습니다.

## 만든 사람과 도구

기획, GROV 보행 위험 모델, 원자료 수집·검증: 이민우. AI 도구 Claude(Anthropic)를 서비스(파이프라인·화면 코드와 문구)와 시연 영상 제작에 썼고, 요구 사항을 정하고 결과를 검수한 것은 사람입니다. 라이브러리: numpy, pyproj, Jinja2, Pillow, MapLibre GL JS · 글꼴 Pretendard. 코드는 MIT, 데이터는 위 표의 조건을 따릅니다.
