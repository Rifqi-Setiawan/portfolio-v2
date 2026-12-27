"""TribunPass cover: the front row of a stadium on match night. No real ground, club or sponsor."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Matrix
import kit

out, draft = kit.args()
textures = os.environ['COVER_TEXTURES']
random.seed(12)
kit.start(320, draft)

rail = kit.wood('rail', (.075, .035, .018), (.16, .08, .042), (.25, .135, .075), 1., 'x', .3, .5)
metal = kit.principled('metal', (.05, .055, .06), .35, .9)
kit.slab('ledge', 16, 4.2, .24, .05, rail, loc=(0, .2, -.24), bevel=.035)
kit.box('front', -8, 8, -1.8, 2.1, -4, -.24, metal, .02)
kit.tube('hand rail', [(-9, 2.35, .62), (0, 2.35, .62), (9, 2.35, .62)], .055, metal)
for x in (-5.6, -2.8, 2.95, 5.7):
    kit.tube('baluster', [(x, 2.35, -.4), (x, 2.35, .1), (x, 2.35, .62)], .035, metal)

# the pitch, mown in stripes
grass = kit.principled('grass', (.06, .2, .03), .85)
nt = grass.node_tree
tc, sep, wave, step = (nt.nodes.new(k) for k in ('ShaderNodeTexCoord', 'ShaderNodeSeparateXYZ', 'ShaderNodeMath', 'ShaderNodeMath'))
wave.operation, step.operation = 'PINGPONG', 'GREATER_THAN'
wave.inputs[1].default_value, step.inputs[1].default_value = 44, 22
tone = kit.ramp(nt, [(0, (.045, .17, .022)), (1, (.085, .27, .04))])
nt.links.new(tc.outputs['Object'], sep.inputs[0]); nt.links.new(sep.outputs[0], wave.inputs[0]); nt.links.new(wave.outputs[0], step.inputs[0])
nt.links.new(step.outputs[0], tone.inputs[0]); nt.links.new(tone.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
PITCH = -46
kit.box('pitch', -460, 460, 20, 560, PITCH - 1, PITCH, grass, 0)
chalk = kit.principled('chalk', (.85, .9, .85), .9)
for x0, x1, y0, y1 in ((-330, 330, 508, 512), (-330, 330, 128, 131), (-332, -328, 128, 512), (328, 332, 128, 512), (-1.6, 1.6, 128, 512), (-120, 120, 440, 442.5), (-120, -117, 440, 510), (117, 120, 440, 510)):
    kit.box('line', x0, x1, y0, y1, PITCH, PITCH + .15, chalk, 0)
kit.ring('centre circle', 58, 1.6, chalk, (0, 320, PITCH))

# stands on three sides: a rake of seats with people in every colour
def crowd(name, scale):
    m = kit.principled(name, (.3, .3, .3), .9)
    nt = m.node_tree
    tc, cell = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeTexVoronoi')
    cell.inputs['Scale'].default_value = scale
    split = nt.nodes.new('ShaderNodeSeparateColor')
    r = kit.ramp(nt, [(0, (.02, .025, .03)), (.3, (.05, .16, .07)), (.45, (.75, .68, .55)), (.6, (.12, .45, .18)), (.72, (.85, .38, .07)), (.86, (.9, .86, .78))])
    r.color_ramp.interpolation = 'CONSTANT'
    nt.links.new(tc.outputs['Object'], cell.inputs['Vector']); nt.links.new(cell.outputs['Color'], split.inputs[0]); nt.links.new(split.outputs[0], r.inputs[0])
    nt.links.new(r.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
    return m
people = crowd('people', .62)
concrete = kit.principled('concrete', (.16, .17, .17), .85)
boards = kit.emitter('boards', (.12, .85, .36), .7)
strip = kit.emitter('roof lights', (1, .93, .78), 6)
def stand(place, turn, length):
    root = kit.empty(place, (0, 0, turn))
    for (y0, z0), (y1, z1) in (((0, 5), (62, 29)), ((56, 36), (98, 57))):
        me = bpy.data.meshes.new('tier')
        me.from_pydata([(-length / 2, y0, z0), (length / 2, y0, z0), (length / 2, y1, z1), (-length / 2, y1, z1)], [], [(0, 1, 2, 3)])
        kit.add('tier', me, people, root)
        kit.box('tier wall', -length / 2, length / 2, y0 - 1, y0, z0 - 9, z0 + 2.4, concrete, 0, root)
        for i in range(int(length // 90)):  # stairs between the blocks
            x = -length / 2 + 45 + i * 90
            me = bpy.data.meshes.new('stairs')
            me.from_pydata([(x - 1.6, y0, z0 + .3), (x + 1.6, y0, z0 + .3), (x + 1.6, y1, z1 + .3), (x - 1.6, y1, z1 + .3)], [], [(0, 1, 2, 3)])
            kit.add('stairs', me, concrete, root)
    kit.box('board', -length / 2, length / 2, -8, -7.4, .5, 6, boards, 0, root)
    kit.box('ribbon', -length / 2, length / 2, 54.4, 54.8, 31, 34, boards, 0, root)
    kit.box('roof', -length / 2 - 8, length / 2 + 8, 40, 108, 71, 74, metal, .3, root)
    kit.box('roof edge', -length / 2 - 8, length / 2 + 8, 39, 41, 70, 75, metal, .3, root)
    for i in range(int(length // 34)):
        x = -length / 2 + 17 + i * 34
        kit.box('lamp', x - 6, x + 6, 38, 39, 67.5, 70, strip, 0, root)
stand((0, 540, PITCH), 0, 760)
stand((-372, 320, PITCH), 90, 420)
stand((372, 320, PITCH), -90, 420)

# four masts above the roof line
lamp = kit.emitter('floodlight', (1, .95, .84), 9)
for x, y in ((-168, 660), (215, 660), (-300, 560), (330, 560)):
    kit.box('mast', x - 2.4, x + 2.4, y, y + 4, PITCH, 34, metal, .2)
    for i in range(6):
        for j in range(3):
            kit.box('floodlight', x - 21 + i * 7.4, x - 16.6 + i * 7.4, y - 2, y - 1, 35 + j * 7, 39 + j * 7, lamp, .1)
kit.backdrop('sky', [(0, (.16, .1, .12)), (.26, (.7, .28, .14)), (.285, (.42, .2, .24)), (.32, (.06, .075, .17)), (1, (.012, .02, .055))], -1500, 1500, 1400, -300, 900, .85)

# a rolled scarf and two paper tickets on the ledge
wool = kit.principled('wool', (.05, .22, .085), .95)
nt = wool.node_tree
tc, sep, wave, step = (nt.nodes.new(k) for k in ('ShaderNodeTexCoord', 'ShaderNodeSeparateXYZ', 'ShaderNodeMath', 'ShaderNodeMath'))
wave.operation, step.operation = 'PINGPONG', 'GREATER_THAN'
wave.inputs[1].default_value, step.inputs[1].default_value = .3, .19
tone = kit.ramp(nt, [(0, (.045, .2, .075)), (1, (.78, .72, .58))])
nt.links.new(tc.outputs['Object'], sep.inputs[0]); nt.links.new(sep.outputs[0], wave.inputs[0]); nt.links.new(wave.outputs[0], step.inputs[0])
nt.links.new(step.outputs[0], tone.inputs[0]); nt.links.new(tone.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
kit.bump(nt, kit.noise(nt, 26, 3, .6, 0, (1, 4, 4)).outputs[0], .8, .03)
z = 0
for i, (w, turn, dx) in enumerate(((1.9, 7, 0), (1.84, 4, .05), (1.8, 9, -.04))):
    kit.slab('scarf', w, .92, .15, .1, wool, loc=(-3.15 + dx, .62, z), rot=(0, 0, turn), bevel=.07)
    if i < 2:
        for f in range(20):
            x, y = -3.15 + dx + w / 2 - .02, .22 + f * .042 + (.1 if i else .06)
            kit.tube('fringe', [(x, y, z + .08), (x + .13, y + random.uniform(-.02, .02), z + .07), (x + .26, y + random.uniform(-.04, .04), max(.02, z - .03))], .013, wool)
    z += .145

kit.laptop(os.path.join(textures, 'tp-laptop.png'), (-.52, .05, 0), 4, 73, .92)
kit.phone(os.path.join(textures, 'tp-phone.png'), 1480 / 720, (2.02, -.45, 0), -8, 77, .92, .12)

kit.area((-7, 7, 9), (0, 0, .3), 2.6, 1500, (.84, .92, 1))
kit.area((8, 6.5, 8), (.4, 0, .3), 2.6, 1100, (1, .9, .74))
kit.area((-6, -4, 4), (-.5, 0, .5), 4.5, 120, (.62, .8, 1))
kit.area((.5, -7.5, 4.6), (0, .3, .4), 5, 130, (1, .93, .84))
kit.area((0, 250, 260), (0, 380, PITCH), 420, 1000000, (.93, .97, 1))
kit.ambient((.4, .5, .8), .2)
kit.camera((.12, -8.7, 2.05), (.12, .4, 1.0), 47, (-.4, .5, .9), .3)
kit.passes(out, 6.3, 18, exposure=.1)
