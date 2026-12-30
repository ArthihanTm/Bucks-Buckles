"""Natur: Bäume mit Wurzeln, Ästen und einzelnen Zweigen, Büsche, Mais, Felsen in Lagen, Wolken.
Jede Art hat mehrere eigene Wuchsformen. Kronen bestehen aus einem dunklen Kern und Blättern, deren
Normalen der Kronenhülle folgen, dadurch bleibt das Licht weich und der Umriss trotzdem lebendig."""
from kit import *
from kit import _R

T2 = 6.283185


def rs(*k):
    return np.random.RandomState(abs(hash_(repr(k))) % 2 ** 31)


def hash_(s):
    h = 7
    for c in s:
        h = (h * 31 + ord(c)) % 1000003
    return h


# Zeichen der Crew ----------------------------------------------------------------------------------------
def schnalle_(c, s=.2, M=None, taste="red"):
    """Riesenschnalle: Rahmen mit Loch, Zunge, roter Knopf. M: Achsen (quer, hoch, aus der Fläche) als Spalten"""
    A, c = np.eye(3) if M is None else np.asarray(M, float), np.asarray(c, float)
    p = lambda x, y, z: c + A @ np.array((x, y, z), float) * s
    for x in (-.44, .44):
        klotz(p(x, 0, 0), (.15 * s, .86 * s, .20 * s), "chrome", A, .035 * s, ton=.6)
    for y in (-.36, .36):
        klotz(p(0, y, 0), (.80 * s, .15 * s, .19 * s), "chrome", A, .035 * s, ton=.6)
    klotz(p(0, 0, .02), (.74 * s, .58 * s, .11 * s), "iron", A, .02 * s, ton=.35), klotz(p(0, -.02, .09), (.34 * s, .30 * s, .10 * s), taste, A, .03 * s, ton=.5)


def gurtring(c, r, b=.07, d=.016, z=0.0, n=16, form=None, tag="", m="belt"):
    """Zurrgurt rund um eine senkrechte Achse, form(a) -> Radius je Winkel"""
    c = np.asarray(c, float)
    strang([c + ((form(a) if form else r) * math.cos(a), (form(a) if form else r) * math.sin(a), z) for a in np.linspace(0, T2, n + 1)[:-1]], 1, m, flach=(b, d), up=lambda p: (p[0] - c[0], p[1] - c[1], 0), closed=True, tag=tag, ton=.5)


def spaene(n, r, z=.012, seed=0):
    """Nagespäne: kleine gewölbte Schindeln, keine Quader"""
    R = rs("span", n, r, seed)
    for _ in range(n if DET[0] >= 1 else 0):
        a, q, w, l = R.uniform(0, T2), R.uniform(.35, 1) * r, R.uniform(0, T2), R.uniform(.06, .11)
        x, y, d = q * math.cos(a), q * math.sin(a), np.array((math.cos(w), math.sin(w)))
        strang([(x - d[0] * l, y - d[1] * l, z), (x, y, z + .035), (x + d[0] * l, y + d[1] * l, z + .004)], [.5, 1, .35], "bite", flach=(.07, .016), up=(0, 0, 1), ton=R.uniform(.3, 1))


def nagung(r0, r1, z0, z1, rm, c=(0, 0), reihen=5, seed=0):
    """Sanduhr aus Bissmulden: genau so sieht ein Stamm aus, an dem ein Biber gearbeitet hat"""
    zm = z0 + (z1 - z0) * .52
    def f(P):
        z, a = P[:, 2], np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0])
        t = np.clip((z - z0) / (z1 - z0), 0, 1)
        r = np.interp(z, [z0, z0 + (zm - z0) * .55, zm, zm + (z1 - zm) * .45, z1], [r0, rm + (r0 - rm) * .34, rm, rm + (r1 - rm) * .34, r1]).astype(F)
        q = t * reihen
        i = np.floor(q)
        mul = np.abs(np.sin(a * (4 + i % 2) + i * 1.7 + seed)) * np.sqrt(np.clip(1 - (2 * (q - i) - 1) ** 2, 0, 1))
        d = np.hypot(P[:, 0] - c[0], P[:, 1] - c[1]) - r + F(.20) * r * mul
        return np.maximum(d * F(.6), np.abs(z - (z0 + z1) / 2) - (z1 - z0) / 2).astype(F)
    m = max(r0, r1)
    return S(f, (c[0] - m, c[1] - m, z0), (c[0] + m, c[1] + m, z1))


def verband(r, z0, z1, yaw=0.0, n=3, c=(0, 0), form=None):
    """Schienen aus angebissenen Latten rund um die genagte Stelle, zwei Gurte, eine viel zu grosse Schnalle"""
    for i in range(n):
        a = yaw + i * T2 / n + .55
        d = np.array((math.cos(a), math.sin(a), 0))
        brett(np.array((*c, z0 - .02 * (i % 2))) + d * (r + .025), np.array((*c, z1 + .03 * (i % 3))) + d * (r + .02), .11, .036, ("holzhell", "plank", "plank2")[i % 3], up=d, fase=.007, n=2, dreh=.08, schief=(.012, .02), biss=[(.94, 1, .035)] if i == 1 else None)
    for z in (z0 + (z1 - z0) * .16, z1 - (z1 - z0) * .16):
        gurtring((*c, z), r + .052, .060, .014, n=14)
    a = yaw - math.pi / 2
    d = np.array((math.cos(a), math.sin(a), 0))
    schnalle_(np.array((*c, z1 - (z1 - z0) * .16)) + d * (r + .075), .17, np.stack([np.cross((0, 0, 1), d), (0, 0, 1), d], 1))


# Stämme --------------------------------------------------------------------------------------------------
def stamm(weg, rad, wurz, aeste=(), tris=460, m="trunk", h=.026, oben=None):
    """Verjüngter, gebogener Stamm: Wurzeln laufen in den Boden, Äste wachsen heraus. wurz: Liste (Winkel, Länge, Dicke), aeste: Liste von (Punkte, Radien)"""
    s = rohr(glaetten(weg, 3), np.interp(np.linspace(0, len(weg) - 1, (len(weg) - 1) * 3 + 1), range(len(weg)), rad), .05)
    x0, y0, _ = weg[1] if len(weg) > 1 else weg[0]
    for a, l, d in wurz:
        c, q = math.cos(a), math.sin(a)
        s = s.u(rohr([(x0 + c * .03, y0 + q * .03, .30), (x0 + c * l * .42, y0 + q * l * .42, .085), (x0 + c * l * .78 - q * .04, y0 + q * l * .78 + c * .04, .0), (x0 + c * l, y0 + q * l, -.10)], [d * 1.05, d, d * .72, d * .4], .05), .10)
    for p, r in aeste:
        s = s.u(rohr(glaetten(p, 2), np.interp(np.linspace(0, len(p) - 1, (len(p) - 1) * 2 + 1), range(len(p)), r)), .05)
    a = lambda P: np.arctan2(P[:, 1] - y0, P[:, 0] - x0)
    s = s.disp(lambda P: F(.016) * np.cos(a(P) * 5 + P[:, 2] * 2.2 + 1.2 * np.sin(P[:, 2] * 3)) * np.clip(1.3 - P[:, 2] * .5, .2, 1), .02)
    s = s.i(eben((0, 0, -.12), (0, 0, -1)))
    if oben:
        s = s.i(eben((0, 0, oben), (0, 0, 1)), .02)
    d = plastik(s, m, h, tris, ab=.05, ton=.5)
    return s


# Laub ----------------------------------------------------------------------------------------------------
def krone(blobs, m, n, gr=.17, kern=360, seed=0, flach=.86, streu=.55, hoehe=None, buckel=.10):
    """Blätterwolken. blobs: Liste ((x, y, z), r). Dunkler Kern, darüber Blätter in Büscheln mit Hüllennormalen."""
    R, fernf = rs("krone", seed, n), DET[0] < 1
    B = [(np.array(c, float), r) for c, r in blobs]
    s = alle([ei(c, (r, r, r * flach)) for c, r in B], .22 * min(r for _, r in B) + .05).disp(lambda P: F(buckel) * rausch(P, 3.1, seed) + F(buckel * .5) * rausch(P, 7, seed + 3), buckel)
    zlo, zhi = min(c[2] - r for c, r in B), max(c[2] + r for c, r in B)
    licht = lambda P: np.clip((P[:, 2] - zlo) / (zhi - zlo), 0, 1)
    if fernf:
        plastik(s.off(gr * .10).disp(lambda P: F(.045) * rausch(P, 6, 5), .05), m, .062, int(kern * 2.0), ab=.12, ton=lambda P, N: .14 + .40 * licht(P) + .16 * np.clip(N[:, 2], 0, 1) + .12 * rausch(P, 4, 2))
        gr *= 1.9
        n = int(n * .24)
    else:
        plastik(s.off(-gr * .42), m, .055, kern, ab=.12, ton=lambda P, N: .0 + .07 * licht(P))
    A = np.array([r * r for _, r in B])
    A /= A.sum()
    C, D = [], []
    k = R.choice(len(B), n * 3, p=A)
    d = R.normal(size=(n * 3, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]
    P = np.array([B[i][0] + d[j] * B[i][1] * (1, 1, flach) for j, i in enumerate(k)], F)
    P = P - s(P)[:, None] * sdf.grad(s, P, .02)
    fr = np.abs(s(P)) < .03
    P = P[fr]
    # gleichmässig streuen: Punkte, die zu nah an einem früheren liegen, entfallen
    take, ab = [], gr * streu
    for i in range(len(P)):
        if len(take) >= n:
            break
        if not take or np.min(np.linalg.norm(P[take] - P[i], axis=1)) > ab:
            take.append(i)
    P = P[take]
    N = sdf.grad(s, P, .05)
    N /= np.maximum(np.linalg.norm(N, axis=1), 1e-6)[:, None]
    q = len(P)
    # Blatt: Wachstum schräg nach aussen und unten, am Mittelnerv gefaltet
    zuf = R.normal(size=(q, 3))
    t = np.cross(N, zuf)
    t /= np.linalg.norm(t, axis=1)[:, None]
    t = t * .80 + N * R.uniform(.25, .62, (q, 1)) + np.array((0, 0, -.42)) * R.uniform(.3, 1.2, (q, 1))
    t /= np.linalg.norm(t, axis=1)[:, None]
    w = np.cross(t, N)
    w /= np.maximum(np.linalg.norm(w, axis=1), 1e-6)[:, None]
    u = np.cross(w, t)
    g = gr * R.uniform(.75, 1.3, (q, 1))
    b = P - N * gr * .25
    if fernf:
        V = np.stack([b - t * g * .30, b + t * g * .35 - w * g * .46 + u * g * .10, b + t * g * 1.05 - u * g * .16, b + t * g * .35 + w * g * .46 + u * g * .10], 1)
        Nn = np.stack([N, N - w * .4, N + t * .4, N + w * .4], 1).reshape(-1, 3)
        T = np.concatenate([np.arange(q)[:, None] * 4 + (0, 3, 2), np.arange(q)[:, None] * 4 + (0, 2, 1)])
    else:   # eiförmiges Blatt mit Träufelspitze: acht Punkte, am Nerv geknickt, Rand leicht gewellt
        rand = [(-.14, .27, .05), (.24, .47, .11), (.70, .33, .04)]
        L = [b + t * g * a - w * g * c + u * g * e for a, c, e in rand]
        E = [b + t * g * (a + .05) + w * g * c + u * g * (e + .03) for a, c, e in rand[::-1]]
        V = np.stack([b - t * g * .34, *L, b + t * g * 1.12 - u * g * .22, *E], 1)
        nl = [N * .85 + u * .3 - w * k for k in (.30, .46, .36)]
        nr = [N * .85 + u * .3 + w * k for k in (.36, .46, .30)]
        Nn = np.stack([N * .85 + u * .3, *nl, N * .85 + t * .4, *nr], 1).reshape(-1, 3)
        T = np.concatenate([np.arange(q)[:, None] * 8 + x for x in ((0, 4, 3), (0, 3, 2), (0, 2, 1), (0, 7, 6), (0, 6, 5), (0, 5, 4))])
    Nn /= np.linalg.norm(Nn, axis=1)[:, None]
    kk = np.clip(.22 + .42 * licht(P) + .20 * np.clip(N[:, 2], -.6, 1) + R.normal(0, .12, q), .02, 1)
    K = (np.stack([kk - .16, kk, kk + .14, kk], 1) if fernf else np.stack([kk - .20, kk - .08, kk + .02, kk + .10, kk + .20, kk + .10, kk + .02, kk - .08], 1)).reshape(-1)
    teil(V.reshape(-1, 3), Nn, T, m, K=np.clip(K, 0, 1))
    return s


def zweig(o, d, L, w, fall, m, k0, R, hang=.0):
    """Tannenzweig: gezackter, hängender Fächer mit Mittelrippe und Dicke. d liegt waagrecht nach aussen."""
    o, d = np.asarray(o, float), np.asarray(d, float)
    q, z = np.cross((0, 0, 1), d), np.array((0, 0, 1.))
    nah = DET[0] >= 1
    zaehne = 5 if nah else 2
    mitte = lambda u: o + d * L * u + z * (fall * (.18 * u - 1.05 * u * u + .30 * u ** 4) + hang * u)
    prof = lambda u: w * (.34 + .66 * math.sin(math.pi * min(1, .12 + u * .92)) ** .8) * (1 - u ** 4)
    V, K, N, Q = [], [], [], []
    wurf = R.uniform(0, 6)
    # Q folgt den Nadeln: sie stehen schräg nach vorn vom Zweig ab (quer dazu gezählt, längs vom Zweig weg)
    add = lambda p, k, n, u=.4, b=0.0: (V.append(p), K.append(k), N.append(n), Q.append((L * u - .75 * b, b, wurf)), len(V) - 1)[-1]
    grat = [add(mitte(u) + z * .11 * L * (1 - u) * .8, k0 - .10 + .30 * u, z + d * .3, u) for u in np.linspace(0, .86, 4 if nah else 2)]
    spitze = add(mitte(1.0), k0 + .42, d * .8 + z * .5, 1.0)
    unten = add(mitte(.42) - z * .10 * L, .0, -z + d * .2)
    T = []
    for s in (-1, 1):
        rand = [add(mitte(0) + q * s * w * .22 - z * .03, k0 - .15, q * s + z * .4, 0, w * .22)]
        for j in range(zaehne):
            u = (j + .62) / (zaehne + .15)
            b = prof(u) * R.uniform(.88, 1.12) * (1 if nah else (1.12, .52)[j])   # die Fernfassung läuft spitz zu
            rand.append(add(mitte(min(1, u + .10)) + q * s * b - z * (.30 * b + .02), k0 + .30 + .10 * u, q * s * .8 + z * .75 + d * .2, min(1, u + .10), b))
            if nah or j == 0:
                u2 = u + .135
                rand.append(add(mitte(min(.96, u2)) + q * s * prof(min(.95, u2)) * .60 - z * .02, k0 + .02, q * s * .5 + z, min(.96, u2), prof(min(.95, u2)) * .60))
        rand.append(spitze)
        ng, nr = len(grat), len(rand)
        i = j = 0   # Oberseite: Reissverschluss zwischen Grat und Rand
        while i < ng - 1 or j < nr - 1:
            if j == nr - 1 or (i < ng - 1 and (i + 1) / ng <= (j + 1) / nr):
                t = (grat[i], grat[i + 1], rand[j])
                i += 1
            else:
                t = (grat[i], rand[j + 1], rand[j])
                j += 1
            T.append(t if s > 0 else t[::-1])
        for j in range(0, nr - 1):
            t = (unten, rand[j], rand[j + 1])
            T.append(t if s > 0 else t[::-1])
    V, N = np.array(V), np.array(N, float)
    T = np.array(T)
    # Umlaufsinn: Oberseite schaut nach oben
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    soll = N[T].mean(1)
    f = np.einsum("ij,ij->i", n, soll) < 0
    un = (T == unten).any(1)
    f = np.where(un, n[:, 2] > 0, n[:, 2] < 0)
    T[f] = T[f][:, ::-1]
    V, N, K, Q, T = V.tolist(), N.tolist(), list(K), list(Q), T.tolist()
    if nah and L > .30:   # Seitentriebe liegen wie Schindeln auf dem Zweig und brechen die Fläche
        for s, u in ((-1, .08), (1, .15), (-1, .27), (1, .36), (-1, .47), (1, .57), (-1, .68)):
            u += R.uniform(-.04, .04)
            b = prof(u) * R.uniform(.80, 1.04)
            f = q * s * .80 + d * .60
            f /= np.linalg.norm(f)
            qf = np.cross(z, f)
            a0 = mitte(u) + z * (.11 * L * (1 - u) * .8 + .004)
            ende = mitte(min(1, u + .22)) + q * s * b - z * (.24 * b - .045)
            br, l = b * .235, float(np.linalg.norm(ende - a0))
            i0 = len(V)
            m1 = a0 * .55 + ende * .45 + z * .040
            for p, k, n, x_, y_ in ((a0, k0 + .02, z, 0, 0), (m1, k0 + .14, z, l * .45, 0), (m1 - qf * br - z * .055, k0 + .24, z * .8 - qf * .6, l * .45 - br * .9, br), (m1 + qf * br - z * .055, k0 + .24, z * .8 + qf * .6, l * .45 - br * .9, br), (ende, k0 + .46, z * .7 + f * .5, l, 0)):
                V.append(list(p)), K.append(k), N.append(list(n)), Q.append((x_, y_, wurf + 1 + u))
            for t in ((0, 1, 2), (0, 3, 1), (1, 4, 2), (1, 3, 4)):
                a, b_, c = (np.array(V[i0 + i]) for i in t)
                T.append([i0 + i for i in (t if np.cross(b_ - a, c - a)[2] > 0 else t[::-1])])
    N = np.array(N)
    teil(V, N / np.linalg.norm(N, axis=1)[:, None], T, m, K=np.clip(K, 0, 1), Q=Q)


def tanne(k, art="", genagt=False):
    """k, art: Wuchsform. 0 breit und satt, 0b windschief mit Lücke, 1 schlank und hoch, 1b Doppelwipfel, 2 angenagt und verbunden"""
    A, R = Asset(f"pine{k}{art}"), rs("tanne", k, art)
    F_ = {"0": dict(h=3.15, r=1.20, st=6, z=.95, bieg=(.10, .05), b=9), "0b": dict(h=2.95, r=1.12, st=5, z=.90, bieg=(.42, -.10), b=9, luecke=2.2), "1": dict(h=3.55, r=.92, st=7, z=.80, bieg=(-.14, .08), b=8),
          "1b": dict(h=3.30, r=1.02, st=6, z=1.0, bieg=(-.05, -.16), b=8, doppel=1), "2": dict(h=3.25, r=1.05, st=6, z=1.18, bieg=(.30, .10), b=8)}[f"{k}{art}"]
    H, bx, by = F_["h"], *F_["bieg"]
    achse = lambda z: np.array((bx * (z / H) ** 2, by * (z / H) ** 2, z))
    st = F_["st"] if DET[0] >= 1 else F_["st"] - 1
    wz = [(a + R.uniform(-.25, .25), R.uniform(.30, .46), R.uniform(.055, .085)) for a in np.linspace(.4, 5.6, 5)]
    zst = F_["z"] + .5
    if genagt:
        stamm([(0, 0, -.1), (0, 0, .06), (.005, 0, .30)], [.21, .19, .155], wz, tris=360, oben=.285)
        plastik(nagung(.150, .140, .27, .62, .055, reihen=5), "bite", .016, 520, ab=.03, ton=.6)
        stamm([achse(.60), achse(.85), achse(H * .75)], [.138, .125, .05], [], tris=140), verband(.135, .14, .80, .6), spaene(9, .62)
    else:
        aeste = [([achse(z) + (0, 0, 0), achse(z) + (.20 * math.cos(a), .20 * math.sin(a), .05), achse(z) + (.34 * math.cos(a), .34 * math.sin(a), .02)], [.034, .024, .012]) for z, a in ((F_["z"] * .62, R.uniform(0, 6)), (F_["z"] * .80, R.uniform(0, 6)))]
        stamm([(0, 0, -.1), (0, 0, .10), achse(.45), achse(1.2), achse(H * .75)], [.22, .18, .135, .115, .045], wz, aeste if DET[0] >= 1 else (), tris=520)
    # Äste in lockeren Quirlen, unten lang und hängend, oben kurz und aufrecht
    ph = 0.0
    for i in range(st):
        f = i / (st - 1)
        z = F_["z"] + .16 + (H - F_["z"] - .62) * f ** .92
        n = F_["b"] - int(round(f * 3.4)) if DET[0] >= 1 else max(5, F_["b"] - 2 - int(round(f * 2)))
        r = F_["r"] * ((1 - f) ** .82 * .84 + .20)
        ph += 2.4 / max(n, 1) + R.uniform(.2, .5)
        for j in range(n):
            a = ph + T2 * j / n + R.uniform(-.14, .14)
            l = r * R.uniform(.80, 1.16) * (1 if DET[0] >= 1 else 1.08)
            if F_.get("luecke") is not None and abs(((a - F_["luecke"] + math.pi) % T2) - math.pi) < .75 and i in (1, 2):
                l *= .45   # hier ist etwas abgebrochen
            zz = z + R.uniform(-.09, .09)
            zweig(achse(zz) + (0, 0, .10), (math.cos(a), math.sin(a), 0), l, l * R.uniform(.36, .46) * (1 if DET[0] >= 1 else 1.12) + .05, l * (.62 - .34 * f) * R.uniform(.8, 1.15), "nadel", .22 + .16 * f + R.uniform(-.07, .10), R)
    # Kern verdeckt den Durchblick, Wipfel mit eigenem Schwung
    P = [achse(F_["z"] + .10 + (H - F_["z"] - (.72 if F_.get("doppel") else .30)) * u) for u in (0, .35, .7, 1)]
    kr = 1 if DET[0] >= 1 else .74   # von weitem sieht man ihn zwischen den Kränzen: schmaler und nicht schwarz
    strang(P, [F_["r"] * .34 * kr, F_["r"] * .30 * kr, F_["r"] * .17, .03], "nadel", 7, ton=.02 if DET[0] >= 1 else .20, ende="plan")
    for sp in ((0, 0),) if not F_.get("doppel") else ((-.13, .04), (.15, -.05)):
        t = achse(H - .52) + (*sp, -.12 if F_.get("doppel") else 0)
        g = np.array((bx * .30 + sp[0] * .6, by * .30 + sp[1] * .6, 0))
        for j in range(5 if DET[0] >= 1 else 4):
            a = ph + j * 1.3
            zweig(t, (math.cos(a), math.sin(a), 0), .27 * R.uniform(.8, 1.2), .15, -.16, "nadel", .42, R, .05)
        for j in range(4 if DET[0] >= 1 else 3):   # steiler Kranz um den Trieb statt eines nackten Kegels
            a = ph + .5 + j * T2 / (4 if DET[0] >= 1 else 3)
            zweig(t + g * .5 + (0, 0, .16), (math.cos(a), math.sin(a), 0), .17 * R.uniform(.85, 1.15), .10, -.24, "nadel", .50, R, .10)
        strang([t - (0, 0, .1), t + (0, 0, .20) + g * .4, t + g + (0, 0, .50)], [.085, .052, .010], "nadel", 6, ton=.60, sm=2, ende="plan")
    if k == 0 and DET[0] >= 1:   # Zapfen
        for j in range(4):
            a = ph + j * 1.9
            c = achse(H * .60) + (math.cos(a) * F_["r"] * .36, math.sin(a) * F_["r"] * .36, -.10)
            drehteil([(0, 0), (.030, .02), (.040, .06), (.026, .12), (0, .15)], "plank2", 6, c - (0, 0, .12), (0, 0, 1), ton=.4)
    return ao(A.part(), .75, tief=.86)


def laubbaum(k, art="", genagt=False):
    """0 breite Eiche mit Gabel, 0b schief und einseitig, 1 hohe Birkenform in Stockwerken, 1b vielstämmig, 2 angenagt und verbunden"""
    A, R = Asset(f"puff{k}{art}"), rs("laub", k, art)
    m = "leaf3" if k == 1 else "leaf2"
    wz = [(a + R.uniform(-.25, .25), R.uniform(.34, .50), R.uniform(.065, .095)) for a in np.linspace(.2, 5.5, 5)]
    key, nah = f"{k}{art}", DET[0] >= 1
    if key == "0":
        w, r = [(0, 0, -.1), (0, 0, .10), (.05, 0, .55), (.02, .03, 1.05), (-.02, .05, 1.35)], [.25, .21, .155, .14, .12]
        ae = [([(-.0, .05, 1.20), (-.38, .02, 1.55), (-.62, -.05, 1.95)], [.10, .075, .05]), ([(.02, .03, 1.15), (.42, .16, 1.48), (.70, .22, 1.80)], [.10, .07, .045]), ([(0, .05, 1.3), (.06, -.10, 1.8), (.0, -.1, 2.3)], [.10, .08, .05])]
        bl = [((-.60, -.08, 2.02), .60), ((.66, .22, 1.92), .54), ((.02, -.05, 2.52), .64), ((.08, .58, 2.20), .48), ((-.10, -.60, 2.02), .47), ((.52, -.40, 2.38), .40)]
    elif key == "0b":
        w, r = [(0, 0, -.1), (0, 0, .10), (-.10, 0, .50), (-.32, .02, .98), (-.40, .02, 1.30)], [.25, .21, .155, .135, .11]
        ae = [([(-.36, .02, 1.1), (-.05, .10, 1.42), (.38, .12, 1.62)], [.10, .07, .045]), ([(-.40, .02, 1.25), (-.62, -.05, 1.65), (-.60, -.05, 2.2)], [.09, .07, .05]), ([(-.24, .01, .80), (-.48, -.22, .92), (-.62, -.36, .90)], [.05, .035, .018])]
        bl = [((.40, .14, 1.86), .50), ((-.56, -.02, 2.12), .62), ((-.12, .22, 2.50), .52), ((-.98, .12, 1.78), .38), ((-.20, -.46, 2.02), .44)]
    elif key == "1":
        w, r = [(0, 0, -.1), (0, 0, .10), (.04, .02, .8), (-.05, .02, 1.6), (.04, 0, 2.5), (.02, 0, 2.9)], [.19, .155, .115, .095, .07, .04]
        ae = [([(.02, .02, 1.05), (.36, .10, 1.30), (.52, .12, 1.45)], [.06, .045, .03]), ([(-.04, .02, 1.5), (-.38, -.06, 1.80), (-.48, -.06, 1.98)], [.06, .045, .03])]
        bl = [((.50, .12, 1.60), .42), ((-.48, -.08, 2.05), .46), ((.24, -.16, 2.36), .46), ((-.06, .24, 2.72), .46), ((.02, -.02, 3.14), .36), ((-.12, .44, 1.80), .34)]
    elif key == "1b":
        w, r = [(0, 0, -.1), (0, 0, .06), (.12, .02, .45), (.26, .04, 1.10), (.30, .02, 1.9)], [.20, .17, .105, .085, .05]
        ae = [([(-.02, 0, .10), (-.16, .08, .60), (-.40, .14, 1.2), (-.46, .16, 1.9)], [.11, .09, .07, .045]), ([(0, -.03, .10), (.02, -.20, .7), (-.02, -.34, 1.35)], [.10, .075, .045])]
        bl = [((.38, .05, 2.22), .52), ((-.52, .16, 2.14), .50), ((-.02, -.40, 1.76), .44), ((-.04, .10, 2.62), .46), ((.20, .50, 1.86), .36)]
    else:
        w, r = [(.03, 0, .60), (.04, 0, .85), (.02, .02, 1.3)], [.137, .128, .115]
        ae = [([(.02, .02, 1.2), (-.34, .06, 1.55), (-.55, .10, 1.9)], [.09, .07, .045]), ([(.02, .02, 1.2), (.40, -.06, 1.52), (.60, -.08, 1.78)], [.09, .06, .04]), ([(.02, .02, 1.25), (.10, .08, 1.8), (.1, .1, 2.3)], [.09, .075, .05])]
        bl = [((-.54, .10, 2.02), .52), ((.60, -.10, 1.96), .50), ((.06, .06, 2.58), .60), ((.05, .54, 2.10), .42), ((.0, -.52, 2.16), .44)]
    rinde = "birke" if k == 1 else "trunk"
    if genagt:
        stamm([(0, 0, -.1), (0, 0, .06), (.01, 0, .30)], [.23, .20, .155], wz, tris=360, oben=.285), plastik(nagung(.150, .140, .27, .62, .058, c=(.015, 0), reihen=5), "bite", .016, 520, ab=.03, ton=.6)
        stamm(w, r, [], ae, tris=380), verband(.140, .14, .82, 1.6), spaene(9, .62)
    else:
        stamm(w, r, wz, ae, tris=760, m=rinde)
    krone(bl, m, 430 if k != 1 else 400, .185 if k != 1 else .155, 300, seed=hash_(key), streu=.56)
    return ao(A.part(), .8, tief=.80)


def busch(art=""):
    A = Asset("bush" + art)
    bl = [((0, 0, .34), .44), ((.42, .10, .26), .34), ((-.40, -.12, .24), .32), ((.05, -.38, .22), .30), ((-.08, .36, .28), .32)] if not art else [((-.10, 0, .30), .36), ((.30, .06, .46), .34), ((-.46, .14, .20), .27), ((.52, -.18, .22), .28), ((.02, -.32, .20), .26)]
    s = krone(bl, "leaf2" if not art else "leaf", 165 if not art else 145, .165, 130, seed=5 + len(art), streu=.56, buckel=.07)
    if DET[0] >= 1:
        R = rs("beeren", art)
        for _ in range(9 if art else 7):   # Beeren, oder Blüten
            a = R.uniform(0, T2)
            p = auf(s, (math.cos(a) * 1.4, math.sin(a) * 1.4, R.uniform(.35, .8)), (-math.cos(a), -math.sin(a), -.12), .035)
            if art:
                eikorp_(p, .038, "hatrot")
            else:
                drehteil([(.055, .012), (.030, .0), (0, .018)], "rose", 6, p, (math.cos(a), math.sin(a), .6), ton=.5)
    for a in (.5, 2.4, 4.2):
        strang([(0, 0, -.06), (.10 * math.cos(a), .10 * math.sin(a), .12), (.20 * math.cos(a), .20 * math.sin(a), .26)], [.045, .035, .02], "trunk", 5)
    return ao(A.part(), .45, tief=.85)


def eikorp_(c, r, m, nu=8, nv=5, ton=.5, r2=None):
    drehteil([(0, -r)] + [(r * math.cos(t), (r2 or r) * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, nv + 1)[1:-1]] + [(0, r2 or r)], m, nu, c, ton=ton, crease=90)


# Mais ----------------------------------------------------------------------------------------------------
def maisblatt(o, a, L, w, steig, fall, k, dreh=0.0):
    """Langes, am Nerv gefaltetes Blatt: steigt aus der Scheide auf, knickt über und hängt"""
    d, q = np.array((math.cos(a), math.sin(a), 0)), np.array((-math.sin(a), math.cos(a), 0))
    st = ((0, .55, .0), (.20, .85, .30), (.45, 1.0, .42), (.72, .78, .16), (1.0, .0, -.34)) if DET[0] >= 1 else ((0, .6, 0), (.42, 1.0, .42), (1.0, .0, -.30))
    V, K, N, T = [], [], [], []
    for i, (t, b, z) in enumerate(st):
        c = np.asarray(o, float) + d * L * t * (1 - .12 * t) + (0, 0, steig * L * z if z > 0 else fall * L * z / .34 * .34)
        qq = q * math.cos(dreh * t) + np.array((0, 0, 1.)) * math.sin(dreh * t)
        n = np.array((0, 0, 1.)) - d * (.8 - 1.6 * t) * .6
        if b == 0:
            V.append(c), K.append(k + .30), N.append(n)
        else:
            V += [c - qq * w * b + (0, 0, .30 * w * b), c, c + qq * w * b + (0, 0, .30 * w * b)]
            K += [k + .06, k + .22, k + .06]
            N += [n - qq * .5, n, n + qq * .5]
    m = len(st)
    for i in range(m - 2):
        a0, b0 = i * 3, i * 3 + 3
        T += [(a0, a0 + 1, b0 + 1), (a0, b0 + 1, b0), (a0 + 1, a0 + 2, b0 + 2), (a0 + 1, b0 + 2, b0 + 1)]
    e = (m - 2) * 3
    T += [(e, e + 1, e + 3), (e + 1, e + 2, e + 3)]
    N = np.array(N)
    teil(V, N / np.linalg.norm(N, axis=1)[:, None], np.array(T)[:, ::-1], "leaf3", K=np.clip(K, 0, 1))


def mais(art=""):
    A, R = Asset("corn" + art), rs("mais", art)
    nah = DET[0] >= 1
    halme = [(.15, .02, 1.72, .13), (-.14, .06, 1.44, -.16)] if not art else [(.05, -.10, 1.86, -.17), (-.10, .14, 1.20, .30)]
    for s, (x, y, h, nei) in enumerate(halme):
        bg = lambda z: np.array((x + nei * (z / h) ** 2, y + nei * .4 * (z / h) ** 2, z))
        strang([bg(-.08), bg(h * .5), bg(h)], [.036, .030, .018], "leaf3", 4 if nah else 3, ton=.42, ende="offen")
        nb = 5 if nah else 3
        for i in range(nb):
            z = .22 + (h - .42) * i / (nb - 1)
            maisblatt(bg(z), i * 2.55 + s * 1.4 + R.uniform(-.4, .4), (.66 - .06 * i) * R.uniform(.85, 1.15) * (1 if nah else 1.1), (.078 if i < nb - 1 else .055) * (1 if nah else 1.5), R.uniform(.55, .95), R.uniform(.9, 1.6), .26 + .10 * i / nb + R.uniform(-.08, .12), R.uniform(-.5, .5))
        if s == 0 or art:   # Kolben: Körner schauen aus den Hüllblättern, oben welke Fäden
            a = 1.1 + s * 2.6
            d = np.array((math.cos(a), math.sin(a), 0))
            c = bg(h * .52) + d * .055
            ax = d * .42 + (0, 0, 1)
            if nah:
                drehteil([(.028, .0), (.046, .06), (.050, .13), (.036, .21), (.0, .255)], "korn", 7, c, ax, ton=.5, crease=70)
                for q in (-1, 0, 1):
                    u = np.cross(d, (0, 0, 1)) * q * .8 + d * (.5 if q else 1)
                    u /= np.linalg.norm(u)
                    strang([c + u * .020, c + u * .056 + (0, 0, .09), c + u * .066 + (0, 0, .19)], [.7, 1, .12], "leaf3", flach=(.075, .010), up=u, ton=.70)
                strang([c + ax * .22, c + ax * .27 + d * .02, c + ax * .27 + d * .06 - (0, 0, .05)], [.014, .016, .006], "braue", 4)
            else:
                drehteil([(.03, 0), (.055, .12), (0, .26)], "korn", 4, c, ax, ton=.5)
        t = bg(h)
        for i in range(4 if nah else 2):   # Rispe
            a = i * 1.57 + s
            strang([t - (0, 0, .03), t + (.05 * math.cos(a), .05 * math.sin(a), .15), t + (.13 * math.cos(a), .13 * math.sin(a), .22 - .05 * (i % 2))], [.010, .016, .005], "straw", 3, ende="offen", ton=.6)
    return ao(A.part(), .45, tief=.75)


# Stein ---------------------------------------------------------------------------------------------------
def brocken(c, s, seed, n=9, k=.06, lagen=0.0, neig=(0, 0), tiefe=.9, sprung=.34):
    """Fels aus Bruchflächen: Ebenen schneiden den Block, waagrechte Bänke treten verschieden weit vor"""
    R, c, s = rs("fels", seed), np.array(c, float), np.array(s, float)
    e = []
    for i in range(n):
        a = T2 * i / n + R.uniform(-.28, .28)
        d = np.array((math.cos(a), math.sin(a), R.uniform(-.10, .42)))
        e.append((d / np.linalg.norm(d), R.uniform(.74, 1.0)))
    for i in range(3):
        a = R.uniform(0, T2)
        d = np.array((.32 * math.cos(a), .32 * math.sin(a), 1))
        e.append((d / np.linalg.norm(d), R.uniform(.82, 1.0)))
    nx, ny = neig
    def f(P):
        q = (P - c) / s
        z = q[:, 2] + nx * q[:, 0] + ny * q[:, 1]
        o = None
        for d, r in e:
            t = (q @ d.astype(F)) - F(r)
            if o is None:
                o = t
            else:
                h = np.maximum(k * 2 - np.abs(o - t), 0) / (k * 2)
                o = np.maximum(o, t) + h * h * k * .5
        o = o * F(s.min())
        if lagen:   # Bänke: jede springt eigen weit zurück, die Fuge ist ausgewaschen
            L = z * s[2] / lagen + .35 * rausch(P, .9, seed)
            i = np.floor(L)
            fr = L - i
            vor = np.sin(i * 12.9898 + seed) * 43758.5453
            vor = vor - np.floor(vor)
            o = o + F(lagen * sprung) * vor.astype(F) + F(lagen * .30) * np.exp(-(np.minimum(fr, 1 - fr) / .11) ** 2) * (np.abs(q[:, 2]) < .93)
        o = o + F(.030) * rausch(P, 2.6, seed) + F(.012) * rausch(P, 7.5, seed + 1)
        return np.maximum(o * F(.8), -q[:, 2] * F(s[2]) - F(tiefe * s[2])).astype(F)
    return S(f, c - s * 1.12, c + s * 1.12)


def steinton(seed):
    return lambda P, N: np.clip(.5 + .22 * rausch(P, 1.3, seed) + .12 * N[:, 2], 0, 1)


def fels(k):
    A = Asset(f"rock{k}")
    t = (1150, 1250, 1350)[k]
    if k == 0:   # eine schräge Platte, halb versunken, mit abgeplatzter Ecke
        s = brocken((0, 0, .08), (.70, .52, .44), 3, 8, lagen=.20, neig=(.45, .15), sprung=.24, tiefe=.7).cut(brocken((.52, -.34, .46), (.34, .30, .26), 9, 7), .03)
    elif k == 1:   # Block mit herausgefallenem Stück daneben
        s = brocken((-.10, 0, .12), (.62, .50, .50), 5, 9, lagen=.30, neig=(-.30, .1), sprung=.20, tiefe=.7).u(brocken((.58, .14, .02), (.30, .27, .22), 6, 7, neig=(.3, 0)))
    else:   # zwei aufeinander
        s = brocken((0, 0, .04), (.72, .54, .30), 7, 9, lagen=.20, sprung=.26).u(brocken((-.14, .06, .38), (.44, .36, .24), 8, 8, neig=(.35, .2), tiefe=1.0, k=.09).rot(.10, -.14, .3, at=(-.14, .06, .38)), .02)
    plastik(s, "rock", .030, t, ab=.05, ton=steinton(k))
    if DET[0] >= 1:   # Schutt am Fuss
        R = rs("schutt", k)
        for _ in range(4):
            a, r = R.uniform(0, T2), R.uniform(.62, .86)
            plastik(brocken((r * math.cos(a), r * .8 * math.sin(a), .0), (.11, .09, .07), R.randint(99), 6, k=.1), "rock", .022, 36, ab=.03, ton=.5)
    moos(s, k)
    return ao(A.part(), .5)


def moos(s, seed, n=26, z=.5):
    """Moospolster auf der Schulter des Steins, nur wo Wasser stehen bleibt"""
    c = [(s.lo[0] + s.hi[0]) / 2 + .12 * math.sin(seed * 2.1), (s.lo[1] + s.hi[1]) / 2 + .14, s.hi[2]]
    m = s.off(.022).i(ei((c[0], c[1], c[2] - .10), (.22, .17, .16)).disp(lambda P: F(.07) * rausch(P, 6, seed), .06), .03).disp(lambda P: F(.012) * rausch(P, 26, 4))
    try:
        plastik(m, "leaf3", .022 if DET[0] >= 1 else .05, 150 if DET[0] >= 1 else 34, ab=.03, ton=lambda P, N: .20 + .25 * rausch(P, 9, 2))
    except (ValueError, RuntimeError):
        pass


def kissen(k):
    """Felsbank in der Böschung: zwei, drei Lagen, verschieden weit ausgewaschen, hinten im Hang"""
    A = Asset(f"kissen{k}")
    w = (1.78, 1.38, 1.02)[k]
    s = brocken((0, 0, .06), (w, .84, .50), 21 + k, 10, k=.09, lagen=.36, neig=(.03 * (k - 1), 0), tiefe=1.0)
    if k == 0:
        s = s.u(brocken((w * .74, -.02, -.12), (.74, .66, .36), 31, 8, k=.09, lagen=.3), .03)
    elif k == 1:
        s = s.cut(platte([(-.20, -2), (-.13, -2), (-.02, 2), (-.12, 2)], 2, -2, 2, .02), .05)   # durchgehende Kluft
    else:
        s = s.u(brocken((-.36, -.34, -.30), (.46, .40, .24), 33, 7, k=.09), .03)
    plastik(s, "kissen", .046, (820, 700, 560)[k], ab=.07, ton=steinton(k + 5))
    return ao(A.part(), .8, ground=False)


def stumpf():
    """Fertig genagter Stumpf: die Spitze zeigt Reihe um Reihe die Zähne"""
    A = Asset("stump")
    wz = [(a, .52 + .06 * math.sin(a * 5), .10) for a in (.3, 1.5, 2.6, 3.9, 5.1)]
    stamm([(0, 0, -.1), (0, 0, .10), (0, 0, .36)], [.32, .30, .275], wz, tris=760, oben=.31)
    def f(P):
        z, a = P[:, 2], np.arctan2(P[:, 1], P[:, 0])
        r = np.interp(z, [.28, .36, .50, .66, .80], [.268, .235, .135, .060, .012]).astype(F)
        q = (z - .28) / .115
        i = np.floor(q)
        mul = np.abs(np.sin(a * (5 - np.minimum(i, 3)) + i * 1.9)) * np.sqrt(np.clip(1 - (2 * (q - i) - 1) ** 2, 0, 1))
        return np.maximum((np.hypot(P[:, 0], P[:, 1]) - r * (1 - F(.24) * mul)) * F(.62), np.maximum(.27 - z, z - .80)).astype(F)
    plastik(S(f, (-.3, -.3, .26), (.3, .3, .82)), "bite", .013, 900, ab=.03, ton=.55)
    spaene(12, .85)
    for a, l in ((2.0, .26), (4.6, .20)):   # Pilze
        c = np.array((.30 * math.cos(a), .30 * math.sin(a), .16))
        drehteil([(0, .0), (.085, .012), (.07, .045), (0, .06)], "leder", 9, c, (0, 0, 1), ton=.5), drehteil([(0, .0), (.055, .01), (.045, .035), (0, .045)], "leder", 8, c + (.03, 0, .09), (0, 0, 1), ton=.5)
    return ao(A.part())


def felsgurt():
    """Der Fels könnte wegrollen. Er wurde gesichert."""
    A = Asset("felsgurt")
    s = brocken((0, 0, .46), (1.16, .88, .80), 41, 10, k=.07, lagen=.42, neig=(.12, .05))
    plastik(s, "rock", .042, 1900, ab=.06, ton=steinton(4)), moos(s, 3)
    for y in (-.30, .28):
        P = [(-1.66, y, .06)]
        for a in np.linspace(math.pi * .97, .03 * math.pi, 15):
            P.append(tuple(auf(s, (1.9 * math.cos(a), y, .40 + 1.5 * math.sin(a)), (-math.cos(a), 0, -math.sin(a)), .016)))
        P.append((1.66, y, .06))
        strang(P, 1, "belt", flach=(.16, .020), up=lambda p: (p[0], 0, p[2] - .3), ton=.5)
        for q in (-1, 1):   # angespitzte Pflöcke, die Köpfe vom Einschlagen gespalten
            plastik(rohr([(q * 1.56, y, -.12), (q * 1.72, y, .30)], [.062, .066]), "trunk", .018, 130, ab=.03), drehteil([(.066, -.01), (.072, .02), (.060, .035), (0, .032)], "bite", 9, (q * 1.725, y, .305), (q * .35, 0, 1), ton=.5)
    p = auf(s, (.34, -.30, 2.4), (0, 0, -1), .03)
    n = sdf.grad(s, np.array([p], F), .05)[0]
    x = np.cross((0, 1, 0), n)
    x /= np.linalg.norm(x)
    schnalle_(p + n * .02, .34, np.stack([np.cross(n, x), -x, n], 1))
    pf = (-1.02, -1.12)
    strang([(pf[0], pf[1], -.2), (pf[0] + .01, pf[1], .30), (pf[0] - .02, pf[1], .96)], [.052, .048, .040], "trunk", 8)
    for z, w, dr, bi in ((.76, .98, .05, [(.98, 1, .06)]), (.50, .90, -.03, None)):
        brett((pf[0] - w / 2, pf[1] - .075, z - dr * w / 2), (pf[0] + w / 2, pf[1] - .075, z + dr * w / 2), .235, .042, "post", up=(0, -1, 0), fase=.010, n=3, bogen=.004, schief=(.02, .03), biss=bi, ton=.52)
        for x in (-.03, .04):
            schraube((pf[0] + x, pf[1] - .098, z), (0, -1, 0), .013, "nagel")
    text("FELS.", (pf[0], pf[1] - .100, .76), .165, depth=.010, rot=.05), text("GESICHERT.", (pf[0], pf[1] - .100, .50), .108, depth=.010, rot=-.03)
    return ao(A.part(), .8)


def wolke():
    A, R = Asset("wolke"), rs("wolke")
    l = [ei(((i / 10 - .5) * 6.2, R.uniform(-.45, .45), .30 + .10 * R.uniform()), (r, r * .82, r * .80)) for i in range(11) for r in [.62 + .66 * math.sin(math.pi * i / 10) * R.uniform(.72, 1.12)]] + [ei((x, .0, 1.0 + .2 * R.uniform()), (.62, .5, .5)) for x in (-1.1, .3, 1.2)]
    s = alle(l, .16).disp(lambda P: F(.07) * rausch(P, 1.6, 3), .07).i(eben((0, 0, -.12), (0, 0, -1)), .4)
    plastik(s, "cloud", .12, 1100, ab=.2)
    return ao(A.part(), 1.2, ground=False)


NATUR = [(tanne, 0), (tanne, 0, "b"), (tanne, 1), (tanne, 1, "b"), (tanne, 2, "", True), (laubbaum, 0), (laubbaum, 0, "b"), (laubbaum, 1), (laubbaum, 1, "b"), (laubbaum, 2, "", True), (busch,), (busch, "b"), (mais,), (mais, "b"),
         (fels, 0), (fels, 1), (fels, 2), (kissen, 0), (kissen, 1), (kissen, 2), (stumpf,), (felsgurt,), (wolke,)]
