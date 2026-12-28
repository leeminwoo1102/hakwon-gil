# 배포된 주소 열어 보기

`python tests/live_check.py https://leeminwoo1102.github.io/hakwon-gil` 가 2026-12-28 08:21 UTC 에 배포된 `sitemap.xml` 의 주소 3,690개 가운데 종류마다 처음·가운데·끝을 실제로 열어 본 결과입니다(23개). 배포가 끝날 때마다 GitHub Actions 의 배포 작업이 같은 점검을 돌립니다.

- 결과: **모두 열림** · robots.txt: 전부 허용, sitemap 안내 있음
- 종류별 주소 수: 학원(브랜드) 2,210 · 질문 175 · 종목(카테고리) 5 · 지역 56 · 학교 1,236 · 그 밖 8

| 종류 | 그 종류의 주소 수 | 연 주소 | HTTP | `<title>` | canonical | og:image | 출처·측정 주 |
|---|---|---|---|---|---|---|---|
| 학원(브랜드) | 2,210 | [/e/더맥스-미술학원-chuncheon/](https://leeminwoo1102.github.io/hakwon-gil/e/%EB%8D%94%EB%A7%A5%EC%8A%A4-%EB%AF%B8%EC%88%A0%ED%95%99%EC%9B%90-chuncheon/) | 200 | 더맥스 미술학원 가는 길 - 강원 춘천 미술학원 · 학원 가는 길 | 같음 | 열림 | 있음 |
| 학원(브랜드) | 2,210 | [/e/리딩리더어학원-yangsan/](https://leeminwoo1102.github.io/hakwon-gil/e/%EB%A6%AC%EB%94%A9%EB%A6%AC%EB%8D%94%EC%96%B4%ED%95%99%EC%9B%90-yangsan/) | 200 | 리딩리더어학원 가는 길 - 경남 양산 물금읍 영어학원 · 학원 가는 길 | 같음 | – | 있음 |
| 학원(브랜드) | 2,210 | [/e/펜타수학전문학원-cheongju/](https://leeminwoo1102.github.io/hakwon-gil/e/%ED%8E%9C%ED%83%80%EC%88%98%ED%95%99%EC%A0%84%EB%AC%B8%ED%95%99%EC%9B%90-cheongju/) | 200 | 펜타수학전문학원 가는 길 - 충북 청주 수학학원 · 학원 가는 길 | 같음 | – | 있음 |
| 질문 | 175 | [/q/services-education-art--busan-haeundae/](https://leeminwoo1102.github.io/hakwon-gil/q/services-education-art--busan-haeundae/) | 200 | “해운대 미술학원 추천해 줘” AI가 부른 미술학원 13곳의 가는 길 · 학원 가는 길 | 같음 | 열림 | 있음 |
| 질문 | 175 | [/q/services-education-english--seoul-songpa/](https://leeminwoo1102.github.io/hakwon-gil/q/services-education-english--seoul-songpa/) | 200 | “송파 영어학원 추천해 줘” AI가 부른 영어학원 11곳의 가는 길 · 학원 가는 길 | 같음 | – | 있음 |
| 질문 | 175 | [/q/services-fitness-martial-arts--yangsan/](https://leeminwoo1102.github.io/hakwon-gil/q/services-fitness-martial-arts--yangsan/) | 200 | “양산 태권도장 추천해 줘” AI가 부른 태권도장 8곳의 가는 길 · 학원 가는 길 | 같음 | – | 있음 |
| 종목(카테고리) | 5 | [/c/services-education-english/](https://leeminwoo1102.github.io/hakwon-gil/c/services-education-english/) | 200 | AI가 부른 영어학원 630곳의 문 앞 보행 위험 · 학원 가는 길 | 같음 | 열림 | 있음 |
| 종목(카테고리) | 5 | [/c/services-education-art/](https://leeminwoo1102.github.io/hakwon-gil/c/services-education-art/) | 200 | AI가 부른 미술학원 536곳의 문 앞 보행 위험 · 학원 가는 길 | 같음 | – | 있음 |
| 종목(카테고리) | 5 | [/c/services-fitness-martial-arts/](https://leeminwoo1102.github.io/hakwon-gil/c/services-fitness-martial-arts/) | 200 | AI가 부른 태권도장 276곳의 문 앞 보행 위험 · 학원 가는 길 | 같음 | – | 있음 |
| 지역 | 56 | [/r/gangneung/](https://leeminwoo1102.github.io/hakwon-gil/r/gangneung/) | 200 | 강원 강릉 AI 추천 학원 가는 길 - 초등학교 10곳 기준 · 학원 가는 길 | 같음 | 열림 | 있음 |
| 지역 | 56 | [/r/daegu/](https://leeminwoo1102.github.io/hakwon-gil/r/daegu/) | 200 | 대구 AI 추천 학원 가는 길 - 초등학교 42곳 기준 · 학원 가는 길 | 같음 | – | 있음 |
| 지역 | 56 | [/r/cheongju/](https://leeminwoo1102.github.io/hakwon-gil/r/cheongju/) | 200 | 충북 청주 AI 추천 학원 가는 길 - 초등학교 31곳 기준 · 학원 가는 길 | 같음 | – | 있음 |
| 학교 | 1,236 | [/s/S000003568/](https://leeminwoo1102.github.io/hakwon-gil/s/S000003568/) | 200 | 춘천교육대학교부설초등학교(강원도 춘천시)에서 걸어가는 AI 추천 학원 1곳 · 학원 가는 길 | 같음 | 열림 | 있음 |
| 학교 | 1,236 | [/s/S090002458/](https://leeminwoo1102.github.io/hakwon-gil/s/S090002458/) | 200 | 매탄초등학교(경기도 수원시 영통구)에서 걸어가는 AI 추천 학원 5곳 · 학원 가는 길 | 같음 | – | 있음 |
| 학교 | 1,236 | [/s/S170000834/](https://leeminwoo1102.github.io/hakwon-gil/s/S170000834/) | 200 | 이도초등학교(제주특별자치도 제주시)에서 걸어가는 AI 추천 학원 3곳 · 학원 가는 길 | 같음 | – | 있음 |
| 그 밖 | 8 | [/spots/](https://leeminwoo1102.github.io/hakwon-gil/spots/) | 200 | 먼저 고칠 자리: AI 추천 학원 가는 길이 겹치는 위험 구간 30곳 · 학원 가는 길 | 같음 | 열림 | 있음 |
| 그 밖 | 8 | [/q/](https://leeminwoo1102.github.io/hakwon-gil/q/) | 200 | AI에게 물은 학원 추천 질문 175개 · 학원 가는 길 | 같음 | – | 있음 |
| 그 밖 | 8 | [/r/](https://leeminwoo1102.github.io/hakwon-gil/r/) | 200 | 지역별 AI 추천 학원 가는 길 · 학원 가는 길 | 같음 | – | 있음 |
| 그 밖 | 8 | [/c/](https://leeminwoo1102.github.io/hakwon-gil/c/) | 200 | 종목별 AI 추천 학원 문 앞 보행 위험 · 학원 가는 길 | 같음 | – | 있음 |
| 그 밖 | 8 | [/](https://leeminwoo1102.github.io/hakwon-gil/) | 200 | 학원 가는 길 - AI가 추천한 학원까지, 아이가 몇 걸음 돌아가면 덜 위험한지 | 같음 | – | 있음 |
| 그 밖 | 8 | [/go/](https://leeminwoo1102.github.io/hakwon-gil/go/) | 200 | 같이 걷기 - 걸으면서 위험 구간 알림 · 학원 가는 길 | 같음 | – | 있음 |
| 그 밖 | 8 | [/about/](https://leeminwoo1102.github.io/hakwon-gil/about/) | 200 | 계산 방법과 데이터 출처 · 학원 가는 길 | 같음 | – | 있음 |
| 그 밖 | 8 | [/3d/](https://leeminwoo1102.github.io/hakwon-gil/3d/) | 200 | GROV-3D로 보는 학원 가는 길 — AI가 부른 학원까지 걷는 길과 위험 구간 · 학원 가는 길 | 같음 | – | – |
