"""Batch 6 — East Asia: China (Hengduan, Sichuan, Qinghai, eastern China), Japan, Korea, Taiwan, Russian Far East."""
import json, re, math, os, sys
src = open('tools/merge_b4.py').read()
helpers = src[:src.index("MOUNTAIN = {")].replace("b4-central-asia", "b6-east-asia")
exec(helpers)

BAD_IMG = re.compile(r'(^|[_\-\s])(map|locator|location)([_\-\s.]|$)|Location[A-Z]|\.svg$|^Flag_|Bathymetric|Coat_of_arms|Karte|^Map_', re.I)


def area6(lat, lon, cn):
    if cn == 'Japan':
        if abs(lat - 35.36) < .15 and abs(lon - 138.73) < .15:
            return 'Japan', 'Rest of Asia'
        if 35.2 <= lat <= 37.0 and 136.6 <= lon <= 138.9:
            return 'Japanese Alps', 'Rest of Asia'
        return ('Hokkaido' if lat >= 41.4 else 'Japan'), 'Rest of Asia'
    if cn in ('South Korea', 'North Korea'):
        return 'Korea', 'Rest of Asia'
    if cn == 'Taiwan':
        return 'Taiwan', 'Rest of Asia'
    if cn == 'Russia':
        return ('Russian Far East' if lon >= 130 else 'Siberia'), 'Rest of Asia'
    if cn == 'China':
        if 97 <= lon <= 104.6 and 25 <= lat < 34:
            return 'Hengduan & Sichuan', 'Rest of Asia'
        if lon < 97 and lat >= 33:
            return 'Kunlun', 'Karakoram & Central Asia'
        if lat >= 34 and lon < 104.6:
            return 'Qinghai & Gansu', 'Rest of Asia'
        if lat >= 40.2 and lon < 96:
            return None
        return 'Central & Eastern China', 'Rest of Asia'
    return None


MOUNTAIN = {'Q8502', 'Q207326', 'Q8072', 'Q1595289', 'Q55075651', 'Q190869', 'Q169358', 'Q212057', 'Q159675'}
SUB = re.compile(r'\b(II|III|IV|V|VI|South|North|East|West|Middle|Central|Little)\b|Range|Mountains|Massif|Point|Pass|Glacier')
CLASSIC = {'Mount Fuji', 'Mount Kita', 'Mount Yari', 'Mount Hotaka', 'Mount Ontake', 'Mount Norikura', 'Mount Tate', 'Mount Tsurugi (Toyama)', 'Mount Shirouma', 'Mount Haku', 'Asahidake', 'Mount Aso', 'Sakurajima', 'Mount Ishizuchi', 'Rishiri Island', 'Mount Rishiri', 'Miyanoura-dake', 'Hallasan', 'Jirisan', 'Seoraksan', 'Bukhansan', 'Mount Paektu', 'Yushan (mountain)', 'Xueshan', 'Hehuanshan', 'Mount Qilai', 'Mount Nanhu', 'Huangshan', 'Mount Hua', 'Mount Tai', 'Mount Emei', 'Mount Wutai', 'Mount Lu', 'Mount Wuyi', 'Klyuchevskaya Sopka', 'Avachinsky', 'Koryaksky', 'Kronotsky', 'Tolbachik', 'Shiveluch', 'Haba Snow Mountain', 'Jade Dragon Snow Mountain', 'Mount Siguniang', 'Mount Gongga', 'Kawagarbo', 'Amne Machin', 'Mount Xuebaoding', 'Jiaozi Snow Mountain', 'Mount Taibai', 'Mount Daisen', 'Mount Bandai', 'Mount Iwate', 'Mount Chōkai', 'Mount Gassan', 'Mount Tanigawa', 'Mount Kaikoma', 'Mount Senjō', 'Mount Kisokoma', 'Mount Ainodake', 'Mount Akadake', 'Mount Asama', 'Mount Nantai', 'Mount Yōtei', 'Mount Tokachi'}
RENAME = {'Yushan (mountain)': 'Yushan', 'Mount Tsurugi (Toyama)': 'Mount Tsurugi', 'Xueshan': 'Xueshan (Snow Mountain)'}


def floor_for(r, lat, lon):
    return {'Japanese Alps': 2400, 'Japan': 1700, 'Hokkaido': 1700, 'Korea': 1500, 'Taiwan': 3300, 'Russian Far East': 2400, 'Siberia': 2600,
            'Hengduan & Sichuan': 5000, 'Kunlun': 5800, 'Qinghai & Gansu': 4800, 'Central & Eastern China': 2000}.get(r, 3000)


existing = D['peaks'] + D['treks']
byw = {p.get('w'): p for p in existing if p.get('w')}
byn = {p['n']: p for p in existing}
updated, added, moved = [], [], []

for p in D['peaks'] + D['treks']:
    if p['g'] == 'Rest of Asia':
        la, lo = (p['lat'], p['lon']) if 'lat' in p else (p['pts'][0][0], p['pts'][0][1])
        cn = (p.get('c') or '').split(' / ')[0]
        if cn not in ('China', 'Japan', 'South Korea', 'North Korea', 'Taiwan', 'Russia'):
            cn2 = country(la, lo)
            if cn2 in ('China', 'Japan', 'South Korea', 'North Korea', 'Taiwan', 'Russia'):
                cn = cn2
        a = area6(la, lo, cn)
        if a and (p['r'], p['g']) != a:
            moved.append(f"{p['n']}: {p['r']} → {a[0]}")
            p['r'], p['g'] = a
        if p['n'] in ('Baekdu Mountain', 'Mount Paektu'):
            p['r'], p['g'] = 'Korea', 'Rest of Asia'
        if p['n'] in ('Uludağ', 'Kizlar Sivrisi', 'Kizilkaya'):
            p['g'], p['r'] = 'Caucasus & Middle East', 'Turkey'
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
    nm0 = RENAME.get(t, re.sub(r'\s*\((mountain|peak|volcano|Japan|Taiwan|China|Korea|Toyama|Hokkaido)\)', '', t))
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
    a = area6(lat, lon, cn)
    if not a:
        continue
    r, g = a
    if e < floor_for(r, lat, lon) and t not in CLASSIC:
        continue
    if x.get('prom') is not None and x['prom'] < 300 and t not in CLASSIC:
        continue
    cands.append((e, t, nm0, lat, lon, cn, r, g, x, ex, img))

cands.sort(reverse=True)
for e, t, nm0, lat, lon, cn, r, g, x, ex, img in cands:
    if any(km(lat, lon, q['lat'], q['lon']) < 2.5 for q in existing if 'lat' in q and 'pts' not in q):
        continue
    if x.get('prom') is None and t not in CLASSIC and any(km(lat, lon, q['lat'], q['lon']) < 5 and q['e'] > e for q in existing if 'lat' in q and 'pts' not in q):
        continue
    tier = 2 if e >= 6000 or (x.get('prom') or 0) >= 2000 or t in CLASSIC else 3
    if t in ('Mount Fuji',):
        tier = 1
    p = dict(n=nm0, lat=round(lat, 4), lon=round(lon, 4), e=round(e), c=cn, r=r, g=g, t=tier,
             d=first(ex) if ex else f'{round(e):,} m peak in {r}.', w=t, q=x.get('pageprops', {}).get('wikibase_item', ''), v=1, b=6, pid=x['pageid'])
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
 ('Kumano Kodo Nakahechi', 'Kumano Kodō', [[33.796, 135.423], [33.80, 135.55], [33.84, 135.77]], 4, 38, 700, 2, 'Mar–May, Oct–Nov', 2, 'Japan', 'Japan',
  'The ancient pilgrimage route through the cedar forests of the Kii Peninsula from Takijiri-oji to the grand shrine of Kumano Hongu Taisha, staying in village inns.'),
 ('Nakasendo: Magome to Tsumago', 'Tsumago-juku', [[35.5268, 137.5681], [35.55, 137.585], [35.5753, 137.5951]], 1, 8, 800, 1, 'Mar–Nov', 3, 'Japanese Alps', 'Japan',
  'A preserved stretch of the Edo-era highway through the Kiso Valley between two post towns of wooden inns.'),
 ('Mount Fuji: Yoshida Trail', 'Mount Fuji', [[35.395, 138.733], [35.376, 138.733], [35.3608, 138.7275]], 2, 14, 3776, 3, 'Jul–Sep', 1, 'Japan', 'Japan',
  "The most popular route up Japan's highest peak from the Fuji Subaru Line 5th Station, sleeping in a mountain hut to reach the crater rim for sunrise."),
 ('Kamikochi to Yarigatake', 'Mount Yari', [[36.25, 137.64], [36.27, 137.70], [36.31, 137.67], [36.3419, 137.6475]], 3, 40, 3180, 3, 'Jul–Sep', 2, 'Japanese Alps', 'Japan',
  'Up the Azusa valley from Kamikochi through Yokoo and Yarisawa to the spear-tip summit of Yarigatake, the Matterhorn of Japan.'),
 ('Daisetsuzan Grand Traverse', 'Daisetsuzan National Park', [[43.6603, 142.8581], [43.62, 142.86], [43.52, 142.82], [43.42, 142.69]], 5, 55, 2291, 4, 'Jul–Sep', 2, 'Hokkaido', 'Japan',
  "Hokkaido's wildest multi-day route from Asahidake to Tokachidake across volcanic plateaus, alpine flowers and brown-bear country with no resupply."),
 ('Yakushima: Jomon Sugi Trail', 'Jōmon Sugi', [[30.36, 130.62], [30.355, 130.57], [30.3608, 130.5319]], 1, 22, 1300, 3, 'Mar–Nov', 2, 'Japan', 'Japan',
  'Along an old logging railway and up through mossy rainforest to Jomon Sugi, a cedar thought to be thousands of years old.'),
 ('Jirisan Ridge Traverse', 'Jirisan', [[35.30, 127.51], [35.32, 127.62], [35.3369, 127.7306], [35.30, 127.80]], 3, 46, 1915, 3, 'Apr–Nov', 2, 'Korea', 'South Korea',
  "Korea's classic ridge walk from Nogodan to Cheonwangbong, staying in national-park shelters along the spine of the country's first national park."),
 ('Hallasan: Seongpanak to Gwaneumsa', 'Hallasan', [[33.385, 126.62], [33.3617, 126.5292], [33.42, 126.555]], 1, 18, 1947, 2, 'All year', 2, 'Korea', 'South Korea',
  "Up through forest to the crater lake summit of South Korea's highest mountain on Jeju Island and down the steeper Gwaneumsa valley."),
 ('Seoraksan Dinosaur Ridge', 'Seoraksan', [[38.17, 128.49], [38.145, 128.47], [38.1194, 128.4656], [38.15, 128.43]], 2, 22, 1708, 4, 'May–Nov', 2, 'Korea', 'South Korea',
  'Over the jagged granite fins of Gongnyong-neungseon to Daecheongbong, the summit of Seoraksan National Park.'),
 ('Yushan Main Peak Trail', 'Yushan (mountain)', [[23.488, 120.929], [23.476, 120.948], [23.47, 120.9572]], 2, 24, 3952, 3, 'Oct–Apr', 2, 'Taiwan', 'Taiwan',
  "From Tataka to the highest summit in Northeast Asia outside Japan's Fuji, overnighting at Paiyun Lodge; permits are by lottery."),
 ('Xueshan Main Peak Trail', 'Xueshan', [[24.395, 121.32], [24.39, 121.27], [24.3833, 121.23]], 2, 22, 3886, 3, 'Oct–May', 2, 'Taiwan', 'Taiwan',
  "From Wuling Farm through Qika cabin and the Black Forest to Taiwan's second-highest peak and its glacial cirques."),
 ('Yading Kora to Milk Lake', 'Yading', [[28.43, 100.35], [28.39, 100.335], [28.36, 100.33]], 2, 16, 4600, 3, 'Apr–Jun, Sep–Nov', 2, 'Hengduan & Sichuan', 'China',
  'Into the heart of Yading under the three sacred peaks of Chenresig, Jampelyang and Chanadorje to Luorong pasture and the turquoise Milk and Five-Colour lakes.'),
 ('Meili Snow Mountains: Yubeng Trek', 'Meili Snow Mountains', [[28.40, 98.84], [28.40, 98.80], [28.39, 98.78], [28.42, 98.74]], 3, 40, 3860, 3, 'Apr–Jun, Sep–Nov', 2, 'Hengduan & Sichuan', 'China',
  'Over the Nazongla pass to the hidden Tibetan village of Yubeng, then up to the Ice Lake and sacred waterfall beneath Kawagarbo.'),
 ('Gongga (Minya Konka) Trek', 'Mount Gongga', [[29.73, 101.85], [29.69, 101.84], [29.65, 101.85], [29.56, 101.82]], 6, 80, 4800, 4, 'May, Sep–Oct', 2, 'Hengduan & Sichuan', 'China',
  "Remote circuit through Tibetan grasslands and over high passes to the Gongga Monastery under the 7,556 m pyramid of Minya Konka."),
 ('Huangshan Western Steps', 'Huangshan', [[30.08, 118.15], [30.11, 118.16], [30.125, 118.1667]], 2, 15, 1864, 2, 'Mar–Nov', 2, 'Central & Eastern China', 'China',
  'Thousands of granite steps past pines and sea-of-cloud viewpoints to Lotus Peak, with a night on the mountain for sunrise.'),
 ('Mount Hua', 'Mount Hua', [[34.54, 110.08], [34.50, 110.08], [34.4833, 110.0833]], 1, 12, 2155, 3, 'Apr–Nov', 2, 'Central & Eastern China', 'China',
  "Steep stone stairways to the five peaks of one of China's sacred mountains, with its famous cliff-side plank walk."),
 ('Great Wall: Jiankou to Mutianyu', 'Jiankou', [[40.4544, 116.4645], [40.448, 116.51], [40.438, 116.5619]], 1, 10, 1100, 3, 'Apr–Nov', 2, 'Central & Eastern China', 'China',
  'From the crumbling, unrestored ridgeline towers of Jiankou to the restored wall at Mutianyu north of Beijing.'),
]
tadd = []
for disp, wt, pts, days, kmv, hi, dif, mo, tier, r, cn, desc in TR:
    if any(p['n'] == disp for p in D['treks']):
        continue
    x = H.get(wt, {})
    ex = clean(x.get('extract', '') or '')
    tr = dict(n=disp, pts=pts, days=days, km=kmv, e=hi, dif=dif, m=mo, c=cn, r=r, g='Rest of Asia', t=tier, d=desc, w=wt, ap=1, b=6)
    if ex:
        tr['x'] = ex[:700]
    if x.get('pageid') and os.path.exists(f"img/{x['pageid']}.jpg") and not BAD_IMG.search(x.get('pageimage', '') or ''):
        tr['pid'] = x['pageid']
        tr['ph'] = 1
        tr['pf'] = x.get('pageimage', '')
    D['treks'].append(tr)
    tadd.append(disp)

D['v'] = 'batch6-2026-11-28'
json.dump(D, open('/home/claude/pilot/summits-data.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print('moved', len(moved), moved)
print('updated', len(updated))
print('peaks added', len(added), 'treks added', len(tadd))
print('ADDED:', '; '.join(added))
print('total', len(D['peaks']) + len(D['treks']))
