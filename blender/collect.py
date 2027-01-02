"""작업 폴더의 블렌더 파일을 models/에 모음: 쓰인 그림을 파일 안에 넣고 압축해서 저장하므로, 파일 하나만 내려받아도 그대로 열림. 쓰기: python collect.py"""
import bpy, os, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); from where import HERE, OUT
for n in ('sedan', 'van', 'kid', 'tree', 'tree2', 'pole', 'signal'):
    bpy.ops.wm.open_mainfile(filepath=f'{OUT}{n}.blend'); bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.file.pack_all()
    f = HERE / 'models' / f'{n}.blend'; bpy.ops.wm.save_as_mainfile(filepath=str(f), compress=True); print(n, os.path.getsize(f) // 1024, 'KB', [i.name for i in bpy.data.images])
