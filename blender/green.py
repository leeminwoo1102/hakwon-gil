"""잔디밭 한 장(1.4m, 이어 붙일 수 있음)과 회양목 울타리, 둥근 떨기나무. 나무와 같은 잎 그림(leaf.png)을 작게 붙여 만든다
쓰기: python green.py grass | hedge | bush"""
import bpy, bmesh, math, random, sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from where import WEB, OUT
from mathutils import Vector, Matrix
from car import mat, obj
from bake import glb
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)
def grass(S=1.4, n=52000):
    """풀잎 5만 2천 장을 심은 잔디를 바로 위에서 구움. 가장자리를 넘은 잎은 반대쪽에도 심어 이어지게 함"""
    reset(); sc = bpy.context.scene; r = random.Random(11); bm = bmesh.new()
    cols = [(.070, .125, .022), (.095, .160, .030), (.120, .185, .040), (.160, .205, .060), (.215, .200, .090)]; ms = [mat('g%d' % i, c, 0, .7) for i, c in enumerate(cols)]
    clump = [(r.random()*S, r.random()*S, r.uniform(.6, 1.35)) for _ in range(160)]
    for i in range(n):
        x, y = r.random()*S, r.random()*S; k = min(clump, key=lambda c: min(abs(c[0]-x), S-abs(c[0]-x))**2+min(abs(c[1]-y), S-abs(c[1]-y))**2)[2] if i % 3 == 0 else 1
        L = r.uniform(.028, .062)*k; a = r.random()*6.283; lean = r.uniform(.25, 1.0); w = r.uniform(.0012, .0023); d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0))*w; m = r.choices(range(5), (22, 34, 26, 12, 6))[0]
        for ox in {0, S if x < .07 else -S if x > S-.07 else 0}:
            for oy in {0, S if y < .07 else -S if y > S-.07 else 0}:
                b = Vector((x+ox, y+oy, 0)); p1 = b+d*L*lean*.35+Vector((0, 0, L*.6)); p2 = b+d*L*lean+Vector((0, 0, L*(1.05-.5*lean)))
                v = [bm.verts.new(q) for q in (b-s, b+s, p1+s*.8, p1-s*.8, p2)]; f = bm.faces.new(v[:4]); f.material_index = m; f = bm.faces.new((v[3], v[2], v[4])); f.material_index = m
    obj('blades', bm, ms, False); g = bmesh.new(); bmesh.ops.create_grid(g, x_segments=1, y_segments=1, size=S); o = obj('soil', g, [mat('soil', (.040, .046, .018), 0, 1.)]); o.location = (S/2, S/2, 0)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.type = 'ORTHO'; cam.data.ortho_scale = S; cam.location = (S/2, S/2, 2); sc.collection.objects.link(cam); sc.camera = cam
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; bg = next(x for x in wd.node_tree.nodes if x.type == 'BACKGROUND'); bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 1.35
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x = sc.render.resolution_y = 1024; sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = OUT+'grass.png'; bpy.ops.render.render(write_still=True)
def cards(pts, half, C, seed, core):
    """표면의 점(위치, 바깥 방향)마다 잎 그림 조각을 붙이고, 속에는 어두운 덩어리를 넣어 비쳐 보이지 않게 함"""
    r = random.Random(seed); bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); col = bm.loops.layers.color.new('ao'); N = []
    for p, out, sh in pts:
        f = (out+Vector((r.uniform(-.7, .7), r.uniform(-.7, .7), r.uniform(-.35, .7)))).normalized(); rot = f.to_track_quat('Z', 'Y') @ Matrix.Rotation(r.uniform(0, 6.28), 3, 'Z').to_quaternion(); s = half*r.uniform(.8, 1.2)
        fc = bm.faces.new([bm.verts.new(p+rot @ Vector((x*s, y*s, 0))) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); u0 = r.choice((0, 1))
        for l, (u, v) in zip(fc.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = (1-u if u0 else u, v); l[col] = (sh, sh, sh, 1)
        N += [(out*.8+Vector((0, 0, .35))).normalized()]*4
    me = bpy.data.meshes.new('leaves'); bm.to_mesh(me); bm.free(); lm = bpy.data.materials.new('leaf'); lm.use_nodes = True; me.materials.append(lm); me.normals_split_custom_set([N[l.vertex_index] for l in me.loops]); lv = bpy.data.objects.new('leaves', me); bpy.context.scene.collection.objects.link(lv)
    co = obj('core', core, [mat('core', (.016, .028, .010), 0, 1.)]); a = co.data.color_attributes.new('ao', 'BYTE_COLOR', 'CORNER')
    for d in a.data: d.color = (1, 1, 1, 1)
    for o in (co, lv): o.data.color_attributes.active_color_index = 0; o.data.color_attributes.render_color_index = 0
    return co, lv
def hedge(n=170, name='hedge', lo=False):
    """길이 1.2m, 폭 0.6m, 높이 0.55m의 네모나게 깎은 울타리"""
    reset(); r = random.Random(3); L, W, H = 1.2, .6, .55; P = []
    for i in range(n):
        q = r.random(); x = r.uniform(-L/2, L/2)
        if q < .36: p, o = Vector((x, r.uniform(-W/2, W/2), H)), Vector((0, 0, 1))
        elif q < .84: s = 1 if q < .6 else -1; z = r.uniform(.05, H); p, o = Vector((x, s*W/2, z)), Vector((0, s, .1))
        else: s = 1 if q < .92 else -1; z = r.uniform(.05, H); p, o = Vector((s*L/2, r.uniform(-W/2, W/2), z)), Vector((s, 0, .1))
        P.append((p-o*.03, o, min(1, .46+.5*p.z/H+r.uniform(-.06, .06))))
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.)
    for v in bm.verts: v.co = Vector((v.co.x*L, v.co.y*(W-.07), (v.co.z+.5)*(H-.05)))
    a, b = cards(P, .30 if lo else .17, None, 5, bm); glb([a, b], WEB+name+'.glb', export_image_format='NONE'); print(name, sum(len(p.vertices)-2 for o in (a, b) for p in o.data.polygons), '삼각형')
def bush(n=120, name='bush', lo=False):
    """둥근 떨기나무: 지름 1m, 높이 0.75m"""
    reset(); r = random.Random(8); P = []; R = Vector((.5, .5, .42))
    for i in range(n):
        g = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized(); g.z = abs(g.z)*.9-.15 if r.random() < .75 else g.z; p = Vector((g.x*R.x, g.y*R.y, .36+g.z*R.z*.9)); p.z = max(.04, p.z); P.append((p*.97, g.normalized(), min(1, .42+.55*p.z/.75)))
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1 if lo else 2, radius=1.)
    for v in bm.verts: v.co = Vector((v.co.x*.44, v.co.y*.44, max(0, .36+v.co.z*.36)))
    a, b = cards(P, .33 if lo else .19, None, 6, bm); glb([a, b], WEB+name+'.glb', export_image_format='NONE'); print(name, sum(len(p.vertices)-2 for o in (a, b) for p in o.data.polygons), '삼각형')
if __name__ == '__main__':
    for w in sys.argv[1:]: dict(grass=grass, hedge=hedge, bush=bush, lo=lambda: (hedge(26, 'hedge_lo', True), bush(22, 'bush_lo', True)))[w]()
