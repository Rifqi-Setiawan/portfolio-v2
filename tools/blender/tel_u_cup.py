"""Tel-U Cup cover: a bench beside an indoor court, an hour before the first match."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Matrix, Vector
import kit

out, draft = kit.args()
textures = os.environ['COVER_TEXTURES']
random.seed(17)
kit.start(320, draft)

bench = kit.wood('bench', (.12, .04, .017), (.25, .095, .042), (.38, .165, .08), 1., 'x', .32, .45)
y = -1.75
for i in range(4):
    kit.box('slat', -8, 8, y, y + 1.02, -.2, 0, bench, .035)
    y += 1.07
kit.box('bench frame', -7.6, 7.6, -1.5, 2.3, -1, -.2, kit.principled('bench steel', (.04, .042, .045), .4, .8), .02)

# the hall, one unit is 11 cm: a glossy court, bleachers and high windows
FLOOR = -6
maple = kit.wood('court', (.36, .17, .06), (.5, .26, .1), (.6, .34, .15), .16, 'x', .16, .8)
kit.box('court', -200, 200, 3, 600, FLOOR - 1, FLOOR, maple, 0)
line = kit.principled('line', (.85, .82, .75), .4)
key = kit.principled('key', (.42, .035, .02), .22, Coat_Weight=.8)
kit.box('key', 26, 74, 180, 360, FLOOR, FLOOR + .05, key, 0)
for x0, x1, y0, y1 in ((-230, 230, 100, 102.4), (-230, 230, 430, 432.4), (-1, .4, 100, 432), (25, 26.4, 180, 361), (74, 75.4, 180, 361), (25, 75, 360, 362.4), (190, 191.6, 100, 432), (-191.6, -190, 100, 432)):
    kit.box('line', x0, x1, y0, y1, FLOOR + .05, FLOOR + .1, line, 0)
circle = kit.ring('circle', 42, .8, line, (0, 266, FLOOR))
circle.scale.z = .1

wall = kit.principled('hall wall', (.42, .34, .26), .9)
green = kit.principled('wall pad', (.03, .1, .075), .7)
steel = kit.principled('window bars', (.06, .055, .05), .5, .6)
kit.box('back wall low', -330, 330, 560, 562, FLOOR, 40, wall, 0)
kit.box('back wall high', -330, 330, 560, 562, 76, 120, wall, 0)
kit.box('pads', -330, 330, 558.5, 560, FLOOR, 20, green, .2)
kit.backdrop('daylight', [(0, (1, .72, .36)), (.5, (1, .84, .55)), (1, (.9, .9, .82))], -330, 330, 566, 38, 78, 3.2)
for i in range(34):
    x = -330 + i * 20
    kit.box('bar', x - 1, x + 1, 559, 561, 40, 76, steel, 0)
for z in (52, 64):
    kit.box('bar', -330, 330, 559, 561, z - .6, z + .6, steel, 0)
for i in range(8):  # roof trusses
    yy = 160 + i * 52
    kit.box('truss', -330, 330, yy, yy + 3, 74, 78, steel, .1)

# bleachers in the hall's red, with a few rows pulled out
seat = [kit.principled(f'seat {i}', c, .42, Coat_Weight=.3) for i, c in enumerate(((.3, .016, .01), (.22, .012, .009)))]
for row in range(8):
    z, yy = FLOOR + 4 + row * 5.2, 462 + row * 9
    kit.box('step', -300, 300, yy, yy + 9, FLOOR, z, wall, .1)
    for i in range(67):
        x = -298 + i * 8.9
        if i % 11 == 10:
            continue
        kit.box('seat', x, x + 7.2, yy + 1.5, yy + 6, z, z + 1.2, seat[i // 11 % 2], .3)
        kit.box('seat back', x, x + 7.2, yy + 5.6, yy + 6.4, z + 1, z + 4.2, seat[i // 11 % 2], .3)

# the far hoop
white = kit.principled('backboard', (.75, .75, .72), .25)
kit.box('hoop post', 108, 112, 331, 335, FLOOR, 28, green, .3)
kit.box('hoop arm', 92, 110, 332, 334, 26, 29, green, .3)
kit.box('backboard', 90, 92, 319, 347, 20, 38, white, .2)
kit.ring('rim', 4.4, .4, key, (85, 333, 23))

# a basketball: eight panels, black seams, a pebbled skin
hide = kit.principled('ball', (.62, .2, .045), .58)
kit.bump(hide.node_tree, kit.noise(hide.node_tree, 58, 2).outputs[0], .55, .012)
seam = kit.principled('seam', (.012, .01, .009), .6)
R = .82
ball = kit.ball('basketball', R, hide, 96)
ball.location, ball.rotation_euler = (3.02, 1.35, R), (.5, .35, .4)
def seam_(points):
    kit.tube('seam', [tuple(Vector(p).normalized() * R * 1.001) for p in points], .0135, seam, ball)
circle_ = [2 * math.pi * i / 48 for i in range(49)]
seam_([(math.cos(a), math.sin(a), 0) for a in circle_])
seam_([(0, math.cos(a), math.sin(a)) for a in circle_])
for s in (-1, 1):
    seam_([(s * (.62 + .2 * math.cos(2 * a)), math.cos(a) * .8, math.sin(a) * .8) for a in circle_])

# the cup everyone plays for
gold = kit.principled('gold', (.86, .55, .16), .17, 1.)
base = kit.principled('cup base', (.02, .016, .014), .2, Coat_Weight=1.)
tx, ty = -3.0, 1.5
kit.slab('cup plinth', .92, .92, .3, .06, base, loc=(tx, ty, 0), rot=(0, 0, 12), bevel=.03)
kit.slab('cup plate', .46, .012, .15, .004, gold, loc=(tx + .1, ty - .47, .08), rot=(0, 0, 12), bevel=.002)
kit.lathe('cup', [(0, .3), (.33, .3), (.34, .34), (.22, .4), (.09, .52), (.07, .72), (.13, .78), (.13, .82), (.07, .88), (.1, .98), (.3, 1.12), (.47, 1.42), (.54, 1.86), (.57, 1.9), (.55, 1.93), (.51, 1.88), (.44, 1.44), (.26, 1.16), (0, 1.1)], gold, loc=(tx, ty, 0), segments=128)
for s in (-1, 1):
    kit.tube('cup handle', [(tx + s * .5, ty, 1.74), (tx + s * .86, ty, 1.84), (tx + s * .9, ty, 1.42), (tx + s * .62, ty, 1.18), (tx + s * .32, ty, 1.18)], .036, gold)
# a ribbon with a medal in front of it
ribbon = kit.principled('ribbon', (.5, .03, .02), .6)
def strap(points, width):
    verts = []
    for i, p in enumerate(points):
        a, b = Vector(points[max(0, i - 1)]), Vector(points[min(len(points) - 1, i + 1)])
        side = (b - a).cross(Vector((0, 0, 1))).normalized() * width / 2
        verts += [tuple(Vector(p) - side), tuple(Vector(p) + side)]
    me = bpy.data.meshes.new('ribbon')
    me.from_pydata(verts, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(points) - 1)])
    kit.smooth(kit.add('ribbon', me, ribbon))
strap([(-3.5 + .9 * t, -.1 - .85 * t + .16 * math.sin(4 * t), .016) for t in [i / 24 for i in range(25)]], .2)
strap([(-3.1 + .5 * t, .1 - 1.05 * t - .12 * math.sin(3 * t), .024) for t in [i / 24 for i in range(25)]], .2)
kit.lathe('medal', [(0, 0), (.3, 0), (.32, .015), (.32, .04), (.29, .055), (.25, .042), (0, .042)], gold, loc=(-2.55, -1.12, .01), segments=80)

kit.laptop(os.path.join(textures, 'tc-laptop.png'), (-.52, .05, 0), 4, 73, .92)
kit.phone(os.path.join(textures, 'tc-phone.png'), 1420 / 800, (1.92, -.5, 0), -8, 77, .88, .1)

kit.sun((5.8, -5.6, -3.4), 9, (1, .76, .46), 1.6)
kit.area((-6, 7, 6.5), (0, 0, .4), 3.5, 620, (1, .86, .62))
kit.area((6, -4, 4.4), (.5, 0, .5), 4.5, 130, (.88, .92, 1))
kit.area((0, -7.5, 4.6), (0, .3, .4), 5, 150, (1, .93, .84))
kit.area((0, 330, 72), (0, 330, FLOOR), 300, 330000, (1, .88, .68))
kit.ambient((1, .82, .62), .3)
kit.camera((.12, -8.7, 2.05), (.12, .4, 1.0), 47, (-.4, .5, .9), .3)
kit.passes(out, 6.3, 18, exposure=.05)
