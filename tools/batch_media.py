"""Wikipedia text and photo candidates for a batch of treks (runs in GitHub Actions).

usage: python tools/batch_media.py <batch>
Reads data/batches/<batch>/treks.json, writes wiki.json, media.json and cand/<slug>.<n>.webp for review.
"""
import json, os, re, sys, time, urllib.parse, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from PIL import Image, ImageOps
sys.path.insert(0, os.path.dirname(__file__))
UA = {'User-Agent': 'SummitAtlas/1.0 (https://github.com/pyhrishi/summit-atlas; personal hobby project)'}
B = f'data/batches/{sys.argv[1]}'
L = json.load(open(f'{B}/treks.json'))
if os.path.exists(f'{B}/only.json') and os.environ.get('RETRY') != '1':
    o = set(json.load(open(f'{B}/only.json')))
    L = [t for t in L if t['n'] in o]
G = [g for g in os.environ.get('GROUPS_', '').split(',') if g]  # regions job: only these groups, kept in their own files
SUF = '-' + '-'.join(G) if G else ''
if G:
    L = [t for t in L if t.get('grp') in G]
RETRY = os.path.exists(f'{B}/photo-retry.json') and os.environ.get('RETRY') == '1'  # second search for treks without a good photo
if RETRY:
    want = json.load(open(f'{B}/photo-retry.json'))  # {name: [lat, lon, query, query...]}
    L = [t for t in L if t['n'] in want]
    SUF = '-retry'
BAD = re.compile(r'\.(svg|pdf|gif|tiff?|webm|ogv|djvu|stl)$|(^|[_\-\s])(map|locator|location|flag|logo|seal|coat|diagram|chart|plan|stamp|coin)([_\-\s.]|$)|Location|Openstreetmap', re.I)


def slug(n):
    import unicodedata
    return re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFKD', n).encode('ascii', 'ignore').decode().lower()).strip('-')


def get(url, params=None, raw=False):
    if params:
        url += '?' + urllib.parse.urlencode(params)
    for i in range(7):
        try:
            d = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
            return d if raw else json.loads(d)
        except urllib.error.HTTPError as e:
            if e.code in (404, 400):
                return None
            time.sleep(6 * (i + 1))
        except Exception:
            time.sleep(4 * (i + 1))
    return None


W, C = 'https://en.wikipedia.org/w/api.php', 'https://commons.wikimedia.org/w/api.php'
titles = sorted({t['w'] for t in L if t.get('w')})
pages = json.load(open(f'{B}/wiki{SUF}.json')) if os.path.exists(f'{B}/wiki{SUF}.json') else {}
titles = [] if RETRY else [t for t in titles if t not in pages]
for i in range(0, len(titles), 20):
    r = get(W, {'action': 'query', 'prop': 'extracts|pageimages|coordinates|pageprops', 'exintro': 1, 'explaintext': 1, 'exsentences': 4, 'exlimit': 20,
                'piprop': 'thumbnail|name', 'pithumbsize': 960, 'pilimit': 20, 'colimit': 50, 'ppprop': 'wikibase_item|disambiguation', 'redirects': 1, 'format': 'json', 'titles': '|'.join(titles[i:i + 20])}) or {}
    q = r.get('query', {})
    m = {n['from']: n['to'] for n in q.get('normalized', []) + q.get('redirects', [])}
    bt = {p['title']: p for p in q.get('pages', {}).values() if 'missing' not in p}
    for t in titles[i:i + 20]:
        tt = m.get(t, t)
        tt = m.get(tt, tt)
        if tt in bt and 'disambiguation' not in bt[tt].get('pageprops', {}):
            pages[t] = bt[tt]
    time.sleep(1)
RETRY or json.dump(pages, open(f'{B}/wiki{SUF}.json', 'w'), indent=0, ensure_ascii=False)
print('wiki pages', len(pages), 'asked', len(titles))
os.makedirs(f'{B}/cand', exist_ok=True)


def info(files):
    r = get(C, {'action': 'query', 'titles': '|'.join('File:' + f for f in files), 'prop': 'imageinfo', 'iiprop': 'url|size|extmetadata|mime', 'iiurlwidth': 960, 'format': 'json'}) or {}
    return list((r.get('query', {}).get('pages') or {}).values())


def cands(t):
    out, seen = [], set()

    def add(src, pg):
        f = pg.get('title', '')[5:].replace(' ', '_')
        ii = (pg.get('imageinfo') or [{}])[0]
        if not f or f in seen or BAD.search(f) or not ii.get('thumburl') or not str(ii.get('mime', '')).startswith('image/') or ii.get('width', 0) < 700:
            return
        if ii['height'] > ii['width'] * 1.6 or ii['width'] > ii['height'] * 3.6:
            return
        seen.add(f)
        em = ii.get('extmetadata', {})
        out.append({'src': src, 'f': f, 'id': pg.get('pageid'), 'url': ii['thumburl'], 'lic': em.get('LicenseShortName', {}).get('value', ''),
                    'by': re.sub('<.*?>', '', em.get('Artist', {}).get('value', '')).strip()[:80], 'desc': re.sub('<.*?>', '', em.get('ImageDescription', {}).get('value', ''))[:160]})
    if RETRY:
        la, lo, *qs = want[t['n']]
        for q in qs:
            r = get(C, {'action': 'query', 'generator': 'search', 'gsrsearch': q + ' filetype:bitmap', 'gsrnamespace': 6, 'gsrlimit': 6, 'prop': 'imageinfo', 'iiprop': 'url|size|extmetadata|mime', 'iiurlwidth': 960, 'format': 'json'}) or {}
            for x in sorted((r.get('query', {}).get('pages') or {}).values(), key=lambda x: x.get('index', 9)):
                if len(out) < 4:
                    add('query', x)
            time.sleep(.5)
        r = get(C, {'action': 'query', 'generator': 'geosearch', 'ggscoord': f'{la}|{lo}', 'ggsradius': 1500, 'ggsnamespace': 6, 'ggslimit': 14, 'prop': 'imageinfo', 'iiprop': 'url|size|extmetadata|mime', 'iiurlwidth': 960, 'format': 'json'}) or {}
        for x in (r.get('query', {}).get('pages') or {}).values():
            if len(out) < 7:
                add('near', x)
        return save(t, out, 10)
    p = pages.get(t.get('w') or '')
    if p and p.get('pageimage'):
        for x in info([p['pageimage']]):
            add('wiki', x)
    if t.get('photo'):
        for x in info([t['photo']]):
            add('atlas', x)
    toks = []
    for s in reversed(t['stops']):
        toks += [n for n in s['names'][:2]]
    toks = list(dict.fromkeys(toks))[:4]
    for q in toks:
        if len(out) >= 5:
            break
        r = get(C, {'action': 'query', 'generator': 'search', 'gsrsearch': f'"{q}" {t["st"]} filetype:bitmap', 'gsrnamespace': 6, 'gsrlimit': 8, 'prop': 'imageinfo',
                    'iiprop': 'url|size|extmetadata|mime', 'iiurlwidth': 960, 'format': 'json'}) or {}
        for x in sorted((r.get('query', {}).get('pages') or {}).values(), key=lambda x: x.get('index', 9)):
            if len(out) < 5:
                add('search', x)
        time.sleep(.3)
    if len(out) < 4:
        la, lo = t['stops'][-1]['ll']
        r = get(C, {'action': 'query', 'generator': 'geosearch', 'ggscoord': f'{la}|{lo}', 'ggsradius': 2500, 'ggsnamespace': 6, 'ggslimit': 12, 'prop': 'imageinfo',
                    'iiprop': 'url|size|extmetadata|mime', 'iiurlwidth': 960, 'format': 'json'}) or {}
        for x in (r.get('query', {}).get('pages') or {}).values():
            if len(out) < 5:
                add('near', x)
    return save(t, out, 0)


def save(t, out, k0):
    keep = []
    for k, c in enumerate(out, k0):
        fn = f"{B}/cand/{slug(t['n'])}.{k}.webp"
        try:
            raw = get(c['url'], raw=True)
            im = ImageOps.exif_transpose(Image.open(BytesIO(raw))).convert('RGB')
            if im.width > 720:
                im = im.resize((720, round(im.height * 720 / im.width)), Image.LANCZOS)
            im.save(fn, 'WEBP', quality=70, method=6)
            keep.append(dict(c, k=k))
        except Exception as e:
            print('  img fail', t['n'], c['f'][:50], e, flush=True)
        time.sleep(.3)
    print(t['n'], [c['src'] for c in keep], flush=True)
    return t['n'], keep


media = json.load(open(f'{B}/media{SUF}.json')) if os.path.exists(f'{B}/media{SUF}.json') else {}
with ThreadPoolExecutor(3) as ex:
    for n, k in ex.map(cands, [t for t in L if t['n'] not in media]):
        media[n] = k
json.dump(media, open(f'{B}/media{SUF}.json', 'w'), indent=0, ensure_ascii=False)
print('with a photo', sum(bool(v) for v in media.values()), 'of', len(media))
