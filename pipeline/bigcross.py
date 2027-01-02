"""경로가 큰길을 건너는 곳과, 큰길을 따라 걸을 때 어느 쪽을 걷는지 찾습니다(pipeline/routes.py에서 사용).

지도의 선은 길 한가운데를 지나므로, 선만 따라가면 길을 건넌 것인지 같은 쪽으로 걸은 것인지 알 수 없습니다. 그래서 경로가 큰길에 들어올 때와 나갈 때
큰길의 어느 쪽에 있는지를 비교합니다.
  들어온 쪽과 나간 쪽이 같으면     건너지 않고 그쪽 보도로만 걸은 것으로 봄
  서로 다르면                     한 번 건넌 것으로 보고, 그 사이의 교차점 중 횡단보도와 신호등이 있는 곳을 골라 그곳에서 건넘
  걷는 쪽으로 다른 큰길이 갈라지면  그 길의 어귀도 건넘
중앙분리대로 나뉜 길은 선이 두 줄입니다. 두 선 사이는 걷는 곳이 아니므로, 두 선을 묶어 한 길로 보고 두 줄을 모두 건넜을 때만 한 번으로 셉니다.

건너는 곳의 종류: NONE 횡단보도 정보 없음, SEEN 횡단보도는 있으나 신호등 정보 없음, UNLIT 신호등 없는 횡단보도, LAMP 신호등 있는 횡단보도
"""
import math

NONE, SEEN, UNLIT, LAMP = range(4)
HALF = 8.0            # 큰길 폭의 절반(m). 도로 폭은 데이터에 없어 어림한 값
CORNER = 11.0         # 큰길끼리 만나는 사거리에서 횡단보도가 교차점 한가운데에서 떨어진 거리(m)
NEAR = 14.0           # 건넌 뒤 이 거리 안에서 같은 방향으로 또 건너면 한 곳으로 셈
LOST = 45.0           # 두 선 사이로 들어간 뒤 이 거리 안에 맞은편 선을 만나지 못하면 그쪽으로 나간 것으로 봄


def bearing(t):
    """수학 각도(라디안)를 북쪽에서 시계 방향으로 잰 각도(도)로 바꿈"""
    return int(round(90 - math.degrees(t))) % 360


def pairs(arms, came, goes):
    """교차점의 팔 [(각도, …), …]을 길로 묶음: 마주 보는 두 팔은 한 길, 남는 팔은 그곳에서 끝나는 길. 경로가 지나는 두 팔(came, goes)이 거의 곧으면 그 둘을 먼저 묶음"""
    left, out = list(range(len(arms))), []
    gap = lambda i, j: abs(abs((arms[i][0] - arms[j][0] + math.pi) % (2 * math.pi) - math.pi) - math.pi)
    for d, i, j in sorted((gap(i, j) if {i, j} != {came, goes} else gap(i, j) - 0.7, i, j) for i in left for j in left if i < j):
        if i in left and j in left and d < (1.9 if len(arms) == 2 else 0.75):
            out.append((i, j)); left.remove(i); left.remove(j)
    return out + [(i,) for i in left]


class Walk:
    """경로 하나. g 보행로 그래프(routes.Graph), gate와 door는 정문과 학원의 실제 위치"""
    def __init__(self, g, nodes, arcs, gate, door):
        self.g, self.nodes, self.arcs = g, nodes, arcs; self.ends = (gate, door); self.spots, self.sides = [], []
        self.cum = [0.0]
        for n, m in zip(nodes, nodes[1:]):
            self.cum.append(self.cum[-1] + math.hypot(g.xl[m] - g.xl[n], g.yl[m] - g.yl[n]))
        self.run(); self.unseen()

    def toward(self, i, way):
        """경로의 i번째 교차점에서 앞(1)이나 뒤(-1)를 보는 각도. 경로의 끝에서는 정문이나 학원 쪽이고, 4m 안에 붙어 있으면 알 수 없음(None)"""
        g, n = self.g, self.nodes[i]
        if 0 <= i + way < len(self.nodes):
            m = self.nodes[i + way]; return math.atan2(g.yl[m] - g.yl[n], g.xl[m] - g.xl[n])
        x, y = self.ends[way > 0]; dx, dy = x - g.xl[n], y - g.yl[n]
        return math.atan2(dy, dx) if math.hypot(dx, dy) >= 4 else None

    def arm(self, arms, i, way):
        """i번째 교차점에서 경로의 앞이나 뒤 선분이 큰길이면 그 팔의 순서, 아니면 None"""
        k = i if way > 0 else i - 1
        if not 0 <= k < len(self.arcs) or not self.g.is_big(self.arcs[k]):
            return None
        n, m = self.nodes[i], self.nodes[i + way]; m = self.g.alias.get((n, m), m); near = [j for j, a in enumerate(arms) if a[1] == m]      # alias: 학원이나 정문 때문에 선분 중간에 추가한 점이면 그 선분의 끝
        return near[0] if near else None

    def striped(self, k):
        """경로의 k번째 선분이 보행로로 그려진 횡단보도이면 그 길이, 아니면 0. 보도와 이어져 길게 기록된 선분은 14m까지만 횡단보도로 봄"""
        return min(14.0, self.cum[k + 1] - self.cum[k]) if 0 <= k < len(self.arcs) and self.g.striped[self.arcs[k]] else 0.0

    def run(self):
        roads, last = [], len(self.nodes) - 1      # 지금 지나고 있는 큰길. 중앙분리대 사이에서 다른 큰길을 만나면 둘 이상일 수 있음
        def end(road, out):
            self.close(road, out); roads.remove(road)
        for i, n in enumerate(self.nodes):
            arms = self.g.arms.get(n)
            for road in [r for r in roads if r["mid"] and self.cum[i] - r["mid"][1] > LOST]:
                end(road, road["mid"][0])
            if not arms:
                continue
            back, ahead = self.toward(i, -1), self.toward(i, 1); came, goes = self.arm(arms, i, -1), self.arm(arms, i, 1)
            groups = sorted(pairs(arms, came, goes), key=lambda r: (came not in r, goes in r))      # 지나온 길, 가로지르는 길, 들어서는 길의 순서
            through = any(came in r and goes in r for r in groups if came is not None and goes is not None)
            split = lambda r: len(r) == 2 and any(arms[j][3] for j in r)      # 중앙분리대로 나뉜 길
            for r in groups:
                a_in, a_out = came is not None and came in r, goes is not None and goes in r
                if not (a_in or a_out) and (len(r) == 1 or through and not split(r)):
                    continue                       # 따라 걷는 길의 어귀는 아래에서, 그 밖의 끝나는 길은 돌아서 지나갈 수 있음
                th = arms[goes][0] if a_out else arms[came][0] + math.pi if a_in else arms[r[0]][0]
                side = lambda t, th=th: 0 if t is None or abs(math.sin(t - th)) < 0.3 else 1 if math.sin(t - th) > 0 else -1      # 길과 나란한 쪽에서 오면 어느 쪽인지 알 수 없음
                inner = next(((1 if arms[j][3] > 0 else -1) * (1 if math.cos(arms[j][0] - th) > 0 else -1) for j in r if arms[j][3]), 0)      # 중앙분리대 쪽
                wide = max(abs(arms[j][3]) for j in r)
                enter, leave = (0 if a_in or len(arms) == 1 else side(back)), (0 if a_out or len(arms) == 1 else side(ahead))
                if a_in:
                    road = next((z for z in roads if z["along"] and z["along"][-1][0] == i - 1), None)
                else:                              # 중앙분리대 사이를 지나 맞은편 선에 닿았으면 같은 길
                    road = next((z for z in roads if z["mid"] and abs(math.cos(th - z["th"])) > 0.85 and inner and enter == inner), None)
                if not road:
                    road = {"th": th, "in": None, "cand": [], "mouth": [], "along": [], "mid": None}; roads.append(road)
                turn = 1 if math.cos(th - road["th"]) >= 0 else -1; road["th"] = th if turn > 0 else th + math.pi      # turn: 이 길을 처음 만났을 때의 방향과 같은지
                if road["in"] is None:
                    road["in"] = enter * turn
                road["cand"].append({"i": i, "turn": turn, "th": th, "arms": [arms[j] for j in r], "many": len(arms) > 2, "inner": inner, "wide": wide, "link": bool(road["mid"])}); road["mid"] = None
                if a_in and a_out:                 # 옆으로 갈라지는 큰길의 어귀. 같은 길이 두 줄로 나뉘는 곳처럼 거의 나란한 팔은 제외
                    road["mouth"] += [(i, turn, th, 1 if math.sin(a[0] - th) > 0 else -1, a) for z in groups if z != r and not split(z) for a in (arms[j] for j in z) if abs(math.sin(a[0] - th)) > 0.45]
                if a_out:
                    road["along"].append((i, turn))
                elif leave and leave == inner and i != last:
                    road["mid"] = (leave * turn, self.cum[i])
                else:
                    end(road, leave * turn)
        for road in list(roads):
            end(road, road["mid"][0] if road["mid"] else 0)

    def close(self, road, out):
        """큰길 하나를 다 지났을 때: 건너야 하는지, 어디에서 건너는지 정함"""
        a, b = road["in"] or 0, out; cand, group = road["cand"], []
        for c in cand:
            if c["link"] and group: group[-1].append(c)
            else: group.append([c])
        kind = lambda q: max(t[2] for c in q for t in c["arms"])
        def mouths(side_at):
            """걷는 쪽으로 갈라지는 큰길의 어귀 [(경로에서의 순서, 걷는 방향, 팔)…]"""
            return [(i, th, t) for i, turn, th, hand, t in road["mouth"] if side_at(i) * turn == hand]
        def price(kinds):
            return kinds.count(NONE), kinds.count(SEEN) + kinds.count(UNLIT), len(kinds)
        best = None
        if a and b and a != b:
            for q in group:
                i0, i1 = q[0]["i"], q[-1]["i"]
                for first in (a, b) if i0 == i1 and any(m[0] == i0 for m in road["mouth"]) else (a,):      # 교차로에서는 큰길을 먼저 건널 수도, 어귀를 먼저 건널 수도 있음
                    at = lambda i, i0=i0, first=first: a if i < i0 else first if i == i0 else b
                    drawn = any(self.striped(c["i"] - 1) or self.striped(c["i"]) for c in q)
                    way = (price([kind(q)] + [m[2][2] for m in mouths(at)]), kind(q) == NONE and any(self.nodes[c["i"]] >= self.g.n0 for c in q), not drawn, min(group.index(q), len(group) - 1 - group.index(q)), i0)      # 횡단보도 정보가 없으면 길 중간보다 교차점에서
                    if best is None or way < best[0]: best = (way, q, at)
        else:
            for s in (a or b,) if a or b else (1, -1) if road["mouth"] else (0,):
                at = lambda i, s=s: s
                way = (price([m[2][2] for m in mouths(at)]),)
                if best is None or way < best[0]: best = (way, None, at)
        _, q, at = best
        if q:
            self.cross(road, q, a, kind(q))
        for i, th, t in mouths(at):
            self.spots.append([self.cum[i] - HALF, self.cum[i] + HALF, t[2], bearing(th), round(CORNER * math.sin(t[0])), round(CORNER * math.cos(t[0]))])
        end = q[-1]["i"] if q else None
        for i, turn in road["along"]:
            s = (a if i < end else b) if q else at(i)
            if s:
                self.sides.append([self.cum[i], self.cum[i + 1], -s * turn])

    def cross(self, road, q, a, kind):
        """큰길을 건너는 자리 하나를 기록. q는 건너는 교차점(중앙분리대로 나뉜 길을 가로지르면 둘), a는 건너기 전에 있던 쪽"""
        c, e = q[0], q[-1]; before, after = self.striped(c["i"] - 1), self.striped(e["i"]); north = east = 0.0
        th = c["th"] - a * c["turn"] * math.pi / 2                                              # 왼쪽(1)에서 오른쪽으로 건너면 시계 방향으로 90도
        if before: th = self.toward(c["i"], -1) + math.pi                                      # 보행로로 그려진 횡단보도를 걸으면 그 방향
        elif after: th = self.toward(e["i"], 1)
        half = HALF
        if len(q) == 1 and c["wide"] and not (before and after):                               # 한 줄만 따라 걷는 경우: 맞은편 선까지 함께 건넘
            t = c["th"] + c["inner"] * math.pi / 2; half += c["wide"] / 2; north += math.sin(t) * c["wide"] / 2; east += math.cos(t) * c["wide"] / 2
            before = after = 0.0
        if c["many"] and road["along"] and not before and not after:                           # 사거리: 횡단보도가 더 나은 팔 쪽으로 옮김
            t = max(c["arms"], key=lambda t: t[2])[0]; north += CORNER * math.sin(t); east += CORNER * math.cos(t)
        far = lambda i, t: self.g.beyond(self.nodes[i], t)
        x0 = self.cum[c["i"]] - (before or (far(c["i"], th) if after else half)); x1 = self.cum[e["i"]] + (after or (far(e["i"], th + math.pi) if before else half))
        self.spots.append([x0, x1, kind, bearing(th), round(north), round(east)])

    def unseen(self):
        """보행로 그래프에 큰길로 들어 있지 않은 길(그래프를 만든 뒤에 생기거나 넓어진 길)을 가로지르는 곳. 지금 지도의 큰길과 경로의 선이 만나는 자리로 찾음.
        계단이 가까우면 육교나 지하보도로 건너는 것으로 보고 따로 기록(under)"""
        g = self.g; xy = [(g.xl[n], g.yl[n]) for n in self.nodes]; new, self.under = [], []
        known = [(self.cum[i], g.arms[n][j][0]) for i, n in enumerate(self.nodes) if n in g.arms for r in pairs(g.arms[n], None, None) if len(r) == 2 for j in r]      # 이미 살펴본 큰길
        for k, (a, b) in enumerate(zip(xy, xy[1:])):
            for t, th in g.roads.cuts(a, b):
                s = self.cum[k] + (self.cum[k + 1] - self.cum[k]) * t; x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                if any(x0 - NEAR < s < x1 + NEAR for x0, x1, *_ in self.spots) or any(abs(c - s) < 30 and abs(math.sin(q - th)) < 0.5 for c, q in known) or not g.roads.passes(x, y, th):
                    continue
                way = bearing(math.atan2(b[1] - a[1], b[0] - a[0]))
                if any(g.flags[c] & 1 and self.cum[i] - 60 < s < self.cum[i + 1] + 60 for i, c in enumerate(self.arcs)):
                    self.under.append([s - HALF, s + HALF, LAMP, way, 0, 0])
                else:
                    new.append([s - HALF, s + HALF, max(g.points.on(x, y, th, 30.0), g.points.on(x, y, th + math.pi, 30.0)), way, 0, 0])
        self.spots += new

    def result(self):
        """[횡단보도 [시작, 길이, 신호등 1/0, 방향, 북쪽, 동쪽]…], [확인할 곳 [시작, 길이, 방향, 북쪽, 동쪽, 횡단보도 표시 1/0]…], [걷는 쪽 [시작, 끝, 1 오른쪽 / -1 왼쪽]…],
        [육교나 지하보도 [시작, 길이]…]"""
        def joined(spots):
            out = []
            for x in sorted(spots):
                z = out[-1] if out else None
                if z and x[0] - z[1] < NEAR and abs((x[3] - z[3] + 180) % 360 - 180) < 50:
                    z[1] = max(z[1], x[1]); z[2] = max(z[2], x[2])
                else:
                    out.append(list(x))
            return [[int(round(a)), int(round(b - a)), *rest] for a, b, *rest in out]
        out = joined(self.spots); sides = []
        for a, b, h in sorted(self.sides):
            if sides and sides[-1][2] == h and a - sides[-1][1] < 1: sides[-1][1] = b
            else: sides.append([a, b, h])
        return ([[a, d, int(t == LAMP), *way] for a, d, t, *way in out if t in (UNLIT, LAMP)], [[a, d, *way, int(t == SEEN)] for a, d, t, *way in out if t in (NONE, SEEN)],
                [[int(round(a)), int(round(b)), h] for a, b, h in sides], [x[:2] for x in joined(self.under)])
