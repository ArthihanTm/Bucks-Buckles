"""Formenbaukasten für Bucks & Buckles. Alle Modelle entstehen hier aus eigenen Formeln.

Weiche Grundkörper, verschmolzene Haut, eingebackene Umgebungsverdeckung und ein kleines
Binärformat (.bbm), das src/render/models.ts liest. Achsen: x rechts, y vorwärts, z hoch.
"""
import json, math, random, struct, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector, noise
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
MATS = list(json.loads((ROOT / "src/render/materials.json").read_text()))
IDX = {n: i for i, n in enumerate(MATS)}
bpy.ops.wm.read_factory_settings(use_empty=True)
col = bpy.context.scene.collection
rnd = random.Random(11)
CUR = []


def sp(v, e):
    return math.copysign(abs(v) ** e, v)


def raw(vs, fs, m, tag=""):
    me = bpy.data.meshes.new("m")
    me.from_pydata([tuple(v) for v in vs], [], fs)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    o = bpy.data.objects.new("o", me)
    o["mat"], o["tag"] = m, tag
    col.objects.link(o)
    CUR.append(o)
    return o


def _seg(r, nu, nv):
    q = max(r)
    if nu is None:
        nu = 10 if q < .05 else 14 if q < .12 else 20 if q < .4 else 26
    return nu, nv or max(6, int(nu * .6))


def ell(c, r, m, e=1.0, e2=None, rot=None, nu=None, nv=None, lump=0.0, tag=""):
    nu, nv = _seg(r, nu, nv)
    if e < .6 and nu < 24:
        nu, nv = 24, 14
    e2 = e if e2 is None else e2
    R = Euler(rot).to_matrix() if rot is not None and not isinstance(rot, Matrix) else rot
    c = Vector(c)
    vs, fs = [], []
    for j in range(nv + 1):
        ph = -math.pi / 2 + math.pi * j / nv
        for i in range(nu):
            th = 2 * math.pi * (i + .5) / nu
            v = Vector((r[0] * sp(math.cos(ph), e2) * sp(math.cos(th), e), r[1] * sp(math.cos(ph), e2) * sp(math.sin(th), e), r[2] * sp(math.sin(ph), e2)))
            if lump:
                v *= 1 + lump * noise.noise((v + c) * 2.3)
            vs.append((R @ v if R else v) + c)
    for j in range(nv):
        for i in range(nu):
            a, b = j * nu + i, j * nu + (i + 1) % nu
            fs.append((a, b, b + nu, a + nu))
    return raw(vs, fs, m, tag)


def box(c, s, m, rot=None, r=.35, tag="", seg=None):
    """Quader mit satter, gleichmässiger Rundung. s sind volle Kantenlängen."""
    h = [x / 2 for x in s]
    b = min(r * min(h), min(h) * .98) if r < 1 else min(r, min(h))
    R = Euler(rot).to_matrix() if rot is not None else None
    n = seg or (3 if sorted(s)[1] > .55 else 2)
    pts = [math.sin(math.pi / 2 * i / n) for i in range(-n, 1)], [math.sin(math.pi / 2 * i / n) for i in range(0, n + 1)]
    g = [-1.0 + (p + 1) * 0 for p in ()]
    ax = []
    for k in range(3):
        ax.append([(-1, math.pi / 2 * i / n) for i in range(n, -1, -1)] + [(1, math.pi / 2 * i / n) for i in range(0, n + 1)])
    vs, fs, ids = [], [], {}

    def vert(k, sgn, u, v):
        a, a2 = (k + 1) % 3, (k + 2) % 3
        d = [0, 0, 0]
        su, tu = u
        sv, tv = v
        # Würfelgitter auf Kugel abbilden, damit Kanten rund werden
        d[k] = sgn
        d[a] = su * math.tan(tu / 2) if tu else 0
        d[a2] = sv * math.tan(tv / 2) if tv else 0
        w = Vector(d).normalized()
        c0 = [0, 0, 0]
        c0[k], c0[a], c0[a2] = sgn * (h[k] - b), su * (h[a] - b), sv * (h[a2] - b)
        p = Vector(c0) + w * b
        key = (round(p.x, 5), round(p.y, 5), round(p.z, 5))
        if key not in ids:
            ids[key] = len(vs)
            vs.append(p)
        return ids[key]

    for k in range(3):
        for sgn in (-1, 1):
            U, V = ax[(k + 1) % 3], ax[(k + 2) % 3]
            for i in range(len(U) - 1):
                for j in range(len(V) - 1):
                    q = [vert(k, sgn, U[i], V[j]), vert(k, sgn, U[i + 1], V[j]), vert(k, sgn, U[i + 1], V[j + 1]), vert(k, sgn, U[i], V[j + 1])]
                    if sgn < 0:
                        q.reverse()
                    if len(set(q)) >= 3:
                        fs.append(tuple(dict.fromkeys(q)))
    c = Vector(c)
    return raw([(R @ v if R else v) + c for v in vs], fs, m, tag)


def loft(pts, rad, m, seg=14, flat=(1, 1), ref=None, closed=False, tag="", caps=True):
    pts = [Vector(p) for p in pts]
    n = len(pts)
    rad = list(rad) if hasattr(rad, "__len__") else [rad] * n
    ref = Vector(ref or (0, 0, 1))
    vs, fs = [], []
    for k, p in enumerate(pts):
        t = (pts[(k + 1) % n] - pts[k - 1]) if closed else (pts[min(k + 1, n - 1)] - pts[max(k - 1, 0)])
        t.normalize()
        u = t.orthogonal().normalized() if abs(t.dot(ref)) > .98 else (ref - t * t.dot(ref)).normalized()
        if abs(t.dot(ref)) > .98:
            u = Vector((1, 0, 0)) - t * t.x
            u.normalize()
        w = t.cross(u)
        for i in range(seg):
            a = 2 * math.pi * i / seg
            vs.append(p + (w * math.cos(a) * flat[0] + u * math.sin(a) * flat[1]) * rad[k])
    for k in range(n if closed else n - 1):
        k2 = (k + 1) % n
        for i in range(seg):
            j = (i + 1) % seg
            fs.append((k * seg + i, k * seg + j, k2 * seg + j, k2 * seg + i))
    if caps and not closed:
        for k, s in ((0, -1), (n - 1, 1)):
            t = (pts[1] - pts[0]).normalized() if k == 0 else (pts[-1] - pts[-2]).normalized()
            q = len(vs)
            for f, d in ((.72, .5), (.3, .62)):
                vs += [pts[k] + (vs[k * seg + i] - pts[k]) * f + t * s * rad[k] * d * .35 * min(flat) for i in range(seg)]
            vs.append(pts[k] + t * s * rad[k] * .23 * min(flat))
            r0 = [k * seg + i for i in range(seg)]
            for a, bb in ((r0, [q + i for i in range(seg)]), ([q + i for i in range(seg)], [q + seg + i for i in range(seg)])):
                for i in range(seg):
                    j = (i + 1) % seg
                    f = (a[i], a[j], bb[j], bb[i])
                    fs.append(f if s > 0 else f[::-1])
            for i in range(seg):
                f = (q + seg + i, q + seg + (i + 1) % seg, len(vs) - 1)
                fs.append(f if s > 0 else f[::-1])
    return raw(vs, [f[::-1] for f in fs], m, tag)


_font = None


def text(t, c, size, m="ink", depth=.03, back=False, rot=0.0, side=0):
    """Schildermalerei: Buchstaben aus der Titelschrift, lesbar von vorn (Blick nach +y), oder mit back von hinten."""
    global _font
    if _font is None:
        import tempfile
        from fontTools.ttLib import TTFont   # pip install fonttools brotli
        f = TTFont(ROOT / "public/fonts/chango.woff2")
        f.flavor = None
        q = Path(tempfile.mkdtemp()) / "chango.ttf"
        f.save(q)
        _font = bpy.data.fonts.load(str(q))
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.font, cu.size, cu.align_x, cu.align_y, cu.extrude, cu.resolution_u = t, _font, size, "CENTER", "CENTER", depth / 2, 2
    o = bpy.data.objects.new("t", cu)
    col.objects.link(o)
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    k = -1 if back else 1
    cs, sn = math.cos(rot), math.sin(rot)
    if side:   # auf der Seitenwand: 1 rechts, -1 links, lesbar von aussen
        vs = [(c[0] + side * v.co.z, c[1] + side * (v.co.x * cs - v.co.y * sn), c[2] + v.co.x * sn + v.co.y * cs) for v in me.vertices]
    else:
        vs = [(c[0] + k * (v.co.x * cs - v.co.y * sn), c[1] - k * v.co.z, c[2] + v.co.x * sn + v.co.y * cs) for v in me.vertices]
    fs = [tuple(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(o)
    r = raw(vs, fs, m)
    r.data.polygons.foreach_set("use_smooth", [False] * len(r.data.polygons))
    return r


def ring(c, R, r, m, axis=(0, 1, 0), seg=28, seg2=10, tag="", rot=None):
    q = Vector((0, 0, 1)).rotation_difference(Vector(axis))
    return loft([Vector(c) + q @ Vector((R * math.cos(a), R * math.sin(a), 0)) for a in [6.2832 * i / seg for i in range(seg)]], r, m, seg=seg2, closed=True, ref=axis, tag=tag)


def merge(objs, m, voxel=.03, smooth=6, tris=None, tag=""):
    vs, fs = [], []
    for o in objs:
        k = len(vs)
        vs += [v.co.copy() for v in o.data.vertices]
        fs += [tuple(k + i for i in p.vertices) for p in o.data.polygons]
        CUR.remove(o)
        bpy.data.objects.remove(o)
    o = raw(vs, fs, m, tag)
    q = o.modifiers.new("r", "REMESH")
    q.mode, q.voxel_size, q.use_smooth_shade = "VOXEL", voxel, True
    s = o.modifiers.new("s", "SMOOTH")
    s.factor, s.iterations = .5, smooth
    if tris:
        o["tris"] = tris
    return o


def _eval(o):
    dg = bpy.context.evaluated_depsgraph_get()
    if o.get("tris"):
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        n = sum(len(p.vertices) - 2 for p in me.polygons)
        o.modifiers.clear()
        o.data = me
        if n > o["tris"]:
            d = o.modifiers.new("d", "DECIMATE")
            d.ratio = o["tris"] / n
        dg = bpy.context.evaluated_depsgraph_get()
    me = o.evaluated_get(dg).to_mesh()
    me.calc_loop_triangles()
    V = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", V)
    N = np.empty(len(me.vertices) * 3, np.float32)
    me.vertex_normals.foreach_get("vector", N)
    T = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", T)
    return V.reshape(-1, 3), N.reshape(-1, 3), T.reshape(-1, 3)


class Asset:
    def __init__(self, name):
        self.name, self.parts = name, []
        clear()

    def part(self, name="body", pivot=(0, 0, 0), parent=""):
        """Alles seit dem letzten Aufruf Gebaute wird zu einem beweglichen Teil."""
        V, N, T, Mi, G, k = [], [], [], [], [], 0
        for o in CUR:
            v, n, t = _eval(o)
            V.append(v), N.append(n), T.append(t + k)
            Mi.append(np.full(len(v), IDX[o["mat"]], np.uint8))
            G += [o["tag"]] * len(v)
            k += len(v)
        self.parts.append(dict(name=name, pivot=Vector(pivot), parent=parent, V=np.concatenate(V), N=np.concatenate(N), T=np.concatenate(T), M=np.concatenate(Mi), G=G))
        clear()
        return self


def clear():
    for o in list(CUR):
        bpy.data.objects.remove(o)
    CUR.clear()
    for me in list(bpy.data.meshes):
        if not me.users:
            bpy.data.meshes.remove(me)


_dirs = []
for _i in range(26):
    _z = (_i + .5) / 26
    _r, _a = math.sqrt(1 - _z), _i * 2.39996
    _dirs.append(Vector((_r * math.cos(_a), _r * math.sin(_a), math.sqrt(_z))))


def ao(asset, reach=None, ground=True, solo=()):
    V, T, k = [], [], 0
    for p in asset.parts:
        if p["name"] in solo:
            continue
        V.append(p["V"]), T.append(p["T"] + k)
        k += len(p["V"])
    allv = np.concatenate(V)
    size = float((allv.max(0) - allv.min(0)).max())
    reach = reach or max(.25, min(1.6, size * .35))
    z0 = float(allv[:, 2].min())
    tree = BVHTree.FromPolygons([tuple(v) for v in allv.tolist()], np.concatenate(T).tolist())
    for p in asset.parts:
        t = tree
        if p["name"] in solo:
            t = BVHTree.FromPolygons([tuple(v) for v in p["V"].tolist()], p["T"].tolist())
        out = np.empty(len(p["V"]), np.uint8)
        for i, (v, n) in enumerate(zip(p["V"].tolist(), p["N"].tolist())):
            v, n = Vector(v), Vector(n)
            if n.length < .5:
                out[i] = 200
                continue
            q = Vector((0, 0, 1)).rotation_difference(n)
            o, s = v + n * (.012 + reach * .006), 0.0
            for d in _dirs:
                w = q @ d
                h = t.ray_cast(o, w, reach)
                dd = h[3] if h[0] is not None else None
                if ground and w.z < -.05:
                    g = (z0 - o.z) / w.z
                    if 0 <= g < reach and (dd is None or g < dd):
                        dd = g
                if dd is not None:
                    s += 1 - .75 * dd / reach
            out[i] = int(255 * max(.22, 1 - .92 * s / len(_dirs)))
        p["A"] = out
    return asset


def write(path, assets, joints=None):
    head, blobs, off = {}, [], 0

    def push(a):
        nonlocal off
        b = a.tobytes()
        b += b"\0" * (-len(b) % 4)
        blobs.append(b)
        off += len(b)
        return off - len(b)

    tris = 0
    for a in assets:
        ps = []
        for p in a.parts:
            V = p["V"] - np.array(p["pivot"], np.float32)
            V = np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1).astype(np.float32)
            N = np.stack([p["N"][:, 0], p["N"][:, 2], -p["N"][:, 1], np.zeros(len(V))], 1)
            s = float(np.abs(V).max()) or 1.0
            q = np.zeros((len(V), 4), np.int16)
            q[:, :3] = np.round(V / s * 32767)
            am = np.stack([p["A"], p["M"]], 1).astype(np.uint8)
            pv = p["pivot"]
            e = dict(n=p["name"], p=[round(pv.x, 4), round(pv.z, 4), round(-pv.y, 4)], up=p["parent"], s=s, vc=len(V), ic=int(p["T"].size), pos=push(q), nor=push(np.round(N * 127).astype(np.int8)), am=push(am), idx=push(p["T"].astype(np.uint32 if len(V) > 65535 else np.uint16)), big=len(V) > 65535)
            if joints and a.name in joints:
                J, W = joints[a.name](p)
                e["j"], e["w"] = push(J.astype(np.uint8)), push(np.round(W * 255).astype(np.uint8))
            tris += p["T"].size // 3
            ps.append(e)
        head[a.name] = ps
    h = json.dumps(head, separators=(",", ":")).encode()
    h += b" " * (-len(h) % 4)
    Path(path).write_bytes(struct.pack("<I", len(h)) + h + b"".join(blobs))
    print(Path(path).name, len(assets), "Modelle", tris, "Dreiecke", Path(path).stat().st_size // 1024, "KB", flush=True)
