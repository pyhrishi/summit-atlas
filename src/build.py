import base64,re
t=open('v2.html').read()
t=t.replace('__FCSS__',open('fcss.css').read()).replace('__FDATA__',open('fdata.js').read()).replace('__FEATURES__',open('features.js').read())
t=t.replace('__LANDW__',open('/home/claude/dl/land110.json').read()).replace('__DATA__',open('summits-data.json').read()).replace('__TOPO__','data:image/png;base64,'+base64.b64encode(open('/home/claude/dl/topo2048.png','rb').read()).decode())
open('index.html','w').write(t)
open('test.html','w').write(t.replace('https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js','node_modules/three/build/three.min.js'))
open('/tmp/a.js','w').write(re.findall(r'<script>\n(\{.*?)</script>',t,re.S)[-1])
print(len(t))
