"""Usage: python tools/hero/cutout.py <photo> <depth> <out dir> [touch-up.json] [--portrait]
Cuts the seated person and the chair out of the photo, using its depth map. Runs locally.
Writes person.png (RGBA, photo size) and person-depth.png (8-bit, near = white, outline grown outwards).
With --portrait the photo is head and shoulders before a plain wall, and the files are portrait.png and portrait-depth.png.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

args = [a for a in sys.argv[1:] if a != '--portrait']
portrait = len(args) < len(sys.argv) - 1
photo_path, depth_path, out = args[:3]
polygons = json.load(open(args[3]))['add'] if len(args) > 3 else []
name = 'portrait' if portrait else 'person'
os.makedirs(out, exist_ok=True)
photo = Image.open(photo_path).convert('RGB')
W, H = photo.size
rgb = np.asarray(photo).astype(np.float32) / 255
depth = np.asarray(Image.open(depth_path).convert('L').resize((W, H), Image.BICUBIC)).astype(np.float32)
px = W / (1000 if portrait else 2400)  # sizes below are for a 2400 px wide photo of the whole room
drawn = Image.new('L', (W * 4, H * 4))
for polygon in polygons:
    ImageDraw.Draw(drawn).polygon([(x * 4, y * 4) for x, y in polygon], fill=255)
drawn = np.asarray(drawn.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255

# The empty floor and wall beside the person give each row's own background depth.
if portrait:
    near = depth > 70
else:
    beside = np.r_[int(W * .27):int(W * .32), int(W * .63):int(W * .70)]
    room = nd.gaussian_filter1d(np.median(depth[:, beside], axis=1), 4 * px)
    near = depth - room[:, None] > 13
    near[:, :int(W * .31)] = near[:, int(W * .62):] = False
labels, n = nd.label(near)
person = labels == 1 + int(np.argmax(nd.sum(near, labels, range(1, n + 1))))
person = nd.gaussian_filter(person.astype(np.float32), 2.2 * px) > .5  # no stair steps


def box(a, r):
    return nd.uniform_filter(a, (r, r) + (1,) * (a.ndim - 2), mode='nearest')


def follow_photo(mask, r, eps):
    """Guided filter with the photo as guide: the edge settles on the photo's own edge."""
    guide = np.sqrt(rgb)
    mean, m = box(guide, r), box(mask, r)
    cov = box(guide[..., :, None] * guide[..., None, :], r) - mean[..., :, None] * mean[..., None, :]
    cross = box(guide * mask[..., None], r) - mean * m[..., None]
    a = np.linalg.solve(cov + eps * np.eye(3, dtype=np.float32), cross[..., None])[..., 0]
    b = m - (a * mean).sum(-1)
    return (box(a, r) * guide).sum(-1) + box(b, r)


ys, xs = np.where(person)
top, left, right = ys.min() - int(30 * px), max(xs.min() - int(30 * px), 0), xs.max() + int(30 * px)
full, rgb_full = person, rgb
view = np.s_[max(top, 0):H, left:right]
rgb, person = rgb[view], person[view]
soft = follow_photo(person.astype(np.float32), int(13 * px) | 1, 2e-4)
alpha = np.clip((soft - .12) / .76, 0, 1)
added = drawn[view]
alpha = np.maximum(alpha, added)
full, person = full | (drawn > .5), person | (added > .5)
inside, outside = nd.distance_transform_edt(person), nd.distance_transform_edt(~person)
alpha = np.where(inside > 6 * px, 1, np.where(outside > 7 * px, 0, alpha))

# Remove the old wall and floor from half-covered pixels.
bare = (outside > 5 * px).astype(np.float32)
weight = nd.gaussian_filter(bare, 9 * px) + 1e-4
behind = np.stack([nd.gaussian_filter(rgb[..., c] * bare, 9 * px) / weight for c in range(3)], -1)
a = alpha[..., None]
color = np.where(a > .05, np.clip((rgb - (1 - a) * behind) / np.maximum(a, .25), 0, 1), rgb)
if portrait:  # a rim lit against a dark wall must not turn paler than the skin or hair beside it
    _, (iy, ix) = nd.distance_transform_edt(inside < 5 * px, return_indices=True)
    color = np.minimum(color, np.maximum(rgb, nd.gaussian_filter(rgb[iy, ix], (px, px, 0))))
result = np.zeros((H, W, 4), np.uint8)
result[view] = np.dstack([color, alpha[..., None]]) * 255 + .5
Image.fromarray(result).save(os.path.join(out, f'{name}.png'))

core = nd.binary_erosion(full, iterations=max(1, int(4 * px)))
_, (iy, ix) = nd.distance_transform_edt(~core, return_indices=True)
grown = nd.gaussian_filter(depth[iy, ix], 2.5 * px)
Image.fromarray(np.clip(grown, 0, 255).astype(np.uint8)).save(os.path.join(out, f'{name}-depth.png'))
if portrait:
    sys.exit()
face = grown[int(H * .27):int(H * .35), int(W * .48):int(W * .515)]
print('person', left, max(top, 0), right, ys.max(), 'face depth', round(float(face.mean()) / 255, 3))
