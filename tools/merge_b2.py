import json,re,math,os
H=json.load(open('data/harvest/b2-india2.json'))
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
def area(lat,lon):
    if lat>34.5 and 76<=lon<=78.2:return 'Karakoram','Karakoram & Central Asia','India (Siachen)' if lon<77.3 or lat>35.3 else 'India'
    if lat>32.3 and lon>=75.8:return 'Ladakh & Zanskar','Himalaya','India'
    if lat>32.3:return 'Himachal & Kashmir','Himalaya','India'
    if 30.9<=lat<=33.2 and lon<79.0:return 'Himachal & Kashmir','Himalaya','India'
    if 28.6<=lat<=31.6 and 77.4<=lon<=81.2:return 'Garhwal & Kumaon','Himalaya','India'
    if 87.9<=lon<=89.2:return 'Kangchenjunga & Sikkim','Himalaya','India'
    if lon>91.5 and lat>26.5:return 'Bhutan & Arunachal','Himalaya','India'
    return None,None,None
existing=D['peaks']+D['treks']
def dup(lat,lon,title):
    for p in existing:
        if p.get('w')==title:return True
        if 'lat' in p and km(lat,lon,p['lat'],p['lon'])<2.5:return True
    return False
SUB=re.compile(r'\b(II|III|IV|South|South West|SW|Massif)\b|^P\. |^Point |NJ9842')
CLASSIC={'Hanuman Tibba','Deo Tibba','Kang Yatze','Mount Kolahoi','Harmukh','Nanda Kot','Dunagiri (mountain)','Hardeol','Pauhunri','Mamostong Kangri','Teram Kangri','Mukut Parbat','Abi Gamin','Bhagirathi Parbat I','Jogin I','Kalanka','Hathi Parbat','Nilgiri Parbat','Reo Purgyil','Mount Gya','Manirang','Mulkila','Shilla (mountain)','Chau Chau Kang Nilda','Indrasan','Shikar Beh','Sunanda Devi','Saraswati Parbat I','Kirat Chuli','Gimmigela Chuli','Rimo Massif','Sri Kailash','Adi Kailash','Om Parvat','Chandrashila','Mount Amarnath','Bethartoli','Jaonli','Mount Friendship','Maiktoli','Panwali Dwar','Rishi Kot','Mana Peak','Nyegyi Kansang','Gori Chen','Khangchengyao','Chomo Yummo','Apharwat Peak','Tharkot'}
EXTRA_E={'Bethartoli':6352,'Jaonli':6632,'Thelu':6002,'Sumeru Parbat':6350,'Mount Friendship':5289}
PK={'Q8502','Q207326','Q8072','Q169358','Q1785071','Q54050'}
added=[]
for t,x in H.items():
    c=co(x);inst=set(x.get('inst') or [])
    if not c or not inst&PK:continue
    lat,lon=c
    if lat<26.5:continue
    e=x.get('elev') or EXTRA_E.get(t)
    if not e:continue
    if SUB.search(t):continue
    if e<5000 and t not in CLASSIC and t not in ('Machoi Peak','Sunset Peak (Jammu and Kashmir)','Tatakooti','Mount Mahadev','Sirbal Peak','Phalut','Nag Tibba','Hatu peak','Lamo Angdang','Gamlang Razi','Mount Frey'):continue
    if t in('Bedni Bugyal','Nag Tibba','Deeba Danda'):continue  # handled as treks
    r,g,cn=area(lat,lon)
    if not r:
        if t=='Gamlang Razi':r,g,cn='Bhutan & Arunachal','Himalaya','India / Myanmar'
        else:continue
    if dup(lat,lon,t):continue
    name=re.sub(r'\s*\((mountain|Ladakh|India|Himalayas|Jammu and Kashmir)\)','',t)
    tier=2 if (t in CLASSIC or e>=7000) else 3
    ex=clean(x.get('extract','') or '')
    p=dict(n=name,lat=round(lat,4),lon=round(lon,4),e=round(e),c=cn,r=r,g=g,t=tier,d=first(ex) if ex else f'{round(e):,} m peak in {r}.',w=x['title'],q=x.get('pageprops',{}).get('wikibase_item',''),v=1,b=2,pid=x['pageid'])
    if ex:p['x']=ex[:700]
    if x.get('prom'):p['pr']=round(x['prom'])
    if os.path.exists(f"img/{x['pageid']}.jpg"):p['ph']=1;p['pf']=x.get('pageimage','')
    D['peaks'].append(p);existing.append(p);added.append(name)
# treks: start point, days, km, highest, difficulty, months, tier, display name
TR={'Dayara Bugyal':((30.83,78.59),4,21,3640,1,'Dec–Mar, May–Jun, Sep–Nov',2,None),
'Rupin Pass':((31.05,77.95),8,52,4650,4,'May–Jun, Sep–Oct',2,None),
'Bhrigu Lake':((32.33,77.20),3,26,4235,2,'Jun–Oct',2,None),
'Triund':((32.24,76.32),2,9,2850,1,'Mar–Jun, Sep–Dec',2,None),
'Tungnath':((30.48,79.20),2,10,3690,1,'Oct–Jun',2,'Chopta–Tungnath–Chandrashila'),
'Tso Moriri':((33.70,77.70),8,100,5450,4,'Jul–Sep',3,'Rumtse to Tso Moriri'),
'Bhaba Pass':((31.65,78.03),6,50,4890,4,'Jul–Sep',2,'Pin Bhaba Pass'),
'Shrikhand Mahadev':((31.47,77.47),5,64,5227,5,'Jul',2,'Shrikhand Mahadev Kailash'),
'Manimahesh Lake':((32.43,76.58),2,26,4080,2,'Jun–Sep',2,'Manimahesh Lake'),
'Milam Glacier':((30.07,80.24),10,110,4000,3,'May–Jun, Sep–Oct',3,'Milam Glacier'),
'Pindari Glacier':((30.02,79.93),6,90,3660,2,'Mar–Jun, Sep–Nov',2,'Pindari Glacier'),
'Kafni Glacier':((30.13,79.96),6,70,3860,2,'Mar–Jun, Sep–Nov',3,'Kafni Glacier'),
'Amarnath Temple':((34.06,75.37),4,46,4600,3,'Jul–Aug',2,'Amarnath Yatra'),
'Gurdwara Hemkund Sahib':((30.617,79.56),3,32,4633,2,'Jun–Oct',2,'Hemkund Sahib'),
'Deoria Tal':((30.50,79.17),1,5,2438,1,'Oct–Jun',2,'Deoria Tal'),
'Kedartal':((30.99,78.94),6,34,4750,4,'May–Jun, Sep–Oct',2,'Kedartal'),
'Dodital':((30.80,78.47),4,44,4150,2,'Apr–Jun, Sep–Nov',3,'Dodital'),
"Auden's Col":((30.99,78.94),13,110,5490,5,'May–Jun, Sep',3,"Auden's Col"),
'Chandra Taal':((32.36,77.62),1,14,4300,1,'Jun–Sep',2,'Chandratal Lake'),
'Prashar Lake':((31.75,77.11),1,16,2730,1,'Mar–Dec',3,'Prashar Lake'),
'Churdhar Sanctuary':((30.83,77.37),2,28,3647,2,'Apr–Jun, Sep–Nov',3,'Churdhar'),
'Kalindi Pass':((30.99,78.94),14,100,5950,5,'Aug–Sep',2,'Kalindi Khal'),
'Indrahar Pass':((32.24,76.32),4,35,4342,3,'May–Jun, Sep–Oct',3,'Indrahar Pass'),
'Phugtal Monastery':((33.38,77.07),3,30,3920,2,'Jun–Sep',3,'Phugtal Gompa'),
'Shinku La':((32.67,77.20),9,120,5040,4,'Jul–Sep',3,'Darcha to Padum via Shinku La'),
'Sar Pass Trek':((32.01,77.31),5,48,4220,3,'May–Jun',2,'Sar Pass'),
'Satopanth Tal':((30.77,79.49),6,48,4600,4,'Jun–Sep',2,'Satopanth Lake'),
'Chanderkhani':((32.10,77.17),4,35,3660,2,'May–Oct',3,'Chanderkhani Pass'),
'Borasu Pass':((31.08,78.19),8,60,5450,4,'Jun–Sep',3,'Borasu Pass'),
'Bedni Bugyal':((30.10,79.62),5,30,3660,2,'Apr–Jun, Sep–Nov',2,'Ali–Bedni Bugyal'),
'Nag Tibba':((30.58,78.17),2,16,3022,1,'Oct–Jun',3,'Nag Tibba'),
'Panwali Kantha Bugyal':((30.53,78.75),5,40,3963,2,'Apr–Jun, Sep–Nov',3,'Panwali Kantha'),
'Dzukou Valley':((25.57,94.11),2,20,2450,1,'Jun–Sep, Oct–Mar',2,'Dzukou Valley'),
'Adi Kailash':((29.85,80.54),12,160,4600,3,'May–Jun, Sep–Oct',2,'Adi Kailash & Om Parvat'),
}
ENDS={"Auden's Col":(30.735,79.067),'Kalindi Pass':(30.744,79.49),'Rupin Pass':(31.42,78.26),'Bhaba Pass':(31.94,77.96),'Shinku La':(33.47,76.88),'Borasu Pass':(31.35,78.44)}
tadd=[]
for t,(st,days,kmv,hi,dif,mo,tier,disp) in TR.items():
    x=H.get(t)
    if not x:continue
    c=co(x)
    if not c:continue
    pts=[list(st),[round(c[0],3),round(c[1],3)]]
    if t in ENDS:pts.append(list(ENDS[t]))
    if t=='Adi Kailash':pts=[list(st),[30.17,80.95],[round(c[0],3),round(c[1],3)]]
    name=disp or t
    if any(p['n']==name for p in D['treks']):continue
    r,g,cn=area(c[0],c[1])
    if t=='Dzukou Valley':r,g,cn='Northeast India','Rest of Asia','India'
    ex=clean(x.get('extract','') or '')
    tr=dict(n=name,pts=pts,days=days,km=kmv,e=hi,dif=dif,m=mo,c=cn,r=r,g=g,t=tier,d=first(ex) if ex else name,w=x['title'],ap=1,b=2,pid=x['pageid'])
    if ex:tr['x']=ex[:700]
    if os.path.exists(f"img/{x['pageid']}.jpg"):tr['ph']=1;tr['pf']=x.get('pageimage','')
    D['treks'].append(tr);tadd.append(name)
D['v']='batch2-2026-11-28'
json.dump(D,open('/home/claude/pilot/summits-data.json','w'),separators=(',',':'))
print('peaks added',len(added),'treks added',len(tadd))
print(', '.join(added));print(', '.join(tadd))
print('photos',sum(1 for p in D['peaks']+D['treks'] if p.get('ph')),'total',len(D['peaks'])+len(D['treks']))
