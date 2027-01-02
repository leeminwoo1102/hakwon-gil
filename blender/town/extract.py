"""첫 화면 모형에 넣을 실제 지도 자료: 예시 경로 둘레 760m의 건물, 도로, 녹지, 학교, 물과 두 경로, 50m 격자. 좌표는 두 경로의 가운데가 원점, x 동쪽, y 북쪽(m)"""
import json, math, sys, time
HERE = str(__import__('pathlib').Path(__file__).resolve().parent) + '/'; sys.path.insert(0, HERE + '../../pipeline'); import tiles
E = json.load(open(HERE + 'example.json', encoding='utf-8')); L = E['loc']; R = 760
pts = [p[:2] for p in L['short'] + L['safe']]; lon0 = (min(p[0] for p in pts) + max(p[0] for p in pts)) / 2; lat0 = (min(p[1] for p in pts) + max(p[1] for p in pts)) / 2
kx, ky = 111320 * math.cos(math.radians(lat0)), 110540; xy = lambda p: (round((p[0] - lon0) * kx, 2), round((p[1] - lat0) * ky, 2))
x0, y1 = tiles.at(lon0 - R / kx, lat0 - R / ky); x1, y0 = tiles.at(lon0 + R / kx, lat0 + R / ky); out = dict(bld=[], road=[], green=[], water=[], other=[]); T = [(x, y) for x in range(int(x0), int(x1) + 1) for y in range(int(y0), int(y1) + 1)]; print('타일', T)
near = lambda P, r=R: any(abs(p[0]) < r and abs(p[1]) < r for p in P); seen = set(); from collections import Counter; kinds = Counter()
for x, y in T:
    for name in ('building', 'transportation', 'landcover', 'landuse', 'park', 'water'):
        for t, a, S in tiles.layer(x, y, name):
            G = [[xy(tiles.lonlat(x + u, y + v)) for u, v in r] for r in S]
            if name == 'transportation':
                for g in G if t == 2 else []:
                    k = (round(g[0][0]), round(g[0][1]), round(g[-1][0]), round(g[-1][1]), len(g))
                    if near(g) and k not in seen: seen.add(k); out['road'].append({'k': a.get('class'), 's': a.get('subclass'), 'one': a.get('oneway', 0), 'ramp': a.get('ramp', 0), 'b': a.get('brunnel'), 'p': g}); kinds['road ' + str(a.get('class'))] += 1
                continue
            if t != 3: continue
            for g in G:      # 바깥 고리만(안쪽 구멍은 넓이의 부호가 반대)
                A = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(g, g[1:] + g[:1])) / 2
                if len(g) < 3 or not near(g) or A > 0 and name == 'building': 
                    if len(g) >= 3 and near(g) and name == 'building': out.setdefault('hole', []).append(g)
                    continue
                k = (name, len(g), round(sum(p[0] for p in g) / len(g)), round(sum(p[1] for p in g) / len(g)))
                if k in seen: continue
                seen.add(k)
                if name == 'building': out['bld'].append({'p': g, 'h': a.get('render_height') or 9, 'z': a.get('render_min_height') or 0})
                elif name == 'water': out['water'].append(g)
                else: out['green' if name in ('landcover', 'park') else 'other'].append({'k': a.get('class'), 's': a.get('subclass'), 'p': g}); kinds[name + ' ' + str(a.get('class'))] += 1
        time.sleep(.15)
out['short'] = [xy(p) + (p[2],) for p in L['short']]; out['safe'] = [xy(p) + (p[2],) for p in L['safe']]; out['goal'] = xy((L['lon'], L['lat']))
g0 = xy((L['lon'] - L['cx'] / kx, L['lat'] - L['cy'] / ky)); out['cell'] = [[g0[0] + c[0] * 50, g0[1] + c[1] * 50, c[2]] for c in L['cells'] if c[2] > 1]; out['lon0'], out['lat0'] = lon0, lat0; out['meta'] = E['road']
json.dump(out, open(HERE + 'hero.json', 'w'), ensure_ascii=False); print({k: len(v) for k, v in out.items() if isinstance(v, list)}); print(kinds.most_common(30)); print('경로', out['short'][0], out['short'][-1], out['goal'])
