# Boîte à outils Blender : formes, matières, lumière, rendu détouré. Dans un script : from kit import *
import math, tempfile, numpy as np, bpy
from mathutils import Vector
from PIL import Image
R = np.random.default_rng(5); sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def lin(h): c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
MATS = {}
def mat(h, rough=.28, coat=.8):
    if (h, rough) not in MATS:
        m = bpy.data.materials.new(h); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*lin(h), 1); b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .08; MATS[h, rough] = m
    return MATS[h, rough]
def vmat(rough):
    m = bpy.data.materials.new('v'); m.use_nodes = True; nt = m.node_tree; a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'col'; b = nt.nodes['Principled BSDF']; nt.links.new(a.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; return m
def add(V, F, m, bevel=0., pos=(0, 0, 0), rot=(0, 0, 0), smooth=True, sub=0):
    me = bpy.data.meshes.new('m'); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.update(); me.materials.append(m)
    for p in me.polygons: p.use_smooth = smooth
    o = bpy.data.objects.new('o', me); o.location = pos; o.rotation_euler = rot; sc.collection.objects.link(o)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 3; b.limit_method = 'ANGLE'; b.harden_normals = True
    if sub: q = o.modifiers.new('s', 'SUBSURF'); q.levels = q.render_levels = sub
    return o
def prism(P, y0, y1, m, bevel=.02, pos=(0, 0, 0), rot=(0, 0, 0)):  # polygone (x, z) extrudé en y
    n = len(P); return add([(x, y0, z) for x, z in P] + [(x, y1, z) for x, z in P], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], m, bevel, pos, rot)
def slab(P, z0, z1, m, bevel=.03, pos=(0, 0, 0), rot=(0, 0, 0)):  # polygone (x, y) extrudé en z
    n = len(P); return add([(x, y, z0) for x, y in P] + [(x, y, z1) for x, y in P], [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], m, bevel, pos, rot)
def box(c, s, m, bevel=.02, rot=(0, 0, 0)):
    x, y, z = (q / 2 for q in s); return slab([(-x, -y), (x, -y), (x, y), (-x, y)], -z, z, m, bevel, c, rot)
def lathe(prof, pos, m, seg=40, rot=(0, 0, 0), sq=1.):
    V = [(r * math.cos(2 * math.pi * j / seg), sq * r * math.sin(2 * math.pi * j / seg), z) for r, z in prof for j in range(seg)]
    F = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(len(prof) - 1) for j in range(seg)]
    return add(V, F, m, pos=pos, rot=rot, sub=1)
def ball(pos, r, m, s=(1, 1, 1), rot=(0, 0, 0)):
    o = lathe([(max(1e-3, r * math.sin(math.pi * i / 12)), -r * math.cos(math.pi * i / 12)) for i in range(13)], pos, m, 24, rot); o.scale = s; return o
def tube(P, r, m, r1=None):
    c = bpy.data.curves.new('c', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = 1; c.bevel_resolution = 5; c.use_fill_caps = True; s = c.splines.new('NURBS'); s.points.add(len(P) - 1); s.order_u = min(4, len(P)); s.use_endpoint_u = True
    for i, p in enumerate(P): s.points[i].co = (*p, 1); s.points[i].radius = r + ((r1 or r) - r) * i / (len(P) - 1)
    c.materials.append(m); o = bpy.data.objects.new('t', c); sc.collection.objects.link(o); return o
def leaves(P, D, N, L, Wd, C, m, nu=5, nv=4, dome=.15, droop=.15, belly=.6):
    # P base, D direction, N normale ; courbure vers le bas
    P, D, N = (np.asarray(a, float) for a in (P, D, N)); n = len(P); D = D / np.linalg.norm(D, axis=1)[:, None]; S = np.cross(D, N); S /= np.linalg.norm(S, axis=1)[:, None] + 1e-9; N = np.cross(S, D)
    u, v = np.linspace(0, 1, nu + 1), np.linspace(-1, 1, nv + 1); U, Q = (a.ravel() for a in np.meshgrid(u, v, indexing='ij')); w = np.maximum(U ** belly * (1 - U) ** .7 * 1.75, .03)
    V = P[:, None] + D[:, None] * (U[None] * L[:, None])[..., None] + S[:, None] * ((Q * w)[None] * Wd[:, None] / 2)[..., None] + N[:, None] * ((dome * (1 - Q ** 2) * w - .10 * np.exp(-(Q / .3) ** 2) * w)[None] * Wd[:, None])[..., None]; V[..., 2] -= droop * (U ** 2)[None] * L[:, None]
    k = len(U); f = np.array([[i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1] for i in range(nu) for j in range(nv)]); F = (f[None] + np.arange(n)[:, None, None] * k).reshape(-1, 4)
    me = bpy.data.meshes.new('l'); V = V.reshape(-1, 3); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f').ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype('i').ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype='i')); me.update(); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    a = me.attributes.new('col', 'FLOAT_COLOR', 'POINT'); c = np.repeat(C, k, 0) * np.tile(.7 + .3 * U, n)[:, None]; a.data.foreach_set('color', np.c_[c, np.ones(len(c))].astype('f').ravel()); me.materials.append(m); o = bpy.data.objects.new('l', me); sc.collection.objects.link(o)
def mix(cs, n, j=.08): c = np.array([lin(x) for x in cs]); return c[R.integers(0, len(cs), n)] * (1 + R.normal(0, j, (n, 1)))
GLOSS, MATTE = vmat(.32), vmat(.6)
def sun(d, e, c=(1, .94, .82), a=.12):
    l = bpy.data.lights.new('s', 'SUN'); l.energy = e; l.color = c; l.angle = a; o = bpy.data.objects.new('s', l); o.rotation_euler = (-Vector(d)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
def world(e=.7, c=(.8, .9, 1)):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = (*c, 1); b.inputs[1].default_value = e
def shadow_floor(z=0.): add([(-9, -9, z), (9, -9, z), (9, 9, z), (-9, 9, z)], [(0, 1, 2, 3)], mat('#7FB24F', .9, 0)).is_shadow_catcher = True
def render(path, w=1000, h=800, spp=40, target=(0, 0, .5), dist=18.5, pitch=33, lens=80, crop=True):
    # caméra de face, plongée de `pitch` degrés ; fond transparent ; l'extension du fichier donne le format
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; c.data.lens = lens; e = math.radians(pitch); t = Vector(target)
    c.location = t + Vector((0, -math.cos(e) * dist, math.sin(e) * dist)); c.rotation_euler = (t - c.location).to_track_quat('-Z', 'Y').to_euler()
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = d.type == 'METAL'
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'; sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = tempfile.mkdtemp() + '/r.png'; bpy.ops.render.render(write_still=True)
    im = Image.open(sc.render.filepath); im.putalpha(im.getchannel('A').point(lambda a: max(0, a - 10) * 255 // 245))
    (im.crop(im.getbbox()) if crop else im).save(path, quality=84)

if __name__ == '__main__':  # essai : python kit.py sortie.png
    import sys
    shadow_floor(); world(); sun((-2.2, -2.4, 3.6), 3.1)
    lathe([(.001, 0), (.5, 0), (.62, .7), (.7, .72), (.7, .85), (.55, .85), (.5, .6), (.001, .6)], (0, 0, 0), mat('#C4683F', .6, .1)); n = 60; t = np.arange(n) * 2.4; e = np.linspace(.2, 1.4, n)
    leaves(np.tile([0, 0, .7], (n, 1)), np.c_[np.cos(t) * np.cos(e), np.sin(t) * np.cos(e), np.sin(e)], np.c_[-np.cos(t) * np.sin(e), -np.sin(t) * np.sin(e), np.cos(e)], np.linspace(1.1, .8, n), np.full(n, .32), mix(['#2E7A5B', '#4B9A5E'], n), GLOSS)
    render(sys.argv[1], 500, 500, 32, dist=11)
