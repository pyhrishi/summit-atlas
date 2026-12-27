"""Build real trail data for every trek (runs in GitHub Actions).

For each trek it writes data/trails/<slug>.json and data/trails/<slug>.webp:
  * OSM path network, huts, villages, passes, water, checkpoints  (Overpass API)
  * real route: itinerary stops matched to OSM names, then routed along the path network
  * DEM heightmap (AWS Terrain Tiles, terrarium encoding) cropped to the trek, for the offline map
  * elevation profile, per-day distance / climb from the DEM
  * nearby hospitals, clinics, helipads and airstrips
Also writes data/peakmeta.json (first ascents from Wikidata).
Resumable: treks that already have a JSON are skipped unless FORCE=1.
"""
import json, math, re, os, io, sys, time, heapq, difflib, unicodedata, subprocess, urllib.request, urllib.parse
from PIL import Image
import numpy as np
from shrink_dem import encode

UA = {'User-Agent': 'SummitAtlas/1.0 (https://github.com/pyhrishi/summit-atlas)'}
OVER = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter',
        'https://maps.mail.ru/osm/tools/overpass/api/interpreter']
OUT = 'data/trails'
os.makedirs(OUT, exist_ok=True)
ONLY = [s for s in os.environ.get('ONLY', '').split(',') if s]
FORCE = os.environ.get('FORCE') == '1'


def log(*a):
    print(*a, flush=True)


def slug(n):
    n = unicodedata.normalize('NFKD', n).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', n.lower()).strip('-')


def http(url, data=None, tries=4, timeout=240):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:
            log('   http fail', k, url[:80], e)
            time.sleep(8 * (k + 1))
    raise RuntimeError('http failed ' + url[:80])


def overpass(q):
    body = urllib.parse.urlencode({'data': q}).encode()
    last = None
    for rnd in range(3):
        for ep in OVER:
            try:
                req = urllib.request.Request(ep, data=body, headers=UA)
                with urllib.request.urlopen(req, timeout=200) as r:
                    j = json.loads(r.read())
                    if j.get('remark') and 'error' in j['remark'].lower():
                        raise RuntimeError(j['remark'][:200])
                    return j
            except Exception as e:
                last = e
                log('   overpass fail', ep.split('/')[2], str(e)[:120])
                time.sleep(8)
        time.sleep(20 * (rnd + 1))
    raise RuntimeError('overpass failed: %s' % last)


def hav(a, b):
    r = math.pi / 180
    dl, dn = (b[0] - a[0]) * r, (b[1] - a[1]) * r
    h = math.sin(dl / 2) ** 2 + math.cos(a[0] * r) * math.cos(b[0] * r) * math.sin(dn / 2) ** 2
    return 12742 * math.asin(min(1, math.sqrt(h)))


def rdp(pts, eps):
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    st = [(0, len(pts) - 1)]
    while st:
        a, b = st.pop()
        ax, ay = pts[a][1], pts[a][0]
        bx, by = pts[b][1], pts[b][0]
        dx, dy = bx - ax, by - ay
        L = dx * dx + dy * dy
        best, bi = -1, -1
        for i in range(a + 1, b):
            px, py = pts[i][1], pts[i][0]
            if L == 0:
                d = math.hypot(px - ax, py - ay)
            else:
                t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
                d = math.hypot(px - ax - t * dx, py - ay - t * dy)
            if d > best:
                best, bi = d, i
        if best > eps:
            keep[bi] = True
            st += [(a, bi), (bi, b)]
    return [p for p, k in zip(pts, keep) if k]


def r4(p):
    return [round(p[0], 4), round(p[1], 4)]


def r5(p):
    return [round(p[0], 5), round(p[1], 5)]


def norm(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r"[^a-z ]", ' ', s)
    s = re.sub(r'\b(village|the|lodge|guest ?house|hotel|camp ?site|campsite|camp|hut|bhanjyang|phedi|bazaar|bazar|gaon|khola)\b', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


# ---------------- DEM (AWS Terrain Tiles, terrarium) ----------------
TILE = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'


def merc(lat, lon, z):
    n = 256 * 2 ** z
    x = (lon + 180) / 360 * n
    s = math.sin(lat * math.pi / 180)
    y = (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n
    return x, y


def unmerc_lat(y, z):
    n = 256 * 2 ** z
    return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))


def tile(z, x, y):
    d = os.environ.get('TILE_CACHE')
    f = d and f'{d}/{z}-{x}-{y}.png'
    if f and os.path.exists(f):
        return open(f, 'rb').read()
    raw = http(TILE.format(z=z, x=x, y=y), timeout=60)
    if f:
        os.makedirs(d, exist_ok=True)
        with open(f'{f}.{os.getpid()}', 'wb') as o:
            o.write(raw)
        os.replace(f'{f}.{os.getpid()}', f)
    return raw


class DEM:
    def __init__(self, s, w, n, e):
        z = 12
        while z > 8:
            x0, y0 = merc(n, w, z)
            x1, y1 = merc(s, e, z)
            if (x1 - x0) <= 1800 and (y1 - y0) <= 1800:
                break
            z -= 1
        self.z = z
        x0, y0 = merc(n, w, z)
        x1, y1 = merc(s, e, z)
        tx0, ty0, tx1, ty1 = int(x0 // 256), int(y0 // 256), int(x1 // 256), int(y1 // 256)
        W, H = (tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256
        arr = np.zeros((H, W), dtype=np.float32)
        for tx in range(tx0, tx1 + 1):
            for ty in range(ty0, ty1 + 1):
                raw = tile(z, tx, ty)
                im = np.asarray(Image.open(io.BytesIO(raw)).convert('RGB'), dtype=np.float32)
                h = im[:, :, 0] * 256 + im[:, :, 1] + im[:, :, 2] / 256 - 32768
                arr[(ty - ty0) * 256:(ty - ty0 + 1) * 256, (tx - tx0) * 256:(tx - tx0 + 1) * 256] = h
        self.arr, self.ox, self.oy = arr, tx0 * 256, ty0 * 256
        self.crop = (int(x0 - self.ox), int(y0 - self.oy), int(math.ceil(x1 - self.ox)), int(math.ceil(y1 - self.oy)))

    def at(self, lat, lon):
        x, y = merc(lat, lon, self.z)
        x -= self.ox
        y -= self.oy
        H, W = self.arr.shape
        i, j = int(min(W - 2, max(0, math.floor(x)))), int(min(H - 2, max(0, math.floor(y))))
        u, v = min(1, max(0, x - i)), min(1, max(0, y - j))
        a = self.arr
        return float(a[j, i] * (1 - u) * (1 - v) + a[j, i + 1] * u * (1 - v) + a[j + 1, i] * (1 - u) * v + a[j + 1, i + 1] * u * v)

    def save(self, path, maxside=720):
        cx0, cy0, cx1, cy1 = self.crop
        sub = self.arr[cy0:cy1, cx0:cx1]
        h, w = sub.shape
        sc = min(1, maxside / max(w, h))
        W, H = max(2, round(w * sc)), max(2, round(h * sc))
        im = Image.fromarray(sub, mode='F').resize((W, H), Image.BILINEAR)
        # whole metres only: the fraction is noise, and leaving it out makes the file a third of the size
        with open(path, 'wb') as f:
            f.write(encode(np.asarray(im, dtype=np.float64)))
        # exact lat/lon of the crop edges (mercator-aligned)
        n = unmerc_lat(self.oy + cy0, self.z)
        s = unmerc_lat(self.oy + cy1, self.z)
        w_ = (self.ox + cx0) / (256 * 2 ** self.z) * 360 - 180
        e_ = (self.ox + cx1) / (256 * 2 ** self.z) * 360 - 180
        return {'w': W, 'h': H, 'b': [round(s, 6), round(w_, 6), round(n, 6), round(e_, 6)]}


# ---------------- routing graph ----------------
class Graph:
    def __init__(self, ways, nodes):
        self.co = nodes
        self.adj = {}
        for w in ways:
            hw = w['tags'].get('highway', '')
            f = 1.0 if hw in ('path', 'footway', 'track', 'bridleway', 'steps') else 1.2
            nd = w['nodes']
            for a, b in zip(nd, nd[1:]):
                if a in nodes and b in nodes:
                    d = hav(nodes[a], nodes[b]) * f
                    self.adj.setdefault(a, []).append((b, d))
                    self.adj.setdefault(b, []).append((a, d))
        self.grid = {}
        for i in self.adj:
            la, lo = nodes[i]
            self.grid.setdefault((int(la * 50), int(lo * 50)), []).append(i)

    def snap(self, p, maxkm=2.5):
        best, bd = None, maxkm
        gy, gx = int(p[0] * 50), int(p[1] * 50)
        for r in range(0, 7):
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    if max(abs(dy), abs(dx)) != r:
                        continue
                    for i in self.grid.get((gy + dy, gx + dx), []):
                        d = hav(p, self.co[i])
                        if d < bd:
                            best, bd = i, d
            if best is not None and r >= 1:
                break
        return best

    def route(self, a, b, cap):
        if a == b:
            return [a]
        dist, prev = {a: 0}, {}
        tgt = self.co[b]
        pq = [(hav(self.co[a], tgt), 0, a)]
        while pq:
            f, d, u = heapq.heappop(pq)
            if u == b:
                break
            if d > dist.get(u, 1e18) or d > cap:
                continue
            for v, w in self.adj.get(u, ()):
                nd = d + w
                if nd < dist.get(v, 1e18):
                    dist[v] = nd
                    prev[v] = u
                    heapq.heappush(pq, (nd + hav(self.co[v], tgt) * .999, nd, v))
        if b not in prev:
            return None
        out = [b]
        while out[-1] != a:
            out.append(prev[out[-1]])
        return out[::-1]


STOP_WORDS = r'\b(fly|flight|walk|trek|drive|hike|hiking|down|up|descend|ascend|rest day|rest|sunrise|over|cross|crossing|via|visit|day|explore|return|back|jeep|bus|camp|base|to|from|and|then|optional|acclimatisation|acclimatization|side trip|loop|lake|tal|lakes|pass|la|top|summit)\b'


def phrases(stage):
    parts = re.split(r',|→|->|\band\b|\bto\b|\bvia\b|;|:|\(|\)| – | - |/|\bthen\b|\bover\b|\bdown\b|\bacross\b', stage)
    out = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        out.append(p)
        q = re.sub(STOP_WORDS, ' ', p, flags=re.I).strip()
        if q and q != p:
            out.append(q)
    return out


def match_stage(stage, pois, prev, maxkm=22, alt=None):
    best, bs = None, 0
    ph = phrases(stage)
    for idx, p in enumerate(ph):
        n = norm(p)
        if len(n) < 3:
            continue
        for po in pois:
            for nm in po['_nn']:
                if not nm:
                    continue
                if n == nm:
                    s = 1.0
                elif len(n) >= 5 and (n in nm.split() or nm in n.split() or (nm.startswith(n) and len(n) > 5)):
                    s = .9
                else:
                    s = difflib.SequenceMatcher(None, n, nm).ratio()
                if s < .82:
                    continue
                s += .02 * idx / max(1, len(ph))  # later phrases = where you sleep
                s += {'place': .06, 'hut': .03, 'camp': .04, 'lake': .02, 'pass': .01}.get(po['t'], 0)
                if prev and hav(prev, (po['lat'], po['lon'])) > maxkm:
                    continue
                if alt and '_h' in po and abs(po['_h'] - alt) > max(380, alt * .11):
                    continue
                if s > bs:
                    best, bs = po, s
    return best


def updown(seq, hyst=12):
    up = dn = 0.0
    ref = seq[0] if seq else 0
    for h in seq[1:]:
        if h - ref >= hyst:
            up += h - ref
            ref = h
        elif ref - h >= hyst:
            dn += ref - h
            ref = h
    return up, dn


def classify(tags):
    if tags.get('mountain_pass') == 'yes' or tags.get('natural') == 'saddle':
        return 'pass'
    t = tags.get('tourism', '')
    if t in ('alpine_hut', 'wilderness_hut', 'guest_house', 'hostel', 'hotel'):
        return 'hut'
    if t == 'camp_site':
        return 'camp'
    if t == 'viewpoint':
        return 'view'
    a = tags.get('amenity', '')
    if a == 'shelter':
        return 'hut'
    if a == 'drinking_water' or tags.get('natural') == 'spring':
        return 'water'
    if a in ('restaurant', 'cafe'):
        return 'food'
    if tags.get('natural') == 'peak':
        return 'peak'
    if tags.get('natural') == 'water':
        return 'lake'
    if tags.get('place'):
        return 'place'
    if tags.get('barrier') == 'checkpoint' or tags.get('military') == 'checkpoint':
        return 'check'
    if tags.get('aeroway') in ('aerodrome', 'helipad'):
        return 'air'
    return 'other'


def build(t, IT):
    name = t['n']
    sl = slug(name)
    pts = [tuple(p) for p in t['pts']]
    pad = t.get('pad', .09)  # short hikes use a tighter frame, which keeps their offline map small
    s = min(p[0] for p in pts) - pad
    n = max(p[0] for p in pts) + pad
    w = min(p[1] for p in pts) - pad
    e = max(p[1] for p in pts) + pad
    huge = (n - s) > 1.3 or (e - w) > 1.6
    if huge:
        cy, cx = (n + s) / 2, (e + w) / 2
        log('   huge trek: features only around the line, no DEM')
    bb = f'{s:.4f},{w:.4f},{n:.4f},{e:.4f}'
    res = {'n': name, 'slug': sl, 'bbox': [round(s, 4), round(w, 4), round(n, 4), round(e, 4)], 'src': 'OpenStreetMap contributors; AWS Terrain Tiles', 'at': time.strftime('%Y-%m-%d')}

    # 1) network + named features
    hw = '^(path|footway|track|bridleway|steps|unclassified|tertiary|secondary|primary|trunk|residential|service|living_street|pedestrian|road)$'
    if huge:
        q = f'[out:json][timeout:240];('
        for p in pts:
            q += f'node["place"~"^(village|town|hamlet)$"](around:15000,{p[0]},{p[1]});node["mountain_pass"="yes"](around:15000,{p[0]},{p[1]});'
        q += ');out tags;'
        j = overpass(q)
        ways, nodes = [], {}
        feats = j['elements']
    else:
        q = f'''[out:json][timeout:240][maxsize:400000000];
way["highway"~"{hw}"]({bb})->.h;
.h out body;
.h >;
out skel qt;
(
 node["mountain_pass"="yes"]({bb});
 node["natural"~"^(saddle|peak|spring)$"]["name"]({bb});
 node["tourism"~"^(alpine_hut|wilderness_hut|camp_site|guest_house|hostel|hotel|viewpoint)$"]({bb});
 way["tourism"~"^(alpine_hut|wilderness_hut|camp_site|guest_house|hostel|hotel)$"]({bb});
 node["amenity"~"^(shelter|drinking_water)$"]({bb});
 node["place"~"^(village|hamlet|locality|isolated_dwelling|town)$"]({bb});
 nwr["natural"="water"]["name"]({bb});
 node["barrier"="checkpoint"]({bb});
 node["aeroway"~"^(aerodrome|helipad)$"]({bb});
 way["aeroway"="aerodrome"]({bb});
);
out center tags;'''
        j = overpass(q)
        nodes, ways, feats = {}, [], []
        for el in j['elements']:
            if el['type'] == 'node' and 'tags' not in el and 'lat' in el:
                nodes[el['id']] = (el['lat'], el['lon'])
            elif el['type'] == 'way' and el.get('tags', {}).get('highway') and 'nodes' in el:
                ways.append(el)
            elif el.get('tags'):
                feats.append(el)
        # nodes with tags that are also part of ways
        for el in j['elements']:
            if el['type'] == 'node' and 'lat' in el:
                nodes.setdefault(el['id'], (el['lat'], el['lon']))
    log(f'   {len(ways)} ways, {len(nodes)} nodes, {len(feats)} features')

    pois, seen = [], set()
    for el in feats:
        tg = el.get('tags', {})
        nm = tg.get('name:en') or tg.get('name')
        lat = el.get('lat') or (el.get('center') or {}).get('lat')
        lon = el.get('lon') or (el.get('center') or {}).get('lon')
        if lat is None:
            continue
        k = classify(tg)
        if k in ('other',):
            continue
        if not nm and k not in ('water', 'pass', 'hut', 'camp', 'check', 'air'):
            continue
        key = (k, nm, round(lat, 3), round(lon, 3))
        if key in seen:
            continue
        seen.add(key)
        ele = tg.get('ele')
        try:
            ele = round(float(re.sub(r'[^0-9.]', '', ele))) if ele else None
        except Exception:
            ele = None
        names = {tg.get(x) for x in ('name', 'name:en', 'alt_name', 'old_name', 'official_name', 'int_name') if tg.get(x)}
        po = {'n': nm or '', 't': k, 'lat': round(lat, 5), 'lon': round(lon, 5)}
        if ele:
            po['ele'] = ele
        if tg.get('place'):
            po['pl'] = tg['place']
        po['_nn'] = [norm(x) for nx in names for x in re.split(r';', nx)]
        pois.append(po)

    G = Graph(ways, nodes) if ways else None
    dem = None
    if not huge:
        try:
            dem = DEM(s, w, n, e)
            res['dem'] = dem.save(f'{OUT}/{sl}.webp')
        except Exception as ex:
            log('   DEM failed', ex)
            dem = None
    if dem:
        for po in pois:
            try:
                po['_h'] = dem.at(po['lat'], po['lon'])
            except Exception:
                pass

    # 2) waypoints from the itinerary
    it = IT.get(name)
    wps = [{'n': 'Trailhead', 'lat': pts[0][0], 'lon': pts[0][1], 'day': 0, 'k': 'start', 'm': 0}]
    prev = pts[0]
    if it:
        for d, st in enumerate(it, 1):
            sleep = st[1]
            if re.match(r'\s*rest', st[0], re.I) and wps:
                p = wps[-1]
                wps.append({'n': p['n'], 'lat': p['lat'], 'lon': p['lon'], 'day': d, 'k': 'rest', 'sleep': sleep, 'm': p.get('m', 0), 'st': st[0]})
                continue
            po = match_stage(st[0], pois, prev, alt=sleep)
            if po:
                wps.append({'n': po['n'], 'lat': po['lat'], 'lon': po['lon'], 'day': d, 'k': po['t'], 'sleep': sleep, 'm': 1, 'st': st[0]})
                prev = (po['lat'], po['lon'])
            else:
                wps.append({'n': st[0], 'lat': None, 'lon': None, 'day': d, 'k': 'stop', 'sleep': sleep, 'm': 0, 'st': st[0]})
        # unmatched stops: interpolate along the rough line by day fraction
        for i, wp in enumerate(wps):
            if wp['lat'] is None:
                a = next((x for x in reversed(wps[:i]) if x['lat'] is not None), wps[0])
                b = next((x for x in wps[i + 1:] if x['lat'] is not None), None)
                if b:
                    ia, ib = wps.index(a), wps.index(b)
                    f = (i - ia) / (ib - ia)
                    wp['lat'], wp['lon'] = a['lat'] + (b['lat'] - a['lat']) * f, a['lon'] + (b['lon'] - a['lon']) * f
                else:
                    f = i / len(wps)
                    k = min(len(pts) - 1, int(f * (len(pts) - 1) + .5))
                    wp['lat'], wp['lon'] = pts[k]
                wp['lat'], wp['lon'] = round(wp['lat'], 5), round(wp['lon'], 5)
        anchors = [(w_['lat'], w_['lon']) for w_ in wps]
    else:
        anchors = pts
        for i, p in enumerate(pts[1:], 1):
            near = min(pois, key=lambda po: hav(p, (po['lat'], po['lon'])), default=None) if pois else None
            nm = near['n'] if near and hav(p, (near['lat'], near['lon'])) < 2 and near['n'] else f'Point {i}'
            wps.append({'n': nm, 'lat': p[0], 'lon': p[1], 'day': None, 'k': near['t'] if near and nm != f'Point {i}' else 'stop', 'm': 0})
    res['matched'] = sum(1 for x in wps if x.get('m') == 1)

    # 3) route along the network
    route, legs = [], []
    routed = 0
    for a, b in zip(anchors, anchors[1:]):
        seg = None
        if G and hav(a, b) > .05:
            na, nb = G.snap(a), G.snap(b)
            if na and nb:
                ids = G.route(na, nb, cap=hav(a, b) * 3.5 + 6)
                if ids:
                    seg = [a] + [G.co[i] for i in ids] + [b]
                    routed += 1
        if seg is None:
            seg = [a, b]
        if route and route[-1] == seg[0]:
            seg = seg[1:]
        legs.append(len(route) + len(seg) - 1 if seg else len(route) - 1)
        route += seg
    res['routed'] = f'{routed}/{max(0, len(anchors) - 1)}'
    if len(route) < 2:
        route = list(anchors)

    # 4) profile, day stats
    # resample route every ~100 m
    dense, cum = [route[0]], [0.0]
    for a, b in zip(route, route[1:]):
        d = hav(a, b)
        k = max(1, int(d / .1))
        for i in range(1, k + 1):
            f = i / k
            dense.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
            cum.append(cum[-1] + d / k)
    ele = [dem.at(*p) for p in dense] if dem else []
    if ele:
        sm = [sum(ele[max(0, i - 3):i + 4]) / len(ele[max(0, i - 3):i + 4]) for i in range(len(ele))]
        gain, loss = updown(sm)
        step = max(1, len(dense) // 400)
        res['prof'] = [[round(cum[i], 2), round(sm[i])] for i in range(0, len(dense), step)] + [[round(cum[-1], 2), round(sm[-1])]]
        res['gain'], res['loss'] = round(gain), round(loss)
        res['hi'] = round(max(sm))
        for wp in wps:
            wp['ele'] = round(dem.at(wp['lat'], wp['lon']))
        for po in pois:
            if 'ele' not in po:
                try:
                    po['ele'] = round(dem.at(po['lat'], po['lon']))
                except Exception:
                    pass
    res['km'] = round(cum[-1], 1)
    # waypoint distance along route
    j0 = 0
    for wp in wps:
        best, bi = 1e9, j0
        for jj in range(j0, len(dense)):
            d = hav((wp['lat'], wp['lon']), dense[jj])
            if d < best:
                best, bi = d, jj
            if best < .05 and jj > bi + 60:
                break
        wp['km'] = round(cum[bi], 2)
        wp['_i'] = bi
        j0 = bi
    if ele and it:
        days = []
        for a, b in zip(wps, wps[1:]):
            i0, i1 = a['_i'], b['_i']
            seg = sm[i0:i1 + 1] if i1 > i0 else [sm[i0]]
            u_, d_ = updown(seg)
            days.append({'d': b['day'], 'km': round(cum[i1] - cum[i0], 1), 'up': round(u_), 'dn': round(d_), 'hi': round(max(seg))})
        res['days'] = days
    for wp in wps:
        wp.pop('_i', None)
    res['wps'] = wps
    res['route'] = [r5(p) for p in rdp([list(p) for p in route], .00006)]

    # 5) map layers (kept to a corridor around the route)
    RG = {}
    for p in dense[::4]:
        RG.setdefault((int(p[0] * 40), int(p[1] * 40)), []).append(p)

    def nearR(line, km):
        for q in line[::max(1, len(line) // 12)] + [line[-1]]:
            gy, gx = int(q[0] * 40), int(q[1] * 40)
            for dy in (-2, -1, 0, 1, 2):
                for dx in (-2, -1, 0, 1, 2):
                    for p in RG.get((gy + dy, gx + dx), ()):
                        if hav(p, q) < km:
                            return True
        return False
    if not huge:
        paths = {'p': [], 't': [], 'r': []}
        cor = t.get('near') or 2.5  # km either side of the route
        for wy in ways:
            hw_ = wy['tags'].get('highway')
            c = 'p' if hw_ in ('path', 'footway', 'bridleway', 'steps') else 't' if hw_ == 'track' else 'r'
            line = [nodes[i] for i in wy['nodes'] if i in nodes]
            if len(line) > 1 and nearR(line, cor if c == 'p' else cor * .6):
                paths[c].append([r4(p) for p in rdp([list(p) for p in line], .00008)])
        res['paths'] = paths
        q = f'''[out:json][timeout:240][maxsize:300000000];
(way["natural"="glacier"]({bb});relation["natural"="glacier"]({bb});way["natural"="water"]({bb});relation["natural"="water"]({bb});way["waterway"~"^(river|stream)$"]({bb}););
out geom qt;'''
        try:
            j = overpass(q)
            gl, wa, rv = [], [], []
            for el in j['elements']:
                tg = el.get('tags', {})
                geoms = []
                if el['type'] == 'way' and 'geometry' in el:
                    geoms = [[(g['lat'], g['lon']) for g in el['geometry']]]
                elif el['type'] == 'relation':
                    for m in el.get('members', []):
                        if m.get('role') in ('outer', '') and 'geometry' in m:
                            geoms.append([(g['lat'], g['lon']) for g in m['geometry']])
                for g in geoms:
                    if len(g) < 2:
                        continue
                    if not nearR(g, 6 if tg.get('natural') == 'glacier' else min(4, cor * 1.7)):
                        continue
                    g = [r4(p) for p in rdp([list(p) for p in g], .0001)]
                    if tg.get('waterway'):
                        rv.append(g)
                    elif tg.get('natural') == 'glacier':
                        gl.append(g)
                    else:
                        wa.append(g)
            res['glacier'], res['water'], res['river'] = gl, wa, rv
        except Exception as ex:
            log('   layers failed', ex)

    # 6) medical + evacuation within ~60 km
    S, W_, N, E = s - .5, w - .55, n + .5, e + .55
    q = f'''[out:json][timeout:180];
(nwr["amenity"~"^(hospital|clinic|doctors)$"]({S},{W_},{N},{E});nwr["healthcare"~"^(hospital|clinic)$"]({S},{W_},{N},{E});nwr["aeroway"~"^(helipad|heliport|aerodrome)$"]({S},{W_},{N},{E}););
out center tags;'''
    med = []
    try:
        j = overpass(q)
        mid = pts[len(pts) // 2]
        for el in j['elements']:
            tg = el.get('tags', {})
            lat = el.get('lat') or (el.get('center') or {}).get('lat')
            lon = el.get('lon') or (el.get('center') or {}).get('lon')
            if lat is None:
                continue
            k = 'heli' if tg.get('aeroway') in ('helipad', 'heliport') else 'air' if tg.get('aeroway') == 'aerodrome' else 'hosp' if 'hospital' in (tg.get('amenity', '') + tg.get('healthcare', '')) else 'clinic'
            d = min(hav((lat, lon), p) for p in dense[::10] or dense)
            med.append({'n': tg.get('name:en') or tg.get('name') or {'heli': 'Helipad', 'air': 'Airstrip', 'hosp': 'Hospital', 'clinic': 'Health post'}[k], 't': k, 'lat': round(lat, 5), 'lon': round(lon, 5), 'km': round(d, 1), 'ph': tg.get('phone') or tg.get('contact:phone') or ''})
        med.sort(key=lambda m: m['km'])
        out, cnt = [], {}
        for m in med:
            if cnt.get(m['t'], 0) < 6:
                out.append(m)
                cnt[m['t']] = cnt.get(m['t'], 0) + 1
        res['med'] = out
    except Exception as ex:
        log('   medical failed', ex)

    for po in pois:
        po.pop('_nn', None)
        po.pop('_h', None)
    # keep the useful POIs only (not every hamlet in a big bbox)
    near = lambda po: min(hav((po['lat'], po['lon']), p) for p in dense[::5] or dense)
    keep = []
    for po in pois:
        try:
            dd = near(po)
        except Exception:
            continue
        lim = 1.5 if po['t'] in ('water', 'food') else 4 if po['t'] in ('place', 'hut', 'camp', 'check', 'view') else 8
        if dd <= lim:
            po['d'] = round(dd, 2)
            keep.append(po)
    res['pois'] = keep[:400]
    json.dump(res, open(f'{OUT}/{sl}.json', 'w'), separators=(',', ':'), ensure_ascii=False)
    return {'n': name, 'km': res['km'], 'gain': res.get('gain'), 'matched': res['matched'], 'stops': len(wps) - 1, 'routed': res['routed'], 'dem': bool(dem), 'pois': len(keep), 'med': len(res.get('med', []))}


def peakmeta(D):
    qs = [p['q'] for p in D['peaks'] if p.get('q')]
    out = {}
    if os.path.exists('data/peakmeta.json'):
        out = json.load(open('data/peakmeta.json'))
    for i in range(0, len(qs), 150):
        vals = ' '.join('wd:' + q for q in qs[i:i + 150])
        sparql = f'''SELECT ?q ?date ?who ?whoLabel ?range ?rangeLabel ?iso WHERE {{
 VALUES ?q {{ {vals} }}
 OPTIONAL {{ ?q p:P793 ?s. ?s ps:P793 wd:Q1194369. OPTIONAL {{ ?s pq:P585 ?date }} OPTIONAL {{ ?s pq:P710 ?who }} }}
 OPTIONAL {{ ?q wdt:P4552 ?range }}
 OPTIONAL {{ ?q wdt:P2659 ?iso }}
 SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }}'''
        try:
            raw = http('https://query.wikidata.org/sparql?format=json&query=' + urllib.parse.quote(sparql), timeout=120)
            for b in json.loads(raw)['results']['bindings']:
                q = b['q']['value'].rsplit('/', 1)[1]
                o = out.setdefault(q, {})
                if 'date' in b:
                    o['fa'] = b['date']['value'][:10]
                if 'whoLabel' in b and not re.match(r'^Q\d+$', b['whoLabel']['value']):
                    o.setdefault('by', [])
                    if b['whoLabel']['value'] not in o['by']:
                        o['by'].append(b['whoLabel']['value'])
                if 'rangeLabel' in b and not re.match(r'^Q\d+$', b['rangeLabel']['value']):
                    o['rg'] = b['rangeLabel']['value']
                if 'iso' in b:
                    try:
                        o['iso'] = round(float(b['iso']['value']), 1)
                    except Exception:
                        pass
            log('peakmeta batch', i, len(out))
        except Exception as ex:
            log('peakmeta failed', ex)
        time.sleep(3)
    json.dump(out, open('data/peakmeta.json', 'w'), separators=(',', ':'), ensure_ascii=False)


def commit(msg):
    subprocess.run(['git', 'add'] + [p for p in ('data/trails', 'data/peakmeta.json') if os.path.exists(p)], check=False)
    r = subprocess.run(['git', 'commit', '-m', msg], capture_output=True, text=True)
    if r.returncode == 0:
        for k in range(4):
            if subprocess.run(['git', 'pull', '--rebase', '-q']).returncode == 0 and subprocess.run(['git', 'push', '-q']).returncode == 0:
                break
            time.sleep(10)


def main():
    D = json.load(open('data/summits-data.json'))
    IT = json.load(open('data/itineraries.json'))
    if os.environ.get('PEAKMETA', '0') == '1':
        peakmeta(D)
        commit('Peak metadata from Wikidata')
        return
    treks = D['treks']
    if ONLY:
        treks = [t for t in treks if slug(t['n']) in ONLY or t['n'] in ONLY]
    # itinerary treks first
    treks.sort(key=lambda t: (t['n'] not in IT, t['n']))
    SH, NS = int(os.environ.get('SHARD', '0')), int(os.environ.get('SHARDS', '1'))
    treks = [t for i, t in enumerate(treks) if i % NS == SH]
    log('shard', SH, 'of', NS, '->', len(treks), 'treks')
    done = 0
    for t in treks:
        sl = slug(t['n'])
        if not FORCE and os.path.exists(f'{OUT}/{sl}.json'):
            continue
        log('==', t['n'])
        try:
            st = build(t, IT)
            log('  ', st)
        except Exception as ex:
            log('   FAILED', ex)
        done += 1
        if done % 3 == 0:
            commit(f'Trail data (shard {SH}): {done} treks')
        time.sleep(3)
    commit(f'Trail data (shard {SH}): {done} treks')


if __name__ == '__main__':
    main()
