# 글꼴

화면 글꼴은 **Gothic A1**(한양정보통신, SIL Open Font License 1.1) 한 가지입니다. 굵기 400·700·900만 씁니다.
도로 표지와 공공 안내문에서 보던 굵은 고딕에 가까워서 골랐습니다.

- `gothic-a1.tar.gz` — `fonts.css`, 글자 범위별로 나눈 woff2 297개, 라이선스 전문(`OFL.txt`)
- `site/render.py` 가 화면을 만들 때 `dist/assets/fonts/` 에 풉니다. 브라우저는 그 화면에 나온 글자의 파일만 받습니다.
- 글꼴 파일은 Google Fonts 배포본을 Fontsource(`@fontsource/gothic-a1`)에서 가져왔고 고치지 않았습니다.
- 외부 글꼴 서버를 부르지 않습니다.
