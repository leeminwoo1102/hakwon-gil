"""건물 외벽 한 칸(폭 3.4m, 한 층 3.1m)을 블렌더로 만들고, 정면에서 색·노멀·거칠기 세 장으로 굽는다.
브라우저에서는 이 칸들을 실제 건물의 폭과 층수에 맞춰 붙인다. 벽 재질은 Poly Haven(CC0)"""
import bpy, math, sys, random
from mathutils import Vector
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent)); from where import TEX, OUT as O; T, OUT = TEX+'a/', O+'facade/'
W, H = 3.4, 3.1; PX = 512
import os; os.makedirs(OUT, exist_ok=True)
MAT = {}
def mat(name, col=(.5, .5, .5), rough=.8, metal=0., tex=None, size=2., tint=(1, 1, 1), gain=1.):
    if name in MAT: return MAT[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); d = nt.nodes.new('ShaderNodeBsdfDiffuse'); nt.links.new(d.outputs[0], o.inputs[0]); d.inputs[0].default_value = (*col, 1)
    if tex:
        g = nt.nodes.new('ShaderNodeNewGeometry'); s = nt.nodes.new('ShaderNodeSeparateXYZ'); c = nt.nodes.new('ShaderNodeCombineXYZ'); v = nt.nodes.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; v.inputs[3].default_value = 1/size
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(T+tex+'_diff_1k.jpg', check_existing=True); x = nt.nodes.new('ShaderNodeVectorMath'); x.operation = 'MULTIPLY'; x.inputs[1].default_value = tuple(c*gain for c in tint)
        nt.links.new(g.outputs['Position'], s.inputs[0]); nt.links.new(s.outputs[0], c.inputs[0]); nt.links.new(s.outputs[2], c.inputs[1]); nt.links.new(c.outputs[0], v.inputs[0]); nt.links.new(v.outputs[0], t.inputs[0]); nt.links.new(t.outputs[0], x.inputs[0]); nt.links.new(x.outputs[0], d.inputs[0])
    m['rough'], m['metal'] = rough, metal; MAT[name] = m; return m
def box(x0, x1, z0, z1, y0, y1, m):
    me = bpy.data.meshes.new('b'); v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); me.materials.append(m); me.update(); me.validate()
    import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('b', me); bpy.context.scene.collection.objects.link(o); return o
def wall(hole, m, back=.34):
    """hole (x0, x1, z0, z1)을 비운 벽. 벽 겉면은 y=0, 안쪽이 +y"""
    x0, x1, z0, z1 = hole; e = .6
    box(-W/2-e, x0, -e, H+e, 0, back, m); box(x1, W/2+e, -e, H+e, 0, back, m); box(x0, x1, -e, z0, 0, back, m); box(x0, x1, z1, H+e, 0, back, m)
def wall2(hole, m, back=.34):
    """오른쪽 벽 조각(가장 최근의 벽에서 x가 0보다 큰 쪽)을 지우고, 구멍이 하나 더 있는 벽으로 바꿈"""
    for o in [o for o in bpy.context.scene.collection.objects if o.name.startswith('b') and o.data.materials and o.data.materials[0] == m and max(v.co.x for v in o.data.vertices) > W/2+.3 and min(v.co.x for v in o.data.vertices) > -.2]: bpy.data.objects.remove(o)
    x0, x1, z0, z1 = hole; e = .6; box(-.15, x0, -e, H+e, 0, back, m); box(x1, W/2+e, -e, H+e, 0, back, m); box(x0, x1, -e, z0, 0, back, m); box(x0, x1, z1, H+e, 0, back, m)
def window(x0, x1, z0, z1, frame, panes, y=.14, t=.05, seed=0, curtain=True):
    r = random.Random(seed); g = mat('glass', (.035, .045, .055), .06); cu = mat('curtain', (.50, .49, .46), .9); cd = mat('room', (.05, .055, .06), .9)
    box(x0, x1, z0, z0+t, y-.03, y+.05, frame); box(x0, x1, z1-t, z1, y-.03, y+.05, frame); box(x0, x0+t, z0+t, z1-t, y-.03, y+.05, frame); box(x1-t, x1, z0+t, z1-t, y-.03, y+.05, frame)
    for i in range(1, panes): x = x0+(x1-x0)*i/panes; box(x-t*.55, x+t*.55, z0+t, z1-t, y-.02, y+.05, frame)
    box(x0, x1, z0, z1, y+.02, y+.03, g)
    if curtain:
        for s in (0, 1):
            w = (x1-x0)*r.uniform(.12, .34); a = x0+t if s == 0 else x1-t-w; n = max(3, int(w/.07))
            for i in range(n): box(a+w*i/n, a+w*(i+.62)/n, z0+t, z1-t, y+.012, y+.0195, cu)
def sill(x0, x1, z, m, d=.07): box(x0-.06, x1+.06, z-.07, z, -d, .12, m)
def ac(x, z):
    """실외기"""
    b = mat('ac', (.62, .62, .60), .6); k = mat('grille', (.10, .10, .10), .8); box(x-.4, x+.4, z, z+.56, -.33, -.03, b); import bmesh
    for r0 in (.235, .17, .105, .05):
        me = bpy.data.meshes.new('c'); bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=r0, radius2=r0, depth=.012); bm.to_mesh(me); bm.free(); me.materials.append(k if round(r0*1000) in (235, 105) else b)
        o = bpy.data.objects.new('c', me); o.rotation_euler = (math.pi/2, 0, 0); o.location = (x-.1, -.335-(.24-r0)*.05, z+.28); bpy.context.scene.collection.objects.link(o)
    box(x-.34, x-.3, z-.05, z, -.3, 0, k); box(x+.3, x+.34, z-.05, z, -.3, 0, k)
def rail(x0, x1, z0, z1, m, y=-.09):
    box(x0, x1, z1-.03, z1, y-.015, y+.015, m); box(x0, x1, z0, z0+.03, y-.015, y+.015, m); n = int((x1-x0)/.12)
    for i in range(n+1): x = x0+(x1-x0)*i/n; box(x-.008, x+.008, z0, z1, y-.008, y+.008, m)
def signband(m): box(-W/2-.5, W/2+.5, 2.44, 3.0, -.16, .02, m); box(-W/2-.5, W/2+.5, 3.0, 3.05, -.19, .02, mat('cap', (.30, .31, .32), .5, .6)); box(-W/2-.5, W/2+.5, 2.4, 2.44, -.18, .02, mat('cap'))
def shopglass(x0, x1, door, seed, less=.5):
    f = mat('alu', (.13, .135, .14), .4, .7); window(x0, x1, .0, 2.4, f, 1, .17, .055, seed, False); r = random.Random(seed)
    for i in range(1, 3):
        x = x0+(x1-x0)*i/3
        if not door or i != 1: box(x-.028, x+.028, 0, 2.4, .13, .2, f)
    box(x0, x1, 1.98, 2.03, .13, .2, f); wood = mat('wood', (.34, .22, .12), .7); pale = mat('pale', (.55, .53, .48), .8)
    # 유리 안쪽: 진열대 세 개와 천장 조명(가까이에서는 물건, 멀리서는 밝은 가게로 보임)
    cols = [(.30, .17, .10), (.42, .40, .34), (.10, .17, .20), (.33, .10, .08), (.16, .22, .13), (.50, .44, .28), (.24, .25, .27)]
    for k in range(3):
        a0 = x0+.1+(x1-x0-.2)*k/3; a1 = a0+(x1-x0-.2)/3-.07
        if r.random() < less or (door and k == 1): continue
        box(a0, a1, .06, 1.72, .187, .1895, mat('back', (.115, .11, .10), .8))
        for i in range(5):
            z = .12+i*.32; box(a0, a1, z, z+.022, .181, .1865, mat('shelf', (.30, .27, .23), .7)); x = a0+.02
            while x < a1-.06:
                w = r.uniform(.035, .085); hh = r.uniform(.09, .24); c = r.choice(cols); box(x, min(a1, x+w*.9), z+.022, z+.022+hh, .1815, .186, mat('g%d' % cols.index(c), c, .6)); x += w*r.choice((1, 1, 1.4))
    for x in (-.95, 0, .95): box(x-.2, x+.2, 1.87, 1.895, .181, .1865, mat('bulb', (1., .93, .74), .8))
    if less > 1:      # 물건을 놓지 않은 가게: 탁자와 의자, 매달린 등
        tb = mat('table', (.27, .19, .12), .6)
        for x in (-1.05, .95): box(x-.34, x+.34, .72, .76, .181, .1865, tb); box(x-.02, x+.02, .02, .72, .182, .186, mat('leg', (.05, .05, .05), .6)); box(x-.5, x-.3, .42, .45, .181, .186, tb); box(x+.3, x+.5, .42, .45, .181, .186, tb); box(x-.5, x-.48, .02, .85, .181, .186, tb); box(x+.48, x+.5, .02, .85, .181, .186, tb); box(x-.004, x+.004, 1.45, 1.98, .182, .186, mat('leg')); box(x-.11, x+.11, 1.36, 1.46, .181, .186, mat('bulb'))
    if door:
        xd = x0+(x1-x0)/3; box(xd-.05, xd+.05, 0, 2.0, .11, .2, f); box(xd+.92, xd+1.0, 0, 2.0, .11, .2, f); box(xd+.05, xd+.92, 0, .22, .12, .2, f); box(xd+.14, xd+.17, .8, 1.35, .05, .12, mat('bar', (.7, .71, .72), .25, 1.))
def awning(m, m2, out=.62):
    n = 12
    for i in range(n):
        a = -W/2-.0+W*i/n; me = bpy.data.meshes.new('a'); b = a+W/n; me.from_pydata([(a, 0, 2.42), (b, 0, 2.42), (b, -out, 2.12), (a, -out, 2.12), (a, -out, 1.98), (b, -out, 1.98)], [], [(0, 3, 2, 1), (3, 4, 5, 2)]); me.materials.append(m if i % 2 else m2); me.update()
        bpy.context.scene.collection.objects.link(bpy.data.objects.new('a', me))

def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True); MAT.clear(); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y = PX, round(PX*H/W); cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.type = 'ORTHO'; cam.data.ortho_scale = W; cam.location = (0, -6, H/2); cam.rotation_euler = (math.pi/2, 0, 0); sc.collection.objects.link(cam); sc.camera = cam
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; n = wd.node_tree.nodes; bg = next(x for x in n if x.type == 'BACKGROUND'); bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 1.0
def shoot(name):
    sc = bpy.context.scene; sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = OUT+name+'_c.png'; bpy.ops.render.render(write_still=True); sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.view_settings.view_transform = 'Raw'
    N = bpy.data.materials.new('N'); N.use_nodes = True; nt = N.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission'); g = nt.nodes.new('ShaderNodeNewGeometry'); s = nt.nodes.new('ShaderNodeSeparateXYZ'); c = nt.nodes.new('ShaderNodeCombineXYZ'); m = nt.nodes.new('ShaderNodeVectorMath'); m.operation = 'MULTIPLY_ADD'; m.inputs[1].default_value = (.5, .5, -.5); m.inputs[2].default_value = (.5, .5, .5)
    nt.links.new(g.outputs['Normal'], s.inputs[0]); nt.links.new(s.outputs[0], c.inputs[0]); nt.links.new(s.outputs[2], c.inputs[1]); nt.links.new(s.outputs[1], c.inputs[2]); nt.links.new(c.outputs[0], m.inputs[0]); nt.links.new(m.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], o.inputs[0])
    sc.view_layers[0].material_override = N; sc.render.filepath = OUT+name+'_n.png'; bpy.ops.render.render(write_still=True); sc.view_layers[0].material_override = None
    for m in bpy.data.materials:
        if 'rough' not in m: continue
        nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (1, m['rough'], m['metal'], 1); nt.links.new(e.outputs[0], o.inputs[0])
    sc.render.filepath = OUT+name+'_r.png'; bpy.ops.render.render(write_still=True)

def modules():
    tile = lambda: mat('tile', tex='long_white_tiles', size=1.7, rough=.35, gain=.92); brick = lambda: mat('brick', tex='brick_wall_09', size=2.2, rough=.9, tint=(1., .86, .78), gain=.95); beige = lambda: mat('beige', tex='painted_plaster_wall', size=2.5, rough=.85, tint=(1.06, .99, .87), gain=1.15); grey = lambda: mat('grey', tex='painted_plaster_wall', size=2.5, rough=.85, tint=(.97, .985, 1.0), gain=1.42); stone = lambda: mat('stone', tex='granite_tile', size=1.8, rough=.45, tint=(1., .985, .96), gain=2.1)
    dark = lambda: mat('fdark', (.07, .075, .08), .45, .5); white = lambda: mat('fwhite', (.72, .73, .73), .5); con = lambda: mat('con', (.42, .41, .39), .9); steel = lambda: mat('steel', (.16, .17, .18), .4, .8)
    def u(w, f, hole=(-1.25, 1.25, .95, 2.45), n=3, extra=None, seed=1):
        wall(hole, w); window(*hole, f, n, seed=seed); sill(hole[0], hole[1], hole[2], con()); extra and extra()
    yield 'tile1', lambda: u(tile(), dark(), seed=1)
    yield 'tile2', lambda: u(tile(), dark(), seed=2, extra=lambda: ac(.7, .2))
    yield 'brick1', lambda: u(brick(), white(), (-1.0, 1.0, .9, 2.4), 2, lambda: rail(-1.08, 1.08, .82, 1.5, steel()), 3)
    yield 'brick2', lambda: u(brick(), white(), (-.55, .95, 1.0, 2.35), 2, lambda: (rail(-.62, 1.02, .92, 1.55, steel()), ac(-1.15, .5)), 4)
    yield 'paint1', lambda: u(beige(), dark(), (-1.35, 1.35, .9, 2.35), 3, None, 5)
    yield 'paint2', lambda: u(grey(), white(), (-1.1, 1.1, .9, 2.35), 2, lambda: box(-W/2-.5, W/2+.5, 2.9, 3.0, -.05, 0, con()), 6)
    yield 'apt', lambda: (wall((-1.5, 1.5, .25, 2.75), grey()), window(-1.5, 1.5, .25, 2.75, white(), 4, .1, .05, 7), box(-1.5, 1.5, 1.1, 1.17, .05, .15, white()), rail(-1.5, 1.5, .25, 1.15, white(), -.03), box(-W/2-.5, W/2+.5, 2.95, 3.1, -.04, 0, con()))
    yield 'stone', lambda: (wall((-1.45, 1.45, .55, 2.65), stone()), window(-1.45, 1.45, .55, 2.65, dark(), 2, .09, .06, 8, False))
    plain = lambda: mat('plain', tex='painted_plaster_wall', size=3.4, rough=.85, tint=(1., 1., .985), gain=1.5)
    yield 'aptside', lambda: (wall((-.01, .01, -1, -.9), plain()), box(-W/2-.5, W/2+.5, 2.985, 3.1, -.012, 0, plain()), box(-W/2-.5, W/2+.5, 2.965, 2.985, -.002, .01, mat('joint', (.30, .29, .28), .95)), box(-W/2-.02, -W/2+.012, -.5, H+.5, -.002, .01, mat('joint')), box(W/2-.012, W/2+.02, -.5, H+.5, -.002, .01, mat('joint')))
    yield 'aptback', lambda: (wall((-1.45, -.15, 1.0, 2.35), plain()), window(-1.45, -.15, 1.0, 2.35, white(), 2, .1, .05, 11), sill(-1.45, -.15, 1.0, con()), wall2((.45, 1.35, 1.25, 2.35), plain()), window(.45, 1.35, 1.25, 2.35, white(), 2, .1, .05, 12, False), sill(.45, 1.35, 1.25, con()), box(-W/2-.5, W/2+.5, 2.95, 3.1, -.04, 0, con()))
    yield 'aptbase', lambda: (wall((-1.5, 1.5, .75, 2.6), stone()), window(-1.5, 1.5, .75, 2.6, white(), 4, .12, .05, 13), sill(-1.5, 1.5, .75, con()), box(-W/2-.5, W/2+.5, 2.9, 3.1, -.07, 0, con()))
    yield 'aptdoor', lambda: (wall((-1.15, 1.15, 0, 2.35), stone()), window(-1.15, 1.15, 0, 2.35, dark(), 2, .28, .07, 14, False), box(-1.15, 1.15, 2.0, 2.05, .22, .33, dark()), [box(x-.02, x+.02, .85, 1.35, .2, .26, mat('bar', (.7, .71, .72), .25, 1.)) for x in (-.13, .13)], box(-1.45, 1.45, 2.42, 2.6, -.55, 0, mat('canopy', (.55, .56, .56), .5)), box(-1.0, 1.0, 2.36, 2.38, .1, .2, mat('bulb', (1., .93, .74), .8)), box(-W/2-.5, W/2+.5, 2.9, 3.1, -.07, 0, con()))
    col = lambda n, c: mat(n, c, .55)
    yield 'shop1', lambda: (wall((-1.55, 1.55, 0, 2.4), stone()), shopglass(-1.55, 1.55, True, 1, 1.1), signband(col('s1', (.030, .075, .060))))
    yield 'shop2', lambda: (wall((-1.55, 1.55, 0, 2.4), stone()), shopglass(-1.55, 1.55, False, 2), signband(col('s2', (.60, .60, .57))), awning(col('a1', (.05, .11, .20)), col('a2', (.62, .62, .60))))
    yield 'shop3', lambda: (wall((-1.55, 1.55, 0, 2.4), con()), [box(-1.55, 1.55, i*.1, i*.1+.082, .1, .14, mat('shut', (.36, .375, .38), .45, .6)) for i in range(24)], box(-1.55, 1.55, 0, 2.4, .13, .16, mat('shutb', (.12, .12, .13), .6, .5)), signband(col('s3', (.045, .060, .105))))
    yield 'shop4', lambda: (wall((-1.55, 1.55, 0, 2.4), tile()), shopglass(-1.55, 1.55, True, 5), signband(col('s4', (.33, .26, .19))))

if __name__ == '__main__':
    only = sys.argv[1:] if sys.argv[1:] and sys.argv[1] != '-' else None
    for name, build in modules():
        if only and name not in only: continue
        setup(); build(); bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}{name}.blend') if name in ('tile1', 'shop1') else None; shoot(name); print('모듈', name, flush=True)
