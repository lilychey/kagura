"""神楽坂マップの地形データ（map-data.js）を作るスクリプト。

道路の線は OpenStreetMap 由来の座標（前バージョンから引き継いだもの）。
平面座標 -> 神楽坂通りが斜めに走る向きに回転 -> (u, v) 座標にして出力する。
建物は道路・水・寺社の場所を避けて自動で並べる（実在の建物ではない）。
"""
import json, math, random, re, os

HERE = os.path.dirname(os.path.abspath(__file__))
src = json.load(open(os.path.join(HERE, 'source_geo.json'), encoding='utf-8'))
PK = 66560
PC = math.cos(35.7015 * math.pi / 180)

def plan(lat, lon):
    return ((lon - 139.73) * PC * PK, (35.7062 - lat) * PK)

UE = plan(*src['spots_ll']['ue'][:2])
DORI = plan(*src['spots_ll']['dori'][:2])
d = (DORI[0] - UE[0], DORI[1] - UE[1]); L = math.hypot(*d)
E1 = (d[0] / L, d[1] / L); E2 = (-E1[1], E1[0])
S = 110 / L  # 坂上〜坂下 を u=0..110 にする

def uv(p):
    x, y = p[0] - UE[0], p[1] - UE[1]
    return (round((x * E1[0] + y * E1[1]) * S, 2), round((x * E2[0] + y * E2[1]) * S, 2))

def segs(path):
    return [[tuple(map(float, q)) for q in re.findall(r'(-?[\d.]+) (-?[\d.]+)', s)] for s in path.split('M')[1:]]

roads = {}
for k in ['major', 'minor', 'kagura']:
    roads[k] = [[uv(p) for p in s] for s in segs(src['bg'][k])]
roads['kagura'].append([uv(DORI), uv(plan(*src['spots_ll']['iidabashi'][:2]))])

# 外堀通り（major 12+13）を南東側にずらして外濠・線路を作る
soto = [uv(p) for p in segs(src['bg']['major'])[13]] + [uv(p) for p in segs(src['bg']['major'])[12]][1:]
def offset_line(line, off):
    out = []
    for i, p in enumerate(line):
        a = line[max(0, i - 1)]; b = line[min(len(line) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy) or 1
        n = (dy / l, -dx / l)  # 進行方向の右
        out.append((round(p[0] + n[0] * off, 2), round(p[1] + n[1] * off, 2)))
    return out
# 向きの確認: 南東 = u が大きい側
test = offset_line(soto, 10)
sign = 1 if sum(t[0] for t in test) > sum(p[0] for p in soto) else -1
# 坂下交差点より南西側だけを堀にする
bridge_i = min(range(len(soto)), key=lambda i: math.dist(soto[i], uv(DORI)))
sw = soto[bridge_i:]
moat_a = offset_line(sw, sign * 6); moat_b = offset_line(sw, sign * 22)
moat = moat_a + moat_b[::-1]
bank = offset_line(sw, sign * 24.5)
rail = offset_line(sw, sign * 29)
ne = soto[:bridge_i + 1]
rail_ne = offset_line(ne, sign * 29)

def dseg(p, a, b):
    ax, ay = b[0] - a[0], b[1] - a[1]; l2 = ax * ax + ay * ay
    t = 0 if l2 == 0 else max(0, min(1, ((p[0] - a[0]) * ax + (p[1] - a[1]) * ay) / l2))
    return math.hypot(p[0] - a[0] - t * ax, p[1] - a[1] - t * ay)
def dline(p, line):
    return min(dseg(p, line[i], line[i + 1]) for i in range(len(line) - 1))
def inside(p, poly):
    c = False; j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]; xj, yj = poly[j]
        if (yi > p[1]) != (yj > p[1]) and p[0] < (xj - xi) * (p[1] - yi) / (yj - yi) + xi: c = not c
        j = i
    return c

spots = {k: uv(plan(v[0], v[1])) for k, v in src['spots_ll'].items()}
# ボート乗り場：坂下から南西へ少し行った堀の上
_mid = offset_line(sw, sign * 14)
def _along(line, dist):
    for i in range(len(line) - 1):
        l = math.dist(line[i], line[i + 1])
        if dist <= l:
            t = dist / l; return (round(line[i][0] + (line[i + 1][0] - line[i][0]) * t, 2), round(line[i][1] + (line[i + 1][1] - line[i][1]) * t, 2))
        dist -= l
    return line[-1]
spots['canal'] = _along(_mid, 14)

# 横丁（細い路地）：OSMの線にない路地を、スポットから大通りへ向けて描く（形は模式的）
alleys = []
for k in ['hyogo', 'kakurenbo', 'shindo', 'kaidan', 'atamiyu', 'katsuno']:
    u0, v0 = spots[k]; sg = 1 if v0 > 0 else -1
    alleys.append([(round(u0, 2), sg * 2.0), (round(u0, 2), round(v0 * .5, 2)), (round(u0 + 2.5, 2), round(v0 * .55, 2)), (round(u0 + 2.5, 2), round(v0 + sg * 3, 2))])
roads['alley'] = alleys
# 名前のある小道・坂（OSM の実際の形）：tools/named_ways.json
NW = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'named_ways.json')))['ways']
named = []
for w in NW:
    pts = [uv(plan(a, b)) for a, b in w['ll']]
    named.append({'ja': w['ja'], 'en': w['en'], 'kind': w['kind'], 'pts': [[round(x, 2), round(y, 2)] for x, y in pts]})
    (roads['minor'] if w['kind'] == 'street' else roads['alley']).append(pts)

# 寺社など、建物を置かない場所（u, v, 半径）
keep_out = [(spots[k], r) for k, r in [('bishamon', 7), ('akagi', 10), ('tsukudo', 9), ('daijingu', 9), ('yarai', 5), ('park', 6), ('atamiyu', 3.5), ('lakagu', 5)]]
width = {'major': 3.4, 'minor': 1.4, 'kagura': 3.0, 'alley': 1.2}

rnd = random.Random(11)
blds = []
step = 5.2
U0, U1, V0, V1 = -185, 225, -115, 95
K, OX, OY = 3.0, 560, 300
VW, VH = 1300, 640
def scr(p): return (OX + (p[0] - p[1]) * K, OY + (p[0] + p[1]) * K * 0.577)
u = U0
while u < U1:
    v = V0
    while v < V1:
        cells = [(u, u + step, v, v + step)]
        r = rnd.random()
        if r < .35: cells = [(u, u + step / 2 - .15, v, v + step), (u + step / 2 + .15, u + step, v, v + step)]
        elif r < .6: cells = [(u, u + step, v, v + step / 2 - .15), (u, u + step, v + step / 2 + .15, v + step)]
        cx, cy = scr((u + step / 2, v + step / 2))
        if not (-30 < cx < VW + 30 and -40 < cy < VH + 60): v += step; continue
        for (a, b, c, e) in cells:
            a += .3; b -= .3; c += .3; e -= .3
            pts = [(a, c), (b, c), (a, e), (b, e), ((a + b) / 2, (c + e) / 2)]
            bad = False
            for k, segl in roads.items():
                for s in segl:
                    if any(dline(p, s) < width[k] + .5 for p in pts): bad = True; break
                if bad: break
            if not bad and (any(inside(p, moat) for p in pts) or any(dline(p, sw) < 33 and dline(p, sw) > 3 and sign * ((p[0] - sw[0][0])) > -999 and dline(p, bank) < 9.5 for p in pts)): bad = True
            if not bad and any(math.dist(p, c0) < rr for p in pts for (c0, rr) in keep_out): bad = True
            if not bad and min(dline(p, rail) for p in pts) < 3.5: bad = True
            if not bad and min(dline(p, rail_ne) for p in pts) < 3.5: bad = True
            if bad: continue
            # 坂沿いは低い町家、離れると高い建物も
            dm = min(dline(((a + b) / 2, (c + e) / 2), s) for s in roads['kagura'])
            if rnd.random() < (0.06 if dm < 14 else 0.1):
                blds.append(['t', round((a + b) / 2, 1), round((c + e) / 2, 1)]); continue
            if rnd.random() < .1: continue  # 空き地・駐車場
            if dm < 12: h = 8 + rnd.random() * 10; pitched = rnd.random() < .6
            elif dm < 40: h = 10 + rnd.random() * 14; pitched = rnd.random() < .35
            else: h = 11 + rnd.random() * (20 if rnd.random() < .85 else 34); pitched = rnd.random() < .2
            blds.append([round(a, 1), round(b, 1), round(c, 1), round(e, 1), round(h), 1 + int(rnd.random() * 5), (1 if rnd.random() < .5 else 2) if pitched else 0])
        v += step
    u += step

def inv(p):
    u, v = p[0] / S, p[1] / S
    x = UE[0] + u * E1[0] + v * E2[0]; y = UE[1] + u * E1[1] + v * E2[1]
    return [round(35.7062 - y / PK, 6), round(139.73 + x / (PC * PK), 6)]
ll = {k: [v[0], v[1]] for k, v in src['spots_ll'].items()}
ll['canal'] = inv(spots['canal'])

# 緯度経度 → (u, v) の一次式  u = a*lat + b*lng + c（ストリートビュー連動用）
def lin(E):
    return [-S * E[1] * PK, S * E[0] * PC * PK,
            S * (E[0] * PC * PK * -139.73 + E[1] * PK * 35.7062 - (UE[0] * E[0] + UE[1] * E[1]))]

# ストリートビューの視点：スポットにいちばん近い車道の上（店内の写真を避ける）と、スポットへの向き
def _near(p, segs):
    best = None
    for sg in segs:
        for a, b in zip(sg, sg[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]; L = dx * dx + dy * dy or 1e-9
            t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
            q = (a[0] + t * dx, a[1] + t * dy); d = (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2
            if best is None or d < best[0]: best = (d, q)
    return best[1]
def _bear(a, b):
    p1, p2, dl = math.radians(a[0]), math.radians(b[0]), math.radians(b[1] - a[1])
    return round((math.degrees(math.atan2(math.sin(dl) * math.cos(p2), math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl))) + 360) % 360)
drive = roads['major'] + roads['minor'] + roads['kagura']
sv = {}
for k, p in spots.items():
    q = inv(_near(p, drive))
    far = math.hypot((q[0] - ll[k][0]) * 111000, (q[1] - ll[k][1]) * 90400) > 50
    sv[k] = [ll[k][0], ll[k][1], None] if far else [q[0], q[1], _bear(q, ll[k])]  # 車道から遠い路地や境内はその場所のまま

data = {
    'll': ll,
    'sv': sv,
    'named': named,
    'geo': {'u': lin(E1), 'v': lin(E2)},
    'roads': roads, 'moat': moat, 'bank': bank, 'rail': rail, 'rail_ne': rail_ne,
    'spots': spots, 'blds': blds, 'view': {'K': K, 'OX': OX, 'OY': OY, 'W': VW, 'H': VH},
}
out = os.path.join(HERE, '..', 'map-data.js')
with open(out, 'w', encoding='utf-8') as f:
    f.write('// tools/build_map.py で自動生成。手で編集しないでください。\n')
    f.write('window.MAPDATA=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')
print('buildings', len(blds), 'bytes', os.path.getsize(out))
print({k: v for k, v in spots.items()})
