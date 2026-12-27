"""Dapur Manis cover: a home bakery counter in late-afternoon light."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Euler
import kit

out, draft = kit.args()
textures = os.environ['COVER_TEXTURES']
random.seed(11)
kit.start(384, draft)

oak = kit.wood('counter', (.2, .075, .024), (.4, .17, .06), (.56, .27, .105), 1., 'x', .34)
pine = kit.wood('shelf', (.24, .1, .035), (.42, .2, .08), (.55, .29, .125), 1.2, 'x', .5, 0)
frame = kit.wood('window frame', (.2, .085, .03), (.36, .165, .065), (.5, .25, .1), 1.2, 'z', .5, 0)
lid = kit.wood('lid', (.38, .2, .085), (.56, .33, .16), (.68, .44, .24), 1.6, 'x', .5, 0)
glass = kit.clear_glass()

# counter with a front edge in view, and the wall behind
kit.slab('counter', 14, 4.3, .24, .03, oak, loc=(0, .35, -.24), bevel=.028)
kit.slab('cabinet', 13.6, 3.9, 3, .02, kit.wood('cabinet', (.13, .048, .016), (.25, .1, .036), (.35, .155, .06), .8, 'x', .5, 0), loc=(0, .4, -3.24))
wall = kit.principled('wall', (.74, .6, .46), .92)
kit.bump(wall.node_tree, kit.noise(wall.node_tree, 9, 6).outputs[0], .12, .02)
kit.slab('wall', 9.4, .2, 9, .01, wall, loc=(-3.3, 6.2, -3.2))
kit.slab('wall right', 3, .2, 9, .01, wall, loc=(7.6, 6.2, -3.2)).visible_shadow = False  # lets the sun reach the right of the counter
kit.slab('wall below window', 6, .2, 3.6, .01, wall, loc=(3.9, 6.2, -3.2))

# window on the right: frame, bars, and a garden far outside
for x in (1.45, 3.75, 6.05):
    kit.slab('post', .2, .24, 6, .02, frame, loc=(x, 6.05, .4))
for z in (.4, 2.15, 3.9):
    kit.slab('bar', 4.8, .2, .16, .02, frame, loc=(3.75, 6.05, z))
kit.slab('garden', 30, .1, 18, .01, kit.garden('garden', [(.34, (.05, .075, .008)), (.45, (.2, .25, .025)), (.53, (.62, .48, .08)), (.6, (1, .68, .24)), (.7, (1, .83, .5))], .24, 3.1), loc=(6, 15, -6)).visible_shadow = False
glints = kit.emitter('glint', (1, .9, .6), 9)
for _ in range(26):
    kit.ball('glint', .1, glints, 12).location = (random.uniform(-1, 12), random.uniform(12.5, 14), random.uniform(-1.5, 5))

# linen curtain: a sheet with real folds
linen = kit.principled('linen', (.9, .8, .66), .95, Emission_Color=(1, .74, .44, 1), Emission_Strength=.38)
weave = kit.noise(linen.node_tree, 1.3, 3, .5, 0, (5, 5, .35))
kit.bump(linen.node_tree, weave.outputs[0], .5, .08)
cols, rows = 120, 2
verts = [(.55 + (1.5 - .35 * r) * c / cols, 5.7 + .13 * math.sin(c * .31 + .9 * math.sin(c * .05)) + .05 * math.sin(c * .83 + 1), 5 - 8 * r) for r in range(rows) for c in range(cols + 1)]
me = bpy.data.meshes.new('curtain')
me.from_pydata(verts, [], [(c, c + 1, c + cols + 2, c + cols + 1) for c in range(cols)])
kit.smooth(kit.add('curtain', me, linen))

# shelf on the left with crockery and a trailing plant
kit.slab('shelf', 4.6, .85, .13, .02, pine, loc=(-3.7, 5.55, 2.62))
kit.slab('upright', .2, .8, 7, .02, frame, loc=(-1.55, 5.6, -1))
clay = [kit.principled(f'clay{i}', c, .55) for i, c in enumerate(((.8, .72, .6), (.55, .27, .15), (.72, .6, .44)))]
for x, r, h, c in ((-5.3, .28, .5, 0), (-4.6, .22, .75, 1), (-3.95, .3, .42, 2), (-2.2, .24, .55, 0)):
    kit.lathe('pot', [(0, 0), (r * .75, 0), (r, h * .35), (r * .95, h * .8), (r * .7, h), (r * .62, h), (r * .85, h * .75), (0, h * .7)], clay[c], loc=(x, 5.5, 2.75))
leaf = kit.principled('leaf', (.13, .32, .055), .42, Subsurface_Weight=.25, Subsurface_Radius=(.05, .12, .02), Subsurface_Scale=.4)
leaf2 = kit.principled('young leaf', (.33, .5, .12), .42, Subsurface_Weight=.25, Subsurface_Radius=(.05, .12, .02), Subsurface_Scale=.4)
kit.lathe('planter', [(0, 0), (.3, 0), (.4, .5), (.36, .5), (.3, .4), (0, .4)], clay[0], loc=(-3.05, 5.35, 2.75))
shape = [(0, 0), (.32, .22), (.42, .5), (.28, .8), (0, 1.08), (-.28, .8), (-.42, .5), (-.32, .22)]
leafmesh = []
for m in (leaf, leaf2):
    me = bpy.data.meshes.new('leaf')
    me.from_pydata([(x, y, -.35 * abs(x) - .25 * y * y) for x, y in shape] + [(0, .55, -.05)], [], [(i, (i + 1) % 8, 8) for i in range(8)])
    me.materials.append(m)
    leafmesh.append(me)
for v in range(15):
    a, reach, drop = random.uniform(math.pi, 2.05 * math.pi), random.uniform(.25, .75), random.uniform(.5, 2.3)
    pts = [(-3.05 + math.cos(a) * reach * t ** .6 + .05 * math.sin(9 * t + v), 5.3 + math.sin(a) * reach * .8 * t ** .6, 3.28 + .22 * math.sin(min(1, t * 3) * math.pi) - drop * t ** 1.7) for t in [i / 14 for i in range(15)]]
    kit.tube('vine', pts, .012, leaf)
    for p in pts[2:]:
        for _ in range(2):
            o = bpy.data.objects.new('leaf', random.choice(leafmesh))
            bpy.context.scene.collection.objects.link(o)
            o.location, s = p, random.uniform(.16, .3)
            o.scale = (s, s, s)
            o.rotation_euler = (random.uniform(-1.9, -.7), random.uniform(-.5, .5), random.uniform(-2.2, 2.2))

# biscuits
glaze = kit.speckled('nastar', ((.6, .27, .05), (.84, .5, .13), (.95, .72, .32)), 4.5, .36, .75, .2, .4, .03)
# egg wash browns the top; the sides stay pale
nt = glaze.node_tree
from_top, high = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeSeparateXYZ')
toast = kit.ramp(nt, [(.35, (1, 1, 1)), (.72, (.9, .72, .5)), (1, (.66, .38, .17))])
brown = nt.nodes.new('ShaderNodeMix')
brown.data_type, brown.blend_type = 'RGBA', 'MULTIPLY'
brown.inputs[0].default_value = 1
skin = nt.nodes['Principled BSDF'].inputs['Base Color']
nt.links.new(from_top.outputs['Generated'], high.inputs[0])
nt.links.new(high.outputs[2], toast.inputs[0])
nt.links.new(skin.links[0].from_socket, brown.inputs[6])
nt.links.new(toast.outputs[0], brown.inputs[7])
nt.links.new(brown.outputs[2], skin)
clove = kit.principled('clove', (.05, .022, .01), .7)
cheese = kit.speckled('kastengel', ((.56, .25, .05), (.82, .48, .15), (.95, .7, .33)), 5, .62, .8, .16, 0, .035)
crumb = kit.speckled('cheese crumb', ((.72, .38, .07), (.93, .64, .22), (1, .82, .45)), 9, .5, .5, .2)

def nastar(rnd):
    o = kit.ball('nastar', .155, glaze, 28)
    o.scale = (rnd.uniform(.94, 1.06), rnd.uniform(.94, 1.06), rnd.uniform(.74, .86))
    c = kit.ball('clove', .02, clove, 8)
    c.parent, c.location, c.scale = o, (0, 0, .152), (1, 1, 1.5)
    return o

sticks = []
for _ in range(7):
    me = kit.slab('kastengel', .42, .145, .13, .028, cheese, bevel=.026)
    grated = [kit.slab('crumb', random.uniform(.035, .085), .016, .014, .006, crumb, me, (random.uniform(-.18, .18), random.uniform(-.055, .055), .128), (random.uniform(-20, 20), random.uniform(-25, 25), random.uniform(0, 180)), .003) for _ in range(20)]
    me.location = (0, 0, -50)
    sticks.append((me, grated))

def kastengel(rnd):
    source, grated = rnd.choice(sticks)
    o = source.copy()
    bpy.context.scene.collection.objects.link(o)
    for g in grated:
        c = g.copy()
        bpy.context.scene.collection.objects.link(c)
        c.parent = o
    return o

def jar(x, y, r, h, kind, seed, turn=0):
    rnd = random.Random(seed)
    t = .03
    kit.lathe('jar', [(0, 0), (r - .05, 0), (r - .012, .015), (r, .06), (r, h - .16), (r - .03, h - .07), (r - .075, h - .02), (r - .075, h),
                      (r - .075 - t, h), (r - .075 - t, h - .03), (r - .03 - t, h - .085), (r - t, h - .17), (r - t, .1), (r - t - .05, .055), (0, .05)], glass, loc=(x, y, 0))
    kit.lathe('lid', [(0, h - .06), (r - .12, h - .06), (r - .12, h + .012), (r - .02, h + .012), (r - .005, h + .03), (r - .005, h + .15), (r - .02, h + .17), (0, h + .172)], lid, loc=(x, y, 0))
    room = r - t - .02
    if kind == 'nastar':
        # rings of balls, each layer turned against the one below
        layer, z = 0, .19
        while z < h - .3:
            for ring, count in ((room - .16, max(3, int(2 * math.pi * (room - .16) / .29))), (room - .46, 3)):
                if ring < .05:
                    continue
                for i in range(count):
                    o = nastar(rnd)
                    a = 2 * math.pi * (i + .5 * (layer % 2) + rnd.uniform(-.1, .1)) / count
                    o.location = (x + ring * math.cos(a), y + ring * math.sin(a), z + rnd.uniform(-.02, .02))
                    o.rotation_euler = (rnd.uniform(-.7, .7), rnd.uniform(-.7, .7), rnd.uniform(0, 6))
            z += .235
            layer += 1
    else:
        layer, z = 0, .062
        while z < h - .3:
            a0 = (layer % 2) * 90 + turn
            for k in (-1.5, -.5, .5, 1.5):
                side = k * .175
                half = math.sqrt(max(0, room * room - (abs(side) + .08) ** 2))
                for s in ((-1, 1) if half > .43 else (0,)):
                    o = kastengel(rnd)
                    a = math.radians(a0)
                    along = s * .222
                    o.location = (x + along * math.cos(a) - side * math.sin(a), y + along * math.sin(a) + side * math.cos(a), z)
                    o.rotation_euler = (0, 0, a + rnd.uniform(-.07, .07))
            z += .145
            layer += 1

jar(-3.72, 1.25, .68, 1.75, 'nastar', 1)
jar(-2.72, 1.75, .5, 1.25, 'nastar', 2)
jar(-3.02, .12, .56, 1.12, 'kastengel', 3, 14)
jar(3.72, .3, .5, .86, 'nastar', 4)

# layered cake on a stand, under a dome
cx, cy = 3.28, 2.1
kit.lathe('stand', [(0, 0), (.5, 0), (.52, .04), (.42, .09), (.16, .16), (.11, .3), (.13, .48), (.3, .58), (.98, .61), (1, .65), (.98, .69), (0, .69)], kit.wood('stand', (.2, .08, .028), (.36, .16, .06), (.48, .24, .1), 1.4, 'x', .4), loc=(cx, cy, 0))
sponge = kit.speckled('sponge', ((.45, .2, .06), (.68, .36, .12), (.8, .5, .22)), 7, .85, .9, .2, 0, .03)
cocoa = kit.speckled('cocoa', ((.07, .025, .01), (.13, .05, .02), (.2, .085, .035)), 7, .8, .9, .1, 0, .03)
cream = kit.speckled('cream', ((.88, .76, .56), (.95, .87, .72), (1, .95, .85)), 4, .5, .2, .3)
z = .69
for m, r, h in ((sponge, .73, .13), (cream, .745, .05), (cocoa, .735, .12), (cream, .745, .05), (sponge, .73, .12), (cream, .76, .08)):
    kit.lathe('layer', [(0, z), (r - .02, z), (r, z + .02), (r, z + h - .02), (r - .02, z + h), (0, z + h)], m, loc=(cx, cy, 0))
    z += h
for i in range(15):
    a = 2 * math.pi * i / 15
    kit.lathe('piping', [(0, 0), (.085, 0), (.1, .035), (.08, .08), (.035, .125), (0, .15)], cream, loc=(cx + .64 * math.cos(a), cy + .64 * math.sin(a), z - .005), segments=20)
dome = [(.9, .0)] + [(.9 * math.cos(t), .55 + .55 * math.sin(t)) for t in [math.pi / 2 * i / 24 for i in range(24)]] + [(0, 1.1)]
kit.lathe('dome', dome + [(max(0, r - .022), h - .02) for r, h in reversed(dome[1:])] + [(.878, 0), (.9, 0)], glass, loc=(cx, cy, .692))
kit.lathe('knob', [(0, 0), (.04, 0), (.035, .05), (.085, .1), (.095, .15), (.07, .2), (0, .22)], glass, loc=(cx, cy, 1.79), segments=48)

# a woven mat under the last jar
rope = kit.speckled('rope', ((.32, .19, .09), (.5, .33, .17), (.64, .45, .26)), 14, .9, .6, 0)
for i in range(11):
    kit.ring('mat', .05 + i * .072, .036, rope, (3.72, .3, .012))

kit.laptop(os.path.join(textures, 'dm-laptop.png'), (-.52, .05, 0), 4, 73, .95)
kit.phone(os.path.join(textures, 'dm-phone.png'), 1061 / 590, (1.9, -.35, 0), -7, 77, .8)

# late sun through the window from the right, warm bounce from the left, soft fill from the front
kit.sun((-5.6, -6, -3.2), 24, (1, .6, .27), .8)
kit.area((4.2, 5.4, 3), (0, 0, .5), 2.6, 260, (1, .7, .4))
kit.area((-6, -2.5, 4.2), (-.5, .5, .5), 4, 130, (1, .8, .6))
kit.area((.5, -7, 4.5), (0, .5, .4), 5, 150, (1, .9, .78))
kit.area((-3, 4.4, 5.2), (-3.4, 6, 2.2), 2.5, 70, (1, .72, .45))
kit.ambient((1, .8, .6), .3)

kit.camera((.12, -8.7, 2.05), (.12, .4, .97), 47, (-.4, .5, .9), .4)
kit.passes(out, 6.3, 18, exposure=.15)
