"""TIG Recruitment cover: a hiring desk above the city, last sun of the working day."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Matrix
import kit

out, draft = kit.args()
textures = os.environ['COVER_TEXTURES']
random.seed(5)
kit.start(320, draft)

oak = kit.wood('desk', (.3, .16, .075), (.5, .3, .15), (.64, .42, .23), .9, 'x', .38, .18)
steel = kit.principled('window steel', (.03, .027, .025), .42, .7)
kit.slab('desk', 15, 5.2, .22, .04, oak, loc=(0, .3, -.22), bevel=.03)
kit.slab('drawer', 14.4, 4.6, 3, .02, kit.wood('drawer', (.16, .08, .035), (.3, .17, .08), (.4, .24, .12), .8, 'x', .5, 0), loc=(0, .4, -3.22))

# tall windows, floor to ceiling, a few steps behind the desk
for x in (-8.2, -2.75, 2.9, 8.6):
    kit.box('mullion', x - .11, x + .11, 7.3, 7.6, -8, 14, steel, .02)
for z in (-1.1, 6.4):
    kit.box('transom', -14, 14, 7.32, 7.58, z - .09, z + .09, steel, .02)

# the city: blocks with lit windows, softened by distance and by the lens
kit.backdrop('sky', [(0, (.55, .27, .12)), (.42, (1, .5, .2)), (.5, (1, .66, .34)), (.57, (.86, .62, .44)), (.7, (.4, .45, .56))], -900, 900, 1300, -420, 560, .8)
kit.ball('sun', 34, kit.emitter('sun disc', (1, .7, .3), 5), 32).location = (-255, 1200, 120)


def facade(name, wall, glow, share):
    m = kit.principled(name, wall, .7)
    nt = m.node_tree
    tc, brick, pick = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeTexBrick'), nt.nodes.new('ShaderNodeMath')
    turn = nt.nodes.new('ShaderNodeMapping')
    turn.inputs['Rotation'].default_value = (math.pi / 2, 0, 0)
    brick.offset, brick.inputs['Scale'].default_value = 0, 1
    for key, value in (('Brick Width', 7.), ('Row Height', 6.), ('Mortar Size', 1.5), ('Bias', share)):
        brick.inputs[key].default_value = value
    brick.inputs['Color1'].default_value, brick.inputs['Color2'].default_value, brick.inputs['Mortar'].default_value = (.02, .02, .03, 1), (*glow, 1), (0, 0, 0, 1)
    b = nt.nodes['Principled BSDF']
    nt.links.new(tc.outputs['Object'], turn.inputs[0])
    nt.links.new(turn.outputs[0], brick.inputs['Vector'])
    nt.links.new(brick.outputs[0], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 1.1
    return m


walls = [facade('stone', (.2, .13, .1), (1, .58, .22), -.25), facade('glass tower', (.09, .1, .14), (1, .66, .34), -.1), facade('brick', (.16, .085, .06), (1, .62, .26), -.35)]
for row, (y, low, high, count) in enumerate(((330, -120, -28, 15), (520, -75, 30, 19), (800, -40, 85, 23))):
    for i in range(count):
        w = random.uniform(24, 52) * (1 + row * .25)
        x = (i - count / 2) * 36 * (1 + row * .4) + random.uniform(-9, 9)
        kit.box('tower', x - w / 2, x + w / 2, y, y + 40, -400, random.uniform(low, high), random.choice(walls), .5)
haze = kit.flat('haze', 'ShaderNodeBsdfTransparent')
nt = haze.node_tree
mix, glow = nt.nodes.new('ShaderNodeMixShader'), nt.nodes.new('ShaderNodeEmission')
glow.inputs[0].default_value, glow.inputs[1].default_value, mix.inputs[0].default_value = (1, .42, .16, 1), .5, .14
clear, end = next(n for n in nt.nodes if n.type == 'BSDF_TRANSPARENT'), next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
nt.links.new(clear.outputs[0], mix.inputs[1]); nt.links.new(glow.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], end.inputs[0])
for y in (480, 740):
    o = kit.box('haze', -900, 900, y, y + .1, -420, 560, haze, 0)
    o.visible_shadow = o.visible_diffuse = False

# coffee
china = kit.principled('china', (.82, .77, .69), .22, Coat_Weight=.5, Coat_Roughness=.08)
cx, cy = -2.75, .55
kit.lathe('saucer', [(0, .03), (.3, .03), (.62, .1), (.64, .115), (.6, .115), (.3, .06), (0, .055)], china, loc=(cx, cy, 0))
kit.lathe('cup', [(0, .06), (.22, .06), (.24, .09), (.36, .3), (.4, .62), (.385, .63), (.37, .6), (.33, .3), (.2, .12), (0, .1)], china, loc=(cx, cy, 0))
kit.lathe('coffee', [(0, .55), (.35, .55), (.362, .56)], kit.principled('coffee', (.035, .013, .005), .08), loc=(cx, cy, 0))
kit.tube('handle', [(cx - .36, cy - .05, .52), (cx - .62, cy - .1, .54), (cx - .66, cy - .1, .3), (cx - .3, cy - .05, .2)], .042, china)

# applications on paper, none of them real
paper = [kit.printed(f'paper {n}', os.path.join(textures, f'page-{n}.png'), .85) for n in 'ab']
blank = kit.principled('paper edge', (.86, .83, .77), .9)
def sheet_(x, y, z, turn, which):
    kit.slab('sheet', 1.485, 2.1, .006, .004, blank, loc=(x, y, z), rot=(0, 0, turn), bevel=0)
    o = kit.sheet('print', 1.485, 2.1, .004, paper[which], None, (x, y, z + .0068))
    o.rotation_euler[2] = math.radians(turn)
    del o['screen']
for i in range(9):
    sheet_(-2.92 + random.uniform(-.03, .03), -1.35 + random.uniform(-.03, .03), i * .008, 13 + random.uniform(-3, 3), i % 2)
sheet_(-2.66, -1.62, .075, 27, 0)

# notebook, pen and a small plant on the right
leather = kit.principled('leather', (.055, .06, .085), .5)
kit.bump(leather.node_tree, kit.noise(leather.node_tree, 60, 4).outputs[0], .2, .004)
kit.slab('notebook pages', 1.28, 1.78, .13, .03, blank, loc=(2.72, -.55, .025), rot=(0, 0, -13), bevel=.004)
kit.slab('notebook cover', 1.36, 1.86, .03, .05, leather, loc=(2.72, -.55, .155), rot=(0, 0, -13), bevel=.01)
kit.slab('notebook back', 1.36, 1.86, .025, .05, leather, loc=(2.72, -.55, 0), rot=(0, 0, -13), bevel=.01)
brass = kit.principled('brass', (.75, .5, .24), .25, 1.)
pen = kit.empty((2.62, -.6, .222), (90, 0, -52))
kit.lathe('pen', [(0, -.62), (.012, -.6), (.034, -.46), (.036, .5), (.03, .56), (0, .56)], leather, pen, segments=32)
kit.lathe('pen ring', [(.0375, .02), (.039, .03), (.039, .07), (.0375, .08)], brass, pen, segments=32)
px, py = 3.35, 1.75
kit.lathe('pot', [(0, 0), (.36, 0), (.46, .62), (.43, .64), (.38, .56), (0, .55)], kit.principled('pot', (.62, .53, .42), .7), loc=(px, py, 0))
greens = [kit.leaf_material('leaf', (.05, .12, .03), (.28, .34, .06)), kit.leaf_material('leaf light', (.09, .17, .05), (.36, .4, .09))]
shapes = [kit.leaf_mesh(.78, .3, fold=.3, droop=.5), kit.leaf_mesh(.6, .24, fold=.25, droop=.3)]
for g, green in enumerate(greens):
    kit.scatter('leaves', shapes, [(i % 2, Matrix.Translation((px, py, .55 + random.uniform(0, .5))) @ Matrix.Rotation(random.uniform(0, 6.28), 4, 'Z') @ Matrix.Rotation(random.uniform(.45, 1.25), 4, 'X') @ Matrix.Scale(random.uniform(.8, 1.25), 4)) for i in range(17)], green)

kit.laptop(os.path.join(textures, 'tig-laptop.png'), (.08, -.62, 0), 3, 74, .95)

kit.sun((4.4, -6.6, -2.7), 13, (1, .62, .3), 1.2)
kit.area((-5, 6, 4), (0, 0, .4), 3, 300, (1, .7, .42))
kit.area((5.5, -3.5, 4.4), (.5, 0, .5), 4.5, 120, (.82, .86, 1))
kit.area((-.5, -7.5, 4.6), (0, .3, .4), 5, 130, (1, .92, .82))
kit.ambient((.9, .74, .62), .28)
kit.camera((.12, -8.7, 1.98), (.12, .4, .99), 47, (0, .3, .9), .34)
kit.passes(out, 6, 18, exposure=.05)
