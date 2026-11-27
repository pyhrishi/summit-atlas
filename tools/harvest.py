"""Harvest candidate peaks/treks from Wikipedia + Wikidata for one batch.
Input: data/harvest/<name>.config.json  {"categories": [...], "titles": [...]}
Output: data/harvest/<name>.json and img/<pageid>.jpg"""
import json, os, sys, time, glob, urllib.request, urllib.parse
from io import BytesIO
from PIL import Image
UA = 'SummitAtlas/1.0 (https://github.com/pyhrishi/summit-atlas; personal hobby project)'
def get(url, params):
    for i in range(6):
        try:
            req = urllib.request.Request(url + '?' + urllib.parse.urlencode(params), headers={'User-Agent': UA})
            return json.load(urllib.request.urlopen(req, timeout=60))
        except Exception as e:
            time.sleep(5 * (i + 1))
    return {}
W = 'https://en.wikipedia.org/w/api.php'
def members(cat, depth=1):
    out, sub, cont = [], [], {}
    while True:
        r = get(W, {'action': 'query', 'list': 'categorymembers', 'cmtitle': cat, 'cmlimit': 500, 'cmtype': 'page|subcat', 'format': 'json', **cont})
        for m in r.get('query', {}).get('categorymembers', []):
            (sub if m['ns'] == 14 else out).append(m['title']) if m['ns'] in (0, 14) else None
        if 'continue' in r: cont = r['continue']
        else: break
        time.sleep(.3)
    if depth > 0:
        for s in sub: out += members(s, depth - 1)
    return out
for cfg in sorted(glob.glob('data/harvest/*.config.json')):
    name = os.path.basename(cfg)[:-12]; outp = f'data/harvest/{name}.json'
    if os.path.exists(outp): continue
    c = json.load(open(cfg)); titles = list(dict.fromkeys(c.get('titles', [])))
    src = {}
    for cat in c.get('categories', []):
        for t in members(cat, c.get('depth', 1)):
            src.setdefault(t, cat)
            if t not in titles: titles.append(t)
    print(name, 'titles', len(titles))
    pages = {}
    for i in range(0, len(titles), 20):
        r = get(W, {'action': 'query', 'prop': 'extracts|pageimages|coordinates|pageprops', 'exintro': 1, 'explaintext': 1, 'exsentences': 4,
                    'piprop': 'thumbnail|name', 'pithumbsize': 960, 'ppprop': 'wikibase_item|disambiguation', 'redirects': 1, 'format': 'json', 'titles': '|'.join(titles[i:i+20])})
        q = r.get('query', {}); m = {n['from']: n['to'] for n in q.get('normalized', []) + q.get('redirects', [])}
        bt = {p['title']: p for p in q.get('pages', {}).values() if 'missing' not in p}
        for t in titles[i:i+20]:
            tt = m.get(t, t); tt = m.get(tt, tt)
            if tt in bt and 'disambiguation' not in bt[tt].get('pageprops', {}): pages[tt] = dict(bt[tt], asked=t, cat=src.get(t, ''))
        time.sleep(.3)
    qids = {p['pageprops']['wikibase_item']: t for t, p in pages.items() if p.get('pageprops', {}).get('wikibase_item')}
    ql = list(qids)
    for i in range(0, len(ql), 45):
        r = get('https://www.wikidata.org/w/api.php', {'action': 'wbgetentities', 'ids': '|'.join(ql[i:i+45]), 'props': 'claims', 'format': 'json'})
        for q, e in r.get('entities', {}).items():
            cl = e.get('claims', {}); p = pages[qids[q]]
            def qty(prop):
                best = None
                for s in cl.get(prop, []):
                    v = s.get('mainsnak', {}).get('datavalue', {}).get('value')
                    if not v or 'amount' not in v: continue
                    u = v.get('unit', ''); a = float(v['amount'])
                    mm = a if u.endswith('/Q11573') else a * 0.3048 if u.endswith('/Q3710') else None
                    if mm is None: continue
                    if s.get('rank') == 'preferred': return mm
                    best = best if best is not None else mm
                return best
            p['elev'] = qty('P2044'); p['prom'] = qty('P2660')
            for s in cl.get('P625', []):
                v = s.get('mainsnak', {}).get('datavalue', {}).get('value')
                if v and 'latitude' in v: p['wdc'] = [v['latitude'], v['longitude']]; break
            p['inst'] = [s.get('mainsnak', {}).get('datavalue', {}).get('value', {}).get('id') for s in cl.get('P31', [])]
        time.sleep(.5)
    os.makedirs('img', exist_ok=True)
    for t, p in pages.items():
        th = p.get('thumbnail'); out = f"img/{p['pageid']}.jpg"
        if not th or os.path.exists(out): continue
        try:
            raw = urllib.request.urlopen(urllib.request.Request(th['source'], headers={'User-Agent': UA}), timeout=60).read()
            im = Image.open(BytesIO(raw)).convert('RGB')
            if im.width > 640: im = im.resize((640, round(im.height * 640 / im.width)), Image.LANCZOS)
            im.save(out, 'JPEG', quality=74, optimize=True, progressive=True); p['img'] = 1
        except Exception: pass
        time.sleep(.4)
    json.dump(pages, open(outp, 'w'), indent=0)
    print(name, 'pages', len(pages))
