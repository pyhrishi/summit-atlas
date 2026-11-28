"""Rebuild index.html from src/ without the full data build.

Keeps the data already in index.html (version, land outline, peak/trek data) and
renders the current src/v2.html, css and js around it.

usage: python tools/rebuild_html.py
"""
import re, os

src = os.path.join(os.path.dirname(__file__), '..', 'src')
rd = lambda f: open(os.path.join(src, f), encoding='utf-8').read()
html = open('index.html', encoding='utf-8').read()

def between(a, b):
    i = html.index(a) + len(a)
    j = html.index(b, i)
    return html[i:j]

vals = {
    '__V__': re.search(r'texts\.json\?v=([^"]+)"', html).group(1),
    '__LANDW__': between('const LANDW=(', ').geometry;'),
    '__DATA__': between('const DATA=', ';\nconst $=id=>'),
}
t = rd('v2.html')
t = t.replace('__FCSS__', rd('fcss.css')).replace('__FDATA__', rd('fdata.js')).replace(
    '__FEATURES__', rd('climb.js') + '\n' + rd('features.js') + '\n' + rd('features2.js'))
for k, v in vals.items():
    assert k in t, k
    t = t.replace(k, v)
open('index.html', 'w', encoding='utf-8').write(t)
print('index.html', len(t), {k: len(v) for k, v in vals.items()})
