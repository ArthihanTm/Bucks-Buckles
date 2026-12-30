"""Bauhütte: Wände mit echten Öffnungen, Fenster in Laibungen, einzeln gelegte Ziegel, Fachwerk, Rinnen, Schilder.
Alles wird «von vorn» gebaut (Aussenseite zeigt nach -y) und mit `lage` an die richtige Wand gesetzt."""
from kit import *
from kit import _R
from natur import schnalle_, gurtring, rs, spaene, hash_


class lage:
    """with lage(o, yaw): alles darin Gebaute wird gedreht und verschoben. A: eigene Achsen als Spalten, f: freie Verformung V -> V"""
    def __init__(s, o=(0, 0, 0), yaw=0.0, A=None, f=None):
        c, n = math.cos(yaw), math.sin(yaw)
        s.A, s.o, s.f = np.array(A if A is not None else ((c, -n, 0), (n, c, 0), (0, 0, 1)), F), np.array(o, F), f

    def __enter__(s):
        s.k = len(CUR)

    def __exit__(s, *_):
        for d in CUR[s.k:]:
            V = d["V"] @ s.A.T + s.o
            d["N"] = d["N"] @ s.A.T
            d["V"] = s.f(V).astype(F) if s.f else V


WAND = {"vorn": 0.0, "rechts": math.pi / 2, "hinten": math.pi, "links": -math.pi / 2}


def seiten(w, d, c=(0, 0, 0)):
    """Lagen der vier Wände eines Baukörpers w x d um c: {Name: lage}, x läuft von aussen gesehen nach rechts"""
    return {n: lage((c[0] + x, c[1] + y, c[2]), WAND[n]) for n, x, y in (("vorn", 0, -d / 2), ("rechts", w / 2, 0), ("hinten", 0, d / 2), ("links", -w / 2, 0))}


def relief(c, s, m, f=.02, rot=0.0, ton=None, tag="", verj=1.0, W=None, A=None, frei=False):
    """Bauteil an der Wand: Quader ohne Rückseite, vorn mit umlaufender Fase. rot: Drehung in der Wandebene, verj: oben schmaler, frei: freistehend, also mit Rückseite"""
    w, d, h = (float(x) / 2 for x in s)
    f = 0 if DET[0] < .5 else min(f, w * .7, h * .7, d * 1.6)
    vs, ps = [], []
    for y, i in ((d, 0), (-d + f, 0), (-d, f)) if f else ((d, 0), (-d, 0)):
        for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            k = verj if z > 0 else 1
            vs.append((x * (w - i) * k, y, z * (h - i)))
    r = 2 if f else 1
    for k in range(r):
        for i in range(4):
            j = (i + 1) % 4
            ps.append((k * 4 + j, k * 4 + i, (k + 1) * 4 + i, (k + 1) * 4 + j))
    ps.append(tuple(r * 4 + i for i in (0, 1, 2, 3)))
    ps = [p[::-1] if k < len(ps) - 1 else p for k, p in enumerate(ps)]
    if frei:
        ps.append((3, 2, 1, 0))
    L = np.array(vs, F)
    B = A if A is not None else _R((0, rot, 0))
    Q = None
    if m in FASER:
        Q = L[:, [0, 2, 1]] if h >= w else L[:, [2, 0, 1]]
    return fertig(L @ np.asarray(B, F).T + np.asarray(c, F), ps, m, tag, crease=60, ton=T01(m) if ton is None else min(ton, .52) if DEFS[m].get("kind") == "lack" else ton, Q=Q, W=W)   # Fensterläden und Türen sind aus Holz, sie rosten nicht


def netzwand(u, v, m, hoehe=None, ton=None, loch=(), fern_=None, tag="", aus=lambda x, z: True):
    """Rechteckraster aus Schnittlinien, Zellen in Öffnungen entfallen. hoehe(x, z): Unebenheit nach aussen"""
    X, Z = np.meshgrid(u, v)
    y = -hoehe(X, Z) if hoehe else X * 0
    V = np.stack([X, y, Z], -1).reshape(-1, 3)
    if hoehe:
        e = .05
        N = np.stack([(hoehe(X + e, Z) - hoehe(X - e, Z)) / (2 * e) * -1, X * 0 - 1, (hoehe(X, Z + e) - hoehe(X, Z - e)) / (2 * e) * -1], -1).reshape(-1, 3)
        N /= np.linalg.norm(N, axis=1)[:, None]
    else:
        N = np.tile((0, -1, 0), (len(V), 1))
    n, T = len(u), []
    for j in range(len(v) - 1):
        for i in range(n - 1):
            x, z = (u[i] + u[i + 1]) / 2, (v[j] + v[j + 1]) / 2
            if any(abs(x - l[0]) < l[2] / 2 and abs(z - l[1]) < l[3] / 2 for l in loch) or not aus(x, z):
                continue
            a = j * n + i
            T += [(a, a + 1, a + n + 1), (a, a + n + 1, a + n)]
    return teil(V, N, T, m, tag, K=ton(V) if callable(ton) else ton)


def wand(x0, x1, z0, z1, m, loch=(), tief=.22, seed=0, uneben=.014, ton=None, raster=1.3):
    """Mauer von aussen: Öffnungen (x, z, breit, hoch) mit Laibung nach innen. Der Putz ist nie ganz eben."""
    nah = DET[0] >= 1
    def linien(a, b, q, r):
        s = {round(a, 3), round(b, 3)} | {round(x, 3) for x in q}
        s = sorted(s)
        if nah and r:
            o = []
            for p, n in zip(s, s[1:]):
                k = max(1, int(round((n - p) / r)))
                o += [p + (n - p) * i / k for i in range(k)]
            s = o + [s[-1]]
        return np.array(s, float)
    u = linien(x0, x1, [l[0] + g * l[2] / 2 for l in loch for g in (-1, 1)], raster)
    v = linien(z0, z1, [l[1] + g * l[3] / 2 for l in loch for g in (-1, 1)], raster)
    def h(X, Z):   # am Rand null, damit die Ecken schliessen
        r = np.clip(np.minimum(X - x0, x1 - X) / .8, 0, 1)
        return uneben * r * (np.sin(X * 1.7 + seed) * np.cos(Z * 1.3 + seed * 2) + .6 * np.sin(X * 3.1 - Z * 2.3 + seed))
    def wetter(V):   # Ton: oben unter dem Dach geschützt, unten und unter Fensterbänken angegriffen
        t = .42 + .22 * np.clip(1 - (V[:, 2] - z0) / 1.6, 0, 1) + .10 * np.sin(V[:, 0] * .9 + seed)
        for l in loch:
            t += .16 * np.exp(-((V[:, 0] - l[0]) / (l[2] * .5)) ** 2) * np.clip(1 - (l[1] - l[3] / 2 - V[:, 2]) / 1.4, 0, 1) * (V[:, 2] < l[1])
        return np.clip(t, 0, 1)
    netzwand(u, v, m, h if nah and uneben else None, ton or wetter, loch)
    for x, z, w, hh in (l[:4] for l in loch):
        a, b, c, d = x - w / 2, x + w / 2, z - hh / 2, z + hh / 2
        V = [(a, 0, c), (b, 0, c), (b, 0, d), (a, 0, d), (a, tief, c), (b, tief, c), (b, tief, d), (a, tief, d)]
        fertig(V, [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)][::1], m, ton=.4)


def giebel(x0, x1, z0, zs, m, xs=None, y=0.0, art="putz", seed=0):
    """Giebeldreieck. art «schalung»: senkrechte Bretter, unten rund ausgesägt wie ein Biberschwanz"""
    xs = (x0 + x1) / 2 if xs is None else xs
    top = lambda x: z0 + (zs - z0) * ((x - x0) / (xs - x0) if x < xs else (x1 - x) / (x1 - xs))
    if art == "putz" or DET[0] < 1:
        fertig([(x0, y, z0), (x1, y, z0), (xs, y, zs)], [(0, 1, 2)], m, ton=.42)
        return
    fertig([(x0, y + .02, z0), (x1, y + .02, z0), (xs, y + .02, zs)], [(0, 1, 2)], "dunkel")
    R, x = rs("schalung", seed, x0), x0 + .10
    while x < x1 - .12:
        w = min(R.uniform(.24, .34), x1 - .08 - x)
        a, b = top(x), top(x + w)
        if min(a, b) > z0 + .05:
            t, u = R.uniform(-.02, .03), z0 - .10 + R.uniform(-.02, .02)
            pts = [(x + .008, u + .10), (x + w * .22, u + .02), (x + w * .5, u), (x + w * .78, u + .02), (x + w - .008, u + .10), (x + w - .008, b)] + ([(xs, zs)] if x < xs < x + w else []) + [(x + .008, a)]
            blech(pts, 1, y - .045 - t * .4, y + .01, m, .010, ton=R.uniform(.1, .95))
        x += w


def sockel(x0, x1, z0, z1, y=0.0, m="feldstein", vor=.10, w=.72, seed=0, reihen=1):
    """Bruchsteine, jeder anders breit und verschieden weit vorstehend. Fern nur ein Band."""
    if DET[0] < 1:
        relief(((x0 + x1) / 2, y - vor / 2, (z0 + z1) / 2), (x1 - x0 + vor * 2, vor, z1 - z0), m, 0)
        return
    R = rs("sockel", seed, x0, reihen)
    fertig([(x0 - vor * .5, y - vor * .45, z0), (x1 + vor * .5, y - vor * .45, z0), (x1 + vor * .5, y - vor * .45, z1), (x0 - vor * .5, y - vor * .45, z1)], [(0, 1, 2, 3)], "dunkel" if m != "concrete" else m, ton=.2)
    hh = (z1 - z0) / reihen
    for r in range(reihen):
        x = x0 - vor
        while x < x1 + vor - .05:
            b = min(R.uniform(.62, 1.35) * w, x1 + vor - x)
            if x1 + vor - (x + b) < .22:
                b = x1 + vor - x
            q = vor * R.uniform(.85, 1.35)
            relief((x + b / 2, y - q / 2 + .02, z0 + hh * (r + .5) + R.uniform(-.012, .012)), (b - .022, q + .04, hh - .022), m, .035, R.uniform(-.012, .012), ton=R.uniform(.2, .85))
            x += b


def ecksteine(x, z0, z1, m="bank", h=.42, seed=0, y=0.0, d=.05, s=1, breit=(.52, .34)):
    """Eckquader im Wechsel lang und kurz. s: Richtung ins Wandinnere"""
    if DET[0] < 1:
        relief((x + s * .2, y - d / 2, (z0 + z1) / 2), (.42, d, z1 - z0), m, 0)
        return
    R, z, i = rs("ecke", seed, x), z0, 0
    while z < z1 - .1:
        q = min(h * R.uniform(.92, 1.08), z1 - z)
        w = breit[i % 2] * R.uniform(.94, 1.06)
        relief((x + s * (w / 2 - d), y - d / 2 + .01, z + q / 2), (w, d + .02 + R.uniform(0, .015), q - .018), m, .022, ton=R.uniform(.35, .65))
        z += q
        i += 1


def bank_(x, z, w, m="bank", y=0.0, d=.22, h=.11):
    """Fensterbank mit Gefälle und Tropfkante"""
    if m in FASER:
        brett((x - w / 2, y - d / 2 + .06, z), (x + w / 2, y - d / 2 + .06, z - .012), d + .1, h * .6, m, up=(0, -.10, 1), n=2, bogen=-.01)
    else:
        relief((x, y - d / 2 + .05, z), (w, d + .1, h), m, .025)


def pflanze(c, r, m="leaf2", n=16, bluete=None, seed=0, hang=0.0):
    """Kleines Blattbüschel für Kästen und Kübel"""
    R, c = rs("pflanze", seed, *np.round(c, 2)), np.asarray(c, float)
    nah = DET[0] >= 1
    drehteil([(0, -r * .45), (r * .72, -r * .1), (r * .55, r * .45), (0, r * .62)], m, 6, c, ton=.10, crease=90)
    V, N, T, K = [], [], [], []
    for i in range(n if nah else n // 4):
        a, h = R.uniform(0, 6.283), R.uniform(-.35 - hang, 1)
        d = np.array((math.cos(a) * math.sqrt(max(.05, 1 - h * h)), math.sin(a) * math.sqrt(max(.05, 1 - h * h)), h))
        t = d + np.array((0, 0, -.5 - hang)) + R.normal(0, .25, 3)
        t /= np.linalg.norm(t)
        w = np.cross(t, d)
        w /= max(np.linalg.norm(w), 1e-6)
        b, g, k = c + d * r * .62, r * R.uniform(.5, .8) * (1 if nah else 1.8), len(V)
        V += [b - t * g * .3, b + t * g * .3 - w * g * .4, b + t * g, b + t * g * .3 + w * g * .4]
        N += [d, d - w * .4, d + t * .3, d + w * .4]
        q = .28 + .34 * max(0, h) + R.uniform(-.1, .1)
        K += [q - .1, q, q + .2, q]
        T += [(k, k + 1, k + 2), (k, k + 2, k + 3)] if np.dot(np.cross(w, t), d) < 0 else [(k, k + 2, k + 1), (k, k + 3, k + 2)]
    N = np.array(N)
    V, T = np.array(V), np.array(T)
    f = np.einsum("ij,ij->i", np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), N[T[:, 0]]) < 0
    T[f] = T[f][:, ::-1]
    if nah:   # Blätter von hinten: gleiche weiche Normale, umgekehrte Wicklung, etwas dunkler
        T, V, N, K = np.concatenate([T, T[:, ::-1] + len(V)]), np.concatenate([V, V]), np.concatenate([N, N]), np.r_[K, np.array(K) - .10]
    teil(V, N / np.linalg.norm(N, axis=1)[:, None], T, m, K=np.clip(K, 0, 1))
    if bluete and nah:
        for i in range(max(3, n // 5)):
            a, h = R.uniform(0, 6.283), R.uniform(.1, .95)
            d = np.array((math.cos(a) * math.sqrt(1 - h * h), math.sin(a) * math.sqrt(1 - h * h), h))
            drehteil([(r * .20, .0), (r * .12, -r * .06), (0, r * .10)], bluete, 5, c + d * r * 1.02, d, ton=.5)


def laden_(x, z, w, h, m, art="lamelle", rot=0.0, y=0.0):
    """Klappladen: Rahmen mit Lamellen oder Bretter mit Z-Leiste"""
    A = _R((0, rot, 0))
    p = lambda a, b, c: (x + (A @ np.array((a, 0, c)))[0], y + b, z + (A @ np.array((a, 0, c)))[2])
    if DET[0] < 1:
        relief(p(0, -.03, 0), (w, .06, h), m, 0, rot)
        return
    if art == "lamelle":
        relief(p(0, -.018, 0), (w - .08, .036, h - .08), m, 0, rot, ton=.42)
        for q in (-1, 1):
            relief(p(q * (w / 2 - .035), -.035, 0), (.07, .07, h), m, .010, rot), relief(p(0, -.035, q * (h / 2 - .04)), (w - .14, .07, .08), m, .010, rot)
        n = max(5, int(h / .16))
        for i in range(n):
            zz = -h / 2 + .10 + (h - .2) * (i + .5) / n
            fertig([p(-w / 2 + .07, -.024, zz + .05), p(w / 2 - .07, -.024, zz + .05), p(w / 2 - .07, -.062, zz - .035), p(-w / 2 + .07, -.062, zz - .035), p(-w / 2 + .07, -.024, zz - .05), p(w / 2 - .07, -.024, zz - .05)], [(3, 2, 1, 0), (4, 5, 2, 3)], m, ton=.5)
    else:
        n = 3
        for i in range(n):
            relief(p((i - 1) * w / 3, -.02, rnd.uniform(-.02, .02)), (w / 3 - .012, .04, h), m, .008, rot, ton=rnd.uniform(.35, .65))
        for q in (-1, 1):
            relief(p(0, -.055, q * h * .32), (w * .92, .035, .10), m, .008, rot)
        relief(p(0, -.055, 0), (.09, .035, h * .60), m, .008, rot + math.atan2(w * .8, h * .56))
    for q in (-1, 1):   # Angel
        relief(p(-w / 2 + .02, -.05, q * h * .32), (.10, .045, .045), "iron", .008, rot, ton=.3)


def fenster(x, z, w, h, rahmen="post", bank="bank", licht=False, laden=None, kasten=False, fasche="bank", sprossen=(1, 1), vorhang="paper", tief=.22, art="lamelle", schief=0.0, gitter=False, bogen=False):
    """Fenster in seiner Laibung: Futter, Flügel mit Sprossen, Vorhang, Bank, Fasche. Gehört zu einer Öffnung gleicher Grösse in `wand`."""
    nah = DET[0] >= 1
    if not nah:
        relief((x, -.02, z), (w + .22, .10, h + .22), fasche or rahmen, 0), relief((x, -.05, z), (w, .06, h), rahmen, 0), relief((x, -.065, z), (w - .22, .05, h - .22), "stube" if licht else "glass", 0), relief((x, -.10, z - h / 2 - .06), (w + .34, .24, .12), bank, 0)
        if sprossen[0]:
            relief((x, -.075, z), (.07, .05, h - .2), rahmen, 0)
        if laden:
            for q in (-1, 1):
                laden_(x + q * (w / 2 + w * .27 + .08), z, w * .50, h + .06, laden)
        if kasten:
            relief((x, -.24, z - h / 2 + .02), (w + .1, .26, .24), "plank2", 0), pflanze((x - w * .22, -.26, z - h / 2 + .24), w * .24, "leaf2", 10, None, 1), pflanze((x + w * .22, -.26, z - h / 2 + .24), w * .24, "leaf2", 10, None, 2)
        return
    t, f = tief - .09, .085
    fertig([(x - w / 2, tief, z - h / 2), (x + w / 2, tief, z - h / 2), (x + w / 2, tief, z + h / 2), (x - w / 2, tief, z + h / 2)], [(0, 1, 2, 3)], "stube" if licht else "glass", ton=.5)
    for q in (-1, 1):
        relief((x + q * (w / 2 - f / 2), t + .02, z), (f, .12, h), rahmen, .012), relief((x, t + .02, z + q * (h / 2 - f / 2)), (w - f * 2, .12, f * (1.25 if q < 0 else 1)), rahmen, .012)
    nx, nz = sprossen
    for i in range(nx):
        relief((x + (i + 1) * w / (nx + 1) - w / 2, t + .03, z), (.055, .07, h - f * 2), rahmen, .010)
    for i in range(nz):
        relief((x, t + .035, z - h / 2 + h * ((i + 1) / (nz + 1) + (.12 if nz == 1 else 0))), (w - f * 2, .06, .045), rahmen, .008)
    if vorhang:   # links und rechts gerafft, nie symmetrisch
        for q in (-1, 1):
            b, o = w * rnd.uniform(.20, .34), h / 2 - f
            q0 = q * (w / 2 - f)
            P = [(q0, o), (q0 - q * b * 1.2, o), (q0 - q * b * 1.05, o - h * .28), (q0 - q * b * .45, o - h * .55), (q0 - q * b * .55, -o), (q0, -o)]
            V = [(x + a, tief - .012 - .02 * (i % 2), z + c) for i, (a, c) in enumerate(P)]
            fertig(V, [tuple(range(5, -1, -1)) if q < 0 else tuple(range(6))], vorhang, ton=.5)
            relief((x + q0 - q * b * .28, tief - .03, z + o - h * .56), (b * .62, .02, .035), "sand" if vorhang != "sand" else "rose", .004)
    if fasche:
        ff = .13
        for q in (-1, 1):
            relief((x + q * (w / 2 + ff / 2 - .005), -.025, z), (ff, .07, h + .02), fasche, .018, ton=rnd.uniform(.4, .6))
        if bogen:   # Stichbogen mit Schlussstein
            n = 5
            for i in range(n):
                a = (i - (n - 1) / 2) * .17
                R_ = (w + ff * 2) / (2 * math.sin(.17 * n / 2))
                relief((x + R_ * math.sin(a), -.03 - (.025 if i == n // 2 else 0), z + h / 2 + .10 + R_ * (math.cos(a) - math.cos(.17 * n / 2))), (R_ * .17 - .012, .08, .25 + (.06 if i == n // 2 else 0)), fasche, .02, a, ton=rnd.uniform(.35, .65))
        else:
            relief((x, -.03, z + h / 2 + ff / 2 + .005), (w + ff * 2 + .10, .08, ff + .03), fasche, .02)
    bank_(x, z - h / 2 - .045, w + .36, bank)
    if gitter:   # Sicherheit: Stäbe, einer verbogen
        for i in range(5):
            u = x - w / 2 + w * (i + .5) / 5
            strang([(u, -.10, z - h / 2 - .02), (u + (.09 if i == 3 else 0), -.13 if i == 3 else -.10, z), (u, -.10, z + h / 2 + .02)], .018, "iron", 5, ton=.35, sm=3 if i == 3 else 0)
        for q in (-.3, .3):
            relief((x, -.10, z + q * h), (w + .22, .02, .05), "iron", .005, ton=.35)
    if laden:
        b = w * .50
        laden_(x - w / 2 - .14 - b / 2, z, b, h + .04, laden, art, 0), laden_(x + w / 2 + .14 + b / 2, z - (.05 if schief else 0), b, h + .04, laden, art, schief)
    if kasten:
        zz = z - h / 2 + .04
        relief((x, -.26, zz), (w + .06, .28, .22), "plank2", .012, ton=rnd.uniform(.2, .8)), fertig([(x - w / 2, -.38, zz + .09), (x + w / 2, -.38, zz + .09), (x + w / 2, -.13, zz + .09), (x - w / 2, -.13, zz + .09)], [(0, 1, 2, 3)], "soil")
        for q in (-1, 1):
            relief((x + q * w * .36, -.26, zz - .02), (.05, .30, .26), "iron", .006, ton=.3)
        for i in range(3):
            pflanze((x + (i - 1) * w * .32, -.27, zz + .17 + .03 * (i % 2)), w * .185, ("leaf2", "leaf3", "leaf")[(i + int(abs(x) * 3)) % 3], 13, ("rose", "hatrot", "paper")[(i + int(z)) % 3], i, .3 * (i % 2))


def tuer(x, z0, w, h, m="navy", rahmen="post", art="fuellung", scheibe=True, stufe_=True, tief=.22, griff_="steel", schild_=None):
    """Haustür in der Laibung: Zarge, Füllungen oder Bretter, Beschläge, Schwelle"""
    if DET[0] < 1:
        relief((x, -.03, z0 + h / 2), (w + .24, .12, h + .16), rahmen, 0), relief((x, -.07, z0 + h / 2), (w, .08, h), m, 0)
        if stufe_:
            klotz((x, -.35, z0 - .08), (w + .5, .7, .17), "concrete", None, 0)
        return
    t = tief - .05
    if art == "bretter":
        n = max(3, int(round(w / .24)))
        for i in range(n):
            relief((x - w / 2 + w * (i + .5) / n, t, z0 + h / 2), (w / n - .014, .07, h), m, .010, ton=rnd.uniform(.2, .8))
        for q in (.18, .82):   # Bänder aus Eisen, spitz auslaufend
            relief((x - w * .08, t - .045, z0 + h * q), (w * .80, .02, .07), "iron", .006, ton=.3)
            for k in (-.36, -.1, .16):
                schraube((x - w * .08 + k * w, t - .055, z0 + h * q), (0, -1, 0), .016, "rund", "iron")
        relief((x, t - .042, z0 + h * .5), (w * .92, .02, .10), m, .008, math.atan2(-h * .56, w * .72), ton=.6)
    else:
        relief((x, t + .02, z0 + h / 2), (w, .05, h), m, 0, ton=.45)
        for q in (-1, 1):
            relief((x + q * (w / 2 - .07), t - .01, z0 + h / 2), (.14, .06, h), m, .012)
        for q, b in ((0.06, .20), (.40, .14), (.965, .14)):
            relief((x, t - .01, z0 + h * q + .02), (w - .27, .06, b), m, .012)
        relief((x, t - .002, z0 + h * .23), (w - .42, .05, h * .17), m, .03)
        if scheibe:
            relief((x, t - .001, z0 + h * .68), (w - .30, .03, h * .42), "glass", 0), relief((x, t - .02, z0 + h * .68), (.04, .03, h * .42), m, .006)
        else:
            relief((x, t - .002, z0 + h * .68), (w - .42, .05, h * .36), m, .03)
    for q in (-1, 1):
        relief((x + q * (w / 2 + .05), .02, z0 + h / 2), (.13, .22, h + .02), rahmen, .018)
    relief((x, .01, z0 + h + .07), (w + .30, .26, .15), rahmen, .02)
    g = (x + w * .36, t - .06, z0 + h * .46)
    relief((g[0], t - .045, g[2]), (.07, .02, .20), griff_, .006), drehteil([(.018, 0), (.02, .05), (.045, .06), (.05, .09), (.03, .115), (0, .12)], griff_, 9, g, (0, -1, 0), ton=.5)
    if stufe_:
        klotz((x, -.34, z0 - .075), (w + .55, .78, .17), "concrete", (0, 0, .02), .03, ton=.55)
    if schild_:
        with lage((x, t - .075, z0 + h * .72), 0, _R((0, .10, 0))):
            relief((0, 0, 0), (w * .52, .02, .20), "mail", .006), text(schild_, (0, -.014, 0), .11, depth=.006)


def ziegeldach(p, u, s, L, H, m="dachrot", art="biber", b=.44, r=.36, seed=0, flick=0, d=.05, ton=.5):
    """Dachfläche: p linke untere Ecke, u Richtung der Traufe, s Richtung zum First. Jeder Ziegel liegt einzeln, leicht verrutscht.
    art «biber»: Biberschwanzziegel mit rundem Ende (die heissen wirklich so), «pfanne»: gewölbt. flick: Anzahl vernagelter Löcher"""
    p, u, s = (np.asarray(x, float) for x in (p, u, s))
    u, s = u / np.linalg.norm(u), s / np.linalg.norm(s)
    n = np.cross(u, s)
    R, nx, nz = rs("dach", seed, L, H), max(1, int(round(L / b))), max(1, int(round(H / r)))
    b, r = L / nx, H / nz
    fernf = DET[0] < 1
    V, N, T, K = [], [], [], []
    def flaeche_(P, nn, k):
        o = len(V)
        V.extend(P), N.extend([nn] * len(P) if np.ndim(nn) == 1 else nn), K.extend([k] * len(P))
        T.extend((o, o + i, o + i + 1) for i in range(1, len(P) - 1))
    if fernf:   # Reihen als Stufen
        k_ = max(2, nz // 2)
        for j in range(k_):
            a, c = p + s * H * j / k_ + n * .07, p + s * H * (j + 1) / k_ + n * .01
            k = ton + R.uniform(-.12, .12)
            flaeche_([a, a + u * L, c + u * L, c], n, k), flaeche_([a - n * .08, a - n * .08 + u * L, a + u * L, a], -s, k - .2)
        teil(V, N, T, m, K=np.clip(K, 0, 1))
        return
    g_ = np.linspace(0, L, 9)
    fertig([p + u * x + s * y for y in (0, H) for x in g_], [(i, i + 1, i + 10, i + 9) for i in range(8)], "dunkel")
    loecher = [(R.randint(1, max(2, nz - 2)), R.randint(1, max(2, nx - 3))) for _ in range(flick)]
    bog = ((-.5, .30), (-.40, .09), (-.16, 0), (.16, 0), (.40, .09), (.5, .30)) if art == "biber" else ((-.5, .02), (-.25, 0), (0, 0), (.25, 0), (.5, .02))
    wol = (0,) * 6 if art == "biber" else (.0, .05, .075, .05, .0)
    for j in range(nz):
        for i in range(-1 if j % 2 else 0, nx):
            if any(j in (g, g + 1) and h <= i < h + 2 for g, h in loecher):
                continue
            x0 = (i + (.5 if j % 2 else 0)) * b
            lo, hi = max(0.0, x0), min(L, x0 + b)
            if hi - lo < b * .2:
                continue
            c, w = p + u * ((lo + hi) / 2 + R.uniform(-.008, .008)) + s * (j * r + R.uniform(-.022, .022)), (hi - lo) * .97
            hub, rr = .052 + R.uniform(-.004, .014), R.uniform(-.03, .03)
            uu, ss = u + s * rr, s - u * rr
            k = ton + R.normal(0, .13) + (.30 if R.uniform() < .05 else 0)
            lang_ = r * 1.18 if j < nz - 1 else r
            top = [c + uu * w * q + ss * r * z + n * (d + hub * (1 - z * r / lang_ * .8) + wo) for (q, z), wo in zip(bog, wol)]
            obn = [c + uu * w * q + ss * lang_ + n * (.016 + wo * .8) for (q, _), wo in zip(bog, wol)]
            if art == "biber":
                nn = n - s * (hub / r) * .5
                flaeche_(top + [obn[-1], obn[0]], nn / np.linalg.norm(nn), k)
            else:
                for a in range(4):
                    q0, q1 = n + u * (bog[a][0] * -.0 + (wol[a] - wol[min(a + 1, 4)]) * 2.4 / b * .5 if a else -.5), n
                    na = [n + u * z for z in (-.75, -.45, 0, .45, .75)]
                    o = len(V)
                    V.extend([top[a], top[a + 1], obn[a + 1], obn[a]]), N.extend([x / np.linalg.norm(x) for x in (na[a], na[a + 1], na[a + 1], na[a])]), K.extend([k] * 4), T.extend([(o, o + 1, o + 2), (o, o + 2, o + 3)])
            for a in range(len(top) - 1):   # Stirnkante
                e = top[a + 1] - top[a]
                nk = np.cross(e, n)
                nk = nk / max(np.linalg.norm(nk), 1e-9)
                flaeche_([top[a] - n * (d + .018), top[a + 1] - n * (d + .018), top[a + 1], top[a]], nk, k - .12)
    teil(V, N, T, m, K=np.clip(K, 0, 1))
    for g, h in loecher:   # Loch im Dach: zwei Bretter, vier Nägel, fertig
        for q in (0, 1):
            a = p + u * ((h - .25) * b) + s * ((g + .35 + q * .78) * r) + n * (.13 + .02 * q)
            z = a + u * (b * 2.9) + s * R.uniform(-.12, .12)
            brett(a, z, r * .80, .035, ("plank", "holzhell")[q], up=n, n=2, schief=(.02, .03), fase=.008, biss=[(.97, 1, .06)] if q else None)
            for e in (a + u * .12, z - u * .12):
                schraube(e + n * .02, n, .018, "nagel")


def first(a, b, m="dachrot", r=.17, n=None, seed=0):
    """Firstziegel, jeder halbrund und über den nächsten geschoben"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    k = (n or max(2, int(L / .5))) if DET[0] >= 1 else 1
    R, d = rs("first", seed), (b - a) / L
    q = np.cross(d, (0, 0, 1))
    q /= np.linalg.norm(q)
    o = np.cross(q, d)
    for i in range(k):
        p0, p1 = a + d * L * i / k, a + d * L * (i + 1.12 if i < k - 1 else i + 1) / k
        ws = [math.pi * j / (6 if k > 1 else 3) for j in range(7 if k > 1 else 4)]
        dz = R.uniform(-.012, .012)
        V = [p + (q * math.cos(w) * rr * 1.1 + o * (math.sin(w) * rr * .9 + dz - .05)) for p, rr in ((p0, r * 1.10), (p1, r * .92)) for w in ws]
        m_ = len(ws)
        P = [(j + 1, j, m_ + j, m_ + j + 1) for j in range(m_ - 1)] + [tuple(range(m_)), tuple(range(2 * m_ - 1, m_ - 1, -1))]
        fertig(V, _aussen(V, P), m, crease=50, ton=.5 + R.uniform(-.2, .2))


def _aussen(V, P):
    """Umlaufsinn so drehen, dass Flächen vom Schwerpunkt wegzeigen (nur für konvexe Teile)"""
    V = np.asarray(V, float)
    c = V.mean(0)
    o = []
    for p in P:
        n = np.cross(V[p[1]] - V[p[0]], V[p[2]] - V[p[0]])
        o.append(p if n @ (V[list(p)].mean(0) - c) > 0 else p[::-1])
    return o


def satteldach(w, d, z, hoch, m="dachrot", c=(0, 0), ueber=(.45, .5), xs=0.0, art="biber", seed=0, flick=0, sag=.10, b=.46, r=.38, ort="rail", quer=False, ton=.5):
    """Satteldach, First läuft in Tiefe (y). Giebel vorn und hinten. quer: First läuft in Breite. sag: durchhängender First"""
    if quer:
        with lage((*c, 0), math.pi / 2):
            satteldach(d, w, z, hoch, m, (0, 0), ueber, xs, art, seed, flick, sag, b, r, ort, False, ton)
        return
    ux, uy = ueber
    D = d + uy * 2
    def haengen(V):
        t = 1 - np.clip(np.abs(V[:, 1] - c[1]) / (D / 2), 0, 1) ** 2
        h = np.clip((V[:, 2] - z) / hoch, 0, 1)
        V = V.copy()
        V[:, 2] -= sag * t * h
        return V
    with lage((c[0], c[1], 0), f=haengen if sag else None):
        for q in (-1, 1):
            run = (w / 2 + (xs if q < 0 else -xs))
            st = hoch / run
            tr = np.array((q * (w / 2 + ux), 0, z - ux * st))
            fi = np.array((xs, 0, z + hoch))
            s = fi - tr
            H = np.linalg.norm(s)
            s /= H
            n = np.array((q * -s[2] * -1, 0, abs(s[0])))
            n = np.array((q * abs(s[2]), 0, abs(s[0])))
            u = np.array((0, 1.0 if q > 0 else -1.0, 0))
            ziegeldach(tr - u * D / 2, u, s, D, H, m, art, b, r, seed + q, flick if q > 0 else 0, ton=ton)
            # Untersicht, Sparrenköpfe, Ortgang
            a, e = tr - n * .05, fi - n * .05
            g_ = np.linspace(-D / 2, D / 2, 9 if DET[0] >= 1 else 2)
            fertig([v + u * x for v in (a, e) for x in g_], [(i + len(g_), i + len(g_) + 1, i + 1, i) for i in range(len(g_) - 1)], ort, ton=.3)
            if DET[0] >= 1:
                k = max(3, int(D / .95))
                for i in range(k):
                    y = -D / 2 + .22 + (D - .44) * i / (k - 1)
                    p0 = tr + s * .06 + u * y - n * .13
                    klotz(p0 + s * .42, (.11, .84, .15), ort, np.stack([u, s, np.cross(u, s)], 1), .012, ton=rnd.uniform(.2, .7), weg=("+z",))
            for g in (-1, 1):
                a0, a1 = tr - s * .05 + u * g * (D / 2 - .01) - n * .03, fi + u * g * (D / 2 - .01) - n * .03
                brett(a0, a1, .24, .05, ort, up=u * g, n=3, bogen=0, fase=.010, ton=.6)
        first((xs, -D / 2 - .03, z + hoch + .05), (xs, D / 2 + .03, z + hoch + .05), m, .19, seed=seed)


def rinne(x0, x1, y, z, m="steel", fall=((None, 0),), lose=False):
    """Halbrunde Dachrinne mit Haltern, dazu Fallrohre. fall: (x, Unterkante z)"""
    r = .085
    gef = .05 if not lose else .22
    zz = lambda x: z - gef * (x - x0) / (x1 - x0)
    if DET[0] >= 1:
        V, n = [], 6
        for x in (x0, x1):
            for rr in (r, r * .82):
                V += [(x, y - math.cos(math.pi * i / n) * rr, zz(x) - math.sin(math.pi * i / n) * rr) for i in range(n + 1)]
        k = n + 1
        P = [(i, i + 1, 2 * k + i + 1, 2 * k + i) for i in range(n)] + [(k + i + 1, k + i, 3 * k + i, 3 * k + i + 1) for i in range(n)] + [(0, 2 * k, 3 * k, k), (n + 2 * k, n, n + k, n + 3 * k)] + [(i + 1, i, k + i, k + i + 1) for i in range(n)] + [(2 * k + i, 2 * k + i + 1, 3 * k + i + 1, 3 * k + i) for i in range(n)]
        d = fertig(V, P, m, crease=60, ton=.45)
        c = np.array((0, y, 0))
        m0 = d["V"][d["T"]].mean(1) - np.array([(q, y, zz(q)) for q in d["V"][d["T"]].mean(1)[:, 0]])
        for i in range(max(2, int((x1 - x0) / 1.3))):
            x = x0 + .3 + (x1 - x0 - .6) * i / max(1, int((x1 - x0) / 1.3) - 1)
            strang([(x, y + .11, zz(x) + .05), (x, y + r + .01, zz(x) - .01), (x, y, zz(x) - r - .012), (x, y - r - .01, zz(x) + .01)], 1, "iron", flach=(.035, .012), up=lambda p, q=(x, y, zz(x)): (0, p[1] - q[1], p[2] - q[2] - .001), ton=.35)
    else:
        strang([(x0, y, zz(x0) - .04), (x1, y, zz(x1) - .04)], .085, m, 4, ende="offen", ton=.45)
    for x, zu in fall:
        if x is None:
            continue
        strang([(x, y, zz(x) - r), (x, y + .02, zz(x) - .26), (x, y + .26, zz(x) - .52), (x, y + .30, zz(x) - .8), (x, y + .30, zu + .25), (x, y + .22, zu + .10), (x, y + .06, zu + .04)], .052, m, 8, ton=.5, ende="offen")
        if DET[0] >= 1:
            for q in (.25, .62):
                drehteil([(.054, -.03), (.066, -.028), (.066, .028), (.054, .03)], "iron", 9, (x, y + .30, zu + (zz(x) - zu) * q), ton=.35)


def kamin(x, y, z0, z1, w=.62, m="ziegel", topf=1, schief=0.0, kopf="concrete"):
    with lage((x, y, z0), A=_R((0, schief, 0))):
        h = z1 - z0
        klotz((0, 0, h / 2), (w, w * .9, h), m, None, .015, ton=.55)
        klotz((0, 0, h - .20), (w + .12, w * .9 + .12, .14), m, None, .015, ton=.4), klotz((0, 0, h + .02), (w + .20, w * .9 + .20, .12), kopf, None, .025, ton=.6)
        for i in range(topf):
            drehteil([(.13, 0), (.14, .05), (.115, .32), (.14, .36), (.14, .41), (.10, .41), (.09, .30), (0, .30)], "dachrot", 10, ((i - (topf - 1) / 2) * .34, 0, h + .07), (0.06 * (i % 2), 0, 1), ton=.5)


def sack_(c, s=1.0, rot=0.0, m="sack", kipp=0.0, seed=0, band="garn"):
    """Voller Jutesack: steht breit auf, bauchig, oben zugebunden, der Zipfel fällt zur Seite"""
    R = rs("sack", seed)
    f = ei((0, 0, .26), (.27, .20, .29)).u(quader((0, 0, .16), (.21, .15, .15), .10), .10).i(eben((0, 0, .0), (0, 0, -1)), .03)
    f = f.u(rohr([(0, 0, .44), (.01, 0, .56), (.05 + .06 * R.uniform(), .02, .70), (.13, .03, .74)], [.16, .062, .11, .085], .03), .07)
    f = f.disp(lambda P: F(.022) * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 7 + seed) * np.exp(-((P[:, 2] - .50) / .13) ** 2) + F(.016) * rausch(P, 5, seed), .035)
    with lage(c, A=_R((0, kipp, rot)) * s):
        k = len(CUR)
        plastik(f, m, .030, 460, ab=.04)
        gurtring((.012, 0, .555), .070, .030, .014, n=10, m=band)
    for d in CUR[k:]:
        d["N"] = d["N"] / np.maximum(np.linalg.norm(d["N"], axis=1), 1e-6)[:, None]


def markise(x, y, z, w, a, c, tief=1.0, fall_=.62, lappen=.24, stangen=True, zerr=0.0):
    """Stoffmarkise: Bahnen hängen zwischen den Spanten durch, unten ausgebogte Lappen, eine Bahn geflickt"""
    nah = DET[0] >= 1
    n = max(4, int(round(w / .46)))
    b = w / n
    st = (0, .35, .7, 1) if nah else (0, 1)
    for i in range(n):
        x0 = x - w / 2 + i * b
        V, N, T = [], [], []
        for t in st:
            for q in (0, .5, 1):
                sag = .035 * math.sin(math.pi * t) + (.022 if q == .5 else 0) * math.sin(math.pi * min(1, t + .15))
                V.append((x0 + b * q, y - tief * t, z + fall_ * (1 - t) - sag + zerr * (x0 + b * q - x)))
        k = len(st)
        for q in (0, .5, 1):
            V.append((x0 + b * q, y - tief - .02, z - lappen * (.62 if q != .5 else 1.08) + zerr * (x0 + b * q - x)))
        nn = np.array((0, fall_, tief)) * (0, -1, 1)
        nn = nn / np.linalg.norm(nn)
        P = [(j * 3 + e, j * 3 + e + 1, j * 3 + e + 4, j * 3 + e + 3) for j in range(k) for e in (0, 1)]
        L = np.array(V, F)
        P = [p if np.cross(L[p[1]] - L[p[0]], L[p[2]] - L[p[0]]) @ np.array((0, -.6, .8)) > 0 else p[::-1] for p in P]
        mm = a if i % 2 else c
        fertig(L, P, mm, crease=70, ton=rnd.uniform(.42, .58)), fertig(L - (0, 0, .014), [p[::-1] for p in P], mm, crease=70, ton=.30)
    if stangen:
        zz = lambda q: z + zerr * (q - x)
        strang([(x - w / 2, y - tief, zz(x - w / 2) - .005), (x + w / 2, y - tief, zz(x + w / 2) - .005)], .022, "iron", 6, ton=.4)
        for q in (-1, 1):
            xx = x + q * w / 2
            strang([(xx, y - tief, zz(xx)), (xx, y, zz(xx) + fall_)], .022, "iron", 6, ton=.4), strang([(xx, y - tief * .92, zz(xx)), (xx, y, zz(xx) - .02)], .018, "iron", 5, ton=.4)


def tafelbrett(t, x, z, w, h, size, m="mail", y=0.0, rot=0.0, farbe="ink", latten=1, rand=None, tief=.07, auf_=.45, naegel=True, frei=False):
    """Ladenschild aus Brettern mit Rahmenleiste, Nägeln und gemalter Schrift. frei: steht nicht an einer Wand"""
    with lage((x, y, z), A=_R((0, -rot, 0))):
        hh = h / latten
        for i in range(latten):
            relief((rnd.uniform(-.02, .02) if latten > 1 else 0, 0, -h / 2 + hh * (i + .5)), (w * (rnd.uniform(.985, 1.0) if latten > 1 else 1), tief, hh - (.012 if latten > 1 else 0)), m, .012, rnd.uniform(-.004, .004) if latten > 1 else 0, ton=rnd.uniform(.42, .58), frei=frei)
        if rand:
            for q in (-1, 1):
                relief((q * (w / 2 - .02), -.02, 0), (.09, tief + .05, h + .06), rand, .014, frei=frei), relief((0, -.02, q * (h / 2 - .01)), (w - .12, tief + .05, .09), rand, .014, frei=frei)
        elif naegel:
            for a in (-1, 1):
                for c in (-1, 1):
                    schraube((a * (w / 2 - .10), -tief / 2, c * (h / 2 - .10)), (0, -1, 0), .022, "rund")
        for i, (s, g, dz) in enumerate(t if isinstance(t, (list, tuple)) else [(t, size, 0)]):
            text(s, (0, -tief / 2 - .005, dz), g, farbe, depth=.018)


def balken(a, b, w=.17, d=.09, m="rail", y=0.0, ton=None):
    """Fachwerkbalken in der Wandebene von (x, z) nach (x, z)"""
    a, b = np.array(a, float), np.array(b, float)
    L = np.linalg.norm(b - a)
    r = math.atan2(b[0] - a[0], b[1] - a[1])
    c = (a + b) / 2
    relief((c[0], y - d / 2 + .02, c[1]), (w, d, L), m, .014, r, ton=rnd.uniform(.2, .8) if ton is None else ton)


def pfosten(c, h, r=.15, m="rail", nagt=None, basis="feldstein", kopf=True, seed=0):
    """Vorbaupfosten: vierkantig gebeilt, mit Steinfuss und Sattelholz. nagt: Höhe einer angenagten Stelle, dort geschient und gegurtet"""
    x, y, z = c
    if basis:
        klotz((x, y, z + .13), (r * 3.0, r * 3.0, .27), basis, (0, 0, .05), .035, ton=.5)
    zz = z + (.26 if basis else 0)
    prof = [(r * 1.05, 0), (r * 1.05, .05)]
    H = h - (zz - z)
    if nagt and DET[0] >= 1:
        a = nagt - (zz - z)
        prof = [(r, 0), (r, a - .24)], [(r, a + .22), (r * .94, H)]
        for p in prof:
            drehteil([(0, p[0][1])] + p + [(0, p[1][1])], m, 8, (x, y, zz), crease=30, ton=.4)
        from natur import nagung
        plastik(nagung(r * .97, r * .95, z + nagt - .26, z + nagt + .24, r * .42, (x, y), 4, seed), "bite", .016, 420, ab=.03, ton=.6)
        for q in (.5, 2.6, 4.6):
            d = np.array((math.cos(q), math.sin(q), 0))
            brett(np.array((x, y, z + nagt - .46)) + d * (r + .02), np.array((x, y, z + nagt + .44)) + d * (r + .02), .11, .035, "holzhell", up=d, n=1, fase=.007, schief=(.01, .02))
        for q in (-.32, .30):
            gurtring((x, y, z + nagt + q), r + .05, .06, .014, n=12)
        schnalle_((x, y - r - .075, z + nagt + .30), .20, ((1, 0, 0), (0, 0, -1), (0, 1, 0)))
    else:
        drehteil([(0, 0), (r, 0), (r * .94, H), (0, H)], m, 8, (x, y, zz), crease=30, ton=.45)
    if kopf:
        klotz((x, y, z + h - .09), (r * 5.2, r * 2.1, .18), m, None, .02, ton=.6)


def krumm(A, H, lean=.0, bauch=.05, kopf=.05, dreh=0.0):
    """Bauchige, leicht verdrehte Fassaden statt gerader Klötze. Unten bleibt alles auf der Grundfläche."""
    for p in A.parts:
        V = p["V"]
        t = np.clip(V[:, 2] / H, 0, 1.3)
        k = 1 + kopf * t ** 2 + bauch * np.sin(np.pi * np.clip(t, 0, 1))
        a = dreh * t
        x, y = V[:, 0] * k, V[:, 1] * k
        V[:, 0], V[:, 1] = x * np.cos(a) - y * np.sin(a) + lean * t ** 1.6, x * np.sin(a) + y * np.cos(a)
    return A


def zahnzeichen(c, r, m="steel", m2="tooth", A=None):
    """Gütezeichen: zwei Nagezähne im Reif"""
    with lage(c, A=A):
        drehteil([(0, 0), (r, 0), (r, .05), (r * .93, .08), (r * .84, .055), (0, .05)], m, 24, axis=(0, -1, 0), crease=35, ton=.5)
        for q in (-1, 1):
            blech([(q * r * .25 + a * r * .22, b * r) for a, b in ((-1, .46), (1, .46), (1, -.40), (.7, -.52), (-.7, -.52), (-1, -.40))], 1, -.12, -.04, m2, .018, ton=.5)


FRONT = np.array(((1, 0, 0), (0, 0, -1), (0, 1, 0)), float)   # Schnalle oder Knopf an einer Vorderseite
LINKS, RECHTS = np.array(((0, 0, -1), (-1, 0, 0), (0, 1, 0)), float), np.array(((0, 0, 1), (1, 0, 0), (0, 1, 0)), float)


def rundholz(a, b, r0, r1=None, m="trunk", seg=9, biege=0.0, enden="bite", seed=0, n=3, ast=0):
    """Stammstück: leicht krumm, an beiden Enden helles Stirnholz mit Fase, Aststummel"""
    a, b, r1 = np.asarray(a, float), np.asarray(b, float), r1 or r0
    R, d = rs("rund", seed, r0), b - a
    L = np.linalg.norm(d)
    d /= L
    q = np.cross(d, (0, 0, 1.) if abs(d[2]) < .9 else (0, 1., 0))
    q /= np.linalg.norm(q)
    up = np.cross(q, d)
    ts = np.linspace(0, 1, n + 1) if DET[0] >= 1 else (0, 1)
    P = [a + d * L * t + (q * R.uniform(-1, 1) * .4 + up * (1 if biege else 0)) * (biege or .12 * r0) * 4 * t * (1 - t) for t in ts]
    strang(P, [r0 + (r1 - r0) * t for t in ts], m, seg, ende="offen" if enden else "plan", ton=R.uniform(.3, .7), wulst=(lambda s, w: 1 + .05 * math.sin(3 * w + s * 2 + seed)) if DET[0] >= 1 else None)
    if enden:
        for p, r, s in ((P[0], r0, -1), (P[-1], r1, 1)):
            drehteil([(r * 1.0, -.012), (r * .93, .010), (0, .016)], enden, seg, p, d * s, ton=R.uniform(.3, .9), crease=50)
    for i in range(ast if DET[0] >= 1 else 0):
        t, w = R.uniform(.2, .8), R.uniform(0, 6.283)
        e = q * math.cos(w) + up * math.sin(w)
        p = a + d * L * t + e * r0 * .7
        strang([p, p + (e + d * .4) * r0 * .9], [r0 * .30, r0 * .20], m, 6, ende="offen", ton=.4), drehteil([(r0 * .21, 0), (0, .006)], "bite", 6, p + (e + d * .4) * r0 * .9, e + d * .4, ton=.6)


def nagespitze(c, r, h, axis=(0, 0, 1), reihen=4, seg=9, m="bite"):
    """Fertig genagte Spitze: Reihe um Reihe kleiner, jede mit Kante"""
    pr = [(r, 0)]
    for i in range(reihen):
        f = 1 - (i + 1) / (reihen + .25)
        pr += [(r * (f + .14), h * (i + .55) / reihen), (r * f, h * (i + .75) / reihen)]
    drehteil(pr + [(0, h)], m, seg, c, axis, crease=18, ton=.6)


def seilring(c, r, m="garn", d=.022, n=3, axis=(0, 0, 1), seed=0):
    """Mehrfach gewickeltes Seil mit Knoten"""
    A = richt(axis)
    for i in range(n if DET[0] >= 1 else 1):
        k = 11 if DET[0] >= 1 else 6
        dd = d if DET[0] >= 1 else d * n
        strang([np.asarray(c, float) + A[:, 1] * ((i - (n - 1) / 2) * d * 1.85 + .010 * math.sin(a + i)) + (A[:, 0] * math.cos(a) + A[:, 2] * math.sin(a)) * (r + d * .7) for a in np.linspace(0, 6.283, k + 1)[:-1]], dd, m, 5, closed=True, ton=.35 + .2 * (i % 2))


def bohlen(x0, x1, y0, y1, z, n, m=("plank", "plank2"), t=.05, quer=True, sag=.0, ueber=.03, nagel=(), seed=0, biss=None):
    """Lage von Brettern. quer: Bretter laufen in x, nebeneinander in y"""
    R = rs("bohlen", seed, x0, y0, z)
    for i in range(n):
        if quer:
            y, w = y0 + (y1 - y0) * (i + .5) / n, abs(y1 - y0) / n
            a, b, k = (x0 - R.uniform(0, ueber), y, z + R.uniform(-.006, .006)), (x1 + R.uniform(0, ueber), y, z + R.uniform(-.006, .006)), [(x, y, z + t / 2) for x in nagel]
        else:
            x, w = x0 + (x1 - x0) * (i + .5) / n, abs(x1 - x0) / n
            a, b, k = (x, y0 - R.uniform(0, ueber), z + R.uniform(-.006, .006)), (x, y1 + R.uniform(0, ueber), z + R.uniform(-.006, .006)), [(x, y, z + t / 2) for y in nagel]
        brett(a, b, w - .014, t, m[R.randint(len(m))], n=2 if sag else 1, bogen=-sag, dreh=R.uniform(-.02, .02), biss=[(R.uniform(.05, .95), R.choice((-1, 1)), .06)] if biss and i in biss else None, ton=R.uniform(0, 1))
        for p in k:
            schraube((p[0] + R.uniform(-.01, .01), p[1] + R.uniform(-w, w) * .2, p[2]), (0, 0, 1), .016, "nagel", "iron")


def helm_(c, s=1.0, rot=0.0, kipp=0.0, m="hat"):
    """Baustellenhelm: Schale mit Rippe, Krempe, Schirm"""
    with lage(c, A=_R((kipp, 0, rot)) * s):
        k = len(CUR)
        drehteil([(.235, 0), (.245, .012), (.222, .028), (.215, .075), (.185, .145), (.12, .195), (0, .212)], m, 18, ton=.5, crease=50)
        blech([(-.16, .15), (.16, .15), (.14, .30), (.06, .345), (-.06, .345), (-.14, .30)], 2, .0, .016, m, .006, ton=.5), strang([(0, .20 * math.cos(a), .030 + .188 * math.sin(a)) for a in np.linspace(.15, math.pi - .15, 8)], 1, m, flach=(.050, .024), up=lambda p: (0, p[1], p[2] - .02), ton=.55)
    for d in CUR[k:]:
        d["N"] = d["N"] / np.maximum(np.linalg.norm(d["N"], axis=1), 1e-6)[:, None]


def rad_(c, r, b, m="rail", speichen=8, reif="iron", nabe=.16):
    """Wagenrad aus Holz mit Eisenreif, Achse x"""
    c = np.asarray(c, float)
    drehteil([(r * .84, -b / 2), (r * .96, -b / 2), (r * .96, b / 2), (r * .84, b / 2)], m, 20, c, (1, 0, 0), zu=True, crease=35, ton=.4), drehteil([(r * .958, -b * .55), (r, -b * .55), (r, b * .55), (r * .958, b * .55)], reif, 20, c, (1, 0, 0), crease=35, ton=.35)
    drehteil([(0, -b * .8), (nabe * r * 1.4, -b * .8), (nabe * r * 1.8, 0), (nabe * r * 1.4, b * .8), (0, b * .8)], m, 10, c, (1, 0, 0), ton=.6)
    for i in range(speichen):
        a = i * 6.283185 / speichen + .2
        d = np.array((0, math.cos(a), math.sin(a)))
        strang([c + d * r * .2, c + d * r * .88], [r * .065, r * .05], m, 5, ende="offen", ton=.5)
