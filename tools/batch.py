"""Route-check a batch of treks against a local OpenStreetMap extract, then build their trail data.

Runs in GitHub Actions (.github/workflows/batch.yml). Overpass is far too slow for hundreds of treks, so the
country file is downloaded once, filtered, and cut into one small file per trek.

  python tools/batch.py boxes  <batch>   write the osmium extract configs
  python tools/batch.py run    <batch>   resolve names, route, measure, write data/batches/<batch>/report.json
                                         and data/trails/<slug>.json + .webp
Input: data/batches/<batch>/treks.json
  [{n, start:{names,ll?}, stops:[{names,ll?,src?}], days, km, e, dif, shape:'o'|'t'|'l'}]
  shape: o = out and back, t = one way, l = loop
"""
import difflib, functools, glob, heapq, json, math, os, re, sys, time, traceback
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(__file__))
import trails as T

hav = T.hav
WORK = os.environ.get('WORK', '/tmp/work')
HW = {'path', 'footway', 'track', 'bridleway', 'steps', 'unclassified', 'tertiary', 'secondary', 'primary', 'trunk',
      'residential', 'service', 'living_street', 'pedestrian', 'road'}
ONFOOT = {'path', 'footway', 'track', 'bridleway', 'steps', 'pedestrian'}


def area(t):
    """Cut-out for one trek as an osmium polygon: a corridor along its stops, wide enough to find the start."""
    from shapely.geometry import LineString, Point
    from shapely.ops import unary_union
    lls = [s['ll'] for s in [t['start']] + t['stops'] if s.get('ll')]
    one = t['km'] / 2 if t['shape'] == 'o' else t['km']
    k = math.cos(math.radians(lls[0][0]))
    xy = [(p[1] * k * 111, p[0] * 111) for p in lls]
    r0 = max(6, min(one, 26) * .85) + 5
    sh = [Point(xy[0]).buffer(r0 if not t['start'].get('ll') else 9, 8), Point(xy[-1]).buffer(8, 8)]
    for a, b in zip(xy, xy[1:]):
        d = math.hypot(a[0] - b[0], a[1] - b[1])
        sh.append(LineString([a, b]).buffer(max(6.5, min(20, d * .35)), 8))
    u = unary_union(sh).simplify(.4)
    return [[[round(x / k / 111, 4), round(y / 111, 4)] for x, y in u.exterior.coords]]


def box(t):
    lls = [s['ll'] for s in [t['start']] + t['stops'] if s.get('ll')]
    one = t['km'] / 2 if t['shape'] == 'o' else t['km']
    r = min(60, max(9, one * .8) + 9) if len(lls) < 2 else max(14, min(30, one * .5 + 8))
    s, n = min(p[0] for p in lls), max(p[0] for p in lls)
    w, e = min(p[1] for p in lls), max(p[1] for p in lls)
    dy, dx = r / 111, r / (111 * math.cos(math.radians((s + n) / 2)))
    return [round(w - dx, 4), round(s - dy, 4), round(e + dx, 4), round(n + dy, 4)]


# ---------------- local OSM ----------------
def load(path):
    import osmium

    class H(osmium.SimpleHandler):
        def __init__(self):
            super().__init__()
            self.co, self.ways, self.feats, self.geo, self.rel, self.routes = {}, [], [], {}, [], {}

        def node(self, n):
            if len(n.tags):
                self.feats.append({'type': 'node', 'id': n.id, 'lat': n.location.lat, 'lon': n.location.lon, 'tags': dict(n.tags)})

        def way(self, w):
            pts = [(x.ref, x.location.lat, x.location.lon) for x in w.nodes if x.location.valid()]
            if len(pts) < 2:
                return
            tg = dict(w.tags)
            if tg.get('footway') in ('sidewalk', 'crossing'):
                return
            if tg.get('highway') in HW:
                for r, a, b in pts:
                    self.co[r] = (a, b)
                self.ways.append({'type': 'way', 'id': w.id, 'nodes': [p[0] for p in pts], 'tags': tg})
                if tg.get('name') and tg['highway'] in ONFOOT:
                    m = pts[len(pts) // 2]
                    self.feats.append({'type': 'way', 'id': w.id, 'center': {'lat': m[1], 'lon': m[2]}, 'tags': {'name': tg['name'], '_trail': '1'}})
                return
            g = [{'lat': a, 'lon': b} for _, a, b in pts]
            self.geo[w.id] = g
            if tg:
                self.feats.append({'type': 'way', 'id': w.id, 'geometry': g, 'tags': tg,
                                   'center': {'lat': sum(p[1] for p in pts) / len(pts), 'lon': sum(p[2] for p in pts) / len(pts)}})

        def relation(self, r):
            tg = dict(r.tags)
            if tg.get('type') in ('route', 'superroute') and tg.get('route') in ('hiking', 'foot', 'walking'):
                self.routes[r.id] = ([tg[k] for k in ('name', 'name:en', 'alt_name', 'ref', 'short_name', 'official_name') if tg.get(k)],
                                     [m.ref for m in r.members if m.type == 'w'], [m.ref for m in r.members if m.type == 'r'])
                return
            if tg.get('natural') in ('water', 'glacier') or tg.get('name'):
                self.rel.append((r.id, tg, [(m.ref, m.role) for m in r.members if m.type == 'w']))

    h = H()
    h.apply_file(path, locations=True)
    for i, tg, mem in h.rel:
        ms = [{'role': ro, 'geometry': h.geo[ref]} for ref, ro in mem if ref in h.geo]
        if not ms or tg.get('type') == 'route':
            continue
        p = [q for m in ms for q in m['geometry']]
        h.feats.append({'type': 'relation', 'id': i, 'tags': tg, 'members': ms,
                        'center': {'lat': sum(q['lat'] for q in p) / len(p), 'lon': sum(q['lon'] for q in p) / len(p)}})
    return h


class Local:
    """Answers the three Overpass queries that trails.build makes."""
    def __init__(self, h, med):
        self.h, self.med = h, med

    def ask(self, q):
        s, w, n, e = map(float, re.search(r'\((-?[\d.]+),(-?[\d.]+),(-?[\d.]+),(-?[\d.]+)\)', q).groups())
        h = self.h

        def inside(el):
            c = el.get('center') or el
            return s <= c['lat'] <= n and w <= c['lon'] <= e
        if '"waterway"' in q:
            out = [f for f in h.feats if (f['tags'].get('natural') in ('glacier', 'water') or f['tags'].get('waterway') in ('river', 'stream')) and f['type'] != 'node' and inside(f)]
        elif '"hospital' in q or 'hospital|' in q:
            out = [f for f in self.med if inside(f)]
        else:
            used, ways = set(), []
            for x in h.ways:
                if any(s <= h.co[i][0] <= n and w <= h.co[i][1] <= e for i in x['nodes'][::max(1, len(x['nodes']) // 8)] + x['nodes'][-1:]):
                    ways.append(x)
                    used.update(x['nodes'])
            out = [{'type': 'node', 'id': i, 'lat': h.co[i][0], 'lon': h.co[i][1]} for i in used] + ways
            for f in h.feats:
                tg = f['tags']
                ok = (tg.get('mountain_pass') == 'yes' or tg.get('natural') in ('saddle', 'peak', 'spring') and tg.get('name')
                      or tg.get('tourism') in ('alpine_hut', 'wilderness_hut', 'camp_site', 'guest_house', 'hostel', 'hotel', 'viewpoint')
                      or tg.get('amenity') in ('shelter', 'drinking_water') or tg.get('place') in ('village', 'hamlet', 'locality', 'isolated_dwelling', 'town')
                      or tg.get('natural') == 'water' and tg.get('name') or tg.get('barrier') == 'checkpoint' or tg.get('aeroway') in ('aerodrome', 'helipad'))
                if ok and inside(f):
                    out.append({k: v for k, v in f.items() if k not in ('geometry', 'members')})
        return {'elements': out}


# ---------------- names ----------------
GEN = r'\b(fort|killa|qila|trek|trekking|trail|point|viewpoint|view|the|of|temple|mandir|shri|sri|shree|lake|tal|taal|sar|peak|hill|hills|mount|mt|glacier|waterfall|waterfalls|falls|fall|cave|caves|gufa|pass|la|village|top|betta|gudda|parvatha|parbat|pahar|dongar|gad|garh|durg|durga|base|camp|station|railway|bugyal)\b'


TR = str.maketrans({'ø': 'o', 'Ø': 'O', 'ł': 'l', 'Ł': 'L', 'đ': 'd', 'Đ': 'D', 'ð': 'd', 'Ð': 'D', 'þ': 'th', 'Þ': 'Th', 'æ': 'ae', 'Æ': 'Ae', 'ß': 'ss', 'œ': 'oe', 'Œ': 'Oe', 'ı': 'i'})


@functools.lru_cache(400000)
def nn(s):
    s = s.translate(TR)
    s = T.unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9 ]', ' ', s)).strip()


@functools.lru_cache(400000)
def squash(s):  # common spelling swaps in Indian place names
    s = s.replace(' ', '')
    for a, b in (('aa', 'a'), ('ee', 'i'), ('oo', 'u'), ('sh', 's'), ('th', 't'), ('dh', 'd'), ('bh', 'b'), ('gh', 'g'), ('kh', 'k'), ('ph', 'p'), ('w', 'v'), ('y', 'i'), ('z', 'j'), ('ck', 'k')):
        s = s.replace(a, b)
    return re.sub(r'(.)\1', r'\1', s)


def ratio(x, y):
    if not x or not y or 2 * min(len(x), len(y)) < .84 * (len(x) + len(y)):
        return 0
    m = difflib.SequenceMatcher(None, x, y)
    return m.ratio() if m.quick_ratio() >= .84 else 0


def sim(a, b):
    if a == b:
        return 1
    x, y = squash(a), squash(b)
    r = .98 if x == y and x else ratio(x, y)
    if len(a) > 7 and ' ' in a and set(a.split()) <= set(b.split()):  # 'rifugio sella' in 'rifugio quintino sella al monviso'
        r = max(r, .93)
    ga, gb = re.sub(GEN, ' ', a).split(), re.sub(GEN, ' ', b).split()
    if ga and gb:
        ga, gb = squash(''.join(ga)), squash(''.join(gb))
        if len(ga) > 3 and len(gb) > 3:
            r = max(r, .96 if ga == gb else .95 * ratio(ga, gb))
    return r


def kind(tg):
    if tg.get('_trail'):
        return 'trail'
    n, hi, to, wa = tg.get('natural', ''), tg.get('historic', ''), tg.get('tourism', ''), tg.get('waterway', '')
    if tg.get('place'):
        return 'place'
    if tg.get('railway') in ('station', 'halt') or tg.get('aerialway') == 'station':
        return 'station'
    if n in ('peak', 'volcano', 'saddle', 'glacier', 'water', 'cave_entrance', 'cliff', 'ridge', 'valley', 'arch', 'rock', 'stone', 'spring', 'beach'):
        return {'water': 'lake', 'cave_entrance': 'cave'}.get(n, n)
    if tg.get('mountain_pass') == 'yes':
        return 'saddle'
    if hi:
        return 'fort' if hi in ('fort', 'castle', 'ruins', 'archaeological_site', 'monument') else 'historic'
    if wa == 'waterfall':
        return 'fall'
    if tg.get('amenity') == 'place_of_worship':
        return 'temple'
    if to in ('viewpoint', 'attraction', 'camp_site', 'alpine_hut', 'wilderness_hut'):
        return to
    if wa:
        return 'river'
    return 'other'


HIGH = {'peak', 'volcano', 'saddle', 'glacier', 'lake', 'cave', 'cliff', 'ridge', 'arch', 'rock', 'fort', 'fall', 'temple', 'viewpoint', 'attraction', 'historic', 'camp_site'}


def index(h):
    out = []
    for f in h.feats:
        tg = f['tags']
        ns = {x.strip() for k in ('name:en', 'name', 'alt_name', 'int_name', 'official_name', 'old_name', 'loc_name', 'short_name', 'name:de', 'name:fr', 'name:it', 'name:es', 'name:ca', 'name:gd', 'name:cy', 'name:sl', 'name:sr-Latn', 'name:no') if tg.get(k) for x in tg[k].split(';')}
        ns |= {p for x in ns for p in re.split(r'\s*[/()]\s*|\s+[-–]\s+', x) if len(p) > 3}  # 'Śnieżka / Sněžka', 'Hut (Naturfreundehaus)'
        ns = {nn(x) for x in ns} - {''}
        k = kind(tg)
        if ns and k not in ('other', 'river'):
            c = f.get('center') or f
            out.append((ns, k, c['lat'], c['lon'], tg.get('name:en') or tg.get('name'), tg.get('ele')))
    return out


def find(spec, idx, near, lim, start, avoid=None, away=None):
    """Best named feature. near = where it should be (or None), lim = km allowed from there."""
    best = None
    for i, nm in enumerate(spec['names']):
        q = nn(nm)
        for ns, k, la, lo, label, ele in idx:
            d = hav(near, (la, lo))
            if d > lim or away and hav(away, (la, lo)) < .25:
                continue
            if not start and (k == 'station' or k == 'place' and avoid and any(sim(x, nn(y)) >= .95 for x in ns for y in avoid)):
                continue
            s = max(sim(q, x) for x in ns)
            if s < (.86 if d <= 6 else .9):
                continue
            sc = s - .02 * i - .12 * d / lim
            sc += (.05 if k in ('place', 'station') else -.02 if k == 'trail' else 0) if start else (.05 if k in HIGH else -.04 if k in ('place', 'trail') else 0)
            if best is None or sc > best['sc']:
                best = {'sc': round(sc, 3), 'sim': round(s, 2), 'k': k, 'll': [round(la, 5), round(lo, 5)], 'label': label, 'off': round(d, 2), 'ele': ele}
    return best


# ---------------- network ----------------
ROADW = {'primary': 2.4, 'secondary': 2.2, 'trunk': 2.6, 'tertiary': 1.9}


class Net(T.Graph):
    """Path network that prefers footpaths and closes small mapping gaps (up to 200 m) between separate pieces."""
    gaps, legs, log = [], [], {}
    pref, marked, only = set(), set(), False

    def __init__(self, ways, nodes):
        self.co, self.adj, self.cl, self.grid, self.on = nodes, {}, {}, {}, set()
        for w in ways:
            hw = w['tags'].get('highway')
            foot = hw in ONFOOT
            f = 1.0 if foot else ROADW.get(hw, 1.6)
            if Net.only:  # a named waymarked trail: stay on it, roads included
                f = 1.0 if w.get('id') in Net.pref else f * 3.5
            elif foot and Net.marked and w.get('id') not in Net.marked:
                f = 1.12
            on = w.get('id') in Net.pref
            for a, b in zip(w['nodes'], w['nodes'][1:]):
                if a in nodes and b in nodes and a != b:
                    d = hav(nodes[a], nodes[b]) * f
                    self.adj.setdefault(a, []).append((b, d))
                    self.adj.setdefault(b, []).append((a, d))
                    self.cl[(a, b)] = self.cl[(b, a)] = 'foot' if foot else 'road'
                    if on:
                        self.on.add((a, b))
                        self.on.add((b, a))
        comp, sz = {}, []
        for n in self.adj:
            if n in comp:
                continue
            c, st, k = len(sz), [n], 0
            comp[n] = c
            while st:
                u = st.pop()
                k += 1
                for v, _ in self.adj[u]:
                    if v not in comp:
                        comp[v] = c
                        st.append(v)
            sz.append(k)
        cell = {}
        for n in self.adj:
            cell.setdefault((int(nodes[n][0] * 450), int(nodes[n][1] * 450)), []).append(n)
        for n in [x for x in self.adj if len(self.adj[x]) == 1 or sz[comp[x]] < 60]:
            y, x = int(nodes[n][0] * 450), int(nodes[n][1] * 450)
            best = {}
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    for m in cell.get((y + dy, x + dx), ()):
                        if comp[m] != comp[n]:
                            d = hav(nodes[n], nodes[m])
                            if d < .2 and d < best.get(comp[m], (9,))[0]:
                                best[comp[m]] = (d, m)
            for d, m in best.values():
                self.adj[n].append((m, d * 3 + .02))
                self.adj[m].append((n, d * 3 + .02))
                self.cl[(n, m)] = self.cl[(m, n)] = 'gap'
        for i in self.adj:
            la, lo = nodes[i]
            self.grid.setdefault((int(la * 50), int(lo * 50)), []).append(i)

    def snap(self, p, maxkm=2.5):
        i = super().snap(p, maxkm)
        Net.gaps.append(round(hav(p, self.co[i]), 2) if i else 9)
        return i

    def route(self, a, b, cap):
        ids = super().route(a, b, cap * (5 if Net.only else 2))
        Net.legs.append(ids)
        for p, q in zip(ids or [], (ids or [])[1:]):
            k = self.cl.get((p, q), 'gap')
            Net.log[k] = Net.log.get(k, 0) + hav(self.co[p], self.co[q])
            if (p, q) in self.on:
                Net.log['on'] = Net.log.get('on', 0) + hav(self.co[p], self.co[q])
        return ids

    def roadhead(self, p, maxkm):
        """Nearest place where the footpaths from p meet a road."""
        a = T.Graph.snap(self, p, 1)
        if not a:
            return None
        dist, pq = {a: 0}, [(0, a)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            if d > maxkm:
                return None
            if any(self.cl.get((u, v)) == 'road' for v, _ in self.adj[u]):
                return self.co[u], d
            for v, w in self.adj[u]:
                if d + w < dist.get(v, 1e9):
                    dist[v] = d + w
                    heapq.heappush(pq, (d + w, v))
        return None


def trim(net, pts, both):
    """Start where the walking starts: drop a leading stretch of road (and a trailing one on one-way treks)."""
    for end in ([0, -1] if both else [0]):
        a, b = (pts[0], pts[1]) if end == 0 else (pts[-1], pts[-2])
        na, nb = T.Graph.snap(net, a), T.Graph.snap(net, b)
        ids = na and nb and T.Graph.route(net, na, nb, hav(a, b) * 7 + 12)
        if not ids:
            continue
        d, cut = 0, None
        for p, q in zip(ids, ids[1:]):
            if net.cl.get((p, q)) != 'road':
                cut = p
                break
            d += hav(net.co[p], net.co[q])
        if cut and d > .35:
            pts[end] = [round(net.co[cut][0], 5), round(net.co[cut][1], 5)]
    return pts


def solve(t, r, h, pts, one_way, roadhead=False):
    sl = r['slug']
    pts = [list(p) for p in pts]
    net = Net(h.ways, h.co)
    if roadhead:
        x = net.roadhead(pts[0], one_way * 2 + 1)
        if not x:
            r['fail'].append('no roadhead')
            return
        pts.insert(0, [round(x[0][0], 5), round(x[0][1], 5)])
        r['roadhead'] = 1
    else:
        if len(pts) < 2:
            return
        pts = trim(net, pts, t['shape'] == 't')
        if t['shape'] == 'l':
            pts[-1] = pts[0]
    if hav(pts[0], pts[1]) < .12:
        r['fail'].append('road goes to the top')
        return
    Net.gaps, Net.legs, Net.log = [], [], {}
    G, T.Graph = T.Graph, Net
    T.overpass = Local(h, MED).ask
    try:
        st = T.build({'n': t['n'], 'pts': pts, 'pad': .05 if one_way <= 9 else .07 if one_way < 20 else .09, 'near': t.get('near')}, {})
    finally:
        T.Graph = G
    d = json.load(open(f'{T.OUT}/{sl}.json'))
    s0 = t['start']['names'][0]
    if r.get('start') and hav(pts[0], r['start']['ll']) < .5:
        s0 = r['start']['label'] or s0
    else:
        near = [po for po in d['pois'] if po['t'] == 'place' and hav(pts[0], (po['lat'], po['lon'])) < 2.5 and max(map(ord, po['n'] or '~')) < 592]
        s0 = 'Trailhead near ' + min(near, key=lambda po: hav(pts[0], (po['lat'], po['lon'])))['n'] if near else 'Trailhead'
    labels = [s0] + [s['names'][0] for s in t['stops'] if s['names'][0] not in (r.get('skipped') or [])] + ([s0] if t['shape'] == 'l' else [])
    for wp, l in zip(d['wps'], labels):
        wp['n'], wp['m'] = l, 1
    d['matched'] = len(labels)
    json.dump(d, open(f'{T.OUT}/{sl}.json', 'w'), separators=(',', ':'), ensure_ascii=False)
    lg = {k: round(v, 1) for k, v in Net.log.items()}
    foot, road, gap = lg.get('foot', 0), lg.get('road', 0), lg.get('gap', 0)
    gaps = Net.gaps
    if t.get('rel'):
        r['on'] = round(lg.get('on', 0) / max(.1, foot + road + gap), 2)  # share of the route on the named trail
    ele = None
    try:
        ele = round(float(re.sub(r'[^0-9.]', '', (r['stops'] or [{}])[-1].get('ele') or '')))
    except Exception:
        pass
    e = t['e'] or d.get('hi') or 0
    r.update(pts=pts, s0=s0, routed=st['routed'], km=st['km'], exp=round(one_way, 1), ratio=round(st['km'] / one_way, 2), hi=d.get('hi'), e=t['e'], ele=ele,
             gain=d.get('gain'), loss=d.get('loss'), gaps=gaps, foot=foot, road=road, gap=gap,
             size=sum(os.path.getsize(f'{T.OUT}/{sl}.{x}') for x in ('json', 'webp') if os.path.exists(f'{T.OUT}/{sl}.{x}')))
    F, (x, y) = r['fail'], st['routed'].split('/')
    if x != y:
        F.append('not joined up on the map')
    lim = t.get('gap') or (1.5 if (r['stops'] or [{}])[-1].get('k') == 'lake' else .6)  # a big lake's centre is far from its shore
    if max(gaps or [9]) > lim:
        F.append(f'trail stops {max(gaps or [9])} km short')
    if gap > max(.3, .1 * st['km']):
        F.append(f'{gap} km of gaps')
    if t.get('old'):
        return
    if not (.35 if not roadhead else .3) <= r['ratio'] <= 1.9:
        F.append(f"distance {r['km']} vs {r['exp']} expected")
    if d.get('hi') is None or not any(q and abs(d['hi'] - q) <= 130 + .06 * q for q in (e, ele)):
        F.append(f"height {d.get('hi')} vs {t['e']}")
    if foot + road < .4 * r['km']:  # drawn as a straight line, not along a trail
        F.append('no trail on the map')
    if road > .7 * (road + foot + gap) and r.get('on', 0) < .7:
        F.append('mostly road')


def named_route(h, names):
    """Ways of the waymarked trail with one of these names (stages included)."""
    out, seen = set(), set()

    def add(i):
        if i in seen or i not in h.routes:
            return
        seen.add(i)
        out.update(h.routes[i][1])
        for j in h.routes[i][2]:
            add(j)
    qs = [nn(x) for x in names or []]
    for i, (ns, _, _) in h.routes.items():
        if any(q == n or len(q) > 6 and re.search(r'\b' + re.escape(q) + r'\b', n) for q in qs for n in map(nn, ns)):
            add(i)
    return out


# ---------------- one trek ----------------
MED = None


def one(t):
    sl = T.slug(t['n'])
    r = {'n': t['n'], 'slug': sl, 'fail': []}
    try:
        h = load(f'{WORK}/{sl}.osm.pbf')
        idx = index(h)
        Net.pref, Net.marked, Net.only = named_route(h, t.get('rel')), {w for x in h.routes.values() for w in x[1]}, bool(t.get('rel'))
        if t.get('rel') and not Net.pref:
            Net.only, r['norel'] = False, 1
        pts, res = [], []
        for s in t['stops']:
            m = find(s, idx, s['ll'], s.get('lim', 6), False, avoid=t['start']['names'] if t['shape'] == 'o' else None) if s.get('src') != 'fix' else None
            if m:
                pts.append(m['ll'])
            elif s.get('src') in ('wiki', 'fix'):  # fix: use this very point
                pts.append(s['ll'])
                m = {'k': 'wiki', 'll': s['ll'], 'label': s['names'][0], 'off': 0}
            elif s is not t['stops'][-1]:
                r.setdefault('skipped', []).append(s['names'][0])
                continue
            else:
                near = sorted(((hav(s['ll'], (x[2], x[3])), x[4], x[1]) for x in idx if x[1] != 'trail'))[:6]
                r['fail'].append(f"no match: {s['names'][0]}")
                r.setdefault('near', []).append([[round(a, 1), b, c] for a, b, c in near])
            res.append(m)
        one_way = t['km'] / 2 if t['shape'] == 'o' else t['km']
        if not pts:
            return r
        a = t['start']
        m = find(a, idx, a.get('ll') or pts[0], 6 if a.get('ll') else max(6, one_way * 1.05 + 3), True, away=pts[0] if one_way > .7 else None) if a.get('src') != 'fix' else None
        if not m and a.get('src') in ('wiki', 'fix'):
            m = {'k': 'wiki', 'll': a['ll'], 'label': a['names'][0], 'off': 0}
        if m:
            pts.insert(0, m['ll'])
        elif t['shape'] == 'l':
            r['fail'].append('no start: ' + a['names'][0])
            near = sorted(((hav(pts[0], (x[2], x[3])), x[4]) for x in idx if x[1] in ('place', 'station')))[:12]
            r['near_start'] = [[round(p, 1), q] for p, q in near]
        pts_start = bool(m)
        r['start'], r['stops'] = m, res
        if r['fail']:
            return r
        if t['shape'] == 'l':
            pts.append(pts[0])
        if pts_start:
            solve(t, r, h, pts, one_way)
        else:
            r['fail'].append('no start: ' + a['names'][0])
        if r['fail'] and t['shape'] != 'l' and (t['shape'] == 'o' or not pts_start):
            r2 = {k: r.get(k) for k in ('n', 'slug', 'start', 'stops', 'skipped') if k in r}
            r2['fail'] = []
            solve(t, r2, h, pts[1:] if pts_start else pts, one_way, roadhead=True)
            if r2['fail']:
                r['second'] = r2
            else:
                r = r2
    except Exception as ex:
        r['fail'].append('error: ' + str(ex)[:200])
        r['tb'] = traceback.format_exc()[-600:]
    print(sl, r['fail'] or 'ok', flush=True)
    return r


def init():
    global MED
    MED = load(f'{WORK}/med.osm.pbf').feats


if __name__ == '__main__':
    cmd, b = sys.argv[1:3]
    B = f'data/batches/{b}'
    grp = os.environ.get('GROUP')  # treks of one map extract; the report then goes to report-<group>.json
    REP = f'{B}/report-{grp}.json' if grp else f'{B}/report.json'
    L = [t for t in json.load(open(f'{B}/treks.json')) if not grp or t.get('grp') == grp]
    only = set(json.load(open(f'{B}/only.json'))) if os.path.exists(f'{B}/only.json') else None
    if only:
        L = [t for t in L if t['n'] in only]
    cut = lambda t: area(t) if grp else box(t)
    if cmd == 'boxes':
        os.makedirs(WORK, exist_ok=True)
        done = json.load(open(f'{WORK}/boxes.json')) if os.path.exists(f'{WORK}/boxes.json') else {}
        L = [t for t in L if done.get(T.slug(t['n'])) != cut(t) or not os.path.exists(f"{WORK}/{T.slug(t['n'])}.osm.pbf")]
        done.update({T.slug(t['n']): cut(t) for t in L})
        json.dump(done, open(f'{WORK}/boxes.json', 'w'))
        for f in glob.glob(f'{WORK}/ex*.json'):
            os.remove(f)
        L.sort(key=lambda t: (round(box(t)[1] / 3), box(t)[0]))
        for i in range(0, len(L), 25):
            json.dump({'directory': WORK, 'extracts': [{'output': T.slug(t['n']) + '.osm.pbf', 'polygon' if grp else 'bbox': cut(t)} for t in L[i:i + 25]]},
                      open(f'{WORK}/ex{i // 25:02d}.json', 'w'))
        print(len(L), 'treks')
    else:
        L.sort(key=lambda t: -t['km'])  # long ones first keeps the workers busy to the end
        with Pool(int(os.environ.get('PROCS', '4')), init, maxtasksperchild=12) as p:
            R = p.map(one, L, chunksize=1)
        old = {}
        if only and os.path.exists(REP):
            old = {r['n']: r for r in json.load(open(REP))}
        old.update({r['n']: r for r in R})
        R = list(old.values())
        old_app = {t['n'] for t in L if t.get('old')}
        for r in R:  # keep files only for treks that pass; a trek already in the app keeps its current files
            if r['fail'] and r['n'] in old_app:
                os.system(f"git checkout -q -- '{T.OUT}/{r['slug']}.json' '{T.OUT}/{r['slug']}.webp'")
            elif r['fail']:
                for f in glob.glob(f"{T.OUT}/{r['slug']}.*"):
                    if f.rsplit('/', 1)[1].rsplit('.', 1)[0] == r['slug'] and not os.environ.get('KEEP'):
                        os.remove(f)
        json.dump(R, open(REP, 'w'), indent=0, ensure_ascii=False)
        print('pass', sum(not r['fail'] for r in R), 'of', len(R))
