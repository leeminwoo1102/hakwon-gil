# 글꼴

화면 글꼴은 **Gothic A1**(한양정보통신, SIL Open Font License 1.1) 하나이며, 굵기는 400·700·900만 사용합니다.
도로 표지와 공공 안내문에 쓰이는 굵은 고딕과 비슷해서 골랐습니다.

- `gothic-a1-ttf.tar.gz`: 원본 글꼴 파일 3개(Regular, Bold, Black, Version 2.50). Google Fonts 저장소(`google/fonts`의 `ofl/gothica1`)의 파일을 그대로 사용했습니다.
  `site/typecut.py`가 화면을 만들 때마다 이 사이트에 나오는 글자(천 자 정도)만 골라 `dist/assets/type.css` 파일 하나에 넣습니다.
  굵기 하나가 1MB에서 53KB 정도로 줄고 스타일과 함께 전송되므로, 브라우저가 글꼴 파일을 따로 받지 않습니다. 공유 이미지(`site/share_image.py`)에도 같은 원본을 사용합니다.
- `gothic-a1.tar.gz`: `fonts.css`, 글자 범위별로 나눈 woff2 파일 297개, 라이선스 전문(`OFL.txt`). Fontsource(`@fontsource/gothic-a1`)에서 가져왔으며 수정하지 않았습니다.
  화면에 없는 글자를 검색창에 입력할 때만 사용합니다. 입력창을 누르면 목록을 받고, 입력한 글자가 들어 있는 파일만 받습니다(`site/assets/app.js` 1).
- 글자 수를 줄인 것 외에는 글꼴을 수정하지 않았습니다. 저작권과 라이선스 정보는 줄인 파일에도 그대로 있습니다. 이 글꼴에는 예약된 글꼴 이름(Reserved Font Name)이 없어 같은 이름을 사용합니다.
- Gothic A1에 없는 글자(학원 이름에 있는 한자 몇 자)는 기기에 설치된 글꼴로 표시됩니다. 해당 글자는 `dist/assets/type.json`의 `notInFont`에서 확인할 수 있습니다.
- 외부 글꼴 서버는 사용하지 않습니다.
