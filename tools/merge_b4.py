"""Batch 4 — Central Asia: Hindu Kush, Pamir, Tian Shan, Kunlun, Altai & Mongolia."""
import json, re, math, os
H = json.load(open('data/harvest/b4-central-asia.json'))
D = json.load(open('/home/claude/pilot/summits-data.json'))
NE = json.load(open('/tmp/ne/ne50.geojson'))
NAMES = {'United States of America': 'United States'}


def pip(x, y, ring):
    c = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c


POLY = []
for f in NE['features']:
    g = f['geometry']
    polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    nm = f['properties']['NAME']
    for p in polys:
        xs = [q[0] for q in p[0]]
        ys = [q[1] for q in p[0]]
        POLY.append((nm, (min(xs), max(xs), min(ys), max(ys)), p))


def country(lat, lon):
    for nm, (x0, x1, y0, y1), p in POLY:
        if x0 <= lon <= x1 and y0 <= lat <= y1 and pip(lon, lat, p[0]) and not any(pip(lon, lat, h) for h in p[1:]):
            return NAMES.get(nm, nm)
    return None


def co(x):
    if x.get('coordinates'):
        return x['coordinates'][0]['lat'], x['coordinates'][0]['lon']
    return tuple(x['wdc']) if x.get('wdc') else None


def km(a, b, c, d):
    r = math.pi / 180
    h = math.sin((c - a) * r / 2) ** 2 + math.cos(a * r) * math.cos(c * r) * math.sin((d - b) * r / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def clean(s):
    for _ in range(3):
        s = re.sub(r'\s*\([^()]*\)', '', s)
    s = re.sub(r'\s*\[[^\]]*\]', '', s)
    return re.sub(r'\s{2,}', ' ', s).replace(' ,', ',').replace(' ;', ';').strip()


def first(x):
    s = re.split(r'(?<=[a-z0-9\)])\. ', clean(x))[0].strip().rstrip('.') + '.'
    return s if len(s) < 240 else s[:236].rsplit(' ', 1)[0] + '…'


def area(lat, lon):
    """Return (area, group) for Central Asia, or None if outside this batch."""
    if 27 < lat < 29 and 85.5 < lon < 88.3:  # stray Himalayan pages filed under Xinjiang
        return None
    if 35.0 <= lat <= 36.6 and 75.5 <= lon <= 77.9:
        return 'Karakoram', 'Karakoram & Central Asia'
    if 34.0 <= lat < (36.95 if lon > 71.3 else 37.3) and 66.0 <= lon < (73.6 if lat > 35.3 else 73.0):
        return 'Hindu Kush', 'Karakoram & Central Asia'
    if 36.8 <= lat < 40.2 and 67.5 <= lon < 76.2:
        return 'Pamir', 'Karakoram & Central Asia'
    if 34.5 <= lat < 38.0 and 78.0 <= lon < 92.0:
        return 'Kunlun', 'Karakoram & Central Asia'
    if 40.2 <= lat < 45.6 and 68.0 <= lon < 96.0:
        return 'Tian Shan', 'Karakoram & Central Asia'
    if 44.0 <= lat < 53.0 and 82.0 <= lon < 110.0:
        return 'Altai & Mongolia', 'Karakoram & Central Asia'
    return None


MOUNTAIN = {'Q8502', 'Q207326', 'Q8072', 'Q1595289', 'Q55075651'}
SUB = re.compile(r'\b(II|III|IV|V|VI|South|North|East|West|Middle|Central|SW|NE|Massif)\b|^P\. |^Point |Peak \d|Range|Mountains|Group|Pass|Glacier|Province')
CLASSIC = {'Belukha Mountain', 'Khüiten Peak', 'Big Almaty peak', 'Greater Chimgan', 'Otgontenger', 'Karakol Peak', 'Semenov-Tian-Shansky Peak', 'Korona Peak', 'Free Korea Peak', 'Bogda Peak', 'Pik Talgar', 'Peak Korzhenevskaya', 'Ismoil Somoni Peak', 'Lenin Peak', 'Khan Tengri', 'Jengish Chokusu', 'Terich Mir', 'Noshaq', 'Muztagh Ata', 'Kongur Tagh', 'Pik Skalisty', 'Karl Marx Peak', 'Mount Garmo', 'Koyo Zom', 'Buni Zom', 'Tavan Bogd', 'Ikh Bogd', 'Tsambagarav', 'Mönkhkhairkhan Mountain'}
RENAME = {'Terich Mir': 'Tirich Mir', 'Big Almaty peak': 'Big Almaty Peak', 'Peak Ozodi': 'Peak Korzhenevskaya (Ozodi)', 'Kuh-e Bandaka': 'Koh-e Bandaka'}

existing = D['peaks'] + D['treks']
byw = {p.get('w'): p for p in existing if p.get('w')}
byn = {p['n']: p for p in existing}
updated, added, moved = [], [], []

# 1) move existing Central Asian entries into proper areas
for p in D['peaks']:
    if p['g'] in ('Karakoram & Central Asia', 'Rest of Asia') and p['r'] not in ('Karakoram', 'Hunza & Nanga Parbat'):
        a = area(p['lat'], p['lon'])
        if a and a[0] != 'Karakoram':
            if (p['r'], p['g']) != a:
                moved.append(f"{p['n']}: {p['r']} → {a[0]}")
            p['r'], p['g'] = a

for t, x in H.items():
    c = co(x)
    if not c:
        continue
    lat, lon = c
    e = x.get('elev')
    ex = clean(x.get('extract', '') or '')
    img = os.path.exists(f"img/{x['pageid']}.jpg")
    nm0 = RENAME.get(t, re.sub(r'\s*\((mountain|peak|Kyrgyzstan|Tajikistan|Kazakhstan|Afghanistan|Mongolia|Pakistan|Altai)\)', '', t))
    p = byw.get(t) or byn.get(nm0)
    if p and 'pts' not in p:
        if km(lat, lon, p['lat'], p['lon']) < 40:
            p['lat'], p['lon'] = round(lat, 4), round(lon, 4)
            p['ap'] = 0
            p['v'] = 1
            if e and 300 < e < 9000:
                p['e'] = round(e)
            if x.get('prom'):
                p['pr'] = round(x['prom'])
        if ex and not p.get('x'):
            p['x'] = ex[:700]
        if img and not p.get('pid'):
            p['pid'] = x['pageid']
            p['ph'] = 1
            p['pf'] = x.get('pageimage', '')
        p['w'] = t
        p['q'] = x.get('pageprops', {}).get('wikibase_item', p.get('q', ''))
        updated.append(p['n'])
        continue
    inst = set(x.get('inst') or [])
    if not e or not (inst & MOUNTAIN) or 'Q46831' in inst or SUB.search(t):
        continue
    a = area(lat, lon)
    if not a:
        continue
    r, g = a
    floor = 3000 if r == 'Altai & Mongolia' else 3200 if (r == 'Tian Shan' and lon < 72) else 4000
    if e < floor and t not in CLASSIC:
        continue
    if x.get('prom') is not None and x['prom'] < 300:
        continue
    if any(('lat' in q and 'pts' not in q and km(lat, lon, q['lat'], q['lon']) < 2.5) for q in existing):
        continue
    cn = country(lat, lon) or ''
    tier = 2 if e >= 7000 or (x.get('prom') or 0) >= 2000 or t in CLASSIC else 3
    p = dict(n=nm0, lat=round(lat, 4), lon=round(lon, 4), e=round(e), c=cn, r=r, g=g, t=tier,
             d=first(ex) if ex else f'{round(e):,} m peak in the {r}.', w=t, q=x.get('pageprops', {}).get('wikibase_item', ''), v=1, b=4, pid=x['pageid'])
    if ex:
        p['x'] = ex[:700]
    if x.get('prom'):
        p['pr'] = round(x['prom'])
    if img:
        p['ph'] = 1
        p['pf'] = x.get('pageimage', '')
    D['peaks'].append(p)
    existing.append(p)
    added.append(f"{nm0} {round(e)} ({r}, {cn})")

# 2) treks — routes are approximate; the trail pipeline snaps them onto real paths
TR = [
 ('Ala-Kul Trek', 'Ala-Köl', [[42.452, 78.402], [42.3175, 78.5356], [42.378, 78.605]], 4, 50, 3860, 3, 'Jun–Sep', 2, 'Tian Shan', 'Kyrgyzstan',
  'Classic Tian Shan loop from Karakol over the 3,860 m Ala-Kul pass to a turquoise lake, ending at the hot springs of Altyn-Arashan.'),
 ('Song-Köl Horse Trek', 'Song-Köl', [[42.06, 75.52], [41.94, 75.33], [41.8333, 75.1667]], 3, 50, 3400, 2, 'Jun–Sep', 2, 'Tian Shan', 'Kyrgyzstan',
  'Ride or walk over high passes to a 3,016 m lake ringed by summer yurt camps of Kyrgyz herders.'),
 ('Fann Mountains Lakes Trek', 'Fann Mountains', [[39.3333, 68.1083], [39.2569, 68.1636], [39.21, 68.24], [39.15, 68.30], [39.0725, 68.3664]], 7, 80, 4740, 4, 'Jul–Sep', 2, 'Pamir', 'Tajikistan',
  'Artuch to Iskanderkul past the Kulikalon and Alaudin lakes, crossing the 4,740 m Chimtarga pass under 5,000 m walls.'),
 ('Big Almaty Lake Hike', 'Big Almaty Lake', [[43.105, 76.99], [43.0506, 76.985]], 1, 16, 2600, 2, 'May–Oct', 3, 'Tian Shan', 'Kazakhstan',
  'Day hike above Almaty to a milky-turquoise reservoir beneath Big Almaty Peak.'),
 ('Belukha & Akkem Lake Trek', 'Belukha Mountain', [[50.1611, 86.3147], [49.8744, 86.4147], [49.90, 86.53], [50.03, 86.45], [50.1611, 86.3147]], 8, 110, 3060, 3, 'Jul–Aug', 2, 'Altai & Mongolia', 'Russia',
  'Loop from Tyungur past Lake Kucherla and over the Kara-Tyurek pass to Akkem Lake and the north face of Belukha, the highest peak in Siberia.'),
 ('Tavan Bogd Base Camp Trek', 'Potanin Glacier', [[49.07, 88.17], [49.12, 88.03], [49.14, 87.95]], 4, 40, 3100, 2, 'Jun–Sep', 2, 'Altai & Mongolia', 'Mongolia',
  "Walk up the Potanin Glacier valley to the base camp under Khüiten Peak, Mongolia's highest point, where Mongolia, China and Russia meet."),
 ('Lenin Peak Base Camp & Travellers Pass', 'Lenin Peak', [[39.6746, 72.8842], [39.53, 72.87], [39.45, 72.86]], 4, 40, 4150, 3, 'Jul–Aug', 2, 'Pamir', 'Kyrgyzstan',
  "Alay Valley to the Achik-Tash meadows and up to the 4,150 m Travellers' Pass for a close view of the 7,134 m Lenin Peak."),
 ('Engilchek Glacier & Merzbacher Lake', 'Engilchek Glacier', [[42.06, 79.05], [42.15, 79.45], [42.18, 79.82], [42.21, 80.05]], 12, 140, 4000, 5, 'Jul–Aug', 2, 'Tian Shan', 'Kyrgyzstan',
  "Long, serious glacier trek up one of the world's longest non-polar glaciers to the base camps of Khan Tengri and Jengish Chokusu."),
 ('Tash Rabat to Chatyr-Köl', 'Tash Rabat', [[40.8231, 75.2889], [40.73, 75.31], [40.66, 75.33]], 2, 26, 3968, 3, 'Jun–Sep', 3, 'Tian Shan', 'Kyrgyzstan',
  'From a 15th-century caravanserai over a 3,968 m pass to the wild high lake of Chatyr-Köl on the Chinese border.'),
]
tadd = []
for disp, wt, pts, days, kmv, hi, dif, mo, tier, r, cn, desc in TR:
    if any(p['n'] == disp for p in D['treks']):
        continue
    x = H.get(wt, {})
    ex = clean(x.get('extract', '') or '')
    tr = dict(n=disp, pts=pts, days=days, km=kmv, e=hi, dif=dif, m=mo, c=cn, r=r, g='Karakoram & Central Asia', t=tier, d=desc, w=wt, ap=1, b=4)
    if ex:
        tr['x'] = ex[:700]
    if x.get('pageid') and os.path.exists(f"img/{x['pageid']}.jpg"):
        tr['pid'] = x['pageid']
        tr['ph'] = 1
        tr['pf'] = x.get('pageimage', '')
    D['treks'].append(tr)
    tadd.append(disp)

D['v'] = 'batch4-2026-11-28'
json.dump(D, open('/home/claude/pilot/summits-data.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print('moved', len(moved), moved)
print('updated', len(updated), 'peaks added', len(added), 'treks added', len(tadd))
print('ADDED:', '; '.join(added))
print('TREKS:', ', '.join(tadd))
print('total', len(D['peaks']) + len(D['treks']))
