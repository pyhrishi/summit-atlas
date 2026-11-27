import json,os
d=json.load(open('summits-data.json'))
ORDER=['Himalaya','Karakoram & Central Asia','Rest of Asia','Caucasus & Middle East','Alps & Dolomites','Rest of Europe','North America','South America','Africa','Oceania','Polar & remote islands']
for p in d['peaks']+d['treks']:
    p.pop('pk',None)
    if p.get('pid') and os.path.exists(f"img/{p['pid']}.jpg"):p['ph']=1
ents=[p for p in d['peaks']+d['treks'] if p.get('ph') and os.path.exists(f"img/{p['pid']}.jpg")]
ents.sort(key=lambda p:(ORDER.index(p['g']) if p['g'] in ORDER else 99,p['t'],-p['e']))
os.makedirs('packs',exist_ok=True)
pos={};n=0;buf=bytearray();cnt=0
def flush():
    global n,buf,cnt
    if buf:open(f'packs/pack-{n}.jpg','wb').write(buf);n+=1;buf=bytearray();cnt=0
for p in ents:
    if p['pid'] in pos:p['pk']=pos[p['pid']];continue
    b=open(f"img/{p['pid']}.jpg",'rb').read()
    if cnt>=45:flush()
    pos[p['pid']]=[n,len(buf),len(b)];buf+=b;cnt+=1;p['pk']=pos[p['pid']]
flush()
for p in d['peaks']+d['treks']:
    if not p.get('pk'):p.pop('ph',None)
json.dump(d,open('summits-data.json','w'),separators=(',',':'))
print('packs',n,'photos',len(pos),'entries with photo',sum(1 for p in d['peaks']+d['treks'] if p.get('pk')),'total',len(d['peaks'])+len(d['treks']))
