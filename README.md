# GenRank.com API 주간 갱신 스타터

서버 없이(GitHub Actions + GitHub Pages) GenRank.com API를 **새 주 측정이 나왔을 때만** 다시 읽는 가장 작은 묶음이다. 표준 라이브러리만 쓰는 파이썬 파일 넷과 워크플로 하나. 「학원 가는 길」이 실제로 돌리고 있는 주간 갱신에서 서비스에 묶인 부분을 떼어 냈다.

받기: `git clone -b starter --single-branch https://github.com/leeminwoo1102/hakwon-gil genrank-weekly` 또는 이 화면의 Code → Download ZIP. 이 가지(`starter`)에는 묶음만 들어 있고, 서비스 본체는 [`main` 가지](https://github.com/leeminwoo1102/hakwon-gil)에 있다.

1분 영상으로 보기: [GenRank.com API, 새 주에만 다시 읽기](https://youtu.be/tsit0Uliuso) (터미널 화면은 아래 점검의 가짜 API로 실제로 돌린 출력이다).

| 파일 | 하는 일 |
|---|---|
| `genrank_weekly.py` | 질문 1건으로 측정 주(`week_start`)만 확인한다. 저장한 주와 같으면 끝내고, 새 주면 전부 다시 받아 `data/`를 바꾼다 |
| `test_weekly.py` | 내 컴퓨터 안의 가짜 API로 위 파일을 실제로 돌려 본다(15가지, 7초) |
| `build_site.py` | 화면 만들기의 가장 작은 본보기. 측정 주와 “출처: GenRank.com” 줄, 못 읽은 주의 알림, 판 표시 |
| `wait_live.py` | 배포 뒤, 방금 올린 판이 실제 주소에 보일 때까지 기다린 다음 첫 화면을 열어 본다 |
| `weekly.yml` | 위 순서를 매일 한 번 돌리는 GitHub Actions 워크플로 |

## 옮기는 순서

1. `genrank_weekly.py`, `test_weekly.py`, `build_site.py`, `wait_live.py`를 내 저장소 맨 위에, `weekly.yml`을 `.github/workflows/`에 둔다. `gitignore.txt`의 세 줄을 `.gitignore`에 넣는다(`.env`, `raw/`, `dist/`).
2. `python test_weekly.py` → `15/15 통과`를 본다. 키 없이 돈다.
3. 저장소 Settings → Secrets and variables → Actions에 `GENRANK_API_KEY`를 넣고, Settings → Pages → Source를 “GitHub Actions”로 바꾼다. 내 컴퓨터에서는 `.env.example`을 `.env`로 복사해 키를 적는다.
4. `genrank_weekly.py` 위쪽의 `LEAVES`(물을 질문 종목)와 `build()`(받은 응답으로 내 화면에 쓸 값 만들기)를 고친다. 고친 뒤 2번을 다시 돌린다(1~11번).
5. 푸시하고 Actions 탭에서 `weekly`를 손으로 한 번 돌린다(Run workflow). 다음 날부터는 예약이 돈다.

## 막아 주는 것

우리가 실제로 겪었거나, 겪기 전에 가짜 API로 만들어 본 일들이다.

- **같은 주에 날마다 전부 다시 읽기.** 측정은 주 단위다. 날마다 질문 1건만 묻고, 주가 같으면 끝낸다(종료 코드 3).
- **새 주가 일요일에 나옴.** 일요일은 하루 100건, 분당 10건이다. 물을 질문이 90개를 넘으면 다음 날로 미루고(4), 넘지 않으면 6.5초 간격으로 받는다. 우리 예약 실행은 12월 27일(일)에 미루고 28일(월)에 175건을 읽었다.
- **받다가 끊김(하루 한도, 5xx).** 지난 주 데이터를 그대로 두고 `data/status.json`에만 적는다(2). 화면은 그 파일을 보고 위에 알린다. 다음 실행이 다 받으면 새 주로 바뀌고 알림이 없어진다. GitHub Actions는 실행마다 새 러너라 그 주를 처음부터 다시 받고, 받은 응답(`raw/{주}/`)이 남아 있는 내 컴퓨터에서는 남은 것만 받는다(점검 8·9번). 그래서 질문이 하루 한도(1,000건)보다 많으면 `raw/`가 남는 곳에서 돌려야 한다. API가 아예 답하지 않아 알렸던 경우(같은 주)에는, 다시 답하는 날 알림만 지운다(5).
- **429.** 하루 한도(`QUOTA_EXCEEDED`)면 멈추고, 아니면 `Retry-After`만큼 쉬었다 다시 묻는다. 평일에는 호출 사이 2.3초(분당 30건 아래).
- **배포 직후 지난 판이 남아 있음.** GitHub Pages는 배포가 끝난 뒤에도 잠깐(길면 10분) 지난 판의 파일을 돌려준다. 우리 12월 28일 실행은 새 주를 배포한 5초 뒤 지난 판의 `sitemap.xml`을 받아, 없어진 주소 2개에서 404를 받고 멈췄다. `build_site.py`가 `dist/build.txt`에 판 표시를 적고 `wait_live.py`가 그 표시가 보일 때까지 기다린다.
- **키가 새는 일.** 키는 환경 변수에서만 읽고 `Authorization` 머리말로만 보낸다. 점검용 주소 바꿔치기(`GENRANK_API_BASE`)는 `http://127.0.0.1:`로 시작할 때만 받는다.

## 종료 코드

| 코드 | 뜻 | 워크플로가 하는 일 |
|---|---|---|
| 0 | 새 주를 전부 받아 `build()`를 돌림 | `data/` 커밋 → 화면 만들기 → 배포 |
| 2 | 다 못 받음. 지난 주 데이터 유지, `status.json`에 받은 수와 HTTP 코드 | `data/` 커밋 → 배포(화면 위에 알림) |
| 3 | 같은 주 | 아무것도 안 함 |
| 4 | 새 주인데 일요일이고 질문이 많음 | 아무것도 안 함(다음 날 읽음) |
| 5 | 같은 주. 지난번 실패 알림을 지움 | `data/` 커밋 → 배포 |

실행 기록에는 `stored week 2026-12-20 · live week 2026-12-27` 다음 줄에 한 일이 그대로 찍힌다.

## 쓰는 API 경로와 한도

- `GET /api/v2/regions?language=ko` 지역과, 지역마다 공개된 질문 종목(`leaves[].key`, `published`)
- `GET /api/v2/questions/{leaf}--{region}/results?language=ko` 그 질문의 이번 주 결과. 이 스타터가 읽는 필드는 `week_start` 하나이고, `build()`의 본보기가 `entities`의 수를 센다. 나머지 필드는 내 계산에 맞게 꺼내 쓴다.
- 한도는 2026년 12월 키 발급 화면의 안내를 따랐다: 분당 30건 · 하루 1,000건 · 한 달 10,000건, 일요일은 분당 10건 · 하루 100건. 내 키의 안내가 다르면 `MIN_GAP`, `SUNDAY_GAP`, `SUNDAY_OK`를 고친다.

## 지킬 것

- API 응답을 쓰는 화면에는 측정 주와 “출처: GenRank.com”을 적는다. 우리 계산과 GenRank.com의 숫자는 따로 표시한다.
- 응답 원문(`raw/`)은 git에 올리지 않는다. 지수 전체나 상당 부분을 다른 곳에 다시 내놓지 않는다(GenRank.com 이용 약관).
- 화면에서 API를 직접 부르지 않는다. 키가 브라우저로 나간다.

## 더 큰 본보기

같은 뼈대에 질문 175개, 계산 단계 여섯, 주마다 달라진 것 세기, 배포 전 점검을 붙인 것이 이 저장소의 본체(`main` 가지, 「학원 가는 길」)다: [`pipeline/weekly.py`](https://github.com/leeminwoo1102/hakwon-gil/blob/main/pipeline/weekly.py), [`pipeline/fetch_genrank.py`](https://github.com/leeminwoo1102/hakwon-gil/blob/main/pipeline/fetch_genrank.py), [`tests/weekly_check.py`](https://github.com/leeminwoo1102/hakwon-gil/blob/main/tests/weekly_check.py), [`.github/workflows/site.yml`](https://github.com/leeminwoo1102/hakwon-gil/blob/main/.github/workflows/site.yml), [`tests/live_check.py`](https://github.com/leeminwoo1102/hakwon-gil/blob/main/tests/live_check.py). 실제로 돈 기록은 [Actions](https://github.com/leeminwoo1102/hakwon-gil/actions/workflows/site.yml)에 있다.

MIT. 고칠 점은 [이슈](https://github.com/leeminwoo1102/hakwon-gil/issues)로 알려 주면 반영한다. 가져다 썼다면 ★ 하나가 다음 사람이 이 묶음을 찾는 데 도움이 된다.
