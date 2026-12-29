"""Richtung B: macht aus den Render-Paessen einen Zweifarbendruck mit Goldton.

Aufruf:  python tusche.py eingabe.exr ausgabe.png [breite]
"""
import sys

import numpy as np
import OpenEXR
from PIL import Image, ImageFilter

src, out = sys.argv[1:3]
ch = {}
for part in OpenEXR.File(src, separate_channels=True).parts:
    ch.update(part.channels)


def get(suffix):
    for k in ch:
        if k.endswith(suffix):
            return np.asarray(ch[k].pixels, dtype=np.float32)
    raise KeyError(suffix + " " + str(list(ch)))


def rgb(p):
    return np.stack([get(f"{p}.{c}") for c in "RGB"], -1)


comb, alb = rgb("Combined"), rgb("Diffuse Color")
nrm = np.stack([get(f"Normal.{c}") for c in "XYZ"], -1)
z = np.minimum(get("Depth.Z") if any(k.endswith("Depth.Z") for k in ch) else get("Depth.V"), 400)
idx = get("Object Index.X") if any(k.endswith("Object Index.X") for k in ch) else get("Object Index.V")
h, w = z.shape
hexv = lambda s: np.array([int(s[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
INK, PAPER, TEAL, TEAL_L, GOLD, GOLD_D = map(hexv, ("#17191D", "#F4EAD3", "#3E8C90", "#A9C9C1", "#FFBE14", "#D98A00"))
alb_s = np.where(alb <= .0031308, alb * 12.92, 1.055 * np.maximum(alb, 1e-6) ** (1 / 2.4) - .055)
sky = z > 390
L = comb.mean(-1) / np.maximum(alb.mean(-1), .02)
n = max(1, round(w / 1600))     # Rauschen der wenigen Strahlen glaetten
L = np.minimum(L, 4)
L = sum(np.roll(L, (dy, dx), (0, 1)) for dy in range(-n, n + 1) for dx in range(-n, n + 1)) / (2 * n + 1) ** 2
lit = np.clip(L / np.percentile(L[~sky], 80), 0, 1.3)
gold = (alb_s[..., 0] > .7) & (alb_s[..., 2] < .35) & ~sky

# Raster: 45 Grad, wirkt nur im Schatten
yy, xx = np.mgrid[0:h, 0:w]
per = w / 210
u, v = (xx + yy) / per * np.pi / 1.414, (xx - yy) / per * np.pi / 1.414
dots = (np.cos(u) * np.cos(v) + 1) / 2
shadow = lit < .42
img = alb_s.copy()
light = alb_s.mean(-1) > .45
img[shadow & light & (dots > .46)] = TEAL
img[shadow & light & (dots <= .46)] = TEAL_L
mid = ~light & (alb_s.mean(-1) > .2)
img[shadow & mid] = TEAL * .62 + INK * .38
img[shadow & mid & (dots > .7)] = INK
img[gold] = GOLD
img[gold & (lit < .45)] = GOLD_D
img[gold & (lit > 1.16)] = GOLD * .5 + .5
# Himmel: Papier mit Strahlenkranz hinter der Bank
cx, cy = w * .215, h * .16
ang = np.arctan2(yy - cy, xx - cx)
ray = (np.sin(ang * 22) > .25)
fade = np.hypot(xx - cx, yy - cy) / w
img[sky] = PAPER
img[sky & ray & (dots < np.clip(fade * 1.5, 0, .55) + .12)] = TEAL_L


# Tuschelinien aus Tiefe, Normalen und Objektkanten
def diff(a, r):
    d = np.zeros((h, w), np.float32)
    for dy, dx in ((0, r), (r, 0)):
        q = np.abs(a - np.roll(a, (dy, dx), (0, 1)))
        d = np.maximum(d, q if q.ndim == 2 else q.sum(-1))
    return d


rel = diff(z, 1) / np.maximum(z, 1)
hard = rel > .035
ids = (diff(idx, 1) > 0)
crease = diff(nrm, 1) > .85
near = np.clip((26 - z) / 18, 0, 1)
bigz = (diff(z, 1) > .55)
line_far = (hard | (ids & (z < 60) & ~gold)) & ~sky | (hard & sky)
line = np.zeros((h, w), bool)


def grow(m, r):
    im = Image.fromarray((m * 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.MaxFilter(2 * r + 1))) > 0


k = w / 3200
noisew = .75 + .5 * (np.sin(xx / (90 * k)) * np.sin(yy / (70 * k)) * .5 + .5)
gold_in = gold & ~grow(~gold, max(1, round(3 * k)))
line |= line_far & ~gold_in
line |= crease & (z < 24) & ~gold
thick = grow((bigz & (z < 20)) & ~gold_in, max(1, round(4 * k * 1.0)))
line2 = grow(line & (z < 30), max(1, round(2 * k))) | line | thick
coins = (diff(idx * 0 + nrm[..., 2], 1) > .5) | (rel > .006)
line2 |= gold & grow(coins & gold, max(1, round(1 * k))) & (z < 16)
dark = (np.abs(alb_s - INK).sum(-1) < .12) & ~sky
inner = dark & ~grow(~dark, max(1, round(5 * k)))     # Schwarz auf Schwarz: helle Innenlinie
img[line2] = INK
img[inner] = INK
img[inner & grow((line_far | crease) & (z < 24), max(1, round(1.6 * k)))] = PAPER
tail = np.abs(alb_s - hexv("#F4EAB0")).sum(-1) < .06
img[grow(tail, max(1, round(1 * k)))] = PAPER
im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
wout = int(sys.argv[3]) if len(sys.argv) > 3 else w // 2
im.resize((wout, wout * h // w), Image.LANCZOS).save(out)
print("fertig", out)
