"""WellMom cover: a quiet terracotta studio, morning light through leaves, a home blood pressure monitor."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Matrix
import kit

out, draft = kit.args()
textures = os.environ['COVER_TEXTURES']
random.seed(8)
kit.start(320, draft)

def plaster(name, dark, mid, light, bumps=.3):
    m = kit.principled(name, mid, .9)
    nt = m.node_tree
    r = kit.ramp(nt, [(.3, dark), (.52, mid), (.75, light)])
    nt.links.new(kit.noise(nt, .8, 9, .62, .4).outputs[0], r.inputs[0])
    nt.links.new(r.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
    kit.bump(nt, kit.noise(nt, 5, 9, .65).outputs[0], bumps, .03)
    return m

terracotta = plaster('terracotta', (.42, .165, .125), (.52, .22, .17), (.6, .275, .215))
blush = plaster('blush', (.62, .33, .27), (.7, .4, .33), (.77, .47, .4), .22)
cream = plaster('cream', (.72, .58, .48), (.8, .67, .56), (.86, .74, .64), .18)

# floor and wall meet in one soft curve
profile = [(-9, 0)] + [(4.2 + 1.6 * math.sin(a), 1.6 - 1.6 * math.cos(a)) for a in [math.pi / 2 * i / 16 for i in range(17)]] + [(5.8, 12)]
n = len(profile)
me = bpy.data.meshes.new('studio')
me.from_pydata([(x, y, z) for x in (-16, 16) for y, z in profile], [], [(i, i + n, i + n + 1, i + 1) for i in range(n - 1)])
kit.smooth(kit.add('studio', me, terracotta))
# an arch in the wall gives the background a shape of its own
arch = [(-1.7, 0), (1.7, 0)] + [(1.7 * math.cos(a), 3.1 + 1.7 * math.sin(a)) for a in [math.pi * i / 40 for i in range(41)]]
me = bpy.data.meshes.new('arch')
k = len(arch)
me.from_pydata([(x, y, z) for y in (5.2, 5.95) for x, z in arch], [], [tuple(range(k)), tuple(reversed(range(k, 2 * k)))] + [(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k)])
kit.smooth(kit.add('arch', me, blush, None, (3.4, 0, 0)), .05)

# plinths
kit.slab('step low', 3.3, 1.9, .34, .06, blush, loc=(-3.1, 2.7, 0), rot=(0, 0, 6), bevel=.03)
kit.slab('cube', 1.35, 1.3, 1.25, .05, terracotta, loc=(-3.75, 2.85, .34), rot=(0, 0, 10), bevel=.03)
kit.lathe('drum', [(0, 0), (.92, 0), (.96, .04), (.96, .4), (.92, .44), (0, .44)], cream, loc=(2.86, 1.0, 0))
kit.ball('sphere', .44, blush, 64).location = (-2.42, 2.35, .78)
kit.lathe('vase', [(0, 0), (.24, 0), (.42, .3), (.4, .72), (.17, 1.05), (.15, 1.3), (.2, 1.38), (.17, 1.38), (.12, 1.3), (.13, 1.05), (0, 1)], cream, loc=(-3.8, 2.8, 1.59))
stem = kit.principled('dry stem', (.6, .4, .24), .8)
plume = kit.speckled('plume', ((.62, .42, .28), (.78, .58, .42), (.9, .74, .58)), 12, .95, .9, .3, 0, .06)
for i in range(7):
    a, lean = i * .9 + .3, random.uniform(.3, .75)
    x, y = -3.8 + math.cos(a) * lean, 2.8 + math.sin(a) * lean * .6
    h = random.uniform(3.9, 4.7)
    kit.tube('stem', [(-3.8, 2.8, 2.8), (-3.8 + (x + 3.8) * .4, 2.8 + (y - 2.8) * .4, 3.5), (x, y, h)], .014, stem)
    o = kit.ball('plume', .13, plume, 20)
    o.location, o.scale = (x, y, h + .12), (.8, .8, 2.6)
    o.rotation_euler = (random.uniform(-.3, .3), (x + 3.8) * .5, 0)

# the monitor that sends the readings: soft black body, bright numbers, cuff behind it
body = kit.principled('monitor body', (.02, .02, .023), .34, Coat_Weight=.4, Coat_Roughness=.15)
cloth = kit.principled('cuff', (.055, .05, .055), .95)
kit.bump(cloth.node_tree, kit.noise(cloth.node_tree, 70, 3).outputs[0], .5, .01)
bp = kit.empty((2.8, .78, .44), (0, 0, -12))
cuff = kit.lathe('cuff', [(.5, -.5), (.57, -.52), (.6, -.4), (.6, .4), (.57, .52), (.5, .5), (.48, .4), (.48, -.4), (.5, -.5)], cloth, bp, (0, .82, .6))
cuff.rotation_euler = (0, math.radians(90), 0)
front = kit.empty((0, -.12, .06), (78, 0, 0), bp)
kit.slab('monitor', 1.02, 1.18, .24, .2, body, front, (0, .6, -.2), bevel=.05)
s = kit.sheet('numbers', .66, .79, .05, kit.picture('numbers', os.path.join(textures, 'bp-display.png'), 1.1), front, (0, .68, .042))
del s['screen']
kit.lathe('button', [(0, 0), (.075, 0), (.08, .012), (.07, .022), (0, .022)], kit.principled('button', (.5, .42, .4), .3, .8), front, (0, .16, .04), segments=40)

kit.laptop(os.path.join(textures, 'wm-laptop.png'), (.2, .3, 0), -3, 73, .95)
kit.phone(os.path.join(textures, 'wm-phone.png'), 1560 / 720, (-2.12, -.8, 0), 9, 78, .95, .125)

# leaves held between the sun and the wall: only their shadows are in the picture
gobo = kit.principled('gobo', (0, 0, 0), 1)
shapes = [kit.leaf_mesh(2.1, .52, fold=0, droop=.12)]
places = []
for b in range(4):
    root, turn = (random.uniform(-9.5, -5.5), 1.2 + b * .3, 6.2 + b * .9), random.uniform(-.5, .6)
    for i in range(13):
        side = -1 if i % 2 else 1
        places.append((0, Matrix.Translation(root) @ Matrix.Rotation(turn, 4, 'Y') @ Matrix.Translation((i * .34, 0, -.05 * i)) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Rotation(-math.pi / 2 + side * 1.05, 4, 'Z') @ Matrix.Scale(1 - i * .035, 4)))
o = kit.scatter('gobo', shapes, places, gobo)
o.visible_camera = o.visible_glossy = o.visible_diffuse = False
o['unseen'] = True

kit.sun((6.4, 3.1, -4.4), 11, (1, .8, .62), 1.6)
kit.area((-6.5, -4, 5.5), (0, 1, .6), 4.5, 330, (1, .87, .77))
kit.area((6, -5, 4), (1, .5, .6), 4.5, 130, (1, .82, .76))
kit.area((0, -7.5, 5), (0, .5, .5), 5, 150, (1, .94, .9))
kit.ambient((1, .8, .74), .3)
kit.camera((.12, -8.7, 2.05), (.12, .4, 1.02), 47, (-.2, .4, .9), .5)
kit.passes(out, 6, 18, exposure=-.12)
