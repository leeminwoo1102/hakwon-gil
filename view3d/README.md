# view3d — GROV-3D 화면

`/3d/` 주소로 열리는 화면입니다. 학교 정문에서 AI가 이름을 부른 학원까지 걷는 두 길을 전국 보행 위험 3D 지도 위에 그립니다.

## 무엇이 새것이고 무엇이 원래 있던 것인가

| | 누가 언제 | 저장소에 있는 모습 |
|---|---|---|
| GROV-3D 엔진 (Three.js로 만든 전국 50m 격자 3D 지도, 카메라, 경로 리본) | 이민우, 이 공모전 전에 만든 개인 연구 프로젝트 | `pack/engine.tar.gz` — 빌드된 묶음. 소스는 공개하지 않음 |
| GenRank.com 측정값과 걷는 길을 엔진에 얹는 코드 | 이번 공모전에서 새로 만듦 | `overlay.js`, `overlay.css`, `assemble.py`, `../tests/view3d_check.py` |

`overlay.js`는 엔진을 `window.__GROV__`로만 다룹니다. 주소의 `?p=학원&s=학교`를 읽고, 사이트가 만든 `data/p/{학원}.json`(GenRank.com API의 AI별 최근 4주 기록·원본 질문과 브랜드 주소·측정 주, 그리고 `pipeline/routes.py`가 찾은 두 길)을 읽어, 길을 엔진의 경로 리본으로 그리고 옆 판에 숫자와 GenRank.com 원본 링크를 적습니다. 전국 화면에는 `data/3d.json`의 학원 위치를 점으로 찍습니다. 길과 숫자는 요약 페이지와 같은 계산 결과이고 화면에서 다시 계산하지 않습니다.

## 파일

- `overlay.js` · `overlay.css` — 얹는 코드와 옆 판 모양
- `assemble.py` — `pack/`을 풀고 엔진의 `index.html`에 옆 판을 끼워 `dist/3d/`를 만듦 (`site/render.py` 다음에 실행)
- `make_pack.py` — 원본 데이터 묶음에서 공개판을 만든 스크립트(만든 사람 PC에서만 돎: 원본 묶음이 있어야 함)
- `preview.jpg` — 화면 그림. 배포할 때는 `tests/view3d_check.py --shot`이 그 주의 예시 길로 다시 찍음
- `pack/engine.tar.gz` — 엔진 빌드(HTML, JS, CSS, 글꼴)
- `pack/grid.tar.gz` — `manifest.json`, `regions.json`, `core/base.bin.gz`
- `pack/tiles-ped.tar.gz` — 보행망 타일 `roads/ped/{tx}_{ty}.bin`
- `pack/buildings.tar.gz` — 학교·아파트 건물 타일 `buildings/{tx}_{ty}.bin`

## 공개판 데이터에 든 것과 뺀 것

| 든 것 | 출처 | 조건 |
|---|---|---|
| 격자 619,675개의 위치(gx, gy)와 위험 등급 1~3 | GROV 모델(이민우) | 만든 사람의 연구 결과물. `inputs/cells.npz`와 같은 내용 |
| 시·도, 시·군·구 이름과 중심·범위, 등급별 격자 수 | 위 격자를 행정구역으로 묶은 것 | 위와 같음 |
| 보행망 타일, 건물 타일 | OpenStreetMap 한국 추출본(Geofabrik)에서 가공 | © OpenStreetMap contributors, **ODbL 1.0**. 이 두 묶음도 ODbL로 내놓습니다 |

뺀 것: 모델 원점수(등급 대표값 985·950·865로 바꿈), 격자별 원자료 열(인구, 사업체, 횡단보도, 사고 수 등 — 0으로 채움), 원자료 레이어와 교통량 묶음, 차량 도로망, 학교·아파트 출입구 묶음, 모델 계수, 시·군·구별 사고·인구·교통량 집계. 그래서 공개판에서는 엔진의 원자료 레이어·차량 경로·교통량 시뮬레이션 메뉴를 감췄고, 기둥 높이와 색은 세 단계입니다(빨강 상위 3% · 주황 상위 7% · 노랑 상위 20%).

타일 형식: 머리 16바이트(파일 종류 4글자, 판 번호 u16, 예약 u16, 개수 u32 두 개) 다음에 열마다 (위치 u32, 길이 u32) 목록이 오고 그 뒤가 열 자료입니다. 열 이름과 자료형은 `grid.tar.gz` 안 `manifest.json`의 `files["roads/ped"].columns`, `files["buildings"].columns`에 적혀 있습니다. 좌표계는 EPSG:5179, 타일 한 칸은 3.2km입니다.

## 실행

```bash
python site/render.py            # dist/ 와 dist/data/p/*.json, dist/data/3d.json
python view3d/assemble.py        # dist/3d/
python tests/view3d_check.py     # 길이 그려지는지, 원본 링크, 숫자가 요약 페이지와 같은지 → docs/view3d-report.md
```

무거운 화면이라 PC를 권합니다. WebGL2가 없거나 엔진이 뜨지 못하면 옆 판이 요약 페이지로 안내합니다.
