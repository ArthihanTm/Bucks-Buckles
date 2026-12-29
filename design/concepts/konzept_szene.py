"""Konzeptskizze fuer die Designauswahl: dieselbe Fahrszene in vier Stilen.

Kein Spielcode und kein Spiel-Asset. Erzeugt ein Standbild je Richtung.
Aufruf:  python konzept_szene.py A|B|C|D ausgabe.png [breite hoehe samples]
Braucht: pip install bpy OpenEXR numpy pillow
"""
import math
import random
import sys

import bpy
from mathutils import Euler, Matrix, Vector, noise

STYLE = sys.argv[1]
OUT = sys.argv[2]
W, H, SPP = (int(v) for v in (sys.argv[3:6] or (1600, 900, 96)))
A, B, C, D = (STYLE == q for q in "ABCD")
rnd = random.Random(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
col = scene.collection


# ---------------------------------------------------------------- Material
def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


MATS = {}


def mat(name, hexcol, kind="base", second=None, scale=3.0, amount=0.5):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    n, l = nt.nodes, nt.links
    p = n.get("Principled BSDF")
    c = srgb(hexcol)
    p.inputs["Base Color"].default_value = c
    p.inputs["Roughness"].default_value = 0.85
    MATS[name] = m
    if B:
        p.inputs["Roughness"].default_value = 1.0
        p.inputs["Specular IOR Level"].default_value = 0.0
        if second:
            _mix(nt, p, c, srgb(second), scale, amount, hard=True)
        return m
    if kind == "gold":
        p.inputs["Metallic"].default_value = 0.55 if A else 0.48
        p.inputs["Roughness"].default_value = 0.34 if A else 0.16
        if A:
            _bump(nt, p, 22, 0.25)
        return m
    if kind == "metal":
        p.inputs["Metallic"].default_value = 0.9
        p.inputs["Roughness"].default_value = 0.35
        return m
    if kind == "eye":
        p.inputs["Roughness"].default_value = 0.12
        return m
    if kind == "wool":
        _bump(nt, p, 14, 0.9)
        p.inputs["Roughness"].default_value = 1
        return m
    if A:
        # Knete, Karton, bemalter Schaum: matt, mit Daumenabdruecken
        base2 = second or hexcol
        _mix(nt, p, c, srgb(base2) if second else tuple(x * 0.72 for x in c[:3]) + (1,), scale, amount, hard=bool(second))
        _finger(nt, p, 0.35)
        p.inputs["Roughness"].default_value = 0.7
    if C:
        p.inputs["Roughness"].default_value = 0.30
        p.inputs["Coat Weight"].default_value = 0.7
        p.inputs["Coat Roughness"].default_value = 0.13
        p.inputs["Subsurface Weight"].default_value = 0.12
        p.inputs["Subsurface Radius"].default_value = (0.2, 0.12, 0.1)
        if second:
            _mix(nt, p, c, srgb(second), scale, amount, hard=True)
        _bump(nt, p, 2.2, 0.12)
    return m


def _coord(nt):
    t = nt.nodes.new("ShaderNodeTexCoord")
    return t.outputs["Object"]


def _mix(nt, p, c1, c2, scale, amount, hard):
    n, l = nt.nodes, nt.links
    t = n.new("ShaderNodeTexNoise")
    t.inputs["Scale"].default_value = scale
    t.inputs["Detail"].default_value = 5
    l.new(_coord(nt), t.inputs["Vector"])
    r = n.new("ShaderNodeValToRGB")
    e = r.color_ramp.elements
    lo = 1 - amount
    e[0].position, e[1].position = (lo - 0.02, lo + 0.02) if hard else (0.3, 0.75)
    e[0].color, e[1].color = c1, c2
    l.new(t.outputs["Fac"], r.inputs["Fac"])
    l.new(r.outputs["Color"], p.inputs["Base Color"])


def _bump(nt, p, scale, strength):
    n, l = nt.nodes, nt.links
    t = n.new("ShaderNodeTexNoise")
    t.inputs["Scale"].default_value = scale
    b = n.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = 0.05
    l.new(_coord(nt), t.inputs["Vector"])
    l.new(t.outputs["Fac"], b.inputs["Height"])
    l.new(b.outputs["Normal"], p.inputs["Normal"])


def _finger(nt, p, strength):
    n, l = nt.nodes, nt.links
    co = _coord(nt)
    w = n.new("ShaderNodeTexWave")
    w.wave_type = "RINGS"
    w.inputs["Scale"].default_value = 9
    w.inputs["Distortion"].default_value = 7
    w.inputs["Detail Scale"].default_value = 0.8
    lump = n.new("ShaderNodeTexNoise")
    lump.inputs["Scale"].default_value = 3.5
    l.new(co, w.inputs["Vector"])
    l.new(co, lump.inputs["Vector"])
    b1, b2 = n.new("ShaderNodeBump"), n.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value, b1.inputs["Distance"].default_value = strength, 0.012
    b2.inputs["Strength"].default_value, b2.inputs["Distance"].default_value = 0.6, 0.09
    l.new(w.outputs["Fac"], b1.inputs["Height"])
    l.new(lump.outputs["Fac"], b2.inputs["Height"])
    l.new(b1.outputs["Normal"], b2.inputs["Normal"])
    l.new(b2.outputs["Normal"], p.inputs["Normal"])


def pal(a, b, c):   # D bekommt eigene Formen in stil_d.py, sonst die runden Masse von C
    return a if A else b if B else c


INK, PAPER, TEAL, TEAL_L, GOLDB = "#17191D", "#F4EAD3", "#3E8C90", "#A9C9C1", "#FFBE14"
M = dict(
    gold=mat("gold", pal("#FFB81C", GOLDB, "#FFC01E"), "gold"),
    goldfill=mat("goldfill", pal("#D9900F", "#E39A00", "#E0960C"), "gold"),
    truck=mat("truck", pal("#5E8F8C", TEAL, "#6FA8DC"), second=pal("#8A4526", INK, None), scale=pal(1.6, 1.3, 1), amount=pal(0.46, 0.36, 0)),
    truck2=mat("truck2", pal("#6E3B24", INK, "#4F86C0")),
    dark=mat("dark", pal("#2B2623", INK, "#3A3550")),
    tire=mat("tire", pal("#2E2A2A", INK, "#4A4468")),
    hub=mat("hub", pal("#B9AE9A", PAPER, "#F3F0FF")),
    fur=mat("fur", pal("#7A4A2B", INK, "#A4623B")),
    furl=mat("furl", pal("#C99B6E", PAPER, "#E9B98F")),
    tail=mat("tail", pal("#4A3428", INK, "#6B4152")),
    tailline=mat("tailline", pal("#2F211A", "#F4EAB0", "#8E5C70")),
    white=mat("white", pal("#F1ECE0", "#FFFDF5", "#FFFFFF"), "eye"),
    black=mat("black", pal("#0E0C0B", "#101114", "#17131F"), "eye"),
    stripe=mat("stripe", pal("#E9E1CF", "#FFFDF5", "#FFFFFF")),
    stripe2=mat("stripe2", pal("#33475B", INK, "#EF6F8E")),
    hat=mat("hat", pal("#D8503A", PAPER, "#EF6F8E")),
    glove=mat("glove", pal("#F1ECE0", "#FFFDF5", "#FFFFFF")),
    red=mat("red", pal("#C23A2B", INK, "#F0476B")),
    belt=mat("belt", pal("#C23A2B", INK, "#F0476B")),
    steel=mat("steel", pal("#C9CCD0", PAPER, "#E8ECF5"), "metal"),
    sack=mat("sack", pal("#CDB68F", PAPER, "#F4F1FF")),
    plank=mat("plank", pal("#9A7350", PAPER, "#C9B6F2"), scale=1.2),
    plank2=mat("plank2", pal("#86623F", TEAL_L, "#B7A1EA"), scale=1.2),
    rail=mat("rail", pal("#7B5A3C", PAPER, "#8E78D6"), scale=1.5),
    bite=mat("bite", pal("#E6CFA3", "#FFFDF5", "#FFD9E6")),
    post=mat("post", pal("#EDE6D8", "#FFFDF5", "#FFFFFF")),
    ground=mat("ground", pal("#7F8B5F", TEAL_L, "#8ADBB8")),
    ground2=mat("ground2", pal("#6C7A52", TEAL_L, "#74CDA8")),
    cliff=mat("cliff", pal("#B79C8C", TEAL, "#F2A3A0")),
    cliff2=mat("cliff2", pal("#9B7E70", TEAL, "#EC8F95")),
    bed=mat("bed", pal("#8D7F70", PAPER, "#CFE8F4")),
    rock=mat("rock", pal("#76706A", TEAL_L, "#A9CDE4")),
    road=mat("road", pal("#5B5049", "#D9CFB8", "#8C86A8")),
    tree=mat("tree", pal("#4E6B4A", TEAL, "#3FB58E")),
    trunk=mat("trunk", pal("#C9A877", INK, "#8E78D6")),
    bank=mat("bank", pal("#D9D2C4", "#FFFDF5", "#FFE3EA")),
    bank2=mat("bank2", pal("#6E7F8C", INK, "#F08CA8")),
    dust=mat("dust", pal("#EDE8DF", "#FFFDF5", "#F6F3FF"), "wool" if A else "base"),
    bedfloor=mat("bedfloor", pal("#7A6A5E", TEAL_L, "#9CC4EE")),
    seam=mat("seam", pal(INK, INK, "#EAF2FF")),
    patch=mat("patch", pal("#8A4526", INK, "#B5563A")),
)


# ---------------------------------------------------------------- Geometrie
def obj(name, verts, faces, m, parent=None, smooth=True, mats=None, fmat=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    for mm in (mats or [m]):
        me.materials.append(mm)
    for i, pol in enumerate(me.polygons):
        pol.use_smooth = smooth
        if fmat:
            pol.material_index = fmat[i]
    me.update()
    o = bpy.data.objects.new(name, me)
    o.pass_index = len(bpy.data.objects) % 30000
    col.objects.link(o)
    if parent:
        o.parent = parent
    return o


def sp(v, e):
    return math.copysign(abs(v) ** e, v)


def superell(center, r, m, e=1.0, e2=None, rot=None, parent=None, nu=28, nv=16, lump=0.0, name="se"):
    e2 = e if e2 is None else e2
    vs, fs = [], []
    R = rot.to_matrix() if isinstance(rot, Euler) else rot
    c = Vector(center)
    for j in range(nv + 1):
        ph = -math.pi / 2 + math.pi * j / nv
        for i in range(nu):
            th = 2 * math.pi * i / nu
            v = Vector((r[0] * sp(math.cos(ph), e2) * sp(math.cos(th), e),
                        r[1] * sp(math.cos(ph), e2) * sp(math.sin(th), e),
                        r[2] * sp(math.sin(ph), e2)))
            if lump:
                v *= 1 + lump * noise.noise((v + c) * 2.3)
            if R:
                v = R @ v
            vs.append(v + c)
    for j in range(nv):
        for i in range(nu):
            a, b = j * nu + i, j * nu + (i + 1) % nu
            fs.append((a, b, b + nu, a + nu))
    return obj(name, vs, fs, m, parent)


def loft(pts, rad, m, seg=14, parent=None, flat=(1, 1), mats=None, ringmat=None, ref=None, name="loft", closed=False):
    pts = [Vector(p) for p in pts]
    n = len(pts)
    if not hasattr(rad, "__len__"):
        rad = [rad] * n
    vs, fs, fm = [], [], []
    ref = Vector(ref or (0, 0, 1))
    for k, p in enumerate(pts):
        if closed:
            t = pts[(k + 1) % n] - pts[k - 1]
        else:
            t = pts[min(k + 1, n - 1)] - pts[max(k - 1, 0)]
        t.normalize()
        if abs(t.dot(ref)) > 0.98:
            u = t.orthogonal().normalized()
        else:
            u = (ref - t * t.dot(ref)).normalized()
        w = t.cross(u)
        for i in range(seg):
            a = 2 * math.pi * i / seg
            vs.append(p + (w * math.cos(a) * flat[0] + u * math.sin(a) * flat[1]) * rad[k])
    for k in range(n if closed else n - 1):
        k2 = (k + 1) % n
        for i in range(seg):
            j = (i + 1) % seg
            fs.append((k * seg + i, k * seg + j, k2 * seg + j, k2 * seg + i))
            fm.append(ringmat[k] if ringmat else 0)
    if not closed:
        fs.append(tuple(range(seg))[::-1])
        fm.append(ringmat[0] if ringmat else 0)
        fs.append(tuple((n - 1) * seg + i for i in range(seg)))
        fm.append(ringmat[-1] if ringmat else 0)
    return obj(name, vs, fs, m, parent, mats=mats, fmat=fm if ringmat else None)


def block(c, s, m, rot=(0, 0, 0), parent=None, bevel=None, wonk=1.0, puff=0.32, name="block"):
    """Quader. A: krumm geschnitten, B: rund gezeichnet, C: aufgeblasen."""
    e = Euler(rot)
    if C:
        r = [max(x, 0.10) * 0.54 for x in s]
        if min(s) >= .5 and max(s) > 1:
            seam(c, r, puff, e.to_matrix(), parent)
        return superell(c, r, m, e=puff, rot=e, parent=parent, name=name)
    hx, hy, hz = (x / 2 for x in s)
    vs = [Vector((x, y, z)) for x in (-hx, hx) for y in (-hy, hy) for z in (-hz, hz)]
    j = (0.035 if A else 0.02) * wonk * min(1, max(s))
    vs = [v + Vector((rnd.uniform(-j, j), rnd.uniform(-j, j), rnd.uniform(-j, j))) for v in vs]
    R = e.to_matrix()
    vs = [R @ v + Vector(c) for v in vs]
    fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = obj(name, vs, fs, m, parent)
    b = o.modifiers.new("b", "BEVEL")
    b.width = bevel or min(min(s) * 0.3, 0.05 if A else 0.09)
    b.segments = 3
    b.limit_method = "NONE"
    return o


def seam(c, r, e, R, parent):
    """Schweissnaht der Luftkammer in der groessten Ebene."""
    k = r.index(min(r))
    i, j = [q for q in range(3) if q != k]
    pts = []
    for a in [2 * math.pi * q / 72 for q in range(72)]:
        v = Vector((0, 0, 0))
        v[i], v[j] = r[i] * 1.01 * sp(math.cos(a), e), r[j] * 1.01 * sp(math.sin(a), e)
        pts.append(R @ v + Vector(c))
    loft(pts, .022, M["seam"], seg=6, parent=parent, closed=True)


def extrude(outline, z0, z1, m, side=None, name="ex"):
    n = len(outline)
    vs = [(x, y, z1) for x, y in outline] + [(x, y, z0) for x, y in outline]
    fs = [tuple(range(n))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    return obj(name, vs, fs, m, smooth=False, mats=[m, side or m], fmat=[0] + [1] * n)


def empty(loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    o = bpy.data.objects.new("e", None)
    o.location, o.rotation_euler = loc, rot
    o.parent = parent
    col.objects.link(o)
    return o


# ---------------------------------------------------------------- Strecke
def path():
    pts, x, y, h, ds = [], 0.0, -14.0, 0.0, 0.1
    for i in range(700):
        s = i * ds
        pts.append((x, y, h))
        k = 1 / 15.5 if 15.2 < s < 28.0 else -1 / 21 if 30 < s < 46 else 0
        h += k * ds
        x += math.sin(h) * ds
        y += math.cos(h) * ds
    return pts


P = path()


def at(s, off=0.0, z=0.0):
    x, y, h = P[max(0, min(len(P) - 1, int(s * 10)))]
    return Vector((x + math.cos(h) * off, y - math.sin(h) * off, z)), h


S_BRIDGE = 29.0
HALF = 2.75


def edge(x):
    return 13.2 - 0.10 * x + 1.1 * noise.noise(Vector((x * 0.35, 3, 0)))


def bridge():
    s = 0.0
    step = pal(0.46, 0.5, 0.62)
    i = 0
    while s < S_BRIDGE:
        p, h = at(s, rnd.uniform(-0.06, 0.06), -0.09 + rnd.uniform(-0.012, 0.012))
        block(p, (2 * HALF + rnd.uniform(-0.12, 0.2), step * 0.9, 0.16), M["plank"] if i % 3 else M["plank2"],
              rot=(0, 0, -h + rnd.uniform(-0.02, 0.02)), wonk=0.7, puff=0.4)
        s += step
        i += 1
    for side in (-1, 1):
        prev = None
        for k in range(14):
            s = 7.9 + k * 2.3
            if s > S_BRIDGE + 6:
                break
            gap = side < 0 and 10.0 < s < 16.9
            p, h = at(s, side * (HALF - 0.12), 0)
            hazard = side < 0 and not gap and prev is None and s > 12
            if gap:
                stub(p, h)
                prev = None
                continue
            r = 0.15 if not hazard else 0.28
            top = 1.15 if not hazard else 1.32
            if hazard:
                for q in range(5):
                    z0 = top * q / 5
                    block(p + Vector((0, 0, z0 + top / 10)), (r * 2, r * 2, top / 5 * 0.98), M["red"] if q % 2 else M["post"], rot=(0, 0, -h), wonk=0.3, puff=0.55)
            else:
                block(p + Vector((0, 0, top / 2)), (r * 1.8, r * 1.8, top), M["rail"], rot=(rnd.uniform(-.04, .04), rnd.uniform(-.04, .04), -h), puff=0.5)
            if prev is not None:
                for z in (0.55, 1.0):
                    a, b = prev + Vector((0, 0, z)), p + Vector((0, 0, z + rnd.uniform(-.04, .04)))
                    if A:
                        d = b - a
                        block((a + b) / 2, (0.07, d.length + 0.12, 0.16), M["rail"], rot=(0, 0, -math.atan2(d.x, d.y)), wonk=0.5)
                    else:
                        loft([a, (a + b) / 2, b], pal(0.05, 0.07, 0.13), M["rail"], seg=12)
            prev = p
    for s in (12.5, 19, 25):
        for side in (-1, 1):
            p, h = at(s, side * (HALF - 0.5), 0)
            q, _ = at(s, side * (HALF + 0.3), -7)
            loft([p + Vector((0, 0, -0.2)), q], pal(0.17, 0.2, 0.3), M["rail"], seg=10)


def stub(p, h):
    """Abgenagter Pfosten, wie ein angespitzter Bleistift."""
    hh = rnd.uniform(0.52, 0.66)
    loft([p, p + Vector((0, 0, hh * 0.55))], [0.18, 0.18], M["rail"], seg=12)
    loft([p + Vector((0, 0, hh * 0.55)), p + Vector((0.01, 0, hh * 0.8)), p + Vector((0.02, 0, hh * 1.15))],
         [0.19, 0.12, 0.02], M["bite"], seg=9)
    for _ in range(3):
        block(p + Vector((rnd.uniform(-.1, .5), rnd.uniform(-.4, .4), 0.03)), (0.10, 0.05, 0.03), M["bite"], rot=(0, 0, rnd.uniform(0, 3)))


def land():
    xs = [-60 + i * 1.5 for i in range(81)]
    if A:
        for i in range(12):   # geschichteter Wellkarton
            z1 = -i * 0.62
            o = [(x, edge(x) - 0.22 * i + 0.35 * noise.noise(Vector((x * 0.6, i * 3.1, 0)))) for x in xs]
            extrude(o + [(60, 95), (-60, 95)], z1 - 0.6, z1 - 0.02, M["ground"] if i == 0 else M["cliff"], M["cliff"] if i % 2 else M["cliff2"])
    else:
        o = [(x, edge(x)) for x in xs]
        extrude(o + [(60, 95), (-60, 95)], -8, -0.02, M["ground"], M["cliff"])
        if C:   # Huepfburgwand aus stehenden Schlaeuchen
            x = -40.0
            k = 0
            while x < 45:
                loft([(x, edge(x) - .1, -8.2), (x, edge(x) - .15, -4), (x, edge(x) - .1, -1.0), (x, edge(x) + .1, -0.55)],
                     [0.8, 0.86, 0.8, 0.5], M["cliff"] if k % 2 else M["cliff2"], seg=16)
                x += 1.45
                k += 1
        if C:
            loft([(x, edge(x) - .05, -.36) for x in xs], .42, M["ground2"], seg=16)
        if B:
            for q in range(90):
                x = rnd.uniform(-34, 38)
                yy = edge(x) - 0.06
                z0 = -0.25 if q % 3 else -rnd.uniform(1.5, 5)
                loft([(x, yy, z0), (x + rnd.uniform(-.15, .15), yy, z0 - rnd.uniform(.5, 2.4))], [0.055, 0.008], M["black"], seg=6)
    extrude([(-70, -30), (70, -30), (70, 30), (-70, 30)], -8.6, -8.2, M["bed"])
    for _ in range(60):
        x, y = rnd.uniform(-26, 24), rnd.uniform(-2, 11)
        r = rnd.uniform(0.25, 0.9)
        superell((x, y, -8.1), (r, r * .8, r * .55), M["rock"], e=pal(0.7, 1, 1), nu=12, nv=8, lump=pal(.5, .2, 0))
    # Strasse nach der Bruecke
    vs, fs = [], []
    ss = [S_BRIDGE - 0.6 + i * 0.7 for i in range(56)]
    for s in ss:
        for off in (-HALF * .92, HALF * .92):
            vs.append(at(s, off, 0.02)[0])
    fs = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(ss) - 1)]
    obj("road", vs, fs, M["road"])
    for i in range(4, 40, 4):
        p, h = at(S_BRIDGE + i, 0, 0.05)
        block(p, (0.16, 1.3, 0.04), M["post"], rot=(0, 0, -h), puff=.6)


def hill(x, y, rx, ry, hgt, m1, m2):
    if A:
        n = int(hgt / 0.55) + 1
        for i in range(n):
            f = math.sqrt(max(0.04, 1 - (i / n) ** 1.6))
            o = []
            for k in range(48):
                a = 2 * math.pi * k / 48
                q = f * (1 + 0.16 * noise.noise(Vector((math.cos(a) * 1.7, math.sin(a) * 1.7, x + i * 0.12))))
                o.append((x + rx * q * math.cos(a), y + ry * q * math.sin(a)))
            extrude(o, i * 0.55, (i + 1) * 0.55 - 0.02, m1, M["cliff"] if i % 2 else M["cliff2"])
    else:
        superell((x, y, 0), (rx, ry, hgt), m1, e=1, nu=40, nv=22)
        if C:
            loft([(x + rx * 1.004 * math.cos(a), y, hgt * 1.004 * math.sin(a)) for a in [math.pi * k / 30 for k in range(31)]], 0.07, m2, seg=8)


def tree(x, y, z, s):
    if A:   # Flaschenbuerste auf Zahnstocher
        loft([(x, y, z), (x, y, z + 0.8 * s)], 0.05 * s, M["trunk"], seg=8)
        vs, fs = [], []
        for i in range(900):
            t = i / 900
            a = i * 2.399
            rr = (1.05 - t) * 1.05 * s * rnd.uniform(.8, 1.1)
            c = Vector((x, y, z + (0.6 + 2.1 * t) * s))
            tip = c + Vector((math.cos(a) * rr, math.sin(a) * rr, -0.10 * s))
            side = Vector((-math.sin(a), math.cos(a), 0)) * 0.075 * s
            k = len(vs)
            vs += [c + side, c - side, tip]
            fs.append((k, k + 1, k + 2))
        obj("tree", vs, fs, M["tree"], smooth=False)
    elif B:
        loft([(x, y, z), (x + .15 * s, y, z + .7 * s), (x - .05 * s, y, z + 1.5 * s)], 0.09 * s, M["trunk"], seg=8)
        superell((x, y, z + 2.1 * s), (0.85 * s, .8 * s, 1.0 * s), M["tree"])
    else:
        loft([(x, y, z), (x, y, z + .8 * s)], 0.16 * s, M["trunk"], seg=12)
        for i, r in enumerate((0.8, 0.62, 0.42)):
            superell((x, y, z + (1.0 + i * 0.72) * s), (r * s, r * s, 0.46 * s), M["tree"], e=.85)


BX, BY, BZ = -11.0, 34.0, 3.3


def bank():
    hill(BX + .5, BY + 1, 13, 8.5, BZ + (0.15 if A else 0.35), M["ground2"], M["ground"])
    bl = lambda c, s, m, **k: block((BX + c[0], BY + c[1], BZ + c[2]), s, m, **k)
    bl((0, 0.8, 1.9), (6.4, 3.4, 3.6), M["bank"], puff=.3)
    bl((0, -0.6, 0.18), (7.4, 2.2, 0.36), M["bank2"], puff=.4)
    for i, x in enumerate((-2.7, -1.45, 1.45, 2.7)):
        if B:
            loft([(BX + x + .10 * math.sin(q * .6), BY - 1.3, BZ + .3 + .3 * q) for q in range(11)], [.26 + .24 * math.sin(math.pi * q / 10) for q in range(11)], M["bank"], seg=16)
        elif C:
            for q in range(4):
                superell((BX + x, BY - 1.3, BZ + .65 + q * .78), (.42, .42, .44), M["bank"], e=.8)
        else:
            loft([(BX + x + rnd.uniform(-.05, .05), BY - 1.3, BZ + .3), (BX + x + rnd.uniform(-.1, .1), BY - 1.3, BZ + 3.4)], .27, M["bank"], seg=14)
    bl((0, -0.6, 3.62), (7.3, 2.4, 0.42), M["bank2"], puff=.4)
    t = [(-3.7, 0), (3.7, 0), (0.1, 1.6)]
    vs = [(BX + x, BY - 1.75, BZ + 3.8 + z) for x, z in t] + [(BX + x, BY + .8, BZ + 3.8 + z) for x, z in t]
    if C:
        superell((BX, BY - .4, BZ + 4.05), (3.6, 1.2, 1.35), M["bank"], e=.9)
    else:
        o = obj("giebel", vs, [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], M["bank"], smooth=False)
    # offenes Tresortor, Zeichen: Muenze
    superell((BX, BY - 1.02, BZ + 1.6), (1.05, .12, 1.15), M["black"], e=1)
    superell((BX - 1.55, BY - 1.9, BZ + 1.5), (.18, .8, 1.0), M["steel"], e=.9, rot=Euler((0, 0, .5)))
    superell((BX, BY - 1.86, BZ + 4.35), (.44, .1, .44), M["gold"])
    # Rinne
    pts = [(BX, BY - 1.6, BZ + .75), (BX - .3, BY - 4, BZ + .15), (BX - 5.5, BY - 7.0, BZ - .9), (BX + 2.4, BY - 10.5, BZ - 2.0), (BX - 4.6, BY - 14, BZ - 3.3)]
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b)
        d = b - a
        yaw, pit = -math.atan2(d.x, d.y), math.atan2(d.z, math.hypot(d.x, d.y))
        n = d.cross(Vector((0, 0, 1))).normalized()
        block((a + b) / 2, (.95, d.length + .5, .1), M["plank"], rot=(pit, 0, yaw), puff=.5)
        for q in (-1, 1):
            block((a + b) / 2 + n * q * .5 + Vector((0, 0, .2)), (.1, d.length + .4, .42), M["rail"], rot=(pit, 0, yaw), puff=.5)
        for t in (.12, .5, .88):
            q = a + d * t
            loft([q, (q.x, q.y, -.1)], pal(.07, .09, .14), M["rail"], seg=8)
        for _ in range(int(d.length * 5)):
            q = a + d * rnd.random() + n * rnd.uniform(-.3, .3) + Vector((0, 0, .15))
            coin(q, 1.35)


# ---------------------------------------------------------------- Muenzen
def coin_mesh():
    prof = [(0, .022), (.112, .022), (.12, .036), (.155, .036), (.165, .026), (.165, -.026), (.155, -.036), (.12, -.036), (.112, -.022), (0, -.022)]
    seg = 22
    vs, fs = [], []
    for r, z in prof:
        for i in range(seg):
            a = 2 * math.pi * i / seg
            vs.append((r * math.cos(a), r * math.sin(a), z))
    for k in range(len(prof) - 1):
        for i in range(seg):
            j = (i + 1) % seg
            fs.append((k * seg + i, (k + 1) * seg + i, (k + 1) * seg + j, k * seg + j))
    o = obj("coin", vs, fs, M["gold"], smooth=not B)
    me = o.data
    bpy.data.objects.remove(o)
    return me


COIN = coin_mesh()


def coin(p, s=1.0, rot=None, parent=None):
    o = bpy.data.objects.new("coin", COIN)
    o.location = p
    o.scale = (s, s, s)
    o.rotation_euler = rot or (rnd.uniform(0, 6.3), rnd.uniform(0, 6.3), rnd.uniform(0, 6.3))
    o.parent = parent
    o.pass_index = 30001
    col.objects.link(o)
    return o


# ---------------------------------------------------------------- Pickup
YAW = -0.17
ROLL = pal(-0.15, -0.21, -0.17)
PITCH = pal(0.075, 0.10, 0.09)


def heap(x, y):
    t = max(0.0, min(1.0, (0.42 - x) / 1.15))
    h = 1.32 * t * t * (3 - 2 * t)
    if x < -0.72:
        h -= (-0.72 - x) * 0.55
    h *= 1 - 0.22 * ((y + 1.35) / 1.25) ** 2
    # Boeschung zu Heckklappe, Bordwand und Kabine
    h = min(h, .40 + (y + 2.6) * 2.1, .60 + (x + 1.2) * 2.4, .75 + (-.12 - y) * 2.4)
    return h + 0.05 * noise.noise(Vector((x * 4, y * 4, 1)))


def truck():
    base = empty((0.15, 0, 0), (0, 0, YAW))
    piv = empty((0, 0, 0.55), (PITCH, ROLL, 0), base)
    body = empty((0, 0, -0.55), (0, 0, 0), piv)
    k = dict(parent=body)
    # Pritsche
    block((0, -1.35, .82), (2.3, 2.6, .12), M["bedfloor"], **k)
    bulge = pal(.03, .10, .16)   # das Gold drueckt die linke Bordwand nach aussen
    loft([(-1.16, -2.62, 1.10), (-1.16 - bulge, -1.95, 1.10), (-1.16 - bulge * 1.5, -1.35, 1.10), (-1.16 - bulge, -.75, 1.10), (-1.16, -.1, 1.10)],
         .29, M["truck"], seg=16, flat=(pal(.2, .24, .46), 1), **k)
    if C:
        superell((1.16, -1.35, 1.1), (.13, 1.32, .29), M["truck"], e=.4, **k)
    else:
        block((1.16, -1.35, 1.1), (.1, 2.6, .56), M["truck"], **k)
    block((0, -2.66, 1.08), (2.36, .12, .58), M["truck"], **k)
    block((0, -2.735, 1.08), (1.7, .06, .3), M["truck2"], puff=.4, **k)
    block((0, -.05, 1.15), (2.3, .1, .66), M["truck"], **k)
    block((0, -2.8, .66), (1.72, .18, .17), M["steel"], puff=.5, **k)
    for q in (-1, 1):
        superell((q * 1.03, -2.75, 1.05), (.1, .06, .17), M["red"], e=.7, **k)
        superell((q * 1.12, -1.75, .84), (.24, .62, .24), M["truck"], e=.7, **k)
        superell((q * 1.02, 1.95, .86), (.24, .62, .3), M["truck"], e=.7, **k)
    if C:   # Rost als Flickzeug
        for q, z, s in ((.62, 1.13, .2), (-.45, 1.2, .15)):
            superell((q, -2.79, z), (s, .03, s * .8), M["patch"], e=.75, **k)
        superell((-.1, .3, 2.56), (.3, .2, .03), M["patch"], e=.75, **k)
    # Kabine
    block((0, .72, 1.12), (2.2, 1.5, .84), M["truck"], **k)
    block((0, .72, 2.52), (2.06, 1.45, .16), M["truck"], bevel=.06, **k)
    for q in (-1, 1):
        for y in (.07, 1.35):
            block((q * .95, y, 2.0), (.13, .13, 1.0), M["truck"], puff=.55, **k)
    block((0, 2.1, 1.16), (2.0, 1.35, .66), M["truck"], **k)
    block((0, 1.42, 1.62), (1.9, .2, .16), M["dark"], **k)
    # Haltegriff
    hx, hy = -1.2, .02
    loft([(-.98, hy, 2.55), (-.98, hy, 3.00), (hx, hy, 3.00), (hx, hy, 2.46), (-.98, hy, 2.46)], .045, M["steel"], seg=10, **k)
    # Fahrer, vollkommen ruhig
    d = Vector((-.32, .72, 1.55))
    loft([d + Vector((0, 0, z)) for z in (0, .15, .3, .42, .5)], [.33, .36, .34, .27, .16], M["stripe"], seg=18, mats=[M["stripe"], M["stripe2"]], ringmat=[0, 1, 0, 1], **k)
    superell(d + Vector((0, 0, .62)), (.29, .27, .25), M["fur"], **k)
    for q in (-1, 1):
        superell(d + Vector((q * .25, -.02, .74)), (.085, .06, .09), M["fur"], **k)
    superell(d + Vector((0, 0, .80)), (.25, .27, .15), M["hat"], **k)
    superell(d + Vector((0, .02, .765)), (.31, .35, .03), M["hat"], **k)
    # Tasse mit Tee in der rechten Pfote
    loft([d + Vector((.3, .02, .3)), d + Vector((.55, -.05, .22)), d + Vector((.74, -.1, .42))], [.09, .085, .07], M["stripe2"], seg=10, **k)
    superell(d + Vector((.76, -.1, .47)), (.085, .08, .08), M["glove"], **k)
    loft([d + Vector((.80, -.16, .46)), d + Vector((.80, -.16, .64))], [.075, .10], M["white"], seg=14, **k)
    # Gold auf der Pritsche
    nx, ny = 34, 30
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
    while n < 620:
        x, y = rnd.uniform(-1.18, .5), rnd.uniform(-2.52, -.16)
        h = heap(x, y)
        if h < .02:
            continue
        gx = (heap(x + .05, y) - heap(x - .05, y)) / .1
        gy = (heap(x, y + .05) - heap(x, y - .05)) / .1
        coin((x, y, .88 + h + rnd.uniform(-.03, .05)), rnd.uniform(.92, 1.08),
             (math.atan(gy) + rnd.gauss(0, .3), -math.atan(gx) + rnd.gauss(0, .3), rnd.uniform(0, 6)), body)
        n += 1
    # Geldsack mit absurd breitem Gurt
    c = Vector((.74, -1.25, .88))
    loft([c + Vector((0, 0, z)) for z in (0, .1, .3, .5, .64, .72, .82, .9)], [.2, .33, .37, .29, .13, .1, .17, .14], M["sack"], seg=18, **k)
    loft([c + Vector((0, 0, .69)), c + Vector((0, 0, .75))], .125, M["belt"], seg=14, **k)
    strap = [(1.12, 1.38), (1.02, 1.36), (.98, 1.28), (.74, 1.30), (.44, 1.24), (.36, 1.02), (.33, .9)]
    loft([(x, -1.42, z) for x, z in strap], .20, M["belt"], seg=12, flat=(1, .16), **k)
    block((.72, -1.62, 1.26), (.34, .10, .26), M["steel"], rot=(.5, 0, 0), puff=.4, **k)
    block((.72, -1.68, 1.28), (.15, .06, .10), M["red"], rot=(.5, 0, 0), puff=.5, **k)
    # Raeder bleiben auf der Strasse
    for x in (-1.16, 1.16):
        for y in (-1.95, 1.95):
            rr = .5
            if A:
                loft([(x - .15, y, rr), (x + .15, y, rr)], rr, M["tire"], seg=26, parent=base)
            else:
                pts = [(x, y + (rr - .19) * math.cos(a), rr + (rr - .19) * math.sin(a)) for a in [2 * math.pi * i / 28 for i in range(28)]]
                loft(pts, .2, M["tire"], seg=14, parent=base, closed=True, ref=(1, 0, 0))
            superell((x, y, rr), (.17, .22, .22), M["hub"], parent=base)
    bpy.context.view_layer.update()
    return base, body, body.matrix_world @ Vector((hx, hy, 2.74))


# ---------------------------------------------------------------- Biber am Haltegriff
def beaver(H0):
    L = Vector((-1, -.16, pal(.10, .08, .13))).normalized()
    U = (Vector((0, 0, 1)) - L * L.z).normalized()
    F = U.cross(L).normalized()
    if F.y > 0:
        F = -F
    s = pal(.93, .90, .93)
    st = pal(1.0, 1.42, 1.0)     # B: gezogen wie Kaugummi
    wave = pal(.05, .17, .06)

    def Q(l, f, u):
        ll = l if l < .8 else .8 + (l - .8) * st
        uu = u + (wave * math.sin((ll - .8) * 2.6) if ll > .8 else 0)
        return H0 + (L * ll + F * f + U * uu) * s

    rot = Matrix((L, F, U)).transposed()
    ell = lambda c, r, m, e=1.0, **k: superell(Q(*c), [x * s for x in r], m, e=e, rot=rot, lump=pal(.10, 0, 0), **k)
    # Schneidezaehne am Griff
    for f in (-.085, .085):
        ell((.015, f, .03), (.075, .078, .20), M["white"], .55)
    ell((.09, 0, -.17), (.09, .10, .06), M["white"], .6)
    ell((.26, 0, .06), (.23, .28, .20), M["furl"])
    ell((.24, 0, -.15), (.18, .22, .10), M["furl"])
    ell((.10, 0, .235), (.10, .13, .075), M["black"])
    ell((.62, 0, .08), pal((.43, .40, .40), (.40, .38, .42), (.46, .46, .44)), M["fur"])
    ck = pal(.20, .19, .30)
    for f in (-1, 1):
        ell((.44, f * .30, -.04), (ck, ck * .8, ck * .85), M["furl"] if C else M["fur"])
    # Augen: aufgerissen, Pupillen auf den Abgrund
    er = pal(.165, .20, .175)
    for i, (l, f, u) in enumerate(((.42, .26, .36), (.47, -.12, .44))):
        ell((l, f, u), (er, er, er * pal(1, 1.3, 1)), M["white"])
        d = (F * .80 + U * -.40 + L * .28).normalized()
        c = Q(l, f, u) + d * er * s * .88
        superell(c, [er * s * pal((.34, .48)[i], .46, .38)] * 3, M["black"])
    for f in (-.24, .22):
        ell((.86, f, .40), (.10, .06, .12), M["fur"])
    # Rumpf
    ls = [.78, .92, 1.06, 1.20, 1.34, 1.48, 1.62, 1.76, 1.90, 2.04, 2.16, 2.26]
    rs = pal([.30, .34, .39, .45, .50, .54, .56, .55, .50, .41, .28, .10],
             [.26, .24, .23, .23, .25, .29, .35, .40, .40, .34, .24, .08],
             [.24, .38, .46, .50, .53, .55, .56, .55, .50, .42, .28, .10])
    if C:
        ell((1.12, 0, 0), (.36, .46, .46), M["stripe2"], .85)
        ell((1.74, 0, 0), (.50, .56, .56), M["fur"], .9)
        loft([Q(1.42, .47 * math.cos(a), .47 * math.sin(a)) for a in [2 * math.pi * i / 24 for i in range(24)]], .035, M["furl"], seg=8, closed=True)
        loft([Q(1.70, .52, .22), Q(1.70, .66, .28)], [.09, .06], M["white"], seg=12)     # Ventil
        ell((1.95, .47, -.16), (.17, .05, .14), M["patch"], .75)
    else:
        loft([Q(l, 0, 0) for l in ls], [r * s for r in rs], M["fur"], seg=26, ref=U,
             mats=[M["stripe"], M["stripe2"], M["fur"]], ringmat=[1, 0, 1, 0, 1, 0, 2, 2, 2, 2, 2])
    # Glieder
    limb = lambda pts, r, m: loft([Q(*p) for p in pts], [x * s for x in r], m, seg=12)
    ar = pal([.13, .12, .10], [.075, .065, .06], [.16, .17, .12])
    for sg in (1, -1):
        up = sg > 0
        limb([(1.0, .22, sg * .22), (.92, .40, sg * .50), (.72 if up else 1.22, .48, sg * .74)], ar, M["stripe2"] if not C else M["fur"])
        hx = .68 if up else 1.30
        ell((hx, .50, sg * .84), pal((.13, .10, .13), (.16, .12, .16), (.17, .14, .17)), M["glove"])
        for q in range(4):
            a = (q - 1.5) * .55 + (0 if up else math.pi)
            ell((hx - math.sin(a) * .17 * (1 if up else -1), .50, sg * .84 + math.cos(a) * .17), (.045, .045, .075), M["glove"])
        limb([(2.02, .22, sg * .26), (2.18, .36, sg * .50), (2.30, .40, sg * .74)], ar, M["fur"])
        ell((2.38, .42, sg * .86), (.24, .13, .11), M["tail"])
        for q in range(3):
            ell((2.56, .42, sg * .86 + (q - 1) * .09), (.10, .06, .045), M["tail"])
    # Schwanz: flache Kelle zur Kamera, Waffelmuster
    ell((2.86, .02, .10), (.68, pal(.075, .06, .15), .40), M["tail"], pal(.9, .95, .85))
    ny = pal(.10, .075, .17)
    for k in range(-4, 5):
        for q in (-1, 1):
            pts = []
            for t in range(9):
                u = -.40 + .8 * t / 8
                l = k * .17 + q * u * .8
                if (l / .64) ** 2 + (u / .37) ** 2 < .9:
                    bulge = math.sqrt(max(0, 1 - (l / .68) ** 2 - (u / .4) ** 2))
                    pts.append(Q(2.86 + l, .02 + ny * (.25 + .75 * bulge), .10 + u))
            if len(pts) > 1:
                loft(pts, pal(.013, .022, .016) * s, M["tailline"], seg=6)
    # Helm fliegt hinterher
    hat = Q(1.15, .1, 1.02)
    superell(hat, (.21, .21, .16), M["hat"], rot=Euler((.4, -.6, 0)))
    superell(hat - Euler((.4, -.6, 0)).to_matrix() @ Vector((0, 0, .03)), (.28, .28, .03), M["hat"], rot=Euler((.4, -.6, 0)))


def spill(body):
    for _ in range(250):
        t = 1.12 * rnd.random() ** .85
        p0 = body.matrix_world @ Vector((-1.22, rnd.gauss(-1.75, .30), 1.58))
        v = Vector((-rnd.gauss(1.75, .32), rnd.gauss(-.25, .3), rnd.gauss(.75, .35)))
        q = p0 + v * t + Vector((0, 0, -4.6 * t * t))
        if q.x > -HALF - .1 and q.z < .05:
            continue
        coin(q, rnd.uniform(.95, 1.1))
    for _ in range(26):   # Spur auf den Brettern
        x, y = rnd.uniform(-2.6, -1.45), rnd.uniform(-4.4, .6)
        coin((x, y, .05), 1, (rnd.gauss(0, .08), rnd.gauss(0, .08), 0))


def clouds():
    for x, y, z, q in ((9, 62, 10.4, 1.0), (-1.5, 66, 11.2, .75), (27, 60, 11.6, 1.15)):
        for k, (dx, dz, rr) in enumerate(((-2.0, 0, 1.0), (-.7, .55, 1.35), (.9, .3, 1.25), (2.2, -.05, .9))):
            superell((x + dx * q, y, z + dz * q), (rr * q * 1.15, rr * q * .7, rr * q * .85), M["dust"], nu=30, nv=20, lump=pal(.55, 0, 0))
        if A:   # Watte an Faeden
            for dx in (-1.2, 1.2):
                loft([(x + dx * q, y, z), (x + dx * q, y, z + 14)], .035, M["white"], seg=5)


def dust():
    for x0, n in ((-1.2, 6), (1.35, 9)):
        for i in range(n):
            t = i / n
            r = pal(.12, .14, .13) + .24 * t
            p = (x0 + rnd.uniform(-.18, .18), -2.2 - 1.7 * t + rnd.uniform(-.1, .1), r * .8 + .12 * t)
            superell(p, (r, r, r * .85), M["dust"], nu=18, nv=12, lump=pal(.7, .15, 0))


# ---------------------------------------------------------------- Aufbau
if D:
    import os
    ROLL, PITCH = -.185, .105
    exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stil_d.py")).read(), "stil_d.py", "exec"))
land()
bridge()
hill(17, 52, 16, 10, 6.0, M["ground2"], M["ground"])
hill(-34, 50, 15, 10, 5.0, M["ground"], M["ground2"])
hill(38, 44, 13, 9, 7.5, M["ground"], M["ground2"])
bank()
for x, y, s in ((-22, 21, 1.1), (-19.5, 17.5, .9), (-25, 25, 1.3), (-3.2, 24, 1.0), (-.8, 28, 1.2), (3, 31, 1.3), (1.6, 23.5, .85), (19, 21, 1.2), (22, 25, 1.4),
                (17.5, 17.2, .9), (25, 21, 1.2), (6.5, 34, 1.3), (25, 34, 1.5), (-29, 22, 1.2), (12, 13.6, .8), (29, 28, 1.5)):
    tree(x, y, 0, s)
base, body, handle = truck()
beaver(handle)
spill(body)
dust()
clouds()

# ---------------------------------------------------------------- Kamera und Licht: Kamera fuer alle Stile identisch
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
col.objects.link(cam)
cam.location = (-1.05, -11.7, 4.95)
look = Vector((0.30, 4.0, 1.86)) - cam.location
cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
cam.data.angle = math.radians(60)
scene.camera = cam


def sun(rot, strength, color, angle):
    d = bpy.data.lights.new("sun", "SUN")
    d.energy, d.color, d.angle = strength, color, angle
    o = bpy.data.objects.new("sun", d)
    o.rotation_euler = rot
    col.objects.link(o)


def sky(top, hor, strength, camtop=None, camhor=None):
    w = bpy.data.worlds.new("w")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    n, l = nt.nodes, nt.links
    bg = n["Background"]
    bg.inputs["Strength"].default_value = strength
    t = n.new("ShaderNodeTexCoord")
    sx = n.new("ShaderNodeSeparateXYZ")
    r = n.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.0, 0.35
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = srgb(hor), srgb(top)
    l.new(t.outputs["Generated"], sx.inputs[0])
    l.new(sx.outputs["Z"], r.inputs["Fac"])
    l.new(r.outputs["Color"], bg.inputs["Color"])


if D:
    light()
elif A:
    sky("#33505C", "#7FA3A3", 0.42)
    sun((math.radians(52), math.radians(24), math.radians(28)), 5.2, (1.0, .80, .58), .03)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 12.2
    cam.data.dof.aperture_fstop = 0.8
elif B:
    sky("#FFFFFF", "#FFFFFF", 0.35)
    sun((math.radians(48), math.radians(18), math.radians(24)), 3.0, (1, 1, 1), .001)
else:
    for loc, rot, size, e in (((5, -9, 9), (38, 14, 20), 6, 700), ((-9, -4, 8), (35, -50, 0), 4, 300)):
        d = bpy.data.lights.new("softbox", "AREA")
        d.energy, d.size = e, size
        o = bpy.data.objects.new("softbox", d)
        o.location, o.rotation_euler = loc, tuple(math.radians(q) for q in rot)
        col.objects.link(o)
    sky("#3FA2F0", "#EAF4FF", 1.0)
    sun((math.radians(42), math.radians(26), math.radians(30)), 3.2, (1.0, .96, .90), .12)

r = scene.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
scene.cycles.device = "CPU"
r.threads_mode, r.threads = "FIXED", 2
scene.cycles.samples = SPP
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.03
scene.cycles.max_bounces = 5
scene.cycles.use_denoising = not B
scene.view_settings.view_transform = "Standard" if B or C else "AgX"
if A:
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.55
if D:
    scene.view_settings.look = "AgX - High Contrast"
    scene.view_settings.exposure = -0.30
if B:
    vl = bpy.context.view_layer
    vl.use_pass_z = vl.use_pass_normal = vl.use_pass_diffuse_color = vl.use_pass_object_index = True
    r.image_settings.media_type = "MULTI_LAYER_IMAGE"
    r.image_settings.file_format = "OPEN_EXR_MULTILAYER"
    r.image_settings.color_depth = "32"
else:
    r.image_settings.file_format = "PNG"
r.filepath = OUT
bpy.ops.render.render(write_still=True)
print("fertig", OUT)
