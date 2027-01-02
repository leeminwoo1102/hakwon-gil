"""주소를 찾을 수 없다는 화면(404)에 쓰는 아이 그림. 먼저 kid.py로 kid.blend를 만들어야 함"""
import bpy, math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from where import OUT, ASSETS
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=OUT+'kid.blend'); SC=bpy.context.scene
w=bpy.data.worlds.new('w'); SC.world=w; w.use_nodes=True; b=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND'); b.inputs[0].default_value=(.82,.88,.95,1); b.inputs[1].default_value=.9
s=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); s.data.energy=3.2; s.data.angle=.03; s.data.color=(1,.94,.85); s.rotation_euler=(.85,.1,2.5); SC.collection.objects.link(s)
me=bpy.data.meshes.new('f'); me.from_pydata([(-4,-4,0),(4,-4,0),(4,4,0),(-4,4,0)],[],[(0,1,2,3)]); f=bpy.data.objects.new('f',me); SC.collection.objects.link(f); f.is_shadow_catcher=True
c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); SC.collection.objects.link(c); SC.camera=c; c.data.lens=70; d=Vector((math.sin(math.radians(32)),math.cos(math.radians(32)),.16)).normalized(); c.location=Vector((0.03,0,.60))+d*3.15; c.rotation_euler=d.to_track_quat('Z','Y').to_euler()
SC.render.engine='CYCLES'; SC.cycles.samples=96; SC.cycles.use_denoising=True; SC.render.film_transparent=True; SC.render.resolution_x=720; SC.render.resolution_y=840; SC.view_settings.view_transform='Standard'; SC.render.filepath=OUT+'kid_picture.png'; bpy.ops.render.render(write_still=True)

# 바닥 그림자를 가장자리에서 옅어지게 해, 흰 화면에 놓아도 네모난 경계가 보이지 않게 함
import numpy as np
from PIL import Image
a=np.asarray(Image.open(OUT+'kid_picture.png').convert('RGBA')).astype(float).copy(); h,w=a.shape[:2]; y,x=np.mgrid[0:h,0:w]
k=np.clip((1-np.hypot((x-w*.5)/(w*.46),(y-h*.80)/(h*.19)))/.55,0,1); k=k*k*(3-2*k); floor=(a[:,:,:3].max(2)<40)&(a[:,:,3]<150); a[:,:,3]=np.where(floor,a[:,:,3]*k,a[:,:,3])
Image.fromarray(a.round().clip(0,255).astype('uint8'),'RGBA').save(ASSETS+'kid.webp',quality=90,method=6)
