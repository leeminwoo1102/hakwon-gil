"""모형 위에 겹쳐 그릴 것들을 화면 좌표로 바꿔 site/town.json에 저장: 50m 격자(서 있는 칸), 보행로, 횡단보도, 두 경로, 학원 표시에 쓸 변환식.
직교 투영이라 높이 z(m)는 화면에서 위로 z·k만큼 옮긴 것과 같다. 그래서 격자를 들어 올리거나 내려놓는 움직임도 정확한 3D가 된다.
쓰기: python3 overlay.py 렌더결과.json 그림파일,폭 [그림파일,폭 …]"""
import json, sys, math
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
HERE = str(__import__('pathlib').Path(__file__).resolve().parent) + '/'; T = json.load(open(sys.argv[1])); D = json.load(open(HERE + 'hero.json')); F = json.load(open(HERE + '../../inputs/featured.json')); A = T['affine']; w, h = T['size']; H = 1000 * h / w
P = lambda x, y, z=0: ((A['o'][0] + A['x'][0] * x + A['y'][0] * y + A['z'][0] * z) * 10, (A['o'][1] + A['x'][1] * x + A['y'][1] * y + A['z'][1] * z) * H / 100)
n = lambda v, d=1: (f'{v:.{d}f}'.rstrip('0').rstrip('.') if d else str(round(v))) or '0'
def line(Q, d=1, shut=False): return 'M' + 'L'.join(f'{n(x, d)} {n(y, d)}' for x, y in Q) + ('z' if shut else '')
B = Polygon(T['block']); lines = lambda g: [g] if g.geom_type == 'LineString' and g.length > 0 else [q for p in getattr(g, 'geoms', []) for q in lines(p)]
# 50m 격자의 선: 건물에 가리지 않는 부분만(build_hero.py의 seen)
net = ''.join(line([(a * 10, b * H / 100), (c * 10, d * H / 100)]) for a, b, c, d in T['net'])
# 위험 칸: 앞을 향한 옆면(sd)과 윗면(tp). 뒤쪽 칸부터
up = {3: 20, 2: 9}; k = unary_union([LineString([p[:2] for p in D[q]]) for q in ('short', 'safe')]); cells = []
for x, y, v in sorted(D['cell'], key=lambda c: P(c[0] + 25, c[1] + 25)[1]):
    g = box(x, y, x + 50, y + 50).intersection(B)
    if g.area < 400 or g.geom_type != 'Polygon': continue
    c = list(g.exterior.coords)[:-1]; c = c if g.exterior.is_ccw else c[::-1]; mid = P(g.centroid.x, g.centroid.y); sd = ''.join(line([P(*a), P(*b), P(*b, up[v]), P(*a, up[v])], 1, True) for a, b in zip(c, c[1:] + c[:1]) if P((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)[1] > mid[1])
    cells.append([v, sd, line([P(*q, up[v]) for q in c], 1, True), round(g.distance(Point(D['short'][0][:2])))])
# 보행로와 찻길의 선, 횡단보도(신호등이 있는지)
W = unary_union([LineString(r['p']).intersection(B) for r in D['road'] if r['k'] in ('path', 'minor', 'service', 'secondary', 'tertiary', 'primary', 'track') and len(r['p']) > 1]); ways = ''.join(line([P(*q) for q in g.simplify(1.6).coords], 0) for g in lines(W) if g.length > 14)
zeb = [[round(v, 1) for v in P(x, y)] + [1 if s == 2 else 0] for x, y, s in D['cross'] if B.buffer(-4).contains(Point(x, y))]; seen = []; [seen.append(z) for z in zeb if not any(math.hypot(z[0] - q[0], z[1] - q[1]) < 9 for q in seen)]
out = {'school': F['school'], 'place': F['place'], 'img': [[f, int(px)] for f, px in (a.split(',') for a in sys.argv[2:])], 'size': T['size'], 'affine': A, 'lon0': D['lon0'], 'lat0': D['lat0'], 'rise': round(-A['z'][1] * H / 100, 4), 'gate': T['gate'], 'goal': T['goal'], 'short': T['short'], 'safe': T['safe'],
       'net': net, 'cells': cells, 'ways': ways, 'zeb': seen, 'edge': line([P(*q) for q in B.exterior.coords[:-1]], 1, True), 'block': T['block']}
json.dump(out, open(HERE + '../../site/town.json', 'w'), ensure_ascii=False, separators=(',', ':')); print('칸', len(cells), '횡단보도', len(seen), '보행로', len(ways), '격자선', len(net), '1m 높이', out['rise'])
