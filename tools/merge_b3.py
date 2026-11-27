import json,re,math,os
exec(open('tools/merge_common.py').read()) if os.path.exists('tools/merge_common.py') else None
H=json.load(open('data/harvest/b3-bhutan-tibet-karakoram.json'))
D=json.load(open('/home/claude/pilot/summits-data.json'))
def co(x):
    if x.get('coordinates'):return x['coordinates'][0]['lat'],x['coordinates'][0]['lon']
    return tuple(x['wdc']) if x.get('wdc') else None
def km(a,b,c,d):
    r=math.pi/180;h=math.sin((c-a)*r/2)**2+math.cos(a*r)*math.cos(c*r)*math.sin((d-b)*r/2)**2;return 12742*math.asin(math.sqrt(h))
def clean(s):
    for _ in range(3):s=re.sub(r'\s*\([^()]*\)','',s)
    return re.sub(r'\s{2,}',' ',s).replace(' ,',',').strip()
def first(x):
    s=re.split(r'(?<=[a-z0-9\)])\. ',clean(x))[0].strip().rstrip('.')+'.'
    return s if len(s)<240 else s[:236].rsplit(' ',1)[0]+'…'
def nepal_area(lon):
    return 'Dolpo & Far West' if lon<82.6 else 'Annapurna & Dhaulagiri' if lon<84.2 else 'Manaslu & Langtang' if lon<85.95 else 'Rolwaling' if lon<86.45 else 'Everest & Khumbu' if lon<87.35 else 'Kangchenjunga & Sikkim'
def area(cat,lat,lon):
    if 'Bhutan' in cat:return 'Bhutan & Arunachal','Himalaya','Bhutan'
    if 'Nepal' in cat:return nepal_area(lon),'Himalaya','Nepal'
    if 'Tibet' in cat:
        if lat<28.6 and 85.5<lon<88.2:return nepal_area(lon),'Himalaya','China'
        if lon>97.5 or lat>35.5:return None,None,None
        return 'Tibet','Himalaya','China'
    if 'Gilgit' in cat or 'Pakistan' in cat:
        return ('Karakoram' if lon>75.55 and lat>35.3 else 'Hunza & Nanga Parbat'),'Karakoram & Central Asia','Pakistan'
    return None,None,None
existing=D['peaks']+D['treks']
byw={p.get('w'):p for p in existing if p.get('w')}
SUB=re.compile(r'\b(II|III|IV|V|VI|South|North|East|West|Middle|Central|SW|NE|Massif)\b|^P\. |^Point |Peak \d')
updated=[];added=[]
for t,x in H.items():
    c=co(x)
    if not c:continue
    lat,lon=c;e=x.get('elev');ex=clean(x.get('extract','') or '');img=os.path.exists(f"img/{x['pageid']}.jpg")
    # refresh existing entries matched by title (replaces my estimates with sourced data)
    if t in byw:
        p=byw[t]
        if 'lat' in p and 'pts' not in p and km(lat,lon,p['lat'],p['lon'])<40:
            p['lat'],p['lon']=round(lat,4),round(lon,4);p['ap']=0;p['v']=1
            if e and 300<e<9000:p['e']=round(e)
            if x.get('prom'):p['pr']=round(x['prom'])
        if ex and not p.get('x'):p['x']=ex[:700]
        if img and not p.get('ph'):p['pid']=x['pageid'];p['ph']=1;p['pf']=x.get('pageimage','')
        p['q']=x.get('pageprops',{}).get('wikibase_item',p.get('q',''));updated.append(p['n']);continue
    cat=x.get('cat','')
    if 'Mountains' not in cat:continue
    if not e or SUB.search(t):continue
    r,g,cn=area(cat,lat,lon)
    if not r:continue
    if e<(4000 if 'Bhutan' in cat else 5200):continue
    if any(('lat' in p and 'pts' not in p and km(lat,lon,p['lat'],p['lon'])<2.5) for p in existing):continue
    name=re.sub(r'\s*\((mountain|peak|Nepal|Tibet|Bhutan|Pakistan|Himalayas|Karakoram)\)','',t)
    tier=2 if e>=7000 or (x.get('prom') or 0)>=2000 else 3
    p=dict(n=name,lat=round(lat,4),lon=round(lon,4),e=round(e),c=cn,r=r,g=g,t=tier,d=first(ex) if ex else f'{round(e):,} m peak in {r}.',w=t,q=x.get('pageprops',{}).get('wikibase_item',''),v=1,b=3,pid=x['pageid'])
    if ex:p['x']=ex[:700]
    if x.get('prom'):p['pr']=round(x['prom'])
    if img:p['ph']=1;p['pf']=x.get('pageimage','')
    D['peaks'].append(p);existing.append(p);added.append(name)
TR={'Gondogoro La':((35.744,76.513),(35.45,76.36),4,40,5585,5,'Jul–Aug',2,'Gondogoro La crossing','Karakoram','Karakoram & Central Asia','Pakistan'),
'Deosai National Park':((35.30,75.63),(34.97,75.10),3,60,4114,2,'Jul–Sep',2,'Deosai Plains','Hunza & Nanga Parbat','Karakoram & Central Asia','Pakistan'),
'Patundas':((36.46,74.89),None,3,25,4300,3,'Jun–Sep',3,'Patundas Meadows','Hunza & Nanga Parbat','Karakoram & Central Asia','Pakistan'),
'Naltar Valley':((36.16,74.18),None,2,24,3300,1,'Jun–Oct',3,'Naltar Lakes','Hunza & Nanga Parbat','Karakoram & Central Asia','Pakistan'),
'Shimshal Pass':((36.43,75.33),None,6,60,4735,4,'Jun–Sep',3,'Shimshal Pass','Hunza & Nanga Parbat','Karakoram & Central Asia','Pakistan'),
'Batura Glacier':((36.46,74.89),None,6,60,3500,3,'Jun–Sep',3,'Batura Glacier','Hunza & Nanga Parbat','Karakoram & Central Asia','Pakistan'),
'Rama Lake':((35.36,74.86),None,1,12,3300,1,'Jun–Sep',3,'Rama Lake','Hunza & Nanga Parbat','Karakoram & Central Asia','Pakistan'),
'Rupal Valley':((35.18,74.76),None,3,30,3600,2,'Jun–Sep',2,'Rupal Face Base Camp','Hunza & Nanga Parbat','Karakoram & Central Asia','Pakistan'),
'Laya, Bhutan':((27.50,89.33),(27.90,89.73),13,220,5005,4,'Apr–May, Sep–Nov',2,'Laya–Gasa Trek','Bhutan & Arunachal','Himalaya','Bhutan'),
'Phobjikha Valley':((27.47,90.17),None,1,6,3000,1,'Oct–May',3,'Gangtey Nature Trail','Bhutan & Arunachal','Himalaya','Bhutan'),
'Paro Taktsang':((27.48,89.37),None,1,8,3120,1,'Oct–May',1,"Tiger's Nest hike",'Bhutan & Arunachal','Himalaya','Bhutan'),
'Bumthang':((27.55,90.75),None,3,30,3870,2,'Mar–May, Sep–Nov',3,'Bumthang Owl Trek','Bhutan & Arunachal','Himalaya','Bhutan'),
'Rongbuk Monastery':((28.19,86.83),(28.14,86.85),1,8,5150,2,'Apr–Oct',2,'Everest North Base Camp','Everest & Khumbu','Himalaya','China'),
'Lake Manasarovar':((30.70,81.60),None,3,90,4600,2,'May–Sep',2,'Manasarovar Kora','Tibet','Himalaya','China'),
'Ganden Monastery':((29.76,91.48),(29.33,91.50),4,80,5250,4,'May–Oct',2,'Ganden to Samye Trek','Tibet','Himalaya','China'),
}
tadd=[]
for t,(st,en,days,kmv,hi,dif,mo,tier,disp,r,g,cn) in TR.items():
    x=H.get(t)
    if not x or any(p['n']==disp for p in D['treks']):continue
    c=co(x)
    if not c:continue
    pts=[list(st),[round(c[0],3),round(c[1],3)]]+([list(en)] if en else [])
    ex=clean(x.get('extract','') or '')
    tr=dict(n=disp,pts=pts,days=days,km=kmv,e=hi,dif=dif,m=mo,c=cn,r=r,g=g,t=tier,d=first(ex) if ex else disp,w=x['title'],ap=1,b=3,pid=x['pageid'])
    if ex:tr['x']=ex[:700]
    if os.path.exists(f"img/{x['pageid']}.jpg"):tr['ph']=1;tr['pf']=x.get('pageimage','')
    D['treks'].append(tr);tadd.append(disp)
D['v']='batch3-2026-11-28'
json.dump(D,open('/home/claude/pilot/summits-data.json','w'),separators=(',',':'))
print('updated',len(updated),'peaks added',len(added),'treks added',len(tadd))
print('ADDED:',', '.join(added));print('TREKS:',', '.join(tadd))
print('total',len(D['peaks'])+len(D['treks']),'photos',sum(1 for p in D['peaks']+D['treks'] if p.get('ph')))
