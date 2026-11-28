# Summits (summit-atlas)

Live site: GitHub Pages from `main` (index.html is the whole app).

## index.html is built from src/
- UI code lives in `src/` (v2.html template, fcss.css, fdata.js, climb.js, features.js, features2.js).
- Before you rebuild or edit index.html, pull the latest `main` first. Several sessions work on this repo.
- To refresh index.html after changing src/ or data, run `python tools/rebuild_html.py`. It keeps the data
  already in index.html and renders the current src/ around it.
- Never write index.html from an older copy of src/: that silently undoes UI work already live.
- After a data-only change, check that every src file still appears verbatim in index.html
  (e.g. `python -c "t=open('index.html').read();print(all(open('src/'+f).read() in t for f in ['fcss.css','fdata.js','climb.js','features.js','features2.js']))"`).
- Bump `SHELL` in sw.js when the app shell changes so phones pick it up.
