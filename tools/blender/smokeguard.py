"""SmokeGuard cover: the attendant's ledge at a petrol station, dusk. An invented station, no brand."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Matrix
import kit

out, draft = kit.args()
textures = os.environ['COVER_TEXTURES']
random.seed(9)
kit.start(320, draft)

concrete = kit.principled('ledge', (.3, .27, .24), .72)
nt = concrete.node_tree
tone = kit.ramp(nt, [(.3, (.17, .15, .135)), (.52, (.29, .26, .235)), (.75, (.4, .365, .33))])
nt.links.new(kit.noise(nt, .9, 10, .66, .4).outputs[0], tone.inputs[0])
nt.links.new(tone.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
kit.bump(nt, kit.noise(nt, 14, 8, .7).outputs[0], .3, .02)
kit.slab('ledge', 16, 4.4, .5, .03, concrete, loc=(0, .3, -.5), bevel=.03)
kit.box('wall', -8, 8, -1.7, 2.3, -8, -.5, concrete, .01)

# forecourt, about nine times larger than the table things: one unit is 11 cm
asphalt = kit.principled('asphalt', (.045, .042, .04), .32)
kit.bump(asphalt.node_tree, kit.noise(asphalt.node_tree, .3, 8, .7).outputs[0], .25, .3)
FAR = 330  # how far the pumps stand behind the ledge
kit.box('asphalt', -900, 900, 3, 1500, -9, -8.6, asphalt, 0)
paint = kit.principled('paint', (.7, .6, .35), .7)
for x in (-46, 0, 46):
    kit.box('lane', x - .8, x + .8, 14, 900, -8.6, -8.55, paint, 0)
white = kit.principled('white panel', (.72, .68, .62), .4)
red = kit.principled('red panel', (.5, .03, .015), .35, Coat_Weight=.4)
dark = kit.principled('rubber', (.015, .015, .016), .5)
steel = kit.principled('steel', (.5, .48, .45), .3, 1.)
tube = kit.emitter('canopy light', (1, .9, .72), 30)
glow = kit.emitter('display', (1, .74, .36), 5)
window = kit.emitter('shop window', (1, .74, .42), 3.2)
shelf = kit.emitter('shop shelf', (.9, .45, .2), 1.3)

before = set(bpy.context.scene.objects)
kit.box('canopy', -112, 118, 62, 178, 33, 41, white, .4)
kit.box('canopy band', -112.5, 118.5, 61.5, 178.5, 35, 39.5, red, .3)
kit.box('canopy soffit', -110, 116, 64, 176, 32.6, 33, white, .1)
for x in (-88, -44, 0, 44, 88):
    for y in (82, 120, 158):
        kit.box('light', x - 8, x + 8, y - 4, y + 4, 32.2, 32.6, tube, .1)
for x in (-66, 66):
    for y in (92, 150):
        kit.box('pillar', x - 2.6, x + 2.6, y - 2.6, y + 2.6, -8.6, 33, white, .3)
        kit.box('pillar guard', x - 3, x + 3, y - 3, y + 3, -8.6, 2, red, .3)
        kit.slab('island', 34, 12, 1.6, 4, white, loc=(x, y, -8.6), bevel=.3)
        for side in (-1, 1):
            p = kit.empty((x + side * 10.5, y, -7))
            kit.slab('pump', 7, 5, 15.5, .8, white, p, bevel=.3)
            kit.slab('pump head', 7.4, 5.4, 4.6, .8, red, p, (0, 0, 15.5), bevel=.4)
            kit.box('pump display', -2.6, 2.6, -2.75, -2.55, 10, 13.6, glow, .05, p)
            kit.box('pump base', -3.55, 3.55, -2.6, 2.6, 0, 2.6, dark, .1, p)
            for h in (-2.1, 2.1):
                kit.box('nozzle', h - .5, h + .5, -3.5, -2.5, 5.2, 8.4, dark, .2, p)
                kit.tube('hose', [(h, -2.9, 5.6), (h * 1.5, -4.4, 1.4), (h * 2, -3.4, 4), (h * 1.75, -2.6, 13)], .24, dark, p)
kit.box('shop', -110, 60, 250, 300, -8.6, 22, white, .4)
kit.box('shop fascia', -111, 61, 249, 250, 15, 22, red, .2)
for i in range(9):
    kit.box('shop glass', -106 + i * 18, -91 + i * 18, 248.8, 249.4, -5, 13, window, 0)
    for z in (-2, 2, 6):
        kit.box('shelf', -105 + i * 18, -92 + i * 18, 248.4, 248.7, z, z + 1.7, shelf, 0)

# a car waiting under the canopy, only ever a soft shape
paintwork = kit.principled('car', (.09, .12, .17), .18, .5, Coat_Weight=1.)
car = kit.empty((30, 112, -8.6), (0, 0, 8))
kit.slab('car body', 38, 16, 6, 3.4, paintwork, car, (0, 0, 2.6), bevel=1.6)
kit.slab('car cabin', 21, 13.5, 5.2, 4, dark, car, (-1.5, 0, 8.4), bevel=2)
for x in (-11.5, 11.5):
    w = kit.lathe('wheel', [(0, -1), (3, -1), (3.2, -.6), (3.2, .6), (3, 1), (0, 1)], dark, car, (x, -7.2, 3.1))
    w.rotation_euler = (math.pi / 2, 0, 0)
kit.box('head lamp', 18.6, 19.2, -6.4, -3, 5.4, 7, tube, .1, car)

# trees and the sky behind
station = kit.empty((0, FAR, 0))
for o in set(bpy.context.scene.objects) - before:
    if o.parent is None and o is not station:
        o.parent = station

leaves = kit.principled('trees', (.05, .055, .02), .95)
for _ in range(60):
    o = kit.ball('tree', 1, leaves, 16)
    x = random.choice((-1, 1)) * random.uniform(60, 520)
    s = random.uniform(16, 34)
    o.location, o.scale = (x, random.uniform(700, 860), random.uniform(0, 26)), (s, s * .8, s * .85)
kit.backdrop('sky', [(0, (.7, .3, .1)), (.36, (1, .5, .18)), (.48, (1, .64, .34)), (.62, (.66, .5, .46)), (1, (.2, .25, .4))], -1400, 1400, 1450, -430, 760, .8)

# the camera that watches: a bullet housing on a short post, focused like the devices
housing = kit.principled('camera housing', (.68, .66, .62), .3, Coat_Weight=.3)
lens = kit.principled('lens', (.004, .004, .006), .03, Coat_Weight=1.)
post = kit.empty((-2.95, 1.0, 0))
kit.lathe('post foot', [(0, 0), (.42, 0), (.42, .07), (.36, .1), (0, .1)], housing, post)
kit.lathe('post', [(.075, .08), (.075, 1.72), (0, 1.74)], steel, post, segments=40)
kit.ball('joint', .13, housing, 32).location = (-2.95, 1.0, 1.76)
head = kit.empty((-2.95, 1.0, 1.98), (94, 0, 24))
kit.lathe('housing', [(0, -.95), (.24, -.95), (.29, -.9), (.3, -.75), (.3, .72), (.285, .76), (.25, .76), (.245, .66), (0, .66)], housing, head, segments=72)
kit.lathe('face', [(0, .668), (.245, .668)], lens, head, segments=60)
kit.lathe('eye', [(0, .74), (.06, .735), (.1, .71), (.115, .67)], lens, head, segments=48)
kit.lathe('eye ring', [(.115, .67), (.12, .715), (.135, .715), (.14, .67)], steel, head, segments=48)
diode = kit.emitter('infrared', (1, .04, .015), 7)
for i in range(10):
    o = kit.ball('diode', .017, diode, 10)
    o.parent, o.location = head, (.19 * math.cos(i * .628), .19 * math.sin(i * .628), .672)
kit.slab('hood', .5, 1.45, .03, .06, housing, kit.empty((0, .285, -.02), (90, 0, 0), head), (0, .1, -.02), bevel=.01)

kit.monitor(os.path.join(textures, 'sg-feed.png'), .75, (-.62, .62, 0), 5, 2.95, .92)
kit.phone(os.path.join(textures, 'sg-phone.png'), 1595 / 780, (1.98, -.6, 0), -8, 78, .92, .125)

kit.sun((5.6, -5.4, -2.6), 9, (1, .56, .25), 1.6)
kit.area((7, 6, 6), (.5, 0, .4), 3, 520, (1, .86, .66))
kit.area((-6, -4, 4), (-.5, .3, .6), 4.5, 170, (.8, .86, 1))
kit.area((.5, -7.5, 4.6), (0, .3, .4), 5, 140, (1, .92, .84))
kit.area((0, 110 + FAR, 31), (0, 110 + FAR, -8), 130, 160000, (1, .88, .7))
kit.ambient((.7, .6, .62), .22)
kit.camera((.12, -8.7, 2.05), (.12, .4, 1.12), 47, (-.5, .5, .9), .3)
kit.passes(out, 6.3, 18, exposure=.1)
