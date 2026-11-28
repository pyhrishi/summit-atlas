import numpy as np, sys
from scipy.ndimage import map_coordinates, gaussian_filter, zoom
from PIL import Image, ImageFilter

S = int(sys.argv[2]) if len(sys.argv) > 2 else 2048                      # supersampled canvas
N = 1400                      # world grid
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 7)

def hexc(h): return np.array([int(h[i:i+2], 16) for i in (1, 3, 5)], float) / 255

# ---------- terrain ----------
xs = np.linspace(-1, 1, N); X, Y = np.meshgrid(xs, xs)   # Y: -1 far, +1 near

def noise(oct_, base=4, pers=.5):
    out = np.zeros((N, N)); a = 1; tot = 0
    for o in range(oct_):
        n = base * 2 ** o
        g = rng.standard_normal((n + 3, n + 3))
        out += a * zoom(g, (N / (n + 3)), order=3)[:N, :N]; tot += a; a *= pers
    return out / tot

def ridged(o):
    n = noise(o, 5, .5); return 1 - np.abs(n) * 2.2

def peak(cx, cy, r, h, rot, sharp=1.35):
    c, s = np.cos(rot), np.sin(rot)
    u = (X - cx) * c - (Y - cy) * s; v = (X - cx) * s + (Y - cy) * c
    d = (np.abs(u) ** 1.05 + np.abs(v) ** 1.05) ** (1 / 1.05) / r   # diamond-ish -> ridges
    return h * np.clip(1 - d, 0, 1) ** sharp

H = (peak(0.02, -0.08, .80, 1.00, .62, 1.05)
     + peak(-.46, .05, .52, .52, .2)
     + peak(.48, -.02, .55, .58, .9)
     + peak(-.2, -.5, .45, .42, .3)
     + peak(.3, .42, .42, .26, .7)
     + peak(-.5, .5, .4, .2, .4))
R = np.hypot(X, Y)
detail = ridged(6)
env = np.clip(H, 0, 1); env = 4 * env * (1 - env) + 0.15
H = H + 0.075 * detail * env + 0.02 * noise(4, 5)
H = gaussian_filter(H, 1.0)
H -= H[R < 1].min(); H /= H.max()

# ---------- shading (world space) ----------
k = 0.55                                   # height exaggeration in normal calc
Hs = gaussian_filter(H, 1.8)
gy, gx = np.gradient(Hs * k, 2 / N)
nrm = np.dstack([-gx, -gy, np.ones_like(H)]); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
L = np.array([-0.80, 0.30, 0.62]); L /= np.linalg.norm(L)      # low sun from the left/back
lam = np.clip((nrm * L).sum(2), 0, 1)
lam = lam * lam * (3 - 2 * lam)
lam = np.clip((lam - .08) / .8, 0, 1)
slope = 1 - nrm[..., 2]
sky = 0.5 + 0.5 * nrm[..., 2]

snowline = 0.40 + 0.08 * noise(5, 5)
snow = np.clip((Hs - snowline) / 0.08, 0, 1) * np.clip((0.55 - slope) / 0.25, 0, 1)
snow = gaussian_filter(snow, .6)

rock_d, rock_l = hexc('#16171b'), hexc('#5f6670')
snow_d, snow_l = hexc('#3b4559'), hexc('#f3f4f6')
coral = hexc('#ff8a65')

sh = lam[..., None] ** 0.9
rock = rock_d + (rock_l - rock_d) * (0.12 + 0.88 * sh) * (0.6 + 0.4 * sky[..., None])
snw = snow_d + (snow_l - snow_d) * (0.08 + 0.92 * sh)
C = rock * (1 - snow[..., None]) + snw * snow[..., None]
# alpenglow: sunlit faces of the high summit turn coral
glow = np.clip((H - 0.66) / 0.2, 0, 1) * np.clip((lam - .35) / .4, 0, 1)
C = C * (1 - .78 * glow[..., None]) + coral * (.78 * glow[..., None]) * (0.75 + .35 * lam[..., None])
C = C * (0.38 + 0.62 * np.clip(H / 0.55, 0, 1) ** 0.8)[..., None]
C = np.clip(C, 0, 1)

# ---------- render: orthographic oblique, voxel-space with search ----------
yaw = np.deg2rad(-18); tilt = np.deg2rad(30)
HZ = 1.45                                  # vertical scale on screen
scale = S * 0.355; cx0, cy0 = S / 2, S * 0.585
W_cols = S
sx = (np.arange(W_cols) - cx0) / scale     # screen x in world units
D = 1100
dd = np.linspace(1.0, -1.0, D)             # near -> far
cy, sy = np.cos(yaw), np.sin(yaw)
SXg, DDg = np.meshgrid(sx, dd)             # (D, cols)
wx = SXg * cy - DDg * sy; wy = SXg * sy + DDg * cy
inside = np.hypot(wx, wy) <= 1.0
ix = (wx + 1) / 2 * (N - 1); iy = (wy + 1) / 2 * (N - 1)
hh = map_coordinates(H, [iy, ix], order=1, mode='nearest')
cols = np.stack([map_coordinates(C[..., c], [iy, ix], order=1, mode='nearest') for c in range(3)], -1)
base = cy0 + DDg * np.sin(tilt) * scale            # screen y of ground point (h=0)
top = base - hh * HZ * np.cos(tilt) * scale
top = np.where(inside, top, np.inf)
Tthick = 0.11 * scale

img = np.zeros((S, S, 3)); alpha = np.zeros((S, S))
P = np.arange(S, dtype=float)
for c in range(W_cols):
    t = top[:, c]
    v = np.isfinite(t)
    if not v.any(): continue
    M = np.minimum.accumulate(t)           # near->far running min (visible horizon)
    idx = np.searchsorted(-M, -P, side='left')   # first sample with M <= p
    # careful: -M is non-decreasing
    ok = idx < D
    i = np.clip(idx, 0, D - 1)
    img[ok, c] = cols[i[ok], c]; alpha[ok, c] = 1
    # side wall below the nearest rim sample
    first = np.argmax(v)
    t0 = t[first]; b0 = base[first, c]
    below = P > t0
    alpha[below & (P > b0 + Tthick), c] = 0
    wall = below & (P <= b0 + Tthick)
    if wall.any():
        f = (P[wall] - t0) / (b0 + Tthick - t0 + 1e-6)
        sxw = sx[c]
        side = 0.55 + 0.45 * np.clip(-sxw * 0.9 + .1, -1, 1)   # left side lit
        strata = 0.92 + 0.08 * np.sin(P[wall] * 0.09 + c * 0.004)
        wc = hexc('#2a2d33') * (1 - f[:, None]) + hexc('#141518') * f[:, None]
        wc = wc * (0.75 + 0.35 * side) * strata[:, None]
        # thin bright lip at the rim
        lip = np.exp(-((P[wall] - t0) / 3.0) ** 2)[:, None]
        wc = wc * (1 - lip * .5) + hexc('#9aa1ab') * lip * .25
        img[wall, c] = wc; alpha[wall, c] = 1

# ---------- background (sibling of 15K Places) ----------
yy, xx = np.mgrid[0:S, 0:S] / S
bg = hexc('#1f2024') * (1 - np.clip(np.hypot(xx - .5, yy - .45) * 1.25, 0, 1)[..., None]) \
   + hexc('#111214') * np.clip(np.hypot(xx - .5, yy - .45) * 1.25, 0, 1)[..., None]
a = Image.fromarray((alpha * 255).astype(np.uint8))
halo = np.asarray(a.filter(ImageFilter.GaussianBlur(S * 0.045)), float) / 255
halo = np.clip(halo * 1.6, 0, 1) * (1 - alpha)
out = bg * (1 - .55 * halo[..., None]) + hexc('#ff6a45') * (.55 * halo[..., None]) * 0.7 + bg * 0
# second wider, softer glow
halo2 = np.asarray(a.filter(ImageFilter.GaussianBlur(S * 0.11)), float) / 255
out = out + hexc('#ff7a55') * (0.22 * halo2 * (1 - alpha))[..., None]
# edge-smoothed composite
am = np.asarray(a.filter(ImageFilter.GaussianBlur(1.2)), float)[..., None] / 255
out = out * (1 - am) + img * am
out = np.clip(out, 0, 1)
Image.fromarray((out * 255).astype(np.uint8)).save(sys.argv[3] if len(sys.argv) > 3 else '/home/claude/logo/master.png')
print('done')
