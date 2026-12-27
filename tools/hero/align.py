"""Usage: python tools/hero/align.py <new photo> <reference photo> <reference cut-out person.png> <out photo>
Lays a new photo of the same pose exactly over the reference one, at the new photo's own resolution, and gives it
the reference's light: one colour curve for the whole picture, measured on the person. Nothing is redrawn.
"""
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd, optimize

new_path, ref_path, person_path, out = sys.argv[1:5]
new, ref = Image.open(new_path).convert('RGB'), Image.open(ref_path).convert('RGB')
w, h = 1200, round(1200 * ref.height / ref.width)
small = new.resize((w, round(w * new.height / new.width)), Image.BOX)
base = np.asarray(ref.resize((w, h), Image.BOX), np.float64)
person = np.asarray(Image.open(person_path).getchannel('A').resize((w, h), Image.BOX), np.float64) / 255


def edges(rgb):
    return np.sqrt(nd.gaussian_gradient_magnitude(rgb.mean(-1), 2.0))


ys, xs = np.where(person > .5)
yy, xx = np.mgrid[ys.min() - 15:min(ys.max() + 15, h):2, xs.min() - 15:xs.max() + 15:2]
cx, cy = w / 2, h / 2
goal = (edges(base) * (nd.gaussian_filter(person, 3) > .02))[yy, xx]
goal -= goal.mean()
have = edges(np.asarray(small, np.float64))


def miss(p):
    v = nd.map_coordinates(have, [(yy - cy) * p[0] + cy + p[2], (xx - cx) * p[0] + cx + p[1]], order=1)
    v -= v.mean()
    return 1 - (goal * v).sum() / np.sqrt((goal ** 2).sum() * (v ** 2).sum())


fit = min((optimize.minimize(miss, (s, dx, dy), method='Nelder-Mead') for s in (.97, 1, 1.03)
           for dx in (-12, 0, 12) for dy in (-12, 0, 12)), key=lambda r: r.fun)
s, dx, dy = fit.x
print('scale %.4f, moved %.1f and %.1f px of 1200, mismatch %.3f' % (s, dx, dy, fit.fun))
if fit.fun > .35:
    sys.exit('The pose differs too much from the reference: the room and the depth map need matching by hand.')


def lay(width):
    height, q, k = round(width * ref.height / ref.width), width / w, new.width / w
    wide = Image.fromarray(np.pad(np.asarray(new), ((new.height // 20,) * 2, (new.width // 20,) * 2, (0, 0)), 'edge'))
    return wide.transform((width, height), Image.AFFINE, (
        s * k / q, 0, (cx * (1 - s) + dx) * k + new.width // 20, 0, s * k / q, (cy * (1 - s) + dy) * k + new.height // 20,
    ), Image.BICUBIC)


# Light: the same curve per channel for every pixel, from the brightness order of the person in both pictures.
inside = nd.binary_erosion(person > .99, iterations=2)
levels = np.r_[np.linspace(1, 99, 50)]
have, want = np.asarray(lay(w), np.float64)[inside], base[inside]
photo = np.asarray(lay(new.width))
graded = np.empty_like(photo)
for c in range(3):
    x, y = np.percentile(have[:, c], levels), np.percentile(want[:, c], levels)
    curve = np.poly1d(np.polyfit(np.r_[0, x, 255], np.r_[0, y, max(255 * y[-1] / x[-1], y[-1])], 3, w=np.r_[6, np.ones(50), 3]))
    table = np.maximum.accumulate(np.clip(curve(np.arange(256)), 0, 255))
    graded[..., c] = table[photo[..., c]].astype(np.uint8)
    print('RGB'[c], 'at 32, 96, 160, 224:', *table[[32, 96, 160, 224]].round().astype(int))
Image.fromarray(graded).save(out, quality=93, method=6)
