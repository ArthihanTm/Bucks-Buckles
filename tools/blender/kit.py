"""Formenbaukasten für Bucks & Buckles. Alle Modelle entstehen hier aus eigenen Formeln.

Zwei Wege führen zum Netz: `plastik()` knetet weiche Formen aus sdf.py, die übrigen Bauteile
(Bretter, Bleche, Drehteile, Rohre, Schrauben, Nähte) sind saubere Polygone mit gezielten Fasen.
Jeder Eckpunkt trägt Verdeckung, Material, Abrieb (Kante oder Vertiefung), einen Ton je Bauteil und
auf Wunsch eigene Koordinaten entlang der Faser, damit die Maserung jedem Brett folgt.
Ausgabe ist ein kleines Binärformat (.bbm), das src/render/models.ts liest.
Achsen: x rechts, y vorwärts, z hoch.
"""
import gzip, json, math, random, struct, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon
import sdf
from sdf import S, ring, kugel, ei, quader, kapsel, rohr, zyl, dreh, platte, eben, zug, alle, rausch, fbm, stufe

ROOT = Path(__file__).resolve().parents[2]
DEFS = json.loads((ROOT / "src/render/materials.json").read_text())
MATS = list(DEFS)
IDX = {n: i for i, n in enumerate(MATS)}
FASER = {n for n, d in DEFS.items() if d.get("kind") in ("holz", "metall", "band", "stroh")}
bpy.ops.wm.read_factory_settings(use_empty=True)
col = bpy.context.scene.collection
rnd = random.Random(11)
CUR = []
F = np.float32
DET = [1.0]   # Feinheit: 1 nah, darunter die Fernfassung aus derselben Quelle


def fern(bau, *a, det=.35, **k):
    """Modell zweimal bauen: nah und als `name_fern` mit weniger Teilungen, ohne Nähte und Schrauben"""
    o = []
    for d in (1.0, det):
        DET[0] = d
        rnd.seed(repr((getattr(bau, "__name__", ""), a, sorted(k.items(), key=str))))
        q = bau(*a, **k)
        o += q if isinstance(q, list) else [q]
    DET[0] = 1.0
    return o


def seg_(n, klein=5):
    return n if DET[0] >= 1 else max(klein, int(round(n * (.35 + .4 * DET[0]))))


# Ablage ------------------------------------------------------------------------------------------------
def teil(V, N, T, m, tag="", W=None, K=None, Q=None, B=None):
    """Fertiges Netz ablegen. W Abrieb 0…1 (.5 neutral), K Ton 0…1, Q Faserkoordinaten (quer, längs, dick), B Ankerpunkt für die Haut."""
    n = len(V)
    d = dict(V=np.asarray(V, F).reshape(-1, 3), N=np.asarray(N, F).reshape(-1, 3), T=np.asarray(T, np.int32).reshape(-1, 3), m=m, tag=tag,
             W=np.full(n, .5, F) if W is None else np.broadcast_to(np.asarray(W, F), n).copy(), K=np.full(n, .5, F) if K is None else np.broadcast_to(np.asarray(K, F), n).copy(), Q=None if Q is None else np.asarray(Q, F), B=None if B is None else np.asarray(B, F))
    CUR.append(d)
    return d


def fertig(V, P, m, tag="", crease=40, ton=None, rahmen=None, W=None, Q=None, K=None):
    """Polygone mit flächengewichteten Normalen: grosse Flächen bleiben plan, schmale Fasen runden die Kante. Knicke über `crease` Grad bleiben hart."""
    V = np.asarray(V, F)
    T, own, Fn = [], [], []
    for k, p in enumerate(P):
        q = V[list(p)]
        n = np.zeros(3)
        for i in range(len(p)):
            n += np.cross(q[i] - q[0], q[(i + 1) % len(p)] - q[0])
        Fn.append(n * .5)
        if len(p) == 3:
            T.append(tuple(p)), own.append(k)
        elif len(p) == 4:
            T += [(p[0], p[1], p[2]), (p[0], p[2], p[3])]
            own += [k, k]
        else:
            tr = tessellate_polygon([[Vector(v) for v in q.tolist()]])
            for t in tr:
                a, b, c = (q[i] for i in t)
                if np.dot(np.cross(b - a, c - a), n) < 0:
                    t = t[::-1]
                T.append(tuple(p[i] for i in t)), own.append(k)
    Fn = np.array(Fn)
    area = np.maximum(np.linalg.norm(Fn, axis=1), 1e-12)
    U = Fn / area[:, None]
    use = {}
    for k, p in enumerate(P):
        for v in p:
            use.setdefault(v, []).append(k)
    cs = math.cos(math.radians(crease))
    ids, Vo, No, src = {}, [], [], []
    out = np.empty((len(T), 3), np.int32)
    for t, (tri, k) in enumerate(zip(T, own)):
        for j, v in enumerate(tri):
            fs = [f for f in use[v] if f == k or float(U[f] @ U[k]) > cs]
            key = (v, tuple(fs))
            i = ids.get(key)
            if i is None:
                n = (U[fs] * area[fs][:, None]).sum(0)
                l = np.linalg.norm(n)
                i = ids[key] = len(Vo)
                Vo.append(V[v]), No.append(n / l if l > 1e-12 else U[k]), src.append(v)
            out[t, j] = i
    Vo = np.array(Vo, F)
    if Q is not None:
        Q = np.asarray(Q, F)[src]
    elif rahmen is not None:
        o, A = rahmen
        Q = (Vo - np.asarray(o, F)) @ np.asarray(A, F).T
    if K is None and ton is not None:
        K = ton
    elif K is not None and hasattr(K, "__len__"):
        K = np.asarray(K, F)[src]
    if W is not None and hasattr(W, "__len__"):
        W = np.asarray(W, F)[src]
    return teil(Vo, No, out, m, tag, W=W, K=K, Q=Q)


def T01(m=None):
    """Ton je Bauteil. Lack und Email bleiben neutral, sonst rostet jedes zweite Teil zufällig; Metall schwankt nur wenig."""
    z, k = rnd.random(), DEFS[m].get("kind") if m else None
    return .47 + .06 * z if k in ("lack", "email") else .35 + .3 * z if k in ("metall", "gummi") else z


def auf(s, p, d, h=0.0):
    """Vom Punkt p aussen in Richtung d bis auf den Abstand h über der Haut wandern"""
    q, d = np.array([p], F), np.array(d, F)
    d = d / np.linalg.norm(d)
    best = (1e9, q)
    for _ in range(40):
        t = float(s(q)[0]) - h
        if abs(t) < best[0]:
            best = (abs(t), q)
        if abs(t) < 4e-4 or t > best[0] + .5:   # vorbeigeschossen: der nächste Punkt zählt
            break
        q = q + d * F(t * .9)
    return best[1][0]


def fuge(s, pts, d, b=.014, m="dunkel", h=.0012, sm=0, tag=""):
    """Spaltmass: dunkles Band auf der Haut der Form s, entlang pts, aufgelegt aus Richtung d"""
    if DET[0] < .5:
        return
    P = glaetten(pts, sm) if sm else np.array(pts, float)
    Q = [auf(s, p, d(p) if callable(d) else d, h) for p in P]
    N = sdf.grad(s, np.array(Q, F), .01)
    n = len(Q)
    t = np.gradient(np.array(Q), axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
    X = np.cross(t, N) * (b / 2)
    V = np.concatenate([np.array(Q) - X, np.array(Q) + X])
    T = [q for k in range(n - 1) for q in ((k, n + k, n + k + 1), (k, n + k + 1, k + 1))]
    teil(V, np.concatenate([N, N]), T, m, tag)


def zahnspur(p, n, quer, r=.03, tief=.4):
    """Biss zweier Schneidezähne als Form zum Abziehen: zwei Mulden nebeneinander. n zeigt aus dem Holz, quer liegt zwischen den Zähnen"""
    p, n, q = (np.array(x, float) for x in (p, n, quer))
    n, q = n / np.linalg.norm(n), q / np.linalg.norm(q)
    c = p + n * r * (1 - tief)
    l = np.cross(n, q)
    return kapsel(c - q * r * .92 - l * r * .8, c - q * r * .92 + l * r * .8, r * .96, r * .7).u(kapsel(c + q * r * .92 - l * r * .7, c + q * r * .92 + l * r * .9, r, r * .72))


def _R(rot):
    if rot is None:
        return np.eye(3, dtype=F)
    if isinstance(rot, np.ndarray):
        return rot
    if isinstance(rot, Matrix):
        return np.array(rot.to_3x3(), F)
    return sdf.rotm(rot)


def richt(d, up=(0, 0, 1)):
    """Achsen (quer, längs, dick) für ein Bauteil, das entlang d läuft, breite Seite möglichst nach `up`"""
    y = np.array(d, float)
    y /= np.linalg.norm(y)
    u = np.array(up, float)
    if abs(u @ y) > .97:
        u = np.array((1., 0, 0)) if abs(y[0]) < .9 else np.array((0, 1., 0))
    z = u - y * (u @ y)
    z /= np.linalg.norm(z)
    return np.stack([np.cross(y, z), y, z], 1).astype(F)   # Spalten


# Kneten -------------------------------------------------------------------------------------------------
def _bmesh(V, T):
    me = bpy.data.meshes.new("m")
    me.vertices.add(len(V)), me.loops.add(len(T) * 3), me.polygons.add(len(T))
    me.vertices.foreach_set("co", np.asarray(V, F).ravel())
    me.loops.foreach_set("vertex_index", np.asarray(T, np.int32).ravel())
    me.polygons.foreach_set("loop_start", np.arange(0, len(T) * 3, 3, dtype=np.int32))
    me.update(calc_edges=True)
    return me


def _lies(me):
    me.calc_loop_triangles()
    V, T = np.empty(len(me.vertices) * 3, F), np.empty(len(me.loop_triangles) * 3, np.int32)
    me.vertices.foreach_get("co", V), me.loop_triangles.foreach_get("vertices", T)
    return V.reshape(-1, 3), T.reshape(-1, 3)


def duenn(V, T, tris):
    if len(T) <= tris:
        return V, T
    o = bpy.data.objects.new("d", _bmesh(V, T))
    col.objects.link(o)
    d = o.modifiers.new("d", "DECIMATE")
    d.ratio = tris / len(T)
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    r = _lies(me)
    r = (r[0].copy(), r[1].copy())
    me = o.data
    bpy.data.objects.remove(o), bpy.data.meshes.remove(me)
    return r


def teile_lang(V, T, m, runden=5):
    """Dreiecke mit Kanten über m Metern teilen, damit Verdeckung und Abrieb auf grossen Flächen stimmen"""
    for _ in range(runden):
        E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
        L = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)
        if not (L > m).any():
            break
        U, inv = np.unique(E, axis=0, return_inverse=True)
        inv = inv.reshape(-1)
        lu = np.linalg.norm(V[U[:, 0]] - V[U[:, 1]], axis=1) > m
        mid = np.full(len(U), -1)
        mid[lu] = len(V) + np.arange(lu.sum())
        V = np.concatenate([V, (V[U[lu, 0]] + V[U[lu, 1]]) / 2])
        n = len(T)
        e = np.stack([mid[inv[:n]], mid[inv[n:2 * n]], mid[inv[2 * n:]]], 1)
        out = []
        for t, s in zip(T.tolist(), e.tolist()):
            a, b, c = t
            ab, bc, ca = s
            k = (ab >= 0) + (bc >= 0) + (ca >= 0)
            if k == 0:
                out.append(t)
            elif k == 3:
                out += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
            else:
                while not (ab >= 0 and (k == 1 or bc >= 0)):
                    a, b, c, ab, bc, ca = b, c, a, bc, ca, ab
                out += [(a, ab, c), (ab, b, c)] if k == 1 else [(ab, b, bc), (a, ab, bc), (a, bc, c)]
        T = np.array(out, np.int32)
    return V, T


def plastik(s, m, h=.012, tris=2000, tag="", ton=None, ab=None, lang=None, faser=None, glatt=None, lip=1.0, anker=None):
    """Form aus sdf.py zum Netz. ton: Zahl oder Funktion P,N -> 0…1, ab: Radius für Abrieb und Vertiefung, lang: längste Kante, faser: (Ursprung, Achsen)"""
    if DET[0] < 1:
        tris, h, lang = max(24, int((tris or 4000) * DET[0] ** 1.45)), h * 1.45, lang and lang * 2.2
    V, T = sdf.netz(s, h, lip)
    if tris:
        V, T = duenn(V, T, tris)
    if lang:
        V, T = teile_lang(V, T, lang)
    for _ in range(2):
        V = V - np.clip(s(V), -h, h)[:, None] * sdf.grad(s, V, h * .5) * F(.9)
    N = sdf.grad(s, V, glatt or h * .8)
    r = ab or h * 2.5
    W = np.clip(.5 + ((s(V - N * F(r)) + r) - (r - s(V + N * F(r)))) / r * .6, 0, 1)
    K = ton(V, N) if callable(ton) else ton
    Q = None
    if faser is not None:
        Q = (V - np.asarray(faser[0], F)) @ _R(faser[1])
    return teil(V, N, T, m, tag, W=W, K=K, Q=Q, B=anker)


# Bauteile aus Polygonen --------------------------------------------------------------------------------
def brett(a, b, w, t, m="plank", up=(0, 0, 1), fase=None, bogen=0.0, dreh=0.0, schief=(0, 0), n=None, biss=None, ton=None, tag="", riss=0.0, W=None):
    """Brett von a nach b, w breit, t dick, `up` zeigt aus der breiten Seite. bogen: Durchhang in Metern, dreh: Verzug in Bogenmass,
    schief: Schnittwinkel der Enden als Versatz in Metern, biss: Liste (Lage 0…1, Seite ±1, Radius) mit Nagespuren in der Kante, riss: Spalt am Ende."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = float(np.linalg.norm(b - a))
    A = richt(b - a, up)
    f = fase if fase is not None else min(.012, t * .28, w * .2)
    if DET[0] < 1:
        n, biss = min(n or 1, 3) if abs(bogen) > .03 or dreh else 1, [q for q in biss or () if q[2] > .09]
        if DET[0] < .5 and not bogen and not dreh and not biss and schief == (0, 0):
            return klotz((a + b) / 2, (w, L, t), m, A, 0, T01(m) if ton is None else ton, tag)
    hw, ht = w / 2, t / 2
    sec = [(-hw + f, -ht), (hw - f, -ht), (hw, -ht + f), (hw, ht - f), (hw - f, ht), (-hw + f, ht), (-hw, ht - f), (-hw, -ht + f)]
    st = [0, f / L] + [i / (n or 1) for i in range(1, n or 1)] + [1 - f / L, 1]
    if biss:
        for p, _, r in biss:
            st += [p + r / L * q for q in (-1, -.72, -.38, 0, .38, .72, 1) if .002 < p + r / L * q < .998]
    st = sorted(set(round(x, 5) for x in st))
    vs, ps = [], []
    for k, u in enumerate(st):
        ends = k in (0, len(st) - 1)
        c, s = math.cos(dreh * (u - .5)), math.sin(dreh * (u - .5))
        for x, z in sec:
            if ends:
                x, z = math.copysign(max(0, abs(x) - f * .8), x), math.copysign(max(0, abs(z) - f * .8), z)
            for p, side, r in biss or ():
                d = abs(u - p) * L / r
                if d < 1 and x * side > 0:   # zwei Zahnbögen nebeneinander
                    x -= side * r * .8 * math.sqrt(1 - d * d) * (.82 + .18 * abs(math.cos(d * 4.2)))
            y = u * L + (schief[0] if u < .5 else -schief[1]) * (x / hw) * (1 if u < .06 or u > .94 else 0)
            q = (x * c - z * s, y, x * s + z * c + bogen * (1 - (2 * u - 1) ** 2))
            vs.append(q)
    m8 = 8
    for k in range(len(st) - 1):
        for i in range(m8):
            j = (i + 1) % m8
            ps.append((k * m8 + i, k * m8 + j, (k + 1) * m8 + j, (k + 1) * m8 + i))
    ps += [tuple(range(m8 - 1, -1, -1)), tuple(range((len(st) - 1) * m8, len(st) * m8))]
    ps = [p[::-1] for p in ps]
    loc = np.array(vs, F)
    V = loc @ A.T + np.asarray(a, F)
    loc[:, 1] -= L / 2
    return fertig(V, ps, m, tag, ton=T01(m) if ton is None else ton, Q=loc, W=W)


def klotz(c, s, m, rot=None, fase=None, ton=None, tag="", n=1, weg=(), verj=1.0):
    """Quader mit echter Fase und planen Flächen. weg: weggelassene Seiten («-z» …), verj: Verjüngung nach oben"""
    h = np.array(s, float) / 2
    if DET[0] < .5 or fase == 0:   # Fernfassung: acht Ecken, harte Kanten
        loc = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], F) * h.astype(F)
        if verj != 1:
            loc[:, :2] *= (1 + (verj - 1) * (loc[:, 2:3] / float(s[2]) + .5))
        ps = [q for k, q in (("-x", (0, 1, 3, 2)), ("+x", (4, 6, 7, 5)), ("-y", (0, 4, 5, 1)), ("+y", (2, 3, 7, 6)), ("-z", (0, 2, 6, 4)), ("+z", (1, 5, 7, 3))) if k not in weg]
        k = int(np.argmax(s))
        return fertig(loc @ _R(rot).T + np.asarray(c, F), ps, m, tag, ton=T01(m) if ton is None else ton, Q=loc[:, [(k + 2) % 3, k, (k + 1) % 3]] if m in FASER else None)
    f = min(fase if fase is not None else min(.02, float(min(s)) * .16), float(h.min()) * .9)
    vs, ps, ix = [], [], {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                for ax in range(3):   # je Ecke drei Punkte, einer pro Fläche
                    q = h - f
                    q[ax] = h[ax]
                    ix[sx, sy, sz, ax] = len(vs)
                    vs.append((q[0] * sx, q[1] * sy, q[2] * sz))
    for ax in range(3):
        u, w = (ax + 1) % 3, (ax + 2) % 3
        for sg in (-1, 1):
            if ("-" if sg < 0 else "+") + "xyz"[ax] in weg:
                continue
            q = []
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                k = [0, 0, 0]
                k[ax], k[u], k[w] = sg, a, b
                q.append(ix[(*k, ax)])
            ps.append(tuple(q if sg > 0 else q[::-1]))
        for a in (-1, 1):   # Kantenfasen entlang ax
            for b in (-1, 1):
                k0, k1 = [0, 0, 0], [0, 0, 0]
                k0[ax], k1[ax], k0[u], k1[u], k0[w], k1[w] = -1, 1, a, a, b, b
                q = (ix[(*k0, u)], ix[(*k1, u)], ix[(*k1, w)], ix[(*k0, w)])
                ps.append(q[::-1] if a * b > 0 else q)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                q = tuple(ix[sx, sy, sz, ax] for ax in range(3))
                ps.append(q if sx * sy * sz > 0 else q[::-1])
    loc = np.array(vs, F)
    if verj != 1:
        loc[:, :2] *= (1 + (verj - 1) * (loc[:, 2:3] / float(s[2]) + .5))
    R = _R(rot)
    V = loc @ R.T + np.asarray(c, F)
    k = int(np.argmax(s))
    Q = None
    if m in FASER:
        Q = loc[:, [(k + 2) % 3, k, (k + 1) % 3]]
    if n > 1:
        pass
    return fertig(V, ps, m, tag, ton=T01(m) if ton is None else ton, Q=Q)


def blech(poly, axis, a, b, m, fase=.006, tag="", ton=None, crease=40, M=None, W=None):
    """Umriss (gegen den Uhrzeigersinn) in der Ebene quer zu axis, gezogen von a nach b, mit Fase an beiden Rändern. M: 3×4-Lage"""
    p = np.array(poly, float)
    if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) < 0:
        p = p[::-1]
    n = len(p)
    d0, d1 = p - np.roll(p, 1, 0), np.roll(p, -1, 0) - p
    d0 /= np.maximum(np.linalg.norm(d0, axis=1), 1e-9)[:, None]
    d1 /= np.maximum(np.linalg.norm(d1, axis=1), 1e-9)[:, None]
    n0, n1 = np.stack([d0[:, 1], -d0[:, 0]], 1), np.stack([d1[:, 1], -d1[:, 0]], 1)
    q = n0 + n1
    q /= np.maximum(np.einsum("ij,ij->i", q, n0), .35)[:, None]   # Gehrung
    fase = min(fase, (b - a) * .45)
    if DET[0] < .5:
        fase = 0
    inner = p - q * fase
    ij = {0: (1, 2), 1: (2, 0), 2: (0, 1)}[axis]   # rechtshändig
    if axis == 1:   # Ebene (x, z) angeben, rechtshändig ist (z, x)
        p, inner = p[::-1][:, ::-1], inner[::-1][:, ::-1]
    vs = []
    lagen = ((inner, a), (p, a + fase), (p, b - fase), (inner, b)) if fase else ((p, a), (p, b))
    for r, z in lagen:
        for u in r:
            v = [0, 0, 0]
            v[ij[0]], v[ij[1]], v[axis] = u[0], u[1], z
            vs.append(v)
    e = len(lagen) - 1
    ps = [tuple(range(n - 1, -1, -1)), tuple(range(e * n, (e + 1) * n))]
    for k in range(e):
        for i in range(n):
            j = (i + 1) % n
            ps.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    V = np.array(vs, F)
    if M is not None:
        V = V @ np.asarray(M, F)[:3, :3].T + np.asarray(M, F)[:3, 3]
    return fertig(V, ps, m, tag, crease=crease, ton=T01(m) if ton is None else ton, W=W)


def drehteil(prof, m, seg=20, c=(0, 0, 0), axis=(0, 0, 1), tag="", ton=None, crease=38, W=None, oval=1.0, zu=False):
    """Drehkörper um axis durch c, prof = [(Radius, Höhe), …] von unten nach oben aussen herum. Radius 0 schliesst."""
    seg = seg_(seg, 6)
    A = richt(axis)
    X, Z = A[:, 0], A[:, 2]
    vs, ps, rows, Ws = [], [], [], []
    for i, (r, z) in enumerate(prof):
        w = .5 if W is None else W[i]
        if r < 1e-6:
            rows.append([len(vs)] * seg)
            vs.append(A[:, 1] * z), Ws.append(w)
        else:
            rows.append([len(vs) + k for k in range(seg)])
            vs += [Z * (r * math.cos(6.283185 * k / seg)) + X * (r * oval * math.sin(6.283185 * k / seg)) + A[:, 1] * z for k in range(seg)]
            Ws += [w] * seg
    pr = list(zip(rows, rows[1:])) + ([(rows[-1], rows[0])] if zu else [])
    for r0, r1 in pr:
        for k in range(seg):
            j = (k + 1) % seg
            q = tuple(dict.fromkeys((r0[k], r0[j], r1[j], r1[k])))
            if len(q) > 2:
                ps.append(q)
    L, o, v = np.array(vs, float), A[:, 1] * (min(z for _, z in prof) - 1e-3), 0.0
    for p in ps:   # Umlaufsinn: aussen ist, wohin das umschlossene Volumen positiv wird
        for i in range(1, len(p) - 1):
            v += float(np.dot(L[p[0]] - o, np.cross(L[p[i]] - o, L[p[i + 1]] - o)))
    if v < 0:
        ps = [p[::-1] for p in ps]
    V = np.array(vs, F) + np.asarray(c, F)
    return fertig(V, ps, m, tag, crease=crease, ton=ton, W=Ws if W is not None else None, rahmen=(c, A.T) if m in FASER else None)


def glaetten(pts, n=4, closed=False):
    """Catmull-Rom durch die Punkte, n Schritte je Abschnitt"""
    P = np.array(pts, float)
    if len(P) < 3 or n < 2:
        return P
    k, out = len(P), []
    for i in range(k if closed else k - 1):
        g = (lambda j: P[j % k]) if closed else (lambda j: P[min(max(j, 0), k - 1)])
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for s in range(n):
            t = s / n
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed:
        out.append(P[-1])
    return np.array(out)


def strang(pts, r, m, seg=8, tag="", closed=False, flach=None, up=None, ton=None, ende="rund", sm=0, W=None, dreh=0.0, wulst=None, K=None):
    """Rohr, Seil oder Band entlang eines Wegs. r Zahl oder je Punkt, flach=(breit, dick) macht ein Band mit runden Kanten,
    up hält die breite Seite, ende: rund, plan oder offen, wulst(t, w) -> Faktor auf den Radius."""
    if DET[0] < 1:
        seg, sm, ende = seg_(seg, 4), (max(1, int(sm * .5)) if sm else 0), "plan" if ende == "rund" else ende
    P = np.array(pts, float)
    rr = np.array(list(r) if hasattr(r, "__len__") else [r] * len(P), float)
    if sm:
        k = len(P)
        P2 = glaetten(P, sm, closed)
        x = np.linspace(0, k if closed else k - 1, len(P2), endpoint=not closed)
        rr = np.interp(x, np.arange(k + 1), np.append(rr, rr[0])) if closed else np.interp(x, np.arange(k), rr)
        P = P2
    n = len(P)
    if closed:
        t = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    else:
        t = np.gradient(P, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
    # Rahmen: fester Oberrichtung folgen oder verdrehungsfrei mitlaufen
    U = []
    if up is not None:
        for k in range(n):
            u = np.array(up(P[k]) if callable(up) else up, float)
            u = u - t[k] * (u @ t[k])
            U.append(u / max(np.linalg.norm(u), 1e-9))
    else:
        u = np.cross(t[0], (0, 0, 1.) if abs(t[0][2]) < .9 else (1., 0, 0))
        u /= np.linalg.norm(u)
        for k in range(n):
            u = u - t[k] * (u @ t[k])
            u /= np.linalg.norm(u)
            U.append(u)
    U = np.array(U)
    if dreh:
        a = np.linspace(0, dreh, n)
        U = U * np.cos(a)[:, None] + np.cross(t, U) * np.sin(a)[:, None]
    X = np.cross(t, U)
    if flach:
        b, d = flach
        e = min(d, b) * .5
        sec = [(b / 2 - e * .6, d / 2), (-b / 2 + e * .6, d / 2), (-b / 2, d / 2 - e * .7), (-b / 2, -d / 2 + e * .7), (-b / 2 + e * .6, -d / 2), (b / 2 - e * .6, -d / 2), (b / 2, -d / 2 + e * .7), (b / 2, d / 2 - e * .7)]
        sec = sec[::-1]
    else:
        sec = [(math.cos(6.283185 * i / seg), -math.sin(6.283185 * i / seg)) for i in range(seg)]
    c = len(sec)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    vs, Q, Kk = [], [], []
    for k in range(n):
        for i, (x, y) in enumerate(sec):
            g = rr[k] * (wulst(s[k], 6.283185 * i / c) if wulst else 1)
            vs.append(P[k] + X[k] * x * g + U[k] * y * g)
            Q.append((x * rr[k], s[k], y * rr[k]))
            Kk.append(K[k] if K is not None and hasattr(K, "__len__") else 0)
    ps = []
    for k in range(n if closed else n - 1):
        k2 = (k + 1) % n
        for i in range(c):
            j = (i + 1) % c
            ps.append((k * c + i, k * c + j, k2 * c + j, k2 * c + i))
    if not closed and ende != "offen":
        for k, sg in ((0, -1), (n - 1, 1)):
            base = [k * c + i for i in range(c)]
            rk = rr[k] * (min(flach) / 2 if flach else 1)
            if ende == "rund":
                for f, z in ((.80, .42), (.42, .72)):
                    o = len(vs)
                    for i, (x, y) in enumerate(sec):
                        fx = f if not flach else 1 - (1 - f) * min(1, min(flach) / max(flach) * 1.2)
                        vs.append(P[k] + (X[k] * x * fx + U[k] * y * f) * rr[k] + t[k] * sg * rk * z)
                        Q.append((x * rr[k] * f, s[k] + sg * rk * z, y * rr[k] * f)), Kk.append(Kk[base[0]])
                    nb = [o + i for i in range(c)]
                    for i in range(c):
                        j = (i + 1) % c
                        q = (base[i], base[j], nb[j], nb[i])
                        ps.append(q if sg > 0 else q[::-1])
                    base = nb
            ps.append(tuple(base) if sg > 0 else tuple(base[::-1]))
    V = np.array(vs, F)
    return fertig(V, ps, m, tag, crease=50 if not flach else 58, ton=(T01(m) if ton is None else ton) if K is None else None, Q=Q if m in FASER else None, W=W, K=Kk if K is not None else None)


_vor = {}


def setze(key, bau, c, A, s=1.0, tag="", m=None, ton=None):
    """Vorlage einmal bauen, viele Male setzen. A: Achsen als Spalten"""
    key = (key, DET[0])
    if key not in _vor:
        k = len(CUR)
        bau()
        _vor[key] = CUR[k:]
        del CUR[k:]
    for d in _vor[key]:
        A = np.asarray(A, F)
        teil((d["V"] * F(s)) @ A.T + np.asarray(c, F), d["N"] @ A.T, d["T"], m or d["m"], tag, W=d["W"], K=d["K"] if ton is None else ton, Q=d["Q"])


def schraube(p, n, r=.018, art="sechs", m="steel", tag="", w=None):
    """Schraubenkopf auf der Fläche mit Normale n. art: sechs, schlitz, rund, nagel"""
    if DET[0] < 1 and r < .06:
        rnd.random()
        return
    def bau():
        if art == "sechs":
            drehteil([(1.55, 0), (1.42, .18), (.95, .18)], "steel", 8, ton=.5), drehteil([(1.0, .14), (1.0, .72), (.84, .86), (0, .86)], "steel", 6, ton=.5)
        elif art == "schlitz":
            for s in (-1, 1):   # zwei Halbschalen, dazwischen der Schlitz
                q = [(1.0 * math.cos(a), 1.0 * math.sin(a)) for a in [math.radians(x) for x in range(-78, 79, 26)]]
                blech([(x * .98 * s, y) for x, y in q], 2, 0, .42, "steel", .16, ton=.5)
            drehteil([(.98, 0), (.98, .14), (0, .14)], "dark", 12, ton=.5)
        elif art == "rund":
            drehteil([(1.0, 0), (.94, .30), (.62, .56), (0, .66)], "steel", 10, ton=.5)
        else:
            drehteil([(1.0, 0), (1.0, .2), (.8, .3), (0, .3)], "steel", 7, ton=.5)
    A = richt(np.cross(n, (0.31, .2, .93)) if art == "schlitz" else np.cross(n, (.1, .3, .9)), n)
    a = rnd.random() * 6.28 if w is None else w
    c, s = math.cos(a), math.sin(a)
    B = np.stack([A[:, 0] * c + A[:, 1] * s, -A[:, 0] * s + A[:, 1] * c, A[:, 2]], 1)
    setze(("schraube", art), bau, p, B, r, tag, None if m == "steel" else (m if art != "schlitz" else None))


def naht(pts, m="white", l=.022, luecke=.014, r=.0035, n=None, tag="", unruhe=.25):
    """Einzelne Stiche entlang eines Wegs, nie ganz gleich lang. Jeder Stich ist ein flaches Dach aus vier Dreiecken."""
    if DET[0] < 1:
        return
    P = np.array(pts, float)
    d = np.linalg.norm(np.diff(P, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(d)])
    mitte = P.mean(0)
    at = lambda x: np.array([np.interp(x, s, P[:, i]) for i in range(3)])
    x, V, N, T = luecke, [], [], []
    while x + l < s[-1]:
        q = l * (1 + rnd.uniform(-unruhe, unruhe))
        a, b = at(x), at(x + q)
        c = (a + b) / 2
        nn = np.array(n(c) if callable(n) else n, float) if n is not None else c - mitte
        t = (b - a) / max(np.linalg.norm(b - a), 1e-9)
        nn = nn - t * (nn @ t)
        nn /= max(np.linalg.norm(nn), 1e-9)
        w, k = np.cross(t, nn) * r, len(V)
        V += [a, c - w, b, c + w, c + nn * r * 1.5]
        N += [nn * .5 - t * .8, nn * .5 - w / r * .9, nn * .5 + t * .8, nn * .5 + w / r * .9, nn]
        T += [(k + i, k + (i + 1) % 4, k + 4) for i in range(4)]
        x += q + luecke * (1 + rnd.uniform(-unruhe, unruhe))
    if V:
        N = np.array(N)
        T = np.array(T)
        V = np.array(V)
        f = np.einsum("ij,ij->i", np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), N[T[:, 2]]) < 0
        T[f] = T[f][:, ::-1]
        teil(V, N / np.linalg.norm(N, axis=1)[:, None], T, m, tag)


def schweiss(pts, r=.012, tag="", m="steel"):
    """Raupe einer Schweissnaht: geschuppte Wülste, von einem Biber gezogen"""
    if DET[0] < 1:
        return
    P = glaetten(pts, 5) if len(pts) > 2 else np.linspace(pts[0], pts[-1], 12)
    L = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
    n = max(4, int(L / (r * 1.1)))
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    Q = [[np.interp(L * i / n, s, P[:, k]) for k in range(3)] for i in range(n + 1)]
    strang(Q, [r * (1.12 if i % 2 else .82) * rnd.uniform(.9, 1.1) for i in range(n + 1)], m, 6, tag, ton=.35)


_font = None


def text(t, c, size, m="ink", depth=.03, back=False, rot=0.0, side=0, tag=""):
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
    cu.body, cu.font, cu.size, cu.align_x, cu.align_y, cu.extrude, cu.resolution_u = t, _font, size, "CENTER", "CENTER", depth / 2, 2 if DET[0] >= 1 else 1
    o = bpy.data.objects.new("t", cu)
    col.objects.link(o)
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    k = -1 if back else 1
    cs, sn = math.cos(rot), math.sin(rot)
    if side:   # auf der Seitenwand: 1 rechts, -1 links, lesbar von aussen
        vs = [(c[0] + side * v.co.z, c[1] + side * (v.co.x * cs - v.co.y * sn), c[2] + v.co.x * sn + v.co.y * cs) for v in me.vertices]
    else:
        vs = [(c[0] + k * (v.co.x * cs - v.co.y * sn), c[1] - k * v.co.z, c[2] + v.co.x * sn + v.co.y * cs) for v in me.vertices]
    me.calc_loop_triangles()
    V, T = np.array(vs, F), np.array([tuple(p.vertices) for p in me.loop_triangles], np.int32)
    bpy.data.objects.remove(o), bpy.data.curves.remove(cu)
    # harte Normalen, Rückseite gegen die Wand weglassen
    a, b, d = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    n = np.cross(b - a, d - a)
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    front = np.array((side, 0, 0) if side else (0, -k, 0), F)
    keep = n @ front > -.9
    T, n = T[keep], n[keep]
    V2, N2, T2, ids = [], [], [], {}
    for t3, nn in zip(T.tolist(), n):
        key = tuple(np.round(nn, 1))
        q = []
        for v in t3:
            i = ids.get((v, key))
            if i is None:
                i = ids[v, key] = len(V2)
                V2.append(V[v]), N2.append(nn)
            q.append(i)
        T2.append(q)
    return teil(V2, N2, T2, m, tag)




def reifen(c, r, b, seite, m="tire", felge="cream", loch=8, stollen=20, art="strasse", kappe="chrome", tag="", muttern=5):
    """Rad um die x-Achse: Reifen mit Schulter, Profil und Wulst, geprägte Felge, Kappe und Muttern. seite: +1 zeigt die Aussenseite nach +x"""
    c = np.array(c, float)
    ax = (seite, 0, 0)
    h, rf = b / 2, r * .60
    drehteil([(rf * .98, -h * .62), (rf * 1.03, -h * .84), (r * .80, -h * .98), (r * .93, -h * .92), (r * .985, -h * .72), (r * .985, h * .72), (r * .93, h * .92), (r * .80, h * .98), (rf * 1.03, h * .84), (rf * .98, h * .62)], m, 26, c, ax, tag, crease=50, ton=.5)
    drehteil([(r * .845, h * .955), (r * .855, h * 1.03), (r * .835, h * 1.03), (r * .822, h * .97)], m, 26, c, ax, tag, crease=60, ton=.35)   # Rippe auf der Flanke
    A = richt(ax)
    if DET[0] < .5:
        stollen, loch, muttern = 0, loch if r > .4 else 0, 0
    for k in range(stollen):   # Profilblöcke, versetzt in zwei Reihen
        a = 6.283185 * k / stollen
        for s in (-1, 1):
            u = a + (3.14159 / stollen if s > 0 else 0)
            d = A[:, 2] * math.cos(u) + A[:, 0] * math.sin(u)
            q = np.stack([A[:, 1], np.cross(d, A[:, 1]), d], 1)
            tief = r * (.075 if art == "grob" else .042)
            klotz(c + A[:, 1] * s * h * (.44 if art == "grob" else .42) + d * (r * .985 + tief * .32), (h * (.98 if art == "grob" else .80), r * 6.283 / stollen * (.52 if art == "grob" else .74), tief * 1.3), m, q @ _R((0, 0, s * (.45 if art == "grob" else .18))), tief * .3, tag=tag, ton=.5)
    # Felge: Horn, Tiefbett, Schüssel mit Löchern
    drehteil([(rf * .96, h * .60), (rf * 1.05, h * .80), (rf * 1.02, h * .88), (rf * .92, h * .84), (rf * .86, h * .50), (rf * .80, h * .36), (rf * .56, h * .52), (rf * .44, h * .66), (rf * .38, h * .68), (0, h * .68)], felge, 26, c, ax, tag, crease=44, ton=.5)
    drehteil([(rf * .96, -h * .60), (rf * 1.02, -h * .84), (rf * .90, -h * .80), (rf * .84, -h * .2), (0, -h * .12)][::-1], "iron", 18, c, ax, tag, ton=.3)
    for k in range(loch):
        a = 6.283185 * (k + .5) / loch
        d = A[:, 2] * math.cos(a) + A[:, 0] * math.sin(a)
        drehteil([(rf * .085, 0), (rf * .085, .012), (0, .012)], "dunkel", 8, c + d * rf * .685 + A[:, 1] * h * .425, A[:, 1] + d * .45, tag)
    if kappe:
        drehteil([(rf * .30, h * .66), (rf * .31, h * .74), (rf * .27, h * .86), (rf * .16, h * .96), (0, h * .99)], kappe, 16, c, ax, tag, crease=50, ton=.5)
    for k in range(muttern):
        a = 6.283185 * k / muttern + .3
        d = A[:, 2] * math.cos(a) + A[:, 0] * math.sin(a)
        schraube(c + d * rf * .385 + A[:, 1] * h * .675, A[:, 1], rf * .058, "sechs", tag=tag)


# Übergang: weiche Grundkörper der alten Bauweise ---------------------------------------------------------
def sp(v, e):
    return math.copysign(abs(v) ** e, v)


def raw(vs, fs, m, tag=""):
    return fertig(np.array([tuple(v) for v in vs], F), fs, m, tag, crease=80, ton=T01())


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


def ring_alt(c, R, r, m, axis=(0, 1, 0), seg=28, seg2=10, tag="", rot=None):
    q = Vector((0, 0, 1)).rotation_difference(Vector(axis))
    return loft([Vector(c) + q @ Vector((R * math.cos(a), R * math.sin(a), 0)) for a in [6.2832 * i / seg for i in range(seg)]], r, m, seg=seg2, closed=True, ref=axis, tag=tag)


def merge(objs, m, voxel=.03, smooth=6, tris=None, tag=""):
    V, T, k = [], [], 0
    for d in objs:
        V.append(d["V"]), T.append(d["T"] + k)
        k += len(d["V"])
        for i, e in enumerate(CUR):
            if e is d:
                del CUR[i]
                break
    o = bpy.data.objects.new("o", _bmesh(np.concatenate(V), np.concatenate(T)))
    col.objects.link(o)
    q = o.modifiers.new("r", "REMESH")
    q.mode, q.voxel_size = "VOXEL", voxel
    s = o.modifiers.new("s", "SMOOTH")
    s.factor, s.iterations = .5, smooth
    V, T = _lies(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh())
    V, T = V.copy(), T.copy()
    bpy.data.objects.remove(o)
    if tris:
        V, T = duenn(V, T, tris)
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    N = np.zeros_like(V)
    for i in range(3):
        np.add.at(N, T[:, i], n)
    return teil(V, N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None], T, m, tag)


# Zusammenbau -------------------------------------------------------------------------------------------
class Asset:
    def __init__(self, name):
        self.name, self.parts = name + ("_fern" if DET[0] < 1 else ""), []
        clear()

    def part(self, name="body", pivot=(0, 0, 0), parent=""):
        """Alles seit dem letzten Aufruf Gebaute wird zu einem beweglichen Teil."""
        L, k, T = [d for d in CUR if len(d["T"])], 0, []
        for d in L:
            T.append(d["T"] + k)
            k += len(d["V"])
        cat = lambda key: np.concatenate([d[key] for d in L])
        hasQ = any(d["Q"] is not None for d in L)
        G = []
        for d in L:
            G += [d["tag"]] * len(d["V"])
        self.parts.append(dict(name=name, pivot=Vector(pivot), parent=parent, V=cat("V"), N=cat("N"), T=np.concatenate(T), M=np.concatenate([np.full(len(d["V"]), IDX[d["m"]], np.uint8) for d in L]), G=G, W=cat("W"), K=cat("K"),
                               B=np.concatenate([d["V"] if d["B"] is None else d["B"] for d in L]), Q=np.concatenate([d["Q"] if d["Q"] is not None else np.full((len(d["V"]), 3), np.nan, F) for d in L]) if hasQ else None))
        clear()
        return self


def clear():
    CUR.clear()
    for me in list(bpy.data.meshes):
        if not me.users:
            bpy.data.meshes.remove(me)


def _strahlen(n):
    o = []
    for i in range(n):
        z = (i + .5) / n
        r, a = math.sqrt(1 - z), i * 2.39996
        o.append(Vector((r * math.cos(a), r * math.sin(a), math.sqrt(z))))
    return o


_dirs = _strahlen(24)


def ao(asset, reach=None, ground=True, solo=(), tief=.92):
    """Umgebungsverdeckung je Eckpunkt über alle Teile, solo: Teile, die sich bewegen und nur sich selbst verdecken"""
    V, T, k = [], [], 0
    for p in asset.parts:
        if p["name"] in solo:
            continue
        V.append(p["V"]), T.append(p["T"] + k)
        k += len(p["V"])
    allv = np.concatenate(V) if V else asset.parts[0]["V"]
    size = float((allv.max(0) - allv.min(0)).max())
    reach = reach or max(.25, min(1.6, size * .35))
    z0 = float(allv[:, 2].min())
    tree = BVHTree.FromPolygons(allv.tolist(), np.concatenate(T).tolist()) if V else None
    up = Vector((0, 0, 1))
    for p in asset.parts:
        t = tree
        if p["name"] in solo or t is None:
            t = BVHTree.FromPolygons(p["V"].tolist(), p["T"].tolist())
        out, cast = np.empty(len(p["V"]), np.uint8), t.ray_cast
        eps = .004 + min(.012, reach * .006)
        for i, (v, n) in enumerate(zip(p["V"].tolist(), p["N"].tolist())):
            v, n = Vector(v), Vector(n)
            if n.length < .5:
                out[i] = 200
                continue
            q = up.rotation_difference(n).to_matrix()
            o, s = v + n * eps, 0.0
            for d in _dirs:
                w = q @ d
                dd = cast(o, w, reach)[3]
                if ground and w.z < -.05:
                    g = (z0 - o.z) / w.z
                    if 0 <= g < reach and (dd is None or g < dd):
                        dd = g
                if dd is not None:
                    s += 1 - .75 * dd / reach
            out[i] = int(255 * max(.2, 1 - tief * s / len(_dirs)))
        p["A"] = out
    return asset


def einzeln(bau, *a):
    """Ein Modell ohne eigene Fernfassung"""
    rnd.seed(repr((getattr(bau, "__name__", ""), a)))
    q = bau(*a)
    return q if isinstance(q, list) else [q]


def packen(assets, joints=None):
    """Modelle in Kopf und Daten zerlegen, Adressen beginnen bei null"""
    head, blobs, off, tris = {}, [], 0, 0

    def push(a):
        nonlocal off
        b = a.tobytes()
        b += b"\0" * (-len(b) % 4)
        blobs.append(b)
        off += len(b)
        return off - len(b)

    for a in assets:
        ps = []
        for p in a.parts:
            V = p["V"] - np.array(p["pivot"], F)
            V = np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1).astype(F)
            N = np.stack([p["N"][:, 0], p["N"][:, 2], -p["N"][:, 1], np.zeros(len(V))], 1)
            s = float(np.abs(V).max()) or 1.0
            q = np.zeros((len(V), 4), np.int16)
            q[:, :3] = np.round(V / s * 32767)
            b8 = lambda x: np.clip(np.round(x * 255), 1, 255)
            am = np.stack([p["A"], p["M"], b8(p["W"]), b8(p["K"])], 1).astype(np.uint8)
            pv = p["pivot"]
            e = dict(n=p["name"], p=[round(pv.x, 4), round(pv.z, 4), round(-pv.y, 4)], up=p["parent"], s=s, vc=len(V), ic=int(p["T"].size), pos=push(q), nor=push(np.round(N * 127).astype(np.int8)), am=push(am), idx=push(p["T"].astype(np.uint32 if len(V) > 65535 else np.uint16)), big=len(V) > 65535)
            if p["Q"] is not None:   # Faserkoordinaten, wo keine gesetzt sind gilt die Lage im Teil
                Q = np.where(np.isnan(p["Q"]), V, p["Q"])
                t = np.zeros((len(V), 4), np.int16)
                t[:, :3] = np.clip(np.round(Q * 1024), -32767, 32767)
                e["tq"] = push(t)
            if joints and a.name in joints:
                J, W = joints[a.name](p)
                e["j"], e["w"] = push(J.astype(np.uint8)), push(np.round(W * 255).astype(np.uint8))
            tris += p["T"].size // 3
            ps.append(e)
        head[a.name] = ps
    return head, b"".join(blobs), tris


def schreiben(path, stapel):
    head, data, off, tris = {}, [], 0, 0
    for h, b, t in stapel:
        for name, ps in h.items():
            head[name] = [{k: v + off if k in ("pos", "nor", "am", "idx", "tq", "j", "w") else v for k, v in e.items()} for e in ps]
        data.append(b)
        off += len(b)
        tris += t
    h = json.dumps(head, separators=(",", ":")).encode()
    h += b" " * (-len(h) % 4)
    raw = struct.pack("<I", len(h)) + h + b"".join(data)
    Path(path).write_bytes(gzip.compress(raw, 9, mtime=0))
    print(Path(path).name, len(head), "Modelle", tris, "Dreiecke", len(raw) // 1024, "KB roh,", Path(path).stat().st_size // 1024, "KB gepackt", flush=True)


def write(path, assets, joints=None):
    schreiben(path, [packen(assets, joints)])
