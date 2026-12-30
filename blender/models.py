"""Every object on the site. Each builder makes a scene and returns update(t), t in 0..1."""
from studio import *
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))

# ================================================================ home: gradient descent
WELLS = [(1.35, -.35, 1.2, 1.3), (-2.0, .75, .62, .8), (-.7, -2.7, -.3, .9), (.2, 2.1, -.5, 1.0), (3.9, 1.8, -.45, 1.3), (-3.8, -1.5, -.35, 1.2)]
def loss(x, y):
    z = .045 * (x * x + y * y)
    for a, b, d, s in WELLS: z = z - d * np.exp(-((x - a) ** 2 + (y - b) ** 2) / (2 * s * s))
    return z
def grad(x, y, e=1e-3): return (loss(x + e, y) - loss(x - e, y)) / (2 * e), (loss(x, y + e) - loss(x, y - e)) / (2 * e)

def roll(x, y, vx, vy, r, frames, fps, mu=1.0, g=6.2, sub=40):
    """a solid sphere rolling without slipping: 5/7 of gravity along the slope, plus rolling drag"""
    P, Q = [], []; q = Quaternion(); dt = 1 / fps / sub
    for f in range(frames):
        gx, gy = grad(x, y); n = Vector((-gx, -gy, 1)).normalized(); P.append(Vector((x, y, float(loss(x, y)))) + n * r); Q.append(q.copy())
        for _ in range(sub):
            gx, gy = grad(x, y); k = 1 + gx * gx + gy * gy
            vx += (-g * 5 / 7 * gx / k - mu * vx) * dt; vy += (-g * 5 / 7 * gy / k - mu * vy) * dt
            dx, dy = vx * dt, vy * dt; x += dx; y += dy
            d = Vector((dx, dy, gx * dx + gy * dy)); n = Vector((-gx, -gy, 1)).normalized()
            if d.length > 1e-9: q = Quaternion(n.cross(d).normalized(), d.length / r) @ q
    return P, Q

def surface(n=560, half=9, m=None):
    u = np.linspace(-half, half, n); X, Y = np.meshgrid(u, u, indexing='ij'); Z = loss(X, Y)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3); i = np.arange((n - 1) * (n - 1)); a = (i // (n - 1)) * n + i % (n - 1)
    o = mesh('landscape', V, np.stack([a, a + n, a + n + 1, a + 1], 1).tolist(), m)
    gx, gy = grad(X, Y); at = o.data.attributes.new('slope', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.sqrt(gx ** 2 + gy ** 2).reshape(-1).astype('f'))
    return o

def contour_material(base='burgundy', step=.12, width=.012):
    m = mat('land', '#6d1224', 0, .42, coat=.75, coat_rough=.13); nt = m.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes.new; L = nt.links.new
    pos = N('ShaderNodeNewGeometry'); sep = N('ShaderNodeSeparateXYZ'); L(pos.outputs['Position'], sep.inputs[0])
    def op(o, a, c=None):
        k = N('ShaderNodeMath'); k.operation = o
        for i, v in enumerate((a, c)):
            if v is None: continue
            if isinstance(v, (int, float)): k.inputs[i].default_value = v
            else: L(v, k.inputs[i])
        return k.outputs[0]
    d = op('PINGPONG', sep.outputs['Z'], step / 2)                       # vertical distance to the nearest contour
    at = N('ShaderNodeAttribute'); at.attribute_name = 'slope'
    dist = op('DIVIDE', d, op('MAXIMUM', at.outputs['Fac'], .05))         # turned into distance along the surface
    r = N('ShaderNodeMapRange'); r.inputs['From Min'].default_value = width * .75; r.inputs['From Max'].default_value = width * 1.25; r.inputs['To Min'].default_value = 1; r.inputs['To Max'].default_value = 0; L(dist, r.inputs['Value'])
    s = nt.nodes.new('ShaderNodeBsdfPrincipled'); s.inputs['Base Color'].default_value = lin('#f0d9d2'); s.inputs['Metallic'].default_value = .35; s.inputs['Roughness'].default_value = .35
    mix = N('ShaderNodeMixShader'); out = nt.nodes['Material Output']; L(r.outputs['Result'], mix.inputs[0]); L(b.outputs[0], mix.inputs[1]); L(s.outputs[0], mix.inputs[2]); L(mix.outputs[0], out.inputs['Surface'])
    return m

HERO_FRAMES, HERO_FPS = 96, 24
def descent(portrait=False):
    reset(); world('#7a2a33', .25); surface(m=contour_material())
    balls = []
    ch = chrome(); co = lacquer('coral')
    for x, y, vx, vy, r, m in ((3.7, -3.0, -.5, .75, .34, co), (-3.2, 2.3, .2, -.2, .26, ch), (2.6, 3.6, .1, .35, .17, ch)):
        o = sphere(r, m=m, seg=96); o.rotation_mode = 'QUATERNION'; P, Q = roll(x, y, vx, vy, r, HERO_FRAMES + 2, HERO_FPS)
        if balls: # do not let balls overlap when they settle side by side
            for f, p in enumerate(P):
                for (P0, r0) in balls:
                    d = p - P0[f]
                    if d.length < r + r0:
                        q = P0[f] + d.normalized() * (r + r0); gx, gy = grad(q.x, q.y); n = Vector((-gx, -gy, 1)).normalized(); P[f] = Vector((q.x, q.y, float(loss(q.x, q.y)))) + n * r
        for f in range(HERO_FRAMES + 2):
            o.location = P[f]; o.rotation_quaternion = Q[f]; o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
        balls.append((P, r))
    softbox((6, 9, 6.5), (.5, 0, -.3), 6, 1500, '#fff1ec'); softbox((9, -1, 3.2), (1, 0, -.4), 1.4, 420, '#ffc9bb', sy=9); softbox((-6, -3, 9), (0, 0, 0), 4, 420, '#ffe9e4')
    if portrait: cam = camera((1.2, -9.4, 9.6), (.35, -.55, -.6), 46, 4, (1.35, -.35, -1))
    else: cam = camera((-1.1, -9.2, 6.2), (-1.1, .55, -.55), 44, 4, (1.35, -.35, -1))
    s = bpy.context.scene; s.render.use_motion_blur = True; s.render.motion_blur_shutter = .5; s.render.fps = HERO_FPS
    c0 = cam.location.copy(); tgt = Vector((.35, -.55, -.6) if portrait else (-1.1, .55, -.55))
    def update(t):
        s.frame_set(int(round(t * (HERO_FRAMES - 1))))
        e = 1 - (1 - t) ** 3; aim(cam, c0 * (1.1 - .1 * e) + Vector((-.9 * (1 - e), 0, 0)), tgt)   # slow push in
        cam.data.dof.focus_distance = (balls[0][0][s.frame_current] - cam.location).length
    return update

# ================================================================ churn: 100 customers as pins
def churn_people():
    r = random.Random(4); P = [(min(.97, max(.03, (.6 if i < 27 else .26) + r.gauss(0, .19 if i < 27 else .15))), int(i < 27)) for i in range(100)]
    r.shuffle(P); return P
def churn():
    reset(); world('#ffffff', .55); cyc('pearl'); P = churn_people()
    json.dump([[round(p, 3), y] for p, y in P], open(os.path.join(HERE, 'churn.json'), 'w'))
    box((3.5, 3.5, .5), (0, 0, .25), lacquer('burgundy'), .07, 5)
    pin = rounded(.105, -.7, .5, .1, 8); a = mat('pin', '#d9d6d8', 1, .16); b = lacquer('coral'); col = steel()
    objs = []
    for i, (p, y) in enumerate(P):
        x, yy = (i % 10 - 4.5) * .32, (i // 10 - 4.5) * .32
        o = lathe(pin, b if y else a, 32); o.location = (x, yy, .5); objs.append(o)
        k = lathe([(.112, 0), (.142, 0), (.142, .018), (.112, .018)], col, 32, closed=True); k.location = (x, yy, .495)
    softbox((-4, -2, 6), (0, 0, .5), 4, 520); softbox((5, 3, 3.5), (0, 0, .6), 1, 260, sy=5); softbox((0, -6, 3), (0, 0, .5), 3, 60)
    camera((3.5, -6.1, 4.7), (0, .0, .50), 53, 6.3, (0, -.6, 1))
    def update(t):
        thr = .05 + .9 * t
        for o, (p, y) in zip(objs, P): o.location.z = .1 + .62 * smoothstep(-.012, .012, p - thr) + .1 * p * (p >= thr)
    return update

# ================================================================ RecoMind: three reels, sized by the default weights
def reel(R, m, dark, hub, thick=.34, holes=6, parent=None):
    e = empty('reel', parent=parent)
    for s in (-1, 1):
        d = lathe(rounded(R, -.025, .025, .018, 4), m, 128, parent=e); d.location.z = s * thick / 2
        for h in range(holes):
            a = 2 * math.pi * h / holes + .137; rr = R * .205; c = lathe(rounded(rr, -.3, .3, .001, 2), None, 48); c.location = (R * .6 * math.cos(a), R * .6 * math.sin(a), 0); c.location.z = d.location.z
            c.parent = e; boolean(d, c)
        bpy.context.view_layer.update(); apply(d); smooth_angle(d); bevel(d, .012, 3)
        rim = lathe([(R - .02 + .035 * math.cos(q), .035 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 14)[:-1]], hub, 128, parent=e, closed=True); rim.location.z = s * thick / 2
    n = 26; prof = [(R * .2, -thick * .42)] + [(R * .83 - .006 * (i % 2), -thick * .42 + thick * .84 * i / n) for i in range(n + 1)] + [(R * .2, thick * .42)]
    lathe(prof, dark, 128, parent=e, sharp=80)
    lathe(rounded(R * .17, -thick * .72, thick * .72, .03, 5, .05), hub, 64, parent=e)
    lathe(rounded(R * .27, -thick * .6, thick * .6, .02, 4), hub, 64, parent=e)
    return e

def film_strip(path, width, m, clear, parent=None):
    """perforated film swept along a list of (point, side, up)"""
    V, F, G = [], [], []; w = width; cols = [-.5, -.455, -.385, -.33, .33, .385, .455, .5]
    for p, side in path: V += [p + side * c * w for c in cols]
    n = len(cols)
    for i in range(len(path) - 1):
        for c in range(n - 1):
            if c in (1, 5) and i % 4 in (1, 2): continue
            f = (i * n + c, i * n + c + 1, (i + 1) * n + c + 1, (i + 1) * n + c); (G if c == 3 and i % 16 not in (0,) else F).append(f)
    a = mesh('film', V, F, m, True, parent); b = mesh('frames', V, G, clear, True, parent)
    for o in (a, b): s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .006
    return a, b

def recomind():
    reset(); world('#6a2029', .3); cyc('burgundy', .5)
    sil = mat('silver', '#e2dedf', 1, .3, rough_var=.05, bump_scale=14, aniso=.6); dark = mat('stock', '#160b0d', 0, .22, coat=.6, coat_rough=.15); hub = chrome()
    root = empty('root')
    spec = [(1.35, (-.55, .25, 0), 14, 3), (.98, (1.18, -.38, 0), -16, -4), (.72, (-1.62, -1.02, 0), 34, 5)]
    for R, (x, y, z), yaw, spin in spec:
        r = reel(R, sil, dark, hub, .32, parent=root); r.location = (x, y, R + .015); r.rotation_euler = (math.radians(90), math.radians(spin * 4), math.radians(yaw))
    pts = []; clear = mat('celluloid', '#7a1a22', 0, .12, trans=.55, coat=.5)
    for i in range(520):
        u = i / 519; a = -.35 + 4.9 * u; rad = .55 + .75 * u
        x = 1.75 - 3.1 * u + .30 * math.sin(a * 2.1); y = -1.55 - .55 * math.sin(a * 1.15); z = .26 + .24 * math.sin(a * 2.4 + .4) ** 2 * (1 - .4 * u)
        pts.append(Vector((x, y, z)))
    path = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, 519)] - pts[max(i - 1, 0)]).normalized(); side = d.cross(Vector((0, .35, 1))).normalized(); side = (side * .5 + Vector((0, 0, 1)) * .85).normalized(); path.append((Vector((p.x, p.y, .24 + .05 * math.sin(i * .02))), side))
    film_strip(path, .42, dark, clear, root)
    softbox((-4.5, -3, 6), (0, 0, 1), 4, 620, '#fff4f0'); softbox((5, 1.5, 3), (0, 0, 1), .9, 420, '#ffdcd2', sy=6); softbox((0, 4, 7), (0, 0, 1), 4, 260); softbox((-7, -5, 2.4), (0, 0, 1), 2.4, 300, sy=5); softbox((3.6, -9, 3.4), (0, 0, 1.2), 2.2, 230, '#ffe6df', sy=5)
    T = (0, -.2, 1.12); cam = camera(orbit(T, 9, 2.7, 0), T, 62, 5.6, (0, -.6, 1.1))
    return lambda t: aim(cam, orbit(T, 9, 2.6, -38 + 76 * t), T)

# ================================================================ car price: a lacquered streamliner
def car_body(m, glass, L=3.4):
    n, k = 90, 56; V = []
    def sec(u):   # u 0 nose .. 1 tail : half width, top, bottom
        w = .70 * (max(0, 1 - abs(2 * (u * .96 + .0) - .92) ** 2.7)) ** .5; w = max(w, .0)
        top = .30 + .40 * (max(0, math.sin(math.pi * min(1, max(0, u)) ** .82)) ** .62); return w, top
    for i in range(n + 1):
        u = i / n; w, top = sec(min(.9995, max(.0005, u))); bot = .20 + .16 * (1 - (max(0, 1 - (2 * u - 1) ** 6)) ** .5); mid = .42; x = (u - .5) * L
        if i in (0, n): w *= .0
        for j in range(k):
            a = 2 * math.pi * j / k; c, s = math.cos(a), math.sin(a); e = 2 / 2.7
            y = w * math.copysign(abs(c) ** e, c); z = mid + (top - mid if s > 0 else mid - bot) * math.copysign(abs(s) ** e, s); V.append((x, y, z))
    F = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n) for j in range(k)]
    o = mesh('body', V, F, m); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free(); o.data.shade_smooth()
    return o

def car(simple=False, root=None):
    if not simple:
        reset(); world('#f4dcd5', .5); cyc('blush', .55)
    red = lacquer('burgundy'); gl = mat('cabin', '#0d0809', 0, .06, coat=1); ch = chrome(); rub = mat('rubber', '#141011', 0, .62, bump=.2, bump_scale=90)
    e = root or empty('car'); body = car_body(red, gl); body.parent = e; wheels = []
    for x in (-1.0, 1.02):
        for s in (-1, 1):
            c = lathe(rounded(.375, -.3, .3, .01, 2), None, 64); c.rotation_euler = (math.radians(90), 0, 0); c.location = (x, s * .72, .32); c.parent = e; boolean(body, c)
    bpy.context.view_layer.update(); apply(body); [bpy.data.objects.remove(c) for c in list(e.children) if c.display_type == 'WIRE']; smooth_angle(body, 40); body.parent = e; bevel(body, .012, 3, 45)
    cab = sphere(1, (.16, 0, .70), gl, 96, e); cab.scale = (.86, .47, .40)
    band = lathe([(1.004 + .012 * math.cos(q), .02 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 12)[:-1]], ch, 128, parent=e, closed=True); band.location = (.16, 0, .74); band.scale = (.86, .47, .6)
    for x in (-1.0, 1.02):
        for s in (-1, 1):
            w = empty('wheel', (x, s * .60, .32), e); w.rotation_euler = (math.radians(90), 0, 0); wheels.append(w)
            lathe([(.19, -.09), (.26, -.105), (.305, -.085), (.32, -.045), (.32, .045), (.305, .085), (.26, .105), (.19, .09)], rub, 72, parent=w)
            lathe([(0, -.075), (.05, -.095), (.09, -.07), (.17, -.055), (.2, -.085), (.205, -.06), (.205, .06), (.2, .085), (.17, .055), (.09, .07), (.05, .095), (0, .075)], ch, 72, parent=w)
            for q in range(5):
                b = lathe(rounded(.022, -.066, .066, .006, 3), rub, 20, parent=w); a = q * 2 * math.pi / 5; b.location = (.13 * math.cos(a), .13 * math.sin(a), 0)
    for s in (-1, 1):
        h = sphere(.075, (-1.47, s * .285, .50), ch, 40, e); h.scale = (.8, 1, 1)
        g = sphere(.06, (-1.505, s * .29, .50), mat('lamp', '#fff3e6', 0, .08, coat=1, emit=.35), 32, e)
    num = None
    if simple: return e, wheels
    rig = [softbox((-3, -3, 6.5), (0, 0, .5), 4.5, 560, '#fffaf6'), softbox((0, 3.5, 4.5), (0, 0, .5), 7, 420, sy=1.3), softbox((6, -2, 3), (0, 0, .5), 1.2, 160, sy=5)]; X0 = [l.location.x for l in rig]
    # a milled scale on the floor: the distance axis
    ink = mat('ink', 'burgundy', 0, .4)
    for i in range(61):
        big = i % 10 == 0; b = box((.022 if big else .012, .5 if big else .24, .006), (-9 + i * .3, -1.28 + (.0 if big else .13), .003), ink, 0)
    for i in range(7): text(str(i * 25) + 'k' if i else '0', .3, .001, ink, (-9 + i * 3, -1.8, .004), bev=0)
    T0 = Vector((0, -.1, .5)); cam = camera((-3.9, -7.2, 2.9), T0, 62, 5.6, (0, -.7, .6))
    def update(t):
        x = -9 + 18 * t; e.location.x = x                                   # drives towards +x, nose first
        e.rotation_euler.z = math.pi; 
        for w in wheels: w.rotation_euler = (math.radians(90), x / .32, 0)
        [setattr(l.location, 'x', x + x0) for l, x0 in zip(rig, X0)]; a = math.radians(-26 + 14 * t); aim(cam, Vector((x + 8.1 * math.sin(a), -8.1 * math.cos(a), 2.7)), Vector((x, -.25, .42)))
    return update

# ================================================================ EEG: porcelain brain, silver electrodes
def folded(verts_dir, tris, steps=420, seed=2, scale=1.0):
    """Swift-Hohenberg pattern on the mesh: the same labyrinth that cortical folds make"""
    import scipy.sparse as sp, scipy.sparse.linalg as sl
    n = len(verts_dir); E = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]]); E = np.concatenate([E, E[:, ::-1]])
    A = sp.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(n, n)).tocsr(); A.data[:] = 1; d = np.asarray(A.sum(1)).ravel()
    L = sp.diags(1 / d) @ A - sp.identity(n); h = np.mean(np.linalg.norm(verts_dir[tris[:, 0]] - verts_dir[tris[:, 1]], axis=1)); L = L * (4 / h ** 2)
    k = 2 * math.pi / (.178 * scale); I = sp.identity(n, format='csr'); M = I + L / k ** 2; dt = .6
    op = sl.splu((I + dt * (M @ M - .32 * I)).tocsc()); r = np.random.default_rng(seed); u = r.normal(0, .3, n)
    for _ in range(steps // 6): u = op.solve(u + dt * (.55 * u * u * 0 - u ** 3))
    return np.tanh(u * 2.6)

def brain(root=None, m=None, detail=6):
    e = root or empty('brain'); m = m or mat('porcelain', '#eee5e2', 0, .28, coat=.8, coat_rough=.08, sss=.18)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1); D = np.array([v.co for v in bm.verts]); T = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free()
    for s in (-1, 1):
        x, y, z = D.T; y = np.sign(y) * np.abs(y) ** .93; shape = np.stack([x * .66, y * 1.0, np.where(z < 0, z * .50, z * .74)], 1)
        shape[:, 0] = np.where(D[:, 0] * s < 0, shape[:, 0] * .10, shape[:, 0])                      # flat inner wall
        low = np.exp(-((y + .28) ** 2) / .16) * np.clip(-z, 0, 1); shape[:, 2] -= low * .26; shape[:, 0] += s * low * .05   # temporal lobe
        shape[:, 2] += .05 * np.clip(-y, 0, 1) * (z < 0); shape[:, 1] *= 1 + .04 * (y > 0)
        f = folded(shape, T, seed=5 + s, scale=1.05); g = np.sign(f) * np.abs(f) ** .8; g = np.where(f < 0, f * 1.5, f * .5)
        nrm = shape / np.array([.36, 1.0, .5]); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
        V = shape + nrm * (g * .034)[:, None]; V[:, 0] += s * .098
        mesh('hemisphere', V, T.tolist(), m, True, e)
    # cerebellum with its fine horizontal leaves, and the stem
    c = lathe([(max(0, math.cos(a)) * (1 + .030 * math.cos(a * 34)), math.sin(a) * (1 + .030 * math.cos(a * 34))) for a in np.linspace(-math.pi / 2, math.pi / 2, 260)], m, 160, parent=e, sharp=80); c.scale = (.50, .36, .27); c.location = (0, .66, -.50); c.rotation_euler = (math.radians(-14), 0, 0)
    tube([(0, .30, -.38), (0, .34, -.66), (0, .42, -.98)], .125, m, e)
    return e

ELEC = {'Fp1': (-.22, -.93, .12), 'Fp2': (.22, -.93, .12), 'F3': (-.42, -.55, .5), 'F4': (.42, -.55, .5), 'C3': (-.55, 0, .52), 'C4': (.55, 0, .52), 'Cz': (0, 0, .85), 'P3': (-.45, .52, .47), 'P4': (.45, .52, .47), 'O1': (-.24, .93, .12), 'O2': (.24, .93, .12), 'T7': (-.8, -.02, 0), 'T8': (.8, -.02, 0)}
def eeg():
    reset(); world('#5a1c26', .35); cyc('wine', .42)
    root = empty('root'); b = brain(empty('b', (0, 0, 1.78), root)); ch = chrome(); st = steel(); red = lacquer('coral'); wire = mat('wire', '#d9d2d2', 0, .35, coat=.4)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    for k, p in ELEC.items():
        d = Vector(p).normalized(); c = Vector((0, 0, 1.78)); hit = bpy.context.scene.ray_cast(dg, c + d * 3, -d); q = hit[1]; n = d
        o = empty('el', q, root); o.rotation_euler = n.to_track_quat('Z', 'Y').to_euler(); hot = k in ('C3', 'C4')
        lathe(rounded(.078, -.03, .035, .02, 5), ch, 48, parent=o); lathe(rounded(.045, .03, .075, .018, 5), red if hot else st, 40, parent=o)
        end = Vector((.05 * math.cos(hash(k) % 7), .62 + .04 * math.sin(len(k) * 3 + p[0] * 9), .52)); out = q + n * .30
        out2 = Vector((q.x * 1.25, max(q.y, .1) * .55 + .72, .95 + .3 * p[2]))
        tube([q + n * .07, out, out2, end], .011, red if hot else wire, root, res=16)
    lathe([(0, 0), (.80, 0), (.84, .03), (.84, .09), (.80, .13), (.17, .15), (.10, .2), (.065, .3), (.055, .6), (.055, 1.44), (0, 1.46)], ch, 128, parent=root)
    p = lathe(rounded(.13, .46, .62, .04, 5), st, 48, parent=root); p.location = (0, .60, 0)
    softbox((-4, -3.5, 5.5), (0, 0, 1.7), 3.2, 420, '#fff6f1'); softbox((4.5, 2.5, 3.2), (0, 0, 1.6), 1, 420, '#ff9c8a', sy=5); softbox((-3.5, 3.5, 4), (0, 0, 1.8), 1.2, 260, sy=4); softbox((3, -7, 2), (0, 0, 1.6), 2, 60)
    T = (0, .06, 1.40); cam = camera(orbit(T, 7.4, 2.4, 0), T, 54, 8, (0, -.7, 1.8))
    def update(t): root.rotation_euler.z = math.radians(62) + 2 * math.pi * t
    return update

# ================================================================ pipeline: rough stones in, polished spheres out
def pipeline():
    reset(); world('#ffffff', .5); cyc('pearl', .5); ch = chrome(); st = steel(); red = lacquer('burgundy')
    R = .52; Z = 1.05
    for q in (-52, 52, 128, 232):
        a = math.radians(q - 90); g = lathe(rounded(.03, -7, 7, .01, 3), ch, 32); g.rotation_euler = (0, math.radians(90), 0); g.location = (0, .435 * math.cos(a), Z + .435 * math.sin(a))
    X = (-1.95, 0, 1.95)
    for x in X:
        c = lathe([(.46, -.38), (R + .10, -.38), (R + .14, -.34), (R + .14, -.24), (R + .09, -.21), (R + .09, .21), (R + .14, .24), (R + .14, .34), (R + .10, .38), (.46, .38)], red, 128, closed=True); c.rotation_euler = (0, math.radians(90), 0); c.location = (x, 0, Z)
        for s in (-1, 1): q = lathe([(R + .138 + .016 * math.cos(a), .016 * math.sin(a)) for a in np.linspace(0, 6.283, 12)[:-1]], ch, 128, closed=True); q.rotation_euler = (0, math.radians(90), 0); q.location = (x + s * .29, 0, Z)
        lathe(rounded(.09, 0, Z - R - .05, .01, 3), ch, 48).location = (x, 0, 0); lathe(rounded(.36, 0, .07, .025, 4), ch, 96).location = (x, 0, 0)
        lathe(rounded(.05, 0, .16, .02, 4), ch, 40).location = (x, 0, Z + R + .09)
    stone = mat('stone', '#5e4844', 0, .85, bump=.5, bump_scale=9); worn = mat('worn', '#8d6f69', 0, .55, bump=.25, bump_scale=14); cut = mat('cut', '#c9bdbd', 1, .3)
    S = 1.95 / 2; n = 14; kinds = []
    rng = random.Random(3)
    def rock(seed, amp, chip):
        me = bpy.data.meshes.new('rock'); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=.36); off = Vector((seed * 7.1, seed * 3.3, 1))
        for v in bm.verts:
            d = v.co.normalized(); k = 1 + amp * (noise.noise(d * 1.6 + off) + .5 * noise.noise(d * 4 + off))
            for q in range(chip): a = Vector((math.sin(q * 2.4 + seed), math.cos(q * 1.7 + seed * 2), math.sin(q * 3.1 + seed * .7))).normalized(); w = d.dot(a) * k; k = k * (.80 / w) if w > .80 else k
            v.co = d * .36 * k
        bm.to_mesh(me); bm.free(); return me
    def gem():
        me = bpy.data.meshes.new('gem'); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=.385); bm.to_mesh(me); bm.free(); return me
    for i in range(n):
        A = link(bpy.data.objects.new('raw', rock(i, .55, 7)), stone); smooth_angle(A, 30); B = link(bpy.data.objects.new('filled', rock(i, .20, 0)), worn)
        C = link(bpy.data.objects.new('cut', gem()), cut, False); bevel(C, .02, 3, 10); D = sphere(.385, m=ch); kinds.append((A, B, C, D))
    softbox((-3, -2.5, 6), (0, 0, 1), 4, 480); softbox((0, 4, 5), (0, 0, 1), 9, 420, sy=1.2); softbox((5.5, -4, 3), (0, 0, 1), 1, 160, sy=5); softbox((-6, -5, 2), (0, 0, 1), 1.2, 90, sy=5)
    camera((-.8, -11.0, 2.6), (-.22, 0, 1.02), 55, 11, (0, -.4, 1))
    def update(t):   # shapes only change while hidden inside a collar; one period moves everything by two slots, so it loops
        for i, ks in enumerate(kinds):
            x = (i + 2 * t) * S % (n * S) - n * S / 2; stage = sum(x > a for a in X)
            for j, o in enumerate(ks):
                o.hide_render = j != stage; r = .36 if j < 2 else .385; o.location = (x, 0, Z - .385 + r * (.98 if j else .95)); o.rotation_euler = (.3 * (j == 2), x / r, 0)
    return update

# ================================================================ IRIS: a mechanical aperture
def iris():
    reset(); world('#4a1520', .3); cyc('graphite', .45, back=3.2); st = steel(); ch = chrome(); blk = mat('anod', '#120d0e', 1, .34, rough_var=.05, bump_scale=40); red = lacquer('burgundy')
    root = empty('root', (0, 0, 1.72)); root.rotation_euler = (math.radians(90), 0, 0); R = 1.0; W = .56; N = 11
    lathe([(.985, -.42), (1.40, -.42), (1.45, -.37), (1.45, .22), (1.40, .27), (1.22, .27), (1.10, .20), (.94, .13), (.875, .10), (.875, .06), (.985, .06)], red, 200, parent=root, closed=True)
    for z in (.275,): lathe([(1.375 + .02 * math.cos(a), z + .02 * math.sin(a)) for a in np.linspace(0, 6.283, 12)[:-1]], ch, 200, parent=root, closed=True)
    for i in range(96):   # knurled grip
        a = i * 2 * math.pi / 96; b = box((.035, .052, .26), (1.462 * math.cos(a), 1.462 * math.sin(a), -.10), st, .012, 2, root); b.rotation_euler = (0, 0, a)
    ink = mat('ink', '#efe6e4', 0, .4)
    for i, s in enumerate(('1.4', '2', '2.8', '4', '5.6', '8', '11', '16')):
        a = math.radians(152 - i * 17.6); text(s, .125, .001, ink, (1.295 * math.cos(a), 1.295 * math.sin(a), .272), (0, 0, a - math.pi / 2), root, bev=0)
    blades = []; bm_ = mat('blade', '#6a6163', 1, .36, rough_var=.05, bump_scale=20)
    for i in range(N):
        a = 2 * math.pi * i / N; p = empty('pivot', (R * 1.03 * math.cos(a), R * 1.03 * math.sin(a), 0), root); p.rotation_mode = 'XYZ'; V = []; F = []; m = 60; span = math.radians(128)
        for j in range(m + 1):    # crescent hinged at one end; in its rest position it lies along the ring
            q = span * j / m; h = W * (.62 + .38 * math.sin(math.pi * min(1, j / m * 1.1 + .1))) ; 
            for r in (R * 1.03 - h * .80, R * 1.03 + h * .20): V.append((r * math.cos(q) - R * 1.03, r * math.sin(q), 0))
        F = [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(m)]
        h = empty('tilt', parent=p); o = mesh('blade', V, F, bm_, False, h); s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .010; bevel(o, .003, 2); blades.append((p, h, a))
        lathe(rounded(.028, 0, .035, .008, 3), ch, 24, parent=p)
    back = lathe([(0, -.40), (.80, -.40)], mat('glow', '#ff3d24', 0, .5, emit=1.7), 96, parent=root); lathe([(.765, -.41), (1.04, -.41), (1.04, -.035), (.765, -.035)], blk, 128, parent=root, closed=True)
    dome = lathe([(math.sin(q) * .75, -.36 + .22 * math.cos(q) / 1) for q in np.linspace(0, math.pi / 2, 30)], mat('lens', '#ffd9d2', 0, .02, trans=1, ior=1.45), 96, parent=root)
    foot = box((1.5, .9, .16), (0, .08, .08), blk, .04, 4); box((.5, .42, .5), (0, .08, .26), blk, .04, 4)
    softbox((-3.6, -5, 5.5), (0, 0, 1.7), 3.2, 420, '#fff4ef'); softbox((4.5, -2.6, 3), (0, 0, 1.7), .9, 260, sy=5); softbox((0, .5, 6.5), (0, 0, 1.6), 3, 200)
    softbox((2.5, -9, 1.6), (0, 0, 1.7), 5, 420, '#ffe9e3', sy=5); camera((-3.1, -8.3, 3.0), (0, 0, 1.52), 64, 8, (0, -.2, 1.7))
    def update(t):   # 0 wide open .. 1 closed
        f = math.radians(-10 + 48 * t)
        for p, h, a in blades: p.rotation_euler = (0, 0, a); h.rotation_euler = (math.radians(-1.9), math.radians(-1.6), f)
    return update

# ================================================================ Shankhya: an abacus holding the 94 calculators
CATS = [('Finance', 33, 'burgundy'), ('Maths', 15, 'coral'), ('Health', 14, 'rosewood'), ('Construction', 12, '#b98a83'), ('Science', 11, '#3b1219'), ('Dates', 5, '#d9b3ab'), ('Education', 4, '#7d6a6b')]
def shankhya():
    reset(); world('#f4dcd5', .5); cyc('blush', .5); wd = wood('walnut', '#24100d', '#5e2a1f'); ch = chrome(); W, H = 4.3, 3.2; root = empty('root', (0, 0, 0)); root.rotation_euler = (math.radians(-11), 0, 0)
    for x in (-W / 2, W / 2): box((.24, .34, H + .24), (x, 0, H / 2 + .12), wd, .05, 5, root)
    for z in (.12, H + .12): b = box((.24, .34, W), (0, 0, z), wd, .05, 5, root); b.rotation_euler = (0, math.radians(90), 0)
    for x in (-W / 2 + .15, W / 2 - .15): box((.5, 1.25, .14), (x, .12, .07), wd, .05, 5)
    seq = [c for n_, k, c in CATS for _ in range(k)]; mats = {c: lacquer(c) for c in set(seq)}; mats['x'] = lacquer('ivory'); beads = []; D = .218
    bead = [(.045, -.095), (.09, -.105), (.13, -.075), (.152, -.02), (.152, .02), (.13, .075), (.09, .105), (.045, .095)]
    for r in range(10):
        z = H - .10 - r * (H - .32) / 9.6; rod = lathe(rounded(.024, -W / 2 + .1, W / 2 - .1, .004, 2), ch, 24, parent=root); rod.rotation_euler = (0, math.radians(90), 0); rod.location.z = z
        for c in range(10):
            k = r * 10 + c; o = lathe(bead, mats[seq[k]] if k < 94 else mats['x'], 48, parent=root, closed=True); o.rotation_euler = (0, math.radians(90), 0); o.location.z = z; beads.append((o, -W / 2 + .235 + c * D, W / 2 - .235 - (9 - c) * D))
    softbox((-3.5, -3.5, 6), (0, 0, 1.6), 4, 560, '#fffaf6'); softbox((5, 1, 4), (0, 0, 1.6), 1, 320, sy=6); softbox((-6, -3, 2), (0, 0, 1.6), 1, 140, sy=5)
    T = (0, 0, 1.58); cam = camera((0, 0, 0), T, 60, 16, (0, -.3, 1.6))
    def update(t):
        n = 97 * t
        for k, (o, a, b) in enumerate(beads): s = smoothstep(k, k + 3, n) if k < 94 else 0; o.location.x = b + (a - b) * s
        aim(cam, orbit(T, 9.0, 2.9, -20 + 34 * t), T)
    return update
LOOPS = ('pipeline', 'eeg')

# ================================================================ about: a desk that fills up year by year, from morning to lamp light
def book(size, cover, loc, yaw=0, title=None, foil=None, parent=None):
    x, y, z = size; e = empty('book', loc, parent); e.rotation_euler = (0, 0, yaw); c = mat('cloth', cover, 0, .72, bump=.25, bump_scale=140, sheen=.2); pg = mat('pages', '#e9dfd6', 0, .8, bump=.5, bump_scale=200)
    box((x, y, .035), (0, 0, .0175), c, .008, 3, e); box((x, y, .035), (0, 0, z - .0175), c, .008, 3, e); box((x - .07, y - .10, z - .07), (.0, .03, z / 2), pg, .01, 2, e); box((x, .035, z), (0, -y / 2 + .0175, z / 2), c, .014, 4, e)
    if title: text(title, z * .40, .002, foil, (0, -y / 2 - .001, z / 2), (math.radians(90), 0, 0), e, bev=0)
    return e

def desk():
    reset(); world('#caa79f', .35); wd = wood('desk', '#26140f', '#5c3829', .55); ch = chrome(); st = steel(); red = lacquer('burgundy'); foil = mat('foil', '#eac9bd', 1, .28); blk = mat('key', '#1b1314', 0, .5)
    box((11, 7.6, .22), (0, -1.3, -.11), wd, .04, 4); wall = box((30, .2, 14), (0, 3.6, 3), mat('wall', '#6a4347', 0, .85, bump=.12, bump_scale=120), 0)
    it = []   # (object, year it lands, resting z)
    def land(o, y): it.append((o, y, o.location.z)); return o
    # 2021 to 2024: the diploma, three thick volumes
    land(book((1.75, 1.22, .30), '#54111f', (-2.55, .55, 0), .10, 'COMPUTER ENGINEERING', foil), 2021.1)
    land(book((1.62, 1.14, .24), '#c9a59d', (-2.50, .55, .30), -.06, 'DIPLOMA  8.98', mat('inkb', 'burgundy', 0, .4)), 2022.3)
    land(book((1.50, 1.06, .20), '#2a1013', (-2.58, .53, .54), .16, 'GTU', foil), 2023.4)
    # 2024: the laptop, start of the B.Tech
    lp = empty('laptop', (.25, -.05, 0)); al = mat('alu', '#bdb8b9', 1, .33, rough_var=.03, bump_scale=60)
    box((2.35, 1.6, .055), (0, 0, .045), al, .025, 5, lp); box((2.0, .74, .006), (0, .17, .073), blk, .002, 2, lp); box((.78, .42, .004), (0, -.5, .074), al, .001, 2, lp)
    for r in range(5):
        for c in range(14): box((.122, .118, .012), (-.9 + c * .1385, .44 - r * .138, .080), blk, .006, 2, lp)
    lid = empty('lid', (0, .79, .07), lp); lid.rotation_euler = (math.radians(-16), 0, 0); box((2.35, .035, 1.52), (0, 0, .77), al, .015, 4, lid); box((2.25, .004, 1.40), (0, -.019, .78), blk, .001, 2, lid)
    scr = mat('screen', '#2a0a12', 0, .3, emit=1.0); box((2.17, .003, 1.31), (0, -.022, .785), scr, 0, 1, lid)
    gl = mat('plot', '#ffd8cd', 0, .4, emit=2.2); gc = mat('plotc', 'coral', 0, .4, emit=3.0); r_ = random.Random(9)
    for i in range(46):
        a = r_.random(); x = -.95 + 1.9 * a; z = .32 + .85 * a ** 1.25 + r_.gauss(0, .065); sphere(.018, (x, -.026, z), gl, 12, lid)
    tube([(-.95 + 1.9 * a, -.027, .32 + .85 * a ** 1.25) for a in np.linspace(0, 1, 12)], .009, gc, lid)
    land(lp, 2024.3)
    # 2025: internship, a mug and a pass
    mug = empty('mug', (2.05, -.45, 0)); lathe([(0, .0), (.24, 0), (.27, .03), (.275, .62), (.262, .635), (.25, .62), (.245, .06), (0, .05)], red, 96, parent=mug); tube([(.262, 0, .50), (.43, 0, .49), (.46, 0, .30), (.40, 0, .16), (.262, 0, .14)], .034, red, mug, res=16); lathe([(0, .53), (.249, .53)], mat('coffee', '#1a0a06', 0, .08, coat=1), 64, parent=mug); mug.rotation_euler = (0, 0, -.5); land(mug, 2025.35)
    bd = empty('badge', (1.62, -1.32, 0)); bd.rotation_euler = (0, 0, .28); box((.72, .46, .022), (0, 0, .012), lacquer('ivory'), .012, 4, bd); text('INTERN', .125, .001, mat('inkc', 'burgundy', 0, .4), (.0, .07, .0245), parent=bd, bev=0); text('Labmentix 2025', .066, .001, mat('inkd', '#7d5a58', 0, .4), (.0, -.09, .0245), parent=bd, bev=0)
    tube([(-.36, .0, .02), (-.7, .1, .02), (-1.0, -.12, .02), (-.75, -.32, .02), (-.3, -.42, .025), (.3, -.38, .02)], .022, mat('lanyard', 'coral', 0, .6), bd, res=16); land(bd, 2025.6)
    # 2026: certificates in a steel frame, and the three live models as objects
    fr = empty('frame', (2.95, 1.35, 0)); fr.rotation_euler = (math.radians(-9), 0, -.32); 
    for x in (-.62, .62): box((.06, .06, 1.66), (x, 0, .83), ch, .012, 3, fr)
    for z in (.03, 1.63): box((1.30, .06, .06), (0, 0, z), ch, .012, 3, fr)
    box((1.2, .02, 1.56), (0, .01, .83), mat('paper', '#efe6df', 0, .8), 0, 1, fr); ib = mat('inkf', 'burgundy', 0, .5)
    text('CERTIFICATE', .125, .001, ib, (0, -.003, 1.28), (math.radians(90), 0, 0), fr, bev=0); lathe(rounded(.13, -.01, .012, .006, 3), lacquer('coral'), 48, parent=fr).location = (0, -.012, .36); fr.children[-1].rotation_euler = (math.radians(90), 0, 0)
    for i, w in enumerate((.8, .62, .72)): box((w, .002, .018), (0, -.003, 1.02 - i * .13), mat('rule', '#b99a95', 0, .6), 0, 1, fr)
    land(fr, 2026.2)
    cr, _ = car(True, empty('minicar', (-.62, -1.38, 0))); cr.scale = (.27,) * 3; cr.rotation_euler = (0, 0, math.pi + .35); land(cr, 2026.5)
    bl = sphere(.17, (.55, -1.42, .17), ch); land(bl, 2026.7)
    # the lamp has been there all along
    L = empty('lamp', (-3.75, 1.35, 0)); lathe(rounded(.42, 0, .07, .025, 5), red, 96, parent=L); tube([(0, 0, .05), (.02, 0, 1.55)], .028, ch, L, kind='POLY'); tube([(.02, 0, 1.55), (1.25, -.35, 2.62)], .028, ch, L, kind='POLY'); sphere(.065, (.02, 0, 1.55), ch, 32, L)
    sh = lathe([(.07, .22), (.12, .20), (.20, .10), (.40, -.16), (.385, -.165), (.19, .085), (.11, .18), (.06, .20)], red, 96, parent=L, closed=True); sh.location = (1.30, -.38, 2.52); sh.rotation_euler = (math.radians(6), math.radians(-16), 0)
    bm_ = mat('bulb', '#ffdcb0', 0, .5, emit=0.0); bulb = sphere(.11, (1.33, -.38, 2.44), bm_, 32, L); bulb.visible_shadow = False; bulb.visible_glossy = False
    sp = bpy.data.lights.new('spot', 'SPOT'); sp.color = lin('#ffc690')[:3]; sp.spot_size = math.radians(128); sp.spot_blend = .5; sp.shadow_soft_size = .11; so = bpy.data.objects.new('spot', sp); bpy.context.scene.collection.objects.link(so); so.parent = L; so.visible_glossy = False; so.location = (1.345, -.39, 2.36); so.rotation_euler = (math.radians(14), math.radians(26), 0)
    # window light with glazing bars
    sun = bpy.data.lights.new('sun', 'SUN'); sun.angle = math.radians(1.2); su = bpy.data.objects.new('sun', sun); bpy.context.scene.collection.objects.link(su)
    bar = mat('bars', '#000000', 0, 1); win = empty('window', (-6.5, -3.0, 4.2))
    for k in range(-1, 3): b = box((.16, .1, 7), (0, 0, 0), bar, 0, 1); b.parent = win; b.location = (k * 1.5 - .7, 0, 0); b.visible_camera = False; b.visible_glossy = False
    for k in range(-2, 3): b = box((7, .1, .14), (0, 0, k * 1.5), bar, 0, 1); b.parent = win; b.visible_camera = False; b.visible_glossy = False
    fill = softbox((3, -6, 6), (0, 0, .4), 5, 160, '#fff0ea'); card = softbox((-6, -2, 5), (0, 0, .3), 3, 200, '#fff0ea')
    cam = camera((.6, -9.2, 5.1), (-.35, .15, .72), 50, 9, (0, -.3, .4)); bg = bpy.context.scene.world.node_tree.nodes['Background']
    def update(t):   # 2021 .. 2027
        y = 2021 + 6 * t; d = smoothstep(.55, .92, t)
        for o, y0, z in it: k = smoothstep(y0 - .45, y0, y); o.location.z = z + (1 - k) ** 2 * 5.5; vis = k > .0; [setattr(c, 'hide_render', not vis) for c in [o, *o.children_recursive]]
        az = math.radians(-62 + 112 * t); el = math.radians(26 + 26 * math.sin(math.pi * min(1, t * 1.15)) - 14 * d); dr = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el) * .7, math.sin(el))).normalized()
        su.rotation_euler = dr.to_track_quat('Z', 'Y').to_euler(); win.location = Vector((-.3, .1, .3)) + dr * 9; win.rotation_euler = (0, 0, math.atan2(dr.y, dr.x) + math.pi / 2)
        sun.energy = 6 * (1 - d) + .0; sun.color = tuple(np.array(lin('#ffe9d8')[:3]) * (1 - t) + np.array(lin('#ff9a6a')[:3]) * t); fill.data.energy = 190 * (1 - d) + 170; card.data.energy = 210 * (1 - d) + 50
        bg.inputs[1].default_value = .42 * (1 - d) + .2; sp.energy = 1500 * smoothstep(.72, .84, t); bm_.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 9 * smoothstep(.72, .84, t)
        aim(cam, Vector((.6 - 1.1 * t, -9.2, 5.1 - .3 * t)), Vector((-.55 + .2 * t, .15, .80)))
    return update

# ================================================================ contact: a letter with a wax seal that opens
def letter():
    reset(); world('#6a2029', .3); cyc('burgundy', .42, back=14); W, H = 3.6, 2.5; root = empty('root', (0, 0, .03)); root.rotation_euler = (0, 0, math.radians(-9))
    pa = mat('paper', '#ece2dd', 0, .78, bump=.28, bump_scale=170, sheen=.15); pi = mat('inner', '#7d1a2a', 0, .7, bump=.2, bump_scale=170); wax = mat('wax', '#8f1224', 0, .30, coat=.6, coat_rough=.16, sss=.12, bump=.18, bump_scale=9); cd = mat('card', '#f4eeea', 0, .7, bump=.15, bump_scale=200); foil = mat('foil', '#8f1224', 0, .35, coat=.5)
    def sheet(P, m, z, th=.012, parent=root, name='sheet'):
        o = mesh(name, [(x, y, 0) for x, y in P], [tuple(range(len(P)))], m, False, parent); o.location.z = z; s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = th; s.offset = 1; bevel(o, .004, 2); return o
    a, b = W / 2, H / 2
    sheet([(-a, -b), (a, -b), (a, b), (-a, b)], pi, 0)
    card = empty('card', (0, -.03, .022), root); sheet([(-a + .13, -b + .10), (a - .13, -b + .10), (a - .13, b - .12), (-a + .13, b - .12)], cd, 0, .014, card)
    text('Namra Acharya', .30, .002, foil, (0, .50, .0165), parent=card, bev=.001, space=1.04); text('AI, machine learning, data science', .125, .001, foil, (0, .14, .0165), parent=card, bev=0)
    c = .10  # rounded meeting point of the side flaps
    sheet([(-a, -b), (-a, b), (-c, .02), (-c, -.10)], pa, .046); sheet([(a, b), (a, -b), (c, -.10), (c, .02)], pa, .046); sheet([(-a, -b), (a, -b), (.16, .10), (.05, .16), (-.05, .16), (-.16, .10)], pa, .060)
    fl = empty('flap', (0, b, .074), root); f = sheet([(-a, 0), (a, 0), (.24, -b - .12), (.12, -b - .22), (-.12, -b - .22), (-.24, -b - .12)], pa, 0, .012, fl); g = sheet([(-a + .16, -.05), (a - .16, -.05), (.18, -b - .03), (-.18, -b - .03)], pi, -.004, .003, fl)
    # wax: an uneven pour pressed by a round die
    V = []; F = []; n, k = 160, 26; rn = lambda q: .395 + .030 * math.sin(3 * q + .6) + .020 * math.sin(5 * q + 2) + .012 * math.sin(9 * q)
    for i in range(k + 1):
        u = i / k
        for j in range(n):
            q = 2 * math.pi * j / n; r = u * rn(q); z = .075 * (1 - max(0, (u - .62) / .38) ** 2.6) ** .5 + .018 * math.exp(-((u - .80) / .07) ** 2); z = z - .030 * smoothstep(.335, .315, r)
            V.append((r * math.cos(q), r * math.sin(q), z))
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k) for j in range(n)]
    sl = mesh('seal', V, F, wax, True, fl); sl.location = (0, -b - .02, .013); text('NA', .30, .014, wax, (0, -.005, .046), parent=sl, bev=.007)
    lathe([(.285 + .008 * math.cos(q), .050 + .008 * math.sin(q)) for q in np.linspace(0, 6.283, 10)[:-1]], wax, 96, parent=sl, closed=True)
    pen = empty('pen', (2.62, -.55, .13)); pen.rotation_euler = (math.radians(90), 0, math.radians(14)); ch = chrome(); red = lacquer('wine')
    lathe([(0, -1.35), (.085, -1.33), (.115, -1.1), (.125, -.2), (.128, .28)], red, 64, parent=pen); lathe([(.138, .28), (.142, .30), (.142, .40), (.138, .42), (.128, .42), (.128, .28)], ch, 64, parent=pen, closed=True); lathe([(.136, .42), (.132, 1.2), (.11, 1.38), (.06, 1.44), (0, 1.45)], red, 64, parent=pen); box((.05, .03, .82), (0, .152, .80), ch, .012, 3, pen)
    key = softbox((-4.5, 4.5, 5), (0, 0, 0), 3, 600, '#fff4ee'); key.visible_glossy = False; softbox((5, 3, 2.4), (0, 0, 0), .8, 200, '#ffd3c8', sy=6); softbox((0, -6, 5), (0, 0, 0), 4, 130)
    cam = camera((.4, -5.6, 6.4), (.28, .1, .0), 50, 8, (0, -.2, .1))
    def update(t):
        f_ = smoothstep(0, .55, t); fl.rotation_euler = (-math.radians(180) * f_, 0, 0); fl.location.z = .074 - .066 * f_; c_ = smoothstep(.45, 1, t); card.location = (0, -.03 + 1.36 * c_, .022)   # hinged at the back: the card slides over the open flap
        aim(cam, Vector((.4, -5.6 - .5 * t, 6.4 + 1.0 * t)), Vector((.28, .1 + .72 * smoothstep(.1, 1, t), 0)))
    return update
