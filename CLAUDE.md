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

## Adding treks in batches (target: about 2,000 treks)
- `data/summits-data.json` is the master list. New treks go at the end: `texts.json` is matched by position.
- On a branch, write `data/batches/<name>/treks.json` (format in `tools/batch.py`) and push `go.json` with a new `at` time.
  The "Trek batch" job route-checks every trek on OpenStreetMap and gathers Wikipedia text and photo candidates.
- Only treks whose `fail` list is empty in `report.json` go in. Look at the photo candidates before choosing any.
  A pass is not enough: check that the start and the end are the right places. A review file can skip, correct or rename treks at merge.
- Back on `main`: `tools/merge_batch.py`, then `tools/publish_data.py <version>`, then `tools/rebuild_html.py`, then bump `SHELL`.
- Keep batch folders off `main`: they hold hundreds of candidate photos and GitHub Pages stops at 1 GB.
- Offline trail maps are lossless WebP in whole metres (`tools/shrink_dem.py`); never write PNG ones again.

## Batches outside India (tools/batch.py by region)
- Use the "Trek batch by region" job (`.github/workflows/batch-regions.yml`). Map extracts per group are in `tools/extracts.json`;
  add a group there for a new region. Each trek in `treks.json` carries `grp`.
- Start it by pushing `data/batches/<name>/go-regions.json`: `{"at": "<new time>", "groups": ["alpsw"], "media": false}`.
  Put trek names in `only.json` to redo just those; delete that file for a full run. Results: `report-<group>.json`.
- `"media": true` collects text and photos for those groups. With `"groups": [], "media": true, "retry": true` it searches again
  for the treks in `photo-retry.json` (`{name: [lat, lon, "search words", ...]}`).
- Stops and starts: `names` plus `ll`. `src: "wiki"` uses the coordinate if no name matches, `src: "fix"` always uses the coordinate.
  Long waymarked trails: give the route's map name in `rel` and the line follows it.
- Before `tools/merge_batch.py`, join the per-group files into `report.json`, `media.json` and `wiki.json` in the batch folder.
- Check Wikipedia extracts for wrong topics (Lusen gave Lüsen, Macun gave a sweet): set `w` to "" for those.
- The site was about 640 MB after Europe. GitHub Pages stops at 1 GB; `img/` and `packs/` (about 240 MB) are not used by the live app.
