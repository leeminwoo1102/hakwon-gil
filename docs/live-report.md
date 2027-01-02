# 배포한 주소 점검

2027-01-02 08:43(UTC)에 `python tests/live_check.py https://leeminwoo1102.github.io/hakwon-gil`를 실행한 결과입니다. 배포된 `sitemap.xml`의 주소 3,887개 중 종류마다 처음, 가운데, 끝에서 고른 24개를 실제로 열어 확인했습니다. 배포가 끝날 때마다 GitHub Actions에서 실행합니다.

- 결과: **모두 정상** · robots.txt: 모두 허용, sitemap 주소 포함
- 종류별 주소 수: 학원(브랜드) 2,210 · 질문 175 · 과목(카테고리) 5 · 지역 56 · 학교 1,432 · 그 밖 9

| 종류 | 주소 수 | 확인한 주소 | HTTP | `<title>` | canonical | og:image | 출처·측정 주 |
|---|---|---|---|---|---|---|---|
| 학원(브랜드) | 2,210 | [/e/더맥스-미술학원-chuncheon/](https://leeminwoo1102.github.io/hakwon-gil/e/%EB%8D%94%EB%A7%A5%EC%8A%A4-%EB%AF%B8%EC%88%A0%ED%95%99%EC%9B%90-chuncheon/) | 200 | 더맥스 미술학원 가는 길 - 강원 춘천 미술학원 · 학원 가는 길 | 같음 | 열림 | 있음 |
| 학원(브랜드) | 2,210 | [/e/리딩리더어학원-yangsan/](https://leeminwoo1102.github.io/hakwon-gil/e/%EB%A6%AC%EB%94%A9%EB%A6%AC%EB%8D%94%EC%96%B4%ED%95%99%EC%9B%90-yangsan/) | 200 | 리딩리더어학원 가는 길 - 경남 양산 물금읍 영어학원 · 학원 가는 길 | 같음 | – | 있음 |
| 학원(브랜드) | 2,210 | [/e/펜타수학전문학원-cheongju/](https://leeminwoo1102.github.io/hakwon-gil/e/%ED%8E%9C%ED%83%80%EC%88%98%ED%95%99%EC%A0%84%EB%AC%B8%ED%95%99%EC%9B%90-cheongju/) | 200 | 펜타수학전문학원 가는 길 - 충북 청주 수학학원 · 학원 가는 길 | 같음 | – | 있음 |
| 질문 | 175 | [/q/services-education-art--busan-haeundae/](https://leeminwoo1102.github.io/hakwon-gil/q/services-education-art--busan-haeundae/) | 200 | “해운대 미술학원 추천해 줘” AI가 추천한 미술학원 13곳 가는 길 · 학원 가는 길 | 같음 | 열림 | 있음 |
| 질문 | 175 | [/q/services-education-english--seoul-songpa/](https://leeminwoo1102.github.io/hakwon-gil/q/services-education-english--seoul-songpa/) | 200 | “송파 영어학원 추천해 줘” AI가 추천한 영어학원 11곳 가는 길 · 학원 가는 길 | 같음 | – | 있음 |
| 질문 | 175 | [/q/services-fitness-martial-arts--yangsan/](https://leeminwoo1102.github.io/hakwon-gil/q/services-fitness-martial-arts--yangsan/) | 200 | “양산 태권도장 추천해 줘” AI가 추천한 태권도장 8곳 가는 길 · 학원 가는 길 | 같음 | – | 있음 |
| 과목(카테고리) | 5 | [/c/services-education-english/](https://leeminwoo1102.github.io/hakwon-gil/c/services-education-english/) | 200 | AI 추천 영어학원 630곳의 보행 위험도 · 학원 가는 길 | 같음 | 열림 | 있음 |
| 과목(카테고리) | 5 | [/c/services-education-art/](https://leeminwoo1102.github.io/hakwon-gil/c/services-education-art/) | 200 | AI 추천 미술학원 536곳의 보행 위험도 · 학원 가는 길 | 같음 | – | 있음 |
| 과목(카테고리) | 5 | [/c/services-fitness-martial-arts/](https://leeminwoo1102.github.io/hakwon-gil/c/services-fitness-martial-arts/) | 200 | AI 추천 태권도장 276곳의 보행 위험도 · 학원 가는 길 | 같음 | – | 있음 |
| 지역 | 56 | [/r/gangneung/](https://leeminwoo1102.github.io/hakwon-gil/r/gangneung/) | 200 | 강원 강릉 AI 추천 학원, 초등학교 13곳에서 가는 길 · 학원 가는 길 | 같음 | 열림 | 있음 |
| 지역 | 56 | [/r/daegu/](https://leeminwoo1102.github.io/hakwon-gil/r/daegu/) | 200 | 대구 AI 추천 학원, 초등학교 56곳에서 가는 길 · 학원 가는 길 | 같음 | – | 있음 |
| 지역 | 56 | [/r/cheongju/](https://leeminwoo1102.github.io/hakwon-gil/r/cheongju/) | 200 | 충북 청주 AI 추천 학원, 초등학교 41곳에서 가는 길 · 학원 가는 길 | 같음 | – | 있음 |
| 학교 | 1,432 | [/s/S000003568/](https://leeminwoo1102.github.io/hakwon-gil/s/S000003568/) | 200 | 춘천교육대학교부설초등학교(강원도 춘천시)에서 걸어갈 수 있는 AI 추천 학원 1곳 · 학원 가는 길 | 같음 | 열림 | 있음 |
| 학교 | 1,432 | [/s/S090002478/](https://leeminwoo1102.github.io/hakwon-gil/s/S090002478/) | 200 | 수원신곡초등학교(경기도 수원시 권선구)에서 걸어갈 수 있는 AI 추천 학원 2곳 · 학원 가는 길 | 같음 | – | 있음 |
| 학교 | 1,432 | [/s/S170000834/](https://leeminwoo1102.github.io/hakwon-gil/s/S170000834/) | 200 | 이도초등학교(제주특별자치도 제주시)에서 걸어갈 수 있는 AI 추천 학원 3곳 · 학원 가는 길 | 같음 | – | 있음 |
| 그 밖 | 9 | [/spots/](https://leeminwoo1102.github.io/hakwon-gil/spots/) | 200 | 안전시설이 먼저 필요한 곳: AI 추천 학원 가는 길이 겹치는 위험 지점 30곳 · 학원 가는 길 | 같음 | 열림 | 있음 |
| 그 밖 | 9 | [/q/](https://leeminwoo1102.github.io/hakwon-gil/q/) | 200 | AI에게 한 학원 추천 질문 175개 · 학원 가는 길 | 같음 | – | 있음 |
| 그 밖 | 9 | [/r/](https://leeminwoo1102.github.io/hakwon-gil/r/) | 200 | 지역별 AI 추천 학원 가는 길 · 학원 가는 길 | 같음 | – | 있음 |
| 그 밖 | 9 | [/c/](https://leeminwoo1102.github.io/hakwon-gil/c/) | 200 | 과목별 AI 추천 학원의 보행 위험도 · 학원 가는 길 | 같음 | – | 있음 |
| 그 밖 | 9 | [/](https://leeminwoo1102.github.io/hakwon-gil/) | 200 | 학원 가는 길 - AI가 추천한 학원까지 안전경로를 미리 걸어 보는 자녀 보행로 체험 시뮬레이션 | 같음 | – | 있음 |
| 그 밖 | 9 | [/eye/](https://leeminwoo1102.github.io/hakwon-gil/eye/) | 200 | 차가 보이면 누르세요: 어른은 7초 전, 1학년은 1.2초 전 · 학원 가는 길 | 같음 | – | 있음 |
| 그 밖 | 9 | [/go/](https://leeminwoo1102.github.io/hakwon-gil/go/) | 200 | 아이와 함께 걷기 - 걸으면서 위험 구간 알림 받기 · 학원 가는 길 | 같음 | – | 있음 |
| 그 밖 | 9 | [/about/](https://leeminwoo1102.github.io/hakwon-gil/about/) | 200 | 계산 방법과 데이터 출처 · 학원 가는 길 | 같음 | – | 있음 |
| 그 밖 | 9 | [/3d/](https://leeminwoo1102.github.io/hakwon-gil/3d/) | 200 | GROV-3D로 보는 AI 추천 학원 가는 길과 위험 구간 · 학원 가는 길 | 같음 | – | – |
