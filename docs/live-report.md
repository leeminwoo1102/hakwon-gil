# 배포된 주소 열어 보기

`python tests/live_check.py https://leeminwoo1102.github.io/hakwon-gil` 가 2026-12-24 16:24 UTC 에 배포된 `sitemap.xml` 의 주소 3,796개 가운데 종류마다 처음·가운데·끝을 실제로 열어 본 결과입니다(22개). 배포가 끝날 때마다 GitHub Actions 의 배포 작업이 같은 점검을 돌립니다.

- 결과: **모두 열림** · robots.txt: 전부 허용, sitemap 안내 있음
- 종류별 주소 수: 학원(브랜드) 2,299 · 질문 175 · 종목(카테고리) 5 · 지역 56 · 학교 1,254 · 그 밖 7

| 종류 | 그 종류의 주소 수 | 연 주소 | HTTP | `<title>` | canonical | og:image | 출처·측정 주 |
|---|---|---|---|---|---|---|---|
| 학원(브랜드) | 2,299 | [/e/더맥스-미술학원-chuncheon/](https://leeminwoo1102.github.io/hakwon-gil/e/%EB%8D%94%EB%A7%A5%EC%8A%A4-%EB%AF%B8%EC%88%A0%ED%95%99%EC%9B%90-chuncheon/) | 200 | 더맥스 미술학원 가는 길 - 강원 춘천 미술학원 · 학원 가는 길 | 같음 | 열림 | 있음 |
| 학원(브랜드) | 2,299 | [/e/트이다영어수학학원-gimhae/](https://leeminwoo1102.github.io/hakwon-gil/e/%ED%8A%B8%EC%9D%B4%EB%8B%A4%EC%98%81%EC%96%B4%EC%88%98%ED%95%99%ED%95%99%EC%9B%90-gimhae/) | 200 | 트이다영어수학학원 가는 길 - 경남 김해 수학학원 · 학원 가는 길 | 같음 | – | 있음 |
| 학원(브랜드) | 2,299 | [/e/청류학원-cheongju/](https://leeminwoo1102.github.io/hakwon-gil/e/%EC%B2%AD%EB%A5%98%ED%95%99%EC%9B%90-cheongju/) | 200 | 청류학원 가는 길 - 충북 청주 수학학원 · 학원 가는 길 | 같음 | – | 있음 |
| 질문 | 175 | [/q/services-education-art--busan-haeundae/](https://leeminwoo1102.github.io/hakwon-gil/q/services-education-art--busan-haeundae/) | 200 | “해운대 미술학원 추천해 줘” AI가 부른 미술학원 30곳의 가는 길 · 학원 가는 길 | 같음 | 열림 | 있음 |
| 질문 | 175 | [/q/services-education-english--seoul-songpa/](https://leeminwoo1102.github.io/hakwon-gil/q/services-education-english--seoul-songpa/) | 200 | “송파 영어학원 추천해 줘” AI가 부른 영어학원 51곳의 가는 길 · 학원 가는 길 | 같음 | – | 있음 |
| 질문 | 175 | [/q/services-fitness-martial-arts--yangsan/](https://leeminwoo1102.github.io/hakwon-gil/q/services-fitness-martial-arts--yangsan/) | 200 | “양산 태권도장 추천해 줘” AI가 부른 태권도장 30곳의 가는 길 · 학원 가는 길 | 같음 | – | 있음 |
| 종목(카테고리) | 5 | [/c/services-education-english/](https://leeminwoo1102.github.io/hakwon-gil/c/services-education-english/) | 200 | AI가 부른 영어학원 675곳의 문 앞 보행 위험 · 학원 가는 길 | 같음 | 열림 | 있음 |
| 종목(카테고리) | 5 | [/c/services-education-art/](https://leeminwoo1102.github.io/hakwon-gil/c/services-education-art/) | 200 | AI가 부른 미술학원 584곳의 문 앞 보행 위험 · 학원 가는 길 | 같음 | – | 있음 |
| 종목(카테고리) | 5 | [/c/services-fitness-martial-arts/](https://leeminwoo1102.github.io/hakwon-gil/c/services-fitness-martial-arts/) | 200 | AI가 부른 태권도장 280곳의 문 앞 보행 위험 · 학원 가는 길 | 같음 | – | 있음 |
| 지역 | 56 | [/r/gangneung/](https://leeminwoo1102.github.io/hakwon-gil/r/gangneung/) | 200 | 강원 강릉 AI 추천 학원 가는 길 - 초등학교 11곳 기준 · 학원 가는 길 | 같음 | 열림 | 있음 |
| 지역 | 56 | [/r/daegu/](https://leeminwoo1102.github.io/hakwon-gil/r/daegu/) | 200 | 대구 AI 추천 학원 가는 길 - 초등학교 50곳 기준 · 학원 가는 길 | 같음 | – | 있음 |
| 지역 | 56 | [/r/cheongju/](https://leeminwoo1102.github.io/hakwon-gil/r/cheongju/) | 200 | 충북 청주 AI 추천 학원 가는 길 - 초등학교 28곳 기준 · 학원 가는 길 | 같음 | – | 있음 |
| 학교 | 1,254 | [/s/S000003568/](https://leeminwoo1102.github.io/hakwon-gil/s/S000003568/) | 200 | 춘천교육대학교부설초등학교(강원도 춘천시)에서 걸어가는 AI 추천 학원 1곳 · 학원 가는 길 | 같음 | 열림 | 있음 |
| 학교 | 1,254 | [/s/S090002444/](https://leeminwoo1102.github.io/hakwon-gil/s/S090002444/) | 200 | 고색초등학교(경기도 수원시 권선구)에서 걸어가는 AI 추천 학원 1곳 · 학원 가는 길 | 같음 | – | 있음 |
| 학교 | 1,254 | [/s/S170000837/](https://leeminwoo1102.github.io/hakwon-gil/s/S170000837/) | 200 | 삼화초등학교(제주특별자치도 제주시)에서 걸어가는 AI 추천 학원 1곳 · 학원 가는 길 | 같음 | – | 있음 |
| 그 밖 | 7 | [/spots/](https://leeminwoo1102.github.io/hakwon-gil/spots/) | 200 | 먼저 고칠 자리: AI 추천 학원 가는 길이 겹치는 위험 구간 30곳 · 학원 가는 길 | 같음 | 열림 | 있음 |
| 그 밖 | 7 | [/r/](https://leeminwoo1102.github.io/hakwon-gil/r/) | 200 | 지역별 AI 추천 학원 가는 길 · 학원 가는 길 | 같음 | – | 있음 |
| 그 밖 | 7 | [/c/](https://leeminwoo1102.github.io/hakwon-gil/c/) | 200 | 종목별 AI 추천 학원 문 앞 보행 위험 · 학원 가는 길 | 같음 | – | 있음 |
| 그 밖 | 7 | [/](https://leeminwoo1102.github.io/hakwon-gil/) | 200 | 학원 가는 길 - AI가 추천한 학원까지 아이가 걷는 길의 위험 구간 | 같음 | – | 있음 |
| 그 밖 | 7 | [/go/](https://leeminwoo1102.github.io/hakwon-gil/go/) | 200 | 같이 걷기 - 걸으면서 위험 구간 알림 · 학원 가는 길 | 같음 | – | 있음 |
| 그 밖 | 7 | [/about/](https://leeminwoo1102.github.io/hakwon-gil/about/) | 200 | 계산 방법과 데이터 출처 · 학원 가는 길 | 같음 | – | 있음 |
| 그 밖 | 7 | [/3d/](https://leeminwoo1102.github.io/hakwon-gil/3d/) | 200 | GROV-3D로 보는 학원 가는 길 — AI가 부른 학원까지 걷는 길과 위험 구간 · 학원 가는 길 | 같음 | – | – |
