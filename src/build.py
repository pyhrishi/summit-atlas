import json,re
D=json.load(open('summits-data.json'))
TX={'peaks':[],'treks':[]}
for k in ('peaks','treks'):
    for e in D[k]:
        x=e.pop('x',None)
        if x and e.get('t')==1:e['x']=x;x=None
        TX[k].append(x or '')
        for f in ('img','pimg','src','ph','v'):e.pop(f,None)
        if e.get('pk'):e['pk']=1
        if x:e['hx']=1
core=json.dumps(D,ensure_ascii=False,separators=(',',':'))
t=open('v2.html').read()
t=t.replace('__FCSS__',open('fcss.css').read()).replace('__FDATA__',open('fdata.js').read()).replace('__FEATURES__',open('climb.js').read()+'\n'+open('features.js').read()+'\n'+open('features2.js').read())
t=t.replace('__LANDW__',open('/home/claude/dl/land110.json').read()).replace('__DATA__',core).replace('__V__',D['v'])
open('index.html','w').write(t);open('test.html','w').write(t)
open('texts.json','w').write(json.dumps(TX,ensure_ascii=False,separators=(',',':')))
open('/tmp/a.js','w').write(re.findall(r'<script>\n(\{.*?)</script>',t,re.S)[-1])
print('html',len(t),'core',len(core),'texts',len(json.dumps(TX)))
