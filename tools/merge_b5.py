"""Batch 5 — Caucasus & Middle East. Reuses helpers from merge_b4 (country lookup, cleaning)."""
import json, re, math, os, sys
sys.argv = ['x']
src = open('tools/merge_b4.py').read()
helpers = src[:src.index("MOUNTAIN = {")]  # imports, country(), co(), km(), clean(), first(), area() (unused)
helpers = helpers.replace("H = json.load(open('data/harvest/b4-central-asia.json'))", "H = json.load(open('data/harvest/b5-caucasus-middle-east.json'))")
exec(helpers)

G = 'Caucasus & Middle East'


def area5(lat, lon, cn):
    if cn in ('Turkey',):
        return 'Turkey'
    if cn in ('Lebanon', 'Israel', 'Jordan', 'Syria', 'Palestine', 'Egypt'):
        return 'Levant & Sinai'
    if cn in ('Saudi Arabia', 'Yemen', 'Oman', 'United Arab Emirates'):
        return 'Arabia'
    if cn in ('Iran', 'Iraq', 'Turkmenistan'):
        return 'Alborz' if (35.5 <= lat < 37.5 and 49.0 <= lon < 59.5) else 'Iran & Zagros'
    if lat >= 42.2 or (lat >= 41.0 and lon >= 46.5 and cn in ('Azerbaijan', 'Russia', 'Georgia')):
        return 'Greater Caucasus'
    if cn in ('Armenia', 'Azerbaijan', 'Georgia'):
        return 'Lesser Caucasus'
    if cn == 'Russia' and 40 < lon < 49:
        return 'Greater Caucasus'
    return None


MOUNTAIN = {'Q8502', 'Q207326', 'Q8072', 'Q1595289', 'Q55075651', 'Q190869', 'Q169358'}
SUB = re.compile(r'\b(II|III|IV|V|VI|South|North|East|West|Middle|Central|Little)\b(?! Ararat)|Range|Mountains|mountains|Group|Pass|Glacier|Massif')
CLASSIC = {'Ushba', 'Tetnuldi', 'Dykh-Tau', 'Koshtan-Tau', 'Shkhara', 'Mount Kazbek', 'Alam-Kuh', 'Sabalan', 'Mount Aragats', 'Mount Erciyes', 'Mount Kaçkar', 'Mount Bazardüzü', 'Mount Shahdagh', 'Tochal', 'Mount Hermon', 'Jebel Shams', 'Nemrut (volcano)', 'Mount Süphan', 'Little Ararat', 'Mount Fisht', 'Belalakaya', 'Dombay-Ulgen', 'Uludağ', 'Mount Sannine', 'Mount Sinai', 'Laila Peak (Caucasus)', 'Mount Hasan', 'Mount Cilo', 'Halgurd', 'Kholeno', 'Didi Abuli', 'Azhdahak (volcano)', 'Mount Kapaz', 'Babadağ (Azerbaijan)', 'Mount Takht-e Suleyman', 'Damavand', 'Mount Damavand', 'Mount Elbrus', 'Mount Ararat'}
RENAME = {'Sabalan': 'Mount Sabalan', 'Nemrut (volcano)': 'Mount Nemrut (volcano)', 'Azhdahak (volcano)': 'Mount Azhdahak', 'Taftan (volcano)': 'Mount Taftan', 'Laila Peak (Caucasus)': 'Laila (Svaneti)', 'Babadağ (Azerbaijan)': 'Babadağ', 'Janga (mountain)': 'Janga', 'Shah Neshin (mountain)': 'Shah Neshin', 'Kızılkaya (mountain)': 'Kızılkaya', 'Republic (peak)': 'Republic Peak', 'Ara (mountain)': 'Mount Ara', 'Mount Kösedağ (Ağrı)': 'Mount Kösedağ', 'Sefid Kuh (Kermanshah)': 'Sefid Kuh'}

existing = D['peaks'] + D['treks']
byw = {p.get('w'): p for p in existing if p.get('w')}
byn = {p['n']: p for p in existing}
updated, added, moved = [], [], []

for p in D['peaks'] + D['treks']:
    if p['g'] == G:
        la, lo = (p['lat'], p['lon']) if 'lat' in p else (p['pts'][0][0], p['pts'][0][1])
        cn = (p.get('c') or '').split(' / ')[0] or country(la, lo) or ''
        a = area5(la, lo, cn)
        if a and a != p['r']:
            moved.append(f"{p['n']}: {p['r']} → {a}")
            p['r'] = a

# candidate list first, so clusters of unnamed-prominence sub-summits can be thinned
cands = []
for t, x in H.items():
    c = co(x)
    if not c:
        continue
    lat, lon = c
    e = x.get('elev')
    ex = clean(x.get('extract', '') or '')
    img = os.path.exists(f"img/{x['pageid']}.jpg")
    nm0 = RENAME.get(t, re.sub(r'\s*\((mountain|peak|volcano|Caucasus|Turkey|Iran|Georgia)\)', '', t))
    p = byw.get(t) or byn.get(nm0) or byn.get(t)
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
    if not e or not (inst & MOUNTAIN) or 'Q46831' in inst or (SUB.search(t) and t != 'Little Ararat'):
        continue
    cn = country(lat, lon) or ''
    a = area5(lat, lon, cn)
    if not a:
        continue
    if a == 'Greater Caucasus':
        cs = [cn] + [country(lat + dy, lon + dx) for dy, dx in ((.03, 0), (-.03, 0), (0, .04), (0, -.04))]
        cs = list(dict.fromkeys(c_ for c_ in cs if c_))
        cn = ' / '.join(cs[:2]) if cs else cn
    low = a in ('Arabia', 'Levant & Sinai')
    if low and e > 3700:  # bad elevation data
        continue
    floor = 2000 if low else 3000
    if e < floor and t not in CLASSIC:
        continue
    if x.get('prom') is not None and x['prom'] < 300 and t not in CLASSIC:
        continue
    cands.append((e, t, nm0, lat, lon, cn, a, x, ex, img))

cands.sort(reverse=True)
kept = []
for e, t, nm0, lat, lon, cn, a, x, ex, img in cands:
    if any(km(lat, lon, q['lat'], q['lon']) < 2.5 for q in existing if 'lat' in q and 'pts' not in q):
        continue
    # unknown prominence and a higher kept/existing peak within 5 km → probably a sub-summit
    if x.get('prom') is None and t not in CLASSIC and any(km(lat, lon, q['lat'], q['lon']) < 5 and q['e'] > e for q in existing if 'lat' in q and 'pts' not in q):
        continue
    tier = 2 if e >= 5000 or (x.get('prom') or 0) >= 2000 or t in CLASSIC else 3
    p = dict(n=nm0, lat=round(lat, 4), lon=round(lon, 4), e=round(e), c=cn, r=a, g=G, t=tier,
             d=first(ex) if ex else f'{round(e):,} m peak in the {a}.', w=t, q=x.get('pageprops', {}).get('wikibase_item', ''), v=1, b=5, pid=x['pageid'])
    if ex:
        p['x'] = ex[:700]
    if x.get('prom'):
        p['pr'] = round(x['prom'])
    if img:
        p['ph'] = 1
        p['pf'] = x.get('pageimage', '')
    D['peaks'].append(p)
    existing.append(p)
    added.append(f"{nm0} {round(e)} ({a}, {cn})")

TR = [
 ('Mestia to Ushguli Trek', 'Svaneti', [[43.0456, 42.7297], [43.03, 42.80], [42.98, 42.91], [42.9178, 43.0157]], 4, 57, 2720, 3, 'Jun–Sep', 1, 'Greater Caucasus', 'Georgia',
  'Four days through Svaneti from Mestia to Ushguli, Europe\'s highest villages, past medieval defence towers and the glaciers of Shkhara and Tetnuldi.'),
 ('Chaukhi Pass (Juta to Roshka)', 'Kazbegi National Park', [[42.578, 44.745], [42.540, 44.800], [42.537, 44.870]], 2, 20, 3338, 3, 'Jul–Sep', 2, 'Greater Caucasus', 'Georgia',
  'From Juta under the jagged Chaukhi towers over a 3,338 m pass to the blue Abudelauri lakes and Roshka in Khevsureti.'),
 ('Gergeti Glacier & Kazbek Meteo Station', 'Gergeti Trinity Church', [[42.6575, 44.6453], [42.6625, 44.6203], [42.687, 44.555], [42.698, 44.531]], 2, 26, 3650, 3, 'Jun–Sep', 2, 'Greater Caucasus', 'Georgia',
  'Stepantsminda past the hilltop Gergeti Trinity Church and up the Gergeti glacier to the old meteo station at 3,650 m, base for climbing Kazbek.'),
 ('Tusheti to Khevsureti (Atsunta Pass)', 'Tusheti', [[42.3789, 45.63], [42.49, 45.39], [42.55, 45.25], [42.6583, 45.1569]], 5, 75, 3431, 4, 'Jul–Sep', 2, 'Greater Caucasus', 'Georgia',
  'Remote crossing from Omalo in Tusheti over the 3,431 m Atsunta Pass to the fortress village of Shatili; river crossings and no services.'),
 ('Khinalug to Laza Trek', 'Khinalug', [[41.1781, 48.1267], [41.25, 48.12], [41.2989, 48.1136]], 2, 25, 2900, 3, 'Jun–Sep', 3, 'Greater Caucasus', 'Azerbaijan',
  "From one of the highest continuously inhabited villages in the Caucasus over grassy passes beneath Shahdagh to Laza's waterfalls."),
 ('Kaçkar Summit Trek', 'Mount Kaçkar', [[40.93, 41.10], [40.87, 41.13], [40.8355, 41.1613]], 4, 40, 3937, 4, 'Jul–Aug', 2, 'Turkey', 'Turkey',
  "From the yaylas above Ayder through glacial lakes to the 3,937 m summit of Kaçkar, the high point of Turkey's Black Sea mountains."),
 ('Lycian Way', 'Lycian Way', [[36.5668, 29.1394], [36.33, 29.30], [36.20, 29.64], [36.27, 30.15], [36.40, 30.47], [36.62, 30.56], [36.86, 30.57]], 25, 540, 1800, 3, 'Mar–May, Sep–Nov', 1, 'Turkey', 'Turkey',
  "Turkey's first long-distance trail, 540 km along the Lycian coast from Fethiye to Antalya past ancient tombs, beaches and the 2,366 m Tahtalı Dağı."),
 ('Jordan Trail', 'Jordan Trail', [[32.66, 35.68], [31.95, 35.72], [31.26, 35.62], [30.6875, 35.5725], [30.3289, 35.4403], [29.5931, 35.42], [29.53, 35.00]], 40, 650, 1700, 4, 'Mar–May, Sep–Nov', 2, 'Levant & Sinai', 'Jordan',
  'The length of Jordan from Um Qais to the Red Sea at Aqaba, through olive hills, canyons, Petra and the desert of Wadi Rum.'),
 ('Dana to Petra Trek', 'Dana Biosphere Reserve', [[30.6875, 35.5725], [30.55, 35.48], [30.42, 35.46], [30.3289, 35.4403]], 5, 80, 1500, 3, 'Mar–May, Sep–Nov', 1, 'Levant & Sinai', 'Jordan',
  'The most celebrated stretch of the Jordan Trail: from the stone village of Dana through desert canyons and Bedouin camps to the back door of Petra.'),
 ('Lebanon Mountain Trail', 'Lebanon Mountain Trail', [[34.60, 36.30], [34.30, 36.10], [34.00, 35.90], [33.70, 35.75], [33.36, 35.59]], 27, 470, 2000, 3, 'Apr–Jun, Sep–Nov', 2, 'Levant & Sinai', 'Lebanon',
  'North to south along the Mount Lebanon range, from Andqet to Marjayoun, through cedar forests, the Qadisha Valley and mountain villages.'),
 ('Israel National Trail', 'Israel National Trail', [[33.24, 35.65], [32.70, 35.10], [32.10, 34.80], [31.40, 34.86], [30.60, 34.80], [29.55, 34.95]], 50, 1100, 1000, 3, 'Oct–Apr', 2, 'Levant & Sinai', 'Israel',
  'From the Lebanese border at Dan to the Red Sea at Eilat, across Galilee, the coast, Jerusalem hills and the Negev craters.'),
 ('Mount Sinai Sunrise Hike', 'Mount Sinai', [[28.5557, 33.9758], [28.5394, 33.9754]], 1, 7, 2285, 2, 'Oct–Apr', 2, 'Levant & Sinai', 'Egypt',
  "Night climb from St Catherine's Monastery up the camel path and the 750 Steps of Repentance to watch sunrise from Jebel Musa."),
 ('Jebel Shams Balcony Walk', 'Jebel Shams', [[23.215, 57.214], [23.205, 57.197]], 1, 7, 2000, 2, 'Oct–Apr', 2, 'Arabia', 'Oman',
  "Ledge path along the rim of Wadi Ghul, Oman's Grand Canyon, to the abandoned village of As Sab 1,000 m above the canyon floor."),
]
tadd = []
for disp, wt, pts, days, kmv, hi, dif, mo, tier, r, cn, desc in TR:
    if any(p['n'] == disp for p in D['treks']):
        continue
    x = H.get(wt, {})
    ex = clean(x.get('extract', '') or '')
    tr = dict(n=disp, pts=pts, days=days, km=kmv, e=hi, dif=dif, m=mo, c=cn, r=r, g=G, t=tier, d=desc, w=wt, ap=1, b=5)
    if ex:
        tr['x'] = ex[:700]
    if x.get('pageid') and os.path.exists(f"img/{x['pageid']}.jpg"):
        tr['pid'] = x['pageid']
        tr['ph'] = 1
        tr['pf'] = x.get('pageimage', '')
    D['treks'].append(tr)
    tadd.append(disp)

D['v'] = 'batch5-2026-11-28'
json.dump(D, open('/home/claude/pilot/summits-data.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print('moved', len(moved), moved)
print('updated', len(updated), updated)
print('peaks added', len(added), 'treks added', len(tadd))
print('ADDED:', '; '.join(added))
print('total', len(D['peaks']) + len(D['treks']))
