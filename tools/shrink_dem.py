"""Convert data/trails/*.png terrain (terrarium, fractional metres) to lossless WebP at 1 m steps.

The fraction-of-a-metre channel is noise that cannot be compressed; dropping it cuts each file to about a third
with every height still within half a metre. usage: python tools/shrink_dem.py [folder]
"""
import glob, io, os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image


def heights(im):
    a = np.asarray(im.convert('RGB')).astype(np.float64)
    return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768


def encode(h):
    v = np.clip(np.round(h) + 32768, 0, 65535).astype(np.int64)
    rgb = np.stack([v >> 8, v & 255, np.zeros_like(v)], -1).astype(np.uint8)
    b = io.BytesIO()
    Image.fromarray(rgb).save(b, 'WEBP', lossless=True, quality=100, method=6, exact=True)
    return b.getvalue()


def one(f):
    h = heights(Image.open(f))
    d = encode(h)
    g = heights(Image.open(io.BytesIO(d)))
    assert g.shape == h.shape and np.abs(g - h).max() <= .501, f
    open(f[:-4] + '.webp', 'wb').write(d)
    old = os.path.getsize(f)
    os.remove(f)
    return old, len(d)


if __name__ == '__main__':
    fs = sorted(glob.glob(os.path.join(sys.argv[1] if len(sys.argv) > 1 else 'data/trails', '*.png')))
    with Pool() as p:
        r = p.map(one, fs, chunksize=1)
    print(len(r), 'maps', round(sum(a for a, _ in r) / 1e6, 1), 'MB ->', round(sum(b for _, b in r) / 1e6, 1), 'MB')
