"""Make ph/<pid>.webp (720 px) and ph/s/<pid>.webp (360 px) for every entry with a downloaded photo; mark pk=1."""
import json, os, sys
from PIL import Image, ImageOps
path = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/pilot/summits-data.json'
D = json.load(open(path))
os.makedirs('ph/s', exist_ok=True)
made = 0
for e in D['peaks'] + D['treks']:
    pid = e.get('pid')
    if not pid or not os.path.exists(f'img/{pid}.jpg'):
        continue
    if not os.path.exists(f'ph/{pid}.webp'):
        im = ImageOps.exif_transpose(Image.open(f'img/{pid}.jpg')).convert('RGB')
        if im.width > 720:
            im = im.resize((720, round(im.height * 720 / im.width)), Image.LANCZOS)
        im.save(f'ph/{pid}.webp', 'WEBP', quality=70, method=6)
        s = im.copy(); s.thumbnail((360, 360), Image.LANCZOS); s.save(f'ph/s/{pid}.webp', 'WEBP', quality=58, method=6)
        made += 1
    if not e.get('pk'):
        e['pk'] = [0, 0, 0]
    e['ph'] = 1
json.dump(D, open(path, 'w'), separators=(',', ':'), ensure_ascii=False)
print('new webp', made, 'with photo', sum(1 for e in D['peaks'] + D['treks'] if e.get('pk')), 'of', len(D['peaks']) + len(D['treks']))
