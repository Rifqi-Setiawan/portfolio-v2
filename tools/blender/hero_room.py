"""The hero's room, seen from the camera of the seated photo. One unit is one metre.
blender -b --factory-startup -P tools/blender/hero_room.py -- <out dir> [--draft] [--close]
Writes plate.png (room with the person's shadow, no person), depth-back.png and front.png (RGBA foreground).
With --close it writes only close.png: the part of the same picture that the zoom to About ends on, in full sharpness.
The floor point under the chair's front leg is the origin; the camera sits 4.97 m in front of it.
"""
import math
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import kit
from kit import *
from mathutils import Vector

out, draft = args()
kit.W, kit.H = 2400, 1351
sc = start(220, draft)
random.seed(4)
CAM = Vector((0, -4.97, 1.2))
LEFT, BACK, RIGHT, TOP = -2.12, 3.1, 3.2, 3.3

# ---- materials ----
plaster = principled('plaster', (.12, .07, .042), .88)
nt = plaster.node_tree
patches = noise(nt, .9, 9, .62, .5)
tone = ramp(nt, [(.3, (.07, .045, .031)), (.55, (.115, .076, .053)), (.75, (.165, .112, .08))])
nt.links.new(patches.outputs[0], tone.inputs[0])
nt.links.new(tone.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
bump(nt, noise(nt, 7, 8, .65).outputs[0], .25, .02)
floor_wood = [wood(f'floor {i}', *[tuple(c * k for c in col) for col in ((.062, .028, .014), (.125, .06, .031), (.21, .108, .058))],
                   scale=.9, along='x', rough=.33, coat=.35) for i, k in enumerate((.72, .9, 1.05, 1.22))]
walnut = wood('walnut', (.05, .022, .01), (.12, .055, .024), (.2, .1, .046), along='x', rough=.4)
steel = principled('steel', (.012, .011, .01), .45, .6)
brass = principled('brass', (.6, .36, .13), .3, 1.)
clay = principled('clay', (.33, .13, .062), .75)
cream = principled('cream', (.5, .4, .28), .6)
dark = principled('dark', (.012, .01, .009), .5)


def box(name, x0, x1, y0, y1, z0, z1, mat, bevel=.006, parent=None):
    me = bpy.data.meshes.new(name)
    v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    me.from_pydata(v, [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    return smooth(add(name, me, mat, parent), bevel, 2)


# ---- shell ----
y, row = -5.4, 0
while y < BACK:
    x = LEFT - 1 - random.random() * 1.6
    while x < RIGHT + .4:
        length = random.uniform(1.2, 2.3)
        box('board', x + .0015, x + length - .0015, y + .0015, y + .1385, -.03, random.uniform(-.0008, 0), random.choice(floor_wood), .0015)
        x += length
    y += .14
    row += 1
DOOR = (.78, 1.42, 2.15)  # an opening in the back wall towards a second, lit room
box('back left', LEFT, DOOR[0], BACK, BACK + .16, 0, TOP, plaster, .004)
box('back right', DOOR[1], RIGHT + .2, BACK, BACK + .16, 0, TOP, plaster, .004)
box('back over', DOOR[0], DOOR[1], BACK, BACK + .16, DOOR[2], TOP, plaster, .004)
box('right', RIGHT, RIGHT + .1, -5.4, BACK, 0, TOP, plaster, .004)
box('ceiling', LEFT - .2, RIGHT + .2, -5.4, BACK + 3, TOP, TOP + .1, plaster, .004)
for x0, x1 in ((LEFT, DOOR[0]), (DOOR[1], RIGHT)):
    box('skirting', x0, x1, BACK - .018, BACK, 0, .1, walnut, .004)
for x in (DOOR[0] - .05, DOOR[1]):
    box('jamb', x, x + .05, BACK - .02, BACK + .17, 0, DOOR[2] + .05, walnut, .004)
box('lintel', DOOR[0] - .05, DOOR[1] + .05, BACK - .02, BACK + .17, DOOR[2], DOOR[2] + .05, walnut, .004)
# second room
box('far floor', -.6, 3.4, BACK, BACK + 3.2, -.04, -.002, floor_wood[2], .002)
box('far wall', -.6, 3.4, BACK + 2.4, BACK + 2.5, 0, TOP, plaster, .004)

# ---- left wall: a steel window from sill to ceiling ----
Y0, Y1, SILL, HEAD = -2.6, 2.62, .78, 3.02
box('under window', LEFT - .16, LEFT, -5.4, BACK + .15, 0, SILL, plaster, .006)
box('over window', LEFT - .16, LEFT, -5.4, BACK + .15, HEAD, TOP, plaster, .006)
box('pier back', LEFT - .16, LEFT, Y1, BACK + .15, SILL, HEAD, plaster, .006)
box('pier front', LEFT - .16, LEFT, -5.4, Y0, SILL, HEAD, plaster, .006)
box('sill', LEFT - .17, LEFT + .16, Y0 - .05, Y1 + .05, SILL - .035, SILL, walnut, .006)
cols, rows_ = 9, 4
for i in range(cols + 1):
    y = Y0 + (Y1 - Y0) * i / cols
    w = .026 if i % 3 == 0 else .012
    box('mullion', LEFT - .1, LEFT - .06, y - w, y + w, SILL, HEAD, steel, .003)
for j in range(rows_ + 1):
    z = SILL + (HEAD - SILL) * j / rows_
    box('bar', LEFT - .1, LEFT - .06, Y0, Y1, z - .012, z + .012, steel, .003)
outside = add('outside', None, None)
bpy.data.objects.remove(outside)
me = bpy.data.meshes.new('garden')
me.from_pydata([(LEFT - 2.6, -7, -4), (LEFT - 2.6, 30, -4), (LEFT - 2.6, 30, 9), (LEFT - 2.6, -7, 9)], [], [(0, 1, 2, 3)])
sky = add('garden', me, garden('garden', [(.34, (.05, .028, .008)), (.45, (.26, .13, .035)), (.55, (.8, .46, .18)), (.7, (1, .74, .42))], .75, .5))
pane = box('pane', LEFT - .09, LEFT - .07, Y0, Y1, SILL, HEAD, dark, 0)  # depth pass only: the view outside moves with the window
pane.hide_render = True
sky.visible_shadow = sky.visible_diffuse = False


# ---- plants ----
def leaf_mesh(length, width, split=0, fold=.25, droop=.35):
    """A blade along +y, folded on its midrib; `split` cuts notches like a monstera."""
    n = 18
    verts, faces = [], []
    for i in range(n + 1):
        t = i / n
        half = width / 2 * (math.sin(math.pi * min(1, t * 1.02) ** .72) ** .8 if 0 < t < 1 else 0)
        if split and .2 < t < .95 and i % 3 == 0:
            half *= 1 - split
        z = -droop * length * t * t
        for s in (-1, 0, 1):
            verts.append((s * half, length * t, z + abs(s) * half * fold))
    for i in range(n):
        for s in (0, 1):
            a = i * 3 + s
            faces.append((a, a + 1, a + 4, a + 3))
    me = bpy.data.meshes.new('leaf')
    me.from_pydata(verts, [], faces)
    for p in me.polygons:
        p.use_smooth = True
    return me


def leaf_material(name, color, glow):
    m = principled(name, color, .42, Coat_Weight=.2)
    nt = m.node_tree
    thin, mix = nt.nodes.new('ShaderNodeBsdfTranslucent'), nt.nodes.new('ShaderNodeMixShader')
    thin.inputs[0].default_value = (*glow, 1)
    mix.inputs[0].default_value = .42
    nt.links.new(nt.nodes['Principled BSDF'].outputs[0], mix.inputs[1])
    nt.links.new(thin.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes['Material Output'].inputs[0])
    return m


greens = [leaf_material('leaf a', (.03, .055, .016), (.2, .19, .035)), leaf_material('leaf b', (.042, .068, .022), (.25, .2, .04)),
          leaf_material('leaf c', (.024, .042, .016), (.15, .14, .03))]


def leaf(shape, base, heading, lift, size, mat, roll=0):
    o = bpy.data.objects.new('leaf', shape)
    sc.collection.objects.link(o)
    if not shape.materials:
        shape.materials.append(mat)
    o.material_slots[0].link = 'OBJECT'
    o.material_slots[0].material = mat
    o.location, o.scale = base, (size,) * 3
    o.rotation_euler = (math.radians(lift), math.radians(roll), math.radians(heading))
    return o


MONSTERA, FICUS, FERN = leaf_mesh(.42, .36, .42, .16, .5), leaf_mesh(.24, .115, 0, .22, .3), leaf_mesh(.16, .035, 0, .3, .5)
soil = principled('soil', (.03, .018, .01), .95)


def pot(loc, r, h, mat):
    lathe('pot', [(0, 0), (r * .74, 0), (r * .8, .01), (r, h - .03), (r * 1.06, h - .03), (r * 1.06, h), (r * .93, h), (r * .9, h - .05), (0, h - .05)], mat, None, loc)
    lathe('soil', [(0, h - .045), (r * .92, h - .045)], soil, None, loc)


def monstera(loc, count, reach, pot_h):
    for i in range(count):
        a = i * 137.5 + random.uniform(-15, 15)
        up = random.uniform(.35, 1.0)
        r = reach * (1.15 - up * .55) * random.uniform(.75, 1.1)
        tip = Vector(loc) + Vector((-math.sin(math.radians(a)) * r, math.cos(math.radians(a)) * r, pot_h + up * reach * 1.55))
        root = Vector(loc) + Vector((0, 0, pot_h - .05))
        mid = root.lerp(tip, .5) + Vector((0, 0, reach * .28))
        tube('stem', [root, mid, tip], .006, greens[2])
        leaf(MONSTERA, tip, a, random.uniform(-5, 30), random.uniform(.7, 1.1), random.choice(greens), random.uniform(-18, 18))


def tree(loc, height, pot_h, count, spread_):
    base = Vector(loc) + Vector((0, 0, pot_h - .05))
    trunks = [[base, base + Vector((.04, 0, height * .45)), base + Vector((-.05, .03, height))],
              [base, base + Vector((-.1, .04, height * .4)), base + Vector((-.22, .06, height * .82))]]
    for t in trunks:
        tube('trunk', t, .014, walnut)
    for i in range(count):
        t = random.choice(trunks)
        k = random.uniform(.35, 1)
        p = t[0].lerp(t[2], k)
        a = random.uniform(0, 360)
        d = spread_ * random.uniform(.15, 1) * (1.2 - .5 * k)
        p = p + Vector((-math.sin(math.radians(a)) * d, math.cos(math.radians(a)) * d, random.uniform(-.08, .12)))
        leaf(FICUS, p, a + random.uniform(-50, 50), random.uniform(-35, 40), random.uniform(.7, 1.15), random.choice(greens), random.uniform(-30, 30))


pot((-1.62, 2.62, 0), .19, .34, clay)
tree((-1.62, 2.62, 0), 1.6, .34, 190, .36)
pot((-1.08, 2.45, 0), .14, .25, cream)
monstera((-1.08, 2.45, 0), 13, .36, .25)
for y, k in ((.75, .85), (1.3, 1.), (2.05, .8)):
    pot((LEFT + .06, y, SILL), .07 * k, .12 * k, random.choice((clay, cream)))
    for i in range(26):
        a = i * 137.5
        leaf(FERN, (LEFT + .06, y, SILL + .11 * k), a, random.uniform(10, 75), k * random.uniform(.9, 1.6), random.choice(greens))

# ---- right side: desk, screen, lamp, stool ----
DX0, DX1, DY0, DY1, DZ = 1.36, 3.0, 1.5, 2.2, .76
box('desk top', DX0, DX1, DY0, DY1, DZ - .035, DZ, walnut, .006)
for x in (DX0 + .2, DX1 - .2):
    for y0, y1 in ((DY0 + .06, DY0 + .2), (DY1 - .06, DY1 - .2)):
        tube('trestle', [(x, y1, DZ - .03), (x, y0, 0)], .016, steel)
    tube('rail', [(x, DY0 + .1, .24), (x, DY1 - .1, .24)], .01, steel)
screen = empty((1.9, 1.95, DZ), (0, 0, -16))
slab('foot', .24, .18, .012, .02, dark, screen, bevel=.003)
box('neck', -.025, .025, .03, .05, 0, .24, dark, .004, screen)
box('monitor', -.34, .34, 0, .028, .13, .53, dark, .006, screen)
box('display', -.325, .325, -.002, 0, .145, .515, emitter('screen', (.05, .035, .028), .35), 0, screen)
inks = [emitter(f'ink {i}', c, .55) for i, c in enumerate(((.8, .45, .2), (.55, .42, .3), (.32, .36, .26), (.6, .24, .12)))]
z, indent = .495, 0
while z > .165:  # an editor with a few lines of nothing in particular
    indent = max(0, min(3, indent + random.choice((-1, 0, 0, 1))))
    x = -.29 + indent * .03
    if random.random() < .88:
        for _ in range(random.randint(1, 4)):
            w = random.uniform(.025, .11)
            if x + w > .16:
                break
            box('word', x, x + w, -.004, -.002, z - .0045, z, random.choice(inks), 0, screen)
            x += w + .012
    z -= .0145
slab('keyboard', .4, .13, .014, .02, dark, None, (1.82, 1.7, DZ), (0, 0, -12), .003)
for i, (w, d, c) in enumerate(((.23, .16, (.28, .075, .03)), (.21, .15, (.42, .31, .18)), (.19, .14, (.05, .07, .05)))):
    slab('book', w, d, .028, .004, principled(f'book {i}', c, .7), None, (2.36, 1.72, DZ + i * .029), (0, 0, 8 - i * 9), .002)
lathe('mug', [(0, 0), (.036, 0), (.04, .006), (.04, .09), (.036, .09), (.034, .01), (0, .008)], cream, None, (1.52, 1.72, DZ))
lamp = Vector((2.52, 1.98, DZ))
slab('lamp foot', .15, .15, .018, .074, brass, None, lamp, bevel=.004)
tube('lamp arm', [lamp, lamp + Vector((.02, 0, .3)), lamp + Vector((-.05, -.02, .52)), lamp + Vector((-.2, -.05, .5))], .007, brass)
shade = lathe('shade', [(.018, .1), (.03, .1), (.05, .07), (.095, 0), (.092, 0), (.046, .068), (.02, .092)], brass, None, lamp + Vector((-.22, -.055, .4)))
shade.rotation_euler = (math.radians(8), math.radians(14), 0)
bulb = ball('bulb', .03, emitter('bulb', (1, .66, .36), 60))
bulb.location = lamp + Vector((-.215, -.055, .43))
stool = Vector((1.72, 1.02, 0))
lathe('stool', [(0, .6), (.15, .6), (.165, .608), (.165, .628), (.15, .636), (0, .636)], walnut, None, stool)
for i in range(4):
    a = math.radians(45 + i * 90)
    tube('leg', [stool + Vector((math.cos(a) * .11, math.sin(a) * .11, .61)), stool + Vector((math.cos(a) * .19, math.sin(a) * .19, 0))], .012, walnut)
ring('stool ring', .155, .007, walnut, stool + Vector((0, 0, .25)))

# shelves above the desk
for z in (1.62, 2.06):
    box('shelf', 1.62, 3.05, BACK - .24, BACK - .01, z, z + .028, walnut, .004)
    for x in (1.75, 2.9):
        box('bracket', x - .01, x + .01, BACK - .2, BACK, z - .1, z, steel, .003)
    x = 1.68
    while x < 2.98:
        if random.random() < .24:
            x += random.uniform(.07, .2)
            continue
        w, h = random.uniform(.018, .042), random.uniform(.17, .27)
        c = random.choice(((.2, .06, .03), (.34, .25, .15), (.05, .06, .045), (.13, .075, .04), (.27, .14, .055)))
        box('spine', x, x + w - .002, BACK - .2, BACK - .05, z + .028, z + .028 + h, principled('spine', c, .75), .002)
        x += w
pot((2.3, BACK - .12, 2.088), .06, .1, clay)
for i in range(34):
    a = random.uniform(0, 360)
    drop = random.uniform(0, .42)
    leaf(FERN, (2.3 - math.sin(math.radians(a)) * .08 + random.uniform(-.05, .05), BACK - .17 - random.uniform(0, .05), 2.19 - drop), a, random.uniform(-60, 30), random.uniform(.5, .9), random.choice(greens))

# frames on the back wall, left of the head: quiet abstract prints
for x, z, w, h, c in ((-.66, 1.62, .4, .54, (.34, .17, .08)), (.42, 1.86, .3, .3, (.24, .18, .12))):
    box('frame', x - w / 2, x + w / 2, BACK - .03, BACK, z - h / 2, z + h / 2, walnut, .004)
    box('mat', x - w / 2 + .02, x + w / 2 - .02, BACK - .032, BACK - .03, z - h / 2 + .02, z + h / 2 - .02, principled('mat', (.36, .29, .21), .9), 0)
    box('print', x - w / 2 + .07, x + w / 2 - .07, BACK - .034, BACK - .032, z - h / 2 + .08, z + h / 2 - .07, principled('print', c, .9), 0)
# far room: a paper lantern and a low cabinet, seen through the doorway
lantern = ball('lantern', .15, emitter('lantern', (1, .5, .2), .62))
nt = lantern.active_material.node_tree
edge = nt.nodes.new('ShaderNodeLayerWeight')
edge.inputs[0].default_value = .35
paper = ramp(nt, [(0, (1, .62, .3)), (.55, (.8, .36, .13)), (1, (.3, .1, .03))])
nt.links.new(edge.outputs['Facing'], paper.inputs[0])
nt.links.new(paper.outputs[0], next(n for n in nt.nodes if n.type == 'EMISSION').inputs[0])
lantern.location = (1.2, BACK + 1.5, 1.72)
tube('cord', [(1.2, BACK + 1.5, 1.9), (1.2, BACK + 1.5, TOP)], .004, dark)
box('cabinet', .7, 2.2, BACK + 2.0, BACK + 2.38, .1, .72, walnut, .01)
pot((1.55, BACK + 2.15, .72), .09, .2, cream)
for i in range(18):
    leaf(FICUS, (1.55, BACK + 2.15, .92), i * 137.5, random.uniform(30, 80), random.uniform(.9, 1.5), random.choice(greens))

# ---- stand-in: only its shadow and reflection are seen ----
before = set(sc.objects)
body = principled('body', (.02, .014, .011), .8)


def limb(a, b, r):
    tube('limb', [a, Vector(a).lerp(Vector(b), .5), b], r, body)


def at(px_, py_, y):
    """Scene point at depth y that the photo shows at pixel (px_, py_) of its 1600 px version."""
    k = (y - CAM.y) / 2022
    return Vector((CAM.x + (px_ - 800) * k, y, CAM.z - (py_ - 350) * k))


def ground(px_, py_):
    return at(px_, py_, CAM.y + CAM.z * 2022 / (py_ - 350))


for foot, toe, side, knee in (((636, 826), (548, 835), (590, 838), (608, 560)), ((745, 848), (690, 859), (720, 860), (815, 590))):
    f, t = ground(*foot), ground(*toe)
    for lift, wide in ((.03, .036), (.065, .04)):
        limb(f + Vector((0, .05, lift)), t + Vector((.03, .05, lift)), wide)
        limb(f + Vector((0, .12, lift)), t + Vector((.05, .11, lift)), wide)
    f = f + Vector((0, .06, .04))
    k = at(*knee, -.12)
    limb(f + Vector((0, 0, .06)), k, .07)
    limb(k, at(770, 620, .4), .085)
limb(at(790, 610, .42), at(795, 380, .4), .19)
limb(at(735, 400, .4), at(695, 540, .1), .065)
limb(at(860, 400, .4), at(860, 560, .12), .065)
head = ball('head', .115, body)
head.location = at(796, 265, .38)
seat = [(662, 0, .012), (924, .05, .012)]
legs = [((663, 655), (646, 790), -.0), ((857, 665), (855, 838), .0), ((930, 655), (948, 802), .42), ((710, 670), (722, 760), .45)]
for (x0, y0), (x1, y1), y in legs:
    b = ground(x1, y1)
    a = at(x0, y0, b.y)
    limb(a, b, .011)
box('seat', at(662, 650, 0).x, at(925, 650, .3).x, 0, .42, .44, .46, body, .004)
box('rest', at(915, 500, .42).x, at(950, 500, .42).x, .36, .42, .62, .86, body, .004)
for o in set(sc.objects) - before:
    o.visible_camera = False

# ---- foreground: leaves close to the lens, rendered on their own ----
before = set(sc.objects)


def close_leaves(px_, py_, y, count, heading, spread_, size, lift):
    for i in range(count):
        p = at(px_, py_, y) + Vector((random.uniform(-.05, .05), random.uniform(-.12, .12), random.uniform(-.03, .03)))
        leaf(FICUS, p, heading + random.uniform(-spread_, spread_), lift + random.uniform(-28, 28), size * random.uniform(.8, 1.25), random.choice(greens), random.uniform(-50, 50))


close_leaves(-120, -80, -3.45, 18, -120, 50, .74, -40)
close_leaves(1720, 990, -3.45, 20, 55, 45, .85, 50)
front = set(sc.objects) - before

# ---- light ----
ambient((.8, .62, .5), .04)
s = sun((.86, .24, -.5), 15.5, (1, .66, .38), 3.6)
fill = area((LEFT + .25, 0, 1.9), (0, .4, .9), 2.2, 22, (1, .7, .46))
fill.visible_glossy = False
area((1.4, BACK + 1.2, 2.9), (1.4, BACK + 1.6, 0), 1.2, 9, (1, .66, .38))
area(lamp + Vector((-.22, -.06, .4)), lamp + Vector((-.3, -.1, -1)), .1, 7, (1, .64, .34))
area((2.3, BACK - .9, 2.9), (2.3, BACK, 1.8), .5, 8, (1, .68, .42))

c = bpy.data.cameras.new('camera')
o = add('camera', c, None, None, CAM, (90, 0, 0))
c.sensor_width, c.lens = 36, 36 * 2022 / 1600
c.shift_y = -100.5 / 1600
c.clip_start = .02
sc.camera = o
c.dof.use_dof, c.dof.focus_distance, c.dof.aperture_fstop = True, 5.3, 1.6

# sunbeams: a thin haze that only the sun lights
haze = box('haze', LEFT + .01, RIGHT - .01, -3.6, BACK - .01, .01, TOP - .01, None, 0)
m = bpy.data.materials.new('haze')
m.use_nodes = True
m.node_tree.nodes.clear()
v = m.node_tree.nodes.new('ShaderNodeVolumeScatter')
v.inputs['Color'].default_value, v.inputs['Density'].default_value, v.inputs['Anisotropy'].default_value = (1, .8, .6, 1), .017, .35
m.node_tree.links.new(v.outputs[0], m.node_tree.nodes.new('ShaderNodeOutputMaterial').inputs['Volume'])
haze.data.materials.append(m)
sc.cycles.volume_bounces = 0

# ---- passes ----
os.makedirs(out, exist_ok=True)
image = sc.render.image_settings
image.file_format, image.color_mode = 'PNG', 'RGB'
sc.view_settings.view_transform, sc.view_settings.look = 'AgX', 'AgX - Medium High Contrast'


def shoot(name):
    t = time.time()
    sc.render.filepath = os.path.join(out, name)
    bpy.ops.render.render(write_still=True)
    print('PASS', name, round(time.time() - t, 1), 's')


bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'room.blend'))
for o in front:
    o.hide_render = True
if '--close' in sys.argv:
    # flyToX, flyToY (from the top) and flyToZoom of public/scenes/hero/preset.json
    x, y, zoom = .498, 1 - .328, 4.5
    r = sc.render
    r.resolution_percentage = int(r.resolution_percentage * zoom)
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x - .5 / zoom, x + .5 / zoom, y - .5 / zoom, y + .5 / zoom
    shoot('close.png')
    sys.exit()
shoot('plate.png')
haze.hide_render = True

# Foreground: a tenth more on every side, so its larger shift never runs out of picture.
for o in sc.objects:
    if o.type in ('MESH', 'CURVE'):
        o.hide_render = o not in front
lens, shift, size = c.lens, c.shift_y, sc.render.resolution_percentage
c.lens, c.shift_y, sc.render.resolution_percentage = lens / 1.2, shift / 1.2, size // 2
s.data.energy, fill.data.energy = 5, 10
area(at(1100, 700, -2.2), at(1650, 900, -3.45), .5, 2.2, (1, .7, .42))
area(at(400, 300, -2.2), at(0, 0, -3.45), .5, 1.6, (1, .7, .42))
sc.cycles.samples *= 3
sc.render.film_transparent, image.color_mode = True, 'RGBA'
shoot('front.png')
c.lens, c.shift_y, sc.render.resolution_percentage = lens, shift, size
sc.render.film_transparent, image.color_mode = False, 'RGB'
for o in sc.objects:
    if o.type in ('MESH', 'CURVE'):
        o.hide_render = o in front or o is haze or o is sky
ambient((0, 0, 0), 0)
sc.view_layers[0].material_override = depth_material(2.4, 14)
c.dof.use_dof = False
sc.view_settings.look, sc.view_settings.view_transform = 'None', 'Raw'
image.color_mode, image.color_depth = 'BW', '16'
sc.cycles.samples, sc.cycles.use_denoising = 16, False
shoot('depth-back.png')
