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
import difflib, glob, json, math, os, re, sys, time, traceback
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(__file__))
import trails as T

hav = T.hav
WORK = os.environ.get('WORK', '/tmp/work')
HW = {'path', 'footway', 'track', 'bridleway', 'steps', 'unclassified', 'tertiary', 'secondary', 'primary', 'trunk',
      'residential', 'service', 'living_street', 'road'}
ONFOOT = {'path', 'footway', 'track', 'bridleway', 'steps'}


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
            self.co, self.ways, self.feats, self.geo, self.rel = {}, [], [], {}, []

        def node(self, n):
            if len(n.tags):
                self.feats.append({'type': 'node', 'id': n.id, 'lat': n.location.lat, 'lon': n.location.lon, 'tags': dict(n.tags)})

        def way(self, w):
            pts = [(x.ref, x.location.lat, x.location.lon) for x in w.nodes if x.location.valid()]
            if len(pts) < 2:
                return
            tg = dict(w.tags)
            if tg.get('highway') in HW:
                for r, a, b in pts:
                    self.co[r] = (a, b)
                self.ways.append({'type': 'way', 'id': w.id, 'nodes': [p[0] for p in pts], 'tags': tg})
                if tg.get('name'):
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


def nn(s):
    s = T.unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9 ]', ' ', s)).strip()


def squash(s):  # common spelling swaps in Indian place names
    s = s.replace(' ', '')
    for a, b in (('aa', 'a'), ('ee', 'i'), ('oo', 'u'), ('sh', 's'), ('th', 't'), ('dh', 'd'), ('bh', 'b'), ('gh', 'g'), ('kh', 'k'), ('ph', 'p'), ('w', 'v'), ('y', 'i'), ('z', 'j'), ('ck', 'k')):
        s = s.replace(a, b)
    return re.sub(r'(.)\1', r'\1', s)


def sim(a, b):
    if a == b:
        return 1
    x, y = squash(a), squash(b)
    r = .98 if x == y and x else difflib.SequenceMatcher(None, x, y).ratio()
    ga, gb = re.sub(GEN, ' ', a).split(), re.sub(GEN, ' ', b).split()
    if ga and gb:
        ga, gb = squash(''.join(ga)), squash(''.join(gb))
        if len(ga) > 3 and len(gb) > 3:
            r = max(r, .96 if ga == gb else .95 * difflib.SequenceMatcher(None, ga, gb).ratio())
    return r


def kind(tg):
    if tg.get('_trail'):
        return 'trail'
    n, hi, to, wa = tg.get('natural', ''), tg.get('historic', ''), tg.get('tourism', ''), tg.get('waterway', '')
    if tg.get('place'):
        return 'place'
    if tg.get('railway') in ('station', 'halt'):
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
        ns = {x.strip() for k in ('name:en', 'name', 'alt_name', 'int_name', 'official_name', 'old_name', 'loc_name') if tg.get(k) for x in tg[k].split(';')}
        ns = {nn(x) for x in ns} - {''}
        k = kind(tg)
        if ns and k not in ('other', 'river'):
            c = f.get('center') or f
            out.append((ns, k, c['lat'], c['lon'], tg.get('name:en') or tg.get('name'), tg.get('ele')))
    return out


def find(spec, idx, near, lim, start):
    """Best named feature. near = where it should be (or None), lim = km allowed from there."""
    best = None
    for i, nm in enumerate(spec['names']):
        q = nn(nm)
        for ns, k, la, lo, label, ele in idx:
            d = hav(near, (la, lo))
            if d > lim:
                continue
            s = max(sim(q, x) for x in ns)
            if s < .86:
                continue
            sc = s - .02 * i - .12 * d / lim
            sc += (.05 if k in ('place', 'station') else -.02 if k == 'trail' else 0) if start else (.05 if k in HIGH else -.04 if k in ('place', 'trail') else 0)
            if best is None or sc > best['sc']:
                best = {'sc': round(sc, 3), 'sim': round(s, 2), 'k': k, 'll': [round(la, 5), round(lo, 5)], 'label': label, 'off': round(d, 2), 'ele': ele}
    return best


# ---------------- one trek ----------------
MED = None


def one(t):
    sl = T.slug(t['n'])
    r = {'n': t['n'], 'slug': sl, 'fail': []}
    try:
        h = load(f'{WORK}/{sl}.osm.pbf')
        idx = index(h)
        pts, res = [], []
        for s in t['stops']:
            m = find(s, idx, s['ll'], s.get('lim', 6), False)
            if m:
                pts.append(m['ll'])
            elif s.get('src') == 'wiki':
                pts.append(s['ll'])
                m = {'k': 'wiki', 'll': s['ll'], 'label': s['names'][0], 'off': 0}
            else:
                near = sorted(((hav(s['ll'], (x[2], x[3])), x[4], x[1]) for x in idx if x[1] != 'trail'))[:6]
                r['fail'].append(f"no match: {s['names'][0]}")
                r.setdefault('near', []).append([[round(a, 1), b, c] for a, b, c in near])
            res.append(m)
        one_way = t['km'] / 2 if t['shape'] == 'o' else t['km']
        if not pts:
            return r
        a = t['start']
        m = find(a, idx, a.get('ll') or pts[0], 6 if a.get('ll') else max(6, one_way * 1.05 + 3), True)
        if m:
            pts.insert(0, m['ll'])
        elif a.get('src') == 'll':
            pts.insert(0, a['ll'])
            m = {'k': 'given', 'll': a['ll'], 'label': a['names'][0], 'off': 0}
        else:
            r['fail'].append('no start: ' + a['names'][0])
            near = sorted(((hav(pts[0], (x[2], x[3])), x[4]) for x in idx if x[1] in ('place', 'station')))[:12]
            r['near_start'] = [[round(p, 1), q] for p, q in near]
        r['start'], r['stops'] = m, res
        if r['fail']:
            return r
        if t['shape'] == 'l':
            pts.append(pts[0])
        # record snap gaps and road share while trails.build routes
        gaps, km = [], {'foot': 0.0, 'road': 0.0}
        G = T.Graph

        class GG(G):
            def __init__(self, ways, nodes):
                super().__init__(ways, nodes)
                self.cl = {}
                for w in ways:
                    f = w['tags'].get('highway') in ONFOOT
                    for p, q in zip(w['nodes'], w['nodes'][1:]):
                        self.cl[(p, q)] = self.cl[(q, p)] = f

            def snap(self, p, maxkm=2.5):
                i = super().snap(p, maxkm)
                gaps.append(round(hav(p, self.co[i]), 2) if i else 9)
                return i

            def route(self, a, b, cap):
                ids = super().route(a, b, cap)
                for p, q in zip(ids or [], (ids or [])[1:]):
                    km['foot' if self.cl.get((p, q)) else 'road'] += hav(self.co[p], self.co[q])
                return ids
        T.Graph = GG
        T.overpass = Local(h, MED).ask
        try:
            st = T.build({'n': t['n'], 'pts': pts, 'pad': .05 if one_way <= 9 else .07 if one_way < 20 else .09}, {})
        finally:
            T.Graph = G
        d = json.load(open(f'{T.OUT}/{sl}.json'))
        # name the waypoints after what they are
        labels = [t['start']['names'][0]] + [s['names'][0] for s in t['stops']] + ([t['start']['names'][0]] if t['shape'] == 'l' else [])
        for wp, l in zip(d['wps'], labels):
            wp['n'], wp['m'] = l, 1
        d['matched'] = len(labels)
        json.dump(d, open(f'{T.OUT}/{sl}.json', 'w'), separators=(',', ':'), ensure_ascii=False)
        r.update(pts=pts, routed=st['routed'], km=st['km'], exp=round(one_way, 1), ratio=round(st['km'] / one_way, 2), hi=d.get('hi'), e=t['e'],
                 gain=d.get('gain'), loss=d.get('loss'), gaps=gaps, foot=round(km['foot'], 1), road=round(km['road'], 1),
                 size=os.path.getsize(f'{T.OUT}/{sl}.json') + (os.path.getsize(f'{T.OUT}/{sl}.webp') if os.path.exists(f'{T.OUT}/{sl}.webp') else 0))
        x, y = st['routed'].split('/')
        if x != y:
            r['fail'].append('not joined up on the map')
        if max(gaps) > .8:
            r['fail'].append(f'trail stops {max(gaps)} km short')
        if not .5 <= r['ratio'] <= 1.8:
            r['fail'].append(f"distance {r['km']} vs {r['exp']} expected")
        if d.get('hi') is None or abs(d['hi'] - t['e']) > 130 + .06 * t['e']:
            r['fail'].append(f"height {d.get('hi')} vs {t['e']}")
        if km['road'] > .75 * (km['road'] + km['foot']):
            r['fail'].append('mostly road')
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
    L = json.load(open(f'{B}/treks.json'))
    only = set(json.load(open(f'{B}/only.json'))) if os.path.exists(f'{B}/only.json') else None
    if only:
        L = [t for t in L if t['n'] in only]
    if cmd == 'boxes':
        os.makedirs(WORK, exist_ok=True)
        for i in range(0, len(L), 60):
            json.dump({'directory': WORK, 'extracts': [{'output': T.slug(t['n']) + '.osm.pbf', 'bbox': box(t)} for t in L[i:i + 60]]},
                      open(f'{WORK}/ex{i // 60:02d}.json', 'w'))
        print(len(L), 'treks')
    else:
        with Pool(4, init) as p:
            R = p.map(one, L, chunksize=1)
        old = {}
        if only and os.path.exists(f'{B}/report.json'):
            old = {r['n']: r for r in json.load(open(f'{B}/report.json'))}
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
        json.dump(R, open(f'{B}/report.json', 'w'), indent=0, ensure_ascii=False)
        print('pass', sum(not r['fail'] for r in R), 'of', len(R))
