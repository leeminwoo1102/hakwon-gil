"""가로수, 전봇대, 볼라드, 30km 표지판, 보행 신호등, 보도블록과 점자블록을 블렌더로 만들어 내보낸다"""
import bpy, bmesh, math, random, sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from where import WEB, OUT
from mathutils import Vector, Matrix
from car import mat, obj, rounded
from bake import ao, glb
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)
def leafcluster():
    """잎 110장을 잔가지에 붙여 정면에서 구운 그림(투명 배경). 나무는 이 그림을 붙인 조각 180장으로 만듦"""
    reset(); sc = bpy.context.scene; r = random.Random(4)
    def leafmat(i, c):
        m = bpy.data.materials.new('l%d' % i); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); a = nt.nodes.new('ShaderNodeBsdfDiffuse'); t = nt.nodes.new('ShaderNodeBsdfTranslucent'); x = nt.nodes.new('ShaderNodeMixShader'); x.inputs[0].default_value = .35
        a.inputs[0].default_value = (*c, 1); t.inputs[0].default_value = (c[0]*1.5, c[1]*1.35, c[2]*.7, 1); nt.links.new(a.outputs[0], x.inputs[1]); nt.links.new(t.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], o.inputs[0]); return m
    L = [leafmat(i, c) for i, c in enumerate([(.105, .175, .045), (.135, .215, .055), (.085, .145, .045), (.17, .24, .065), (.12, .19, .07)])]; wood = mat('wood', (.10, .075, .055), 0, .9)
    def leaf(at, d, size, m):
        bm = bmesh.new(); n = 6; L0, Rr = [], []
        for i in range(n+1):
            t = i/n; w = .5*math.sin(math.pi*min(1, t**.8))*(1-t*.25)*.62; z = -.22*t*t
            L0.append(bm.verts.new((-w, t, z+w*.28))); Rr.append(bm.verts.new((w, t, z+w*.28)))
        mid = [bm.verts.new((0, i/n, -.22*(i/n)**2)) for i in range(n+1)]
        for i in range(n): bm.faces.new((L0[i], mid[i], mid[i+1], L0[i+1])); bm.faces.new((mid[i], Rr[i], Rr[i+1], mid[i+1]))
        o = obj('leaf', bm, [m]); q = Vector(d).to_track_quat('Y', 'Z'); o.matrix_world = Matrix.Translation(at) @ q.to_matrix().to_4x4() @ Matrix.Rotation(r.uniform(-1.1, 1.1), 4, 'Y') @ Matrix.Scale(size, 4)
    for k in range(9):
        a = math.pi/2 + (k-4)*.42 + r.uniform(-.1, .1); p = Vector((0, 0, -.42)); d = Vector((math.cos(a), r.uniform(-.3, .3), math.sin(a)*1.0)); n = 9
        for i in range(n):
            q = p + d*.088; c = (p+q)/2
            for s in (-1, 1):
                side = Vector((-d.z*s, r.uniform(-.7, .2), d.x*s)); leaf(c+Vector((0, r.uniform(-.12, .12), 0)), (d*.7+side*.9+Vector((0, r.uniform(-.5, .2), 0))).normalized(), r.uniform(.12, .175), r.choice(L))
            bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=5, radius1=.006*(1-i/n)+.002, radius2=.006*(1-(i+1)/n)+.002, depth=(q-p).length); o = obj('tw', bm, [wood]); o.matrix_world = Matrix.Translation(c) @ (q-p).to_track_quat('Z', 'Y').to_matrix().to_4x4()
            p = q; d = (d + Vector((r.uniform(-.12, .12), r.uniform(-.1, .1), r.uniform(-.1, .06)))).normalized()
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.24; cam.location = (0, -4, .05); cam.rotation_euler = (math.pi/2, 0, 0); sc.collection.objects.link(cam); sc.camera = cam
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; bg = next(x for x in wd.node_tree.nodes if x.type == 'BACKGROUND'); bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 1.1
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x = sc.render.resolution_y = 512; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = OUT+'leaf.png'; bpy.ops.render.render(write_still=True); bpy.ops.wm.save_as_mainfile(filepath=OUT+'leaf.blend')
def tree(seed=1, h=2.5, name='tree'):
    """가로수: 줄기와 가지, 잎 그림 조각. 조각의 법선은 나무 가운데에서 바깥으로 향하게 해 둥글게 빛을 받음"""
    reset(); r = random.Random(seed); bark = mat('bark', (.16, .135, .11), 0, .95); bm = bmesh.new(); C = Vector((0, 0, h+1.9)); R = Vector((1.75, 1.75, 2.05)); tips = []
    def tube(pts, rad, n):
        ring = []
        for i, p in enumerate(pts):
            d = (pts[min(i+1, len(pts)-1)]-pts[max(0, i-1)]).normalized(); q = d.to_track_quat('Z', 'Y'); ring.append([bm.verts.new(p + q @ Vector((math.cos(2*math.pi*k/n)*rad[i], math.sin(2*math.pi*k/n)*rad[i], 0))) for k in range(n)])
        for a, b in zip(ring, ring[1:]):
            for k in range(n): bm.faces.new((a[k], a[(k+1) % n], b[(k+1) % n], b[k]))
    def grow(p, d, length, rad, depth):
        pts, rr = [p], [rad]; n = 5
        for i in range(n): b = .05 if depth == 0 else .16; d = (d + Vector((r.uniform(-b, b), r.uniform(-b, b), r.uniform(-.02, .1)))).normalized(); pts.append(pts[-1]+d*length/n); rr.append(rad*(1-.55*(i+1)/n))
        tube(pts, rr, 9 if depth == 0 else 6 if depth == 1 else 4)
        if depth < 3:
            for k in range((6, 4, 3)[depth]):
                t = r.uniform(.62, 1.) if depth else .8+.2*k/5; q = pts[min(n, int(t*n))]; a = k*2.4+r.uniform(-.4, .4); e = (d*.55 + Vector((math.cos(a), math.sin(a), r.uniform(.15, .7)))*.75).normalized(); grow(q, e, length*(.5, .62, .6)[depth]*r.uniform(.85, 1.1), rr[-1]*.72, depth+1)
        else: tips.append(pts[-1])
    bm2 = bmesh.new(); grow(Vector((0, 0, 0)), Vector((0, 0, 1)), h, .115, 0); trunk = obj('trunk', bm, [bark])
    me = bpy.data.meshes.new('leaves'); uv = bm2.loops.layers.uv.new('UVMap'); col = bm2.loops.layers.color.new('ao'); N = []
    for i in range(190):
        g = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized(); q = r.uniform(.35, 1.)**.5; p = C + Vector((g.x*R.x*q, g.y*R.y*q, g.z*R.z*q)); out = Vector((g.x/R.x, g.y/R.y, g.z/R.z)).normalized()
        f = (out + Vector((r.uniform(-.8, .8), r.uniform(-.8, .8), r.uniform(-.5, .8)))).normalized(); rot = f.to_track_quat('Z', 'Y') @ Matrix.Rotation(r.uniform(0, 6.28), 3, 'Z').to_quaternion(); s = r.uniform(.55, .82)
        vs = [bm2.verts.new(p + rot @ Vector((x*s, y*s, 0))) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; fc = bm2.faces.new(vs); u0 = r.choice((0, 1)); shade = max(.3, min(1, .40+.34*q+.30*g.z))
        for l, (u, v) in zip(fc.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = (1-u if u0 else u, v); l[col] = (shade, shade, shade, 1)
        N += [(out*.75+Vector((0, 0, .35))).normalized()]*4
    bm2.to_mesh(me); bm2.free(); lm = bpy.data.materials.new('leaf'); lm.use_nodes = True; nt = lm.node_tree; b = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(OUT+'leaf.png'); nt.links.new(t.outputs[0], b.inputs['Base Color']); nt.links.new(t.outputs[1], b.inputs['Alpha']); b.inputs['Roughness'].default_value = .8
    me.materials.append(lm); me.normals_split_custom_set([N[l.vertex_index] for l in me.loops]); leaves = bpy.data.objects.new('leaves', me); bpy.context.scene.collection.objects.link(leaves)
    me.color_attributes.active_color_index = 0; me.color_attributes.render_color_index = 0; d = trunk.modifiers.new('d', 'DECIMATE'); d.ratio = .34; bpy.context.view_layer.objects.active = trunk; bpy.ops.object.modifier_apply(modifier='d'); ao(trunk, 24, 1.5); bpy.ops.wm.save_as_mainfile(filepath=OUT+name+'.blend'); glb([trunk, leaves], WEB+name+'.glb', export_image_format='NONE'); print('나무', name, sum(len(p.vertices)-2 for o in (trunk, leaves) for p in o.data.polygons), '삼각형')
def joined(name, parts):
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = o.data.name = name
    o.modifiers.new('t', 'TRIANGULATE'); ao(o, 32, .8); bpy.ops.wm.save_as_mainfile(filepath=OUT+name+'.blend'); glb([o], WEB+name+'.glb'); print('부품', name, sum(len(p.vertices)-2 for p in o.data.polygons), '삼각형'); return o
def cyl(r1, r2, z0, z1, m, x=0, y=0, n=20, rot=None):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r1, radius2=r2, depth=z1-z0); o = obj('c', bm, [m]); o.location = (x, y, (z0+z1)/2)
    if rot: o.rotation_euler = rot
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.shade_auto_smooth(angle=.8); return o
def boxx(sx, sy, sz, at, m, bevel=.01): return rounded((sx, sy, sz), at, 'm', {'m': m}, bevel, 2)
def pole():
    reset(); con = mat('concrete', (.40, .39, .37), 0, .9); ye = mat('yellow', (.78, .52, .01), 0, .6); bk = mat('black', (.02, .02, .022), 0, .6); st = mat('steel', (.34, .35, .36), .7, .5); cer = mat('ceramic', (.30, .17, .11), 0, .25); P = [cyl(.19, .125, 0, 9.6, con, n=24)]
    for i in range(6): z = .45+i*.2; rr = .19-.0068*z+.004; P.append(cyl(rr, rr, z, z+.2, ye if i % 2 == 0 else bk, n=24))
    for z, w in ((8.9, 1.8), (8.2, 1.5)):
        P.append(boxx(w, .08, .08, (0, -.12, z), st))
        for x in (-w/2+.1, -w/4+.05, w/4-.05, w/2-.1): P += [cyl(.045, .035, z+.05, z+.2, cer, x, -.12, 12)]
    P += [cyl(.24, .24, 6.5, 7.25, st, .42, 0, 24), cyl(.24, .24, 6.5, 7.25, st, -.42, 0, 24), boxx(1.0, .07, .07, (0, 0, 6.45), st), boxx(.34, .22, .5, (0, -.27, 2.5), mat('boxgrey', (.44, .46, .46), .2, .6), .02)]
    for z in (5.2, 5.0, 5.7): P.append(cyl(.155, .155, z, z+.05, st, n=24))
    joined('pole', P)
def sign30():
    reset(); st = mat('steel', (.52, .53, .54), .8, .4); red = mat('signred', (.62, .015, .015), 0, .4); wh = mat('signwhite', (.86, .86, .85), 0, .4); bk = mat('signblack', (.01, .01, .012), 0, .5); P = [cyl(.038, .038, 0, 2.75, st, n=16)]
    for r, y, m in ((.3, -.05, red), (.225, -.062, wh)): P.append(cyl(r, r, -.006, .006, m, 0, y, 48, (math.pi/2, 0, 0))); P[-1].location = (0, y, 2.4)
    P.append(cyl(.3, .3, -.006, .006, st, 0, -.035, 48, (math.pi/2, 0, 0))); P[-1].location = (0, -.035, 2.4)
    c = bpy.data.curves.new('t', 'FONT'); c.body = '30'; c.size = .3; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = .002; c.offset = .006; o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); o.data.materials.append(bk); o.location = (0, -.07, 2.4); o.rotation_euler = (math.pi/2, 0, 0); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.convert(target='MESH'); P.append(bpy.context.object); joined('sign30', P)
def bollard():
    reset(); ur = mat('urethane', (.75, .12, .02), 0, .55); wh = mat('band', (.9, .9, .88), 0, .35); P = [cyl(.06, .055, 0, .78, ur, n=20), cyl(.055, .02, .78, .82, ur, n=20), cyl(.12, .1, 0, .05, mat('foot', (.05, .05, .05), 0, .8), n=24)]
    for z in (.5, .64): P.append(cyl(.0605, .0603, z, z+.07, wh, n=20))
    joined('bollard', P)
if __name__ == '__main__':
    what = sys.argv[1:] or ['leaf', 'tree', 'pole', 'sign30', 'bollard']
    if 'leaf' in what: leafcluster()
    if 'tree' in what: tree(1, 2.5, 'tree'); tree(7, 2.3, 'tree2')
    if 'pole' in what: pole()
    if 'sign30' in what: sign30()
    if 'bollard' in what: bollard()
def signal():
    """보행 신호등: 기둥, 검은 상자, 빨간불과 초록불, 음향 신호기"""
    reset(); st = mat('steel', (.30, .32, .33), .6, .5); bk = mat('black', (.012, .013, .014), 0, .45); rd = mat('sigred', (.16, .012, .01), 0, .3); gr = mat('siggreen', (.05, .85, .35), 0, .3, 0, (.05, .9, .4)); ye = mat('yellow', (.80, .53, .01), 0, .5)
    P = [cyl(.06, .05, 0, 3.55, st, n=18), cyl(.16, .15, 0, .06, st, n=24), boxx(.36, .24, .72, (0, -.2, 3.05), bk, .03), boxx(.16, .12, .26, (0, -.11, 1.2), ye, .02), cyl(.03, .03, 1.16, 1.2, bk, 0, -.18, 16, (math.pi/2, 0, 0))]
    for z, m in ((3.22, rd), (2.88, gr)): c = cyl(.115, .115, -.004, .004, m, 0, -.325, 32, (math.pi/2, 0, 0)); c.location = (0, -.325, z); P.append(c); h = boxx(.3, .12, .015, (0, -.37, z+.135), bk, .004); P.append(h)
    for z in (2.85, 3.25): P.append(boxx(.05, .18, .05, (0, -.08, z), st, .008))
    joined('signal', P)
def treelo():
    """멀리 있는 나무: 잎 조각 34장"""
    bpy.ops.wm.open_mainfile(filepath=OUT+'tree.blend'); lv = bpy.data.objects['leaves']; tr = bpy.data.objects['trunk']; bm = bmesh.new(); bm.from_mesh(lv.data); r = random.Random(2); F = list(bm.faces); r.shuffle(F); bmesh.ops.delete(bm, geom=F[34:], context='FACES')
    for f in bm.faces:
        c = f.calc_center_median()
        for v in f.verts: v.co = c + (v.co-c)*1.9
    N = {}; C = Vector((0, 0, 4.4)); bm.to_mesh(lv.data); bm.free(); me = lv.data; me.normals_split_custom_set([((me.vertices[l.vertex_index].co-C).normalized()*.75+Vector((0, 0, .35))).normalized() for l in me.loops])
    bark = tr.data.materials[0]; bpy.data.objects.remove(tr); b2 = bmesh.new(); cl = b2.loops.layers.color.new('ao')      # 줄기는 다섯모 기둥 하나와 가지 셋
    def stick(a, b, r0, r1, n):
        q = (b-a).to_track_quat('Z', 'Y'); R = [[b2.verts.new(p+q @ Vector((math.cos(6.2832*k/n)*w, math.sin(6.2832*k/n)*w, 0))) for k in range(n)] for p, w in ((a, r0), (b, r1))]
        for k in range(n): b2.faces.new((R[0][k], R[0][(k+1) % n], R[1][(k+1) % n], R[1][k]))
    stick(Vector((0, 0, 0)), Vector((0, 0, 2.6)), .125, .085, 6)
    for a in (.4, 2.5, 4.6): stick(Vector((0, 0, 2.5)), Vector((math.cos(a)*.8, math.sin(a)*.8, 3.9)), .06, .03, 4)
    for f in b2.faces:
        for l in f.loops: l[cl] = (.8, .8, .8, 1)
    tr = obj('trunk', b2, [bark]); tr.data.color_attributes.active_color_index = 0; tr.data.color_attributes.render_color_index = 0; me.color_attributes.active_color_index = 0; glb([tr, lv], WEB+'tree_lo.glb', export_image_format='NONE'); print('나무 tree_lo', sum(len(p.vertices)-2 for o in (tr, lv) for p in o.data.polygons), '삼각형')
if __name__ == '__main__':
    if 'signal' in sys.argv: signal()
    if 'treelo' in sys.argv: treelo()
