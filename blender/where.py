"""폴더의 자리. 이 폴더의 스크립트는 모두 여기에서 자리를 가져옵니다.
  HERE    이 폴더(blender/)                ROOT   저장소
  STREET  사이트에서 쓰는 3D 부품과 재질      ASSETS 사이트에서 쓰는 그림
  TEX     내려받은 사진 재질(textures.py)    OUT    블렌더 파일과 중간 그림       WEB  압축하기 전의 모델(.glb)
TEX, OUT, WEB은 저장소에 올리지 않는 작업 폴더(blender/work/)에 두고, BLENDER_WORK로 바꿀 수 있습니다."""
import os, pathlib
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; WORK = pathlib.Path(os.environ.get('BLENDER_WORK', HERE / 'work'))
STREET, ASSETS = os.environ.get('STREET_OUT', f'{ROOT}/site/assets/street/'), f'{ROOT}/site/assets/'
TEX, OUT, WEB, ART = (f'{p}/' for p in (WORK / 'tex', WORK / 'out', WORK / 'web', HERE / 'art'))
for p in (TEX + 'a', TEX + 'b', OUT + 'facade', WEB): os.makedirs(p, exist_ok=True)
