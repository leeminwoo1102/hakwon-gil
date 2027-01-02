"""승용차와 승합차를 만들어 .blend로 저장하고 브라우저용 .glb로 내보낸다. --look 을 붙이면 확인용 그림도 렌더링"""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from make_cars import *; from bake import ao, glb
import os
for what, paint in (('sedan', (.20, .23, .27)), ('van', (.80, .81, .80))):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    o, face = (sedan if what == 'sedan' else van)(paint)
    for x in (o, face): x.modifiers.new('tri', 'TRIANGULATE'); ao(x, 32)
    bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}{what}.blend'); glb([o, face], f'{WEB}{what}.glb', export_image_format='NONE')
    print(what, '삼각형', sum(len(p.vertices)-2 for x in (o, face) for p in x.data.polygons), 'KB', os.path.getsize(f'{WEB}{what}.glb')//1024)
if '--look' in sys.argv:
    bpy.ops.wm.open_mainfile(filepath=OUT+'van.blend'); cam = studio(); look(cam, (3.6, -3.6, 1.35), (0, 1.9, .8), 42); bpy.context.scene.render.filepath = OUT+'van_look.png'; bpy.ops.render.render(write_still=True)
    bpy.ops.wm.open_mainfile(filepath=OUT+'sedan.blend'); cam = studio(); look(cam, (3.3, -3.2, 1.3), (0, 1.6, .6), 42); bpy.context.scene.render.filepath = OUT+'sedan_look.png'; bpy.ops.render.render(write_still=True); look(cam, (-3.2, 7.8, 1.4), (0, 3.2, .65), 42); bpy.context.scene.render.filepath = OUT+'sedan_look_back.png'; bpy.ops.render.render(write_still=True)
