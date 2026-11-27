"""Download one photo per entry from Wikimedia (runs on GitHub Actions)."""
import json, os, time, urllib.request
from io import BytesIO
from PIL import Image
UA = 'SummitAtlas/1.0 (https://github.com/pyhrishi/summit-atlas; personal hobby project)'
os.makedirs('img', exist_ok=True)
todo = json.load(open('data/photos.json'))
ok = skip = 0
for p in todo:
    out = f"img/{p['pid']}.jpg"
    if os.path.exists(out):
        continue
    for attempt in range(5):
        try:
            req = urllib.request.Request(p['url'], headers={'User-Agent': UA})
            raw = urllib.request.urlopen(req, timeout=60).read()
            im = Image.open(BytesIO(raw)).convert('RGB')
            if im.width > 640:
                im = im.resize((640, round(im.height * 640 / im.width)), Image.LANCZOS)
            im.save(out, 'JPEG', quality=74, optimize=True, progressive=True)
            ok += 1
            break
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(10 * (attempt + 1)); continue
            skip += 1; break
        except Exception:
            skip += 1; break
    time.sleep(0.4)
print('downloaded', ok, 'skipped', skip)
