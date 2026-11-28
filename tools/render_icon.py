import numpy as np, sys
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, zoom, map_coordinates

S = 2048; k = S / 1024
rng = np.random.default_rng(11)
def hexc(h): return np.array([int(h[i:i+2], 16) for i in (1, 3, 5)], float) / 255
def P(pts): return [(x * k, y * k) for x, y in pts]
def mask(pts, blur=0):
    m = Image.new('L', (S, S), 0); ImageDraw.Draw(m).polygon(P(pts), fill=255)
    if blur: m = m.filter(ImageFilter.GaussianBlur(blur * k))
    return np.asarray(m, float) / 255
def noise(shape, base, oct_=5, pers=.55):
    out = np.zeros(shape); a = 1; t = 0
    for o in range(oct_):
        n = base * 2 ** o
        g = rng.standard_normal((n + 3, n + 3))
        out += a * zoom(g, (shape[0] / (n + 3), shape[1] / (n + 3)), order=3)[:shape[0], :shape[1]]; t += a; a *= pers
    return out / t

yy, xx = np.mgrid[0:S, 0:S] / k          # coords in 1024 space
SX, SY = 500, 232                         # summit

# ---------- sky ----------
r = np.hypot(xx - 512, yy - 400) / 720
img = hexc('#202126') * (1 - np.clip(r, 0, 1))[..., None] + hexc('#101113') * np.clip(r, 0, 1)[..., None]
# alpenglow behind the summit (sibling of the 15K globe halo)
g = np.exp(-((xx - SX) ** 2 / (2 * 230 ** 2) + (yy - 330) ** 2 / (2 * 200 ** 2)))
img = img + hexc('#ff6a45') * (0.30 * g)[..., None]
# faint stars
st = rng.random((S, S)) > 0.99988
stars = gaussian_filter(st.astype(float), 0.8 * k) * 9 * np.clip((520 - yy) / 400, 0, 1) * (1 - g)
img = img + np.clip(stars, 0, .5)[..., None] * hexc('#c9d2e0')

def paint(img, m, col):
    return img * (1 - m[..., None]) + col * m[..., None]

# ---------- far range (Lhotse / Nuptse silhouettes) ----------
far = mask([(0, 560), (90, 470), (150, 505), (215, 430), (262, 470), (300, 450), (360, 520),
            (700, 520), (760, 455), (800, 395), (838, 430), (880, 410), (950, 470), (1024, 450), (1024, 1024), (0, 1024)], .6)
fcol = hexc('#2b2f37')[None, None, :] * (1 - 0.35 * np.clip((yy - 400) / 300, 0, 1))[..., None]
img = img * (1 - far[..., None]) + fcol * far[..., None]
# snow caps lit on far peaks
fl = mask([(215, 430), (262, 470), (240, 480), (225, 468), (200, 452)], .5) * .55
fl += mask([(800, 395), (838, 430), (820, 440), (790, 425), (770, 430)], .5) * .55
img = paint(img, np.clip(fl, 0, 1), hexc('#8a93a3'))

# ---------- Everest ----------
left_sky = [(SX, SY), (474, 262), (446, 300), (420, 338), (386, 384), (352, 420), (318, 470), (270, 530), (214, 590), (150, 650), (60, 730), (0, 780)]
right_sky = [(SX, SY), (528, 254), (560, 270), (590, 282), (606, 276), (622, 292), (640, 300), (656, 296), (672, 312),
             (712, 336), (760, 372), (820, 420), (880, 470), (950, 530), (1024, 580)]
body = left_sky[::-1] + right_sky[1:] + [(1024, 1024), (0, 1024)]
M = mask(body, .5)
# the north ridge splits the lit west face from the shadowed north face
ridge = [(SX, SY), (493, 290), (480, 340), (472, 400), (452, 470), (440, 560), (420, 680), (400, 1024)]
lit_poly = left_sky[::-1] + ridge[1:] + [(0, 1024)]
L = mask(lit_poly, .5) * M
D = np.clip(M - L, 0, 1)

h = np.clip((yy - SY) / 600, 0, 1)        # 0 at summit -> 1 lower

# lit face: snow, cool white -> grey with height, alpenglow coral at the top
lit = hexc('#f4f5f7') * (1 - h[..., None] * .55) + hexc('#7d8694') * (h[..., None] * .55)
ag = np.clip(1 - (yy - SY) / 300, 0, 1) ** 1.8
lit = lit * (1 - .75 * ag[..., None]) + hexc('#ff9a72') * (.75 * ag[..., None])
# rock ribs on the lit face, falling diagonally down-left
u = (xx * 0.62 + yy * 0.78); v = (xx * 0.78 - yy * 0.62)
rib = noise((S, S), 14, 4)
ribs = map_coordinates(rib, [np.clip(u * k * .5 % S, 0, S - 1), np.clip(v * k * 3.5 % S, 0, S - 1)], order=1)
ribs = np.clip((ribs - 0.32) * 5, 0, 1) * np.clip((yy - 300) / 120, 0, 1)
lit = lit * (1 - .55 * ribs[..., None]) + hexc('#3a3f49') * (.55 * ribs[..., None])

# shadow (north) face: deep blue-grey with snow-filled couloirs falling down-right
dark = hexc('#4a5568') * (1 - h[..., None]) + hexc('#1d2027') * h[..., None]
u2 = (xx * 0.80 - yy * 0.60); v2 = (xx * 0.60 + yy * 0.80)
gl = noise((S, S), 16, 4)
gul = map_coordinates(gl, [np.clip(v2 * k * .35 % S, 0, S - 1), np.clip(u2 * k * 4.0 % S, 0, S - 1)], order=1)
gul = np.clip((gul - 0.10) * 4.5, 0, 1)
dark = dark * (1 - .6 * gul[..., None]) + hexc('#aab4c4') * (.6 * gul[..., None]) * (1 - .55 * h[..., None])
# the Great Couloir: a clean snow streak from near the summit down the face
gc = np.exp(-(((xx - 540) - (yy - 300) * 0.42) / 16) ** 2) * np.clip((yy - 300) / 30, 0, 1) * np.clip((560 - yy) / 60, 0, 1)
dark = dark * (1 - .3 * gc[..., None]) + hexc('#c3cbd8') * (.3 * gc[..., None])

face = lit * L[..., None] + dark * D[..., None]
# Yellow Band: the tawny limestone stripe below the summit pyramid
yb = np.exp(-(((yy - (322 + (xx - 500) * 0.10))) / 13) ** 2) * (1 + 0.3 * noise((S, S), 20))
yb = np.clip(yb, 0, 1) * 1.0 * M * np.clip(1 - np.abs(xx - 520) / 190, 0, 1)
face = face * (1 - .6 * yb[..., None]) + hexc('#c9a26b') * (.6 * yb[..., None]) * (0.55 + .45 * L[..., None])
# crisp bright rim along the lit summit ridge
rim = np.zeros((S, S)); rd = ImageDraw.Draw(Image.fromarray(rim))
rimI = Image.new('L', (S, S), 0); ImageDraw.Draw(rimI).line(P(left_sky[:7]), fill=255, width=int(3 * k))
rimm = np.asarray(rimI.filter(ImageFilter.GaussianBlur(1.2 * k)), float) / 255 * M
face = face * (1 - .6 * rimm[..., None]) + hexc('#ffd9c8') * (.6 * rimm[..., None])
img = img * (1 - M[..., None]) + face * M[..., None]

# ---------- summit plume ----------
pl = np.zeros((S, S))
t = np.clip((xx - SX) / 430, 0, 1)
cy = SY + 4 + 40 * t ** 1.2 - 14 * np.sin(t * 3.0)
wdt = 5 + 70 * t ** 0.8
band = np.exp(-((yy - cy) / wdt) ** 2) * (xx > SX - 4) * (1 - t) ** 1.1
wisp = 0.6 + 0.6 * noise((S, S), 10)
wispy = map_coordinates(wisp, [np.clip(yy * k, 0, S - 1), np.clip((xx * 0.25 + 300) * k, 0, S - 1)], order=1)
plume = np.clip(band * wispy * 1.05, 0, 0.92)
plume = gaussian_filter(plume, 3.5 * k)
pcol = hexc('#ffffff') * (1 - t[..., None] * .4) + hexc('#ffb59b') * (t[..., None] * .4)
img = img * (1 - plume[..., None]) + pcol * plume[..., None]

# ---------- foreground ridges (Changtse / moraine) ----------
fg = mask([(0, 860), (120, 800), (210, 830), (300, 770), (380, 810), (470, 760), (560, 820), (650, 790), (760, 845),
           (860, 800), (960, 850), (1024, 830), (1024, 1024), (0, 1024)], .6)
fgc = hexc('#17181c')[None, None, :] * (1 + 0.25 * np.clip((900 - yy) / 120, 0, 1))[..., None]
img = img * (1 - fg[..., None]) + fgc * fg[..., None]
# valley mist between Everest and the foreground
mist = np.exp(-((yy - 790) / 55) ** 2) * (0.6 + .4 * noise((S, S), 4)) * 0.22
img = img + mist[..., None] * hexc('#9aa6b8')

img = np.clip(img, 0, 1)
Image.fromarray((img * 255).astype(np.uint8)).save(sys.argv[1] if len(sys.argv) > 1 else 'ev2d.png')
print('ok')
