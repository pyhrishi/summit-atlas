"""Add the treks of a batch that passed the route check to the master list, with their photos and trail files.

usage: python tools/merge_batch.py <folder of the batch checkout> <batch> <choices.json> <version> [review.json]
choices.json: {trek name: photo candidate number}  (only treks listed there get a photo)
Then run tools/publish_data.py <version> and tools/rebuild_html.py.
"""
import json, math, os, re, shutil, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from trails import slug, rdp
from batch import sim, nn

src, batch, choices, ver = sys.argv[1:5]
REV = {}  # optional review file: {'skip': [names], 'set': {name: {field: value}}, 'rename': {name: new name}}
if len(sys.argv) > 5:
    REV = json.load(open(sys.argv[5], encoding='utf-8'))
B = f'{src}/data/batches/{batch}'
rd = lambda p: json.load(open(p, encoding='utf-8'))
D, L, W, M, CH = rd('data/summits-data.json'), rd(f'{B}/treks.json'), rd(f'{B}/wiki.json'), rd(f'{B}/media.json'), rd(choices)
R = {r['n']: r for r in rd(f'{B}/report.json')}
NUM = max([p.get('b', 0) for p in D['peaks'] + D['treks']]) + 1
have = {t['n'] for t in D['treks']}


def clean(s):
    for _ in range(3):
        s = re.sub(r'\s*\([^()]*\)', '', s)
    return re.sub(r'[ \t]{2,}', ' ', s).replace(' ,', ',').strip()


def short(route, k=14):
    e = .0005
    p = rdp([list(x) for x in route], e)
    while len(p) > k:
        e *= 1.6
        p = rdp([list(x) for x in route], e)
    return [[round(a, 4), round(b, 4)] for a, b in p]


added = fixed = 0
for t in L:
    r = R.get(t['n'])
    if not r or r['fail'] or t['n'] in REV.get('skip', []):
        continue
    t = {**t, **REV.get('set', {}).get(t['n'], {})}
    sl = src_sl = slug(t['n'])
    new = REV.get('rename', {}).get(t['n'])
    if new:
        sl = slug(new)
    if not t.get('old') and (new or t['n']) in have:
        continue
    for x in ('json', 'webp'):
        f = f'{src}/data/trails/{src_sl}.{x}'
        if os.path.exists(f):
            shutil.copy(f, f'data/trails/{sl}.{x}')
    T = rd(f'data/trails/{sl}.json')
    # call each stop by the listed name that is closest to what the map calls it
    by = {tuple(m['ll']): (m['label'], s['names']) for m, s in zip([m for m in r['stops'] if m], [s for s in t['stops'] if s['names'][0] not in (r.get('skipped') or [])])}
    for wp in T['wps']:
        k = min(by, key=lambda q: abs(q[0] - wp['lat']) + abs(q[1] - wp['lon']), default=None)
        if k and abs(k[0] - wp['lat']) + abs(k[1] - wp['lon']) < .0005 and wp['k'] != 'start':
            lab, names = by[k]
            wp['n'] = max(names, key=lambda x: sim(nn(x), nn(lab or x)))
    if new:
        T['n'], T['slug'] = new, sl
    if r.get('start') and T['wps'][0]['n'] == r['start'].get('label'):  # and the start
        T['wps'][0]['n'] = max(t['start']['names'], key=lambda x: sim(nn(x), nn(T['wps'][0]['n'])))
    json.dump(T, open(f'data/trails/{sl}.json', 'w'), separators=(',', ':'), ensure_ascii=False)
    if t.get('old'):
        fixed += 1
        continue
    e, hi, el = t['e'], T['hi'], r.get('ele')
    if t['n'] not in REV.get('set', {}) or 'e' not in REV['set'][t['n']]:
        if el and abs(el - hi) <= 80:
            e = el                          # surveyed height on the map
        elif not e or hi > e * 1.04 + 30:   # the way there goes higher than the goal
            e = round(hi, -1) if hi > 300 else hi
    km = T['km'] * (2 if t['shape'] == 'o' else 1)
    p = dict(n=new or t['n'], pts=short(T['route']), days=t['days'], km=max(1, round(km)), e=round(e), dif=t['dif'], m=t['m'], c=t.get('c', 'India'), r=t['r'], g=t['g'], t=t['t'], d=t['d'], b=NUM)
    pg = W.get(t.get('w') or '')
    if pg:
        p['w'] = pg['title']
        q = pg.get('pageprops', {}).get('wikibase_item')
        if q:
            p['q'] = q
        x = clean(pg.get('extract', '') or '')
        if len(x) > 60:
            p['x'] = x[:700]
    k = CH.get(t['n'])
    c = next((c for c in M.get(t['n'], []) if c['k'] == k), None) if k is not None else None
    if c:
        p['pid'] = f"c{c['id']}"
        p['pf'] = c['f']
        p['ph'] = 1
        p['pk'] = [0, 0, 0]
        im = Image.open(f'{B}/cand/{src_sl}.{k}.webp').convert('RGB')
        shutil.copy(f'{B}/cand/{src_sl}.{k}.webp', f"ph/{p['pid']}.webp")
        im.thumbnail((360, 360), Image.LANCZOS)
        im.save(f"ph/s/{p['pid']}.webp", 'WEBP', quality=58, method=6)
    D['treks'].append(p)
    have.add(p['n'])
    added += 1
D['v'] = ver
json.dump(D, open('data/summits-data.json', 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False)
print('added', added, 'existing routes redrawn', fixed, 'treks now', len(D['treks']), 'with photo', sum(bool(t.get('pk')) for t in D['treks']))
