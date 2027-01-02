"""모형판의 네 변을 건물이 가장 적게 걸치는 자리로 옮김"""
import json, math, itertools, sys
from shapely.geometry import Polygon
HERE = str(__import__('pathlib').Path(__file__).resolve().parent) + '/'
D = json.load(open(HERE + 'hero.json')); C = json.load(open(HERE + 'cams.json')); n = sys.argv[1]; u0, u1, v0, v1, th = C[n]['block']; c, s = math.cos(math.radians(th)), math.sin(math.radians(th)); span = int(sys.argv[2]) if len(sys.argv) > 2 else 24
B = [Polygon([(x * s + y * c, x * c - y * s) for x, y in b['p']]).buffer(0) for b in D['bld']]; B = [b for b in B if b.area > 20 and b.distance(Polygon([(u0, v0), (u0, v1), (u1, v1), (u1, v0)]).exterior) < span + 5]
def cost(a, axis, lo, hi, w): return sum(b.area for b in B if (b.bounds[axis] < a < b.bounds[axis + 2]) and b.bounds[1 - axis] < hi and b.bounds[3 - axis] > lo) + abs(w) * 6
def best(a, axis, lo, hi): return min((cost(a + d, axis, lo, hi, d), a + d) for d in range(-span, span + 1, 2))[1]
u0, u1 = best(u0, 0, v0, v1), best(u1, 0, v0, v1); v0, v1 = best(v0, 1, u0, u1), best(v1, 1, u0, u1); print([u0, u1, v0, v1]); C[n]['block'] = [u0, u1, v0, v1, th]; json.dump(C, open(HERE + 'cams.json', 'w'), indent=1)
