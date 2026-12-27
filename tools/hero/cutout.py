"""Usage: python tools/hero/cutout.py <photo> <depth> <out dir> [touch-up.json] [--portrait | --plain]
Cuts the seated person and the chair out of the photo, using its depth map. Runs locally.
Writes person.png (RGBA, photo size) and person-depth.png (8-bit, near = white, outline grown outwards).
With --plain the photo has a plain backdrop, which gives a cleaner edge than following the photo's own lines.
With --portrait the photo is head and shoulders before a plain wall, and the files are portrait.png and portrait-depth.png.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

args = [a for a in sys.argv[1:] if not a.startswith('--')]
portrait, plain = '--portrait' in sys.argv, '--plain' in sys.argv
photo_path, depth_path, out = args[:3]
touch_up = json.load(open(args[3])) if len(args) > 3 else {}
polygons = touch_up.get('add', [])
name = 'portrait' if portrait else 'person'
os.makedirs(out, exist_ok=True)
photo = Image.open(photo_path).convert('RGB')
W, H = photo.size
rgb = np.asarray(photo).astype(np.float32) / 255
depth = np.asarray(Image.open(depth_path).convert('L').resize((W, H), Image.BICUBIC)).astype(np.float32)
px = W / (1000 if portrait else 2400)  # sizes below are for a 2400 px wide photo of the whole room
drawn = Image.new('L', (W * 4, H * 4))
for polygon in polygons:
    ImageDraw.Draw(drawn).polygon([(x * 4 * px, y * 4 * px) for x, y in polygon], fill=255)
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
if not plain:
    soft = follow_photo(person.astype(np.float32), int(13 * px) | 1, 2e-4)
    alpha = np.clip((soft - .12) / .76, 0, 1)
added = drawn[view]
full, person = full | (drawn > .5), person | (added > .5)
if plain:
    # The depth map only says roughly where the person is; whatever differs from the backdrop there belongs to them.
    rows = np.arange(person.shape[0])[:, None] + view[0].start
    room_for = np.where(rows > H * .9, 3, 9) * px  # no shadow under the soles
    within, beyond = nd.distance_transform_edt(person), nd.distance_transform_edt(~person)
    clear = (beyond > 12 * px).astype(np.float32)
    weight = nd.gaussian_filter(clear, 7 * px)
    mean = np.stack([nd.gaussian_filter(rgb[..., c] * clear, 7 * px) / np.maximum(weight, 1e-4) for c in range(3)], -1)
    _, (iy, ix) = nd.distance_transform_edt(weight < .05, return_indices=True)
    backdrop = mean[iy, ix]
    distance = np.linalg.norm(rgb - backdrop, axis=-1)
    differs = (distance > .13) & ((rows > H * .24) | (rgb.mean(-1) < backdrop.mean(-1)))  # pale wisps over the hair look like smoke
    from_depth = person
    person = ((within > 16 * px) & (distance > .07)) | (differs & (beyond < room_for))
    here = lambda box: np.s_[max(int(box[1] * px) - view[0].start, 0):int(box[3] * px) - view[0].start, int(box[0] * px) - left:int(box[2] * px) - left]
    for box in touch_up.get('dark', []):  # black shoes on a floor with patches of sun
        part = here(box)
        person[part] = (added[part] > .5) | (rgb[part].mean(-1) < .5 * np.maximum(backdrop[part].mean(-1), .4)) & (beyond[part] < 9 * px)
    for box in touch_up.get('drawn', []):  # soles beside their own shadow
        person[here(box)] = added[here(box)] > .5
    for box in touch_up.get('depth', []):  # shiny metal in the colour of the floor
        part = here(box)
        person[part] |= from_depth[part]
    person = nd.binary_closing(person, iterations=int(2 * px))
    person = nd.gaussian_filter(person.astype(np.float32), .8 * px) > .5
    labels, n = nd.label(person)
    person = labels == 1 + int(np.argmax(nd.sum(person, labels, range(1, n + 1))))
    gaps, n = nd.label(~person)  # pinholes in the metal, not the openings under the chair
    person |= np.r_[False, nd.sum(~person, gaps, range(1, n + 1)) < 150 * px * px][gaps]
    full = np.zeros_like(full)
    full[view] = person
inside, outside = nd.distance_transform_edt(person), nd.distance_transform_edt(~person)
if plain:
    # How far each pixel lies from the backdrop towards the person, between the nearest certain colour of either.
    reach = np.where(rows < H * .285, 7, 6) * px * np.ones_like(outside)  # loose hair stands further out
    for box in touch_up.get('dark', []) + touch_up.get('drawn', []):
        reach[here(box)] = 1.2 * px
    sure, clear = inside > 3 * px, outside > reach
    def nearest(where, spread):
        _, (iy, ix) = nd.distance_transform_edt(~where, return_indices=True)
        weight = nd.gaussian_filter(where.astype(np.float32), spread) + 1e-4
        mean = np.stack([nd.gaussian_filter(rgb[..., c] * where, spread) / weight for c in range(3)], -1)
        return mean[iy, ix]
    front, back = nearest(sure, 1.5 * px), nearest(clear, 3 * px)
    step = front - back
    alpha = ((rgb - back) * step).sum(-1) / np.maximum((step ** 2).sum(-1), 4e-3)
    alpha = np.where(sure, 1, np.where(clear, 0, np.clip((alpha - .12) / .72, 0, 1))).astype(np.float32)
else:
    alpha = np.maximum(alpha, added)
    alpha = np.where(inside > 6 * px, 1, np.where(outside > 7 * px, 0, alpha))

# Remove the old wall and floor from half-covered pixels.
bare = (outside > 5 * px).astype(np.float32)
weight = nd.gaussian_filter(bare, 9 * px) + 1e-4
behind = back if plain else np.stack([nd.gaussian_filter(rgb[..., c] * bare, 9 * px) / weight for c in range(3)], -1)
a = alpha[..., None]
color = np.where(a > .05, np.clip((rgb - (1 - a) * behind) / np.maximum(a, .25), 0, 1), rgb)
if portrait or plain:  # a rim must not turn paler than the skin or hair beside it
    _, (iy, ix) = nd.distance_transform_edt(inside < 5 * px, return_indices=True)
    color = np.minimum(color, np.maximum(rgb, nd.gaussian_filter(rgb[iy, ix], (px, px, 0))))
if plain:
    for box in touch_up.get('wisps', []):  # loose hair that shines against the light: keep its glow, not the grey behind it
        part = here(box)
        glow = nd.gaussian_filter((rgb[part] - backdrop[part]) @ np.float32([.6, .5, -.1]), .5 * px)
        h, w = glow.shape
        fade = np.minimum(1, np.minimum(np.minimum(*np.mgrid[:h, :w][::-1]), np.minimum(*np.mgrid[:h, :w][::-1, ::-1, ::-1])) / (6 * px))
        glow = np.clip((glow - .012) / .2, 0, .8) * fade
        weaker = alpha[part] < glow
        color[part] = np.where(weaker[..., None], np.float32([.74, .53, .33]), color[part])
        alpha[part] = np.maximum(alpha[part], glow)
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
