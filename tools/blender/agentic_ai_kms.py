"""Agentic AI KMS cover: a potting table in a chili greenhouse."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Matrix, Vector
import kit

out, draft = kit.args()
textures = os.environ['COVER_TEXTURES']
random.seed(21)
kit.start(320, draft)

plank = [kit.wood(f'plank {i}', *[tuple(c * k for c in col) for col in ((.13, .085, .05), (.27, .185, .115), (.4, .29, .19))], 1.1, 'x', .62, 0) for i, k in enumerate((.8, 1, 1.18))]
iron = kit.principled('greenhouse frame', (.2, .21, .19), .6, .3)
soil = kit.speckled('soil', ((.035, .02, .012), (.075, .045, .026), (.14, .09, .055)), 3, .95, 1, 0, 0, .12)
clay = kit.speckled('clay', ((.4, .15, .07), (.55, .23, .11), (.66, .32, .17)), 2.2, .8, .3, 0)

y = -1.95
for i in range(6):
    depth = .82
    kit.box('plank', -8 + random.uniform(-.2, .2), 8, y, y + depth - .02, -.2, random.uniform(-.008, 0), plank[i % 3], .018)
    y += depth
kit.box('apron', -7.8, 7.8, -1.8, 2.8, -2.4, -.2, plank[0], .02)

# the house: ground path, posts, arches, milky panels
kit.box('ground', -80, 80, 4, 190, -7.2, -7, soil, 0)
kit.backdrop('panels', [(0, (.3, .4, .14)), (.3, (.62, .68, .32)), (.5, (1, .84, .46)), (.75, (1, .9, .64)), (1, (.95, .93, .8))], -130, 130, 175, -12, 75, 1.7)
for row in range(7):
    yy = 16 + row * 22
    for x in (-24, 24):
        kit.box('post', x - .4, x + .4, yy, yy + .8, -7, 20, iron, .05)
    kit.tube('arch', [(24 * math.cos(a), yy, 20 + 13 * math.sin(a)) for a in [math.pi * i / 14 for i in range(15)]], .32, iron)
for x, z in ((-24, 20), (24, 20), (-16.5, 29.4), (16.5, 29.4), (0, 33)):
    kit.tube('purlin', [(x, 14, z), (x, 80, z), (x, 160, z)], .26, iron)

# chili plants: four different bushes, repeated along the rows
greens = [kit.leaf_material('leaf a', (.035, .1, .02), (.2, .34, .05)), kit.leaf_material('leaf b', (.075, .17, .035), (.34, .46, .08))]
stem = kit.principled('stem', (.16, .22, .06), .7)
red = kit.principled('chili', (.62, .018, .008), .2, Coat_Weight=.7, Coat_Roughness=.08, Subsurface_Weight=.1, Subsurface_Scale=.1)
young = kit.principled('young chili', (.12, .3, .03), .25, Coat_Weight=.6)
cap = kit.principled('chili stem', (.1, .2, .035), .55)


def chili(length, radius, bend, mat, twist=0.):
    """A tapering pod that curls to one side; the stalk is at the origin and it hangs along -z."""
    steps, sides, verts, faces = 26, 18, [], []
    for i in range(steps + 1):
        t = i / steps
        r = radius * min(1, (t / .07) ** .5) * (1 - t ** 2.3 * .98) * (1 + .05 * math.sin(9 * t + twist)) if t else radius * .3
        cx, cz = bend * length * t * t + .02 * math.sin(7 * t + twist), -length * t * (1 - .12 * abs(bend) * t)
        for s in range(sides):
            a = 2 * math.pi * s / sides
            verts.append((cx + r * math.cos(a), r * math.sin(a), cz))
    for i in range(steps):
        for s in range(sides):
            u = (s + 1) % sides
            faces.append((i * sides + s, i * sides + u, (i + 1) * sides + u, (i + 1) * sides + s))
    me = bpy.data.meshes.new('chili')
    me.from_pydata(verts, [], faces)
    pod = kit.smooth(kit.add('chili', me, mat))
    pod.data.flip_normals() if pod.data.polygons[0].normal.z < -.99 else None
    top = kit.lathe('cap', [(0, .06), (radius * .45, .055), (radius * .98, -.01), (radius * 1.04, -.05), (radius * .9, -.045)], cap, pod, segments=24)
    kit.tube('stalk', [(0, 0, .04), (0, 0, .2), (.05 + bend * .1, .02, .36)], radius * .2, cap, pod)
    return pod


pods = [chili(random.uniform(.9, 1.3), random.uniform(.1, .13), random.uniform(-.4, .4), red if i < 4 else young, i) for i in range(6)]
shapes = [kit.leaf_mesh(1.25, .5, fold=.22, droop=.4), kit.leaf_mesh(.95, .4, fold=.2, droop=.55)]


def bush(height):
    root = kit.empty((0, 0, -500))
    tips = []
    kit.tube('trunk', [(0, 0, 0), (.1, 0, height * .35), (0, .1, height * .6)], .11, stem, root)
    for b in range(9):
        a, r = b * 2.4 + random.random(), random.uniform(1.1, 2.3)
        top = Vector((math.cos(a) * r, math.sin(a) * r, height * random.uniform(.62, 1)))
        kit.tube('branch', [(0, .05, height * random.uniform(.25, .55)), (top.x * .4, top.y * .4, top.z * .8), tuple(top)], .05, stem, root)
        tips.append(top)
    for g in greens:
        places = []
        for _ in range(130):
            tip = random.choice(tips)
            at = tip * random.uniform(.55, 1.06) + Vector((random.gauss(0, .35), random.gauss(0, .35), random.gauss(0, .5)))
            at.z = max(at.z, height * .22)
            places.append((random.randrange(2), Matrix.Translation(at) @ Matrix.Rotation(random.uniform(0, 6.28), 4, 'Z') @ Matrix.Rotation(random.uniform(-.7, .5), 4, 'X') @ Matrix.Scale(random.uniform(.7, 1.2), 4)))
        kit.scatter('leaves', shapes, places, g, root)
    for _ in range(26):
        pod, tip = random.choice(pods), random.choice(tips)
        o = pod.copy()
        bpy.context.scene.collection.objects.link(o)
        o.parent = root
        o.location = tip * random.uniform(.6, 1.02) + Vector((random.gauss(0, .3), random.gauss(0, .3) - .2, -.2))
        o.rotation_euler = (random.uniform(-.3, .3), random.uniform(-.3, .3), random.uniform(0, 6))
    return root


for p in pods:
    p.location.z = -500  # the originals are only copied
bushes = [bush(h) for h in (6.6, 7.4, 8.1, 7)]
def plant(which, x, yy, turn, size):
    root = kit.empty((x, yy, -7), (0, 0, turn))
    root.scale = (size, size, size)
    for part in bushes[which].children:
        o = part.copy()
        bpy.context.scene.collection.objects.link(o)
        o.parent = root
for row, x in enumerate((-19, -10.5, 10.5, 19)):
    for i in range(9):
        plant(random.randrange(4), x + random.uniform(-.8, .8), 13 + i * 6.6 + random.uniform(-.8, .8), random.uniform(0, 360), random.uniform(1.2, 1.55))
for x, yy, s in ((-5.4, 8.5, 1.02), (6.6, 8.2, 1.0), (-10, 10, 1.15), (12, 10.5, 1.2)):
    plant(random.randrange(4), x, yy, random.uniform(0, 360), s)

# seedlings in clay pots
for x, yy, r, turn in ((-3.35, 1.55, .5, 0), (-2.55, 2.2, .4, 90), (3.5, 1.9, .46, 200)):
    kit.lathe('pot', [(0, 0), (r * .68, 0), (r * .9, r * 1.25), (r * 1.05, r * 1.25), (r * 1.08, r * 1.55), (r * .98, r * 1.55), (r * .9, r * 1.3), (0, r * 1.3)], clay, loc=(x, yy, 0))
    kit.lathe('pot soil', [(0, r * 1.44), (r * .5, r * 1.4), (r * .94, r * 1.36)], soil, loc=(x, yy, 0))
    top = r * 1.4 + random.uniform(.7, 1)
    kit.tube('sprout', [(x, yy, r * 1.35), (x + .04, yy, r * 1.4 + .4), (x, yy, top)], .026, stem)
    kit.scatter('sprout leaves', shapes, [(0, Matrix.Translation((x, yy, top - .14 * (i // 4) )) @ Matrix.Rotation(i * 1.57 + (i // 4) * .7 + turn, 4, 'Z') @ Matrix.Rotation(.45 - .25 * (i // 4), 4, 'X') @ Matrix.Scale(.38 + .1 * (i // 4), 4)) for i in range(12)], greens[1])

# the harvest: a basket-less heap on a linen cloth
cloth = kit.principled('cloth', (.66, .56, .42), .95)
kit.bump(cloth.node_tree, kit.noise(cloth.node_tree, 1.6, 4, .6, .6).outputs[0], .5, .12)
kit.slab('cloth', 2.3, 1.5, .025, .06, cloth, loc=(3.12, -.5, 0), rot=(0, 0, -9), bevel=.01)
for i in range(34):
    layer = 0 if i < 15 else 1 if i < 27 else 2
    pod = pods[random.randrange(4)].copy()
    source = next(p for p in pods if p.data == pod.data)
    bpy.context.scene.collection.objects.link(pod)
    for part in source.children:
        c = part.copy()
        bpy.context.scene.collection.objects.link(c)
        c.parent = pod
    spread = (.8, .55, .3)[layer]
    pod.location = (3.12 + random.uniform(-spread, spread), -.45 + random.uniform(-.42, .42) * (1 - .25 * layer), .15 + layer * .17)
    pod.rotation_euler = (math.pi / 2 + random.uniform(-.08, .08), random.uniform(0, 6.28), random.choice((0, math.pi)) + random.uniform(-.9, .9) + math.pi / 2)
for x, yy, turn in ((-2.9, -.7, 1.1), (-2.55, -.95, 1.6), (-3.2, -1.05, .6)):
    pod = pods[random.randrange(4)].copy()
    source = next(p for p in pods if p.data == pod.data)
    bpy.context.scene.collection.objects.link(pod)
    for part in source.children:
        c = part.copy()
        bpy.context.scene.collection.objects.link(c)
        c.parent = pod
    pod.location, pod.rotation_euler = (x, yy, .12), (math.pi / 2, 0, turn)

kit.laptop(os.path.join(textures, 'kms-laptop.png'), (-.05, -.35, 0), 3, 74, .95)

kit.sun((4.6, -5.4, -4.2), 10, (1, .84, .56), 2)
kit.area((-6, 7, 6), (0, 0, .5), 5, 520, (1, .92, .7))
kit.area((5, -4, 4.6), (.5, 0, .5), 4.5, 140, (.86, 1, .84))
kit.area((-1, -7.5, 4.8), (0, .3, .4), 5, 150, (1, .96, .86))
kit.ambient((.86, .95, .74), .42)
kit.camera((.12, -8.7, 2.05), (.12, .4, 1.0), 47, (0, .3, .9), .4)
kit.passes(out, 6, 18, exposure=.05)
