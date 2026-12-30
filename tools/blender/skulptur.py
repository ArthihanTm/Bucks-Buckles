"""Biberskulptur aufbereiten: python tools/blender/skulptur.py <datei.glb>

Die Vorlage ist eine reine Form ohne Farbe, Skelett und Teilung (1,26 Mio. Dreiecke). Dieses Skript
  1. wirft Einschlüsse im Innern weg und bringt sie auf Spielmass (1,20 m mit Helm, x rechts, y vorwärts, z hoch),
  2. trennt sie in benannte Teile: von Saatpunkten aus wächst jedes Teil bis zur nächsten Kerbe,
  3. legt den seitlich eingerollten Schwanz gerade nach hinten, damit er an seinen Gelenken schwingen kann,
  4. verkleinert das Netz und legt es als tools/blender/quelle/biber.npz ab. biber.py baut daraus die vier Figuren.
Die Saatpunkte stehen als Bildpunkte je Ansicht in quelle/biber_saat.json.
"""
import json, math, sys
from pathlib import Path
import numpy as np
import scipy.sparse as sp
import scipy.sparse.csgraph as cg
from scipy.spatial import cKDTree  # noqa: F401  (auch für biber.py)
import ctypes
import meshoptimizer as mo
from meshoptimizer._loader import lib as _molib
import bpy  # noqa: F401  (mathutils kommt mit bpy)
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HIER = Path(__file__).resolve().parent / "quelle"
HOCH, ZIEL = 1.20, 200000
# Wo ein Saatpunkt liegen darf: verhindert Treffer auf etwas, das im Bild davor steht
ORT = {k: lambda p: abs(p[0]) < .335 and .40 < p[2] < .76 for k in ("streifen", "weste", "saum", "brust")}
ORT |= dict(handschuh=lambda p: abs(p[0]) > .40, stulpe=lambda p: abs(p[0]) > .33, arm=lambda p: abs(p[0]) > .19 and p[2] > .42, schwanz=lambda p: p[1] < -.12 and p[2] < .47, guertel=lambda p: .33 < p[2] < .49 and abs(p[0]) < .36, bauch=lambda p: abs(p[0]) < .36 and p[2] < .42)


# Das Paket gibt die Argumenttypen dieser Funktion nicht an, ohne sie nimmt ctypes keine Kommazahl entgegen
_f, _u, _z = ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_uint), ctypes.c_size_t
_molib.meshopt_simplifyWithAttributes.argtypes = [_u, _u, _z, _f, _z, _z, _f, _z, _f, _z, ctypes.POINTER(ctypes.c_ubyte), _z, ctypes.c_float, ctypes.c_uint, _f]
_molib.meshopt_simplifyWithAttributes.restype = _z


def lesen(pfad):
    b = Path(pfad).read_bytes()
    n = int.from_bytes(b[12:16], "little")
    j, o = json.loads(b[20:20 + n]), 28 + n
    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        t, k = {5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]], {"VEC3": 3, "SCALAR": 1}[a["type"]]
        return np.frombuffer(b, t, a["count"] * k, o + v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, k)
    p = j["meshes"][0]["primitives"][0]
    P, T = acc(p["attributes"]["POSITION"]).astype(float), acc(p["indices"]).reshape(-1, 3).astype(int)
    _, l = cg.connected_components(kanten(T, len(P))[1], directed=False)
    haupt = l == np.bincount(l).argmax()   # nur die Hülle, zwei Einschlüsse im Innern sieht niemand
    P, T = teilnetz(P, T, haupt[T[:, 0]])[:2]
    P = np.c_[-P[:, 0], P[:, 2], P[:, 1] - P[:, 1].min()]
    return P * (HOCH / P[:, 2].max()), T


def kanten(T, n):
    E = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0)
    A = sp.coo_matrix((np.ones(len(E) * 2), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (n, n)).tocsr()
    return E, A


def verfeinern(V, T, m):
    """Kanten über m Metern halbieren: auf glatten Flächen ist die Vorlage so grob, dass Teilgrenzen dort ausfransen"""
    while True:
        E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
        U, inv = np.unique(E, axis=0, return_inverse=True)
        lang = np.linalg.norm(V[U[:, 0]] - V[U[:, 1]], axis=1) > m
        if not lang.any():
            return V, T
        mid = np.full(len(U), -1)
        mid[lang] = len(V) + np.arange(lang.sum())
        V = np.concatenate([V, V[U[lang]].mean(1)])
        x, y, z = mid[inv.reshape(3, -1)]
        a, b, c = T.T
        k = (x >= 0) * 1 + (y >= 0) * 2 + (z >= 0) * 4
        o = [T[k == 0]]
        for f in range(3):   # reihum drehen, damit jeder Fall nur einmal beschrieben ist
            i = k == 1
            o += [np.c_[a, x, c][i], np.c_[x, b, c][i]]
            i = k == 3
            o += [np.c_[a, x, c][i], np.c_[x, y, c][i], np.c_[x, b, y][i]]
            a, b, c, x, y, z = b, c, a, y, z, x
            k = (x >= 0) * 1 + (y >= 0) * 2 + (z >= 0) * 4
        i = k == 7
        o += [np.c_[a, x, z][i], np.c_[x, b, y][i], np.c_[z, y, c][i], np.c_[x, y, z][i]]
        T = np.concatenate(o)


def gewichte(V, T, daemm=None):
    """Kotangens-Gewichte und Punktflächen: so fliesst etwas über die Fläche, egal wie fein sie geteilt ist"""
    n, W, m = len(V), [], np.zeros(len(V))
    for i in range(3):
        a, b, c = T[:, i], T[:, (i + 1) % 3], T[:, (i + 2) % 3]
        u, v = V[b] - V[a], V[c] - V[a]
        fl = np.linalg.norm(np.cross(u, v), axis=1)
        m += np.bincount(a, fl / 6, n)
        W.append(sp.coo_matrix((np.clip((u * v).sum(1) / np.maximum(fl, 1e-12), .05, 4) / 2, (b, c)), (n, n)))
    W = sum(W).tocoo()
    if daemm is not None:
        W.data *= np.exp(-3 * (daemm[W.row] + daemm[W.col]))
    W = W.tocsr()
    return W + W.T, np.maximum(m, 1e-12)


def loesen(H, B, Y, runden, tol=0.):
    """Vorkonditionierte konjugierte Gradienten, alle Spalten zugleich"""
    d = 1 / H.diagonal()
    r = B - H @ Y
    z = d[:, None] * r
    p, rz = z.copy(), (r * z).sum(0)
    e = rz * tol
    for _ in range(runden):
        q = H @ p
        al = rz / np.maximum((p * q).sum(0), 1e-30)
        Y += al * p
        r -= al * q
        z = d[:, None] * r
        n2 = (r * z).sum(0)
        if (n2 < e).all():
            break
        p = z + n2 / np.maximum(rz, 1e-30) * p
        rz = n2
    return Y


def waerme(V, T, X, weite, daemm):
    """Werte über die Fläche verlaufen lassen, Weite in Metern. daemm: Punkte, über die wenig fliesst"""
    W, m = gewichte(V, T, daemm)
    H = sp.diags(m) + weite ** 2 * (sp.diags(np.asarray(W.sum(1)).ravel()) - W)
    return loesen(H, m[:, None] * X, X.copy(), 60)


def teilnetz(V, T, wahl):
    T = T[wahl]
    u, i = np.unique(T, return_inverse=True)
    return V[u], i.reshape(-1, 3), u


def normalen(V, T):
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    N = np.stack([np.bincount(T.ravel(), np.repeat(f[:, k], 3), len(V)) for k in range(3)], 1)
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-20)[:, None]


def talwert(V, N, M):
    """Wie weit liegt ein Punkt unter dem Mittel seiner Umgebung: positiv im Tal, negativ am Grat"""
    o, Q = [], V
    for k in range(1, 31):
        Q = M @ Q
        if k in (6, 30):
            o.append(((Q - V) * N).sum(1))
    return o


def teilen(V, T):
    J = json.loads((HIER / "biber_saat.json").read_text())
    E, A = kanten(T, len(V))
    M = sp.diags(1 / np.asarray(A.sum(1)).ravel()) @ A
    N = normalen(V, T)
    t1, t2 = talwert(V, N, M)
    baum = BVHTree.FromPolygons(V.tolist(), T.tolist())
    def treffer(a, px, py):
        w, h, sc, z, x, R = J["ansichten"][a]
        w, h = math.radians(w), math.radians(h)
        v = np.array((-math.sin(w) * math.cos(h), math.cos(w) * math.cos(h), math.sin(h)))
        re = np.array((-math.cos(w), -math.sin(w), 0))
        o = re * x + (0, 0, z) + re * (px - R / 2) / R * sc - np.cross(v, re) * (py - R / 2) / R * sc + v * 4
        return baum.ray_cast(Vector(o), Vector(-v))[2]
    namen, quelle, wer = list(J["saat"]), [], []
    for i, k in enumerate(namen):
        for a, l in J["saat"][k].items():
            for x, y in l:
                f = treffer(a, x, y)
                if f is not None and ORT.get(k, lambda p: True)(V[T[f][0]]):
                    quelle.append(T[f][0]), wer.append(i)
    # Wege über Täler sind teuer: die Grenze liegt dort, wo zwei Teile aneinanderstossen
    tal = np.maximum(np.clip(t1 / .0010, 0, 1.5), np.clip(t2 / .0040, 0, 1.2))
    L = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1) * (1 + 1500 * ((tal[E[:, 0]] + tal[E[:, 1]]) / 2) ** 2)
    G = sp.coo_matrix((L, (E[:, 0], E[:, 1])), A.shape).tocsr()
    _, _, src = cg.dijkstra(G, directed=False, indices=np.array(quelle), min_only=True, return_predecessors=True)
    m = np.zeros(len(V), int)
    m[quelle] = wer
    lab = m[src]
    fest = np.isin(lab, [namen.index(k) for k in ("auge", "zahn", "nase", "schnauze")])
    X = np.zeros((len(V), len(namen)))   # Ränder glätten: Zugehörigkeit verläuft wie Wärme, danach entscheidet der grösste Anteil
    X[np.arange(len(V)), lab] = 1
    lab = np.where(fest, lab, waerme(V, T, X, .005, np.clip(tal, 0, 1)).argmax(1))
    # Unterm Arm berühren sich Weste und Fell ohne Kerbe: was um die Achse des Arms liegt, gehört zum Arm
    we = np.isin(lab, [namen.index(k) for k in ("saum", "weste", "streifen", "guertel")])
    for s in (-1, 1):
        a, b = np.array((s * .24 + .008, .082, .650)), np.array((s * .46 + .008, .138, .485))
        u = np.clip((V - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1.2)
        d = np.linalg.norm(V - a - u[:, None] * (b - a), axis=1)
        lab[we & (u > .28) & ((d < .080) | (np.abs(V[:, 0] - .008) > .338))] = namen.index("arm")
    for _ in range(3):   # kleine Inseln gehören zum Nachbarn
        for i in range(len(namen)):
            w = np.flatnonzero(lab == i)
            if not len(w):
                continue
            _, c = cg.connected_components(A[w][:, w], directed=False)
            z = np.bincount(c)
            for k in np.flatnonzero(z < max(60, z.max() * .03)):
                p = w[c == k]
                r = lab[np.unique(A[p].indices)]
                r = r[r != i]
                if len(r):
                    lab[p] = np.bincount(r).argmax()
    # Füsse enden in Knöchelhöhe, nicht an einer Kerbe
    b, fu = namen.index("bauch"), namen.index("fuss")
    unten = V[:, 2] < .088 + .006 * np.sin(np.arctan2(V[:, 1], np.abs(V[:, 0]) - .17) * 3)
    lab[lab == fu] = b
    lab[(lab == b) & unten & (V[:, 1] > -.2)] = fu
    haar = [V[T[treffer(*q)]].mean(0) for q in J["haar"]]
    return namen, lab, np.clip(np.where(t1 > 0, t1 / .0011, t1 / .0009), -1, 1), haar


def schwanz_gerade(V, T, w, ring):
    """Der Schwanz liegt in der Vorlage seitlich eingerollt am Boden. Ein glattes Längsfeld (0 am Ansatz, 1 an der Spitze) gibt seine Querschnitte, die gerade nach hinten neu aufgereiht werden. Form und Schuppen bleiben."""
    k, n = np.flatnonzero(w), 60
    nr = np.full(len(V), -1)
    nr[k] = np.arange(len(k))
    P, S = V[k], nr[T[w[T].all(1)]]
    E, _ = kanten(S, len(k))
    g = cg.dijkstra(sp.coo_matrix((np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1), (E[:, 0], E[:, 1])), (len(k),) * 2).tocsr(), directed=False, indices=np.flatnonzero(ring[k]), min_only=True)
    spitze = np.linalg.norm(P - P[g.argmax()], axis=1) < .030
    W, _ = gewichte(P, S)
    fest, frei = ring[k] | spitze, ~(ring[k] | spitze)
    f = np.where(spitze, 1., 0)
    H = sp.diags(np.asarray(W.sum(1)).ravel()) - W + sp.eye(len(k)) * 1e-9
    f[frei] = loesen(H[frei][:, frei].tocsr(), -(H[frei][:, fest] @ f[fest])[:, None], g[frei][:, None] / g.max(), 4000, 1e-16)[:, 0]
    # gleich lange Scheiben: das Feld erst nach Weglänge, dann nach der Mittellinie eichen
    s = f
    for _ in range(3):
        gr = np.quantile(s, np.linspace(0, 1, n + 1)) if _ == 0 else np.linspace(s.min(), s.max(), n + 1)
        i = np.clip(np.searchsorted(gr, s, "right") - 1, 0, n - 1)
        q = np.maximum(np.bincount(i, minlength=n), 1)
        C = np.stack([np.bincount(i, P[:, a], n) for a in range(3)], 1) / q[:, None]
        m = np.bincount(i, s, n) / q
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
        s = np.interp(s, m, L)
    m = L
    for _ in range(24):
        C[1:-1] = C[1:-1] * .5 + (C[:-2] + C[2:]) * .25
    t = np.gradient(C, m, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    # breite Richtung im flachen Teil messen und drehfrei bis zum runden Ansatz mitführen
    a = int(n * .72)
    q = P[np.abs(s - m[a]) < m[-1] * .06] - C[a]
    q = q - np.outer(q @ t[a], t[a])
    B = np.zeros((n, 3))
    B[a] = np.linalg.svd(q[::max(1, len(q) // 3000)], full_matrices=False)[2][0]
    for r in (range(a - 1, -1, -1), range(a + 1, n)):
        for j in r:
            e = B[j + 1] if j < a else B[j - 1]
            e = e - (e @ t[j]) * t[j]
            B[j] = e / np.linalg.norm(e)
    if B[a] @ np.cross(t[a], (0, 0, 1.)) < 0:
        B = -B
    an = np.clip(m / (m[-1] * .34), 0, 1)[:, None]
    an = an * an * (3 - 2 * an)
    hang = np.radians(np.interp(m / m[-1], (0, .2, .45, .7, 1), (-58, -44, -20, -4, 6)))
    t2 = t * (1 - an) + np.stack([0 * hang, -np.cos(hang), np.sin(hang)], 1) * an
    t2 /= np.linalg.norm(t2, axis=1)[:, None]
    C2 = C[0] + np.r_[np.zeros((1, 3)), np.cumsum((t2[1:] + t2[:-1]) / 2 * np.diff(m)[:, None], axis=0)]
    C2[:, 0] *= 1 - an[:, 0]
    B2 = B * (1 - an) + np.array((-1., 0, 0)) * an
    B2 -= (B2 * t2).sum(1)[:, None] * t2
    B2 /= np.linalg.norm(B2, axis=1)[:, None]
    F = lambda M: np.stack([np.interp(s, m, M[:, a]) for a in range(3)], 1)
    eins = lambda M: M / np.linalg.norm(M, axis=1)[:, None]
    tt, b = eins(F(t)), eins(F(B))
    q = P - F(C)
    u, v, w_ = (q * b).sum(1), (q * np.cross(tt, b)).sum(1), (q * tt).sum(1)
    x = s / m[-1]
    print("Schwanz", m[-1].round(3), "Breite", [float(np.ptp(u[np.abs(x - a) < .02]).round(3)) for a in (.1, .3, .5, .7, .9)], "Dicke", [float(np.ptp(v[np.abs(x - a) < .02]).round(3)) for a in (.1, .3, .5, .7, .9)], "schräg", np.abs(w_).max().round(3), "Breitenrichtung", B[0].round(2), B[-1].round(2))
    tt, b = eins(F(t2)), eins(F(B2))
    platt = np.clip((x - .16) / .40, 0, 1)
    platt = platt * platt * (3 - 2 * platt)   # eine Spur breiter und flacher: von hinten soll man sofort eine Biberkelle sehen
    u, v = u * (1 + .22 * platt), v * (1 - .30 * platt)
    V = V.copy()
    V[k] = F(C2) + b * u[:, None] + np.cross(tt, b) * v[:, None] + tt * w_[:, None]
    return V, k


def verkleinern(V, T, lab, ziel, extra=(), fehler=1.0, gewicht=.35, N=None, mass=None):
    """Netz ausdünnen, Teilgrenzen bleiben als Naht erhalten. Gibt Punkte (als Nummern der Vorlage), Dreiecke und Teil je Dreieck zurück.
    lab: Teil je Punkt oder je Dreieck, mass: verzerrte Lagen, nach denen der Fehler zählt (grösser = feiner)"""
    if len(lab) == len(T):
        fl = lab
    else:
        a, b, c = lab[T].T
        fl = np.where(b == c, b, a)
    k, i = np.unique(T.ravel().astype(np.int64) * 64 + np.repeat(fl, 3), return_inverse=True)
    P, N = (V if mass is None else mass)[k // 64].astype(np.float32), (normalen(V, T) if N is None else N)[k // 64].astype(np.float32)
    at = np.ascontiguousarray(np.concatenate([N, *[e[k // 64][:, None] for e in extra]], 1).astype(np.float32))
    ziel_ = np.zeros(T.size, np.uint32)
    n = mo.simplify_with_attributes(ziel_, i.reshape(-1).astype(np.uint32), np.ascontiguousarray(P), at, np.full(at.shape[1], gewicht, np.float32), None, target_index_count=ziel * 3, target_error=fehler)
    t = ziel_[:n].reshape(-1, 3).astype(int)
    u, t = np.unique(t, return_inverse=True)
    t = t.reshape(-1, 3)
    return k[u] // 64, t, (k[u] % 64)[t[:, 0]]


if __name__ == "__main__":
    V, T = verfeinern(*lesen(sys.argv[1]), .0035)
    namen, lab, tal, haar = teilen(V, T)
    print(len(V), {k: int((lab == i).sum()) for i, k in enumerate(namen)})
    V = V - (.008, .10, 0)   # Körperachse in den Ursprung
    haar = np.array(haar) - (.008, .10, 0)
    s = lab == namen.index("schwanz")
    _, A = kanten(T, len(V))
    V, _ = schwanz_gerade(V, T, s, s & (np.asarray(A @ (~s).astype(float)).ravel() > 0))
    u, t, fl = verkleinern(V, T, lab, ZIEL, (tal,), gewicht=.15)
    N = normalen(V, T)[u]
    lo, hi = V[u].min(0), V[u].max(0)
    ziel = Path(sys.argv[2]) if len(sys.argv) > 2 else HIER / "biber.npz"
    np.savez_compressed(ziel, V=np.round((V[u] - lo) / (hi - lo) * 65535).astype(np.uint16), lo=lo, hi=hi, N=np.round(N * 127).astype(np.int8), T=t.astype(np.uint32), teil=fl.astype(np.uint8), tal=np.round(tal[u] * 127).astype(np.int8), haar=haar.astype(np.float32), namen=np.array(namen))
    print(ziel, len(u), "Punkte", len(t), "Dreiecke", ziel.stat().st_size // 1024, "KB")
