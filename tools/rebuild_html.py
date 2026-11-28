"""Rebuild index.html from src/ without the full data build.

Takes the data placeholders (__V__, __LANDW__, __DATA__) from the current
index.html, using the previous template to find them, and renders the new
src/v2.html around them with the current src css/js.

usage: python tools/rebuild_html.py OLD_TEMPLATE_DIR
  OLD_TEMPLATE_DIR holds the src files index.html was last built from.
"""
import re, sys, os

old_dir = sys.argv[1]
src = os.path.join(os.path.dirname(__file__), '..', 'src')
rd = lambda d, f: open(os.path.join(d, f), encoding='utf-8').read()

old_v2 = rd(old_dir, 'v2.html')
feats = lambda d: rd(d, 'climb.js') + '\n' + rd(d, 'features.js') + '\n' + rd(d, 'features2.js')
fill_old = {'__FCSS__': rd(old_dir, 'fcss.css'), '__FDATA__': rd(old_dir, 'fdata.js'), '__FEATURES__': feats(old_dir)}
for k, v in fill_old.items():
    old_v2 = old_v2.replace(k, v)

html = open('index.html', encoding='utf-8').read()
parts = re.split(r'(__V__|__LANDW__|__DATA__)', old_v2)
vals, pos = {}, 0
assert html.startswith(parts[0])
pos = len(parts[0])
for i in range(1, len(parts), 2):
    name, nxt = parts[i], parts[i + 1]
    end = html.find(nxt[:4000], pos) if nxt else len(html)
    assert end >= 0, name
    vals[name] = html[pos:end]
    pos = end + len(nxt)
assert pos == len(html), (pos, len(html))

t = rd(src, 'v2.html')
t = t.replace('__FCSS__', rd(src, 'fcss.css')).replace('__FDATA__', rd(src, 'fdata.js')).replace('__FEATURES__', feats(src))
for k, v in vals.items():
    t = t.replace(k, v)
open('index.html', 'w', encoding='utf-8').write(t)
print('index.html', len(t), {k: len(v) for k, v in vals.items()})
