"""횡단보도 앞에 선 아이(키 122cm, 초등학교 1학년 여자·남자 평균에 가까움). 앞은 +Y. 노란 안전 모자와 노란 가방.
   쓰기: python kid.py [미리보기.png]"""
import bpy, bmesh, math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from where import OUT, WEB
from mathutils import Vector, Matrix
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene
def lin(h): h = h.lstrip('#'); return [((c / 12.92) if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))] + [1]
def mat(n, col, rough=.8):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; return m
M = dict(skin=mat('skin', '#e9bd98', .6), hair=mat('hair', '#2a1c14', .7), hat=mat('hat', '#f6c51b', .75), coat=mat('coat', '#3f6ea8', .85), coat2=mat('coat2', '#2f5587', .85), pants=mat('pants', '#2b3038', .9), shoe=mat('shoe', '#f2f2ee', .6), sole=mat('sole', '#c9cbc9', .8), bag=mat('bag', '#f6c51b', .7), bag2=mat('bag2', '#d9a50f', .7), ref=mat('ref', '#e8ebec', .3), eye=mat('eye', '#1a1512', .3), lip=mat('lip', '#c47f6b', .6))
def add(name, bm, m, sub=0, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); SC.collection.objects.link(o); me.materials.append(M[m])
    for p in me.polygons: p.use_smooth = smooth
    if sub: o.modifiers.new('s', 'SUBSURF').levels = sub
    return o
def ball(name, m, c, r, seg=20, ring=14, cut=None):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=1); r = (r, r, r) if isinstance(r, (int, float)) else r
    if cut is not None: bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < cut], context='VERTS')
    for v in bm.verts: v.co = Vector((v.co.x * r[0] + c[0], v.co.y * r[1] + c[1], v.co.z * r[2] + c[2]))
    return add(name, bm, m)
def tube(name, m, P, R, n=12, caps=True):      # 점 P를 따라 굵기 R로 이은 관
    bm = bmesh.new(); rings = []
    for i, (p, r) in enumerate(zip(P, R)):
        p = Vector(p); a = Vector(P[max(0, i - 1)]); b = Vector(P[min(len(P) - 1, i + 1)]); t = (b - a).normalized(); u = t.cross(Vector((0, 1, .01))).normalized(); v = t.cross(u); rx, ry = (r, r) if isinstance(r, (int, float)) else r
        rings.append([bm.verts.new(p + u * math.cos(k / n * 2 * math.pi) * rx + v * math.sin(k / n * 2 * math.pi) * ry) for k in range(n)])
    for a, b in zip(rings, rings[1:]): [bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])) for k in range(n)]
    if caps: bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return add(name, bm, m)
def block(name, m, c, s, bev=.03, seg=4, rot=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=seg, profile=.5, affect='EDGES')
    R = Matrix.Rotation(rot[0], 3, rot[1]) if rot else Matrix.Identity(3)
    for v in bm.verts: v.co = R @ v.co + Vector(c)
    return add(name, bm, m)
# 몸: 겉옷은 아래로 갈수록 조금 넓어짐
tube('torso', 'coat', [(0, 0, .505), (0, 0, .52), (0, 0, .60), (0, 0, .72), (0, 0, .83), (0, -.004, .885), (0, -.006, .915), (0, -.006, .925)], [(.118, .085), (.142, .104), (.145, .106), (.138, .1), (.132, .094), (.108, .08), (.062, .056), (.05, .046)], 24)
tube('hem', 'coat2', [(0, 0, .500), (0, 0, .530)], [(.146, .108), (.147, .109)], 24); tube('collar', 'coat2', [(0, -.006, .905), (0, -.008, .935)], [(.066, .062), (.058, .056)], 20); tube('neck', 'skin', [(0, -.008, .90), (0, -.004, .965)], [.042, .04], 14)
for s in (-1, 1):
    tube('leg', 'pants', [(s * .064, 0, .54), (s * .066, .002, .40), (s * .067, .006, .29), (s * .067, 0, .16), (s * .067, -.004, .075)], [.073, .064, .054, .05, .05], 14)
    block('shoe', 'shoe', (s * .068, .026, .046), (.082, .175, .062), .026); block('sole', 'sole', (s * .068, .026, .012), (.088, .186, .024), .010, 2)
    hand = s < 0      # 왼손은 가방끈을 잡고, 오른팔은 내림
    P = [(s * .125, -.006, .865), (s * .168, -.012, .80), (s * .190, .002, .70), (s * .150, .092, .735), (s * .118, .112, .785)] if hand else [(s * .125, -.006, .865), (s * .166, -.010, .79), (s * .183, .000, .69), (s * .186, .026, .585), (s * .184, .036, .545)]
    tube('arm', 'coat', P, [.050, .046, .041, .037, .035], 14); tube('cuff', 'coat2', [Vector(P[-2]).lerp(Vector(P[-1]), .55), Vector(P[-2]).lerp(Vector(P[-1]), 1.05)], [.039, .038], 14); e = Vector(P[-1]) + (Vector(P[-1]) - Vector(P[-2])).normalized() * .026; ball('hand', 'skin', e, (.03, .032, .037), 14, 10)
    tube('strap', 'bag2', [(s * .088, -.095, .872), (s * .090, -.045, .915), (s * .090, .03, .905), (s * .092, .083, .845), (s * .098, .098, .76), (s * .112, .078, .665), (s * .125, -.02, .615)], [(.018, .007)] * 7, 8)
# 머리
ball('head', 'skin', (0, 0, 1.045), (.099, .107, .117), 28, 20); ball('nose', 'skin', (0, .108, 1.03), (.011, .012, .01), 10, 8)
for s in (-1, 1): ball('ear', 'skin', (s * .099, -.005, 1.035), (.015, .024, .03), 12, 8); ball('eye', 'eye', (s * .037, .099, 1.046), (.0095, .006, .0125), 12, 8)
block('lip', 'lip', (0, .102, .995), (.030, .006, .006), .002, 1)
# 머리카락: 뒤통수와 옆머리
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=30, v_segments=22, radius=1)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.y > .30 and v.co.z < .42) or v.co.z < -.62 or (v.co.y > -.05 and v.co.z < -.15)], context='VERTS')
for v in bm.verts: v.co = Vector((v.co.x * .108, v.co.y * .118 - .004, v.co.z * .124 + 1.05))
add('hair', bm, 'hair'); ball('hair2', 'hair', (0, -.035, 1.0), (.096, .088, .09), 22, 14)
# 안전 모자: 둥근 챙
ball('hat', 'hat', (0, -.006, 1.083), (.121, .131, .137), 32, 20, cut=-.02)
bm = bmesh.new(); n = 36; prof = [(.985, .0), (1.20, -.030), (1.43, -.062), (1.445, -.070), (1.42, -.076), (1.18, -.046), (.97, -.014)]; rings = [[bm.verts.new((math.cos(k / n * 2 * math.pi) * .121 * r, math.sin(k / n * 2 * math.pi) * .131 * r - .006, 1.083 + z)) for k in range(n)] for r, z in prof]
for a, b in zip(rings, rings[1:]): [bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])) for k in range(n)]
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add('brim', bm, 'hat'); tube('band', 'bag2', [(0, -.006, 1.082), (0, -.006, 1.103)], [(.1225, .1325), (.1215, .1315)], 36, False)
# 책가방
block('bag', 'bag', (0, -.172, .745), (.255, .135, .335), .045, 5); block('pocket', 'bag', (0, -.247, .665), (.205, .045, .145), .02, 4); block('flap', 'bag2', (0, -.245, .742), (.208, .012, .016), .004, 2); block('ref', 'ref', (0, -.2705, .700), (.17, .004, .022), .001, 1); tube('grip', 'bag2', [(-.035, -.15, .905), (-.03, -.15, .935), (.03, -.15, .935), (.035, -.15, .905)], [.007] * 4, 8)
for s in (-1, 1): block('side', 'ref', (s * .129, -.172, .70), (.004, .07, .02), .001, 1)
bpy.ops.object.select_all(action='SELECT'); bpy.context.view_layer.objects.active = bpy.data.objects['torso']; bpy.ops.object.convert(target='MESH'); bpy.ops.object.join(); o = bpy.context.object; o.name = 'kid'
print('면', len(o.data.polygons), '높이', round(max(v.co.z for v in o.data.vertices), 3)); bpy.ops.export_scene.gltf(filepath=WEB+'kid.glb', export_format='GLB', export_apply=True, export_yup=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT+'kid.blend', compress=True)
if len(sys.argv) > 1:
    w = bpy.data.worlds.new('w'); SC.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.75, .82, .9, 1); s = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); s.data.energy = 3; s.rotation_euler = (.8, .2, 2.4); SC.collection.objects.link(s); SC.render.engine = 'CYCLES'; SC.cycles.samples = 24; SC.render.resolution_x = 360; SC.render.resolution_y = 520; SC.view_settings.view_transform = 'Standard'
    from PIL import Image
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); SC.collection.objects.link(c); SC.camera = c; c.data.lens = 70; I = []
    for a in (35, 90, 215):
        d = Vector((math.sin(math.radians(a)), math.cos(math.radians(a)), .18)).normalized(); c.location = Vector((0, 0, .63)) + d * 3.6; c.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); SC.render.filepath = OUT+'kid_look.png'; bpy.ops.render.render(write_still=True); I.append(Image.open(OUT+'kid_look.png').convert('RGB').copy())
    S = Image.new('RGB', (1080, 520)); [S.paste(i, (360 * k, 0)) for k, i in enumerate(I)]; S.save(sys.argv[1])
