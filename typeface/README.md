# 글꼴

화면 글꼴은 **Pretendard** 1.3.9(길형진, SIL Open Font License 1.1) 하나이며, 굵기는 400·600·700만 사용합니다.
작은 글자에서도 숫자와 한글의 굵기가 고르게 보여서, 거리와 횟수를 견주는 화면에 맞다고 보아 골랐습니다.

- `PretendardVariable.woff2`: 굵기를 이어서 담은 원본 글꼴. `site/typecut.py`가 화면을 만들 때마다 이 사이트에 나오는 글자(천 자 남짓)와 사용하는 굵기(400~700)만 골라 스타일 파일에 넣습니다.
  2MB가 140KB 정도로 줄고 스타일과 함께 전송되므로, 브라우저가 글꼴 파일을 따로 받지 않습니다. 대부분의 화면에 나오는 글자는 `dist/assets/type.css`에, 이름에 가끔 나오는 글자는 `type-more.css`에 나누어 담습니다.
- `pretendard-ttf.tar.gz`: 원본 글꼴 파일 3개(Regular, SemiBold, Bold)와 라이선스 전문(`OFL.txt`). 공유 이미지(`site/share_image.py`)를 그릴 때 사용합니다.
- `pretendard.tar.gz`: `fonts.css`, 글자 범위별로 나눈 woff2 파일 92개, 라이선스 전문. npm의 `pretendard` 패키지에서 가져온 보통 굵기(400) 조각이며 수정하지 않았습니다.
  화면에 없는 글자를 검색창에 입력할 때만 사용합니다. 입력창을 누르면 목록을 받고, 입력한 글자가 들어 있는 파일만 받습니다(`site/assets/app.js` 1).
- 글자를 추린 파일의 이름은 **HG Sans**입니다. Pretendard는 예약된 글꼴 이름(Reserved Font Name)이어서, 수정한 파일에는 그 이름을 쓸 수 없기 때문입니다. 글자 수와 굵기의 범위를 줄이고 이름을 바꾼 것 외에는 수정하지 않았으며, 저작권과 라이선스 정보는 추린 파일에도 그대로 있습니다.
- Pretendard에 없는 글자(학원 이름에 있는 한자)는 기기에 설치된 글꼴로 표시됩니다. 해당 글자는 `dist/assets/type.json`의 `notInFont`에서 확인할 수 있습니다.
- 외부 글꼴 서버는 사용하지 않습니다.
