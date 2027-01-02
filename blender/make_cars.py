import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from where import *
from car import *
from mathutils.bvhtree import BVHTree

def fascia(tree, x1, z0, z1, y0, way, name, P, nx=52, nz=20, off=.007, deep=.5):
    """차의 앞이나 뒤에 붙이는 그림 자리: 차체를 앞(뒤)에서 곧게 비춰 만나는 면을 그대로 따라감. 그림은 front_art.py"""
    m = mat(name, (.5, .5, .5), 0., .3); P[name] = m; k, w = name.split('_')[::-1]; t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{ART}{k}_{w}.png'); t.image.pack(); b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    m.node_tree.links.new(t.outputs[0], b.inputs['Base Color']); m.node_tree.links.new(t.outputs[1], b.inputs['Alpha']); bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); V = {}; end = None
    for i in range(nx+1):
        for j in range(nz+1):
            x, z = -x1+2*x1*i/nx, z0+(z1-z0)*j/nz; h = tree.ray_cast(Vector((x, y0, z)), Vector((0, way, 0)))
            if h[0] is None: continue
            end = h[0].y if end is None else (min(end, h[0].y) if way > 0 else max(end, h[0].y)); V[i, j] = (h[0].copy(), h[1].copy())
    B = {k: bm.verts.new(p+n*off) for k, (p, n) in V.items() if abs(p.y-end) < deep and abs(n.y) > .16}
    for i in range(nx):
        for j in range(nz):
            q = [(i, j), (i+1, j), (i+1, j+1), (i, j+1)]
            if not all(k in B for k in q): continue
            q = q if way > 0 else q[::-1]; f = bm.faces.new([B[k] for k in q]); f.material_index = list(P).index(name)
            for l, (a, b) in zip(f.loops, q): l[uv].uv = (a/nx if way > 0 else 1-a/nx, b/nz)
    return obj(name, bm, P.values())
def sedan(paint):
    M = SEDAN; P = mats(paint); L = M['L']
    A = dict(nose=.5, rear=.72, glass=[(1.44, 2.05, 4.13, 5), (1.74, 2.55, 3.08, 3.86), (2.66, 3.46, 3.08, 3.86), (3.54, 4.1, 4.13, 5)], seam=[1.46, 2.605, 3.66],
             trim=[(0, L, 0, .42), (1.5, 3.6, 2.98, 3.08), (2.55, 2.66, 3.08, 3.86), (1.5, 3.54, 3.86, 3.94)])
    o = body(M, P, A); wheelholes(o, M, P); parts = [o]
    dg = bpy.context.evaluated_depsgraph_get(); tree = BVHTree.FromObject(o, dg)
    both = lambda pts: (pts, [(-x, y, z) for x, y, z in pts][::-1])
    faces = [fascia(tree, .86, .20, .76, -1., 1, 'front_sedan', P), fascia(tree, .88, .26, .98, L+1., -1, 'back_sedan', P)]
    for s in (1, -1):
        for y in (2.38, 3.36):
            w = skin(M, y, 2.25); parts.append(rounded((.022, .2, .026), (s*(w[0]+.008), y, w[1]+.05), 'paint', P, .009, 2))
        parts.append(rounded((.19, .1, .13), (s*1.0, 1.73, 1.0), 'paint', P, .035, 4)); parts.append(rounded((.15, .03, .1), (s*1.005, 1.79, 1.0), 'glass', P, .012, 2)); parts.append(rounded((.14, .04, .03), (s*.89, 1.72, .945), 'trim', P, .01, 2))
    for y in M['wheel']:
        for s in (1, -1):
            w = wheel(M, P, 5); w.location = (s*(M['W']/2-M['tyre']/2-.012), y, M['r']); w.rotation_euler = (0, 0, 0 if s > 0 else math.pi); parts.append(w)
    return join(parts, 'sedan'), join(faces, 'face')

def van(paint):
    M = VAN; P = mats(paint); L = M['L']
    A = dict(nose=.62, rear=1.0, glass=[(.56, 1.4, 4.1, 5), (.62, 1.38, 3.1, 3.84), (1.5, 2.44, 3.08, 3.9), (2.56, 3.74, 3.08, 3.9), (3.86, 4.86, 3.08, 3.9)], seam=[1.42, 2.5, 3.8],
             trim=[(0, L, 0, .36), (1.42, 4.9, 2.98, 3.08), (2.44, 2.56, 3.08, 3.9), (3.74, 3.86, 3.08, 3.9), (1.4, 1.5, 3.08, 3.9)])
    o = body(M, P, A); wheelholes(o, M, P); parts = [o]
    dg = bpy.context.evaluated_depsgraph_get(); tree = BVHTree.FromObject(o, dg)
    both = lambda pts: (pts, [(-x, y, z) for x, y, z in pts][::-1])
    faces = [fascia(tree, 1.0, .24, 1.06, -1., 1, 'front_van', P)]
    for s in (1, -1):
        parts.append(patch(tree, [(s*.72, L, 1.5), (s*.9, L-.03, 1.45), (s*.93, L-.03, .95), (s*.74, L, .95)], 'tail', P, .004, 4))
        parts.append(rounded((.2, .1, .25), (s*1.1, 1.06, 1.24), 'paint', P, .04, 4)); parts.append(rounded((.16, .03, .2), (s*1.105, 1.12, 1.24), 'glass', P, .012, 2)); parts.append(rounded((.14, .04, .035), (s*.99, 1.05, 1.16), 'trim', P, .01, 2))
        for y in (2.3, 2.72):
            w = skin(M, y, 2.25); parts.append(rounded((.022, .2, .03), (s*(w[0]+.008), y, w[1]+.03), 'paint', P, .009, 2))
    parts.append(patch(tree, [(.66, L, 1.66), (-.66, L, 1.66), (-.72, L, 1.14), (.72, L, 1.14)], 'glass', P, .004, 4)); parts.append(rounded((.52, .016, .11), (0, L+.05, .78), 'plate', P, .006, 2))
    for y in M['wheel']:
        for s in (1, -1):
            w = wheel(M, P, 5); w.location = (s*(M['W']/2-M['tyre']/2-.012), y, M['r']); w.rotation_euler = (0, 0, 0 if s > 0 else math.pi); parts.append(w)
    return join(parts, 'van'), join(faces, 'face')

def join(parts, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = o.data.name = name
    if name != 'face':
        while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    bpy.ops.object.shade_auto_smooth(angle=math.radians(38)) if hasattr(bpy.ops.object, 'shade_auto_smooth') else None
    return o

def studio(w=1100, h=560, samples=40):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 20; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = w, h
    wd = bpy.data.worlds.new('w') if not sc.world else sc.world; sc.world = wd; wd.use_nodes = True; nt = wd.node_tree; nt.nodes.clear()
    bg = nt.nodes.new('ShaderNodeBackground'); out = nt.nodes.new('ShaderNodeOutputWorld'); nt.links.new(bg.outputs[0], out.inputs[0])
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(TEX+'sky_1k.hdr'); nt.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .9
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=40); g = obj('ground', bm, [mat('ground', (.16, .165, .17), 0., .85)])
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 2.2; sun.data.angle = .02; sun.rotation_euler = (math.radians(48), 0, math.radians(35)); sc.collection.objects.link(sun)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; return cam
def look(cam, a, b, lens=45):
    cam.location = a; cam.data.lens = lens; cam.rotation_euler = (Vector(b)-Vector(a)).to_track_quat('-Z', 'Y').to_euler()

if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); what = sys.argv[-1]
    o, face = sedan((.20, .23, .27)) if what != 'van' else van((.80, .81, .80)); cam = studio()
    print(what, '정점', len(o.data.vertices), '면', len(o.data.polygons), [round(v, 2) for v in o.dimensions])
    bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}{what}.blend')
    for n, a, b, l in (('front', (3.6, -3.6, 1.35), (0, 1.9, .6), 42), ('side', (7.5, 2.35, 1.1), (0, 2.35, .7), 50), ('rear', (-3.4, 8.2, 1.5), (0, 3.0, .65), 42)):
        look(cam, a, b, l); bpy.context.scene.render.filepath = f'{OUT}{what}_{n}.png'; bpy.ops.render.render(write_still=True)
