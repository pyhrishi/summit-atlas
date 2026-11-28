"""Batch 7 — Rest of Asia: Western Ghats & Sri Lanka, mainland Southeast Asia, Indonesia, Philippines, Borneo, Siberia."""
import json, re, math, os, sys
src = open('tools/merge_b4.py').read()
exec(src[:src.index("MOUNTAIN = {")].replace("b4-central-asia", "b7-rest-of-asia"))
BAD_IMG = re.compile(r'(^|[_\-\s])(map|locator|location)([_\-\s.]|$)|Location[A-Z]|\.svg$|^Flag_|Bathymetric|Coat_of_arms|Karte|^Map_|NASA|Sulfur_mining|Orang_utan', re.I)
G = 'Rest of Asia'
SEA = ('Myanmar', 'Thailand', 'Laos', 'Vietnam', 'Cambodia')


def area7(lat, lon, cn):
    if cn == 'India':
        if lat < 24.8 and lon < 80.5 and (lon < 78.6 and lat < 21.6):
            return 'Western Ghats'
        return 'Peninsular India' if lat < 25 else None
    if cn == 'Sri Lanka':
        return 'Sri Lanka'
    if cn in SEA:
        return 'Mainland Southeast Asia'
    if cn == 'Philippines':
        return 'Philippines'
    if cn in ('East Timor', 'Timor-Leste'):
        return 'Lesser Sunda Islands'
    if cn in ('Malaysia', 'Brunei'):
        return 'Borneo' if lon > 108.5 else 'Mainland Southeast Asia'
    if cn == 'Indonesia':
        if lon >= 131:
            return None  # New Guinea stays in Oceania
        if lon < 106 and lat > -6.2:
            return 'Sumatra'
        if lat < -5.6 and 105 <= lon < 116:
            return 'Java & Bali'
        if lat < -7.5 and 116 <= lon < 127.5:
            return 'Lesser Sunda Islands'
        if 108.5 < lon < 119.0 and lat > -4.5:
            return 'Borneo'
        return 'Sulawesi & Maluku'
    if cn == 'Russia':
        return 'Russian Far East' if lon >= 130 else 'Siberia'
    return None


MOUNTAIN = {'Q8502', 'Q207326', 'Q8072', 'Q1595289', 'Q55075651', 'Q190869', 'Q169358', 'Q212057', 'Q159675', 'Q1197120', 'Q54050'}
SUB = re.compile(r'\b(II|III|IV|V|VI|South|North|East|West|Middle|Central)\b|Range|Mountains|Massif|Pass|Glacier|Hills\b|Ghat')
CLASSIC = {'Mount Kinabalu', 'Mount Bromo', 'Mount Batur', 'Ijen', 'Semeru', 'Mount Merapi', 'Mount Agung', 'Rinjani', 'Mount Rinjani', 'Mount Kerinci', 'Kelimutu', 'Mount Apo', 'Mount Pulag', 'Mount Mayon', 'Mayon', 'Mount Pinatubo', 'Mount Kitanglad', 'Mount Dulang-dulang', 'Mount Halcon', 'Mount Guiting-Guiting', 'Fansipan', 'Doi Inthanon', 'Mount Mulu', 'Gunung Tahan', 'Mount Ophir', 'Mount Gede', 'Mount Pangrango', 'Mount Lawu', 'Mount Sumbing', 'Mount Sindoro', 'Mount Slamet', 'Mount Arjuno', 'Mount Raung', 'Mount Tambora', 'Mount Sinabung', 'Mount Marapi', 'Mount Leuser', 'Meesapulimala', 'Doddabetta', 'Chembra Peak', 'Mullayyanagiri', 'Baba Budangiri', 'Tadiandamol', 'Pushpagiri (mountain)', 'Agastya Mala', 'Kalsubai', 'Kodachadri', 'Vavul Mala', 'Elivai Mala', "Adam's Peak", 'Pidurutalagala', 'Kirigalpoththa', 'Totapolakanda', 'Hakgala', 'Munku-Sardyk', 'Klyuchevskaya Sopka', 'Ergaki', 'Pothigai', 'Anamudi', 'Salher', 'Guru Shikhar', 'Mahendragiri (Tamil Nadu)'}
RENAME = {'Pushpagiri (mountain)': 'Kumara Parvatha (Pushpagiri)', 'Mullayyanagiri': 'Mullayanagiri', 'Agastya Mala': 'Agasthyarkoodam (Agastya Mala)', 'Mahendragiri (Tamil Nadu)': 'Mahendragiri'}


def floor_for(r):
    return {'Western Ghats': 1300, 'Peninsular India': 1500, 'Sri Lanka': 2000, 'Mainland Southeast Asia': 2200, 'Philippines': 2400,
            'Borneo': 2200, 'Sumatra': 2600, 'Java & Bali': 2800, 'Lesser Sunda Islands': 2400, 'Sulawesi & Maluku': 2800,
            'Siberia': 2600, 'Russian Far East': 2400}.get(r, 2500)


existing = D['peaks'] + D['treks']
byw = {p.get('w'): p for p in existing if p.get('w')}
byn = {p['n']: p for p in existing}
updated, added, moved = [], [], []

for p in D['peaks'] + D['treks']:
    if p['g'] == G and p['r'] in ('Malay Archipelago', 'Myanmar', 'Thailand', 'Laos', 'Vietnam', 'Cambodia', 'Malaysia', 'Sri Lanka', 'India', 'Asia', 'Siberia'):
        la, lo = (p['lat'], p['lon']) if 'lat' in p else (p['pts'][0][0], p['pts'][0][1])
        cn = country(la, lo) or (p.get('c') or '')
        a = area7(la, lo, cn)
        if a and a != p['r']:
            moved.append(f"{p['n']}: {p['r']} → {a}")
            p['r'] = a
    if p.get('pf') and BAD_IMG.search(p['pf']):
        for k in ('pid', 'ph', 'pk', 'pf'):
            p.pop(k, None)

cands = []
for t, x in H.items():
    c = co(x)
    if not c:
        continue
    lat, lon = c
    e = x.get('elev')
    ex = clean(x.get('extract', '') or '')
    img = os.path.exists(f"img/{x['pageid']}.jpg") and not BAD_IMG.search(x.get('pageimage', '') or '')
    nm0 = RENAME.get(t, re.sub(r'\s*\((mountain|peak|volcano|Sri Lanka|Karnataka|Kerala|Tamil Nadu|Western Ghats|Indonesia|Philippines)\)', '', t))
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
    if not e or not (inst & MOUNTAIN) or 'Q46831' in inst or SUB.search(t):
        continue
    cn = country(lat, lon) or ''
    r = area7(lat, lon, cn)
    if not r:
        continue
    if e < floor_for(r) and t not in CLASSIC:
        continue
    if x.get('prom') is not None and x['prom'] < 300 and t not in CLASSIC:
        continue
    cands.append((e, t, nm0, lat, lon, cn, r, x, ex, img))

cands.sort(reverse=True)
for e, t, nm0, lat, lon, cn, r, x, ex, img in cands:
    if any(km(lat, lon, q['lat'], q['lon']) < 2.5 for q in existing if 'lat' in q and 'pts' not in q):
        continue
    if x.get('prom') is None and t not in CLASSIC and any(km(lat, lon, q['lat'], q['lon']) < 5 and q['e'] > e for q in existing if 'lat' in q and 'pts' not in q):
        continue
    tier = 2 if e >= 4000 or (x.get('prom') or 0) >= 2000 or t in CLASSIC else 3
    p = dict(n=nm0, lat=round(lat, 4), lon=round(lon, 4), e=round(e), c=cn, r=r, g=G, t=tier,
             d=first(ex) if ex else f'{round(e):,} m peak in {r}.', w=t, q=x.get('pageprops', {}).get('wikibase_item', ''), v=1, b=7, pid=x['pageid'])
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

TR = [
 # Western Ghats — weekend country from Bengaluru
 ('Kumara Parvatha Trek', 'Pushpagiri (mountain)', [[12.66, 75.61], [12.66, 75.645], [12.6667, 75.6833]], 2, 22, 1712, 4, 'Oct–Feb', 2, 'Western Ghats', 'India',
  "Karnataka's toughest classic: from Kukke Subramanya through rainforest and grassland, camping near Bhattara Mane before the summit ridge. Forest-department permit; group size limits apply."),
 ('Kudremukh Peak Trek', 'Kudremukha', [[13.17, 75.235], [13.15, 75.25], [13.1295, 75.2686]], 1, 20, 1894, 3, 'Oct–Feb', 2, 'Western Ghats', 'India',
  "Rolling shola grasslands and streams from Mullodi to the horse-face summit of Kudremukh National Park; online slots from the forest department."),
 ('Tadiandamol Trek', 'Tadiandamol', [[12.235, 75.655], [12.226, 75.63], [12.2176, 75.6088]], 1, 14, 1748, 2, 'Sep–Feb', 2, 'Western Ghats', 'India',
  "Coorg's highest peak from near the Nalknad Palace through coffee estates, shola forest and open ridgeline."),
 ('Mullayanagiri – Bababudangiri Ridge', 'Mullayyanagiri', [[13.391, 75.7214], [13.405, 75.745], [13.421, 75.763]], 1, 12, 1925, 2, 'Sep–Feb', 2, 'Western Ghats', 'India',
  "Along the grassy crest of the Chandra Drona hills from Karnataka's highest point to the Baba Budangiri shrine."),
 ('Kodachadri Trek', 'Kodachadri', [[13.88, 74.84], [13.87, 74.86], [13.8608, 74.8747]], 1, 20, 1343, 2, 'Oct–Feb', 3, 'Western Ghats', 'India',
  "Through Hidlumane falls and evergreen forest to the Sarvajna Peetha on Kodachadri's summit, famous for sunsets over the Arabian Sea coast."),
 ('Skandagiri Sunrise Trek', 'Skandagiri', [[13.43, 77.675], [13.4175, 77.6828]], 1, 8, 1450, 2, 'Sep–Feb', 3, 'Peninsular India', 'India',
  "Night climb an hour from Bengaluru to watch sunrise above a sea of clouds; book a slot with the forest department."),
 ('Savandurga Monolith Climb', 'Savandurga', [[12.925, 77.29], [12.9197, 77.2929]], 1, 4, 1226, 2, 'Sep–Mar', 3, 'Peninsular India', 'India',
  "Steep scramble up one of Asia's largest granite monoliths, west of Bengaluru."),
 ('Chembra Peak Trek', 'Chembra Peak', [[11.535, 76.09], [11.522, 76.09], [11.5122, 76.0894]], 1, 10, 2100, 2, 'Sep–Feb', 2, 'Western Ghats', 'India',
  "Through Wayanad tea estates to the heart-shaped lake and the grassy summit of Chembra."),
 ('Meesapulimala Trek', 'Meesapulimala', [[10.08, 77.16], [10.09, 77.18], [10.0974, 77.2034]], 2, 16, 2640, 3, 'Sep–Mar', 2, 'Western Ghats', 'India',
  "Kerala's second-highest peak above Munnar through rhododendron sholas and rolling grassland; booked through KFDC with a guide."),
 ('Agasthyarkoodam Trek', 'Agastya Mala', [[8.65, 77.15], [8.63, 77.2], [8.6163, 77.2457]], 3, 40, 1868, 4, 'Jan–Feb', 2, 'Western Ghats', 'India',
  "Kerala's sacred forest peak in the Agasthyamala biosphere, open only in a short permit season; nights at Athirumala base camp."),
 ('Kalsubai Trek', 'Kalsubai', [[19.625, 73.73], [19.6011, 73.7092]], 1, 8, 1646, 2, 'Jun–Feb', 2, 'Western Ghats', 'India',
  "Maharashtra's highest point from Bari village, with iron ladders on the steep sections; best in the monsoon greens."),
 ('Harishchandragad via Pachnai', 'Harishchandragad', [[19.40, 73.80], [19.3882, 73.7759]], 2, 16, 1424, 3, 'Jun–Feb', 2, 'Western Ghats', 'India',
  "To the ancient hill fort's caves and the great curved cliff of Konkan Kada; camp for sunset over the drop."),
 ('Rajmachi Trek', 'Rajmachi', [[18.79, 73.42], [18.8258, 73.3955]], 2, 30, 830, 2, 'Jun–Feb', 3, 'Western Ghats', 'India',
  "From Lonavala through monsoon plateaus to the twin forts of Rajmachi; fireflies in May–June."),
 # Sri Lanka
 ("Adam's Peak (Sri Pada) Night Climb", "Adam's Peak", [[6.825, 80.505], [6.8094, 80.4997]], 1, 11, 2243, 2, 'Dec–May', 2, 'Sri Lanka', 'Sri Lanka',
  "Thousands of lit steps from Dalhousie through the night to the sacred footprint shrine for sunrise and the peak's triangular shadow."),
 ("Horton Plains & World's End", 'Horton Plains National Park', [[6.802, 80.807], [6.78, 80.79], [6.8, 80.8]], 1, 9, 2100, 1, 'Dec–Apr', 2, 'Sri Lanka', 'Sri Lanka',
  "Loop across a high cloud-forest plateau to the 880 m drop of World's End and Baker's Falls; go early before the mist."),
 # Southeast Asia
 ('Mount Kinabalu Summit Climb', 'Mount Kinabalu', [[6.0062, 116.5427], [6.04, 116.555], [6.075, 116.5586]], 2, 17, 4095, 3, 'Mar–Sep', 1, 'Borneo', 'Malaysia',
  "From Timpohon Gate to Laban Rata, then a pre-dawn climb on granite slabs and fixed ropes to Low's Peak; permits and a guide are compulsory."),
 ('Rinjani Crater Rim & Summit Trek', 'Rinjani', [[-8.32, 116.40], [-8.37, 116.42], [-8.41, 116.46], [-8.38, 116.53]], 3, 40, 3726, 4, 'Apr–Dec', 1, 'Lesser Sunda Islands', 'Indonesia',
  "Senaru up through jungle to the crater rim over Segara Anak lake, down to the hot springs, then the scree summit push and out to Sembalun."),
 ('Mount Bromo Sunrise', 'Mount Bromo', [[-7.92, 112.95], [-7.94, 112.95], [-7.9417, 112.95]], 1, 6, 2329, 1, 'Apr–Oct', 2, 'Java & Bali', 'Indonesia',
  "Sunrise from the Penanjakan viewpoints over the Tengger caldera, then across the Sea of Sand to the smoking crater rim."),
 ('Ijen Blue Fire Hike', 'Ijen', [[-8.04, 114.21], [-8.058, 114.242]], 1, 7, 2799, 2, 'Apr–Oct', 2, 'Java & Bali', 'Indonesia',
  "Night hike to the crater of Ijen to see blue sulphur flames and the turquoise acid lake at dawn; a gas mask is essential."),
 ('Mount Batur Sunrise Trek', 'Mount Batur', [[-8.25, 115.39], [-8.2389, 115.3775]], 1, 6, 1717, 2, 'Apr–Oct', 2, 'Java & Bali', 'Indonesia',
  "Two-hour pre-dawn climb on an active volcano for sunrise over Lake Batur, Agung and Rinjani; guides are required."),
 ('Semeru via Ranu Kumbolo', 'Semeru', [[-8.02, 112.95], [-8.05, 112.94], [-8.1, 112.9167]], 3, 36, 3676, 4, 'Jun–Sep', 2, 'Java & Bali', 'Indonesia',
  "Java's highest peak from Ranu Pani via the Ranu Kumbolo lake and Kalimati camp; the summit is often closed for eruptions, so check before going."),
 ('Mount Kerinci Climb', 'Mount Kerinci', [[-1.66, 101.27], [-1.68, 101.27], [-1.6967, 101.2656]], 2, 16, 3805, 4, 'May–Sep', 2, 'Sumatra', 'Indonesia',
  "Through tea plantations and dense jungle to Indonesia's highest volcano, overnighting at Shelter 3 before the summit."),
 ('Mount Apo Traverse', 'Mount Apo', [[6.98, 125.33], [6.99, 125.3], [6.9875, 125.2708]], 3, 30, 2954, 3, 'Mar–May', 2, 'Philippines', 'Philippines',
  "The Philippines' highest peak through mossy forest, boulder fields and sulphur vents to Lake Venado and the summit."),
 ('Mount Pulag via Ambangeg', 'Mount Pulag', [[16.60, 120.90], [16.59, 120.89], [16.5836, 120.8836]], 2, 15, 2922, 2, 'Nov–Apr', 2, 'Philippines', 'Philippines',
  "Overnight trek to the sea of clouds above Luzon's grassland summit; orientation at the park office is compulsory."),
 ('Fansipan from Tram Ton', 'Fansipan', [[22.355, 103.775], [22.33, 103.775], [22.3033, 103.7753]], 2, 22, 3143, 3, 'Oct–Apr', 2, 'Mainland Southeast Asia', 'Vietnam',
  "Indochina's highest peak on foot from the Tram Ton pass, camping at 2,800 m, instead of the cable car."),
 ('Sapa Valley Trek', 'Sa Pa', [[22.3356, 103.8419], [22.30, 103.87], [22.29, 103.90]], 2, 25, 1600, 2, 'Sep–Nov, Mar–May', 3, 'Mainland Southeast Asia', 'Vietnam',
  "Through the rice terraces of the Muong Hoa valley and Hmong and Dao villages, with a homestay night."),
 ('Gunung Mulu Pinnacles', 'Gunung Mulu National Park', [[4.0425, 114.8125], [4.13, 114.88], [4.14, 114.90]], 3, 20, 1200, 4, 'Mar–Oct', 2, 'Borneo', 'Malaysia',
  "Longboat to Camp 5 and a near-vertical climb with ladders and ropes to a forest of razor-sharp limestone spires."),
 ('Bukit Lawang Jungle Trek', 'Bukit Lawang', [[3.557, 98.145], [3.54, 98.13], [3.53, 98.12]], 2, 15, 600, 3, 'Mar–Nov', 3, 'Sumatra', 'Indonesia',
  "Into Gunung Leuser rainforest to look for wild orangutans, camping by the river and tubing back out."),
 # Siberia
 ('Ergaki: Hanging Stone Trek', 'Ergaki', [[52.83, 93.40], [52.83, 93.36], [52.8333, 93.35]], 3, 40, 2000, 3, 'Jul–Aug', 2, 'Siberia', 'Russia',
  "Into the Western Sayan's granite cirques past Svetloye lake to the famous balanced Hanging Stone above the Raduzhnoye valley."),
]
tadd = []
for disp, wt, pts, days, kmv, hi, dif, mo, tier, r, cn, desc in TR:
    if any(p['n'] == disp for p in D['treks']):
        continue
    x = H.get(wt, {})
    ex = clean(x.get('extract', '') or '')
    tr = dict(n=disp, pts=pts, days=days, km=kmv, e=hi, dif=dif, m=mo, c=cn, r=r, g=G, t=tier, d=desc, w=wt, ap=1, b=7)
    if ex:
        tr['x'] = ex[:700]
    if x.get('pageid') and os.path.exists(f"img/{x['pageid']}.jpg") and not BAD_IMG.search(x.get('pageimage', '') or ''):
        tr['pid'] = x['pageid']
        tr['ph'] = 1
        tr['pf'] = x.get('pageimage', '')
    D['treks'].append(tr)
    tadd.append(disp)

D['v'] = 'batch7-2026-11-28'
json.dump(D, open('/home/claude/pilot/summits-data.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print('moved', len(moved), moved)
print('updated', len(updated))
print('peaks added', len(added), 'treks added', len(tadd))
print('ADDED:', '; '.join(added))
print('total', len(D['peaks']) + len(D['treks']))
