"""Shared pieces for the project covers. Runs inside Blender (tested with 5.2 LTS)."""
import bpy, bmesh, math, os, sys, time
from mathutils import Vector

W, H = 2000, 1125


def args():
    rest = sys.argv[sys.argv.index('--') + 1:]
    return rest[0], '--draft' in rest


def start(samples, draft):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    prefs = bpy.context.preferences.addons['cycles'].preferences
    device = 'CPU'
    for kind in ('OPTIX', 'CUDA'):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
        except TypeError:
            continue
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            device = kind
            break
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU' if device == 'CPU' else 'GPU'
    sc.cycles.samples = 48 if draft else samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 14
    sc.cycles.transmission_bounces = 12
    sc.cycles.transparent_max_bounces = 16
    sc.cycles.caustics_refractive = sc.cycles.caustics_reflective = False
    sc.cycles.sample_clamp_indirect = 6
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.resolution_percentage = 50 if draft else 100
    sc.render.film_transparent = False
    print('DEVICE', device)
    return sc


# ---- materials ---------------------------------------------------------------------------------

def principled(name, color=(.8, .8, .8), rough=.5, metal=0., **inputs):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    for key, value in inputs.items():
        b.inputs[key.replace('_', ' ')].default_value = value
    return m


def ramp(nt, stops):
    r = nt.nodes.new('ShaderNodeValToRGB')
    while len(r.color_ramp.elements) < len(stops):
        r.color_ramp.elements.new(.5)
    for e, (pos, color) in zip(r.color_ramp.elements, stops):
        e.position, e.color = pos, (*color, 1)
    return r


def noise(nt, scale, detail=6, rough=.55, distort=0., stretch=(1, 1, 1), coord='Object'):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = stretch
    n = nt.nodes.new('ShaderNodeTexNoise')
    for key, value in (('Scale', scale), ('Detail', detail), ('Roughness', rough), ('Distortion', distort)):
        n.inputs[key].default_value = value
    nt.links.new(tc.outputs[coord], mp.inputs[0])
    nt.links.new(mp.outputs[0], n.inputs['Vector'])
    return n


def bump(nt, source, strength, distance=.02, into=None):
    b = nt.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = strength, distance
    nt.links.new(source, b.inputs['Height'])
    if into:
        nt.links.new(into.outputs[0], b.inputs['Normal'])
    nt.links.new(b.outputs[0], nt.nodes['Principled BSDF'].inputs['Normal'])
    return b


def wood(name, dark, mid, light, scale=1., along='x', rough=.36, coat=.25):
    """Long grain, fine pores and a slow colour drift between boards."""
    m = principled(name, mid, rough, Coat_Weight=coat, Coat_Roughness=.22)
    nt = m.node_tree
    s = (.22, 3.4, 3.4) if along == 'x' else (3.4, 3.4, .22) if along == 'z' else (3.4, .22, 3.4)
    fine = (1.2, 60, 60) if along == 'x' else (60, 60, 1.2) if along == 'z' else (60, 1.2, 60)
    grain = noise(nt, 1.5 * scale, 8, .62, 1.6, s)
    pores = noise(nt, 1.6 * scale, 3, .5, 0, fine)
    r = ramp(nt, [(.28, dark), (.5, mid), (.74, light)])
    nt.links.new(grain.outputs[0], r.inputs[0])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
    mix.inputs[0].default_value = .5
    pr = ramp(nt, [(.36, (.42, .36, .3)), (.56, (1, 1, 1))])
    nt.links.new(pores.outputs[0], pr.inputs[0])
    nt.links.new(r.outputs[0], mix.inputs[6])
    nt.links.new(pr.outputs[0], mix.inputs[7])
    b = nt.nodes['Principled BSDF']
    nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    rr = nt.nodes.new('ShaderNodeMapRange')
    rr.inputs['To Min'].default_value, rr.inputs['To Max'].default_value = rough + .12, rough - .06
    nt.links.new(grain.outputs[0], rr.inputs[0])
    nt.links.new(rr.outputs[0], b.inputs['Roughness'])
    bump(nt, pores.outputs[0], .16, .004)
    return m


def speckled(name, colors, scale, rough=.6, bumps=.35, sss=.12, coat=0., distance=.02):
    """Baked goods: mottled browning, a little light through the crumb, uneven surface."""
    m = principled(name, colors[1], rough, Coat_Weight=coat, Coat_Roughness=.18,
                   Subsurface_Weight=sss, Subsurface_Radius=(.05, .025, .01), Subsurface_Scale=.5)
    nt = m.node_tree
    n = noise(nt, scale, 8, .6)
    r = ramp(nt, [(.3, colors[0]), (.5, colors[1]), (.72, colors[2])])
    nt.links.new(n.outputs[0], r.inputs[0])
    nt.links.new(r.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
    f = noise(nt, scale * 5, 5, .6)
    bump(nt, f.outputs[0], bumps, distance)
    return m


def emitter(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    e, o = nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeOutputMaterial')
    e.inputs[0].default_value, e.inputs[1].default_value = (*color, 1), strength
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


def picture(name, path, strength):
    m = emitter(name, (1, 1, 1), strength)
    nt = m.node_tree
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(screenshot(path))
    t.interpolation = 'Cubic'
    t.extension = 'EXTEND'
    nt.links.new(t.outputs[0], next(n for n in nt.nodes if n.type == 'EMISSION').inputs[0])
    return m


def clear_glass(name='glass', tint=(.97, .985, .975)):
    """Refracts for the camera but lets light straight through, so contents are lit without caustics."""
    m = principled(name, (1, 1, 1), .0, Transmission_Weight=1., IOR=1.45)
    nt = m.node_tree
    path, clear, mix = (nt.nodes.new(k) for k in ('ShaderNodeLightPath', 'ShaderNodeBsdfTransparent', 'ShaderNodeMixShader'))
    either = nt.nodes.new('ShaderNodeMath')
    either.operation = 'MAXIMUM'
    clear.inputs[0].default_value = (*tint, 1)
    nt.links.new(path.outputs['Is Shadow Ray'], either.inputs[0])
    nt.links.new(path.outputs['Is Diffuse Ray'], either.inputs[1])
    nt.links.new(either.outputs[0], mix.inputs[0])
    nt.links.new(nt.nodes['Principled BSDF'].outputs[0], mix.inputs[1])
    nt.links.new(clear.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes['Material Output'].inputs[0])
    return m


def garden(name, stops, scale, strength):
    """Out-of-focus foliage: soft colour drift, never a hard edge."""
    m = emitter(name, (1, 1, 1), strength)
    nt = m.node_tree
    a, b = noise(nt, scale, 2, .45, .6), noise(nt, scale * 3.1, 2, .5, .3)
    mix = nt.nodes.new('ShaderNodeMath')
    mix.operation = 'MULTIPLY_ADD'
    mix.inputs[1].default_value = .45
    scaled = nt.nodes.new('ShaderNodeMath')
    scaled.operation = 'MULTIPLY'
    scaled.inputs[1].default_value = .55
    nt.links.new(a.outputs[0], scaled.inputs[0])
    nt.links.new(b.outputs[0], mix.inputs[0])
    nt.links.new(scaled.outputs[0], mix.inputs[2])
    r = ramp(nt, stops)
    r.color_ramp.interpolation = 'EASE'
    nt.links.new(mix.outputs[0], r.inputs[0])
    nt.links.new(r.outputs[0], next(n for n in nt.nodes if n.type == 'EMISSION').inputs[0])
    return m


# ---- geometry ----------------------------------------------------------------------------------

def add(name, me, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if mat:
        me.materials.append(mat)
    o.parent, o.location = parent, loc
    o.rotation_euler = [math.radians(a) for a in rot]
    return o


def empty(loc, rot=(0, 0, 0), parent=None):
    return add('pivot', None, None, parent, loc, rot)


def smooth(o, bevel=0., segments=3, subdivide=0):
    for p in o.data.polygons:
        p.use_smooth = True
    if bevel:
        b = o.modifiers.new('bevel', 'BEVEL')
        b.width, b.segments, b.limit_method, b.harden_normals = bevel, segments, 'ANGLE', True
    if subdivide:
        s = o.modifiers.new('subdivide', 'SUBSURF')
        s.levels = s.render_levels = subdivide
    return o


def outline(w, d, r, steps=12):
    pts = []
    for cx, cy, a0 in ((w/2-r, d/2-r, 0), (r-w/2, d/2-r, 90), (r-w/2, r-d/2, 180), (w/2-r, r-d/2, 270)):
        for i in range(steps + 1):
            a = math.radians(a0 + i * 90 / steps)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def slab(name, w, d, h, r, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), bevel=.01):
    pts = outline(w, d, r)
    n = len(pts)
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, y, 0) for x, y in pts] + [(x, y, h) for x, y in pts], [],
                   [tuple(reversed(range(n))), tuple(range(n, 2*n))]
                   + [(i, (i+1) % n, n + (i+1) % n, n + i) for i in range(n)])
    return smooth(add(name, me, mat, parent, loc, rot), bevel)


def sheet(name, w, h, r, mat, parent, loc):
    """A flat rounded screen with its image mapped edge to edge."""
    pts = outline(w, h, r)
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, y, 0) for x, y in pts], [], [tuple(range(len(pts)))])
    uv = me.uv_layers.new()
    for i, (x, y) in enumerate(pts):
        uv.data[i].uv = (x / w + .5, y / h + .5)
    o = add(name, me, mat, parent, loc)
    o['screen'] = True
    return o


def lathe(name, profile, mat, parent=None, loc=(0, 0, 0), segments=96):
    """Revolve (radius, height) pairs around the vertical axis."""
    verts, faces, n = [], [], len(profile)
    for s in range(segments):
        a = 2 * math.pi * s / segments
        verts += [(r * math.cos(a), r * math.sin(a), z) for r, z in profile]
    for s in range(segments):
        t = (s + 1) % segments
        faces += [(s*n+i, t*n+i, t*n+i+1, s*n+i+1) for i in range(n - 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    o = add(name, me, mat, parent, loc)
    w = o.modifiers.new('weld', 'WELD')
    w.merge_threshold = 1e-5
    return smooth(o)


_shared = {}


def shared(key, build):
    """One mesh for every repeat: hundreds of biscuits build and render as instances."""
    if key not in _shared:
        _shared[key] = build()
        return _shared[key]
    first = _shared[key]
    o = first.copy()
    bpy.context.scene.collection.objects.link(o)
    return o


def ball(name, radius, mat, segments=32):
    def build():
        me = bpy.data.meshes.new(name)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=segments // 2, radius=radius)
        bm.to_mesh(me)
        bm.free()
        return smooth(add(name, me, mat))
    return shared((name, radius, segments, mat.name), build)


def ring(name, major, minor, mat, loc):
    n, m = 72, 10
    verts = [((major + minor * math.cos(b)) * math.cos(a), (major + minor * math.cos(b)) * math.sin(a), minor * math.sin(b))
             for a in [2 * math.pi * i / n for i in range(n)] for b in [2 * math.pi * j / m for j in range(m)]]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], [(i*m+j, (i+1)%n*m+j, (i+1)%n*m+(j+1)%m, i*m+(j+1)%m) for i in range(n) for j in range(m)])
    return smooth(add(name, me, mat, None, loc))


def tube(name, points, radius, mat, parent=None):
    c = bpy.data.curves.new(name, 'CURVE')
    c.dimensions, c.bevel_depth, c.bevel_resolution = '3D', radius, 4
    s = c.splines.new('NURBS')
    s.points.add(len(points) - 1)
    for p, co in zip(s.points, points):
        p.co = (*co, 1)
    s.use_endpoint_u, s.order_u = True, 3
    return add(name, c, mat, parent)


def screenshot(path):
    """The repository keeps the screenshots as WebP; a PNG next to it wins."""
    return path if os.path.exists(path) else os.path.splitext(path)[0] + '.webp'


def box(name, x0, x1, y0, y1, z0, z1, mat, bevel=.006, parent=None):
    me = bpy.data.meshes.new(name)
    v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    me.from_pydata(v, [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    return smooth(add(name, me, mat, parent), bevel, 2)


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


def scatter(name, shapes, places, mat, parent=None):
    """Copies of small meshes merged into one: `places` holds (shape index, matrix)."""
    verts, faces = [], []
    raw = [([v.co.copy() for v in s.vertices], [tuple(p.vertices) for p in s.polygons]) for s in shapes]
    for i, matrix in places:
        n = len(verts)
        verts += [matrix @ co for co in raw[i][0]]
        faces += [tuple(n + v for v in f) for f in raw[i][1]]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    return smooth(add(name, me, mat, parent))


def printed(name, path, rough=.8, **inputs):
    """A lit surface with a picture on it, such as paper."""
    m = principled(name, (1, 1, 1), rough, **inputs)
    t = m.node_tree.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(screenshot(path))
    m.node_tree.links.new(t.outputs[0], m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    return m


def backdrop(name, stops, x0, x1, y, z0, z1, strength, visible_light=False):
    """A sky or a far view: colour runs from the bottom to the top."""
    m = emitter(name, (1, 1, 1), strength)
    nt = m.node_tree
    tc, sep, r = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeSeparateXYZ'), ramp(nt, stops)
    r.color_ramp.interpolation = 'EASE'
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs[2], r.inputs[0])
    nt.links.new(r.outputs[0], next(n for n in nt.nodes if n.type == 'EMISSION').inputs[0])
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [], [(0, 1, 2, 3)])
    o = add(name, me, m)
    o.visible_shadow = False
    o.visible_diffuse = visible_light
    return o


# ---- devices -----------------------------------------------------------------------------------

def device(build):
    """Mark everything a builder adds as foreground, for the layered passes."""
    def tagged(*a, **k):
        before = set(bpy.context.scene.objects)
        root = build(*a, **k)
        for o in set(bpy.context.scene.objects) - before:
            o['device'] = True
        return root
    return tagged


@device
def laptop(image, loc, turn, open_angle=72, glow=1.):
    """Origin: middle of the base. 3.2 units wide, screen 16:10. Carries no brand."""
    alu = principled('aluminium', (.47, .47, .49), .3, 1.)
    nt = alu.node_tree
    bump(nt, noise(nt, 260, 2).outputs[0], .035, .002)
    black = principled('bezel', (.006, .006, .007), .16)
    keys = principled('keys', (.014, .014, .016), .5)
    root = empty(loc, (0, 0, turn))
    slab('base', 3.2, 2.22, .085, .13, alu, root, (0, 0, .025), bevel=.022)
    for x in (-1.35, 1.35):
        for y in (-.9, .9):
            slab('foot', .2, .1, .03, .04, black, root, (x, y, 0), bevel=.004)
    slab('well', 2.76, 1.02, .004, .05, principled('well', (.03, .03, .032), .5), root, (0, .4, .1075), bevel=.001)
    rows = [(14, .1), (14, .168), (14, .168), (13, .168), (12, .168)]
    y = .85
    for count, depth in rows:
        width = 2.68 / count
        for c in range(count):
            slab('key', width - .026, depth - .024, .014, .02, keys, root,
                 ((c - (count - 1) / 2) * width, y - depth / 2, .1105), bevel=.005)
        y -= depth
    widths = [.168, .168, .168, .21, .98, .21, .168, .168, .168, .168]
    x = -sum(widths) / 2
    for w in widths:
        slab('key', w - .026, .144, .014, .02, keys, root, (x + w / 2, y - .084, .1105), bevel=.005)
        x += w
    slab('trackpad', 1.24, .76, .002, .045, principled('trackpad', (.4, .4, .42), .24, 1.), root, (0, -.64, .1095), bevel=.001)
    slab('notch', .42, .05, .03, .024, principled('notch', (.2, .2, .21), .35, 1.), root, (0, -1.1, .085), bevel=.004)
    lid = empty((0, 1.05, .125), (open_angle, 0, 0), root)
    slab('lid', 3.2, 2.14, .045, .13, alu, lid, (0, 1.07, -.05), bevel=.018)
    slab('glass', 3.16, 2.1, .004, .115, black, lid, (0, 1.07, -.005), bevel=.0015)
    slab('hinge', 2.5, .1, .09, .04, principled('hinge', (.02, .02, .022), .4), root, (0, 1.05, .06), bevel=.02)
    sheet('laptop screen', 3.03, 3.03 * 10 / 16, .045, picture('laptop picture', image, glow), lid, (0, 1.085, .0015))
    return root


@device
def phone(image, aspect, loc, turn, lean=74, glow=1., corner=.1):
    """Origin: foot of the stand. `aspect` is height / width of the screenshot."""
    root = empty(loc, (0, 0, turn))
    metal = principled('phone frame', (.075, .075, .08), .28, 1.)
    stand = principled('stand', (.62, .6, .57), .34, 1.)
    w = .86
    h = w * aspect
    body = empty((0, 0, .13), (lean, 0, 0), root)
    slab('phone', w + .085, h + .085, .07, .15, metal, body, (0, h / 2 + .043, -.075), bevel=.022)
    slab('phone glass', w + .06, h + .06, .005, .138, principled('phone glass', (.004, .004, .005), .07), body, (0, h / 2 + .043, -.006), bevel=.002)
    sheet('phone screen', w, h, corner, picture('phone picture', image, glow), body, (0, h / 2 + .043, .0008))
    slab('stand foot', .98, .8, .035, .1, stand, root, (0, .24, 0), bevel=.012)
    slab('stand lip', .98, .1, .13, .045, stand, root, (0, -.085, .0), bevel=.014)
    slab('stand back', .5, 1.1, .035, .08, stand, empty((0, .02, .05), (lean, 0, 0), root), (0, .55, -.13), bevel=.01)
    return root


@device
def monitor(image, aspect, loc, turn, width=3., glow=1.):
    """A slim field monitor on a foot. `aspect` is height / width of its picture."""
    root = empty(loc, (0, 0, turn))
    shell = principled('monitor shell', (.022, .023, .025), .42)
    h = width * aspect
    slab('monitor foot', width * .42, .8, .05, .08, shell, root, (0, .1, 0), bevel=.014)
    slab('monitor neck', .34, .12, .5, .04, shell, root, (0, .3, .03), bevel=.014)
    body = empty((0, .16, .3), (84, 0, 0), root)
    slab('monitor', width + .14, h + .14, .11, .07, shell, body, (0, h / 2 + .07, -.12), bevel=.02)
    sheet('monitor screen', width, h, .02, picture('monitor picture', image, glow), body, (0, h / 2 + .07, .0008))
    return root


# ---- light, camera, passes ---------------------------------------------------------------------

def aim(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()


def area(loc, target, size, power, color, visible=False):
    l = bpy.data.lights.new('area', 'AREA')
    l.size, l.energy, l.color = size, power, color
    o = add('area', l, None, None, loc)
    aim(o, target)
    o.visible_camera = visible
    return o


def sun(direction, power, color, angle=1.5):
    l = bpy.data.lights.new('sun', 'SUN')
    l.energy, l.color, l.angle = power, color, math.radians(angle)
    o = add('sun', l, None)
    aim(o, direction)
    return o


def ambient(color, strength):
    w = bpy.data.worlds.new('world')
    bpy.context.scene.world = w
    w.use_nodes = True
    b = w.node_tree.nodes['Background']
    b.inputs[0].default_value, b.inputs[1].default_value = (*color, 1), strength


def camera(loc, target, lens, focus, fstop):
    c = bpy.data.cameras.new('camera')
    o = add('camera', c, None, None, loc)
    aim(o, target)
    c.lens, c.clip_end = lens, 4000
    c.dof.use_dof = True
    c.dof.aperture_fstop = fstop
    c.dof.aperture_blades = 0
    forward = o.matrix_basis.to_3x3() @ Vector((0, 0, -1))
    c.dof.focus_distance = (Vector(focus) - o.location).dot(forward)
    bpy.context.scene.camera = o
    return o


def flat(name, node, **values):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    n = nt.nodes.new(node)
    for key, value in values.items():
        n.inputs[key].default_value = value
    nt.links.new(n.outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    return m


def depth_material(near, far):
    m = flat('depth', 'ShaderNodeEmission')
    nt = m.node_tree
    data, inverse, span = (nt.nodes.new(k) for k in ('ShaderNodeCameraData', 'ShaderNodeMath', 'ShaderNodeMapRange'))
    inverse.operation = 'DIVIDE'
    inverse.inputs[0].default_value = 1
    for key, value in zip(('From Min', 'From Max', 'To Min', 'To Max'), (1 / far, 1 / near, 0, 1)):
        span.inputs[key].default_value = value
    nt.links.new(data.outputs['View Z Depth'], inverse.inputs[1])
    nt.links.new(inverse.outputs[0], span.inputs[0])
    nt.links.new(span.outputs[0], next(n for n in nt.nodes if n.type == 'EMISSION').inputs[0])
    return m


def passes(out, near, far, look='AgX - Medium High Contrast', exposure=0.):
    """Everything a layered cover needs, all from one camera:
    scene.png        the finished picture
    plate.png        the same room without its devices, but with their shadows and reflections
    screens.png      the screens alone, in the screenshots' exact colours (RGBA)
    mask.png         where the devices are (RGBA)
    depth-front.png  depth of the devices; depth-back.png depth of the plate (16-bit, near = white, linear in 1/z)
    """
    sc = bpy.context.scene
    cam = sc.camera.data
    image = sc.render.image_settings
    image.file_format = 'PNG'
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'scene.blend'))
    solid = [o for o in sc.objects if o.type in ('MESH', 'CURVE')]
    devices = [o for o in solid if o.get('device')]
    room = [o for o in solid if not o.get('device')]

    def show(objects, visible):
        for o in objects:
            o.visible_camera = visible

    def paint(objects, material):
        for o in objects:
            for slot in o.material_slots:
                slot.material = material

    def shoot(name, samples=None, denoise=False):
        t = time.time()
        if samples:
            sc.cycles.samples, sc.cycles.use_denoising = samples, denoise
        sc.render.filepath = os.path.join(out, name)
        bpy.ops.render.render(write_still=True)
        print('PASS', name, round(time.time() - t, 1), 's')

    full = sc.cycles.samples
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = look
    sc.view_settings.exposure = exposure
    image.color_mode = 'RGB'
    shoot('scene.png')
    show(devices, False)
    size, sc.render.resolution_percentage = sc.render.resolution_percentage, sc.render.resolution_percentage * 3 // 5
    shoot('plate.png', max(48, full // 2), True)
    sc.render.resolution_percentage = size
    show(devices, True)

    # Depth: no lights, no lens blur. Invisible objects leave black, which the packer fills.
    layer, world = sc.view_layers[0], sc.world
    ambient((0, 0, 0), 0)
    layer.material_override = depth_material(near, far)
    aperture, cam.dof.use_dof = cam.dof.use_dof, False
    sc.view_settings.look, sc.view_settings.exposure, sc.view_settings.view_transform = 'None', 0, 'Raw'
    image.color_mode, image.color_depth = 'BW', '16'
    show(room, False)
    shoot('depth-front.png', 16)
    show(room, True)
    show(devices, False)
    shoot('depth-back.png', 16)
    show(devices, True)
    layer.material_override = None
    sc.world = world

    # Cut-outs: whatever is not wanted becomes a holdout, so it still hides what stands behind it.
    sc.view_settings.view_transform = 'Standard'
    sc.render.film_transparent = True
    image.color_mode, image.color_depth = 'RGBA', '8'
    screens = [o for o in devices if o.get('screen')]
    paint([o for o in solid if o not in screens], flat('holdout', 'ShaderNodeHoldout'))
    for o in screens:
        next(n for n in o.material_slots[0].material.node_tree.nodes if n.type == 'EMISSION').inputs[1].default_value = 1
    shoot('screens.png', 64)  # still without lens blur: the interface text stays crisp
    paint(devices, flat('white', 'ShaderNodeEmission', Strength=1.))
    cam.dof.use_dof = aperture  # outlines are as soft as in the picture
    shoot('mask.png', 128)
