"""Shared photo studio: materials, lights, backdrop, helpers. Blender 5.x / bpy."""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix, Quaternion, noise
from bpy_extras.object_utils import world_to_camera_view

PAL = dict(burgundy='#5a0f1f', wine='#2b0810', rosewood='#8a3138', blush='#cfa7a0', pearl='#e4dfe0',
           graphite='#1c1416', coral='#ff4f38', steel='#c9c9cc', ivory='#efe9e6')

def lin(h, a=1.0):
    h = PAL.get(h, h).lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v / 12.92) if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in c) + (a,)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.world = bpy.data.worlds.new('w')
    return s

# ---------------------------------------------------------------- materials
def mat(name, color='pearl', metal=0, rough=.4, coat=0, coat_rough=.03, trans=0, ior=1.5, sss=0, emit=0, bump=0, bump_scale=60, rough_var=0, aniso=0, sheen=0, spec=.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; I = b.inputs
    c = lin(color) if isinstance(color, str) else color
    I['Base Color'].default_value = c; I['Metallic'].default_value = metal; I['Roughness'].default_value = rough
    I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = coat_rough
    I['Transmission Weight'].default_value = trans; I['IOR'].default_value = ior
    I['Specular IOR Level'].default_value = spec; I['Anisotropic'].default_value = aniso; I['Sheen Weight'].default_value = sheen
    if sss: I['Subsurface Weight'].default_value = sss; I['Subsurface Radius'].default_value = (.12, .05, .04)
    if emit: I['Emission Color'].default_value = c; I['Emission Strength'].default_value = emit
    if bump or rough_var:
        t = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bump_scale; n.inputs['Detail'].default_value = 5
        nt.links.new(t.outputs['Object'], n.inputs['Vector'])
        if bump:
            p = nt.nodes.new('ShaderNodeBump'); p.inputs['Strength'].default_value = bump; p.inputs['Distance'].default_value = .02
            nt.links.new(n.outputs['Fac'], p.inputs['Height']); nt.links.new(p.outputs['Normal'], I['Normal'])
        if rough_var:
            r = nt.nodes.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value = max(0, rough - rough_var); r.inputs['To Max'].default_value = rough + rough_var
            nt.links.new(n.outputs['Fac'], r.inputs['Value']); nt.links.new(r.outputs['Result'], I['Roughness'])
    return m

def wood(name, dark='#2a0f0c', light='#6b2f22', scale=1.0, coat=.35):
    m = mat(name, rough=.38, coat=coat, coat_rough=.12); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.9 * scale, 9 * scale, 9 * scale)
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.6; n.inputs['Detail'].default_value = 8; n.inputs['Distortion'].default_value = 1.1
    r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .32; r.color_ramp.elements[1].position = .68
    r.color_ramp.elements[0].color = lin(dark); r.color_ramp.elements[1].color = lin(light)
    p = nt.nodes.new('ShaderNodeBump'); p.inputs['Strength'].default_value = .12; p.inputs['Distance'].default_value = .01
    L = nt.links.new; L(t.outputs['Object'], mp.inputs['Vector']); L(mp.outputs['Vector'], n.inputs['Vector']); L(n.outputs['Fac'], r.inputs['Fac']); L(r.outputs['Color'], b.inputs['Base Color']); L(n.outputs['Fac'], p.inputs['Height']); L(p.outputs['Normal'], b.inputs['Normal'])
    return m

chrome = lambda: mat('chrome', '#dcdcdf', 1, .06, rough_var=.03, bump_scale=8)
steel = lambda: mat('steel', '#b9b9bd', 1, .26, rough_var=.07, bump_scale=30, aniso=.5)
lacquer = lambda c='burgundy': mat('lacquer_' + c, c, 0, .32, coat=1, coat_rough=.03)

# ---------------------------------------------------------------- geometry
def link(o, m=None, smooth=True, parent=None):
    if o.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(o)
    if m: o.data.materials.append(m)
    if smooth and hasattr(o.data, 'polygons'): o.data.shade_smooth()
    if parent: o.parent = parent
    return o

def mesh(name, V, F, m=None, smooth=True, parent=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.update()
    return link(bpy.data.objects.new(name, me), m, smooth, parent)

def bevel(o, w=.02, seg=3, angle=35):
    b = o.modifiers.new('bevel', 'BEVEL'); b.width = w; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(angle); b.harden_normals = False
    return o

def smooth_angle(o, deg=35):
    o.data.set_sharp_from_angle(angle=math.radians(deg)); return o

def empty(name='e', loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(o); o.location = loc
    if parent: o.parent = parent
    return o

def box(size, loc=(0, 0, 0), m=None, w=.02, seg=3, parent=None, name='box'):
    x, y, z = [s / 2 for s in size]
    V = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh(name, V, F, m, True, parent); o.location = loc; smooth_angle(o)
    return bevel(o, w, seg) if w else o

def lathe(profile, m=None, seg=96, name='lathe', parent=None, sharp=35, closed=False):
    """profile: list of (radius, z), revolved round z."""
    n = len(profile); V = []; F = []
    for i in range(seg):
        a = 2 * math.pi * i / seg; V += [(r * math.cos(a), r * math.sin(a), z) for r, z in profile]
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(n if closed else n - 1):
            q = (k + 1) % n; F.append((i * n + k, j * n + k, j * n + q, i * n + q))
    o = mesh(name, V, F, m, True, parent)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if not closed and bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free()
    return smooth_angle(o, sharp)

def rounded(r, z0, z1, b=.03, n=5, inner=0):
    """rounded cylinder profile for lathe"""
    P = [(inner, z0)]
    P += [(r - b + b * math.sin(t), z0 + b - b * math.cos(t)) for t in np.linspace(0, math.pi / 2, n)]
    P += [(r - b + b * math.cos(t), z1 - b + b * math.sin(t)) for t in np.linspace(0, math.pi / 2, n)]
    return P + [(inner, z1)]

def sphere(r=1, loc=(0, 0, 0), m=None, seg=64, parent=None, name='ball'):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me), m, True, parent); o.location = loc; return o

def tube(points, r=.02, m=None, parent=None, cyclic=False, name='tube', res=8, kind='BEZIER'):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 6; c.resolution_u = res; c.use_fill_caps = True
    s = c.splines.new(kind)
    if kind == 'BEZIER':
        s.bezier_points.add(len(points) - 1)
        for p, q in zip(s.bezier_points, points): p.co = q; p.handle_left_type = p.handle_right_type = 'AUTO'
    else:
        s.points.add(len(points) - 1)
        for p, q in zip(s.points, points): p.co = (*q, 1)
    s.use_cyclic_u = cyclic
    o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o)
    if m: c.materials.append(m)
    if parent: o.parent = parent
    return o

def text(s, size=1, depth=.02, m=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, align='CENTER', font=None, bev=.004, space=1):
    c = bpy.data.curves.new('text', 'FONT'); c.body = s; c.size = size; c.extrude = depth; c.bevel_depth = bev; c.bevel_resolution = 3; c.align_x = align; c.align_y = 'CENTER'; c.space_character = space
    if font: c.font = bpy.data.fonts.load(font, check_existing=True)
    o = bpy.data.objects.new('text', c); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
    if m: c.materials.append(m)
    if parent: o.parent = parent
    return o

def boolean(o, cutter, op='DIFFERENCE'):
    b = o.modifiers.new('bool', 'BOOLEAN'); b.object = cutter; b.operation = op; b.solver = 'MANIFOLD'
    cutter.hide_render = True; cutter.hide_viewport = False; cutter.display_type = 'WIRE'; return o

def apply(o):
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me; return o

# ---------------------------------------------------------------- the set
def softbox(loc, target, size, power, color='#ffffff', sy=None, cam=False):
    l = bpy.data.lights.new('soft', 'AREA'); l.energy = power; l.shape = 'RECTANGLE' if sy else 'SQUARE'; l.size = size
    if sy: l.size_y = sy
    l.color = lin(color)[:3]
    o = bpy.data.objects.new('soft', l); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = cam
    return o

def cyc(color, rough=.6, back=7, radius=5, width=60, front=-40, z=0):
    P = [(front, z), (back, z)] + [(back + radius * math.sin(a), z + radius - radius * math.cos(a)) for a in np.linspace(.05, math.pi / 2, 24)] + [(back + radius, z + 40)]
    V = [(x, y, zz) for y, zz in P for x in (-width, width)]; F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(P) - 1)]
    return mesh('cyc', V, F, mat('cyc', color, 0, rough, bump=.05, bump_scale=300), True)

def world(color, strength=.35):
    w = bpy.context.scene.world; w.use_nodes = True; b = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    b.inputs[0].default_value = lin(color); b.inputs[1].default_value = strength

def camera(loc, target, lens=60, fstop=None, focus=None):
    c = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', c); s = bpy.context.scene; s.collection.objects.link(o); s.camera = o
    c.lens = lens; aim(o, loc, target)
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = (Vector(focus or target) - Vector(loc)).length
    return o

def aim(o, loc, target):
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

def orbit(target, radius, height, deg):
    a = math.radians(deg); return (target[0] + radius * math.sin(a), target[1] - radius * math.cos(a), height)

def settings(w, h, spp=24, exposure=0, look='None'):
    s = bpy.context.scene; r = s.render; r.engine = 'CYCLES'; r.resolution_x = w; r.resolution_y = h; r.resolution_percentage = 100
    c = s.cycles; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.adaptive_min_samples = 8
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    for k, v in (('denoising_quality', 'BALANCED'), ('denoising_prefilter', 'FAST')):
        try: setattr(c, k, v)
        except Exception: pass
    c.max_bounces = 7; c.diffuse_bounces = 2; c.glossy_bounces = 4; c.transmission_bounces = 7; c.transparent_max_bounces = 6; c.caustics_reflective = False; c.caustics_refractive = False
    c.sample_clamp_indirect = 4; c.blur_glossy = .6
    r.use_persistent_data = True; r.threads_mode = 'AUTO'
    s.view_settings.view_transform = 'Khronos PBR Neutral'; s.view_settings.exposure = exposure
    r.image_settings.file_format = 'PNG'

def smoothstep(a, b, x):
    t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
