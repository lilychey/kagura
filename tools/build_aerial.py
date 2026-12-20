"""国土地理院の航空写真タイルを集めて1枚にし、地図（斜め見下ろし）に重ねるための変換を aerial.js に書き出す。
出典：国土地理院（地理院タイル「全国最新写真（シームレス）」）
使い方: python3 tools/build_aerial.py
"""
import io, json, math, os, time, urllib.request
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = None
with open(os.path.join(ROOT, 'map-data.js')) as f:
    txt = f.read()
D = json.loads(txt[txt.index('{'):txt.rindex('}') + 1])
G = D['geo']; K = D['view']['K']; OX = D['view']['OX']; OY = D['view']['OY']
det = G['u'][0] * G['v'][1] - G['u'][1] * G['v'][0]

def toLL(u, v):
    a, b = u - G['u'][2], v - G['v'][2]
    return ((a * G['v'][1] - b * G['u'][1]) / det, (G['u'][0] * b - G['v'][0] * a) / det)

def screen(lat, lng):
    u = G['u'][0] * lat + G['u'][1] * lng + G['u'][2]
    v = G['v'][0] * lat + G['v'][1] * lng + G['v'][2]
    return (OX + (u - v) * K, OY + (u + v) * K * 0.577)

def tile_xy(lat, lng, z):
    n = 2 ** z
    return ((lng + 180) / 360 * n,
            (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n)

def tile_ll(x, y, z):
    n = 2 ** z
    return (math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n)))), x / n * 360 - 180)

def fetch(z, x, y):
    url = f'https://cyberjapandata.gsi.go.jp/xyz/seamlessphoto/{z}/{x}/{y}.jpg'
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'kagurazaka-map-builder'})
            return Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=30).read())).convert('RGB')
        except Exception as e:
            print('retry', url, e); time.sleep(3)
    return Image.new('RGB', (256, 256), (120, 120, 115))

def build(name, u0, u1, v0, v1, z, q):
    lls = [toLL(u, v) for u in (u0, u1) for v in (v0, v1)]
    xs, ys = zip(*[tile_xy(a, b, z) for a, b in lls])
    tx0, tx1, ty0, ty1 = int(min(xs)), int(max(xs)), int(min(ys)), int(max(ys))
    img = Image.new('RGB', ((tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256))
    for x in range(tx0, tx1 + 1):
        for y in range(ty0, ty1 + 1):
            img.paste(fetch(z, x, y), ((x - tx0) * 256, (y - ty0) * 256)); time.sleep(0.15)
    w, h = img.size
    os.makedirs(os.path.join(ROOT, 'aerial'), exist_ok=True)
    img.save(os.path.join(ROOT, 'aerial', name + '.jpg'), quality=q, optimize=True, progressive=True)
    p0 = screen(*tile_ll(tx0, ty0, z)); px = screen(*tile_ll(tx0 + w / 256, ty0, z)); py = screen(*tile_ll(tx0, ty0 + h / 256, z))
    m = [(px[0] - p0[0]) / w, (px[1] - p0[1]) / w, (py[0] - p0[0]) / h, (py[1] - p0[1]) / h, p0[0], p0[1]]
    print(name, w, h, os.path.getsize(os.path.join(ROOT, 'aerial', name + '.jpg')))
    return {'file': f'aerial/{name}.jpg', 'w': w, 'h': h, 'm': [round(c, 6) for c in m]}

layers = [build('wide', -205, 245, -135, 205, 17, 72), build('core', -95, 140, -70, 75, 18, 74)]
with open(os.path.join(ROOT, 'aerial.js'), 'w') as f:
    f.write('// 自動生成（tools/build_aerial.py）。航空写真：出典 国土地理院\nwindow.AERIAL=' + json.dumps({'layers': layers, 'credit': '航空写真: 国土地理院'}, ensure_ascii=False) + ';\n')
