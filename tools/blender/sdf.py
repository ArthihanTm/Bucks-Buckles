"""Bildhauer-Kern: Formen als Abstandsfunktionen, weich verschmolzen, geschnitten und verbogen.

Eine Form ist eine Funktion Punkt -> Abstand zur Oberfläche (innen negativ) samt Hüllquader. Daraus
entsteht das Netz über Marching Cubes in einem schmalen Band, danach wird es ausgedünnt und auf die
wahre Oberfläche zurückgezogen. Normalen und Kantenabrieb kommen aus der Form selbst, nicht aus dem
Netz, darum bleiben weiche Übergänge auch mit wenigen Dreiecken sauber. Achsen: x rechts, y vorwärts, z hoch.
"""
import math
import numpy as np

F = np.float32
BIG = 1e9


def V3(p):
    return np.asarray(p, F)


def rotm(rot):
    """Drehmatrix aus Eulerwinkeln (x, dann y, dann z)"""
    a, b, c = rot
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    X = np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])
    Y = np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]])
    Z = np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]])
    return (Z @ Y @ X).astype(F)


def _len(q):
    return np.sqrt(np.einsum("ij,ij->i", q, q))


class S:
    """Form mit Hüllquader. Verknüpfungen: a | b vereinigen, a - b abziehen, a & b schneiden, a.u(b, k) weich."""
    __slots__ = ("f", "lo", "hi")

    def __init__(self, f, lo, hi):
        self.f, self.lo, self.hi = f, V3(lo), V3(hi)

    def __call__(self, P):
        """Weit ausserhalb des Hüllquaders genügt der Abstand zum Quader"""
        if len(P) < 64:
            return self.f(P)
        q = np.maximum(np.maximum(self.lo - P, P - self.hi), 0)
        far = _len(q)
        size = float((self.hi - self.lo).max())
        m = far < max(.12, size * .25)
        if m.all():
            return self.f(P)
        out = far + F(.01)
        if m.any():
            out[m] = self.f(P[m])
        return out

    # harte und weiche Verknüpfungen
    def u(self, o, k=0.0):
        a, b = self, o
        if not k:
            return S(lambda P: np.minimum(a(P), b(P)), np.minimum(a.lo, b.lo), np.maximum(a.hi, b.hi))

        def f(P):
            x, y = a(P), b(P)
            h = np.maximum(k - np.abs(x - y), 0) / k
            return np.minimum(x, y) - h * h * k * .25
        return S(f, np.minimum(a.lo, b.lo) - k * .25, np.maximum(a.hi, b.hi) + k * .25)

    def cut(self, o, k=0.0):
        a, b = self, o
        if not k:
            return S(lambda P: np.maximum(a(P), -b(P)), a.lo, a.hi)

        def f(P):
            x, y = a(P), -b(P)
            h = np.maximum(k - np.abs(x - y), 0) / k
            return np.maximum(x, y) + h * h * k * .25
        return S(f, a.lo, a.hi)

    def i(self, o, k=0.0):
        a, b = self, o
        lo, hi = np.maximum(a.lo, b.lo), np.minimum(a.hi, b.hi)
        if not k:
            return S(lambda P: np.maximum(a(P), b(P)), lo, hi)

        def f(P):
            x, y = a(P), b(P)
            h = np.maximum(k - np.abs(x - y), 0) / k
            return np.maximum(x, y) + h * h * k * .25
        return S(f, lo, hi)

    __or__ = lambda a, b: a.u(b)
    __sub__ = lambda a, b: a.cut(b)
    __and__ = lambda a, b: a.i(b)

    # Lage
    def mv(self, x=0, y=0, z=0):
        t = V3((x, y, z))
        return S(lambda P: self(P - t), self.lo + t, self.hi + t)

    def rot(self, *r, at=(0, 0, 0)):
        R, c = rotm(r), V3(at)
        k = np.array([[x, y, z] for x in (self.lo[0], self.hi[0]) for y in (self.lo[1], self.hi[1]) for z in (self.lo[2], self.hi[2])], F)
        w = (k - c) @ R.T + c
        return S(lambda P: self((P - c) @ R + c), w.min(0), w.max(0))

    def sc(self, s):
        return S(lambda P: self(P / F(s)) * F(s), self.lo * s, self.hi * s)

    def mir(self):
        """Links wie rechts: gebaut wird nur die Seite x > 0"""
        def f(P):
            Q = P.copy()
            Q[:, 0] = np.abs(Q[:, 0])
            return self(Q)
        x = max(abs(float(self.lo[0])), abs(float(self.hi[0])))
        return S(f, (-x, self.lo[1], self.lo[2]), (x, self.hi[1], self.hi[2]))

    # Haut
    def off(self, d):
        """aufblasen, d negativ schrumpft"""
        return S(lambda P: self(P) - F(d), self.lo - max(d, 0), self.hi + max(d, 0))

    def shell(self, d0, d1):
        """Schale zwischen den Abständen d0 und d1 über der Haut"""
        m, h = (d0 + d1) / 2, (d1 - d0) / 2
        return S(lambda P: np.abs(self(P) - F(m)) - F(h), self.lo - max(d1, 0), self.hi + max(d1, 0))

    def disp(self, g, pad=0.0):
        """Oberfläche verschieben, g(P) in Metern nach aussen"""
        return S(lambda P: self(P) - g(P), self.lo - pad, self.hi + pad)

    def warp(self, g, pad=0.0):
        """Raum verbiegen: g(P) liefert den Punkt, an dem die ungebogene Form abgefragt wird"""
        return S(lambda P: self(g(P)), self.lo - pad, self.hi + pad)

    def rnd(self, r):
        return self.off(r)


# Grundformen ---------------------------------------------------------------------------------------
def kugel(c, r):
    c = V3(c)
    return S(lambda P: _len(P - c) - F(r), c - r, c + r)


def ei(c, r, rot=None):
    """Ellipsoid"""
    c, r = V3(c), V3(r)

    def f(P):
        q = P - c
        a, b = _len(q / r), _len(q / (r * r))
        return np.where(a < 1e-4, -r.min(), a * (a - 1) / np.maximum(b, 1e-6)).astype(F)
    s = S(f, c - r, c + r)
    return s.rot(*rot, at=c) if rot else s


def quader(c, s, r=.02, rot=None):
    """Quader mit vollen Kantenlängen s und Rundung r"""
    c, h = V3(c), V3(s) / 2
    r = min(r, float(h.min()) * .99)
    b = h - r

    def f(P):
        q = np.abs(P - c) - b
        return _len(np.maximum(q, 0)) + np.minimum(q.max(1), 0) - F(r)
    o = S(f, c - h, c + h)
    return o.rot(*rot, at=c) if rot else o


def kapsel(a, b, ra, rb=None):
    """Kapsel, auf Wunsch verjüngt"""
    a, b, rb = V3(a), V3(b), ra if rb is None else rb
    ab, m = b - a, max(ra, rb)
    l2 = max(float(ab @ ab), 1e-9)

    def f(P):
        t = np.clip(((P - a) @ ab) / l2, 0, 1).astype(F)
        return _len(P - a - t[:, None] * ab) - (F(ra) + t * F(rb - ra))
    return S(f, np.minimum(a, b) - m, np.maximum(a, b) + m)


def rohr(pts, rad, k=0.0):
    """Kapselzug durch Punkte, rad Zahl oder je Punkt"""
    n = len(pts)
    rad = list(rad) if hasattr(rad, "__len__") else [rad] * n
    A = np.array(pts, F)
    lo, hi, segs = (A - np.array(rad, F)[:, None]).min(0), (A + np.array(rad, F)[:, None]).max(0), []
    for q in range(n - 1):
        ab = A[q + 1] - A[q]
        segs.append((A[q], ab, max(float(ab @ ab), 1e-9), rad[q], rad[q + 1] - rad[q]))

    def f(P):
        out = None
        for a, ab, l2, r, dr in segs:
            t = np.clip(((P - a) @ ab) / l2, 0, 1).astype(F)
            d = _len(P - a - t[:, None] * ab) - (F(r) + t * F(dr))
            if out is None:
                out = d
            elif k:
                h = np.maximum(k - np.abs(out - d), 0) / k
                out = np.minimum(out, d) - h * h * k * .25
            else:
                out = np.minimum(out, d)
        return out
    return S(f, lo - k * .25, hi + k * .25)


def zyl(c, r, h, axis=2, e=.01, r2=None):
    """Zylinder oder Kegelstumpf mit Kantenrundung e, h volle Länge entlang axis"""
    c, u, w = V3(c), (axis + 1) % 3, (axis + 2) % 3
    r2 = r if r2 is None else r2
    m, ext = max(r, r2), np.zeros(3, F)
    ext[axis], ext[u], ext[w] = h / 2, m, m

    def f(P):
        q = P - c
        z = q[:, axis]
        rr = F(r) + (z / F(h) + .5) * F(r2 - r)
        a, b = np.hypot(q[:, u], q[:, w]) - rr + F(e), np.abs(z) - F(h / 2 - e)
        return np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - F(e)
    return S(f, c - ext, c + ext)


def ring(c, R, r, axis=2, sq=1.0):
    c, u, w = V3(c), (axis + 1) % 3, (axis + 2) % 3
    ext = np.full(3, R + r, F)
    ext[axis] = r * max(sq, 1)

    def f(P):
        q = P - c
        return np.hypot(np.hypot(q[:, u], q[:, w]) - F(R), q[:, axis] / F(sq)) - F(r)
    return S(f, c - ext, c + ext)


def dreh(prof, axis=2, c=(0, 0, 0), e=0.0):
    """Drehteil: prof ist ein geschlossener Umriss [(Radius, Höhe), …]"""
    c, u, w = V3(c), (axis + 1) % 3, (axis + 2) % 3
    p = np.array(prof, F)
    g = flaeche(p)
    R, ext0, ext1 = float(p[:, 0].max()) + e, np.zeros(3, F), np.zeros(3, F)
    ext0[[u, w]], ext1[[u, w]] = -R, R
    ext0[axis], ext1[axis] = p[:, 1].min() - e, p[:, 1].max() + e

    def f(P):
        q = P - c
        return g(np.stack([np.hypot(q[:, u], q[:, w]), q[:, axis]], 1)) - F(e)
    return S(f, c + ext0, c + ext1)


def flaeche(p):
    """Abstand zu einem geschlossenen Vieleck in der Ebene, innen negativ"""
    p = np.asarray(p, F)
    q = np.roll(p, -1, 0)

    def g(X):
        d, s = np.full(len(X), BIG, F), np.ones(len(X), F)
        for a, b in zip(p, q):
            e, w = b - a, X - a
            t = np.clip((w @ e) / max(float(e @ e), 1e-12), 0, 1).astype(F)
            v = w - t[:, None] * e
            d = np.minimum(d, v[:, 0] ** 2 + v[:, 1] ** 2)
            c1, c2, c3 = X[:, 1] >= a[1], X[:, 1] < b[1], e[0] * w[:, 1] > e[1] * w[:, 0]
            s = np.where((c1 & c2 & c3) | (~c1 & ~c2 & ~c3), -s, s)
        return s * np.sqrt(d)
    return g


def platte(poly, axis, a, b, e=.01):
    """Umriss in der Ebene quer zu axis, gezogen von a bis b, Kantenrundung e. Ebene: x -> (y, z), y -> (x, z), z -> (x, y)"""
    p = np.array(poly, F)
    ij = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[axis]
    g, m, h = flaeche(p), (a + b) / 2, (b - a) / 2
    lo, hi = np.zeros(3, F), np.zeros(3, F)
    lo[axis], hi[axis] = a, b
    lo[list(ij)], hi[list(ij)] = p.min(0), p.max(0)

    def f(P):
        d, z = g(P[:, ij]) + F(e), np.abs(P[:, axis] - F(m)) - F(h - e)
        return np.minimum(np.maximum(d, z), 0) + np.hypot(np.maximum(d, 0), np.maximum(z, 0)) - F(e)
    return S(f, lo, hi)


def eben(p, n):
    """Halbraum: innen liegt entgegen n"""
    n = V3(n) / np.linalg.norm(n)
    c = float(V3(p) @ n)
    return S(lambda P: (P @ n) - F(c), (-60,) * 3, (60,) * 3)


def zug(prof, axis, st):
    """Karosserie-Zug: Querschnitt wandert entlang axis. prof(t) liefert (Mitte_u, Mitte_v, Halbbreite, Halbhöhe, Eckigkeit), st = (von, bis).
    Der Querschnitt ist ein Superoval, die Abstände sind genähert."""
    u, w = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[axis]
    a, b = st
    T = np.linspace(a, b, 129)
    K = np.array([prof(float(t)) for t in T], F)
    lo, hi = np.zeros(3, F), np.zeros(3, F)
    lo[axis], hi[axis] = a, b
    lo[u], hi[u] = (K[:, 0] - K[:, 2]).min(), (K[:, 0] + K[:, 2]).max()
    lo[w], hi[w] = (K[:, 1] - K[:, 3]).min(), (K[:, 1] + K[:, 3]).max()

    def f(P):
        t = np.clip(P[:, axis], a, b)
        cu, cv, ru, rv, n = (np.interp(t, T, K[:, i]).astype(F) for i in range(5))
        x, y = np.abs(P[:, u] - cu) / ru, np.abs(P[:, w] - cv) / rv
        g = np.maximum(x ** n + y ** n, 1e-9) ** (1 / n)
        # Näherung über den Gradienten des Superovals
        m = np.maximum(g, 1e-4)
        gx, gy = (x / m) ** (n - 1) / ru, (y / m) ** (n - 1) / rv
        d = (g - 1) / np.maximum(np.hypot(gx, gy), 1e-4)
        e = np.abs(P[:, axis] - F((a + b) / 2)) - F((b - a) / 2)
        return np.maximum(d, e).astype(F)
    return S(f, lo, hi)


def alle(l, k=0.0):
    """viele Formen vereinigen"""
    l = list(l)
    while len(l) > 1:
        l = [l[i].u(l[i + 1], k) if i + 1 < len(l) else l[i] for i in range(0, len(l), 2)]
    return l[0]


# Rauschen --------------------------------------------------------------------------------------------
_P = np.random.RandomState(7).permutation(512).astype(np.int64)
_P = np.concatenate([_P, _P])
_G = np.random.RandomState(8).uniform(-1, 1, 512).astype(F)


def rausch(P, s=1.0, seed=0):
    """Wertrauschen -1 … 1, s Felder je Meter (Zahl oder je Achse)"""
    Q = P * np.asarray(s, F) + F(seed * 17.31 + 100)
    I = np.floor(Q).astype(np.int64)
    f = (Q - I).astype(F)
    f = f * f * f * (f * (f * 6 - 15) + 10)
    I &= 511

    def h(a, b, c):
        return _G[_P[_P[_P[(I[:, 0] + a) & 511] + ((I[:, 1] + b) & 511)] + ((I[:, 2] + c) & 511)] & 511]
    x, y, z = f[:, 0], f[:, 1], f[:, 2]
    L = lambda a, b, t: a + (b - a) * t
    return L(L(L(h(0, 0, 0), h(1, 0, 0), x), L(h(0, 1, 0), h(1, 1, 0), x), y), L(L(h(0, 0, 1), h(1, 0, 1), x), L(h(0, 1, 1), h(1, 1, 1), x), y), z)


def fbm(P, s=1.0, n=3, seed=0):
    a, o, t = 1.0, 0, 0
    for k in range(n):
        o = o + rausch(P, np.asarray(s, F) * 2.03 ** k, seed + k) * a
        t += a
        a *= .5
    return o / F(t)


def stufe(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# Netz ------------------------------------------------------------------------------------------------
def grad(s, P, e):
    """Richtung der Oberfläche aus vier Proben"""
    k = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], F)
    n = sum(s(P + q * F(e))[:, None] * q for q in k)
    return n / np.maximum(_len(n), 1e-9)[:, None]


def netz(s, h, lip=1.0):
    """Marching Cubes nur dort, wo die Oberfläche verläuft. h Zellgrösse, lip: so viel stärker als 1 ändert sich der Abstand je Meter."""
    from skimage.measure import marching_cubes
    lo, hi = s.lo - 2.5 * h, s.hi + 2.5 * h
    B = 8
    nb = np.ceil((hi - lo) / (h * B)).astype(int)
    ax = [lo[i] + (np.arange(nb[i]) + .5 - .5 / B) * h * B for i in range(3)]
    C = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3).astype(F)
    d = np.concatenate([s(C[i:i + 400000]) for i in range(0, len(C), 400000)])
    near = np.abs(d) < h * B * .95 * lip + h
    n = nb * B
    vol = np.repeat(np.repeat(np.repeat(np.where(d > 0, F(1), F(-1)).reshape(nb), B, 0), B, 1), B, 2)
    idx = np.argwhere(near.reshape(nb))
    o = np.stack(np.meshgrid(*[np.arange(B)] * 3, indexing="ij"), -1).reshape(-1, 3)
    mask = np.zeros(n, bool)
    for i in range(0, len(idx), 900):
        g = (idx[i:i + 900, None, :] * B + o[None]).reshape(-1, 3)
        vol[g[:, 0], g[:, 1], g[:, 2]] = s((lo + g * h).astype(F))
        mask[g[:, 0], g[:, 1], g[:, 2]] = True
    V, T, _, _ = marching_cubes(vol, 0.0, mask=mask, allow_degenerate=False)
    V = (lo + V * h).astype(F)
    T = T[:, ::-1].astype(np.int32)
    for _ in range(2):
        V = V - np.clip(s(V), -h, h)[:, None] * grad(s, V, h * .5) * F(.9)
    # Umlaufsinn prüfen
    a, b, c = V[T[:2000, 0]], V[T[:2000, 1]], V[T[:2000, 2]]
    if np.einsum("ij,ij->", np.cross(b - a, c - a), grad(s, (a + b + c) / 3, h)) < 0:
        T = T[:, ::-1].copy()
    return V, T
