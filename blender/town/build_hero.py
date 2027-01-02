"""첫 화면의 동네 모형. 실제 지도 자료(hero.json)로 건물, 도로, 횡단보도, 녹지를 세우고 블렌더(Cycles)로 렌더링한다.
쓰기: python build_hero.py 카메라 폭 높이 샘플 결과.png [--save]
  카메라는 cams.json의 이름. 두 경로와 이름표는 그림에 굽지 않고, 카메라로 투영한 좌표를 결과.json에 남긴다(화면에서 SVG로 겹쳐 그림)."""
import bpy, bmesh, json, math, random, sys, time
import numpy as np, mapbox_earcut as earcut
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
from shapely.geometry import Polygon, LineString, Point, MultiPolygon, box
from shapely.ops import unary_union
from shapely.strtree import STRtree
from shapely import prepared
HERE = str(__import__('pathlib').Path(__file__).resolve().parent) + '/'; cam_name, W, H, SPP, OUT = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]; SAVE = '--save' in sys.argv
D = json.load(open(HERE + 'hero.json')); CAM = json.load(open(HERE + 'cams.json'))[cam_name]; rnd = random.Random(7); t0 = time.time()
say = lambda *a: print(f'[{time.time() - t0:5.1f}s]', *a, flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; COL = SC.collection

# ---- 재료 ----
def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]
def mat(name, col, rough=.9, spread=0., noise=0., scale=.05):
    """spread: 물체마다, noise: 자리마다 밝기를 조금씩 다르게"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = .25; base = (*lin(col), 1); b.inputs['Base Color'].default_value = base
    if spread or noise:
        h = nt.nodes.new('ShaderNodeHueSaturation'); h.inputs['Color'].default_value = base; nt.links.new(h.outputs[0], b.inputs['Base Color'])
        if spread:
            i = nt.nodes.new('ShaderNodeObjectInfo'); r = nt.nodes.new('ShaderNodeMapRange'); r.inputs[3].default_value = 1 - spread; r.inputs[4].default_value = 1 + spread; nt.links.new(i.outputs['Random'], r.inputs[0]); nt.links.new(r.outputs[0], h.inputs['Value'])
            r2 = nt.nodes.new('ShaderNodeMapRange'); r2.inputs[3].default_value = .5 - spread * .09; r2.inputs[4].default_value = .5 + spread * .09; mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'FRACT'; k = nt.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = 7.31; nt.links.new(i.outputs['Random'], k.inputs[0]); nt.links.new(k.outputs[0], mul.inputs[0]); nt.links.new(mul.outputs[0], r2.inputs[0]); nt.links.new(r2.outputs[0], h.inputs['Hue'])
        else:
            n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 5; g = nt.nodes.new('ShaderNodeNewGeometry'); r = nt.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value = .3; r.inputs[2].default_value = .7; r.inputs[3].default_value = 1 - noise; r.inputs[4].default_value = 1 + noise; nt.links.new(g.outputs['Position'], n.inputs['Vector']); nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], h.inputs['Value'])
    return m
def wallmat(name, px, rough=.85, bay=4., floor=2.9):
    """벽 한 칸(가로 bay m, 세로 floor m)의 그림을 반복. px [세로, 가로, RGBA]: A는 유리(1)인지 벽(0)인지"""
    h, w, _ = px.shape; im = bpy.data.images.new(name, w, h, alpha=True, float_buffer=False); im.colorspace_settings.name = 'sRGB'; im.alpha_mode = 'CHANNEL_PACKED'; im.pixels.foreach_set(px[::-1].astype(np.float32).ravel()); im.pack()
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.links.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Specular IOR Level'].default_value = .5
    r = nt.nodes.new('ShaderNodeMapRange'); r.inputs[3].default_value = rough; r.inputs[4].default_value = .12; nt.links.new(t.outputs[1], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs['Roughness']); m['bay'] = bay; m['floor'] = floor; return m
def cell(w, h, wall): a = np.zeros((h, w, 4)); a[...] = [int(wall[i:i + 2], 16) / 255 for i in (1, 3, 5)] + [0]; return a
def put(a, x0, x1, y0, y1, col, glass=0): h, w, _ = a.shape; a[int(y0 * h):max(int(y0 * h) + 1, int(y1 * h)), int(x0 * w):max(int(x0 * w) + 1, int(x1 * w))] = [int(col[i:i + 2], 16) / 255 for i in (1, 3, 5)] + [glass]
WALL, WARMW, GLASS, FRAME, SLAB = '#f3f4f3', '#eeece6', '#73889a', '#dfe2e3', '#e2e1dc'
a = cell(96, 72, WALL); put(a, 0, 1, 0, .07, SLAB); put(a, .05, .95, .22, .80, GLASS, 1); [put(a, x, x + .025, .22, .80, FRAME) for x in (.05, .27, .50, .72, .93)]; put(a, .05, .95, .80, .98, '#ebeae5'); apt = wallmat('아파트 앞', a, bay=4.2, floor=2.85)
a = cell(96, 72, WALL); put(a, 0, 1, 0, .05, SLAB); put(a, .36, .64, .28, .70, GLASS, 1); put(a, .49, .51, .28, .70, FRAME); side = wallmat('아파트 옆', a, bay=5.5, floor=2.85)
a = cell(96, 72, WARMW); put(a, 0, 1, 0, .09, '#d9d6cf'); put(a, .07, .93, .24, .84, '#8498a6', 1); [put(a, x, x + .03, .24, .84, '#d5d9da') for x in (.07, .34, .63, .91)]; shop = wallmat('상가', a, bay=3.6, floor=3.6)
a = cell(96, 72, '#f1eee6'); put(a, 0, 1, 0, .08, '#dedad0'); put(a, .1, .9, .26, .78, '#8ba0ad', 1); [put(a, x, x + .03, .26, .78, '#eceae3') for x in (.1, .36, .62, .87)]; school = wallmat('학교', a, bay=4.5, floor=3.5)
M = dict(ground=mat('단지 바닥', '#dcdcd4', noise=.05), walk=mat('보도', '#eeebe4', noise=.03), road=mat('차도', '#868f97', .85, noise=.06), lane=mat('단지 안 길', '#b9bfc3', noise=.04), path=mat('산책로', '#eadcc4'), green=mat('녹지', '#a9bf8c', noise=.12, scale=.03), sand=mat('운동장', '#e6d9be', noise=.03), pitch=mat('경기장', '#d9b994'), water=mat('물', '#a9c6d6', .1), roof=mat('지붕', '#e6e5e1', spread=.05), roofg=mat('초록 지붕', '#b4c4b0', spread=.06), cap=mat('난간', '#f3f2ee'), gear=mat('옥상 설비', '#d6d8d7'), paint=mat('노면 표시', '#fbfbf8', .6), yellow=mat('중앙선', '#e9c46a', .6),
         leaf=mat('잎', '#88a66a', .95, spread=.18), leaf2=mat('잎2', '#71935d', .95, spread=.18), bark=mat('줄기', '#8d7f70'), hot=mat('위험 3%', '#e0392d', .8), warm=mat('주의 7%', '#f3a13b', .8), carw=mat('차 흰', '#f4f4f2', .35), carg=mat('차 회', '#9aa2a9', .35), card=mat('차 검', '#4a525a', .35), carglass=mat('차 유리', '#39444e', .15), goal=mat('추천 학원', '#ffc53d', .7))

# ---- 도형을 메시로 ----
def polys(g): return [] if g.is_empty else [g] if g.geom_type == 'Polygon' else [q for p in g.geoms for q in polys(p)] if hasattr(g, 'geoms') else []
def tri(p):
    rings = [list(p.exterior.coords)[:-1]] + [list(r.coords)[:-1] for r in p.interiors]; v = np.array([q[:2] for r in rings for q in r], dtype=np.float64); e = np.cumsum([len(r) for r in rings]).astype(np.uint32); return v, earcut.triangulate_float64(v, e).reshape(-1, 3), rings
class Mesh:
    def __init__(s): s.v, s.f, s.uv, s.m = [], [], [], []
    def face(s, pts, uv=None, m=0): i = len(s.v); s.v += pts; s.f.append(tuple(range(i, i + len(pts)))); s.uv += uv or [(0, 0)] * len(pts); s.m.append(m)
    def done(s, name, mats):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); u = me.uv_layers.new(name='uv'); u.data.foreach_set('uv', np.array(s.uv, np.float32).ravel()); me.polygons.foreach_set('material_index', s.m); [me.materials.append(m) for m in mats]; me.update(); o = bpy.data.objects.new(name, me); COL.objects.link(o); return o
def flat(name, geom, z, m, thick=0):
    K = Mesh()
    for p in polys(geom):
        if p.area < .05: continue
        v, t, rings = tri(p)
        for a, b, c in t:
            q = [v[a], v[b], v[c]]; up = (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[0][0]) > 0; K.face([(*x, z) for x in (q if up else q[::-1])])
        if thick:
            for r in rings:
                for a, b in zip(r, r[1:] + r[:1]): K.face([(*a[:2], z - thick), (*b[:2], z - thick), (*b[:2], z), (*a[:2], z)])
    return K.done(name, [m]) if K.f else None

# ---- 땅 ----
BK = CAM.get('block')
if BK:
    u0, u1, v0, v1, th = BK; c_, s_ = math.cos(math.radians(th)), math.sin(math.radians(th)); BLOCK = Polygon([(u * s_ + v * c_, u * c_ - v * s_) for u, v in ((u0, v0), (u0, v1), (u1, v1), (u1, v0))])      # u 큰길을 따라, v 그 오른쪽
else: BLOCK = box(-740, -740, 740, 740)
VIEW = BLOCK; INS = prepared.prep(BLOCK.buffer(-1.6)); inb = lambda x, y: INS.contains(Point(x, y)); wid = dict(motorway=22, trunk=20, primary=18, secondary=14, tertiary=10, busway=7, minor=6.5, service=4.6, track=3, path=2.6)
def width(r): w = wid.get(r['k'], 0); return 6 if r['ramp'] and w > 6 else w * .62 if r['one'] and w >= 10 else w
line = lambda P: LineString([p[:2] for p in P]); R = [(r, line(r['p']), width(r)) for r in D['road'] if width(r) and r['b'] != 'tunnel' and len(r['p']) > 1]
buf = lambda F, pad=0, cap=1: unary_union([l.buffer(w / 2 + (pad(w) if callable(pad) else pad), cap_style=cap, join_style=1, quad_segs=5) for r, l, w in R if F(r, w)]).intersection(VIEW)
big = buf(lambda r, w: w >= 6); svc = buf(lambda r, w: r['k'] == 'service').difference(big); paths = buf(lambda r, w: r['k'] in ('path', 'track')).difference(big).difference(svc); side_ = buf(lambda r, w: w >= 6, lambda w: 5 if w >= 8 else 2.4).difference(big)
B, HB = [], []; tb = []
for b in sorted(D['bld'], key=lambda b: (-b['h'], -Polygon(b['p']).area)):      # 겹쳐 그려진 건물은 하나만 남김
    p = Polygon(b['p']).buffer(0); hit = [q for q in tb if abs(q.centroid.x - p.centroid.x) < 90 and abs(q.centroid.y - p.centroid.y) < 90 and q.intersects(p)]
    if p.is_empty or any(q.intersection(p).area > .5 * p.area for q in hit): continue
    for q in hit: p = p.difference(q.buffer(.05))
    if BK and not p.within(BLOCK) and p.intersects(BLOCK): continue      # 모형판 가장자리에 걸치는 건물은 세우지 않음
    for p in polys(p): B.append(p); HB.append(b['h']); tb.append(p)
blds = unary_union([b for b in B if b.is_valid])
G = lambda L: unary_union([Polygon(g['p'] if isinstance(g, dict) else g).buffer(0) for g in L]).intersection(VIEW)
green = G([g for g in D['green'] if g['k'] in ('wood', 'grass')]).difference(big).difference(side_); sch = G([g for g in D['other'] if g['k'] == 'school']); play = G([g for g in D['other'] if g['k'] in ('pitch', 'track')]); water = G(D['water'])
ground = VIEW if BK else box(-5200, -5200, 5200, 5200); flat('땅', ground, 0, M['ground'])
if BK:
    K = Mesh(); q = list(BLOCK.exterior.coords)[:-1]; q = q if BLOCK.exterior.is_ccw else q[::-1]; T_ = CAM.get('thick', 11)
    for a, b in zip(q, q[1:] + q[:1]): K.face([(*a, -1.2), (*b, -1.2), (*b, 0), (*a, 0)], m=1); K.face([(*a, -T_), (*b, -T_), (*b, -1.2), (*a, -1.2)], m=0)
    K.done('모형판', [mat('판', '#efede7'), mat('판 윗선', '#c9ccc9')]); pl = flat('그림자', box(-3000, -3000, 3000, 3000), -T_, M['ground']); pl.is_shadow_catcher = True; SC.render.film_transparent = True
flat('녹지', green, .06, M['green']); flat('학교 마당', sch.difference(big).difference(side_), .08, M['sand']); flat('경기장', play.difference(big), .10, M['pitch']); flat('물', water, .12, M['water'])
flat('단지 길', svc, .12, M['lane']); flat('산책로', paths, .14, M['path']); flat('보도', side_, .22, M['walk'], .22); flat('차도', big, .04, M['road']); say('땅')
# 위험 격자: 땅에 칠함(건물 아래로 지나감)
def tint(col, a):
    m = mat('칠' + col, col, .9); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Alpha'].default_value = a; return m
hot, warm = tint('#e5281c', .66), tint('#ffa21f', .50)
for k, (c, m, z) in enumerate(((3, hot, .30), (2, warm, .29)) if CAM.get('cells', 1) else ()): flat('격자%d' % c, unary_union([box(x + .6, y + .6, x + 49.4, y + 49.4) for x, y, v in D['cell'] if v == c]).intersection(unary_union([big, side_, svc, paths]) if CAM.get('roadonly', 1) else VIEW), z, m)

# ---- 노면 표시: 중앙선, 차선, 횡단보도 ----
K, Y = Mesh(), Mesh()
def dash(K, P, w, z): (x0, y0), (x1, y1) = P; l = math.hypot(x1 - x0, y1 - y0) or 1; u, v = -(y1 - y0) / l * w / 2, (x1 - x0) / l * w / 2; K.face([(x0 - u, y0 - v, z), (x1 - u, y1 - v, z), (x1 + u, y1 + v, z), (x0 + u, y0 + v, z)][::1])
mains = [(r, l, w) for r, l, w in R if w >= 6 and r['k'] != 'busway']; tree = STRtree([l for _, l, _ in mains]); zeb = []
for x, y, s in D['cross']:
    i = tree.nearest(Point(x, y)); r, l, w = mains[i]; d = l.distance(Point(x, y))
    if d > w / 2 + 6 or not inb(x, y): continue
    t = l.project(Point(x, y)); a, b = l.interpolate(max(0, t - 2)), l.interpolate(t + 2); n = math.hypot(b.x - a.x, b.y - a.y)
    if n < .5: continue
    e = ((b.x - a.x) / n, (b.y - a.y) / n); c = l.interpolate(t)
    if any(math.hypot(c.x - q[0], c.y - q[1]) < 4.5 for q in zeb): continue
    zeb.append((c.x, c.y, e, w))
ZB = unary_union([LineString([(x - e[1] * w * .6, y + e[0] * w * .6), (x + e[1] * w * .6, y - e[0] * w * .6)]).buffer(4.4, cap_style=2) for x, y, e, w in zeb]) if zeb else Polygon()
for x, y, e, w in zeb:
    k = -w / 2 + .5
    while k < w / 2 - .4: p = (x - e[1] * (k + .25), y + e[0] * (k + .25)); dash(K, ((p[0] - e[0] * 2.4, p[1] - e[1] * 2.4), (p[0] + e[0] * 2.4, p[1] + e[1] * 2.4)), .62, .075); k += 1.15
def along(l, w, off, dashlen, gap, width, K, z):
    o = l if abs(off) < .01 else l.offset_curve(off)
    for g in ([o] if o.geom_type == 'LineString' else getattr(o, 'geoms', [])):
        s = 4.
        while s + dashlen < g.length - 4:
            a, b = g.interpolate(s), g.interpolate(s + dashlen)
            if not near_x.intersects(LineString([a, b])) and inb(a.x, a.y) and inb(b.x, b.y): dash(K, ((a.x, a.y), (b.x, b.y)), width, z)
            s += dashlen + gap
ends = [Point(p) for _, l, w in mains for p in (l.coords[0], l.coords[-1])]; joints = []
T_ends = STRtree(ends)
for i, p in enumerate(ends):
    if len(T_ends.query(p.buffer(1.5))) >= 3: joints.append(p.buffer(13))
near_x = prepared.prep(unary_union(joints + [ZB])) if joints else prepared.prep(ZB)
for r, l, w in mains:
    if w < 6.5 or r['ramp']: continue
    if r['one']: [along(l, w, k, 4, 5, .22, K, .07) for k in ((0,) if w < 9 else (-w / 6, w / 6))]; along(l, w, w / 2 - .5, 9, .01, .2, Y, .07)
    else:
        [along(l, w, k, 9, .01, .2, Y, .07) for k in ((-.22, .22) if w >= 10 else (0,))]
        if w >= 13: [along(l, w, k, 4, 5, .22, K, .07) for k in (-w / 4, w / 4)]
K.done('흰 표시', [M['paint']]); Y.done('노란 표시', [M['yellow']]); say('노면 표시', len(K.f), len(zeb))

# ---- 건물 ----
goal = Point(D['goal']); gi = min(range(len(B)), key=lambda i: B[i].distance(goal)); walls, tops, caps, gears = Mesh(), Mesh(), Mesh(), Mesh(); ps = prepared.prep(sch.buffer(2)) if not sch.is_empty else None; paved = prepared.prep(unary_union([l.buffer(w / 2 + 30) for r, l, w in R if w >= 10]))
def prism(K, p, z0, z1, m=0, top=True):
    v, t, rings = tri(p)
    for r in rings:
        for a, b in zip(r, r[1:] + r[:1]): K.face([(*a[:2], z0), (*b[:2], z0), (*b[:2], z1), (*a[:2], z1)], m=m)
    if top:
        for a, b, c in t:
            q = [v[a], v[b], v[c]]; up = (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[0][0]) > 0; K.face([(*x, z1) for x in (q if up else q[::-1])], m=m)
WM = [apt, side, shop, school, M['cap'], M['goal']]
edge = lambda a, b: BK and BLOCK.exterior.distance(Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)) < .05
for i, (p, h) in enumerate(zip(B, HB)):
    for p in polys(p.simplify(.15).intersection(BLOCK)):
        if p.area < 12 or max(abs(p.centroid.x), abs(p.centroid.y)) > 720: continue
        ext = list(p.exterior.coords)[:-1]
        if not p.exterior.is_ccw: ext = ext[::-1]
        kind = 3 if ps and ps.intersects(p.centroid) else 0 if h >= 26 else 2 if h > 6 else 4; far = max(abs(p.centroid.x), abs(p.centroid.y)) > 560
        for a, b in zip(ext, ext[1:] + ext[:1]):
            l = math.hypot(b[0] - a[0], b[1] - a[1]); k = 1 if kind == 0 and l < 17 else kind; m = WM[k]; n = max(1, round(l / m.get('bay', 4))) if k < 4 else 1; f = max(1, round(h / m.get('floor', 3))) if k < 4 else 1
            if k < 4 and (l < 2.2 or edge(a, b)): k = 4
            walls.face([(*a, 0), (*b, 0), (*b, h), (*a, h)], [(0, 0), (n, 0), (n, f), (0, f)], k)
        v, t, rings = tri(Polygon(ext)); K = tops; g = 1 if 6 < h < 26 and rnd.random() < .42 and kind == 2 else 0
        for a, b, c in t:
            q = [v[a], v[b], v[c]]; up = (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[0][0]) > 0; K.face([(*x, h) for x in (q if up else q[::-1])], m=2 if i == gi else g)
        rim = Polygon(ext); inn = rim.buffer(-.45, join_style=2)
        if not inn.is_empty and p.area > 60:
            for q in polys(rim.difference(inn)): prism(caps, q, h, h + 1.1)
            # 옥탑과 설비
            mr = rim.minimum_rotated_rectangle; c = list(mr.exterior.coords); e1 = (c[1][0] - c[0][0], c[1][1] - c[0][1]); e2 = (c[2][0] - c[1][0], c[2][1] - c[1][1]); L1, L2 = math.hypot(*e1), math.hypot(*e2)
            if L1 < L2: e1, e2, L1, L2 = e2, e1, L2, L1
            u, w_ = (e1[0] / L1, e1[1] / L1), (e2[0] / L2, e2[1] / L2); C = mr.centroid; N = max(1, round(L1 / 26)) if kind == 0 else 1
            for j in range(N):
                s = (j + .5) / N * L1 - L1 / 2; o = (C.x + u[0] * s, C.y + u[1] * s); ww, hh = (min(8, L1 / N * .4), min(6, L2 * .55)) if kind == 0 else (min(6, L1 * .3), min(5, L2 * .4)); q = Polygon([(o[0] + u[0] * a * ww / 2 + w_[0] * b * hh / 2, o[1] + u[1] * a * ww / 2 + w_[1] * b * hh / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]).intersection(inn)
                for q in polys(q):
                    if q.area > 6: prism(gears, q, h, h + (4.2 if kind == 0 else 3))
            if kind == 2:
                for _ in range(3):
                    s, t_ = rnd.uniform(-.4, .4) * L1, rnd.uniform(-.35, .35) * L2; q = Point(C.x + u[0] * s + w_[0] * t_, C.y + u[1] * s + w_[1] * t_)
                    if inn.contains(q): prism(gears, box(q.x - .7, q.y - .7, q.x + .7, q.y + .7), h, h + 1.3, m=0)
walls.done('벽', WM); tops.done('지붕', [M['roof'], M['roofg'], M['goal']]); caps.done('난간', [M['cap']]); gears.done('옥상', [M['gear']]); say('건물', len(walls.f))

# ---- 나무 ----
def puff(name, seed, m, n=5, r=2.3, h=6.2):
    q = random.Random(seed); bm = bmesh.new()
    for i in range(n):
        a = i / max(1, n - 1) * 6.28 + q.uniform(-.4, .4); rr = r * (q.uniform(.55, .72) if i else .86); d = 0 if not i else r * .52; c = Vector((math.cos(a) * d, math.sin(a) * d, h - r * .9 + (r * .28 if not i else q.uniform(-.35, .25) * r)))
        g = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rr); [setattr(v, 'co', v.co * (1 + .13 * math.sin(v.co.x * 3.1 + seed) * math.cos(v.co.y * 2.7 + i)) + c) for v in g['verts']]
    for f in bm.faces: f.smooth = True; f.material_index = 0
    k = len(bm.faces); bmesh.ops.create_cone(bm, cap_ends=False, segments=6, radius1=.2, radius2=.14, depth=h - r * 1.5); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    for f in bm.faces[k:]: f.material_index = 1; [setattr(v, 'co', v.co) for v in f.verts]
    for v in {v for f in bm.faces[k:] for v in f.verts}: v.co.z += (h - r * 1.5) / 2
    me = bpy.data.meshes.new(name); bm.to_mesh(me); me.materials.append(m); me.materials.append(M['bark']); return me
TREES = [puff('나무%d' % i, i, M['leaf'] if i % 2 else M['leaf2'], 4 + i % 3, 2.7 + .3 * (i % 3), 7.2 + .6 * (i % 4)) for i in range(6)]
routes = unary_union([line(D['short']).buffer(5.2), line(D['safe']).buffer(5.2)]); noway = prepared.prep(unary_union([big.buffer(.6), svc.buffer(1.1), paths.buffer(1.3), blds.buffer(2.6), play, sch.buffer(-3) if not sch.is_empty else Polygon(), water, routes, ZB])); pg = prepared.prep(green); grid = {}; spots = []
def try_tree(x, y, gap, s):
    k = (int(x // 6), int(y // 6))
    for i in range(-2, 3):
        for j in range(-2, 3):
            for q in grid.get((k[0] + i, k[1] + j), ()):
                if (q[0] - x) ** 2 + (q[1] - y) ** 2 < gap * gap: return
    if not inb(x, y) or noway.intersects(Point(x, y)): return
    grid.setdefault(k, []).append((x, y)); spots.append((x, y, s))
for r, l, w in R:      # 가로수
    if w < 8 or r['k'] == 'busway': continue
    for off in ((w / 2 + 1.5, -w / 2 - 1.5) if not r['one'] else (w / 2 + 1.5, -w / 2 - 1.5)):
        o = l.offset_curve(off)
        for g in ([o] if o.geom_type == 'LineString' else getattr(o, 'geoms', [])):
            s = 5
            while s < g.length: p = g.interpolate(s); (max(abs(p.x), abs(p.y)) < 700) and try_tree(p.x, p.y, 5.5, .9); s += 8
for _ in range(60000):
    x, y = rnd.uniform(-700, 700), rnd.uniform(-700, 700); g = pg.intersects(Point(x, y))
    if g: try_tree(x, y, 4.6 + 2.2 * rnd.random(), rnd.uniform(.85, 1.3))
    elif rnd.random() < .62: try_tree(x, y, 5.5 + 5 * rnd.random(), rnd.uniform(.6, 1.05))
for x, y, s in spots: o = bpy.data.objects.new('t', rnd.choice(TREES)); o.location = (x, y, .05); s *= rnd.uniform(.9, 1.12); o.scale = (s, s, s * rnd.uniform(.92, 1.12)); o.rotation_euler[2] = rnd.uniform(0, 6.28); COL.objects.link(o)
say('나무', len(spots))

# ---- 자동차 ----
def carmesh(name, m, L=4.6, Wd=1.85, hgt=1.45, van=0):
    K = Mesh(); pr = [(-L / 2, .35), (-L / 2, .85), (-L / 2 + .15, .95)] + ([(-L / 2 + .25, 1.9), (L / 2 - 1.2, 1.95), (L / 2 - .55, 1.15)] if van else [(-L / 2 + .75, 1.0), (-L / 2 + 1.45, hgt), (L / 2 - 1.9, hgt), (L / 2 - 1.05, .95)]) + [(L / 2 - .1, .82), (L / 2, .6), (L / 2, .35)]; g = {3, 5} if van else {4, 6}
    for s in (-1, 1): pts = [(x, s * Wd / 2 * (.84 if z > 1.05 else 1), z) for x, z in pr]; K.face(pts if s < 0 else pts[::-1], m=0)
    for i, (a, b) in enumerate(zip(pr, pr[1:] + pr[:1])): wa, wb = (Wd / 2 * (.84 if q[1] > 1.05 else 1) for q in (a, b)); K.face([(a[0], -wa, a[1]), (a[0], wa, a[1]), (b[0], wb, b[1]), (b[0], -wb, b[1])][::-1], m=1 if i in g else 0)
    o = K.done(name, [m, M['carglass']]); me = o.data; bpy.data.objects.remove(o); return me
CARS = [carmesh('차1', M['carw']), carmesh('차2', M['carg']), carmesh('차3', M['card']), carmesh('차4', M['carw'], 5.0, 1.95, van=1)]; cars = []
def car(x, y, a):
    if any((q[0] - x) ** 2 + (q[1] - y) ** 2 < 30 for q in cars) or ZB.distance(Point(x, y)) < 2 or not BLOCK.buffer(-3).contains(Point(x, y)): return
    cars.append((x, y)); o = bpy.data.objects.new('c', rnd.choices(CARS, (5, 4, 3, 1))[0]); o.location = (x, y, .06); o.rotation_euler[2] = a; COL.objects.link(o)
for r, l, w in R:
    if max(abs(l.centroid.x), abs(l.centroid.y)) > 620: continue
    lanes = ([w / 4, -w / 4] if r['one'] and w > 8 else [w / 8 * 1, w / 8 * 3, -w / 8, -w / 8 * 3] if w >= 13 else [w / 4, -w / 4]) if w >= 6 else []
    for off in lanes:
        o = l.offset_curve(off)
        for g in ([o] if o.geom_type == 'LineString' else getattr(o, 'geoms', [])):
            s = rnd.uniform(6, 40)
            while s < g.length - 4: a, b = g.interpolate(s), g.interpolate(s + 1); th = math.atan2(b.y - a.y, b.x - a.x); car(a.x, a.y, th + (math.pi if off > 0 and not r['one'] else 0)); s += rnd.uniform(14, 75) if w >= 8 else rnd.uniform(30, 120)
    if r['k'] == 'service' and l.length > 12:
        s = rnd.uniform(3, 8)
        while s < l.length - 3:
            a, b = l.interpolate(s), l.interpolate(s + .5); th = math.atan2(b.y - a.y, b.x - a.x); sd = rnd.choice((-1, 1)); x, y = a.x - math.sin(th) * sd * 4.7, a.y + math.cos(th) * sd * 4.7
            if rnd.random() < .62 and not blds.intersects(Point(x, y).buffer(3)) and not side_.intersects(Point(x, y).buffer(2.4)) and not big.intersects(Point(x, y).buffer(2.6)) and not routes.intersects(Point(x, y).buffer(2)) and not green.intersects(Point(x, y)): car(x, y, th + math.pi / 2 * sd)
            s += 2.75
say('자동차', len(cars))

# ---- 빛과 카메라 ----
wd = bpy.data.worlds.new('w'); SC.world = wd; wd.use_nodes = True; bg = next(n for n in wd.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (*lin(CAM.get('sky', '#dfe9f2')), 1); bg.inputs[1].default_value = CAM.get('fill', .95)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = CAM.get('sun', 3.6); sun.data.angle = math.radians(CAM.get('soft', 1.6)); sun.data.color = lin(CAM.get('suncol', '#fff0d9')); az, el = map(math.radians, CAM.get('sunat', [238, 40])); d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))); sun.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); COL.objects.link(sun)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); COL.objects.link(cam); SC.camera = cam; look = Vector(CAM['look']); az, el = map(math.radians, CAM['from']); d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))); cam.location = look + d * CAM['dist']; cam.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); cam.data.lens = CAM.get('lens', 50); cam.data.sensor_width = 36; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_end = 9000; cam.data.type = 'ORTHO' if CAM.get('ortho') else 'PERSP'; cam.data.ortho_scale = CAM.get('ortho') or 100; cam.data.shift_x, cam.data.shift_y = CAM.get('shift', [0, 0])
SC.render.resolution_x, SC.render.resolution_y = W, H; SC.render.engine = 'CYCLES'; C = SC.cycles; C.device = 'CPU'; C.samples = SPP; C.use_adaptive_sampling = True; C.adaptive_threshold = .02; C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'; C.max_bounces = 5; C.diffuse_bounces = 3; C.glossy_bounces = 2; C.transparent_max_bounces = 6; C.caustics_reflective = C.caustics_refractive = False; SC.render.threads_mode = 'AUTO'
SC.view_settings.view_transform = CAM.get('view', 'AgX'); SC.view_settings.look = CAM.get('grade', 'AgX - Medium High Contrast') if SC.view_settings.view_transform == 'AgX' else 'None'; SC.view_settings.exposure = CAM.get('exposure', .35); SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGBA' if BK else 'RGB'; SC.render.filepath = OUT
if CAM.get('haze'):      # 먼 곳은 하늘빛으로 옅어짐
    m0, m1, amt = CAM['haze']; vl = bpy.context.view_layer; vl.use_pass_mist = True; wd.mist_settings.start = m0; wd.mist_settings.depth = m1 - m0; wd.mist_settings.falloff = 'LINEAR'
# 가려졌는지 확인할 때는 나무와 자동차를 잠시 숨김: 건물 뒤로 지나가는 곳만 점선으로 그림
small = [o for o in COL.objects if o.data and (o.data.name.startswith('나무') or o.data.name.startswith('차'))]
for o in small: o.hide_viewport = True
bpy.context.view_layer.update(); DG = bpy.context.evaluated_depsgraph_get()
def proj(x, y, z=.5):
    v = world_to_camera_view(SC, cam, Vector((x, y, z))); p = Vector((x, y, z)); o = cam.matrix_world.translation if not CAM.get('ortho') else p + d * 900; dirn = p - o; hit, loc, *_ = SC.ray_cast(DG, o, dirn.normalized(), distance=dirn.length - 1.2); return [round(v.x * 100, 3), round((1 - v.y) * 100, 3), 0 if hit else 1]
def walkline(P, step=3.):
    L = line(P); n = max(2, int(L.length / step)); out = []; S = [0]
    for a, b in zip(P, P[1:]): S.append(S[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    marks = sorted(set([L.length * i / n for i in range(n + 1)] + S))
    for s in marks: q = L.interpolate(s); out.append(proj(q.x, q.y) + [round(s, 1)])
    return {'len': round(L.length, 1), 'p': out}
O0, OX, OY, OZ = proj(0, 0, 0), proj(100, 0, 0), proj(0, 100, 0), proj(0, 0, 100)      # 직교 투영: 화면 좌표(%) = o + x·X + y·Y + z·Z (m)
BX = BLOCK.exterior.coords if BK else []
def seen(a, b, step=1.5):      # 50m 격자의 선에서 건물에 가리지 않는 부분
    L = LineString([a, b]).intersection(BLOCK); out = []
    for g in ([L] if L.geom_type == 'LineString' else getattr(L, 'geoms', [])):
        if g.length < 5: continue
        n = max(1, int(g.length / step)); run = None
        for i in range(n + 1):
            q = g.interpolate(g.length * i / n); v = proj(q.x, q.y, .3)
            if v[2] and run is None: run = [v[:2], v[:2]]
            elif v[2]: run[1] = v[:2]
            if run and (not v[2] or i == n): (math.hypot(run[1][0] - run[0][0], run[1][1] - run[0][1]) > .5) and out.append([round(c, 2) for c in run[0] + run[1]]); run = None
    return out
gx, gy = min(c[0] for c in D['cell']) % 50, min(c[1] for c in D['cell']) % 50; NET = [s for k in range(-14, 15) for s in seen((gx + 50 * k, -900), (gx + 50 * k, 900)) + seen((-900, gy + 50 * k), (900, gy + 50 * k))] if BK else []
info = {'net': NET, 'affine': {'o': O0[:2], 'x': [(OX[i] - O0[i]) / 100 for i in (0, 1)], 'y': [(OY[i] - O0[i]) / 100 for i in (0, 1)], 'z': [(OZ[i] - O0[i]) / 100 for i in (0, 1)]}, 'block': [[round(a, 2), round(b, 2)] for a, b in BX][:4], 'cells': D['cell'], 'cam': CAM, 'size': [W, H], 'short': walkline(D['short']), 'safe': walkline(D['safe']), 'gate': proj(*D['short'][0][:2]), 'goal': proj(*D['goal'], HB[gi] + 2), 'door': proj(*D['short'][-1][:2]), 'hot': D['meta']['short']['hot'], 'x': D['meta']['short']['x'], 'metaLen': {k: D['meta'][k]['len'] for k in ('short', 'safe')}}
json.dump(info, open(OUT.rsplit('.', 1)[0] + '.json', 'w')); say('투영', info['gate'], info['goal'])
for o in small: o.hide_viewport = False
if SAVE: bpy.ops.wm.save_as_mainfile(filepath=HERE + '../models/town.blend', compress=True)
if '--noimg' not in sys.argv: bpy.ops.render.render(write_still=True); say('렌더', OUT)
