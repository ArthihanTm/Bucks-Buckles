"""Vier Biber: gleiche Knochen, vier eigene Skulpturen.

Primär eine schwere Birne ohne Hals mit grossem Kopf. Sekundär Hängebacken, Augenwülste, Schnauze,
Weste, Gurt, Handschuhe. Tertiär Fellbüschel an den Umrissen, Nähte, Schuppen, Kratzer.
"""
from kit import *
from kit import _R

BONES = {  # Name: (Elternteil, Ursprung x rechts, y vorwärts, z hoch)
    "hips": ("", 0, 0, .22), "spine": ("hips", 0, 0, .40), "head": ("spine", 0, .01, .66), "helmet": ("head", 0, 0, 1.06), "teeth": ("head", 0, .30, .74),
    "pupL": ("head", -.105, .285, .915), "pupR": ("head", .105, .285, .915), "lidL": ("head", -.105, .205, .915), "lidR": ("head", .105, .205, .915), "browL": ("head", -.11, .27, 1.03), "browR": ("head", .11, .27, 1.03),
    "armL": ("spine", -.27, .03, .58), "handL": ("armL", -.43, .09, .40), "armR": ("spine", .27, .03, .58), "handR": ("armR", .43, .09, .40),
    "legL": ("hips", -.16, 0, .20), "footL": ("legL", -.17, .02, .06), "legR": ("hips", .16, 0, .20), "footR": ("legR", .17, .02, .06),
    "tail1": ("hips", 0, -.27, .17), "tail2": ("tail1", 0, -.60, .11), "cheekL": ("head", -.17, .20, .79), "cheekR": ("head", .17, .20, .79),
}
SH, TH = (.27, .58), math.radians(47)   # Schulter und Drehung in die T-Haltung


def tpose(s, x, y, z):
    """Punkt um die Schulter nach aussen drehen"""
    dx, dz = s * x - SH[0], z - SH[1]
    return (s * (SH[0] + dx * math.cos(TH) - dz * math.sin(TH)), y, SH[1] + dx * math.sin(TH) + dz * math.cos(TH))


for _n, _s in (("handL", -1), ("handR", 1)):
    BONES[_n] = (BONES[_n][0],) + tpose(_s, *BONES[_n][1:])
NAMES = list(BONES)
HAND = BONES["handR"][1:]

# Eigenheiten: Haltung steckt im Gesicht, nicht nur in der Farbe
ART = [
    dict(name="Prokurist", backe=.90, braue="streng", bueschel=.62, wirbel=0, sack=.6, zahn="gerade", bauch=.97, ohr=.92, auge=(.090, .094, .110)),
    dict(name="Klatscher", backe=1.10, braue="hoch", bueschel=1.25, wirbel=1, sack=.3, zahn="luecke", bauch=1.02, ohr=1.12, auge=(.101, .102, .121)),
    dict(name="Gleichmut", backe=1.16, braue="schwer", bueschel=.85, wirbel=0, sack=1.5, zahn="lang", bauch=1.05, ohr=.96, auge=(.093, .096, .106)),
    dict(name="Pfropf", backe=.98, braue="zottig", bueschel=1.45, wirbel=2, sack=.9, zahn="splitter", bauch=.98, ohr=1.0, auge=(.094, .097, .113)),
]


def seg_d(P, a, b):
    a, b = np.array(a, F), np.array(b, F)
    ab = b - a
    t = np.clip(((P - a) @ ab) / max(1e-6, float(ab @ ab)), 0, 1)[:, None]
    return np.linalg.norm(P - (a + ab * t), axis=1)


def skin(p):
    """Gewichte aus dem Abstand zu den Gliedmassen, damit die Haut weich mitgeht. Büschel hängen an ihrem Ankerpunkt."""
    V, G = p["B"], p["G"]
    s = {"hips": ((0, 0, .12), (0, 0, .34), .36), "spine": ((0, 0, .42), (0, 0, .58), .33), "head": ((0, .02, .76), (0, 0, 1.02), .28), "cheekL": ((-.20, .17, .78), (-.17, .20, .775), .062), "cheekR": ((.20, .17, .78), (.17, .20, .775), .062),
         "armL": ((-.31, .04, .60), (-.42, .07, .59), .095), "armR": ((.31, .04, .60), (.42, .07, .59), .095), "handL": ((-.52, .09, .57), (-.62, .10, .54), .085), "handR": ((.52, .09, .57), (.62, .10, .54), .085),
         "legL": ((-.16, 0, .17), (-.17, .01, .09), .11), "legR": ((.16, 0, .17), (.17, .01, .09), .11), "tail1": ((0, -.27, .18), (0, -.5, .13), .10), "tail2": ((0, -.62, .11), (0, -1.0, .06), .12)}
    names = list(s)
    D = np.stack([(np.maximum(seg_d(V, a, b), .004) / r) ** -7 for a, b, r in s.values()], 1)
    J, W = np.zeros((len(V), 4), np.uint8), np.zeros((len(V), 4), F)
    o = np.argsort(-D, 1)[:, :4]
    w = np.take_along_axis(D, o, 1)
    w /= w.sum(1, keepdims=True)
    J[:], W[:] = np.array([NAMES.index(n) for n in names])[o], w
    r_ = np.array([g == "rumpf" for g in G])   # Stoff hängt am Leib, nicht an den Armen
    if r_.any():
        t = D[r_, 1] / (D[r_, 0] + D[r_, 1])
        J[r_] = (NAMES.index("spine"), NAMES.index("hips"), 0, 0)
        W[r_] = np.stack([t, 1 - t, t * 0, t * 0], 1)
    for i, g in enumerate(G):
        if g and g not in ("skin", "rumpf"):
            J[i], W[i] = (NAMES.index(g), 0, 0, 0), (1, 0, 0, 0)
    q = np.round(W * 255)
    q[:, 0] += 255 - q.sum(1)
    return J, q / 255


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


def rund(s, z, w, h=0.0, cy=0.0):
    """Punkt auf dem Rumpf in Höhe z unter dem Winkel w (0 rechts, 90 vorn)"""
    a = math.radians(w)
    d = np.array((math.cos(a), math.sin(a), 0))
    return auf(s, d * .75 + (0, cy, z), -d, h)


def fluss(P):
    """Haarrichtung, gleich wie im Shader (FELL)"""
    st = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
    mix = lambda a, b, t: a + (b - a) * t[:, None]
    k = P - np.array((0, .50, .84), F)
    k /= np.linalg.norm(k, axis=1)[:, None]
    f = mix(np.tile(np.array((0, -.22, -1.), F), (len(P), 1)), k, st(.56, .74, P[:, 2]))
    f = mix(f, np.array((0, -1., -.35), F), st(.26, .40, -P[:, 1]))
    a = np.zeros_like(P)
    a[:, 0], a[:, 2] = np.sign(P[:, 0]), -.2
    return mix(f, a, st(.34, .44, np.abs(P[:, 0])))


def buschel(p, n, f, L, w, tag="skin", m="fur", ton=.3, hoch=.35, biegung=0.0, anker=None, spitz=1.0):
    """Eine Strähne: am Ansatz im Fell versenkt, Grat in der Mitte, Spitze legt sich an. Normalen folgen der Haut, damit sie nicht wie Stacheln wirkt."""
    p, n = np.asarray(p, float), np.asarray(n, float)
    f = f - n * (f @ n)
    f = f / max(np.linalg.norm(f), 1e-6)
    s = np.cross(n, f)
    f2 = f + s * biegung
    V, N = [], []
    for t, b, h in ((0, 1.0, -.10), (.38, 1.05, .30 * hoch), (.74, .62 * spitz, .42 * hoch)):
        c = p + f * L * t * .5 + f2 * L * t * .5 + n * L * h
        for k in (-1, 0, 1):
            V.append(c + s * k * w * b * .5 + n * (w * .22 * b if k == 0 else -w * .10))
            N.append(n * .82 + s * k * .55 - f * .12 * (1 - t))
    V.append(p + f * L * .4 + f2 * L * .6 + n * L * .22 * hoch)
    N.append(n * .8 + f * .35)
    T = []
    for r in (0, 3):
        for k in (0, 1):
            T += [(r + k, r + k + 1, r + k + 4), (r + k, r + k + 4, r + k + 3)]
    T += [(6, 7, 9), (7, 8, 9), (8, 6, 9), (3, 6, 8), (3, 8, 5)]
    N = np.array(N)
    N /= np.linalg.norm(N, axis=1)[:, None]
    K = np.clip([ton - .03] * 3 + [ton] * 3 + [ton + .02] * 3 + [ton + .05], 0, 1)
    a = np.tile(np.asarray(p if anker is None else anker, F), (10, 1))
    W = [.42] * 3 + [.5] * 3 + [.53] * 3 + [.60]
    A = np.array(T)
    if np.dot(np.cross(V[1] - V[0], V[4] - V[0]), n) < 0:
        A = A[:, ::-1]
    return teil(V, N, A, m, tag, W=W, K=K, B=a)


def koerper(q):
    """Der Leib als eine Masse"""
    b, k = q["bauch"], q["backe"]
    rumpf = ei((0, .02, .335), (.375 * b, .345 * b, .262)).u(ei((0, -.10, .265), (.325 * b, .275, .195)), .12).u(ei((0, -.01, .555), (.300, .270, .235)), .17)
    rumpf = rumpf.disp(lambda P: rausch(P, 3.1, 4) * F(.008))
    kopf = ei((0, -.02, .885), (.268, .262, .212)).u(ei((0, -.09, .80), (.235, .20, .20)), .10)
    kopf = kopf.u(ei((.172 * (.9 + .1 * k), .105, .782 - .012 * (k - 1) * 8), (.150 * k, .165, .118 * (.7 + .3 * k)), (0, .22, -.25)).mir(), .075)
    kopf = kopf.u(rohr([(.030, .218, 1.000), (.105, .232, 1.022), (.185, .165, .985)], [.036, .046, .036]).mir(), .05)   # Augenwulst
    kopf = kopf.u(kapsel((0, .12, .88), (0, .315, .842), .098, .062), .06)
    schn = ei((.076, .292, .788), (.096, .104, .080), (0, 0, -.18)).mir().u(ei((0, .30, .815), (.088, .085, .062)), .035)
    kopf = kopf.u(schn, .032)
    kopf = kopf.u(ei((0, .235, .694), (.088, .092, .044)), .030)   # Unterkiefer
    kopf = kopf.cut(ei((0, .355, .716), (.088, .080, .022)), .022).cut(kapsel((0, .405, .815), (0, .385, .755), .0075), .016)
    kopf = kopf.cut(ei((.105, .285, .912), (q["auge"][0] * .98, .06, q["auge"][2] * .96)).mir(), .03)
    o = q["ohr"]
    ohr = ei((.226, -.035, 1.028), (.070 * o, .034, .078 * o), (0, .35, .25)).cut(ei((.236, .004, 1.032), (.044 * o, .026, .052 * o), (0, .35, .25)), .012)
    kopf = kopf.u(ohr.mir(), .022)
    arm = rohr([(.19, .015, .598), (.32, .040, .606), (.42, .070, .590), (.500, .088, .570)], [.106, .092, .082, .072], .03)
    bein = ei((.168, .035, .165), (.132, .165, .115)).u(kapsel((.17, .01, .13), (.175, .02, .06), .098, .082), .05)
    schw = rohr([(0, -.20, .215), (0, -.36, .170), (0, -.54, .125)], [.150, .108, .070], .03)
    leib = rumpf.u(kopf, .060).u(arm.mir(), .055).u(bein.mir(), .06).u(schw, .08)
    def relief(P):
        f = fluss(P)
        f = f / np.maximum(np.linalg.norm(f, axis=1), 1e-6)[:, None]
        Q = P - f * np.einsum("ij,ij->i", P, f)[:, None] * F(.80)
        frei = np.clip((np.hypot(np.abs(P[:, 0]) - .105, (P[:, 2] - .915) * .86) - .10) / .05, 0, 1)   # Augen bleiben ruhig
        frei = np.where(P[:, 1] < .08, 1, frei) * np.where((P[:, 1] > .27) & (P[:, 2] > .70), .15, 1)
        a = rausch(Q, 17, 3)
        return ((1 - np.abs(a) * 2.2) * .0062 + rausch(Q, 34, 5) * .0022).astype(F) * frei.astype(F) * F(q["bueschel"] ** .5)
    leib = leib.disp(relief, .012)
    return rumpf, kopf, leib


def hell(P, N=None):
    """Bauch, Schnauze, Kinn und Ohrinneres sind heller"""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    e = lambda c, r: np.sqrt(((x - c[0]) / r[0]) ** 2 + ((y - c[1]) / r[1]) ** 2 + ((z - c[2]) / r[2]) ** 2)
    k = np.minimum.reduce([e((0, .34, .37), (.265, .30, .255)), e((.050, .37, .782), (.150, .155, .092)), e((0, .33, .69), (.11, .14, .05)), e((.238, .005, 1.032), (.050, .035, .056)), e((.105, .25, .91), (.122, .085, .130)) + .18])
    return np.clip(.95 - (k - .72) * 1.35, .10, .95)


def handschuh(q, t):
    """Lose geschlossene Faust um eine senkrechte Achse: jeder Stiel läuft durch sie hindurch"""
    x, y, z = HAND[0] + .076, HAND[1] + .015, HAND[2] - .05
    eng = t == 0
    m = "rubber" if eng else "glove"
    r = .0245 if eng else .0285
    ball = quader((x - .040, y - .050, z + .004), (.112, .058, .128 if not eng else .116), .027, (0, 0, .10))
    ball = ball.u(kapsel((x - .062, y - .034, z + .012), (x - .098, y - .022, z + .036), .050, .046), .030)
    form = ball
    for k, (dz, l) in enumerate(((.045, .98), (.0, 1.06), (-.045, .92))):
        weg = [(x + .004, y - .052, z + dz), (x + .050 * l, y - .030, z + dz * 1.05), (x + .060 * l, y + .018, z + dz * 1.02), (x + .028, y + .052, z + dz * .96), (x - .014, y + .050, z + dz * .92)]
        form = form.u(rohr(weg, [r, r * 1.02, r, r * .98, r * .92], .012), .011)
    form = form.u(rohr([(x - .058, y - .012, z + .050), (x - .040, y + .036, z + .066), (x + .004, y + .066, z + .060)], [r * 1.25, r * 1.10, r * .98], .012), .015)
    # Knöchel zeichnen sich ab
    form = form.disp(lambda P: rausch(P, 21, 5) * F(.0016) + rausch(P, 9, 6) * F(.0020))
    stulpe = None
    for s, side in ((1, "R"), (-1, "L")):
        sp = (lambda f: f) if s > 0 else (lambda f: S(lambda P, f=f: f(P * np.array((-1, 1, 1), F)), f.lo * (-1, 1, 1), f.hi * (-1, 1, 1)))
        def sp2(f, s=s):
            if s > 0:
                return f
            lo, hi = f.lo.copy(), f.hi.copy()
            lo[0], hi[0] = -f.hi[0], -f.lo[0]
            return S(lambda P: f(P * np.array((-1, 1, 1), F)), lo, hi)
        tag = "hand" + side
        plastik(sp2(form), m, .0062, 1100, tag, ton=.5, ab=.012)
        a, b = np.array((x - .092, y - .020, z + .034)), np.array((x - .150, y - .010, z + .052))
        X = lambda p, s=s: (s * p[0], p[1], p[2])
        ax = (b - a) / np.linalg.norm(b - a)
        # Stulpe: Stoff mit Dicke, Saum und Gummizug
        w0, w1 = (.056, .062) if eng else (.062, .088)
        pr = [(w0 - .006, 0), (w0 + .003, .006), (w0 + .004, .020), (w0 - .002, .027), (w0 + .008, .036), (w1, .066), (w1 + .004, .074), (w1 - .002, .080), (w1 - .010, .072), (w0 - .006, .040)] if not eng else [(w0 - .008, 0), (w0, .008), (w0 + .002, .034), (w1 + .006, .042), (w1 + .006, .050), (w1 - .004, .052), (w0 - .008, .040)]
        drehteil(pr, m, 18, X(a), X(ax), tag, crease=50, ton=.5)
        A = richt(X(ax))
        if not eng:
            for h, rr in ((.070, w1 + .003),):
                naht([np.array(X(a)) + A[:, 1] * h + (A[:, 0] * math.cos(u) + A[:, 2] * math.sin(u)) * rr for u in np.linspace(0, 6.283, 40)], "belt", .013, .009, .0022, tag=tag)
            for dz in (.045, 0, -.045):   # Ziernähte auf dem Handrücken
                strang([X((x - .060, y - .0795, z + dz * .8)), X((x - .02, y - .0815, z + dz)), X((x + .018, y - .0790, z + dz))], .0032, m, 5, tag, sm=2, ton=.35)
            klo = X((x - .052, y - .0800, z + .0))
        else:
            for dz in (-.03, 0, .03):   # Rillen im Gummi
                strang([X((x - .056, y - .078, z + dz)), X((x - .030, y - .079, z + dz))], .0028, m, 5, tag, ton=.3)


def weste(rumpf, leib, q, t):
    """Offene Warnweste, zu klein: ein einziger Riegel hält sie zusammen, von dort laufen die Falten"""
    unten, oben = .408, .642
    ax, az = .275, .600
    def bereich(P):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        zu = np.exp(-((z - .468) / .045) ** 2)
        spalt = .052 + .055 * np.clip((z - .47) / .17, 0, 1) ** 1.3 + .070 * np.clip((.45 - z) / .06, 0, 1) - .026 * zu   # vorne klafft sie
        d = np.maximum.reduce([z - oben - .010 * np.cos(np.arctan2(y, P[:, 0]) * 2), unten + .006 * np.sin(np.arctan2(y, P[:, 0]) * 5 + 1) - z, np.where(y > 0, spalt - x, -.2)])
        arm = .128 - np.hypot(np.hypot((y - .03) / 1.0, z - az), np.maximum(.17 - x, 0) * 1.4)
        return np.maximum(d, np.where(x > .10, arm, -.2)).astype(F)
    def falten(P):
        x, z = np.abs(P[:, 0]), P[:, 2]
        w, r = np.arctan2(z - .468, x - .03), np.hypot(x - .03, z - .468)
        v = np.where(P[:, 1] > .0, np.cos(w * 8.0) * np.exp(-r / .15) * np.clip(r / .04, 0, 1), 0) * .0075
        h = np.where(P[:, 1] < .08, np.sin(z * 58 + np.sin(P[:, 0] * 11) * 1.3) * np.exp(-((z - .45) / .055) ** 2), 0) * .0035
        return (v + h + rausch(P, 8, 11) * .003).astype(F)
    basis = rumpf.u(ei((0, .0, .60), (.285, .255, .12)), .05).disp(falten, .01)
    R = S(bereich, (-.6, -.6, unten - .02), (.6, .6, oben + .02))
    saum = S(lambda P: np.abs(bereich(P) + F(.011)) - F(.0105), R.lo, R.hi)
    st = basis.shell(.010, .031).i(R, .012)
    st = st.u(basis.shell(.010, .037).i(saum, .008), .004)
    plastik(st, "vest", .0072, 3200, "rumpf", ab=.014, ton=.5, lip=1.6)
    for z0, z1 in ((.436, .470), (.530, .562)):   # Reflexstreifen, aufgenäht
        b = S(lambda P, a=z0, b=z1: np.maximum(np.maximum(a - P[:, 2], P[:, 2] - b), bereich(P) + F(.020)).astype(F), (-.6, -.6, z0), (.6, .6, z1))
        plastik(basis.shell(.024, .0365).i(b, .004), "reflect", .0066, 620, "rumpf", ab=.010, lip=1.6)
        for z in (z0 + .005, z1 - .005):
            for a, b_ in ((-38, 68), (112, 218)):
                pts = [rund(basis, z, w, .0372) for w in np.linspace(a, b_, 26)]
                pts = [p for p in pts if float(bereich(np.array([p], F))[0]) < -.022]
                if len(pts) > 3:
                    naht(pts, "vest", .012, .012, .0019, tag="rumpf")
    # Riegel mit Druckknopf, sichtlich überfordert
    a, b = rund(basis, .470, 64, .040), rund(basis, .466, 116, .040)
    c = rund(basis, .468, 90, .046)
    strang([a, (a + c) / 2 + (0, .006, 0), c, (b + c) / 2 + (0, .006, 0), b], 1, "vest", flach=(.040, .012), up=lambda p: (p[0] * .3, 1, 0), sm=3, tag="rumpf")
    for p in (a, b):
        drehteil([(.0, 0), (.015, 0), (.015, .006), (.009, .011), (0, .011)], "chrome", 12, p + (0, .004, 0), (p[0] * .6, 1, .1), "rumpf")
    return basis


def gurtzeug(basis, rumpf, t):
    """Sicherheitsgeschirr mit viel zu grosser Schnalle. Bänder liegen auf Weste und Fell auf."""
    voll = basis.off(.030).u(rumpf.off(.004), .01)
    # Hüftgurt
    pts = [rund(voll, .318, w, .010) for w in np.linspace(0, 360, 33)[:-1]]
    strang(pts, 1, "belt", flach=(.070, .017), up=lambda p: (p[0], p[1], 0), closed=True, tag="hips")
    for dz in (-.026, .026):
        naht([rund(voll, .318 + dz, w, .020) for w in np.linspace(108, 432, 70)], "garn", .017, .011, .0022, tag="hips")
    weg = [(.345, 71), (.40, 69), (.47, 66), (.535, 61), (.590, 52), (.630, 36), (.648, 12), (.648, -14), (.628, -36), (.585, -54), (.52, -65), (.44, -72), (.35, -77)]
    for s in (1, -1):
        W = [(z, w if s > 0 else 180 - w) for z, w in weg]
        p = [rund(voll, z, w, .011) for z, w in W]
        strang(p, 1, "belt", flach=(.058, .015), up=lambda c: np.array(sdf.grad(voll, np.array([c], F), .01)[0]), sm=2, tag="rumpf")
        for d in (-.021, .021):
            q = glaetten(p, 3)
            tn = np.gradient(q, axis=0)
            nn = sdf.grad(voll, q.astype(F), .01)
            si = np.cross(tn, nn)
            si /= np.linalg.norm(si, axis=1)[:, None]
            naht([a + b * d + n * .0085 for a, b, n in zip(q, si, nn)][2:-2], "garn", .015, .011, .0020, tag="rumpf")
        c = rund(voll, .445, 67 if s > 0 else 113, .024)   # Gurtversteller
        n = sdf.grad(voll, np.array([c], F), .01)[0]
        A = richt((0, .15, 1), n)
        for a_, b_, w_ in ((-.041, -.041, 0), (.041, .041, 0)):
            strang([c + A[:, 0] * a_ - A[:, 1] * .020, c + A[:, 0] * a_ + A[:, 1] * .020], .0068, "chrome", 6, "rumpf")
        for h in (-.020, 0, .020):
            strang([c - A[:, 0] * .041 + A[:, 1] * h, c + A[:, 0] * .041 + A[:, 1] * h], .0062, "chrome", 6, "rumpf")
    # Schnalle vorn: grösser als der Kopf eines Hammers, mit Zahnpaar
    p = rund(voll, .328, 90, .012)
    o = np.array((0, float(p[1]) + .010, .326))
    neig = (-.10, 0, 0)
    rahm = [(-.112, -.078), (.112, -.078), (.120, -.062), (.120, .058), (.104, .080), (-.104, .080), (-.120, .058), (-.120, -.062)]
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = _R(neig), o
    blech(rahm, 1, 0, .034, "chrome", .009, "hips", M=M, ton=.6)
    blech([(x * .80, y * .78 + .002) for x, y in rahm], 1, .030, .039, "dark", .003, "hips", M=M)
    blech([(-.056, -.036), (.056, -.036), (.062, -.028), (.062, .028), (.054, .036), (-.054, .036), (-.062, .028), (-.062, -.028)], 1, .036, .056, "red", .006, "hips", M=M, ton=.5)
    for s in (-1, 1):   # Zahnpaar als Firmenzeichen, geprägt
        blech([(s * .013 - .0105, -.022), (s * .013 + .0105, -.022), (s * .013 + .0105, .020), (s * .013 - .0105, .020)], 1, .052, .0615, "tooth", .003, "hips", M=M)
        for z in (-.055, .055):
            schraube(o + _R(neig) @ np.array((s * .100, .034, z)), _R(neig) @ np.array((0, 1, 0)), .0085, "schlitz", tag="hips")
    # Rückenplatte und Werkzeugschlaufen, Lage gehört zur Aufhängung in beaver.ts
    y0 = float(rund(voll, .505, 270, .0)[1])
    klotz((0, min(y0 - .012, -.352), .505), (.235, .040, .225), "stiel", fase=.012, tag="spine")
    klotz((0, -.378, .505), (.180, .012, .170), "iron", fase=.004, tag="spine")
    for x in (-.095, .095):
        for z in (.415, .595):
            schraube((x, -.374, z), (0, -1, 0), .0105, "sechs", tag="spine")
    for lean, y in ((-.62, -.405), (.74, -.465)):   # je zwei Schlaufen auf der Achse des Stiels
        a = np.array((-math.sin(lean), 0, math.cos(lean)))
        for k in (-.085, .085):
            c = np.array((0, y, .50)) + a * k
            A = richt(a)
            strang([c + (A[:, 0] * math.cos(u) + A[:, 2] * math.sin(u)) * .045 for u in np.linspace(0, 6.283, 15)[:-1]], 1, "belt" if k < 0 else "steel", flach=(.026, .010) if k < 0 else None, seg=7, up=(lambda p, c=c: p - c) if k < 0 else None, closed=True, tag="spine") if k < 0 else strang([c + (A[:, 0] * math.cos(u) + A[:, 2] * math.sin(u)) * .044 for u in np.linspace(0, 6.283, 13)[:-1]], .010, "steel", 6, "spine", closed=True)
            strang([c + (0, .040, 0), (c[0], -.372, c[2])], .012, "iron", 6, "spine")


def helm(q, t):
    c = lambda x, y, z: (x, y - .005, z)
    prof = [(.0, 1.190), (.040, 1.187), (.080, 1.172), (.112, 1.145), (.130, 1.110), (.136, 1.078), (.146, 1.070), (.180, 1.061), (.187, 1.055), (.184, 1.049), (.170, 1.050), (.132, 1.058), (.124, 1.075)][::-1]
    d = drehteil(prof, "hat", 26, (0, 0, 0), (0, 0, 1), "helmet", crease=46, ton=.5)
    V = d["V"]
    V[:, 1] = V[:, 1] * (1.10 + .10 * (V[:, 2] < 1.068)) - .005 + np.where((V[:, 2] < 1.068) & (V[:, 1] > .1), .018, 0)
    if t == 3:   # Pfropf ist schon einmal angestossen
        k = np.exp(-(((V[:, 0] - .09) / .045) ** 2 + ((V[:, 1] + .02) / .05) ** 2 + ((V[:, 2] - 1.15) / .04) ** 2))
        V -= np.array((.5, 0, .5), F) * (k * .024)[:, None]
    # roter Kamm, zwei Rippen daneben
    for x, r, m in ((0, .020, "hatrot"), (-.052, .0085, "hat"), (.052, .0085, "hat")):
        a = np.linspace(.10, math.pi - .10, 13)
        h = .105 if x else .108
        strang([(x * (1 - .25 * abs(math.cos(u))), .150 * math.cos(u) * (.94 if x else 1) - .005, 1.080 + h * math.sin(u) * (.93 if x else 1)) for u in a], [r * (.55 + .45 * math.sin(u) ** .5) for u in a], m, 8, "helmet", ton=.5)
    # Plakette mit Zahnpaar, Lüftungsschlitze, Kopfband
    drehteil([(.030, 0), (.030, .006), (.025, .010), (0, .010)], "hatrot", 14, (0, .142, 1.090), (0, 1, .30), "helmet", ton=.5)
    for s in (-1, 1):
        klotz((s * .0075, .1535, 1.0905), (.0125, .007, .022), "tooth", (-.29, 0, 0), .002, tag="helmet")
        for k in (-1, 0, 1):
            klotz((s * .134, k * .026 - .005, 1.105), (.012, .012, .024), "dunkel", (0, -s * .25, 0), .004, tag="helmet")
    drehteil([(.128, 1.052), (.140, 1.050), (.140, 1.036), (.128, 1.036)], "leder", 20, (0, -.005, 0), (0, 0, 1), "helmet", ton=.4, zu=True)
    # Kinnriemen mit Clip
    weg = [(.150, .012, 1.058), (.216, .040, .985), (.272, .080, .880), (.288, .100, .790), (.235, .120, .700), (.120, .185, .652), (0, .215, .642)]
    return weg


def gesicht(q, t, kopf, leib):
    rx, ry, rz = q["auge"]
    ey = .205
    for s, side in ((-1, "L"), (1, "R")):
        c = (s * .105, ey, .915)
        eikorp(c, (rx, ry, rz), "white", 20, 12, "head", rot=(0, 0, 0))
        # Pupille: flache Linse mit Glanzlicht
        eikorp((s * .100, .2945, .910), (.0265, .0125, .0315), "black", 16, 10, "pup" + side)
        eikorp((s * .100 + .009, .3065, .922), (.0075, .0035, .0085), "white", 8, 6, "pup" + side)
        # Oberlid: Hautschale mit Dicke, klappt um die Augenmitte
        e = ei(c, (rx, ry, rz))
        lid = ei(c, (rx + .015, ry + .015, rz + .013)).cut(ei(c, (rx + .002, ry + .003, rz + .002))).i(eben(c, (0, .55, -1)), .008)
        plastik(lid, "fur", .0066, 380, "lid" + side, ton=.24, ab=.01)
        # Tränensack
        g = q["sack"]
        sack = ei(c, (rx + .012, ry + .013, rz + .014)).cut(ei(c, (rx + .001, ry + .002, rz + .001))).i(eben((c[0], c[1], c[2] - .030), (0, -.10, 1)), .012)
        sack = sack.u(rohr([(c[0] - .062, ey + .062, .862), (c[0], ey + .086, .838 - .008 * g), (c[0] + .062, ey + .062, .862)], [.010, .013 + .007 * g, .010], .01), .012)
        if g > 1:
            sack = sack.u(rohr([(c[0] - .066, ey + .052, .846), (c[0], ey + .078, .812), (c[0] + .066, ey + .052, .846)], [.008, .014, .008], .01), .006)
        plastik(sack.i(kopf.shell(-.03, .09)), "fur", .0066, 380, "head", ton=lambda P, N: np.clip(hell(P) * .55 + .12, 0, 1), ab=.012)
        # Braue: Wulst aus Strähnen, Schwung nach Gemüt
        art = q["braue"]
        bo = {"streng": [(.030, .306, 1.020), (.105, .312, 1.036), (.182, .252, 1.030)], "hoch": [(.036, .296, 1.052), (.104, .298, 1.088), (.176, .246, 1.050)], "schwer": [(.028, .304, 1.028), (.105, .312, 1.026), (.192, .246, .992)], "zottig": [(.022, .300, 1.066), (.098, .308, 1.046), (.186, .246, .994)]}[art]
        dick = {"streng": .019, "hoch": .021, "schwer": .028, "zottig": .025}[art]
        bo = [(s * x, y, z) for x, y, z in bo]
        P = glaetten(bo, 5)
        strang(P, [dick * (.62 + .55 * math.sin(math.pi * min(1, .18 + i / (len(P) - 1) * .82))) for i in range(len(P))], "braue", 9, "brow" + side, ton=.2)
        n = {"streng": 9, "hoch": 11, "schwer": 14, "zottig": 18}[art] // (1 if DET[0] >= 1 else 3)
        for i in range(n):
            u = (i + .5) / n
            p = np.array([np.interp(u * (len(P) - 1), range(len(P)), P[:, k]) for k in range(3)])
            nn = np.array((s * .25, 1, rnd.uniform(-.2, .75)))
            nn /= np.linalg.norm(nn)
            wild = {"streng": .12, "hoch": .35, "schwer": .30, "zottig": .75}[art]
            f = np.array((s * 1.0, -.25, .45 - u * .9 + rnd.uniform(-1, 1) * wild))
            buschel(p + nn * dick * .55, nn, f, dick * rnd.uniform(2.0, 2.9), dick * 1.25, "brow" + side, "braue", .25, hoch=.45, biegung=rnd.uniform(-.3, .3))
        # Schnurrhaare aus dunklen Haarwurzeln
        for k, (x1, y1, z1, zz) in enumerate(((.330, .285, .855, .806), (.350, .275, .782, .786), (.315, .290, .712, .766))):
            a = np.array(auf(kopf, (s * (.118 + .008 * k), .60, zz), (0, -1, 0), 0))
            eikorp(a, (.0068, .0045, .0068), "braue", 7, 4, "head", .2)
            strang([a - (0, .01, 0), a + (s * .055, .018, (z1 - zz) * .20 + .006), a + (s * .13, .004, (z1 - zz) * .55 + .004), (s * x1, y1, z1)], [.0052, .0046, .0036, .0016], "braue", 5, "head", sm=3, ende="plan", ton=.2)
        # Zahn: gewölbt, unten geschliffen, jeder mit eigener Biografie
        za = q["zahn"]
        brt, lng, luk = {"gerade": (.044, .088, .0445), "luecke": (.043, .084, .0500), "lang": (.046, .104, .0465), "splitter": (.045, .090, .0460)}[za]
        zc = (s * luk, .345, .752 - lng)
        z = quader(zc, (brt * 2, .046, lng * 2), .019, (-.05, 0, s * .06)).disp(lambda P: (np.cos((P[:, 0] - s * luk) * 30) - 1) * F(.004) * (P[:, 1] > .35) + np.sin(P[:, 2] * 210) * F(.0004))
        z = z.cut(eben((0, .318, .742 - lng * 2 + .012), (0, .75, 1)), .006)   # Schneide
        if za == "splitter" and s > 0:
            z = z.cut(quader((s * (luk + brt * .95), .34, .742 - lng * 2 + .012), (.052, .09, .058), .004, (0, .62, 0)), .003)
        if za == "luecke" and s < 0:
            z = z.rot(0, .07, 0, at=(s * luk, .33, .74))
        plastik(z, "tooth", .0062, 420, "teeth", ton=.5, ab=.010)
    # Nase
    nas = ei((0, .392, .858), (.071, .046, .040)).u(ei((0, .402, .836), (.042, .038, .036)), .03)
    nas = nas.cut(ei((.036, .432, .842), (.017, .022, .0105), (0, -.45, 0)).mir(), .008)
    plastik(nas, "nose", .0062, 520, "head", ab=.012)
    eikorp((-.030, .4300, .879), (.0135, .0055, .0075), "white", 9, 6, "head", rot=(-.5, 0, 0))
    eikorp((0, .285, .716), (.080, .085, .024), "mouth", 14, 8, "head")
    eikorp((0, .302, .702), (.050, .060, .013), "skin", 12, 7, "head")


def fell(q, t, leib, rumpf, basis):
    """Büschel nach Bereichen: gross an Backen, Schopf, Ellbogen, Schwanzansatz und Bauchrand, klein im Gesicht, keine unter Stoff"""
    V, T = sdf.netz(leib, .011 if DET[0] >= 1 else .016)
    N = sdf.grad(leib, V, .02)
    r = np.random.RandomState(40 + t)
    a = r.permutation(len(V))
    x, y, z = V[:, 0], V[:, 1], V[:, 2]
    ax = np.abs(x)
    kopf = z > .665
    auge = (np.hypot(ax - .105, (z - .915) * .86) < .118) & (y > .10)
    schn = (y > .25) & (z < .88) & kopf
    hand = ax > .497
    helmz = (z > 1.052) & (np.hypot(x, y) < .175)
    west = (z > .395) & (z < .665) & (ax < .30) & ~((ax < .05) & (y > .2) & (z > .5))
    gurt = (z > .272) & (z < .366) & (ax < .45) & (y > -.35)
    fuss = (z < .062)
    ohr = (z > .985) & (ax > .17)
    ruecken = (y < -.30) & (np.abs(z - .5) < .14) & (ax < .16)
    weg = auge | schn | hand | helmz | west | gurt | fuss | ruecken | (y < -.50)
    L, dicht = np.full(len(V), .046), np.full(len(V), .072)
    backe = kopf & (ax > .15) & (z < .87) & (y > -.12)
    L[backe], dicht[backe] = .072, .043
    unten = kopf & (z < .735) & (y > -.1)
    L[unten], dicht[unten] = .066, .041
    # Hinterkopf und Schläfen: Deckhaar liegt dicht und flach übereinander, zum Nacken hin länger. Zu Fuss schaut die Kamera genau darauf.
    nack = kopf & (y < .03) & ~backe
    L[nack], dicht[nack] = (.058 + .030 * np.clip((1.0 - z) / .30, 0, 1))[nack], (.042 + .008 * np.clip((1.0 - z) / .30, 0, 1))[nack]
    stirn = kopf & (z > .97) & (y > .0)
    L[stirn], dicht[stirn] = .044, .044
    arm = (ax > .30) & ~hand & (z > .45) & (z < .72)
    L[arm], dicht[arm] = .046, .062
    cuff = (ax > .43) & arm
    L[cuff], dicht[cuff] = .058, .034
    tief = (z < .272)
    L[tief], dicht[tief] = .054, .062
    schw = (y < -.30) & (z < .30)
    L[schw], dicht[schw] = .078, .036
    L[ohr], dicht[ohr] = .030, .030
    f = fluss(V)
    h = hell(V)
    b = q["bueschel"]
    dicht = dicht / math.sqrt(b)
    if DET[0] < 1:   # Fernfassung: ein Drittel der Büschel, dafür grösser
        dicht, L = dicht * 1.75, L * 1.35
    pts, zell = [], {}
    for i in a:
        if weg[i]:
            continue
        d = dicht[i]
        k = (int(x[i] // .06), int(y[i] // .06), int(z[i] // .06))
        ok = True
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for j in zell.get((k[0] + dx, k[1] + dy, k[2] + dz), ()):
                        if (V[i] - V[j]) @ (V[i] - V[j]) < d * d:
                            ok = False
                            break
        if ok:
            zell.setdefault(k, []).append(i)
            pts.append(i)
    for i in pts:
        g = r.uniform(.75, 1.25)
        ff = f[i] + r.normal(0, .16 + .12 * (t == 3), 3)
        l = L[i] * g * (.85 + .25 * b)
        flach = .55 if nack[i] else 1.0
        buschel(V[i], N[i], ff, l * 1.25, l * r.uniform(.40, .52), "skin", "fur", float(np.clip(h[i] + r.uniform(-.10, .10) * (.6 if nack[i] else 1), 0, 1)), hoch=r.uniform(.30, .60) * (.8 + .3 * b) * flach, biegung=r.uniform(-.35, .35))
    # Schopf quillt unter dem Helm hervor
    if q["wirbel"]:
        for k in range(5 if q["wirbel"] == 1 else 9):
            u = (k / (4 if q["wirbel"] == 1 else 8) - .5) * (1.0 if q["wirbel"] == 1 else 2.6)
            p = np.array((math.sin(u) * .13, math.cos(u) * .165, 1.045))
            buschel(p, np.array((math.sin(u) * .6, math.cos(u) * .6, .55)), np.array((u * .8 + .25, .55, .62 if q["wirbel"] == 1 else r.uniform(-.2, .5))), r.uniform(.085, .125), .038, "head", "fur", .35, hoch=.7, biegung=r.uniform(-.5, .5))
    # Pinsel an den Ohren
    for s in (-1, 1):
        for k in range(3):
            buschel((s * (.238 + k * .008), .002 - k * .008, 1.030 + k * .012), np.array((s * .3, 1, 0)), np.array((s * (.2 + k * .25), .1, 1.)), .040 * q["ohr"], .018, "head", "fur", .8, hoch=.5)
    return len(pts)


def schwanz(t):
    """Paddel mit Schuppenrelief, Rand glatt und dicker"""
    def f(P):
        y, x = P[:, 1] + .765, P[:, 0]
        w = .245 * np.sqrt(np.clip(1 - (y / .385) ** 2, 0, 1)) * (1 - .20 * y / .385)
        z = P[:, 2] - (.088 + .045 * (y + .1) + .25 * x * x)
        rand = np.clip(1 - np.abs(x) / np.maximum(w, 1e-3), 0, 1)
        dick = .012 + .040 * np.sqrt(np.clip(rand, 0, 1)) * (.62 + .5 * np.clip((y + .2) / .55, 0, 1))
        u, v = (x + y * .72) / .078, (x - y * .72) / .078
        fu = np.minimum(np.abs(u - np.round(u)), np.abs(v - np.round(v)))
        rel = np.clip(fu / .13, 0, 1)
        rel = (rel * (2 - rel) - 1) * .0090 * np.clip((rand - .10) * 9, 0, 1) * np.clip((.36 - np.abs(y)) * 12, 0, 1)
        wulst = .006 * np.exp(-((rand - .06) / .05) ** 2)
        q = np.maximum(np.abs(z) - (dick + rel + wulst), 0)
        e = np.hypot(np.maximum(np.abs(x) - w, 0), np.maximum(np.abs(y) - .385, 0))
        inn = np.maximum(np.abs(z) - (dick + rel + wulst), np.maximum(np.abs(x) - w, np.abs(y) - .385))
        return np.where((q > 0) | (e > 0), np.hypot(q, e), inn).astype(F) * F(.8)
    s = S(f, (-.27, -1.17, .0), (.27, -.36, .19))
    def ton(P, N):
        y, x = P[:, 1] + .765, P[:, 0]
        u, v = np.round((x + y * .72) / .078), np.round((x - y * .72) / .078)
        return np.clip(.5 + .45 * np.sin(u * 12.9 + v * 78.2), 0, 1).astype(F)
    plastik(s, "tail", .0072, 2300, "skin", ton=ton, ab=.012, lip=1.4, glatt=.006)
    if t == 3:   # Pfropf hat sein Ruder selbst geflickt: zwei Streifen Klebeband, einer schief, einer quer darüber
        for n, a, b, m in (((.10, 1, .0), -.86, .046, "sack"), ((-.55, 1, 0), -.80, .034, "sack"), ((.10, 1, 0), -.675, .020, "belt")):
            q = np.array(n, F) / np.linalg.norm(n)
            band = S(lambda P, q=q, a=a, b=b: (np.abs((P - np.array((0, a, .09), F)) @ q + .004 * np.sin(P[:, 0] * 90)) - b).astype(F), s.lo, s.hi)
            plastik(s.shell(.0025, .0095).i(band, .003), m, .0066, 620, "skin", ton=.62, ab=.010, lip=1.4)


def fuesse():
    fu = ei((.176, .060, .048), (.092, .140, .044)).u(kapsel((.172, -.01, .07), (.175, .03, .06), .072, .078), .04)
    for k, (dx, l) in enumerate(((-.074, .200), (-.027, .236), (.024, .236), (.070, .200))):
        fu = fu.u(rohr([(.176 + dx * .55, .10, .042), (.176 + dx, l * .82, .044), (.176 + dx * 1.12, l, .024)], [.026, .027, .022], .01), .014)
    fu = fu.u(ei((.176, .165, .022), (.086, .072, .013)), .012).i(eben((0, 0, .004), (0, 0, -1)), .006).rot(0, 0, -.16, at=(.176, .02, 0))
    for s, side in ((1, "R"), (-1, "L")):
        def f(P, s=s):
            return fu(P * np.array((s, 1, 1), F))
        lo, hi = fu.lo.copy(), fu.hi.copy()
        if s < 0:
            lo[0], hi[0] = -fu.hi[0], -fu.lo[0]
        plastik(S(f, lo, hi), "tail", .0072, 640, "foot" + side, ab=.016, ton=.5)
        for dx, l in ((-.074, .200), (-.027, .236), (.024, .236), (.070, .200)):   # Krallen
            a = np.array((.176 + dx * 1.12, l + .012, .028)) - (.176, .02, 0)
            c, sn = math.cos(-.16), math.sin(-.16)
            x, y = a[0] * c - a[1] * sn + .176, a[0] * sn + a[1] * c + .02
            strang([(s * x, y - .006, .030), (s * (x + dx * .05), y + .012, .026), (s * (x + dx * .12), y + .030, .010)], [.0095, .0085, .002], "dark", 6, "foot" + side, ende="plan")


def biber(t):
    q = ART[t]
    A = Asset(f"biber{t}")
    rumpf, kopf, leib = koerper(q)
    plastik(leib, "fur", .0088, 6200, "skin", ton=lambda P, N: hell(P), ab=.022)
    gesicht(q, t, kopf, leib)
    handschuh(q, t)
    basis = weste(rumpf, leib, q, t)
    gurtzeug(basis, rumpf, t)
    weg = helm(q, t)
    kk = kopf.u(ei((0, .20, .70), (.13, .14, .075)), .05)
    for s in (-1, 1):
        p = [np.array((s * x, y, z)) for x, y, z in weg]
        ce = np.array((0, .05, .84))
        p = [p[0]] + [auf(kk, ce + (a - ce) * 2.0, ce - a, .013) for a in p[1:]]
        strang(p, 1, "dark", flach=(.022, .007), up=lambda c: np.array(sdf.grad(kk, np.array([c], F), .02)[0]), sm=3, tag="head", ton=.5)
    n = fell(q, t, leib, rumpf, basis)
    schwanz(t)
    fuesse()
    A.part("body")
    ao(A, .30)
    print(q["name"], n, "Büschel", len(A.parts[0]["T"]), "Dreiecke", flush=True)
    return A
