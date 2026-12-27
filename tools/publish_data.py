"""Write index.html's data and texts.json from data/summits-data.json (the master list).

usage: python tools/publish_data.py            keep the data version
       python tools/publish_data.py <version>  set a new one (phones then refetch data and texts)
Run tools/rebuild_html.py afterwards if src/ changed too.
"""
import copy, json, re, sys

MASTER = 'data/summits-data.json'
D = json.load(open(MASTER, encoding='utf-8'))
if len(sys.argv) > 1:
    D['v'] = sys.argv[1]
    json.dump(D, open(MASTER, 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False)
C, TX = copy.deepcopy(D), {'peaks': [], 'treks': []}
for k in ('peaks', 'treks'):
    for e in C[k]:
        x = e.pop('x', None)
        if x and e.get('t') == 1:
            e['x'], x = x, None
        TX[k].append(x or '')
        for f in ('img', 'pimg', 'src', 'ph', 'v'):
            e.pop(f, None)
        if e.get('pk'):
            e['pk'] = 1
        if x:
            e['hx'] = 1
core = json.dumps(C, ensure_ascii=False, separators=(',', ':'))
html = open('index.html', encoding='utf-8').read()
a, b = 'const DATA=', ';\nconst $=id=>'
i = html.index(a) + len(a)
j = html.index(b, i)
old = json.loads(html[i:j])
html = html[:i] + core + html[j:]
html = html.replace(old['v'], D['v'])
open('index.html', 'w', encoding='utf-8').write(html)
json.dump(TX, open('texts.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('peaks', len(C['peaks']), 'treks', len(C['treks']), 'version', D['v'], 'page', len(html))
