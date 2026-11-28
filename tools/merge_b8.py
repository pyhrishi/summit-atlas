"""Batch 8 — Western Alps: France, Switzerland, Aosta Valley & Piedmont."""
import json, re, math, os, sys
src = open('tools/merge_b4.py').read()
exec(src[:src.index("MOUNTAIN = {")].replace("b4-central-asia", "b8-western-alps"))
BAD_IMG = re.compile(r'(^|[_\-\s])(map|locator|location|karte)([_\-\s.]|$)|Location[A-Z]|\.svg$|^Flag_|Coat_of_arms|_Map\.|Karte', re.I)
G = 'Alps & Dolomites'
CANTON = {'Valais': 'Valais', 'Bern': 'Bernese Oberland', 'Graubünden': 'Graubünden', 'Ticino': 'Ticino', 'Vaud': 'Vaud & Fribourg Alps',
          'Uri': 'Central Switzerland', 'Glarus': 'Central Switzerland', 'Obwalden': 'Central Switzerland', 'Nidwalden': 'Central Switzerland',
          'Schwyz': 'Central Switzerland', 'St. Gallen': 'Central Switzerland'}


def area8(lat, lon, cn, cat=''):
    if 45.75 <= lat <= 46.02 and 6.75 <= lon <= 7.12:
        return 'Mont Blanc & Savoie'
    if 45.84 <= lat <= 46.0 and 7.6 <= lon <= 7.95:
        return 'Valais'
    if lon < 6.3 and lat > 45.9:
        return None  # Jura
    for k, v in CANTON.items():
        if k in cat and cn.startswith('Switzerland'):
            return v
    c0 = cn.split(' / ')[0]
    if c0 == 'Switzerland':
        if lat < 46.42 and lon < 8.45:
            return 'Valais'
        if lon >= 9.2 or (lon >= 8.6 and lat < 46.7 and lon > 9.0):
            return 'Graubünden'
        if lat < 46.45 and lon >= 8.45:
            return 'Ticino'
        if lon < 7.25:
            return 'Vaud & Fribourg Alps'
        if lon < 8.25 and lat < 46.75:
            return 'Bernese Oberland'
        return 'Central Switzerland'
    if c0 == 'France':
        if lon < 5.0:
            return None
        if lat >= 45.3:
            return 'Mont Blanc & Savoie'
        if lat >= 44.55:
            return 'Écrins & Dauphiné'
        return 'Southern French Alps'
    if c0 == 'Italy':
        if lat > 45.4 and lon < 7.95:
            return 'Aosta Valley'
        if lon < 8.6 and lat < 45.4:
            return 'Piedmont Alps'
        if lon < 8.6:
            return 'Valais'  # Monte Rosa's Italian side
        return None  # Lombardy and further east come in batch 9/10
    return None


MOUNTAIN = {'Q8502', 'Q207326', 'Q8072', 'Q1595289', 'Q55075651', 'Q190869', 'Q169358', 'Q212057', 'Q159675', 'Q1197120', 'Q54050'}
SUB = re.compile(r'Range|Mountains|Massif|Pass\b|Glacier|Alps\b|Group|Chain')
CLASSIC = {'Rigi', 'Pilatus (mountain)', 'Säntis', 'Mont Ventoux', 'Schilthorn', 'Niesen', 'Mont Aiguille', 'Aiguille du Midi', 'Eiger', 'Mönch', 'Jungfrau', 'Weisshorn', 'Dom (mountain)', 'Grand Combin', 'Dent Blanche', 'Barre des Écrins', 'Meije', 'Mont Pelvoux', 'Grandes Jorasses', 'Dent du Géant', 'Aiguille Verte', 'Mont Blanc du Tacul', 'Mont Maudit', 'Lyskamm', 'Breithorn', 'Allalinhorn', 'Castor (mountain)', 'Pollux (mountain)', 'Gran Paradiso', 'Piz Bernina', 'Piz Palü', 'Blüemlisalp', 'Titlis', 'Brienzer Rothorn', 'Stanserhorn', 'Mont Gelé', 'Pierra Menta', 'Grande Casse', 'Mont Viso', 'Monte Viso', 'Monviso', 'Dents du Midi', 'Gornergrat', 'Piz Buin', 'Tödi', 'Dammastock', 'Bietschhorn', 'Aletschhorn', 'Schreckhorn', 'Wetterhorn', 'Doldenhorn', 'Wildstrubel', 'Les Diablerets', 'Rochers de Naye', 'Moléson', 'Piz Corvatsch', 'Piz Nair', 'Piz Languard', 'Monte Generoso', 'Monte Tamaro', 'Aiguille du Dru', 'Aiguille de Bionnassay', 'Mont Dolent', 'Le Brévent', 'Mont Buet', 'Pic de Bure', 'Grand Veymont', 'Mont Thabor', 'Grande Sassière', 'Rochebrune', 'Mont Pourri', 'Dôme de la Sache', 'Weissmies', 'Lagginhorn', 'Strahlhorn', 'Rimpfischhorn', 'Täschhorn', 'Nadelhorn', 'Zinalrothorn', 'Ober Gabelhorn', 'Obergabelhorn', 'Dent d\'Hérens', 'Pigne d\'Arolla', 'Mont Blanc de Cheilon', 'Mont Collon', 'Pizzo Rotondo'}
RENAME = {'Dom (mountain)': 'Dom', 'Pilatus (mountain)': 'Pilatus', 'Castor (mountain)': 'Castor', 'Pollux (mountain)': 'Pollux'}
ICON = {'Eiger', 'Jungfrau', 'Barre des Écrins', 'Grandes Jorasses', 'Weisshorn', 'Gran Paradiso', 'Piz Bernina', 'Aiguille du Midi'}

existing = D['peaks'] + D['treks']
byw = {p.get('w'): p for p in existing if p.get('w')}
byn = {p['n']: p for p in existing}
updated, added, moved = [], [], []


def countries(lat, lon):
    cs = [country(lat, lon)] + [country(lat + dy, lon + dx) for dy, dx in ((.02, 0), (-.02, 0), (0, .03), (0, -.03))]
    cs = list(dict.fromkeys(c_ for c_ in cs if c_))
    return ' / '.join(cs[:2])


for p in D['peaks'] + D['treks']:
    if p['g'] == G and 'lat' in p:
        a = area8(p['lat'], p['lon'], countries(p['lat'], p['lon']) or p.get('c', ''))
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
    nm0 = RENAME.get(t, re.sub(r'\s*\((mountain|peak|Alps|Switzerland|France|Italy|Valais|Bernese Alps|Pennine Alps|Graian Alps|Glarus Alps|Urner Alps|massif)\)', '', t))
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
    pr = x.get('prom')
    ok = t in CLASSIC or (e >= 4000 and (pr is None or pr >= 100)) or (3000 <= e < 4000 and (pr or 0) >= 400) or (2000 <= e < 3000 and (pr or 0) >= 800)
    if not ok:
        continue
    cn = countries(lat, lon)
    r = area8(lat, lon, cn or '', x.get('cat', ''))
    if not r:
        continue
    cands.append((e, t, nm0, lat, lon, cn, r, x, ex, img))

cands.sort(reverse=True)
for e, t, nm0, lat, lon, cn, r, x, ex, img in cands:
    if any(km(lat, lon, q['lat'], q['lon']) < 1.2 for q in existing if 'lat' in q and 'pts' not in q):
        continue
    if x.get('prom') is None and t not in CLASSIC and any(km(lat, lon, q['lat'], q['lon']) < 1.5 and q['e'] > e for q in existing if 'lat' in q and 'pts' not in q):
        continue
    tier = 1 if t in ICON else 2 if e >= 4000 or (x.get('prom') or 0) >= 1500 or t in CLASSIC else 3
    p = dict(n=nm0, lat=round(lat, 4), lon=round(lon, 4), e=round(e), c=cn, r=r, g=G, t=tier,
             d=first(ex) if ex else f'{round(e):,} m peak in {r}.', w=t, q=x.get('pageprops', {}).get('wikibase_item', ''), v=1, b=8, pid=x['pageid'])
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
 ('Tour du Mont Blanc', 'Tour du Mont Blanc', [[45.888, 6.795], [45.821, 6.726], [45.745, 6.808], [45.79, 6.972], [45.884, 7.071], [46.03, 7.117], [46.06, 6.993], [45.982, 6.889], [45.888, 6.795]], 11, 170, 2665, 3, 'Jun–Sep', 1, 'Mont Blanc & Savoie', 'France / Italy / Switzerland',
  "The classic loop around the Mont Blanc massif through France, Italy and Switzerland, hut to hut over ten high cols with glaciers in view every day."),
 ("Walker's Haute Route", 'Haute Route', [[45.923, 6.870], [46.03, 7.117], [46.096, 7.228], [46.025, 7.485], [46.132, 7.627], [46.212, 7.704], [46.178, 7.806], [46.02, 7.75]], 12, 180, 2965, 4, 'Jul–Sep', 1, 'Valais', 'France / Switzerland',
  "Chamonix to Zermatt across the grain of the Pennine Alps, crossing eleven passes beneath the Grand Combin, Dent Blanche and Weisshorn to finish under the Matterhorn."),
 ('Tour of Monte Rosa', 'Monte Rosa', [[46.02, 7.75], [45.94, 7.71], [45.935, 7.63], [45.85, 7.83], [45.85, 7.94], [45.97, 7.97], [46.11, 7.93], [46.19, 7.84], [46.02, 7.75]], 9, 160, 3301, 4, 'Jul–Sep', 2, 'Valais', 'Switzerland / Italy',
  "Circuit of Europe's second-highest massif between Switzerland and Italy, over the glaciated Theodul Pass and through Walser villages."),
 ('Eiger Trail', 'Eiger', [[46.575, 7.975], [46.60, 7.99], [46.622, 8.006]], 1, 6, 2320, 2, 'Jun–Oct', 2, 'Bernese Oberland', 'Switzerland',
  "Along the foot of the Eiger's north face from Eigergletscher to Alpiglen, with the Grindelwald valley below."),
 ('Hörnli Hut Hike', 'Hörnli Hut', [[45.991, 7.705], [45.986, 7.69], [45.9821, 7.6771]], 1, 8, 3260, 3, 'Jul–Sep', 2, 'Valais', 'Switzerland',
  "From Schwarzsee up the Hörnli ridge to the hut at the start of the Matterhorn's normal route; exposed in places."),
 ('Aletsch Glacier Panorama Trail', 'Aletsch Glacier', [[46.383, 8.083], [46.41, 8.06], [46.43, 8.1], [46.442, 8.077]], 1, 14, 2869, 2, 'Jun–Oct', 2, 'Valais', 'Switzerland',
  "Above the longest glacier in the Alps from Bettmeralp over the Bettmerhorn and Eggishorn ridges, with the ice curving away towards the Jungfrau."),
 ('Lac Blanc from La Flégère', 'Lac Blanc (Chamonix)', [[45.958, 6.891], [45.972, 6.89], [45.9822, 6.8894]], 1, 10, 2352, 2, 'Jun–Oct', 2, 'Mont Blanc & Savoie', 'France',
  "The best-known day hike in Chamonix: up through the Aiguilles Rouges to a lake that mirrors Mont Blanc, the Grandes Jorasses and the Aiguille Verte."),
 ('Oeschinensee & Hohtürli to Griesalp', 'Blüemlisalp', [[46.49, 7.67], [46.498, 7.727], [46.51, 7.77], [46.55, 7.80]], 2, 20, 2778, 3, 'Jul–Sep', 2, 'Bernese Oberland', 'Switzerland',
  "From Kandersteg past the turquoise Oeschinensee over the 2,778 m Hohtürli pass, sleeping at the Blüemlisalp hut beside the glacier."),
 ('Via Alpina (Swiss Green Route)', 'Via Alpina', [[47.05, 9.44], [46.92, 9.17], [46.88, 8.64], [46.82, 8.40], [46.73, 8.18], [46.62, 8.04], [46.59, 7.91], [46.49, 7.67], [46.49, 7.56], [46.46, 7.44], [46.47, 7.29], [46.43, 6.91]], 20, 390, 2778, 3, 'Jul–Sep', 2, 'Bernese Oberland', 'Switzerland',
  "Across Switzerland from the Rhine to Lake Geneva in 20 stages and 14 passes, through Engelberg, Grindelwald and Kandersteg."),
 ('Tour des Écrins (GR 54)', 'Barre des Écrins', [[45.055, 6.03], [45.045, 6.31], [44.98, 6.51], [44.85, 6.49], [44.72, 6.26], [44.82, 6.21], [44.93, 6.29], [45.055, 6.03]], 10, 180, 2761, 4, 'Jul–Sep', 2, 'Écrins & Dauphiné', 'France',
  "Rugged loop around the Écrins massif over a dozen steep cols, wilder and quieter than the Tour du Mont Blanc."),
 ('GR 5 Grande Traversée des Alpes', 'GR 5', [[46.39, 6.80], [45.89, 6.80], [45.57, 6.73], [45.45, 6.98], [45.20, 6.67], [44.90, 6.64], [44.66, 6.78], [44.45, 6.85], [44.20, 7.16], [43.70, 7.27]], 30, 660, 2764, 4, 'Jul–Sep', 2, 'Mont Blanc & Savoie', 'France',
  "The length of the French Alps from Lake Geneva to the Mediterranean at Nice, through the Vanoise, Queyras and Mercantour."),
 ('Alta Via 2 (Aosta Valley)', 'Gran Paradiso', [[45.79, 6.97], [45.63, 7.06], [45.57, 7.12], [45.59, 7.21], [45.61, 7.36], [45.62, 7.62]], 13, 150, 3299, 4, 'Jul–Sep', 2, 'Aosta Valley', 'Italy',
  "From Courmayeur across the side valleys of Aosta and through Gran Paradiso National Park, with ibex at almost every col."),
 ('Tour of the Vanoise', 'Vanoise National Park', [[45.38, 6.72], [45.40, 6.77], [45.47, 6.91], [45.37, 7.05], [45.28, 6.81], [45.38, 6.72]], 8, 120, 2800, 3, 'Jul–Sep', 3, 'Mont Blanc & Savoie', 'France',
  "France's first national park on foot, past the glaciers of the Grande Casse and Dent Parrachée with marmots and ibex all around."),
]
tadd = []
for disp, wt, pts, days, kmv, hi, dif, mo, tier, r, cn, desc in TR:
    if any(p['n'] == disp for p in D['treks']):
        continue
    x = H.get(wt, {})
    ex = clean(x.get('extract', '') or '')
    tr = dict(n=disp, pts=pts, days=days, km=kmv, e=hi, dif=dif, m=mo, c=cn, r=r, g=G, t=tier, d=desc, w=wt, ap=1, b=8)
    if ex:
        tr['x'] = ex[:700]
    if x.get('pageid') and os.path.exists(f"img/{x['pageid']}.jpg") and not BAD_IMG.search(x.get('pageimage', '') or ''):
        tr['pid'] = x['pageid']
        tr['ph'] = 1
        tr['pf'] = x.get('pageimage', '')
    D['treks'].append(tr)
    tadd.append(disp)

D['v'] = 'batch8-2026-11-28'
json.dump(D, open('/home/claude/pilot/summits-data.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print('moved', len(moved), moved)
print('updated', len(updated))
print('peaks added', len(added), 'treks added', len(tadd))
print('ADDED:', '; '.join(added))
print('total', len(D['peaks']) + len(D['treks']))
