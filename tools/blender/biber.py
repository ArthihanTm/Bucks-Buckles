"""Vier Biber aus einer Skulptur.

Die Grundform ist die Biberskulptur des Auftraggebers (quelle/biber.npz, aufbereitet von skulptur.py): eine reine
Form ohne Farbe, Skelett und bewegliche Teile. Hier bekommt sie Werkstoffe, Knochen bis in die Finger, Augen mit
Lidern, abnehmbaren Helm, wackelnde Zähne und vier Charaktere. Alle Masse in Metern, x rechts, y vorwärts, z hoch.
"""
from kit import *
from kit import _R
import skulptur as sk
from mathutils.bvhtree import BVHTree
from scipy.interpolate import RBFInterpolator
from scipy.spatial import Delaunay
from skimage.measure import points_in_poly

_z = np.load(sk.HIER / "biber.npz")
NAME = [str(n) for n in _z["namen"]]
_, _e, _i = np.unique(_z["V"], axis=0, return_index=True, return_inverse=True)   # Punkte an Teilgrenzen liegen doppelt ab: hier wieder ein Netz
_t = _i.reshape(-1)[_z["T"].astype(int)]
_g = (_t[:, 0] != _t[:, 1]) & (_t[:, 1] != _t[:, 2]) & (_t[:, 0] != _t[:, 2])
ROH = dict(V=(_z["V"] / 65535 * (_z["hi"] - _z["lo"]) + _z["lo"])[_e], N=(_z["N"] / 127)[_e], T=_t[_g], teil=_z["teil"].astype(int)[_g], tal=(_z["tal"] / 127)[_e], haar=_z["haar"].astype(float))


def st(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def punkte(name, seite=0):
    P = ROH["V"][np.unique(ROH["T"][np.isin(ROH["teil"], [NAME.index(n) for n in name.split()])])]
    return P[P[:, 0] * seite > 0] if seite else P


# Knochen ------------------------------------------------------------------------------------------------
SCHULTER = np.array((.232, -.018, .650))
AUGE, AUGR = np.array((.0655, .1525, .9347)), .0545


def handrahmen(s):
    """Lage der Hand aus der Skulptur: Handgelenk und Achsen Fingerrichtung (nach aussen gezählt), Daumen, Handrücken"""
    c, h = punkte("stulpe", s).mean(0), punkte("handschuh", s)
    n = np.linalg.svd(h - h.mean(0), full_matrices=False)[2][2]
    n *= np.sign(-n[0] * s)   # zeigt aus der Handfläche zum Körper
    d = h.mean(0) - c
    d -= n * (d @ n)
    d /= np.linalg.norm(d)
    return c + d * .02, np.stack([d * s, np.cross(d, n) * s, -n], 1), c


BONES = {  # Name: (Elternteil, Ursprung)
    "hips": ("", 0, 0, .24), "spine": ("hips", 0, 0, .40), "head": ("spine", 0, -.01, .68), "helmet": ("head", 0, -.01, 1.02), "teeth": ("head", 0, .235, .795),
}
DREH = {}   # Ruhedrehung eines Knochens als Achsen in Spalten, sonst gerade
for _f, _s in (("L", -1), ("R", 1)):
    _H, _A, _ = handrahmen(_s)
    _im = lambda x, y, z: tuple(_H + _A @ np.array((_s * x, y, z)))   # Punkt im Handraum: Fingerrichtung, Daumen, Handrücken
    BONES |= {
        "pup" + _f: ("head", _s * AUGE[0], AUGE[1], AUGE[2]), "lid" + _f: ("head", _s * AUGE[0], AUGE[1], AUGE[2]), "brow" + _f: ("head", _s * .073, .185, .998), "cheek" + _f: ("head", _s * .19, .13, .80),
        "arm" + _f: ("spine", _s * SCHULTER[0], SCHULTER[1], SCHULTER[2]), "fore" + _f: ("arm" + _f, *_H), "hand" + _f: ("arm" + _f, *_H),
        "grip" + _f: ("hand" + _f, *_im(.122, 0, .042)), "tip" + _f: ("grip" + _f, *_im(.176, 0, .034)), "thumb" + _f: ("hand" + _f, *_im(.052, .055, .028)),
        "leg" + _f: ("hips", _s * .15, .02, .22), "foot" + _f: ("leg" + _f, _s * .17, .0, .075),
    }
    DREH |= {k + _f: _A for k in ("hand", "grip", "tip", "thumb")}
BONES |= {"tail1": ("hips", 0, -.27, .335), "tail2": ("tail1", 0, -.62, .150)}
NAMES = list(BONES)
RAHMEN = {s: handrahmen(s) for s in (-1, 1)}


def skin(p):
    """Gewichte je Zone. Die Zone steht im Etikett des Bauteils: ein Knochenname hängt starr, sonst mischt die Zone nach Lage."""
    V, G = p["B"].astype(float), np.array(p["G"])
    W = np.zeros((len(V), len(NAMES)))
    k = {n: i for i, n in enumerate(NAMES)}
    x, y, z, s = np.abs(V[:, 0]), V[:, 1], V[:, 2], np.where(V[:, 0] < 0, 0, 1)
    seite = lambda n: np.array((k[n + "L"], k[n + "R"]))[s]
    i = np.arange(len(V))
    rumpf = st(.34, .54, z)   # Hüfte und Brust teilen sich den Leib nach Höhe, damit Weste, Gurt und Fell gemeinsam gehen
    for g in np.unique(G):
        w = G == g
        j = i[w]
        if g in k:
            W[j, k[g]] = 1
        elif g == "rumpf":
            W[j, k["spine"]], W[j, k["hips"]] = rumpf[w], 1 - rumpf[w]
        elif g == "kopf":
            h = st(.672, .735, z[w])
            c = np.exp(-(((x[w] - .20) / .085) ** 2 + ((y[w] - .14) / .11) ** 2 + ((z[w] - .81) / .075) ** 2)) * .8 * h
            W[j, k["head"]], W[j, k["spine"]] = h - c, 1 - h
            W[j, seite("cheek")[w]] += c
        elif g == "bein":
            b = (1 - st(.10, .27, z[w])) * st(.0, .055, x[w])
            f = 1 - st(.065, .125, z[w])
            W[j, k["spine"]], W[j, k["hips"]] = rumpf[w] * (1 - b), (1 - rumpf[w]) * (1 - b)
            W[j, seite("leg")[w]] = b * (1 - f)
            W[j, seite("foot")[w]] = b * f
        elif g == "schwanz":
            a, b = st(-.225, -.33, y[w]), st(-.50, -.74, y[w])
            W[j, k["spine"]], W[j, k["hips"]], W[j, k["tail1"]], W[j, k["tail2"]] = (1 - a) * rumpf[w], (1 - a) * (1 - rumpf[w]), a * (1 - b), a * b
        elif g == "arm":
            for si, sg in ((0, -1), (1, 1)):
                m = s[w] == si
                H, A, c = RAHMEN[sg]
                S = SCHULTER * (sg, 1, 1)
                u = ((V[w][m] - S) @ (H - S)) / ((H - S) @ (H - S))
                a, f = st(-.02, .30, u), np.clip((u - .15) / .62, 0, 1)
                q = j[m]
                W[q, k["spine"]], W[q, k["hips"]] = (1 - a) * rumpf[w][m], (1 - a) * (1 - rumpf[w][m])
                W[q, k["arm" + "LR"[si]]], W[q, k["fore" + "LR"[si]]] = a * (1 - f), a * f
        elif g == "hand":
            for si, sg in ((0, -1), (1, 1)):
                m = s[w] == si
                H, A, c = RAHMEN[sg]
                L = (V[w][m] - H) @ A * (sg, 1, 1)
                q, f = j[m], "LR"[si]
                d = st(.045, .082, L[:, 1]) * st(.025, .055, L[:, 0]) * (1 - st(.125, .142, L[:, 0]))
                e = st(.106, .140, L[:, 0]) * (1 - d)
                t = st(.158, .196, L[:, 0] + .026 * st(-.05, -.08, L[:, 1])) * e
                o = .7 * st(.0, -.055, L[:, 0]) * (1 - d) * (1 - e)   # die Stulpe biegt sich mit dem Unterarm
                W[q, k["thumb" + f]], W[q, k["grip" + f]], W[q, k["tip" + f]], W[q, k["hand" + f]], W[q, k["fore" + f]] = d, e - t, t, 1 - d - e - o, o
        else:
            raise KeyError(g)
    o = np.argsort(-W, 1)[:, :4]
    w = np.take_along_axis(W, o, 1)
    q = np.round(w / w.sum(1, keepdims=True) * 255)
    q[:, 0] += 255 - q.sum(1)
    return o.astype(np.uint8), (q / 255).astype(F)


# Charaktere ---------------------------------------------------------------------------------------------
# Die Skulptur schaut grimmig. Prokurist bleibt so, die andern drei bekommen ihr Gemüt über Augen, Brauen, Backen und Zähne.
# braue: (Neigung innen hoch +, Höhe, Dicke, Länge)
ART = [
    dict(name="Prokurist", auge=1.05, braue=(.0, .001, 1.0, 1.0), backe=.95, bauch=.94, ohr=.95, zahn="gerade", pupille=.025),
    dict(name="Klatscher", auge=1.42, braue=(.56, .013, .74, .90), backe=1.07, bauch=1.0, ohr=1.22, zahn="luecke", pupille=.027),
    dict(name="Gleichmut", auge=1.18, braue=(.34, -.002, 1.12, 1.06), backe=1.10, bauch=1.09, ohr=1.0, zahn="lang", pupille=.026),
    dict(name="Pfropf", auge=1.28, braue=(.66, .003, 1.12, 1.08), backe=1.0, bauch=.98, ohr=1.08, zahn="splitter", pupille=.024),
]


def augmitte(q, s):
    return np.array((s * (AUGE[0] + .010 * (q["auge"] - 1)), AUGE[1], AUGE[2] + .016 * (q["auge"] - 1)))


def verformer(q):
    """Sanfte Verformung der ganzen Skulptur, überall stetig"""
    def f(P):
        P = P.copy()
        x, y, z = P.T
        s = np.where(x < 0, -1., 1.)
        # Backen und Bauch
        b = np.exp(-(((np.abs(x) - .21) / .10) ** 2 + ((y - .10) / .16) ** 2 + ((z - .80) / .09) ** 2))
        P[:, 0] *= 1 + (q["backe"] - 1) * b * 1.2
        b = st(.06, .22, z) * (1 - st(.50, .68, z)) * st(-.12, .20, y) * (1 - st(.28, .345, np.abs(x)))
        P[:, 1] += (y + .05) * (q["bauch"] - 1) * b
        # Ohren
        c = np.stack([s * .196, 0 * x - .112, 0 * x + .955], 1)
        d = P - c
        r = np.linalg.norm(d / (.052, .075, .062), axis=1)
        P += d * ((q["ohr"] - 1) * (1 - st(.85, 1.5, r)) * st(.150, .185, np.abs(x)))[:, None]
        # Augen: Umgebung wächst mit, damit Lidrand und Fältchen der Skulptur bleiben
        c = np.where(s[:, None] < 0, augmitte(dict(auge=1), -1), augmitte(dict(auge=1), 1))
        d = P - c
        r = np.linalg.norm(d / (.056, .085, .060), axis=1)
        w = 1 - st(.85, 2.1, r)
        P += d * ((q["auge"] - 1) * w)[:, None] + (augmitte(q, 1) - augmitte(dict(auge=1), 1)) * np.stack([s, s * 0 + 1, s * 0 + 1], 1) * w[:, None]
        return P
    return f


def verformen(f, P, N):
    """Punkte und Normalen durch f schicken, Normalen über die Ableitung"""
    h = 1e-4
    J = np.stack([(f(P + e) - f(P - e)) / (2 * h) for e in np.eye(3) * h], 2)   # Spalten: Ableitung nach x, y, z
    n = np.stack([np.cross(J[:, :, 1], J[:, :, 2]), np.cross(J[:, :, 2], J[:, :, 0]), np.cross(J[:, :, 0], J[:, :, 1])], 2)
    M = np.einsum("ijk,ik->ij", n, N)
    return f(P), M / np.linalg.norm(M, axis=1)[:, None]


# Netzarbeit ---------------------------------------------------------------------------------------------
class Form:
    """Die Skulptur einer Figur: Punkte, Normalen, Dreiecke, Teil je Dreieck, Kerbtiefe"""
    def __init__(self, q):
        self.V, self.N = verformen(verformer(q), ROH["V"], ROH["N"])
        self.T, self.teil, self.tal = ROH["T"], ROH["teil"].copy(), ROH["tal"]
        self.haar = verformer(q)(ROH["haar"])
        self.baum = BVHTree.FromPolygons(self.V.tolist(), self.T.tolist())

    def auf(self, p, d, h=0.0):
        """Vom Punkt p in Richtung d auf die Haut fallen, h darüber stehen bleiben. Gibt Punkt und Normale."""
        o, n = self.baum.ray_cast(Vector(p), Vector(d))[:2]
        if o is None:
            o, n = self.baum.find_nearest(Vector(p))[:2]
        n = np.array(n)
        n = n if n @ np.array(d, float) < 0 else -n
        return np.array(o) + n * h, n

    def nah(self, p, h=0.0):
        o, _, i, _ = self.baum.find_nearest(Vector(p))
        n = self.N[self.T[i]].mean(0)
        n /= np.linalg.norm(n)
        return np.array(o) + n * h, n

    def ist(self, *n):
        return np.isin(self.teil, [NAME.index(k) for k in n])


_form = {}


def form(t):
    if t not in _form:
        _form[t] = Form(ART[t])
    return _form[t]


def rand(T):
    """Randkanten eines Netzausschnitts, gerichtet wie ihre Dreiecke"""
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    k = E[:, 0].astype(np.int64) << 32 | E[:, 1]
    return E[~np.isin(k, E[:, 1].astype(np.int64) << 32 | E[:, 0])]


def decke(V, N, T, w, senke=0.0):
    """Unter einem beweglichen Teil geht die Haut weiter: Loch der Dreiecke w glatt überspannen, senke drückt die Mitte ein.
    Gibt (neue Punkte, neue Normalen, Dreiecke) zurück, die am Rand die alten Punkte benutzen."""
    t = T[w]
    u = np.unique(t)
    r = np.zeros(len(V), bool)
    r[rand(t)] = True
    innen = u[~r[u]]
    nr = np.full(len(V), -1)
    nr[u] = np.arange(len(u))
    W, _ = sk.gewichte(V[u], nr[t])
    H = (sk.sp.diags(np.asarray(W.sum(1)).ravel()) - W).tocsr() + sk.sp.eye(len(u)) * 1e-9
    a, b = nr[innen], nr[u[r[u]]]
    X = sk.loesen(H[a][:, a], -(H[a][:, b] @ V[u][b]), V[u][a].copy(), 800, 1e-14)
    if senke:
        d = sk.cKDTree(V[u][b]).query(X)[0]
        X = X - N[u[r[u]]].mean(0) / np.linalg.norm(N[u[r[u]]].mean(0)) * (senke * st(0, .016, d))[:, None]
    neu = np.arange(len(V))
    neu[innen] = len(V) + np.arange(len(innen))
    t2 = neu[t]
    V2 = np.concatenate([V, X])
    M = sk.normalen(V2, t2)
    return X, M[len(V):], t2


def kragen(V, N, T, d, tief):
    """Den offenen Rand eines beweglichen Teils um tief in Richtung d verlängern, damit beim Bewegen keine Kante in der Luft steht"""
    E = rand(T)
    u = np.unique(E)
    nr = np.full(len(V), -1)
    nr[u] = len(V) + np.arange(len(u))
    a, b = E.T
    return np.concatenate([V, V[u] + np.array(d, float) * tief]), np.concatenate([N, N[u]]), np.concatenate([T, np.c_[a, nr[a], b], np.c_[b, nr[a], nr[b]]])


def ausschnitt(f, w):
    u, t = np.unique(f.T[w], return_inverse=True)
    return f.V[u], f.N[u], t.reshape(-1, 3), f.tal[u]


def linien(f, a, b, tief, takt=.007):
    """Grenzen zwischen den Teilen a und b als glatte Linien, um tief nach a hinein versetzt und auf die Haut gelegt. Für Nähte."""
    A, B = f.ist(*a), f.ist(*b)
    g = lambda w: np.sort(np.concatenate([f.T[w][:, [0, 1]], f.T[w][:, [1, 2]], f.T[w][:, [2, 0]]]), 1)
    ka, kb = [np.unique(e[:, 0].astype(np.int64) << 32 | e[:, 1]) for e in (g(A), g(B))]
    E = np.intersect1d(ka, kb)
    E = np.stack([E >> 32, E & 0xffffffff], 1)
    nb = {}
    for x, y in E:
        nb.setdefault(x, []).append(y), nb.setdefault(y, []).append(x)
    mitte = f.V[f.T[A]].mean(1)
    baum = sk.cKDTree(mitte)
    offen, out = set(map(tuple, E.tolist())), []
    while offen:
        x, y = next(iter(offen))
        weg = [x, y]
        offen.discard((x, y))
        for _ in range(2):   # in beide Richtungen verfolgen
            while True:
                n = [k for k in nb[weg[-1]] if tuple(sorted((weg[-1], k))) in offen]
                if not n:
                    break
                offen.discard(tuple(sorted((weg[-1], n[0]))))
                weg.append(n[0])
            weg.reverse()
        P = f.V[weg]
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        if d[-1] < .06:
            continue
        n = max(8, int(d[-1] / takt))
        P = np.stack([np.interp(np.linspace(0, d[-1], n), d, P[:, k]) for k in range(3)], 1)
        zu = weg[0] == weg[-1]
        for _ in range(10):
            Q = np.roll(P[:-1], 1, 0) * .25 + P[:-1] * .5 + np.roll(P[:-1], -1, 0) * .25 if zu else None
            P = np.concatenate([Q, Q[:1]]) if zu else np.concatenate([P[:1], P[1:-1] * .5 + (P[:-2] + P[2:]) * .25, P[-1:]])
        o = []
        for i in range(n):
            tn = P[(i + 1) % n if not zu else (i + 1) % (n - 1)] - P[i - 1 if i or not zu else n - 2] if 0 < i < n - 1 or zu else P[min(i + 1, n - 1)] - P[max(i - 1, 0)]
            _, no = f.nah(P[i])
            si = np.cross(no, tn)
            si /= max(np.linalg.norm(si), 1e-9)
            j = baum.query_ball_point(P[i], .016)
            q = mitte[j].mean(0) - P[i] if j else si
            si *= np.sign(si @ q) or 1
            o.append(f.nah(P[i] + si * tief + no * .004, .0006)[0])
        out.append(np.array(o))
    return out


# Werkstoffe und Zonen je Teil: (Werkstoff, Zone in skin, Ton)
STOFF = dict(kopf=("fur", "kopf"), schnauze=("fur", "kopf"), nase=("nose", "kopf"), mund=("mouth", "head"), arm=("fur", "arm"), bauch=("fur", "bein"), brust=("fur", "rumpf"),
             weste=("vest", "rumpf"), saum=("vestfutter", "rumpf"), streifen=("reflect", "rumpf"), guertel=("leder", "rumpf"), schlaufe=("dark", "rumpf"), schnalle=("chrome", "rumpf"), mulde=("dunkel", "rumpf"), knopf=("red", "rumpf"),
             stulpe=("glove", "hand"), handschuh=("glove", "hand"), fuss=("tail", "bein"), schwanz=("tail", "schwanz"))


def hell(P):
    """Bauch, Brust, Kinn, Augenhöhlen und Ohrinneres sind heller, mit weichem Übergang in den Haarspitzen"""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    e = lambda c, r: np.sqrt(((x - c[0]) / r[0]) ** 2 + ((y - c[1]) / r[1]) ** 2 + ((z - c[2]) / r[2]) ** 2)
    k = np.minimum.reduce([e((0, .33, .36), (.235, .28, .235)), e((0, .26, .60), (.14, .16, .13)), e((0, .24, .74), (.165, .12, .085))])
    return np.clip(.95 - (k - .74) * 1.5, .10, .95)


def armlage(P):
    """Lage am Arm: Anteil von der Schulter (0) zum Handgelenk (1) und das Lot von der Achse zum Punkt"""
    s = np.where(P[:, 0] < 0, -1, 1)[:, None]
    m = s * (1, 0, 0) + (0, 1, 1)
    S, e = SCHULTER * m, (RAHMEN[1][0] - SCHULTER) * m
    u = ((P - S) * e).sum(1) / (e * e).sum(1)
    return u, P - S - e * u[:, None]


def achsel(f):
    """In der Skulptur ist der Arm bis zur Mitte mit der Weste verwachsen. Hier bekommt der Arm seine Innenseite und die Weste ihren Stoff darunter, sonst klafft beides beim Heben."""
    arm, leibt = np.zeros(len(f.V), bool), np.zeros(len(f.V), bool)
    arm[f.T[f.ist("arm")]] = True
    leibt[f.T[f.ist("brust", "weste", "saum", "streifen", "guertel", "bauch", "kopf")]] = True
    nu, nw = seg_(12, 6), seg_(18, 9)
    for s in (-1, 1):
        hier = f.V[:, 0] * s > 0
        S, H = SCHULTER * (s, 1, 1), RAHMEN[s][0]
        e = H - S
        x = e / np.linalg.norm(e)
        y = np.array((0, 1, 0)) - x * x[1]
        y /= np.linalg.norm(y)
        z = np.cross(x, y)
        P = f.V[arm & hier]
        u, lot = armlage(P)
        w, rad = np.arctan2(lot @ z, lot @ y), np.linalg.norm(lot, axis=1)
        # Umfang des Arms je Stelle, fehlende Winkel aus den Nachbarn: gewichtetes Mittel auf dem abgewickelten Schlauch
        U = np.linspace(-.06, .80, nu + 1)
        a = np.arange(nw) * 2 * np.pi / nw
        Q, M = [], []
        for u0 in U:
            r_ = []
            for a0 in a:
                da = np.abs((w - a0 + np.pi) % (2 * np.pi) - np.pi)
                g = np.exp(-(da / .30) ** 2 - ((u - u0) / .06) ** 2) + 1e-7 * np.exp(-(da / 1.4) ** 2 - ((u - u0) / .25) ** 2)
                r_.append(min((g @ rad) / g.sum(), .082) - .0055)
            for a0, rr in zip(a, r_):
                n = y * math.cos(a0) + z * math.sin(a0)
                Q.append(S + e * u0 + n * rr * (1 - .30 * st(.74, .82, u0))), M.append(n)
        T = [t for j in range(nu) for i in range(nw) for t in ((j * nw + i, j * nw + (i + 1) % nw, (j + 1) * nw + i), (j * nw + (i + 1) % nw, (j + 1) * nw + (i + 1) % nw, (j + 1) * nw + i))]
        T = np.array(T)
        Q, M = np.array(Q), np.array(M)
        n_ = np.cross(Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]])
        T = np.where(((n_ * M[T[:, 0]]).sum(1) < 0)[:, None], T[:, ::-1], T)
        teil(Q, M, T, "fur", "arm", K=hell(Q))
        # Weste unter dem Arm: Stoff entlang der echten Randlinie der verwachsenen Stelle, innen glatt gespannt
        E = np.sort(f.T[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), 1)
        an = np.repeat(f.ist("arm"), 3)
        ab = np.repeat(f.ist("brust", "weste", "saum", "streifen", "guertel", "bauch", "kopf"), 3)
        key = E[:, 0].astype(np.int64) * len(f.V) + E[:, 1]
        E = np.array([divmod(int(k), len(f.V)) for k in np.intersect1d(key[an], key[ab])])
        E = E[hier[E[:, 0]]]
        nb = {}
        for i, j in E:
            nb.setdefault(i, []).append(j), nb.setdefault(j, []).append(i)
        beste, offen = [], set(nb)
        while offen:   # längste Randkette
            o = min(offen, key=lambda i: (len(nb[i]), i))
            kette = [o]
            offen.discard(o)
            while (w_ := [j for j in nb[kette[-1]] if j in offen]):
                kette.append(w_[0]), offen.discard(w_[0])
            beste = max(beste, kette, key=len)
        L = f.V[beste]
        for _ in range(6):   # Zittern der Randlinie glätten
            L = (np.roll(L, 1, 0) + 2 * L + np.roll(L, -1, 0)) / 4
        L = L[::seg_(5, 12)]
        m_ = L[:, 1:].mean(0)
        d_ = L[:, 1:] - m_
        L = np.c_[L[:, 0] - s * .0025, m_ + d_ * (1 + .004 / np.maximum(np.linalg.norm(d_, axis=1), .02))[:, None]]   # etwas unter den Rand schieben
        flaeche = RBFInterpolator(L[:, 1:], L[:, 0], smoothing=1e-6, kernel="thin_plate_spline")
        g_ = .013 if DET[0] >= 1 else .032
        gy, gz = np.meshgrid(np.arange(L[:, 1].min(), L[:, 1].max(), g_), np.arange(L[:, 2].min(), L[:, 2].max(), g_), indexing="ij")
        G = np.c_[gy.ravel(), gz.ravel()]
        G = G[points_in_poly(G, L[:, 1:]) & (sk.cKDTree(L[:, 1:]).query(G)[0] > g_ * .6)]
        X = np.concatenate([L, np.c_[flaeche(G), G]])
        T = Delaunay(X[:, 1:]).simplices
        T = T[points_in_poly(X[T].mean(1)[:, 1:], L[:, 1:])]
        c = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]])
        T = np.where((c[:, 0] * s < 0)[:, None], T[:, ::-1], T)
        teil(X, sk.normalen(X, T), T, "vest", "rumpf", K=.5)


def leib(q, t):
    """Alles, was in einem Stück bleibt: ausdünnen, einfärben, ablegen"""
    f = form(t)
    nr = {n: i for i, n in enumerate(NAME)}
    nr["mund"] = len(NAME)
    V, N, tal, T, teil = [f.V], [f.N], [f.tal], [], []
    n = len(f.V)
    lab = f.teil.copy()
    lab[f.ist("ohr")] = nr["kopf"]
    weg = f.ist("braue", "zahn", "helm", "kamm", "auge")
    T.append(f.T[~weg]), teil.append(lab[~weg])
    for w, wohin, senke in ((f.ist("braue"), "kopf", 0), (f.ist("zahn"), "mund", .030)):
        for s in ((-1, 1) if wohin == "kopf" else (0,)):
            i = w & (f.V[f.T[:, 0], 0] * s > 0) if s else w
            X, M, t2 = decke(f.V, f.N, f.T, i, senke)
            t2 = np.where(t2 >= len(f.V), t2 - len(f.V) + n, t2)
            V.append(X), N.append(M), tal.append(np.zeros(len(X)))
            n += len(X)
            T.append(t2), teil.append(np.full(len(t2), nr[wohin]))
    V, N, tal, T, teil = [np.concatenate(a) for a in (V, N, tal, T, teil)]
    # Gesicht, Hände und Weste feiner als Rücken und Beine: der Fehler wird dort in einem gestreckten Raum gemessen
    k = 1 + .55 * st(.72, .78, V[:, 2]) * st(-.05, .16, V[:, 1])
    mass = (V - (0, 0, .8)) * k[:, None]
    u, t_, l = sk.verkleinern(V, T, teil, 27000 if DET[0] >= 1 else 6200, (tal,), gewicht=.30 if DET[0] >= 1 else .16, N=N, mass=mass)
    # An der Grenze zum Rumpf bewegen sich Arm, Kopf und Schwanz genau wie der Rumpf, sonst reisst dort die Naht. Der Ankerpunkt rückt dafür gegen die Grenze.
    mit = lambda *k: np.isin(teil, [nr[x] for x in k])
    leibt = np.zeros(len(V), bool)
    leibt[T[mit("brust", "weste", "saum", "streifen", "guertel", "bauch")]] = True
    abst = {}
    for name in ("arm", "kopf", "schwanz"):
        g = np.zeros(len(V), bool)
        g[T[mit(name)]] = True
        g &= leibt
        if name == "arm":   # nur die Schulter sitzt fest. Weiter unten liegt der Arm bloss an der Weste an
            g &= armlage(V)[0] < .06
        abst[name] = sk.cKDTree(V[g])
    ohr = np.zeros(len(V), bool)
    ohr[f.T[f.ist("ohr")]] = True
    for name, i in nr.items():
        w = l == i
        if name not in STOFF or not w.any():
            continue
        a, b = np.unique(t_[w], return_inverse=True)
        P, tl = V[u[a]], tal[u[a]]
        m, zone = STOFF[name]
        if name in ("stulpe", "handschuh") and t == 0:
            m = "rubber"
        if name == "arm":   # das Ende verschwindet schmal in der Stulpe
            uu, lot = armlage(P)
            P = P - lot * (.30 * st(.74, .82, uu))[:, None]
        B = P.copy()
        if name in abst:
            d = abst[name].query(P)[0]
            if name == "arm":
                for s in (-1, 1):
                    c, e = SCHULTER * (s, 1, 1), RAHMEN[s][0] - SCHULTER * (s, 1, 1)
                    j = P[:, 0] * s > 0
                    uu = (P[j] - c) @ e / (e @ e)
                    B[j] += np.outer(np.minimum(uu, -.02 + 6 * d[j]) - uu, e)
            elif name == "kopf":
                B[:, 2] = np.minimum(P[:, 2], .672 + 1.8 * d)
            else:
                B[:, 1] = np.maximum(P[:, 1], -.225 - 1.4 * d)
        ton = hell(P) if m == "fur" else .5
        if name == "kopf":
            o_ = ohr[u[a]]
            ton = np.where(o_, .12 + .8 * st(.25, .75, N[u[a]][:, 1]), ton)
        if name == "schnauze":
            ton = np.full(len(P), .93)
        if name == "fuss":
            ton = .62
        teil_(P, N[u[a]], b.reshape(-1, 3), m, zone, tl, ton, B)
    return f


def teil_(P, N, T, m, zone, tal, ton, B=None):
    """Kerben der Skulptur werden zu Vertiefung, Grate zu Abrieb"""
    grat = .30 if m in ("hat", "hatrot", "chrome", "tail") else .16 if m in ("fur", "braue") else .07   # Stoff und Leder verblassen nur eine Spur, Lack platzt
    return teil(P, N, T, m, zone, W=np.clip(.5 - np.maximum(tal, 0) * .32 + np.maximum(-tal, 0) * grat, .1, .82), K=ton, B=B)


# Kopfteile ----------------------------------------------------------------------------------------------
def eikorp(c, r, m, nu=22, nv=14, tag="", ton=.5, rot=None):
    """Ellipsoid mit exakten Normalen"""
    nu, nv = seg_(nu, 6), seg_(nv, 4)
    c, r, V, N, T = np.array(c, float), np.array(r, float), [], [], []
    R = _R(rot)
    for j in range(nv + 1):
        a = -math.pi / 2 + math.pi * j / nv
        for i in range(nu):
            b = 6.283185 * i / nu
            u = np.array((math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a)))
            V.append(R @ (u * r) + c)
            n = u / r
            N.append(R @ (n / np.linalg.norm(n)))
    for j in range(nv):
        for i in range(nu):
            a, b = j * nu + i, j * nu + (i + 1) % nu
            if j:
                T.append((a, b, b + nu))
            if j < nv - 1:
                T.append((a, b + nu, a + nu))
    return teil(V, N, T, m, tag, K=ton)


def kappe(c, r, w, m, tag, achse=(0, 1, 0), ringe=5, seg=20, ton=.5, versatz=(0, 0)):
    """Kugelkappe: Pupille, Glanzlicht. w halber Öffnungswinkel"""
    ringe, seg = max(2, seg_(ringe, 2)), seg_(seg, 7)
    a0 = np.array((math.sin(versatz[0]), 1, math.sin(versatz[1])))
    A = richt(a0 / np.linalg.norm(a0))
    N = [A[:, 1]] + [A[:, 1] * math.cos(w * i / ringe) + (A[:, 2] * math.cos(b) + A[:, 0] * math.sin(b)) * math.sin(w * i / ringe) for i in range(1, ringe + 1) for b in np.arange(seg) * 2 * math.pi / seg]
    N = np.array(N)
    T = [(0, 1 + i, 1 + (i + 1) % seg) for i in range(seg)]
    for k in range(ringe - 1):
        a = 1 + k * seg
        T += [q for i in range(seg) for q in ((a + i, a + seg + i, a + seg + (i + 1) % seg), (a + i, a + seg + (i + 1) % seg, a + (i + 1) % seg))]
    return teil(np.array(c) + N * r, N, T, m, tag, K=ton)


def gesicht(q, t, f):
    fein = DET[0] >= 1
    for s, F_ in ((-1, "L"), (1, "R")):
        c, r = augmitte(q, s), AUGR * q["auge"]
        eikorp(c, (r, r, r), "white", 26, 18, "head", .5)
        w = q["pupille"] * 1.10 / AUGR
        kappe(c, r + .0011, w, "black", "pup" + F_, ringe=4, seg=22)
        kappe(c, r + .0024, w * .30, "white", "pup" + F_, ringe=2, seg=10, versatz=(w * .36, w * .42))
        if fein:
            kappe(c, r + .0024, w * .15, "white", "pup" + F_, ringe=1, seg=8, versatz=(-w * .42, -w * .34))
        # Lid: Schale um den Augapfel mit weichem Rand
        rl, nu, nv = r + .0042, seg_(18, 8), seg_(11, 5)
        P, M, T = [], [], []
        for j in range(nv + 1):
            e = -.02 + 2.30 * j / nv
            for i in range(nu + 1):
                a = -1.45 + 2.9 * i / nu
                n = np.array((math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)))
                P.append(c + n * rl), M.append(n)
        T = [z for j in range(nv) for i in range(nu) for z in ((j * (nu + 1) + i, (j + 1) * (nu + 1) + i, j * (nu + 1) + i + 1), (j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i, (j + 1) * (nu + 1) + i + 1))]
        teil(P, M, np.array(T), "fur", "lid" + F_, K=.30)
        strang([c + np.array((math.sin(a), math.cos(a), -.02)) * (rl - .0012) for a in np.linspace(-1.40, 1.40, 13)], .0040, "fur", 6, "lid" + F_, ton=.22)
        # Braue: aus der Skulptur gelöst, je Gemüt anders gestellt
        P, M, T, tl = ausschnitt(f, f.ist("braue") & (f.V[f.T[:, 0], 0] * s > 0))
        n0 = len(P)
        P, M, T = kragen(P, M, T, (0, -1, 0), .026)
        m = P[:n0].mean(0)
        dreh, hoch, dick, lang = q["braue"]
        R = _R((0, s * dreh, 0))
        d = (P - m) @ R   # in den Brauenraum, dort Dicke und Länge
        d = ((P - m) * (lang, 1.10, dick)) @ R.T
        P2 = m + d + (0, .004 + .10 * max(hoch, 0), hoch)
        M2 = (M / (lang, 1.10, dick)) @ R.T
        M2 /= np.linalg.norm(M2, axis=1)[:, None]
        tl = np.r_[tl, np.zeros(len(P) - n0)]
        u, t_, _ = sk.verkleinern(P2, T, np.zeros(len(T), int), 560 if fein else 110, N=M2, gewicht=.2)
        teil_(P2[u], M2[u], t_, "braue", "brow" + F_, tl[u], .5)
        if q["name"] == "Pfropf" and fein:   # zottig: ein paar Haare stehen ab
            for a, l in ((-.034, .015), (-.014, .018), (.012, .017), (.038, .021)):
                o = m + np.array((a * lang, 0, .008 * dick)) @ R.T + (0, .012, hoch + .004)
                strang([o, o + ((s * .5 + a * 6) * l, .30 * l, .40 * l), o + ((s * 1.1 + a * 12) * l, .35 * l, .50 * l)], [.0070, .0050, .0009], "braue", 5, "brow" + F_, sm=2, ton=.6, ende="plan")
    # Zähne
    P, M, T, tl = ausschnitt(f, f.ist("zahn"))
    n0 = len(P)
    P, M, T = kragen(P, M, T, (0, -1, 0), .022)
    oben, z = P[:, 2].max(), P[:, 2]
    if q["zahn"] == "lang":
        P[:, 2] = oben - (oben - z) * 1.24
    elif q["zahn"] == "luecke":
        c = P[T].mean(1)[:, 0]
        w = np.abs(c) > .0035
        T = T[w]
        P[:, 0] += np.where(P[:, 0] < 0, -1, 1) * .0045
    elif q["zahn"] == "splitter":   # einer abgebrochen, zackig
        w = P[:, 0] > .001
        k = .7475 + .0085 * np.abs(((P[:, 0] * 46) % 1) * 2 - 1)
        P[:, 2] = np.where(w, np.maximum(z, k + (z - .72) * .04), z)
    u, t_, _ = sk.verkleinern(P, T, np.zeros(len(T), int), 620 if fein else 120, N=M, gewicht=.25)
    tl = np.r_[tl, np.zeros(len(P) - n0)]
    teil_(P[u], M[u], t_, "tooth", "teeth", tl[u], .5 + .35 * st(.80, .75, P[u][:, 2]))
    if fein:   # Haarpunkte auf den Höckern der Skulptur
        for p in f.haar:
            o, n = f.nah(p)
            eikorp(o + n * .0006, (.0040, .0040, .0040), "braue", 7, 5, "head", .4)


def helm(q, t, f):
    fein = DET[0] >= 1
    w = f.ist("helm", "kamm")
    P, M, T, tl = ausschnitt(f, w)
    l = (f.teil[w] == NAME.index("kamm")).astype(int)
    u, t_, l = sk.verkleinern(P, T, l, 5400 if fein else 1150, (tl,), N=M, gewicht=.30 if fein else .16)
    for i, m in ((0, "hat"), (1, "hatrot")):
        a, b = np.unique(t_[l == i], return_inverse=True)
        teil_(P[u[a]], M[u[a]], b.reshape(-1, 3), m, "helmet", tl[u[a]], .5)
    eikorp((0, -.015, .925), (.176, .196, .168), "fur", 20, 12, "head", .2)   # Schädel, wenn der Helm abhebt
    if not fein:
        return
    o, n = f.auf((0, .7, 1.062), (0, -1, 0), .0006)   # Firmenzeichen vorn auf dem Kamm: zwei Zähne
    B = richt((0, 0, 1), n)
    for s in (-1, 1):
        klotz(o + np.array((s * .0098, 0, 0)) + n * .001, (.0165, .005, .027), "tooth", (math.atan2(n[2], n[1]), 0, 0), .0022, tag="helmet")
    if t == 3:   # Pflaster auf der Delle
        o, n = f.auf((.30, .22, 1.20), (-.75, -.45, -.62), .0012)
        A = richt((.35, .2, 1), n)
        for d in (-1, 1):
            strang([o + A[:, 0] * x * .034 + A[:, 2] * x * d * .024 - n * abs(x) ** 2 * .006 for x in (-1, -.5, 0, .5, 1)], 1, "sack", flach=(.020, .003), up=n, tag="helmet", ende="plan", ton=.7)


# Kleidung -----------------------------------------------------------------------------------------------
def naehte(f):
    if DET[0] < 1:
        return
    for a, b, tief, m in ((("streifen",), ("weste", "saum"), .0068, "garn"), (("saum",), ("weste", "streifen"), .0075, "garn"), (("stulpe",), ("handschuh",), .010, "garn")):
        zone = "hand" if a[0] == "stulpe" else "rumpf"
        for p in linien(f, a, b, tief):
            naht(p, m, .0135, .0085, .0021, n=lambda c: f.nah(c)[1], tag=zone)


def ruecken(f):
    """Werkzeughalter am Rücken, Lage gehört zur Aufhängung in beaver.ts"""
    p, n = f.auf((0, -1, .505), (0, 1, 0))
    y = p[1]
    klotz((0, y - .004, .505), (.176, .034, .150), "leder", (-.10, 0, 0), .010, tag="spine", ton=.35)
    klotz((0, y - .020, .505), (.128, .012, .104), "iron", (-.10, 0, 0), .003, tag="spine")
    for x in (-.070, .070):
        for z in (.448, .562):
            schraube((x, y - .021 + (z - .505) * .10, z), (0, -1, 0), .0085, "sechs", tag="spine")
    for k_, (lean, d) in enumerate(((-.62, .050), (.74, .110))):   # je zwei Schlaufen auf der Achse des Stiels
        a = np.array((-math.sin(lean), 0, math.cos(lean)))
        for k in (-.070, .070):
            c = np.array((0, y - d, .505)) + a * k
            A = richt(a)
            ring_ = [c + (A[:, 0] * math.cos(u) + A[:, 2] * math.sin(u)) * .036 for u in np.linspace(0, 6.283, 13)[:-1]]
            strang(ring_, 1, "belt", flach=(.024, .008), up=lambda p, c=c: p - c, closed=True, tag="spine")
            strang([c + (0, .030, 0), (c[0], y - .012, c[2])], .0095, "iron", 6, "spine")


def beiwerk(q, t, f):
    """Was die vier voneinander trennt, ausser dem Gesicht"""
    fein = DET[0] >= 1
    if t == 3:   # Pfropf hält zusammen, was hält: Klebeband um den Schwanz
        for y0, b in ((-.60, .046), (-.655, .040)):
            P = f.V[np.unique(f.T[f.ist("schwanz")])]
            w = P[np.abs(P[:, 1] - y0) < .02]
            c, r = (w.max(0) + w.min(0)) / 2, (w.max(0) - w.min(0)) / 2
            R = [f.auf(c + np.array((math.cos(a) * .3, 0, math.sin(a) * .3)), (-math.cos(a), 0, -math.sin(a)), .0035)[0] for a in np.linspace(0, 6.283, 25)[:-1]]
            strang(R, 1, "sack", flach=(b, .004), up=lambda p, c=c: p - c, closed=True, tag="schwanz", ton=.65, sm=1)
        if fein:
            strang([R[4], R[4] + (.012, -.012, .030), R[4] + (.030, -.012, .036)], 1, "sack", flach=(.036, .003), up=(0, .3, 1), tag="schwanz", ton=.8, sm=2, ende="plan")
    if t == 0 and fein:   # Prokurist: Namensschild, gerade ausgerichtet
        o, n = f.auf((.150, 1, .560), (0, -1, 0), .003)
        B = (math.atan2(n[2], n[1]), 0, -math.atan2(n[0], n[1]))
        klotz(o, (.070, .006, .040), "chrome", B, .002, tag="spine"), klotz(o + n * .003, (.060, .003, .031), "paper", B, .001, tag="spine")
        for z, l in ((.007, .040), (-.005, .028)):
            klotz(o + n * .005 + (0, 0, z), (l, .0012, .0045), "ink", B, .0003, tag="spine")


def biber(t):
    q = ART[t]
    A = Asset(f"biber{t}")
    f = leib(q, t)
    achsel(f)
    for s, F_ in ((-1, "L"), (1, "R")):   # Schulterkugel füllt das Armloch, wenn der Arm hochgeht
        eikorp(SCHULTER * (s, 1, 1) + (s * -.004, 0, -.010), (.058, .058, .062), "fur", 12, 8, "arm" + F_, .15)
        H = RAHMEN[s][0]
        eikorp(H - (H - SCHULTER * (s, 1, 1)) * .10, (.050, .050, .050), "fur", 12, 8, "fore" + F_, .15)   # Handgelenk in der Stulpe
    eikorp((0, .02, .56), (.19, .16, .14), "fur", 14, 8, "spine", .15)
    gesicht(q, t, f)
    helm(q, t, f)
    naehte(f)
    ruecken(f)
    beiwerk(q, t, f)
    A.part("body")
    ao(A, .30)
    p = A.parts[0]   # Arme und Kopf bewegen sich: was in Ruhe verdeckt liegt, darf beim Heben nicht schwarz sein
    boden = {"rumpf": 95, "kopf": 95, "bein": 90, "schwanz": 90}
    p["A"] = np.maximum(p["A"], np.array([150 if g[:3] in ("arm", "for", "han") else boden.get(g, 0) for g in p["G"]], np.uint8))
    print(q["name"], len(A.parts[0]["T"]), "Dreiecke", len(A.parts[0]["V"]), "Punkte", flush=True)
    return A
