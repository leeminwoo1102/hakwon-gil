# 블렌더 원본

사이트의 3D 거리와 첫 화면의 동네 모형은 블렌더로 만들었습니다. 이 폴더에는 모양을 만드는 스크립트와 결과로 나온 블렌더 파일이 있습니다. 모양을 손으로 그리는 대신 Python(`bpy`)으로 만들기 때문에, 숫자를 바꾸고 다시 실행하면 같은 과정으로 새로 만들어집니다.

| 사이트에서 보이는 것 | 만드는 파일 | 블렌더 파일 |
|---|---|---|
| 첫 화면의 동네 모형 | `town/extract.py` → `town/build_hero.py` → `town/post.py`, 격자와 경로 좌표는 `town/overlay.py` | `models/town.blend` |
| 승용차, 승합차 | `make_cars.py`, `car.py`(차체), `front_art.py`(앞뒤 그림), `export_cars.py` | `models/sedan.blend`, `models/van.blend` |
| 아이 | `kid.py`, `kid_picture.py`(페이지를 찾을 수 없다는 화면의 그림) | `models/kid.blend` |
| 나무, 전봇대, 신호등 | `street.py` | `models/tree.blend`, `models/tree2.blend`, `models/pole.blend`, `models/signal.blend` |
| 잔디, 울타리, 덤불 | `green.py` | 사진 재질이 커서 올리지 않음 |
| 아파트, 주택, 상가의 외벽 | `facade.py`(창문, 난간, 간판 자리를 입체로 만들어 정면에서 렌더링) | 위와 같음 |
| 하늘과 반사 | `sky.py`(하늘 사진의 구름과 빛을 정리) | 위와 같음 |

## 동네 모형은 실제 지도입니다

`town/extract.py`는 이번 주 예시 경로(오마초등학교에서 후곡씨앤씨미술학원까지) 둘레의 건물, 도로, 횡단보도, 녹지를 지도 타일에서 읽습니다. `town/build_hero.py`는 건물을 실제 모양과 높이로 세우고, 나무와 자동차는 빈자리에 더합니다. 카메라는 직교 투영이라 위로 떠오른 높이가 화면에서도 일정합니다. 그래서 50m 격자와 두 경로는 그림에 굽지 않고, 투영한 좌표를 SVG로 겹쳐 그립니다. 경로를 고르면 선이 바뀌고, 첫 화면을 열 때 격자가 동네 위로 내려앉습니다.

## 다시 만들기

Python 3.13과 `bpy` 5.3이 필요합니다. 화면을 띄우지 않고 실행합니다.

```bash
pip install bpy==5.3.1 pillow numpy shapely mapbox-earcut
cd blender
python textures.py                         # 사진 재질과 하늘을 Poly Haven에서 받기(CC0)
python street.py; python green.py grass; python green.py hedge; python green.py bush; python green.py lo
python front_art.py && python export_cars.py && python kid.py && python kid_picture.py
python facade.py; python sky.py; python pack.py        # 재질을 사이트에서 쓸 크기로 묶기
(cd ../street3d && npm install) && ./pack_models.sh    # 모델을 gltfpack으로 줄여 site/assets/street/에 저장

cd town                                    # 동네 모형
python extract.py && python build_hero.py town 2200 1916 256 town.png --save && python post.py town.png town 780 1300 2200
python overlay.py town.json town-780.webp,780 town-1300.webp,1300 town-2200.webp,2200      # 격자와 경로의 화면 좌표 → site/town.json
```

중간 결과는 `blender/work/`에 쌓이며 저장소에는 올리지 않습니다. 위치는 `where.py`에서 정합니다.

## 가져온 재료

| 재료 | 출처 | 이용 조건 |
|---|---|---|
| 보도블록, 화강석, 벽돌, 타일, 페인트 벽, 아스팔트 | [Poly Haven](https://polyhaven.com)의 concrete_pavers_02, concrete_pavement, granite_tile, brick_wall_09, long_white_tiles, painted_plaster_wall, asphalt_pit_lane | CC0 |
| 하늘 | Poly Haven의 kloofendal_48d_partly_cloudy_puresky | CC0 |
| 건물, 도로, 횡단보도 | © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, OpenFreeMap 타일 | ODbL |

자동차, 아이, 나무, 외벽, 신호등의 모양은 모두 이 폴더의 스크립트로 직접 만들었습니다. 특정 제조사의 자동차를 따라 만들지 않았고, 번호판은 모두 `00가 0000`입니다.
