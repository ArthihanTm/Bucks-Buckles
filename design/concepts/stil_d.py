"""Richtung D: Goofy Stylized 3D Cartoon. Wird von konzept_szene.py mit STYLE=D geladen.

Ueberschreibt die Bauteile, die in D eine eigene Form brauchen. Kamera, Ladung,
Strecke und Spielzustand kommen unveraendert aus konzept_szene.py.
"""
# ruff: noqa: F821  (Namen stammen aus konzept_szene.py)


# ---------------------------------------------------------------- Material
def dmat(name, c1, c2=None, scale=2.0, soft=(0.35, 0.7), rough=0.7, bump=(12, 0.25, 0.02), sheen=0.0, coat=0.0,
         metal=0.0, stretch=None, sss=0.0):
    m = bpy.data.materials.new("D_" + name)
    m.use_nodes = True
    nt = m.node_tree
    n, l = nt.nodes, nt.links
    p = n.get("Principled BSDF")
    p.inputs["Base Color"].default_value = srgb(c1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Sheen Weight"].default_value = sheen
    p.inputs["Sheen Roughness"].default_value = 0.4
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Coat Roughness"].default_value = 0.2
    if sss:
        p.inputs["Subsurface Weight"].default_value = sss
        p.inputs["Subsurface Radius"].default_value = (0.12, 0.06, 0.04)
    co = _coord(nt)
    if stretch:
        mp = n.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = stretch
        l.new(co, mp.inputs["Vector"])
        co = mp.outputs["Vector"]
    if c2:
        t = n.new("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value = scale
        t.inputs["Detail"].default_value = 6
        r = n.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = soft
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = srgb(c1), srgb(c2)
        l.new(co, t.inputs["Vector"])
        l.new(t.outputs["Fac"], r.inputs["Fac"])
        l.new(r.outputs["Color"], p.inputs["Base Color"])
    if bump:
        t = n.new("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value = bump[0]
        t.inputs["Detail"].default_value = 4
        b = n.new("ShaderNodeBump")
        b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = bump[1], bump[2]
        l.new(co, t.inputs["Vector"])
        l.new(t.outputs["Fac"], b.inputs["Height"])
        l.new(b.outputs["Normal"], p.inputs["Normal"])
    return m


def puffmat():
    m = bpy.data.materials.new("D_puff")
    m.use_nodes = True
    nt = m.node_tree
    n, l = nt.nodes, nt.links
    p = n.get("Principled BSDF")
    p.inputs["Base Color"].default_value = srgb("#D9CDBD")
    p.inputs["Roughness"].default_value = 1
    lw, tr, mx, rp = n.new("ShaderNodeLayerWeight"), n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeMixShader"), n.new("ShaderNodeValToRGB")
    lw.inputs["Blend"].default_value = 0.35
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = 0.05, 0.62
    rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = (.74, .74, .74, 1), (1, 1, 1, 1)
    l.new(lw.outputs["Facing"], rp.inputs["Fac"])
    l.new(rp.outputs["Color"], mx.inputs["Fac"])
    l.new(p.outputs["BSDF"], mx.inputs[1])
    l.new(tr.outputs["BSDF"], mx.inputs[2])
    l.new(mx.outputs["Shader"], n["Material Output"].inputs["Surface"])
    return m


wood = dict(rough=0.75, stretch=(0.7, 7, 7), bump=(5, 0.5, 0.025))
M.update(
    gold=dmat("gold", "#FFAE0C", rough=0.27, metal=0.6, bump=None, coat=0.5),
    goldfill=dmat("goldfill", "#E3920A", rough=0.4, metal=0.5, bump=None),
    fur=dmat("fur", "#8A4F33", "#744029", 3, rough=0.85, sheen=0.55, bump=(55, 0.30, 0.012), sss=0.05),
    furl=dmat("furl", "#E3B58F", "#D8A47C", 3, rough=0.8, sheen=0.4, bump=(55, 0.2, 0.01), sss=0.1),
    tail=dmat("tail", "#4E3A42", "#3F2E36", 3, rough=0.55, bump=(20, 0.3, 0.01), coat=0.15),
    tailline=dmat("tailline", "#36272E", rough=0.6, bump=None),
    white=dmat("eye", "#FBFAF6", rough=0.18, bump=None, coat=0.6),
    tooth=dmat("tooth", "#FFF8E8", "#F4E6CB", 2, rough=0.25, bump=None, coat=0.5, sss=0.15),
    black=dmat("black", "#17131A", rough=0.15, bump=None, coat=0.7),
    vest=dmat("vest", "#F0533F", "#E2452F", 4, rough=0.75, sheen=0.3, bump=(70, 0.35, 0.008)),
    reflect=dmat("reflect", "#E6EDF0", rough=0.35, bump=(60, 0.2, 0.006), coat=0.4),
    hat=dmat("hat", "#F6F3EA", "#E8E2D3", 3, rough=0.3, bump=None, coat=0.6),
    glove=dmat("glove", "#F3EFE4", "#E3DCCB", 5, rough=0.85, bump=(40, 0.4, 0.01)),
    truck=dmat("truck", "#6FB7B0", "#9A5636", 1.7, soft=(0.56, 0.64), rough=0.42, coat=0.35, bump=(9, 0.12, 0.02)),
    cream=dmat("cream", "#EFE5D0", "#A8623E", 1.9, soft=(0.60, 0.67), rough=0.42, coat=0.35, bump=(9, 0.12, 0.02)),
    truck2=dmat("truck2", "#8E5236", "#6E3D2A", 4, rough=0.8, bump=(18, 0.4, 0.02)),
    bedfloor=dmat("bedfloor", "#8C7466", "#6F5A50", 4, rough=0.8),
    dark=dmat("dark", "#33303A", rough=0.6),
    tire=dmat("tire", "#3A373F", "#2F2C34", 6, rough=0.85, bump=(16, 0.5, 0.02)),
    hub=dmat("hub", "#EFE5D0", rough=0.4, coat=0.3, bump=None),
    red=dmat("red", "#E8402F", rough=0.3, bump=None, coat=0.5),
    belt=dmat("belt", "#E8402F", "#D63526", 5, rough=0.7, stretch=(1, 30, 30), bump=(6, 0.5, 0.01)),
    steel=dmat("steel", "#C9D0D6", rough=0.28, metal=0.85, bump=(8, 0.08, 0.02)),
    sack=dmat("sack", "#D9CDB9", "#C6B69D", 4, rough=0.9, bump=(38, 0.6, 0.015)),
    plank=dmat("plank", "#B08C78", "#8D6C5E", 3, **wood),
    plank2=dmat("plank2", "#9C7B6B", "#7B5D52", 3, **wood),
    rail=dmat("rail", "#94705E", "#77574A", 3, rough=0.75, bump=(8, 0.5, 0.03)),
    bite=dmat("bite", "#F0D9B8", "#DDBE95", 6, rough=0.7, bump=(20, 0.5, 0.02)),
    post=dmat("post", "#F4F0E6", "#DAD3C4", 5, rough=0.55, coat=0.2),
    ground=dmat("ground", "#5C9450", "#7FA85C", 0.35, soft=(0.35, 0.68), rough=0.95, bump=(2.4, 0.6, 0.12)),
    cliff=dmat("cliff", "#CF9A98", "#955F70", 0.55, soft=(0.30, 0.72), rough=0.9, stretch=(0.5, 0.5, 1.9), bump=(4.5, 0.45, 0.06)),
    bed=dmat("bed", "#CDB0AC", "#A98A90", 0.5, rough=0.95, bump=(2.5, 0.7, 0.10)),
    rock=dmat("rock", "#C9ADAF", "#9A7F8C", 1.4, rough=0.9, bump=(5, 0.5, 0.05)),
    road=dmat("road", "#6A6675", "#57535F", 1.2, rough=0.9, bump=(30, 0.35, 0.02)),
    shoulder=dmat("shoulder", "#B8A08E", "#9C8778", 1.5, rough=0.95, bump=(9, 0.6, 0.05)),
    leaf=dmat("leaf", "#3F7F62", "#2F6A58", 1.2, rough=0.85, sheen=0.3, bump=(9, 0.9, 0.12)),
    leaf2=dmat("leaf2", "#5E9A5C", "#47834F", 1.2, rough=0.85, sheen=0.3, bump=(9, 0.9, 0.12)),
    grass=dmat("grass", "#7DB255", "#5B9A4C", 0.4, rough=0.9, bump=None),
    flower=dmat("flower", "#FBF3EC", rough=0.8, bump=None),
    flower2=dmat("flower2", "#F0705F", rough=0.8, bump=None),
    trunk=dmat("trunk", "#7A5B4E", "#604539", 3, rough=0.9, bump=(8, 0.7, 0.04)),
    bank=dmat("bank", "#EFE6E0", "#DCCFCB", 0.9, rough=0.8, bump=(7, 0.3, 0.03)),
    bank2=dmat("bank2", "#D9604F", "#BF4C41", 1.4, rough=0.6, bump=(7, 0.3, 0.03)),
    cloud=dmat("cloud", "#FFFFFF", rough=1, bump=None),
    dust=puffmat(),
)


# ---------------------------------------------------------------- weiche Formen
def merge(objs, m, parent=None, voxel=None, smooth=6, name="sculpt"):
    """Verschmilzt Einzelformen zu einer weichen Haut, wie modellierter Ton."""
    vs, fs = [], []
    for o in objs:
        k = len(vs)
        vs += [v.co.copy() for v in o.data.vertices]
        fs += [tuple(k + i for i in p.vertices) for p in o.data.polygons]
        bpy.data.objects.remove(o)
    o = obj(name, vs, fs, m, parent)
    if voxel:
        q = o.modifiers.new("r", "REMESH")
        q.mode, q.voxel_size, q.use_smooth_shade = "VOXEL", voxel, True
        s = o.modifiers.new("s", "SMOOTH")
        s.factor, s.iterations = 0.5, smooth
    return o


def dblock(c, s, m, rot=(0, 0, 0), parent=None, e=0.30, grow=1.02, **_):
    """Quader mit satten Rundungen: prall, aber nicht aufgeblasen."""
    o = superell(c, [max(x, .05) / 2 * grow for x in s], m, e=e, rot=Euler(rot), parent=parent, nu=56, nv=28)
    return o


def block(c, s, m, rot=(0, 0, 0), parent=None, bevel=None, wonk=1.0, puff=0.32, name="block"):   # noqa: F811
    return dblock(c, s, m, rot, parent, e=0.26 if max(s) > .6 else .42)


# ---------------------------------------------------------------- Landschaft
HILLS = ((-11.0, 35.5, 17, 11, 3.35, .55), (17, 54, 19, 12, 6.6, .15), (-36, 50, 19, 13, 6.4, .2), (40, 46, 17, 12, 8.0, .15), (0, 74, 34, 12, 7.5, .1))
ROADPTS = [at(s)[0] for s in range(20, 69, 1)]


def hz(x, y):
    z = 0.0
    for hx, hy, rx, ry, hh, flat in HILLS:
        d = math.hypot((x - hx) / rx, (y - hy) / ry)
        d += .09 * noise.noise(Vector((x * .13, y * .13, hx)))
        t = max(0.0, min(1.0, (1 - d) / (1 - flat)))
        z = max(z, hh * t * t * (3 - 2 * t))
    z += .22 * noise.noise(Vector((x * .22, y * .22, 5))) + .08 * noise.noise(Vector((x * .8, y * .8, 9)))
    dr = min((p.x - x) ** 2 + (p.y - y) ** 2 for p in ROADPTS) ** .5
    k = max(0.0, min(1.0, (dr - 3.2) / 3.5))
    return z * k * k * (3 - 2 * k) - .03


def dedge(x):
    return edge(x) + .9 * noise.noise(Vector((x * .16, 8, 1)))


def land():   # noqa: F811
    nx = 300
    xs = [-66 + 132 * i / nx for i in range(nx + 1)]
    # Wiese mit runder Lippe
    ys = [0, .15, .4, .8, 1.4, 2.2, 3.2] + [3.2 + 1.15 * i * (1 + i * .012) for i in range(1, 62)]
    vs = []
    for d in ys:
        for x in xs:
            y = dedge(x) + d
            lip = -.55 * max(0, 1 - d / 1.0) ** 2
            vs.append((x, y, hz(x, y) + lip))
    w = nx + 1
    fs = [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(len(ys) - 1) for i in range(nx)]
    obj("wiese", vs, fs, M["ground"])
    # Kalkwand: runde Baenke, tiefe Fugen
    nz = 120
    vs = []
    for j in range(nz + 1):
        z = -.35 - 8.1 * j / nz
        for x in xs:
            wx = x + .9 * noise.noise(Vector((x * .4, z * .5, 3)))
            wz = z + .7 * noise.noise(Vector((x * .22, z * .3, 6)))
            d_, _p = noise.voronoi(Vector((wx * .30, wz * .52, 1.7)))
            f = min(1, max(0, d_[1] - d_[0]) * 1.9) ** .5
            e_, _p = noise.voronoi(Vector((wx * 1.1, wz * 1.7, 8.2)))
            g_ = min(1, max(0, e_[1] - e_[0]) * 2.4) ** .6
            col_ = 1.1 * noise.noise(Vector((x * .30, z * .10, 4))) + 1.1 * (noise.cell(Vector((_p[0].x * 3, _p[0].y * 3, 0))) - .5) * .15
            out = -.15 + 1.75 * f + .20 * g_ + col_ + .75 * (-z / 8)
            vs.append((x, dedge(x) + .35 - out * min(1, .35 - z * .6), z))
    fs = [(j * w + i, (j + 1) * w + i, (j + 1) * w + i + 1, j * w + i + 1) for j in range(nz) for i in range(nx)]
    obj("fels", vs, fs, M["cliff"])
    # trockenes Flussbett
    vs, n2 = [], 120
    for j in range(n2 + 1):
        for i in range(n2 + 1):
            x, y = -60 + 120 * i / n2, -26 + 46 * j / n2
            vs.append((x, y, -8.3 + .35 * noise.noise(Vector((x * .2, y * .3, 0))) + .10 * noise.noise(Vector((x * .9, y * 1.2, 3)))))
    w2 = n2 + 1
    obj("bett", vs, [(j * w2 + i, j * w2 + i + 1, (j + 1) * w2 + i + 1, (j + 1) * w2 + i) for j in range(n2) for i in range(n2)], M["bed"])
    for _ in range(110):
        x, y = rnd.uniform(-26, 26), rnd.uniform(-3, 12)
        r_ = rnd.uniform(.18, .55) if rnd.random() < .75 else rnd.uniform(.8, 1.5)
        superell((x, y, -8.15), (r_, r_ * rnd.uniform(.7, 1), r_ * .62), M["rock"], e=.75, nu=28, nv=16, lump=.45, rot=Euler((0, 0, rnd.uniform(0, 6))))
    # gestrandetes Ruderboot: hier floss einmal Wasser
    bt = empty((11.8, 6.6, -7.6), (.10, .30, .9))
    pts = [(-1.9 + 3.8 * t / 12, 0, .30 * (abs(t / 6 - 1)) ** 2.2) for t in range(13)]
    rad = [.05 + .78 * math.sin(math.pi * (t + .4) / 12.8) ** .65 for t in range(13)]
    loft(pts, rad, M["bank2"], seg=28, flat=(1, .62), parent=bt)
    loft([(p[0] * .9, 0, p[2] + .30) for p in pts], [q * .84 for q in rad], M["dark"], seg=28, flat=(1, .3), parent=bt)
    for q in (-.6, .5):
        block((q, 0, .50), (.3, 1.35, .09), M["plank"], parent=bt)
    # Strasse und Kiesrand
    for hw, z, m, s0 in ((HALF * 1.22, .015, M["shoulder"], .1), (HALF * .9, .05, M["road"], -.5)):
        ss = [S_BRIDGE + s0 + i * .35 for i in range(112)]
        vs = []
        for s in ss:
            for q in range(9):
                off = hw * (q / 4 - 1)
                wob = .16 * noise.noise(Vector((s * .8, off, 0))) if q in (0, 8) else 0
                vs.append(at(s, off + wob, z + .05 * (1 - (q / 4 - 1) ** 2))[0])
        obj("strasse", vs, [(i * 9 + q, i * 9 + q + 1, i * 9 + q + 10, i * 9 + q + 9) for i in range(len(ss) - 1) for q in range(8)], m)
    for i in range(3, 38, 3):
        p, h = at(S_BRIDGE + i, 0, .105)
        block(p, (.15, 1.25, .03), M["post"], rot=(0, 0, -h))
    meadow()
    poles()


def tuft_mesh(m, blades=9, hgt=.34, spread=.16):
    vs, fs = [], []
    for b in range(blades):
        a = 6.283 * b / blades + rnd.uniform(-.3, .3)
        d = Vector((math.cos(a), math.sin(a), 0))
        s = Vector((-d.y, d.x, 0))
        hh, sp_ = hgt * rnd.uniform(.65, 1.1), spread * rnd.uniform(.6, 1.2)
        k = len(vs)
        for t in (0, .35, .7):
            c = d * sp_ * (t ** 1.7 + .12) + Vector((0, 0, hh * t))
            ww = .034 * (1 - t * .7)
            vs += [c - s * ww, c + s * ww]
        vs.append(d * sp_ * 1.35 + Vector((0, 0, hh)))
        fs += [(k, k + 1, k + 3, k + 2), (k + 2, k + 3, k + 5, k + 4), (k + 4, k + 5, k + 6)]
    o = obj("tuft", vs, fs, m)
    me = o.data
    bpy.data.objects.remove(o)
    return me


def scatter(me, p, s, rz=None):
    o = bpy.data.objects.new("s", me)
    o.location, o.scale = p, (s, s, s)
    o.rotation_euler = (rnd.uniform(-.12, .12), rnd.uniform(-.12, .12), rnd.uniform(0, 6.3) if rz is None else rz)
    col.objects.link(o)
    return o


def free(x, y, r=3.7):
    return min((p.x - x) ** 2 + (p.y - y) ** 2 for p in ROADPTS) > r * r


def meadow():
    tufts = [tuft_mesh(M["grass"]) for _ in range(4)] + [tuft_mesh(M["leaf2"], 7, .26)]
    n = 0
    while n < 5200:
        d = rnd.random() ** 1.6 * 34
        x = rnd.uniform(-30, 36)
        y = dedge(x) + .15 + d
        if free(x, y, 3.35) and noise.noise(Vector((x * .35, y * .35, 1))) > -.28:
            scatter(rnd.choice(tufts), (x, y, hz(x, y) - .02), rnd.uniform(.8, 1.5) * (1 + d * .025))
            n += 1
    heads = []
    for m in (M["flower"], M["flower2"]):
        o = superell((0, 0, .34), (.075, .075, .05), m, nu=10, nv=6)
        heads.append(o.data)
        bpy.data.objects.remove(o)
    for _ in range(420):
        x = rnd.uniform(-26, 32)
        d = rnd.random() ** 1.5 * 22
        y = dedge(x) + .3 + d
        if free(x, y) and noise.noise(Vector((x * .5, y * .5, 11))) > .12:
            scatter(heads[0 if noise.noise(Vector((x * .2, y * .2, 3))) > 0 else 1], (x, y, hz(x, y)), rnd.uniform(.8, 1.5))
    for _ in range(26):
        x, d = rnd.uniform(-24, 30), rnd.uniform(.6, 20)
        y = dedge(x) + d
        if free(x, y, 4.6) and abs(x + 11) > 4:
            r_ = rnd.uniform(.3, .8)
            superell((x, y, hz(x, y) + r_ * .2), (r_, r_ * .8, r_ * .6), M["rock"], e=.75, nu=26, nv=16, lump=.4)
    for x, d, q in ((-6.4, 2.4, 1), (-15, 1.6, 1.2), (9.6, 1.6, .9), (14.8, 1.4, 1.2), (20.5, 2.2, 1), (-21, 3.2, 1.1), (4.0, 9.5, 1.1), (1.5, 14, 1)):
        y = dedge(x) + d
        if free(x, y, 3.9):
            bush(x, y, hz(x, y), q)
    # abgenagte Stuempfe rund um die Baustelle
    for x, y in ((-3.6, 18.0), (-5.6, 21), (-17, 20), (-7.6, 17.2)):
        z = hz(x, y)
        loft([(x, y, z - .1), (x, y, z + .35)], [.36, .27], M["trunk"], seg=20)
        loft([(x, y, z + .33), (x, y, z + .55), (x + .02, y, z + .82)], [.28, .16, .03], M["bite"], seg=14)


def bush(x, y, z, q):
    parts = []
    for i in range(7):
        a = i * 2.4
        d = .55 * q * (i / 7) ** .5
        r_ = q * rnd.uniform(.34, .52)
        parts.append(superell((x + d * math.cos(a), y + d * math.sin(a), z + r_ * .55), (r_, r_, r_ * .9), M["leaf2"], nu=20, nv=12, lump=.35))
    merge(parts, M["leaf2"], voxel=.07, smooth=2)


def poles():
    """Schiefe Strommasten fuehren den Blick entlang der Strasse."""
    tops = []
    for i, s in enumerate((32.5, 40, 48, 57, 66)):
        p, h = at(s, 4.7, 0)
        lean = (-.10, .08, -.05, .12, -.06)[i]
        z = hz(p.x, p.y)
        o = empty((p.x, p.y, z), (lean * .5, lean, -h))
        loft([(0, 0, -.3), (.04, 0, 2.4), (0, 0, 4.9)], [.17, .15, .11], M["trunk"], seg=14, parent=o)
        block((0, 0, 4.35), (1.9, .14, .15), M["trunk"], parent=o)
        for q in (-.8, .8):
            superell((q, 0, 4.53), (.07, .07, .11), M["bank"], parent=o, nu=12, nv=8)
        bpy.context.view_layer.update()
        tops.append([o.matrix_world @ Vector((q, 0, 4.62)) for q in (-.8, .8)])
    for a, b in zip(tops, tops[1:]):
        for q in (0, 1):
            pts = []
            for t in range(13):
                f = t / 12
                pts.append(a[q].lerp(b[q], f) - Vector((0, 0, 2.6 * f * (1 - f))))
            loft(pts, .022, M["dark"], seg=6)


TREES = {}


def tree(x, y, z, s):   # noqa: F811
    """Tropfenfoermige Tannen und Wolkenbaeume, je drei Varianten."""
    kind = "pine" if (x * 7 + y * 3) % 3 > 1 or s > 1.25 else "puff"
    k = (kind, int(abs(x * 13)) % 3)
    if k not in TREES:
        trunk = loft([(0, 0, -.2), (.05, 0, .6), (.0, 0, 1.4)], [.17, .13, .11], M["trunk"], seg=14)
        parts = []
        if kind == "pine":
            for i in range(5):
                f = i / 4
                r0, zz = 1.05 * (1 - f) ** .8 + .24, .65 + f * 2.15
                vs, fs, nu = [], [], 44
                prof = ((1.0, -.12), (1.03, .02), (.86, .22), (.55, .50), (.22, .80), (.0, .98))
                ph = rnd.uniform(0, 6)
                for rr, hh in prof:
                    for j in range(nu):
                        a = 6.283 * j / nu
                        lobe = 1 + .10 * abs(math.sin(a * 4.5 + ph)) * rr + .06 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, i)))
                        droop = -.10 * abs(math.sin(a * 4.5 + ph)) * rr
                        vs.append((r0 * rr * lobe * math.cos(a), r0 * rr * lobe * math.sin(a), zz + hh * (1.0 - .25 * f) + droop))
                for r_ in range(len(prof) - 1):
                    for j in range(nu):
                        fs.append((r_ * nu + j, r_ * nu + (j + 1) % nu, (r_ + 1) * nu + (j + 1) % nu, (r_ + 1) * nu + j))
                fs.append(tuple(range(nu))[::-1])
                parts.append(obj("tier", vs, fs, M["leaf"]))
            crown = merge(parts, M["leaf"])
        else:
            for i in range(11):
                a, f = i * 2.4, i / 10
                d = .62 * math.sin(math.pi * (f * .8 + .1))
                r_ = rnd.uniform(.42, .62) * (1.1 - .35 * f)
                parts.append(superell((d * math.cos(a), d * math.sin(a), 1.35 + f * 1.35), (r_, r_, r_ * .92), M["leaf2"], nu=24, nv=14, lump=.32))
            crown = merge(parts, M["leaf2"], voxel=.06, smooth=2)
        for o in (trunk, crown):
            o.hide_render = True
        TREES[k] = (trunk, crown)
    rz, lean = rnd.uniform(0, 6), (rnd.uniform(-.06, .06), rnd.uniform(-.06, .06))
    for src in TREES[k]:
        o = src.copy()
        o.hide_render = False
        o.location, o.scale, o.rotation_euler = (x, y, hz(x, y)), (s, s, s * 1.12), (lean[0], lean[1], rz)
        col.objects.link(o)


def hill(*_):   # noqa: F811   Huegel stecken bereits in der Wiese
    return


def bank():   # noqa: F811
    o = empty((BX, BY, BZ), (0, .035, .10))   # steht schon etwas schief
    k = dict(parent=o)
    block((0, .8, 1.9), (6.3, 3.6, 3.9), M["bank"], **k)
    block((0, -.7, .12), (7.6, 2.8, .4), M["rock"], **k)
    block((0, -1.6, -.12), (4.2, 1.8, .3), M["rock"], **k)
    for i, x in enumerate((-2.75, -1.55, 1.55, 2.75)):
        t = (.05, -.06, .07, -.04)[i]
        loft([(x + t * q / 10, -1.35, .3 + .31 * q) for q in range(11)], [.34 + .13 * math.sin(math.pi * q / 10) for q in range(11)], M["bank"], seg=28, **k)
        block((x, -1.35, .38), (1.0, 1.0, .26), M["bank"], **k)
        block((x + t, -1.35, 3.42), (1.0, 1.0, .26), M["bank"], **k)
    block((0, -.6, 3.78), (7.7, 3.0, .5), M["bank"], **k)
    # Dach als pralles Dreieck
    vs = [(x, y, z) for y in (-2.2, 2.3) for x, z in ((-4.15, 3.95), (4.15, 3.95), (.12, 6.0))]
    r_ = obj("dach", vs, [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], M["bank2"], parent=o)
    b = r_.modifiers.new("b", "BEVEL")
    b.width, b.segments, b.limit_method = .34, 6, "NONE"
    superell((0, -2.24, 4.75), (.55, .13, .55), M["gold"], **k)
    # Tresorloch und Rundtuer
    superell((0, -1.05, 1.6), (1.18, .2, 1.25), M["steel"], e=1, nu=40, **k)
    superell((0, -1.17, 1.6), (.98, .16, 1.05), M["black"], e=1, nu=40, **k)
    dr = empty((-1.0, -1.25, 1.6), (0, 0, .95), o)
    superell((-.95, 0, 0), (1.0, .20, 1.05), M["steel"], e=1, nu=40, parent=dr)
    superell((-.95, -.20, 0), (.34, .12, .34), M["red"], e=1, parent=dr)
    # selbst gebaute Rinne, jede Etappe anders schief
    pts = [(BX, BY - 1.6, BZ + .85), (BX - .3, BY - 4, BZ + .35), (BX - 5.5, BY - 7.4, BZ - .5), (BX + 2.4, BY - 11.0, BZ - 1.5), (BX - 4.6, BY - 14.6, BZ - 2.45)]
    for a, c in zip(pts, pts[1:]):
        a, c = Vector(a), Vector(c)
        d = c - a
        yaw, pit = -math.atan2(d.x, d.y), math.atan2(d.z, math.hypot(d.x, d.y))
        n = d.cross(Vector((0, 0, 1))).normalized()
        cnt = max(2, int(d.length / 1.7))
        for i in range(cnt):
            f = (i + .5) / cnt
            j = rnd.uniform(-.05, .05)
            block(a + d * f, (1.05, d.length / cnt + .22, .12), M["plank" if i % 2 else "plank2"], rot=(pit, j, yaw + j))
            for q in (-1, 1):
                block(a + d * f + n * q * .54 + Vector((0, 0, .24)), (.12, d.length / cnt + .25, .52), M["rail"], rot=(pit + j, q * .12, yaw - j))
        for t in (.05, .5, .95):
            q = a + d * t
            loft([(q.x, q.y, q.z), (q.x + rnd.uniform(-.2, .2), q.y, hz(q.x, q.y) - .2)], [.09, .12], M["rail"], seg=12)
        for _ in range(int(d.length * 6)):
            q = a + d * rnd.random() + n * rnd.uniform(-.32, .32) + Vector((0, 0, .16))
            coin(q, 1.5)


def clouds():   # noqa: F811
    for x, y, z, q in ((13, 84, 13.6, 2.2), (-6, 88, 15.4, 1.5), (40, 82, 16.2, 2.6), (-44, 86, 14.0, 2.4)):
        parts = []
        for i in range(12):
            f = i / 11
            r_ = q * (.55 + .75 * math.sin(math.pi * f)) * rnd.uniform(.85, 1.1)
            parts.append(superell((x + (f - .5) * 7 * q, y + rnd.uniform(-.5, .5), z + r_ * .45), (r_, r_ * .8, r_ * .85), M["cloud"], nu=24, nv=16))
        merge(parts, M["cloud"], voxel=.16 * q, smooth=3)


# ---------------------------------------------------------------- Bruecke
def bridge():   # noqa: F811
    s, i = 0.0, 0
    while s < S_BRIDGE + .3:
        ww = rnd.uniform(.40, .52)
        p, h = at(s + ww / 2, rnd.uniform(-.08, .08), -.10 + rnd.uniform(-.018, .018))
        a = -h + rnd.uniform(-.022, .022)
        dblock(p, (2 * HALF + rnd.uniform(-.1, .28), ww * .93, .17), M["plank" if rnd.random() > .4 else "plank2"], rot=(0, rnd.uniform(-.008, .008), a), e=.22)
        for q in (-1, 1):   # Naegel
            superell(p + Vector((math.cos(a) * q * 2.35, math.sin(a) * q * 2.35, .085)), (.035, .035, .015), M["dark"], nu=8, nv=6)
        s += ww
        i += 1
    for q in (-1, 1):   # Laengstraeger
        loft([at(s * 1.0, q * 2.2, -.36)[0] for s in range(0, 30)], .17, M["rail"], seg=12)
    for side in (-1, 1):
        prev = None
        for k in range(15):
            s = 7.9 + k * 2.3
            if s > S_BRIDGE + 5:
                break
            gap = side < 0 and 10.0 < s < 16.9
            p, h = at(s, side * (HALF - .12), 0)
            if gap:
                dstub(p, h)
                prev = None
                continue
            hazard = side < 0 and prev is None and s > 12
            top = 1.32 if hazard else 1.16
            if hazard:
                for q in range(4):
                    superell(p + Vector((0, 0, top * (q + .5) / 4)), (.29, .29, top / 8 * 1.04), M["red"] if q % 2 else M["post"], e=1, e2=.35, nu=30)
                superell(p + Vector((0, 0, top)), (.24, .24, .07), M["red"], nu=26)
            else:
                t = Vector((rnd.uniform(-.05, .05), rnd.uniform(-.05, .05), 0))
                loft([p + Vector((0, 0, -.35)), p + t * .4 + Vector((0, 0, .4)), p + t + Vector((0, 0, top - .05)), p + t + Vector((0, 0, top))], [.19, .175, .165, .10], M["rail"], seg=18)
                for z in (.56, 1.0):   # Seil
                    loft([p + t * z + Vector((.20 * math.cos(a), .20 * math.sin(a), z + rnd.uniform(-.01, .01))) for a in [6.283 * j / 14 for j in range(14)]], .035, M["sack"], seg=8, closed=True)
            if prev is not None:
                for z in (.56, 1.0):
                    a, b = prev + Vector((0, 0, z)), p + Vector((0, 0, z + rnd.uniform(-.05, .05)))
                    d = (b - a).normalized() * .22
                    loft([a - d, a.lerp(b, .5) + Vector((0, 0, -.03)), b + d], [.075, .095, .08], M["rail"], seg=14)
            prev = p
    for s in (12.5, 19, 25):
        for side in (-1, 1):
            loft([at(s, side * 2.1, -.2)[0], at(s, side * 2.8, -4)[0], at(s, side * 3.3, -8.6)[0]], [.22, .25, .32], M["rail"], seg=16)


def dstub(p, h):
    hh = rnd.uniform(.50, .62)
    loft([p + Vector((0, 0, -.3)), p + Vector((0, 0, hh * .5)), p + Vector((0, 0, hh * .56))], [.21, .20, .19], M["rail"], seg=20)
    loft([p + Vector((0, 0, hh * .54)), p + Vector((.01, 0, hh * .74)), p + Vector((.03, 0, hh * .95)), p + Vector((.05, 0, hh * 1.2))], [.195, .13, .08, .02], M["bite"], seg=11)
    for _ in range(5):   # Spaene
        block(p + Vector((rnd.uniform(-.1, .7), rnd.uniform(-.5, .5), .02)), (.13, .06, .03), M["bite"], rot=(0, 0, rnd.uniform(0, 3)))


# ---------------------------------------------------------------- Muenze mit Zahnpraegung
def dcoin():
    prof = [(0, .030), (.105, .030), (.115, .031), (.122, .038), (.132, .042), (.150, .042), (.162, .034), (.168, .018), (.168, -.018), (.162, -.034), (.150, -.042), (.132, -.042), (.122, -.038), (.115, -.031), (.105, -.030), (0, -.030)]
    seg, vs, fs = 28, [], []
    for r_, z in prof:
        vs += [(r_ * math.cos(6.2832 * i / seg), r_ * math.sin(6.2832 * i / seg), z) for i in range(seg)]
    for k in range(len(prof) - 1):
        fs += [(k * seg + i, (k + 1) * seg + i, (k + 1) * seg + (i + 1) % seg, k * seg + (i + 1) % seg) for i in range(seg)]
    for q in (-1, 1):
        for sg in (-1, 1):
            x0, x1, y0, y1 = q * .006, q * .056, -.062, .055
            k = len(vs)
            vs += [(x, y, sg * z) for z in (.026, .042) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            fs += [(k + 4, k + 5, k + 6, k + 7)] + [(k + i, k + (i + 1) % 4, k + 4 + (i + 1) % 4, k + 4 + i) for i in range(4)]
    o = obj("coin", vs, fs, M["gold"])
    me = o.data
    bpy.data.objects.remove(o)
    return me


COIN = dcoin()


# ---------------------------------------------------------------- Pickup
def truck():   # noqa: F811
    base = empty((0.15, 0, 0), (0, 0, YAW))
    piv = empty((0, 0, 0.55), (PITCH, ROLL, 0), base)
    body = empty((0, 0, -0.55), (0, 0, 0), piv)
    k = dict(parent=body)
    b = lambda c, s, m, e=.3, **q: dblock(c, s, m, e=e, **{**k, **q})
    b((0, -1.35, .80), (2.3, 2.7, .16), M["bedfloor"])
    for q in range(5):
        b((-.92 + q * .46, -1.35, .885), (.40, 2.5, .03), M["plank2"])
    # Bordwaende: links vom Gold nach aussen gedrueckt
    n = 13
    loft([(-1.17 - .13 * math.sin(math.pi * q / (n - 1)), -2.62 + 2.56 * q / (n - 1), 1.12) for q in range(n)], .30, M["truck"], seg=28, flat=(.30, 1), **k)
    loft([(-1.17 - .13 * math.sin(math.pi * q / (n - 1)), -2.64 + 2.6 * q / (n - 1), 1.41) for q in range(n)], .065, M["cream"], seg=16, **k)
    b((1.17, -1.35, 1.12), (.18, 2.62, .60), M["truck"], .28)
    loft([(1.17, -2.64, 1.41), (1.17, -1.3, 1.42), (1.17, -.04, 1.41)], .065, M["cream"], seg=16, **k)
    b((0, -2.68, 1.10), (2.42, .19, .62), M["truck"], .26)
    b((0, -2.775, 1.11), (1.62, .07, .34), M["cream"], .3)
    loft([(-1.17, -2.68, 1.41), (0, -2.69, 1.43), (1.17, -2.68, 1.41)], .065, M["cream"], seg=16, **k)
    b((0, -2.83, 1.27), (.34, .06, .08), M["steel"], .5)
    b((0, -.04, 1.2), (2.34, .16, .72), M["truck"], .28)
    # Stossstange, verbogen und mit Klebeband geflickt
    loft([(-.98, -2.80, .60), (-.5, -2.93, .66), (.1, -2.95, .66), (.55, -2.94, .64), (1.0, -2.80, .72)], .115, M["steel"], seg=20, **k)
    loft([(.36, -2.95, .655), (.60, -2.935, .64)], .135, M["sack"], seg=20, **k)
    loft([(-.72, -2.6, .50), (-.74, -2.98, .47), (-.74, -3.05, .49)], [.075, .08, .10], M["dark"], seg=18, **k)   # Auspuff
    for q in (-1, 1):
        superell((q * 1.05, -2.80, 1.12), (.125, .07, .19), M["steel"], e=.6, **k)
        superell((q * 1.05, -2.835, 1.12), (.095, .07, .155), M["red"], e=.6, **k)
        superell((q * 1.16, -1.90, .80), (.27, .74, .36), M["truck"], e=.75, nu=48, nv=24, **k)
        superell((q * 1.06, 1.98, .92), (.27, .74, .38), M["truck"], e=.75, nu=48, nv=24, **k)
    # rundliche Kabine
    b((0, .74, 1.14), (2.24, 1.62, .92), M["truck"], .36)
    b((0, .74, 1.50), (2.27, 1.60, .10), M["cream"], .4)
    arch = [(-1.0, 1.45), (-1.0, 2.0), (-.99, 2.5), (-.95, 2.80), (-.80, 2.99), (-.5, 3.06), (0, 3.08), (.5, 3.06), (.80, 2.99), (.95, 2.80), (.99, 2.5), (1.0, 2.0), (1.0, 1.45)]
    loft([(x, .02, z) for x, z in arch], .105, M["cream"], seg=20, ref=(0, 1, 0), **k)
    loft([(x * .94, 1.36 + (z - 1.45) * -.10, 1.45 + (z - 1.45) * .56) for x, z in arch], .06, M["cream"], seg=16, ref=(0, 1, 0), **k)
    b((0, 2.12, 1.20), (2.02, 1.5, .74), M["truck"], .45)
    b((0, 1.42, 1.62), (1.9, .24, .2), M["dark"], .5)
    loft([(-.32 + .22 * math.cos(a), 1.22, 1.78 + .20 * math.sin(a)) for a in [6.283 * i / 24 for i in range(24)]], .028, M["dark"], seg=8, closed=True, **k)
    b((-.32, .30, 1.62), (.62, .16, .62), M["vest"], .5)   # Sitzlehne
    b((.48, .30, 1.62), (.62, .16, .62), M["vest"], .5)
    # Rueckspiegel hochgestellt, damit man die Ladung nicht sieht
    b((.02, 1.24, 2.20), (.42, .05, .15), M["dark"], .5)
    hx, hy = -1.2, .02
    loft([(-.98, hy, 2.55), (-.98, hy, 3.0), (hx + .02, hy, 3.03), (hx, hy, 2.98), (hx, hy, 2.50), (hx + .03, hy, 2.45), (-.95, hy, 2.46)], .05, M["steel"], seg=14, **k)
    driver(Vector((-.32, .66, 1.50)), k)
    gold_load(body, k)
    sack(k)
    for x in (-1.16, 1.16):   # Raeder: hinten unter Last gespreizt und platt
        for y in (-1.95, 1.95):
            rr = .52
            rear = y < 0
            w = empty((x * (1.03 if rear else 1), y, rr), (0, (.16 if rear else .05) * (-1 if x > 0 else 1), 0), base)
            pts = []
            for a in [6.2832 * i / 36 for i in range(36)]:
                yy, zz = (rr - .19) * math.cos(a), (rr - .19) * math.sin(a)
                pts.append((0, yy * (1.06 if rear else 1), max(zz, -.27 if rear else -.31)))
            loft(pts, .205, M["tire"], seg=20, parent=w, closed=True, ref=(1, 0, 0))
            sx = 1 if x > 0 else -1
            superell((sx * .10, 0, 0), (.13, .23, .23), M["cream"], parent=w)
            superell((sx * .20, 0, 0), (.06, .09, .09), M["steel"], parent=w)
    bpy.context.view_layer.update()
    return base, body, body.matrix_world @ Vector((hx, hy, 2.76))


def driver(d, k):
    """Von hinten: Birne, Warnweste, winziger Helm, Tee."""
    sil = merge([superell(d + Vector((0, 0, .24)), (.42, .34, .40), M["fur"], nu=36, nv=22),
                 superell(d + Vector((0, 0, .70)), (.35, .31, .32), M["fur"], nu=36, nv=22),
                 superell(d + Vector((-.29, 0, .93)), (.10, .07, .11), M["fur"]), superell(d + Vector((.29, 0, .93)), (.10, .07, .11), M["fur"])],
                M["fur"], voxel=.025, smooth=8, **k)
    sil.name = "fahrer"
    loft([d + Vector((0, 0, z)) for z in (.06, .18, .32, .44)], [.40, .44, .42, .36], M["vest"], seg=30, flat=(1, .84), **k)
    loft([d + Vector((0, 0, z)) for z in (.20, .28)], [.452, .445], M["reflect"], seg=30, flat=(1, .84), **k)
    superell(d + Vector((0, 0, 1.02)), (.21, .23, .14), M["hat"], nu=30, nv=18, **k)
    superell(d + Vector((0, .03, .965)), (.26, .30, .028), M["hat"], nu=30, **k)
    loft([d + Vector((0, .20 * math.cos(a), 1.03 + .145 * math.sin(a))) for a in [math.pi * i / 10 for i in range(11)]], .03, M["vest"], seg=10, **k)
    a = d + Vector((.36, .04, .36))
    loft([a, a + Vector((.24, -.02, -.10)), a + Vector((.42, -.06, .08)), a + Vector((.44, -.08, .20))], [.10, .095, .08, .07], M["fur"], seg=16, **k)
    c = d + Vector((.82, -.06, .62))
    superell(c, (.10, .09, .10), M["glove"], **k)
    loft([c + Vector((.05, -.10, -.02)), c + Vector((.05, -.10, .06)), c + Vector((.05, -.10, .18))], [.07, .10, .115], M["white"], seg=22, **k)
    loft([c + Vector((.13, -.10, .02)), c + Vector((.22, -.10, .06)), c + Vector((.21, -.10, .13)), c + Vector((.14, -.10, .14))], .02, M["white"], seg=8, **k)
    loft([c + Vector((-.06, -.05, .05)), c + Vector((-.12, -.07, .15))], [.028, .022], M["glove"], seg=8, **k)   # abgespreizter Finger


def gold_load(body, k):
    nx, ny = 44, 40
    vs, fs = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = -1.13 + 1.6 * i / nx, -2.55 + 2.42 * j / ny
            vs.append((x, y, .88 + max(0, heap(x, y) - .05)))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            if min(vs[q][2] for q in (a, a + 1, a + nx + 2, a + nx + 1)) > .90:
                fs.append((a, a + 1, a + nx + 2, a + nx + 1))
    obj("fill", vs, fs, M["goldfill"], parent=body)
    n = 0
    while n < 700:
        x, y = rnd.uniform(-1.18, .5), rnd.uniform(-2.52, -.16)
        h = heap(x, y)
        if h < .02:
            continue
        gx = (heap(x + .05, y) - heap(x - .05, y)) / .1
        gy = (heap(x, y + .05) - heap(x, y - .05)) / .1
        coin((x, y, .88 + h + rnd.uniform(-.03, .06)), rnd.uniform(1.0, 1.14), (math.atan(gy) + rnd.gauss(0, .3), -math.atan(gx) + rnd.gauss(0, .3), rnd.uniform(0, 6)), body)
        n += 1


def sack(k):
    c = Vector((.76, -1.30, .88))
    prof = [(0, .22), (.05, .33), (.18, .40), (.34, .39), (.48, .30), (.58, .17), (.64, .12), (.70, .12), (.78, .19), (.86, .22), (.90, .18)]
    loft([c + Vector((.02 * math.sin(z * 6), 0, z)) for z, _ in prof], [r_ for _, r_ in prof], M["sack"], seg=34, **k)
    loft([c + Vector((.14 * math.cos(a), .14 * math.sin(a), .67)) for a in [6.283 * i / 16 for i in range(16)]], .035, M["belt"], seg=8, closed=True, **k)
    strap = [(1.12, 1.40), (1.12, 1.28), (1.06, 1.33), (.90, 1.38), (.70, 1.36), (.50, 1.28), (.40, 1.10), (.36, .90)]
    loft([(x, -1.50, z) for x, z in strap], .21, M["belt"], seg=18, flat=(1, .15), **k)
    q = Euler((.55, 0, 0)).to_matrix()
    for s, off, m, e in (((.24, .055, .19), 0, "steel", .4), ((.17, .055, .125), .028, "dark", .4), ((.13, .06, .075), .050, "red", .5)):
        superell(Vector((.74, -1.70, 1.28)) + q @ Vector((0, -off, 0)), s, M[m], e=e, rot=q, **k)


# ---------------------------------------------------------------- Biber
def beaver(H0):   # noqa: F811
    L = Vector((-1, -.18, .13)).normalized()
    U = (Vector((0, 0, 1)) - L * L.z).normalized()
    F = U.cross(L).normalized()
    if F.y > 0:
        F = -F
    s = .98
    Q = lambda l, f, u: H0 + (L * l + F * f + U * u) * s
    rot = Matrix((L, F, U)).transposed()

    def ell(c, r_, m, e=1.0, **k):
        return superell(Q(*c), [x * s for x in r_], m, e=e, rot=k.pop("r", rot), nu=k.pop("nu", 36), nv=k.pop("nv", 22), **k)

    # Haut: eine einzige weiche Birne ohne Hals, vom Zug nach vorn gestreckt
    prof = [(.34, .20), (.46, .33), (.62, .41), (.80, .43), (1.00, .43), (1.22, .47), (1.46, .56), (1.70, .64), (1.92, .64), (2.12, .54), (2.28, .36), (2.38, .12)]
    sag = lambda l: -.10 * math.sin(max(0, l - .5) * 1.6)
    skin = [loft([Q(l, 0, sag(l)) for l, _ in prof], [r_ * s for _, r_ in prof], M["fur"], seg=36, ref=U)]
    skin += [ell((.56, f, -.10), (.24, .20, .21), M["fur"]) for f in (-.30, .30)]       # vom Wind gedehnte Backen
    skin += [ell((.86, f, .42), (.12, .07, .14), M["fur"]) for f in (-.27, .25)]        # Ohren
    arms = [[(1.02, .28, .26), (.96, .44, .52), (.78, .50, .74)], [(1.06, .30, -.24), (1.18, .46, -.50), (1.36, .50, -.70)]]
    legs = [[(2.02, .26, .30), (2.18, .40, .60), (2.36, .44, .78)], [(2.02, .26, -.42), (2.20, .38, -.70), (2.42, .42, -.86)]]
    skin += [loft([Q(*p) for p in a], [.15 * s, .13 * s, .11 * s], M["fur"], seg=18) for a in arms + legs]
    merge(skin, M["fur"], voxel=.024, smooth=10)
    # Bauch
    ell((1.66, .30, -.30), (.52, .36, .34), M["furl"])
    # Schnauze, Nase
    merge([ell((.30, 0, .02), (.25, .30, .20), M["furl"]), ell((.28, .15, -.06), (.17, .17, .16), M["furl"]), ell((.28, -.15, -.06), (.17, .17, .16), M["furl"])],
          M["furl"], voxel=.02, smooth=8)
    ell((.13, .02, .21), (.13, .17, .095), M["black"], .85)
    ell((.09, .08, .265), (.028, .035, .015), M["white"], nu=12, nv=8)
    # Zaehne: das groesste Weiss im Bild, am Griff festgebissen
    for f in (-.105, .105):
        ell((.02, f, -.11), (.09, .108, .29), M["tooth"], .5)
    ell((.13, 0, -.33), (.12, .15, .07), M["furl"])
    # Augen: zwei Eier, winzige Pupillen in den Abgrund
    for i, (l, f, u, a) in enumerate(((.50, .30, .30, .20), (.42, .02, .44, .19))):
        ell((l, f, u), (a, a * .9, a * 1.25), M["white"])
        d = (F * .86 + U * -.38 + L * .16).normalized()
        superell(Q(l, f, u) + d * a * s * .93 - U * .02, [a * s * .30] * 3, M["black"], nu=20, nv=14)
        # Lid und Braue
        o = Q(l, f, u) + F * a * .55
        w = Matrix((L, F, U)).transposed()
        t = (-.10, .10)[i]
        loft([o + w @ Vector((-.16, .0, a * 1.14 + t * .6)), o + w @ Vector((0, .02, a * 1.26)), o + w @ Vector((.16, .0, a * 1.14 - t * .6))], [.05, .072, .05], M["tail"], seg=14)
    # viel zu kleine Warnweste
    vest = [(1.00, .455), (1.02, .475), (1.16, .485), (1.32, .535), (1.46, .59), (1.48, .57)]
    loft([Q(l, 0, sag(l)) for l, _ in vest], [r_ * s for _, r_ in vest], M["vest"], seg=44, ref=U)
    for l0, l1, r0, r1 in ((1.10, 1.17, .490, .498), (1.29, 1.37, .536, .566)):
        loft([Q(l0, 0, sag(l0)), Q(l1, 0, sag(l1))], [r0 * s, r1 * s], M["reflect"], seg=44, ref=U)
    # Gurt mit Riesenschnalle: das Erkennungszeichen der Crew
    loft([Q(1.76, 0, sag(1.76)), Q(1.78, 0, sag(1.78)), Q(1.94, 0, sag(1.94)), Q(1.96, 0, sag(1.96))], [.64 * s, .668 * s, .664 * s, .63 * s], M["belt"], seg=44, ref=U)
    tilt = rot @ Euler((.12, 0, .04)).to_matrix()
    for q, off, m, e in (((.25, .07, .21), .655, "steel", .4), ((.17, .07, .135), .690, "dark", .4), ((.12, .07, .085), .715, "red", .5)):
        superell(Q(1.86, off, sag(1.86) + .06), [x * s for x in q], M[m], e=e, rot=tilt)
    # Handschuhe und Paddelfuesse
    for (l, f, u), sg in ((arms[0][2], 1), (arms[1][2], -1)):
        g = [ell((l - .03, f, u + sg * .10), (.14, .11, .14), M["glove"])]
        for q in range(4):
            a = (q - 1.5) * .52
            g.append(ell((l - .03 - math.sin(a) * .19 * sg, f, u + sg * (.10 + math.cos(a) * .19)), (.052, .052, .075), M["glove"], nu=16, nv=10))
        merge(g, M["glove"], voxel=.016, smooth=5)
    for (l, f, u), sg in ((legs[0][2], 1), (legs[1][2], -1)):
        g = [ell((l + .10, f, u + sg * .06), (.24, .15, .11), M["tail"])]
        g += [ell((l + .31, f + .01, u + sg * .06 + (q - 1) * .11), (.12, .08, .052), M["tail"], nu=18, nv=10) for q in range(3)]
        merge(g, M["tail"], voxel=.018, smooth=5)
    # Schwanz: Riesenpaddel, im Wind gebogen
    tl = lambda l, u: .10 * math.sin((l - 2.3) * 2.2)
    rows, nn = [], 26
    vs, fs = [], []
    for side in (1, -1):
        for j in range(nn + 1):
            for i in range(nn + 1):
                a, b = i / nn * 2 - 1, j / nn * 2 - 1
                x, y = a * math.sqrt(1 - b * b / 2), b * math.sqrt(1 - a * a / 2)
                l = 2.98 + .74 * x
                uu = .50 * y * (1.0 + .12 * x)
                th = .12 * max(0, 1 - x * x - y * y) ** .4
                gro = 0 if side < 0 else -.022 * max(max(0, math.cos((x * 6 + y * 4.4) * 1.9)) ** 10, max(0, math.cos((x * 6 - y * 4.4) * 1.9)) ** 10)
                vs.append(Q(l, side * (th + gro) + tl(l, uu), uu + .02))
    w = nn + 1
    for q in (0, 1):
        for j in range(nn):
            for i in range(nn):
                k = q * w * w + j * w + i
                fs.append((k, k + 1, k + w + 1, k + w) if q else (k, k + w, k + w + 1, k + 1))
    o = obj("paddel", vs, fs, M["tail"])
    m_ = o.modifiers.new("w", "WELD")
    m_.merge_threshold = .004
    m_ = o.modifiers.new("sub", "SUBSURF")
    m_.levels = m_.render_levels = 1
    # Winziger Helm haengt nur noch am Kinnriemen
    hat, e = Q(1.18, .10, 1.10), Euler((.35, -.55, 0))
    superell(hat, (.21, .23, .15), M["hat"], rot=e, nu=32, nv=18)
    superell(hat + e.to_matrix() @ Vector((0, .02, -.05)), (.27, .30, .03), M["hat"], rot=e, nu=32)
    loft([hat + e.to_matrix() @ Vector((0, .19 * math.cos(a), .03 + .15 * math.sin(a))) for a in [math.pi * i / 10 for i in range(11)]], .032, M["vest"], seg=10)
    loft([hat + Vector((.16, -.06, -.10)), Q(.98, .30, .74), Q(.90, .42, .42), Q(.80, .46, .10)], .018, M["dark"], seg=8)


def dust():   # noqa: F811
    for x0, n in ((-1.35, 7), (1.45, 11)):
        for i in range(n):
            t = i / n
            r_ = .10 + .20 * t
            p = Vector((x0 + rnd.uniform(-.2, .25), -2.35 - 1.7 * t + rnd.uniform(-.15, .15), r_ * .75 + .15 * t))
            merge([superell(p + Vector((rnd.uniform(-.5, .5), rnd.uniform(-.5, .5), rnd.uniform(-.2, .5))) * r_, (r_ * .75,) * 3, M["dust"], nu=22, nv=14) for _ in range(4)],
                  M["dust"], voxel=.035, smooth=5)
    for x, w_ in ((-1.16, .22), (1.22, .22)):   # Bremsspur
        p = [Vector((x * math.cos(YAW) + .15 + .10 * (t / 8) ** 2, -2.1 - t * .35, .004)) for t in range(12)]
        vs = [q + Vector((o * w_, 0, 0)) for q in p for o in (-.6, .6)]
        obj("spur", vs, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(p) - 1)], M["dark"])


def haze(m, col_="#F3D9C2", z0=17, depth=85, top=.34):
    """Luftperspektive wie Distanznebel in der Engine: ferne Dinge werden heller und waermer."""
    n, l = m.node_tree.nodes, m.node_tree.links
    out = n["Material Output"].inputs["Surface"]
    src = out.links[0].from_socket
    c, r_, e, mx = n.new("ShaderNodeCameraData"), n.new("ShaderNodeMapRange"), n.new("ShaderNodeEmission"), n.new("ShaderNodeMixShader")
    r_.inputs["From Min"].default_value, r_.inputs["From Max"].default_value = z0, z0 + depth
    r_.inputs["To Max"].default_value = top
    e.inputs["Color"].default_value = srgb(col_)
    e.inputs["Strength"].default_value = .95
    l.new(c.outputs["View Distance"], r_.inputs["Value"])
    l.new(r_.outputs["Result"], mx.inputs["Fac"])
    l.new(src, mx.inputs[1])
    l.new(e.outputs["Emission"], mx.inputs[2])
    l.new(mx.outputs["Shader"], out)


def light():
    sky("#2F9AD6", "#FFE2B8", 1.0)
    ramp = next(q for q in scene.world.node_tree.nodes if q.type == "VALTORGB").color_ramp
    ramp.elements[0].position, ramp.elements[1].position = .02, .20
    ramp.elements.new(.075).color = srgb("#BFE6E6")
    nt = scene.world.node_tree   # fuer die Kamera etwas heller als fuer die Beleuchtung
    lp, mr = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 1.0, 1.7
    nt.links.new(lp.outputs["Is Camera Ray"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], nt.nodes["Background"].inputs["Strength"])
    sun((math.radians(55), math.radians(30), math.radians(18)), 5.6, (1.0, .83, .62), .06)
    for m in bpy.data.materials:
        if m.name.startswith("D_") and "gold" not in m.name and "puff" not in m.name and "cloud" not in m.name:
            haze(m)
    d = bpy.data.lights.new("fuell", "AREA")   # kuehler Aufheller von der Kameraseite
    d.energy, d.size, d.color = 420, 7, (.72, .84, 1.0)
    o = bpy.data.objects.new("fuell", d)
    o.location, o.rotation_euler = (-8, -13, 9), (math.radians(52), 0, math.radians(-32))
    col.objects.link(o)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 13.0
    cam.data.dof.aperture_fstop = 2.4
