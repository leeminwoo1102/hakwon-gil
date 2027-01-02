# view3d: GROV-3D 화면

`/3d/` 주소에서 열리는 화면입니다. 학교 정문에서 AI가 추천한 학원까지 가는 두 경로를 전국 보행 위험 3D 지도 위에 표시합니다.

## 새로 만든 부분과 기존에 있던 부분

| | 만든 사람과 시기 | 저장소에 포함된 형태 |
|---|---|---|
| GROV-3D 엔진(Three.js로 만든 전국 50m 격자 3D 지도, 카메라, 경로 표시) | 이민우, 이 공모전 이전에 만든 개인 연구 프로젝트 | `pack/engine.tar.gz`. 빌드된 파일만 포함하며 소스는 공개하지 않습니다 |
| GenRank.com 측정값과 경로를 엔진에 표시하는 코드 | 이번 공모전에서 새로 제작 | `overlay.js`, `overlay.css`, `assemble.py`, `../tests/view3d_check.py` |

`overlay.js`는 엔진을 `window.__GROV__`로만 제어합니다. 주소의 `?p=학원&s=학교`를 읽고, 사이트에서 만든 `data/p/{학원}.json`을 불러옵니다. 이 파일에는 GenRank.com API의 AI별 최근 4주 기록, 원본 질문과 브랜드 주소, 측정 주, 그리고 `pipeline/routes.py`에서 찾은 두 경로가 들어 있습니다. 경로를 엔진에 그리고, 옆 패널에 숫자와 GenRank.com 원본 링크를 표시합니다. 전국 화면에는 `data/3d.json`의 학원 위치를 점으로 표시합니다. 경로와 숫자는 학원 페이지와 같은 계산 결과이며 화면에서 다시 계산하지 않습니다.

## 파일

- `overlay.js`, `overlay.css`: 경로와 이름표, 옆 패널, 범례와 버튼을 표시하는 코드와 스타일. 엔진의 메뉴는 감추고 사이트와 같은 디자인을 사용
- `assemble.py`: `pack/`의 압축을 풀고 엔진의 `index.html`에 옆 패널을 추가해 `dist/3d/`를 만드는 스크립트(`site/render.py` 다음에 실행)
- `make_pack.py`: 원본 데이터에서 공개용 파일을 만든 스크립트(원본 데이터가 있는 제작자의 PC에서만 실행 가능)
- `preview.jpg`: 화면 이미지. 배포할 때는 `tests/view3d_check.py --shot`이 그 주의 예시 경로로 다시 촬영합니다
- `pack/engine.tar.gz`: 엔진 빌드 파일(HTML, JS, CSS, 글꼴)
- `pack/grid.tar.gz`: `manifest.json`, `regions.json`, `core/base.bin.gz`
- `pack/tiles-ped.tar.gz`: 보행로 타일 `roads/ped/{tx}_{ty}.bin`
- `pack/buildings.tar.gz`: 학교와 아파트 건물 타일 `buildings/{tx}_{ty}.bin`

## 공개하는 데이터와 공개하지 않는 데이터

| 공개하는 데이터 | 출처 | 이용 조건 |
|---|---|---|
| 격자 619,675개의 위치(gx, gy)와 위험 등급 1~3 | GROV 모델(이민우) | 제작자의 연구 결과. `inputs/cells.npz`와 같은 내용 |
| 시·도와 시·군·구의 이름, 중심, 범위, 등급별 격자 수 | 위 격자를 행정구역별로 집계 | 위와 같음 |
| 보행로 타일, 건물 타일 | OpenStreetMap 한국 추출본(Geofabrik)을 가공 | © OpenStreetMap contributors, **ODbL 1.0**. 두 파일도 ODbL로 공개합니다 |

다음 데이터는 공개하지 않습니다: 모델 점수(등급별 대표값 985·950·865로 대체), 격자별 원자료(인구, 사업체, 횡단보도, 사고 수 등은 0으로 대체), 원자료 레이어와 교통량, 차량 도로망, 학교와 아파트 출입구, 모델 계수, 시·군·구별 사고·인구·교통량 집계. 그래서 공개 버전에서는 원자료 레이어, 차량 경로, 교통량 시뮬레이션 메뉴를 숨겼고, 기둥의 높이와 색은 세 단계입니다(빨간색 상위 3%, 주황색 상위 7%, 노란색 상위 20%).

타일 형식: 헤더 16바이트(파일 종류 4글자, 버전 u16, 예약 u16, 개수 u32 두 개) 다음에 열마다 (위치 u32, 길이 u32) 목록이 있고, 그 뒤에 열 데이터가 이어집니다. 열 이름과 자료형은 `grid.tar.gz`에 있는 `manifest.json`의 `files["roads/ped"].columns`, `files["buildings"].columns`에 있습니다. 좌표계는 EPSG:5179이고 타일 한 칸은 3.2km입니다.

## 실행

```bash
python site/render.py            # dist/, dist/data/p/*.json, dist/data/3d.json
python view3d/assemble.py        # dist/3d/
python tests/view3d_check.py     # 경로 표시, 원본 링크, 학원 페이지와 같은 숫자인지 확인 → docs/view3d-report.md
```

용량이 큰 화면이므로 PC에서 보는 것이 좋습니다. WebGL2를 사용할 수 없거나 엔진이 실행되지 않으면 옆 패널에서 기본 페이지로 안내합니다.
