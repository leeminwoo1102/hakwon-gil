# GenRank.com API 주간 갱신 스타터

서버 없이 GitHub Actions와 GitHub Pages만으로, **새 측정 결과가 나왔을 때만** GenRank.com API를 다시 호출하는 예제입니다. 표준 라이브러리만 사용하는 파이썬 파일 4개와 워크플로 1개로 되어 있습니다. 「학원 가는 길」에서 실제로 사용하는 주간 갱신 코드에서 서비스와 관련된 부분을 뺐습니다.

받는 방법: `git clone -b starter --single-branch https://github.com/leeminwoo1102/hakwon-gil genrank-weekly` 또는 이 화면의 Code → Download ZIP. `starter` 브랜치에는 이 예제만 있고, 서비스 코드는 [`main` 브랜치](https://github.com/leeminwoo1102/hakwon-gil)에 있습니다.

1분 영상으로 보기: [GenRank.com API 결과를 매주 자동으로 갱신하는 방법](https://youtu.be/tsit0Uliuso) (터미널 화면은 아래 테스트의 가짜 API로 실제 실행한 결과입니다.)

| 파일 | 역할 |
|---|---|
| `genrank_weekly.py` | 요청 1건으로 측정 주(`week_start`)를 확인합니다. 저장한 주와 같으면 종료하고, 새 주이면 모두 다시 받아 `data/`를 갱신합니다 |
| `test_weekly.py` | 로컬의 가짜 API로 위 파일을 실제로 실행해 봅니다(15가지, 약 7초) |
| `build_site.py` | 화면을 만드는 가장 간단한 예제입니다. 측정 주와 “출처: GenRank.com” 표시, 갱신에 실패한 주의 안내, 버전 표시가 들어 있습니다 |
| `wait_live.py` | 배포한 뒤 새 버전이 실제 주소에 보일 때까지 기다렸다가 첫 화면을 확인합니다 |
| `weekly.yml` | 위 과정을 매일 한 번 실행하는 GitHub Actions 워크플로입니다 |

## 적용 방법

1. `genrank_weekly.py`, `test_weekly.py`, `build_site.py`, `wait_live.py`를 저장소의 최상위 폴더에, `weekly.yml`을 `.github/workflows/`에 넣습니다. `gitignore.txt`의 네 줄(`.env`, `raw/`, `dist/`, `__pycache__/`)을 `.gitignore`에 추가합니다.
2. `python test_weekly.py`를 실행해 `15/15 통과`가 나오는지 확인합니다. API 키가 없어도 실행됩니다.
3. 저장소의 Settings → Secrets and variables → Actions에 `GENRANK_API_KEY`를 등록하고, Settings → Pages → Source를 “GitHub Actions”로 바꿉니다. 개인 컴퓨터에서는 `.env.example`을 `.env`로 복사해 키를 입력합니다.
4. `genrank_weekly.py` 윗부분의 `LEAVES`(사용할 질문 종류)와 `build()`(받은 응답으로 화면에 필요한 값을 만드는 함수)를 수정합니다. 수정한 뒤 2번을 다시 실행합니다(1~11번 확인).
5. 푸시한 다음 Actions 탭에서 `weekly`를 직접 한 번 실행합니다(Run workflow). 다음 날부터는 예약대로 실행됩니다.

## 이 예제로 막을 수 있는 문제

직접 겪었거나 가짜 API로 미리 확인한 문제들입니다.

- **같은 주의 결과를 매일 다시 받는 문제.** 측정은 주 단위입니다. 매일 요청 1건으로 측정 주만 확인하고, 같은 주이면 종료합니다(종료 코드 3).
- **새 결과가 일요일에 나오는 경우.** 일요일에는 하루 100건, 분당 10건까지만 호출할 수 있습니다. 필요한 질문이 90개를 넘으면 다음 날로 미루고(종료 코드 4), 넘지 않으면 6.5초 간격으로 받습니다. 「학원 가는 길」은 12월 27일(일)에 미루고 28일(월)에 175건을 받았습니다.
- **받는 도중에 끊기는 경우(하루 한도 초과, 5xx).** 지난주 데이터를 그대로 두고 `data/status.json`에만 기록합니다(종료 코드 2). 화면은 이 파일을 보고 안내를 표시합니다. 다음 실행에서 모두 받으면 새 주로 바뀌고 안내가 사라집니다. GitHub Actions는 실행할 때마다 새 환경이라 처음부터 다시 받고, 받은 응답(`raw/{주}/`)이 남아 있는 개인 컴퓨터에서는 나머지만 받습니다(테스트 8, 9번). 질문이 하루 한도(1,000건)보다 많다면 `raw/`가 남는 환경에서 실행해야 합니다. API가 응답하지 않아 안내를 표시했던 경우(같은 주)에는 다시 응답하는 날 안내만 제거합니다(종료 코드 5).
- **429 응답.** 하루 한도 초과(`QUOTA_EXCEEDED`)이면 중단하고, 아니면 `Retry-After`만큼 기다린 뒤 다시 요청합니다. 평일에는 2.3초 간격으로 호출합니다(분당 30건 미만).
- **배포 직후 이전 버전이 보이는 문제.** GitHub Pages는 배포가 끝난 뒤에도 잠시(최대 10분) 이전 파일을 돌려줄 수 있습니다. 12월 28일에는 새 주를 배포한 지 5초 뒤에 이전 `sitemap.xml`을 받아, 이미 없어진 주소 2개에서 404가 발생해 점검이 실패했습니다. 그래서 `build_site.py`가 `dist/build.txt`에 버전을 기록하고, `wait_live.py`가 그 버전이 보일 때까지 기다립니다.
- **API 키 노출.** 키는 환경 변수에서만 읽고 `Authorization` 헤더로만 보냅니다. 테스트용 주소(`GENRANK_API_BASE`)는 `http://127.0.0.1:`로 시작할 때만 허용합니다.

## 종료 코드

| 코드 | 의미 | 워크플로의 동작 |
|---|---|---|
| 0 | 새 주를 모두 받고 `build()` 실행 완료 | `data/` 커밋 → 화면 생성 → 배포 |
| 2 | 일부를 받지 못함. 지난주 데이터를 유지하고 `status.json`에 받은 수와 HTTP 코드 기록 | `data/` 커밋 → 배포(화면 위에 안내 표시) |
| 3 | 같은 주 | 동작 없음 |
| 4 | 새 주이지만 일요일이고 질문이 많음 | 동작 없음(다음 날 받음) |
| 5 | 같은 주. 지난번 실패 안내를 제거 | `data/` 커밋 → 배포 |

실행 기록에는 `stored week 2026-12-20 · live week 2026-12-27`과 그다음 동작이 차례로 출력됩니다.

## 사용하는 API와 호출 한도

- `GET /api/v2/regions?language=ko`: 지역 목록과 지역마다 공개된 질문 종류(`leaves[].key`, `published`)
- `GET /api/v2/questions/{leaf}--{region}/results?language=ko`: 해당 질문의 이번 주 결과. 이 예제는 `week_start`만 읽고, `build()` 예제에서 `entities`의 수를 셉니다. 나머지 필드는 필요에 맞게 사용하면 됩니다.
- 호출 한도는 2026년 12월 키 발급 화면의 안내를 기준으로 했습니다. 분당 30건, 하루 1,000건, 한 달 10,000건이며 일요일은 분당 10건, 하루 100건입니다. 발급받은 키의 한도가 다르면 `MIN_GAP`, `SUNDAY_GAP`, `SUNDAY_OK`를 수정하세요.

## 지켜야 할 점

- API 응답을 사용하는 화면에는 측정 주와 “출처: GenRank.com”을 표시합니다. 직접 계산한 값과 GenRank.com의 숫자는 구분해서 표시합니다.
- 응답 원문(`raw/`)은 git에 올리지 않습니다. 지수 전체나 상당 부분을 다른 곳에 다시 제공하지 않습니다(GenRank.com 이용약관).
- 브라우저에서 API를 직접 호출하지 않습니다. 키가 노출됩니다.

## 더 큰 예제

같은 구조에 질문 175개, 계산 6단계, 지난주와의 비교, 배포 전 점검을 더한 것이 이 저장소의 `main` 브랜치(「학원 가는 길」)입니다: [`pipeline/weekly.py`](https://github.com/leeminwoo1102/hakwon-gil/blob/main/pipeline/weekly.py), [`pipeline/fetch_genrank.py`](https://github.com/leeminwoo1102/hakwon-gil/blob/main/pipeline/fetch_genrank.py), [`tests/weekly_check.py`](https://github.com/leeminwoo1102/hakwon-gil/blob/main/tests/weekly_check.py), [`.github/workflows/site.yml`](https://github.com/leeminwoo1102/hakwon-gil/blob/main/.github/workflows/site.yml), [`tests/live_check.py`](https://github.com/leeminwoo1102/hakwon-gil/blob/main/tests/live_check.py). 실제 실행 기록은 [Actions](https://github.com/leeminwoo1102/hakwon-gil/actions/workflows/site.yml)에서 볼 수 있습니다.

MIT 라이선스입니다. 고칠 점은 [이슈](https://github.com/leeminwoo1102/hakwon-gil/issues)로 알려 주세요. 도움이 되었다면 ★를 남겨 주세요. 다른 분들이 이 예제를 찾는 데 도움이 됩니다.
