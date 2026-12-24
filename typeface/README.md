# 글꼴

화면 글꼴은 **Gothic A1**(한양정보통신, SIL Open Font License 1.1) 한 가지입니다. 굵기 400·700·900만 씁니다.
도로 표지와 공공 안내문에서 보던 굵은 고딕에 가까워서 골랐습니다.

- `gothic-a1-ttf.tar.gz` — 원본 글꼴 파일 3개(Regular·Bold·Black, Version 2.50). Google Fonts 저장소(`google/fonts`의 `ofl/gothica1`)의 파일 그대로입니다.
  `site/typecut.py`가 화면을 만들 때마다 이 사이트 화면에 나오는 글자(천 자쯤)만 남겨 `dist/assets/type.css` 한 파일에 넣습니다.
  한 굵기가 1MB에서 53KB쯤으로 줄고, 스타일과 같이 받기 때문에 브라우저가 글꼴 파일을 따로 받지 않습니다. 공유 그림(`site/share_image.py`)도 같은 원본을 씁니다.
- `gothic-a1.tar.gz` — `fonts.css`, 글자 범위별로 나눈 woff2 297개, 라이선스 전문(`OFL.txt`). Fontsource(`@fontsource/gothic-a1`)에서 가져왔고 고치지 않았습니다.
  화면에 없는 글자, 곧 검색 칸에 치는 글자만 맡습니다. 입력 칸을 누를 때 목록을 받고, 친 글자가 든 조각만 받습니다(`site/assets/app.js` 1).
- 글자 수를 줄인 것 말고는 글꼴을 고치지 않았습니다. 저작권·라이선스 이름표는 줄인 파일에도 그대로 있습니다. 이 글꼴은 예약된 글꼴 이름(Reserved Font Name)을 두지 않아 같은 이름으로 씁니다.
- Gothic A1에 없는 글자(학원 이름에 든 한자 몇 자)는 기기 글꼴로 보입니다. 어떤 글자인지는 `dist/assets/type.json`의 `notInFont`에 적힙니다.
- 외부 글꼴 서버를 부르지 않습니다.
