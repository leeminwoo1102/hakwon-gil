"""승용차와 승합차를 블렌더로 만든다. 치수와 단면은 서비스의 눈높이 계산(app.js의 SEDAN, VAN)과 같다.
좌표: x 오른쪽, y 뒤쪽(앞 범퍼가 0), z 위. 단위 m"""
import bpy, bmesh, math
from mathutils import Vector
from carmath import pchip

def rib(d, sill, w, belt, edge, top):
    z = belt[1]; return [d, [w*.94, sill], [w, sill+(z-sill)*.44], [w*.99, z-.09], belt, edge, [0, top]]
SEDAN = dict(L=4.7, W=1.83, wheel=(.93, 3.72), r=.33, tyre=.215, ribs=[rib(0,.24,.66,[.56,.6],[.3,.63],.635),rib(.12,.19,.82,[.71,.67],[.38,.705],.715),rib(.4,.17,.895,[.79,.755],[.42,.8],.815),rib(.95,.17,.915,[.8,.85],[.44,.9],.915),rib(1.36,.17,.915,[.82,.915],[.56,.95],.975),rib(2.08,.17,.915,[.85,.945],[.6,1.365],1.41),rib(2.6,.17,.915,[.852,.96],[.605,1.4],1.45),rib(3.12,.17,.915,[.85,.975],[.595,1.385],1.435),rib(3.5,.17,.915,[.84,.985],[.575,1.325],1.375),rib(4.16,.19,.91,[.8,1],[.54,1.035],1.05),rib(4.56,.21,.87,[.75,.975],[.42,1],1.01),rib(4.7,.3,.74,[.62,.9],[.34,.92],.925)])
VAN = dict(L=5.25, W=2.0, wheel=(1.02, 4.1), r=.35, tyre=.225, ribs=[rib(0,.28,.76,[.64,.87],[.36,.905],.915),rib(.16,.22,.92,[.82,.985],[.46,1.03],1.04),rib(.52,.2,.985,[.9,1.07],[.62,1.125],1.15),rib(1.42,.2,1,[.955,1.09],[.8,1.74],1.835),rib(1.86,.2,1,[.957,1.09],[.815,1.84],1.95),rib(2.6,.2,1,[.957,1.09],[.82,1.86],1.99),rib(3.8,.2,1,[.957,1.09],[.82,1.855],1.985),rib(4.95,.2,.995,[.95,1.09],[.8,1.83],1.955),rib(5.25,.28,.94,[.88,1.09],[.72,1.7],1.79)])

def mat(name, col, metal=0., rough=.5, coat=0., emit=None, alpha=1.):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .04
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 1.
    return m

def section(M, d):
    """앞에서 d 떨어진 단면의 여섯 점 [(폭, 높이)]"""
    D = [r[0] for r in M['ribs']]
    return [(pchip(D, [r[k+1][0] for r in M['ribs']], d), pchip(D, [r[k+1][1] for r in M['ribs']], d)) for k in range(6)]

def skin(M, d, t):
    """차체 표면의 점. d 앞에서의 거리, t 0(문턱)~5(지붕 가운데)"""
    S = section(M, d); T = list(range(6))
    return pchip(T, [s[0] for s in S], t), pchip(T, [s[1] for s in S], t)

# ---------- 재질 ----------
def mats(paint):
    return dict(
        paint=mat('paint', paint, .55, .32, 1.), glass=mat('glass', (.012, .014, .017), 0., .05, 1.), trim=mat('trim', (.018, .019, .021), 0., .55),
        seam=mat('seam', (.006, .006, .007), 0., .9), chrome=mat('chrome', (.72, .73, .75), 1., .18), rim=mat('rim', (.55, .56, .58), .9, .28), tyre=mat('tyre', (.016, .016, .017), 0., .88),
        lamp=mat('lamp', (.05, .055, .06), .3, .12, 1.), led=mat('led', (.95, .97, 1.), 0., .2, 0., (1., 1., 1.)), tail=mat('tail', (.42, .008, .006), 0., .16, 1.), amber=mat('amber', (.9, .33, .02), 0., .2, 1.),
        plate=mat('plate', (.86, .87, .86), 0., .5), dark=mat('dark', (.004, .004, .005), 0., 1.))

def obj(name, bm, slots, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in slots: me.materials.append(m)
    for p in me.polygons: p.use_smooth = smooth
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

def apply(o, kind, **kw):
    m = o.modifiers.new(kind, kind)
    for k, v in kw.items(): setattr(m, k, v)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.modifier_apply(modifier=m.name); o.select_set(False)

def body(M, P, A):
    """차체: 단면을 이어 만든 면. A.glass 유리 [(d0, d1, t0, t1)], A.seam 문의 틈 [d], A.trim 검은 부분"""
    S = list(P); ix = {k: i for i, k in enumerate(S)}; L = M['L']
    D = {0., .03, .07, .12, .2, .3, .4, L}
    D |= {L-.03, L-.07, L-.13, L-.2, L-.3}; n = 44
    D |= {round(.45+(L-.8)*i/n, 3) for i in range(n+1)}
    for d0, d1, _, _ in A['glass']: D |= {d0, d1}
    for s in A['seam']: D |= {s-.005, s+.005}
    D = sorted(D); D = [d for i, d in enumerate(D) if i == 0 or d-D[i-1] > .0045]
    T = [0, .3, .55, .8, 1, 1.35, 1.7, 2, 2.3, 2.6, 2.85, 3, 3.07, 3.25, 3.5, 3.72, 3.88, 4, 4.12, 4.3, 4.5, 4.75, 5]
    for _, _, t0, t1 in A['glass']: T += [t0, t1]
    T = sorted(set(T)); bm = bmesh.new(); V = {}
    for i, d in enumerate(D):
        for j, t in enumerate(T):
            w, z = skin(M, d, t)
            y = d + (.10*(1-(w/(M['W']/2))**2)*-1*max(0, 1-d/.5) if d < .5 else 0)*.35      # 앞모습을 조금 둥글게
            for s in (1, -1):
                if s < 0 and t == 5: V[i, j, s] = V[i, j, 1]; continue
                V[i, j, s] = bm.verts.new((s*w, y, z))
    def put(vs, k):
        vs = [v for a, v in enumerate(vs) if v not in vs[:a]]
        if len(vs) > 2:
            f = bm.faces.new(vs); f.material_index = ix[k]; return f
    for i in range(len(D)-1):
        d = (D[i]+D[i+1])/2
        for j in range(len(T)-1):
            t = (T[j]+T[j+1])/2; k = 'paint'
            if any(a < d < b and u < t < v for a, b, u, v in A['glass']): k = 'glass'
            elif any(a < d < b and u < t < v for a, b, u, v in A['trim']): k = 'trim'
            elif any(abs(d-s) < .0051 and .5 < t < 3.0 for s in A['seam']): k = 'seam'
            for s in (1, -1):
                q = [V[i, j, s], V[i, j+1, s], V[i+1, j+1, s], V[i+1, j, s]]; put(q if s > 0 else q[::-1], k)
        put([V[i, 0, 1], V[i+1, 0, 1], V[i+1, 0, -1], V[i, 0, -1]], 'trim')
    n = len(T)
    for i, o in ((0, 1), (len(D)-1, -1)):
        ring = [V[i, j, 1] for j in range(n)] + [V[i, j, -1] for j in range(n-2, -1, -1)]; end = -1 if i == 0 else 1
        mid = Vector((0, 0, A['nose'] if i == 0 else A['rear'])); y0 = ring[0].co.y; low = [t < .42 for t in T]; low = low + low[-2::-1]
        for q, dy in ((.975, .012), (.93, .024), (.86, .033), (.7, .04), (.45, .044)):      # 앞뒤 끝을 둥글게 닫음
            new = [bm.verts.new((mid.x+(v.co.x-mid.x)*q, y0+end*dy, mid.z+(v.co.z-mid.z)*q)) for v in ([V[i, j, 1] for j in range(n)] + [V[i, j, -1] for j in range(n-2, -1, -1)])]
            for a in range(len(ring)):
                c = (a+1) % len(ring); f = bm.faces.new((ring[a], ring[c], new[c], new[a])); f.material_index = ix['trim' if low[a] and low[c] and q > .95 else 'paint']
            ring = new
        put(ring, 'paint')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj('body', bm, P.values())

def wheelholes(o, M, P):
    for y in M['wheel']:
        for s in (1, -1):
            bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=M['r']+.05, radius2=M['r']+.05, depth=.34)
            c = obj('cut', bm, [P['dark']]); c.rotation_euler = (0, math.pi/2, 0); c.location = (s*(M['W']/2-.06), y, M['r']+.015)
            bpy.context.view_layer.update(); m = o.modifiers.new('b', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = c; m.solver = 'EXACT'; m.material_mode = 'TRANSFER' if 'TRANSFER' in m.bl_rna.properties['material_mode'].enum_items.keys() else m.material_mode
            bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(c)

def wheel(M, P, spokes=5):
    S = list(P); ix = {k: i for i, k in enumerate(S)}; bm = bmesh.new(); r, w = M['r'], M['tyre']/2; R = r*.69; N = 48
    def lathe(prof, k, n=N):
        ring = [[bm.verts.new((x, math.cos(2*math.pi*i/n)*q, math.sin(2*math.pi*i/n)*q)) for x, q in prof] for i in range(n)]
        for i in range(n):
            for j in range(len(prof)-1):
                f = bm.faces.new((ring[i][j], ring[i][j+1], ring[(i+1) % n][j+1], ring[(i+1) % n][j])); f.material_index = ix[k]
    lathe([(-w*.9, R), (-w, R+.02), (-w*1.02, r*.86), (-w*.86, r*.965), (-w*.62, r), (w*.62, r), (w*.86, r*.965), (w*1.02, r*.86), (w, R+.02), (w*.9, R)], 'tyre')
    lathe([(w*.9, R+.004), (w*.97, R-.004), (w*.9, R-.022), (w*.55, R-.03), (-w*.7, R-.04)], 'rim')
    lathe([(w*.18, R-.03), (w*.18, .03)], 'dark'); lathe([(w*.3, .145), (w*.3, .05)], 'chrome')
    lathe([(w*.74, .001), (w*.76, .024), (w*.62, .05), (w*.35, .056)], 'rim', 24)
    for a in range(spokes):
        for off in (-.17, .17):
            t = 2*math.pi*a/spokes; prof = [(.04, .016, w*.66), (R*.5, .0135, w*.78), (R-.012, .019, w*.9)]; rows = []
            for q, h, x in prof:
                u = t+off*(q/R)*1.05; c, s = math.cos(u), math.sin(u); rows.append([bm.verts.new((xx, c*q-s*hh, s*q+c*hh)) for xx, hh in ((x-.035, -h), (x, -h*.72), (x, h*.72), (x-.035, h))])
            for i in range(2):
                for j in range(3): f = bm.faces.new((rows[i][j], rows[i][j+1], rows[i+1][j+1], rows[i+1][j])); f.material_index = ix['rim']
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return obj('wheel', bm, P.values())

def patch(tree, pts, k, P, off=.004, cuts=7, name='patch', aim=None):
    """점들을 이은 모양을 차체 표면에 붙인다(등, 그릴, 번호판, 손잡이 자리). aim: 표면을 찾을 방향"""
    S = list(P); bm = bmesh.new(); vs = [bm.verts.new(p) for p in pts]; f = bm.faces.new(vs)
    bmesh.ops.triangulate(bm, faces=[f]); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for v in bm.verts:
        hit = None
        if aim:
            a = Vector(aim); h = tree.ray_cast(v.co - a*.6, a); hit = h if h[0] is not None and (h[0]-v.co).length < .25 else None
        h = hit or tree.find_nearest(v.co); v.co = h[0] + h[1]*(off+.003)
    for f in bm.faces: f.material_index = S.index(k)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    c = sum((f.calc_center_median() for f in bm.faces), Vector())/len(bm.faces); h = tree.find_nearest(c)
    if sum(f.normal.dot(h[1]) for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return obj(name, bm, P.values())

def rounded(size, at, k, P, bevel=.02, seg=3, name='box', rot=(0, 0, 0)):
    S = list(P); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.)
    for v in bm.verts: v.co = Vector((v.co.x*size[0], v.co.y*size[1], v.co.z*size[2]))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=seg, profile=.6, affect='EDGES')
    for f in bm.faces: f.material_index = S.index(k)
    o = obj(name, bm, P.values()); o.location = at; o.rotation_euler = rot; return o
